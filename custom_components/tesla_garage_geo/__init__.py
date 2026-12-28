"""Tesla Garage Geo integration."""
from __future__ import annotations

import logging
import math
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import aiohttp

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import (
    CONF_ACTIVE_LEARNING,
    CONF_ALLOWED_PLATES,
    CONF_AUTO_CONTROL,
    CONF_BLOCKING_SENSOR,
    CONF_CAMERA_ENTITY,
    CONF_CLOSE_DELAY,
    CONF_CLOSE_RADIUS,
    CONF_COVER_ENTITY,
    CONF_DETECTION_ENDPOINT,
    CONF_DETECTION_THRESHOLD,
    CONF_GPS_ENTITY,
    CONF_HOME_LAT,
    CONF_HOME_LON,
    CONF_LICENSE_PLATE_ENTITY,
    CONF_OPEN_DELAY,
    CONF_OPEN_RADIUS,
    CONF_RADIUS,
    CONF_REQUIRE_ALL_CLEAR,
    CONF_REQUIRE_MOVING,
    CONF_SNAPSHOT_ON_CLOSE,
    CONF_TIME_END,
    CONF_TIME_START,
    CONF_UNCERTAIN_HIGH,
    CONF_UNCERTAIN_LOW,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.SWITCH]

TRAINING_DIR = Path("/config/tesla_garage_geo/training")


def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate the great circle distance in meters between two points."""
    r = 6371000
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return r * c


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Tesla Garage Geo from a config entry."""
    coordinator = TeslaGarageGeoCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    async def handle_save_training_image(call: ServiceCall) -> None:
        label = call.data.get("label", "unlabeled")
        await coordinator.save_training_image(label)

    hass.services.async_register(DOMAIN, "save_training_image", handle_save_training_image)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)
        hass.services.async_remove(DOMAIN, "save_training_image")
    return unload_ok


