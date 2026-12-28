"""GPS garage coordinator."""

from __future__ import annotations

import logging
from datetime import timedelta
from importlib import import_module
from pathlib import Path
from uuid import uuid4

import aiohttp
from homeassistant.const import Platform
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .motion import Journey, distance, in_window

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.BINARY_SENSOR, Platform.SWITCH, Platform.SENSOR]


async def async_setup_entry(hass, entry):
    entries = hass.data.setdefault(DOMAIN, {})
    coordinator = TeslaGarageGeoCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entries[entry.entry_id] = coordinator

    async def save(call):
        targets = [
            c
            for c in entries.values()
            if call.data.get("cover", c.cfg["cover_entity"]) == c.cfg["cover_entity"]
        ]
        if len(targets) != 1:
            raise ValueError("Select exactly one garage cover")
        await targets[0].save_training_image(call.data.get("label", "unlabeled"))

    if not hass.services.has_service(DOMAIN, "save_training_image"):
        hass.services.async_register(DOMAIN, "save_training_image", save)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    entries = hass.data[DOMAIN]
    coordinator = entries[entry.entry_id]
    coordinator.reset()
    coordinator.active = False
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        coordinator.active = True
        return False
    entries.pop(entry.entry_id)
    if not entries:
        hass.services.async_remove(DOMAIN, "save_training_image")
    return True


def write_image(folder, label, content):
    folder.mkdir(parents=True, exist_ok=True)
    label = "".join(c if c.isalnum() or c in "-_" else "_" for c in label)[:64]
    (folder / f"{label}_{uuid4().hex}.jpg").write_bytes(content)


class TeslaGarageGeoCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=10),
            config_entry=entry,
        )
        self.entry = entry
        self.cfg = dict(entry.options or entry.data)
        self.enabled = entry.data.get("auto_control", True)
        self.active = True
        self.generation = 0
        self.last = "initial"
        self.used_plate = None
        self.reset()

    def reset(self):
        self.generation += 1
        self.journeys = {}
        self.started = dt_util.utcnow()

    async def image(self):
        camera = await self.hass.async_add_executor_job(
            import_module, "homeassistant.components.camera"
        )
        return (
            await camera.async_get_image(
                self.hass, self.cfg["camera_entity"], timeout=5
            )
        ).content

    async def store(self, folder, label, content):
        path = Path(self.hass.config.path(DOMAIN, folder))
        await self.hass.async_add_executor_job(write_image, path, label, content)

    async def save_training_image(self, label):
        await self.store("training", label, await self.image())

    async def check_camera(self, data):
        cfg = self.cfg
        endpoint = cfg.get("detection_endpoint")
        snapshot = cfg.get("camera_entity") and cfg.get("snapshot_on_close", True)
        if not (endpoint or snapshot):
            return True
        try:
            content = await self.image()
            if not content:
                return False
            if snapshot:
                await self.store("snapshots", "close", content)
            if not endpoint:
                return True
            form = aiohttp.FormData()
            form.add_field(
                "image", content, filename="snapshot.jpg", content_type="image/jpeg"
            )
            async with async_get_clientsession(self.hass).post(
                endpoint,
                data=form,
                timeout=aiohttp.ClientTimeout(total=5),
                allow_redirects=False,
            ) as response:
                if response.status != 200:
                    return False
                result = await response.json()
            detected = result["vehicle_detected"]
            score = result["confidence"]
            if (
                type(detected) is not bool
                or type(score) not in (int, float)
                or not 0 <= score <= 1
            ):
                return False
            data["endpoint_confidence"] = score
            uncertain = (
                cfg.get("uncertain_low", 0.35)
                <= score
                <= cfg.get("uncertain_high", 0.75)
            )
            if uncertain and cfg.get("active_learning", False):
                await self.store("training", f"uncertain_{score:.2f}", content)
            return (
                not detected
                and not uncertain
                and score < cfg.get("detection_threshold", 0.6)
            )
        except Exception as err:  # noqa: BLE001 - any camera failure vetoes closing
            _LOGGER.warning("Garage camera check failed (%s)", type(err).__name__)
            return False

    def blocked_sensor(self):
        sensor = self.cfg.get("blocking_sensor")
        if not sensor:
            return False
        state = self.hass.states.get(sensor)
        return not state or state.state != "off"

    def plate_ok(self, now):
        entity = self.cfg.get("license_plate_entity")
        allowed = {
            s.strip().upper()
            for s in self.cfg.get("allowed_plates", "").splitlines()
            if s.strip()
        }
        if not entity and not allowed:
            return True
        state = self.hass.states.get(entity) if entity else None
        return bool(
            state
            and state.state not in ("unknown", "unavailable")
            and state.state.strip().upper() in allowed
            and state.last_changed != self.used_plate
            and state.last_changed > self.started
            and 0 <= (now - state.last_changed).total_seconds() <= 30
        )

    def evaluate(self, data, now, gate):
        cfg = self.cfg
        home = (cfg.get("home_lat"), cfg.get("home_lon"))
        if home == (None, None):
            attrs = self.hass.states.get("zone.home").attributes
            home = attrs["latitude"], attrs["longitude"]
        actions = set()
        readings = []
        states = {}
        all_outside = True
        inner = cfg.get("open_radius") or cfg.get("radius", 30)
        outer = cfg.get("close_radius") or inner + 10
        for entity in dict.fromkeys(
            [cfg["gps_entity"], *cfg.get("additional_trackers", [])]
        ):
            state = states[entity] = self.hass.states.get(entity)
            if (
                not state
                or state.state in ("unknown", "unavailable")
                or state.last_updated < self.started
                or not 0 <= (now - state.last_updated).total_seconds() <= 60
            ):
                raise ValueError("stale tracker")
            attrs = state.attributes
            meters = distance(home, (attrs["latitude"], attrs["longitude"]))
            journey = self.journeys.setdefault(entity, Journey())
            action = journey.observe(
                meters,
                float(attrs["gps_accuracy"]),
                state.last_updated,
                now,
                gate.last_changed,
                cfg,
                attrs.get("speed", 0),
            )
            all_outside &= meters - float(attrs["gps_accuracy"]) > outer
            if action:
                actions.add(action)
            readings.append((meters, journey))
        meters, closest = min(readings, key=lambda x: x[0])
        zones = [j.near for _, j in readings]
        near = True if True in zones else None if None in zones else False
        data.update(
            distance=round(meters, 1),
            direction=closest.direction,
            near_home=near,
            reason=next(
                (j.reason for _, j in readings if j.reason != "steady"), "steady"
            ),
        )
        if "open" in actions:
            return "open", states
        if "close" in actions:
            if near is False and all_outside:
                return "close", states
            data["reason"] = "other_vehicle_or_unknown"
        return None, states

    async def _async_update_data(self):
        cfg = self.cfg
        data = {
            "near_home": None,
            "blocked_sensor": self.blocked_sensor(),
            "simulation": cfg.get("simulation", True),
            "last_decision": self.last,
        }
        data["blocked"] = data["blocked_sensor"]

        def finish(reason):
            data["reason"] = reason
            if reason not in ("steady", "baseline", "awaiting_confirmation"):
                self.last = data["last_decision"] = reason
            return data

        cover = cfg["cover_entity"]
        gate = self.hass.states.get(cover)
        if not self.active or not self.enabled:
            self.reset()
            return finish("disabled")
        if not gate or gate.state not in ("closed", "open"):
            self.reset()
            return finish("gate_not_ready")
        now = dt_util.utcnow()
        try:
            action, states = self.evaluate(data, now, gate)
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
            self.journeys.clear()
            return finish("invalid_or_stale_gps")
        if not action:
            return finish(data["reason"])
        if gate.state != ("closed" if action == "open" else "open"):
            return finish("already_in_position")
        generation = self.generation
        if action == "close":
            if not (cfg.get("blocking_sensor") or cfg.get("detection_endpoint")):
                data["blocked"] = True
                return finish("no_safety_check")
            if data["blocked_sensor"]:
                return finish("sensor_blocked_or_unknown")
            if not await self.check_camera(data):
                data.update(blocked=True, blocked_endpoint=True)
                return finish("camera_blocked_or_unknown")
            if self.blocked_sensor():
                data.update(blocked=True, blocked_sensor=True)
                return finish("sensor_blocked_or_unknown")
        else:
            if not in_window(
                dt_util.now().time(), cfg.get("time_start"), cfg.get("time_end")
            ):
                return finish("outside_window")
            if not self.plate_ok(now):
                return finish("plate_missing_or_stale")
        if generation != self.generation or not self.enabled or not self.active:
            return finish("cancelled")
        if self.hass.states.get(cover) is not gate or any(
            self.hass.states.get(k) is not v
            or (dt_util.utcnow() - v.last_updated).total_seconds() > 60
            for k, v in states.items()
        ):
            return finish("inputs_changed")
        if action == "open" and cfg.get("license_plate_entity"):
            self.used_plate = self.hass.states.get(
                cfg["license_plate_entity"]
            ).last_changed
        data["should_" + action] = True
        if data["simulation"]:
            return finish("would_" + action)
        try:
            await self.hass.services.async_call(
                "cover", action + "_cover", {"entity_id": cover}, blocking=True
            )
        except Exception:
            _LOGGER.exception("Garage command failed")
            return finish("command_failed")
        if service := cfg.get("notify_service"):
            payload = {"message": f"{cover} – {action}_cover"}
            if camera := cfg.get("camera_entity"):
                payload["data"] = {"image": f"/api/camera_proxy/{camera}"}
            try:
                await self.hass.services.async_call(
                    "notify", service, payload, blocking=False
                )
            except Exception:  # noqa: BLE001 - never retry a door command for a notification
                _LOGGER.warning("Garage notification failed")
        return finish("requested_" + action)