class TeslaGarageGeoCoordinator(DataUpdateCoordinator):
    """Coordinator for Tesla Garage Geo."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=10),
        )
        self.entry = entry
        self.hass = hass
        self._open_since: datetime | None = None
        self._close_since: datetime | None = None
        self._last_near: bool | None = None
        self._session: aiohttp.ClientSession | None = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession()
        return self._session

    def _get_home_coords(self) -> tuple[float, float] | None:
        data = self.entry.data
        lat = data.get(CONF_HOME_LAT)
        lon = data.get(CONF_HOME_LON)
        if lat is not None and lon is not None:
            return float(lat), float(lon)
        zone = self.hass.states.get("zone.home")
        if zone and zone.attributes.get("latitude") and zone.attributes.get("longitude"):
            return float(zone.attributes["latitude"]), float(zone.attributes["longitude"])
        return None

    def _get_current_position(self) -> tuple[float, float] | None:
        gps_entity = self.entry.data.get(CONF_GPS_ENTITY)
        if not gps_entity:
            return None
        state = self.hass.states.get(gps_entity)
        if not state or state.state in ("unknown", "unavailable"):
            return None
        attrs = state.attributes
        lat = attrs.get("latitude")
        lon = attrs.get("longitude")
        if lat is not None and lon is not None:
            return float(lat), float(lon)
        return None

    def _is_moving(self) -> bool:
        if not self.entry.data.get(CONF_REQUIRE_MOVING, False):
            return True
        gps_entity = self.entry.data.get(CONF_GPS_ENTITY)
        state = self.hass.states.get(gps_entity)
        if not state:
            return False
        speed = state.attributes.get("speed")
        if speed is not None:
            try:
                return float(speed) > 1.0
            except (TypeError, ValueError):
                pass
        return state.state not in ("home", "not_home", "unknown", "unavailable")

    def _in_time_window(self) -> bool:
        start = self.entry.data.get(CONF_TIME_START)
        end = self.entry.data.get(CONF_TIME_END)
        if not start or not end:
            return True
        now = dt_util.now().time()
        return start <= now <= end

    def _is_blocked_by_sensor(self) -> bool:
        sensor = self.entry.data.get(CONF_BLOCKING_SENSOR)
        if not sensor:
            return False
        state = self.hass.states.get(sensor)
        if not state or state.state in ("unknown", "unavailable"):
            return False
        return state.state == "on"

    async def _get_camera_image_bytes(self) -> bytes | None:
        camera = self.entry.data.get(CONF_CAMERA_ENTITY)
        if not camera:
            return None
        try:
            tmp_path = f"/tmp/tesla_garage_geo_{dt_util.now().strftime('%Y%m%d_%H%M%S')}.jpg"
            await self.hass.services.async_call(
                "camera",
                "snapshot",
                {"entity_id": camera, "filename": tmp_path},
                blocking=True,
            )
            path = Path(tmp_path)
            if path.exists():
                data = path.read_bytes()
                path.unlink(missing_ok=True)
                return data
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("Failed to get camera image: %s", err)
        return None

    async def _query_detection_endpoint(self) -> dict[str, Any] | None:
        """Query the detection endpoint and return the raw result."""
        endpoint = self.entry.data.get(CONF_DETECTION_ENDPOINT)
        if not endpoint:
            return None

        image_bytes = await self._get_camera_image_bytes()
        if not image_bytes:
            return None

        try:
            session = await self._get_session()
            data = aiohttp.FormData()
            data.add_field("image", image_bytes, filename="snapshot.jpg", content_type="image/jpeg")
            async with session.post(
                endpoint,
                data=data,
                timeout=aiohttp.ClientTimeout(total=15),
            ) as resp:
                if resp.status != 200:
                    return None
                return await resp.json()
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("Detection endpoint failed: %s", err)
            return None

    async def _is_blocked_by_endpoint(self) -> tuple[bool, float | None]:
        """Return (blocked, confidence). Also triggers active learning if enabled."""
        result = await self._query_detection_endpoint()
        if not result:
            return False, None

        detected = bool(result.get("vehicle_detected", False))
        confidence = float(result.get("confidence", 0.0))
        threshold = float(self.entry.data.get(CONF_DETECTION_THRESHOLD, 0.6))

        blocked = detected and confidence >= threshold

        # Active Learning: save uncertain cases
        if self.entry.data.get(CONF_ACTIVE_LEARNING, True):
            low = float(self.entry.data.get(CONF_UNCERTAIN_LOW, 0.35))
            high = float(self.entry.data.get(CONF_UNCERTAIN_HIGH, 0.75))
            if low <= confidence <= high:
                await self.save_training_image(f"uncertain_{confidence:.2f}")

        return blocked, confidence

    def _license_plate_triggers_open(self) -> bool:
        plate_entity = self.entry.data.get(CONF_LICENSE_PLATE_ENTITY)
        allowed_raw = self.entry.data.get(CONF_ALLOWED_PLATES, "")
        if not plate_entity or not allowed_raw:
            return False
        state = self.hass.states.get(plate_entity)
        if not state or not state.state or state.state in ("unknown", "unavailable", ""):
            return False
        allowed = {p.strip().upper() for p in allowed_raw.splitlines() if p.strip()}
        return state.state.strip().upper() in allowed

    async def save_training_image(self, label: str) -> None:
        """Save current camera snapshot for training."""
        image_bytes = await self._get_camera_image_bytes()
        if not image_bytes:
            _LOGGER.warning("No camera image available for training")
            return

        TRAINING_DIR.mkdir(parents=True, exist_ok=True)
        safe_label = "".join(c if c.isalnum() or c in "-_." else "_" for c in label)
        filename = TRAINING_DIR / f"{safe_label}_{dt_util.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        filename.write_bytes(image_bytes)
        _LOGGER.info("Training image saved: %s", filename)

    async def _take_snapshot(self) -> None:
        camera = self.entry.data.get(CONF_CAMERA_ENTITY)
        if not camera or not self.entry.data.get(CONF_SNAPSHOT_ON_CLOSE, True):
            return
        filename = f"/config/www/tesla_garage_geo/snapshot_{dt_util.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        Path(filename).parent.mkdir(parents=True, exist_ok=True)
        try:
            await self.hass.services.async_call(
                "camera",
                "snapshot",
                {"entity_id": camera, "filename": filename},
                blocking=False,
            )
            _LOGGER.info("Snapshot saved to %s", filename)
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Failed to take snapshot: %s", err)

    async def _async_update_data(self) -> dict[str, Any]:
        home = self._get_home_coords()
        pos = self._get_current_position()

        if not home or not pos:
            return {"near_home": False, "distance": None, "error": "missing_coords"}

        distance = haversine(pos[0], pos[1], home[0], home[1])

        radius = float(self.entry.data.get(CONF_RADIUS, 30))
        open_radius = float(self.entry.data.get(CONF_OPEN_RADIUS) or radius)
        close_radius = float(self.entry.data.get(CONF_CLOSE_RADIUS) or radius + 10)

        currently_near = distance <= open_radius
        if self._last_near is True and distance <= close_radius:
            currently_near = True
        elif self._last_near is False and distance > open_radius:
            currently_near = False
        self._last_near = currently_near

        now = dt_util.utcnow()
        should_open = False
        should_close = False

        blocked_sensor = self._is_blocked_by_sensor()
        blocked_endpoint, endpoint_confidence = await self._is_blocked_by_endpoint()
        require_all = self.entry.data.get(CONF_REQUIRE_ALL_CLEAR, False)

        if require_all:
            blocked = blocked_sensor and blocked_endpoint
        else:
            blocked = blocked_sensor or blocked_endpoint

        plate_open = self._license_plate_triggers_open()

        if currently_near or plate_open:
            self._close_since = None
            if self._open_since is None:
                self._open_since = now
            open_delay = timedelta(seconds=int(self.entry.data.get(CONF_OPEN_DELAY, 5)))
            if now - self._open_since >= open_delay and self._in_time_window():
                if plate_open or (self._is_moving() and currently_near):
                    should_open = True
        else:
            self._open_since = None
            if self._close_since is None:
                self._close_since = now
            close_delay = timedelta(seconds=int(self.entry.data.get(CONF_CLOSE_DELAY, 10)))
            if now - self._close_since >= close_delay and not blocked:
                should_close = True

        if self.entry.data.get(CONF_AUTO_CONTROL, True):
            cover_entity = self.entry.data.get(CONF_COVER_ENTITY)
            if cover_entity:
                cover_state = self.hass.states.get(cover_entity)
                if should_open and cover_state and cover_state.state == "closed":
                    await self.hass.services.async_call(
                        "cover", "open_cover", {"entity_id": cover_entity}, blocking=False
                    )
                    _LOGGER.info("Opening garage door (distance=%.1fm, plate=%s)", distance, plate_open)
                elif should_close and cover_state and cover_state.state == "open":
                    await self._take_snapshot()
                    await self.hass.services.async_call(
                        "cover", "close_cover", {"entity_id": cover_entity}, blocking=False
                    )
                    _LOGGER.info(
                        "Closing garage door (distance=%.1fm, blocked=%s)",
                        distance,
                        blocked,
                    )

        return {
            "near_home": currently_near,
            "distance": round(distance, 1),
            "should_open": should_open,
            "should_close": should_close,
            "blocked": blocked,
            "blocked_sensor": blocked_sensor,
            "blocked_endpoint": blocked_endpoint,
            "endpoint_confidence": endpoint_confidence,
            "plate_open": plate_open,
        }
