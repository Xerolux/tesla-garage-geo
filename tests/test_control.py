"""Exercise actual coordinator decisions with a virtual clock and mocked HA I/O."""

import asyncio
from datetime import UTC, datetime, time, timedelta
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

import custom_components.tesla_garage_geo as geo
from custom_components.tesla_garage_geo.config_flow import form, valid
from custom_components.tesla_garage_geo.motion import in_window
from custom_components.tesla_garage_geo.switch import TeslaGarageGeoSwitch


@pytest.fixture
def rig(monkeypatch):
    now = datetime(2026, 1, 1, tzinfo=UTC)
    monkeypatch.setattr(geo.dt_util, "utcnow", lambda: now)
    cfg = {
        "home_lat": 0,
        "home_lon": 0,
        "gps_entity": "car",
        "cover_entity": "gate",
        "blocking_sensor": "block",
        "simulation": False,
    }
    states = {"gate": NS(state="closed", last_changed=now), "block": NS(state="off")}
    hass = MagicMock()
    hass.states = states
    call = hass.services.async_call = AsyncMock()
    with patch.object(geo.DataUpdateCoordinator, "__init__", return_value=None):
        c = geo.TeslaGarageGeoCoordinator(
            hass, NS(data=cfg, options={}, entry_id="test", title="Garage")
        )
    c.hass = hass

    def tick(meters=None, seconds=10, accuracy=3, other=None, speed=5):
        nonlocal now
        now += timedelta(seconds=seconds)
        for key, m in [("car", meters), ("second", other)]:
            if m is not None:
                states[key] = NS(
                    state="ok",
                    attributes={
                        "latitude": m / 111195,
                        "longitude": 0,
                        "gps_accuracy": accuracy,
                        "speed": speed,
                    },
                    last_updated=now,
                )
        return asyncio.run(c._async_update_data())

    return c, states, call, tick


def test_once(rig):
    _c, _s, call, tick = rig
    for m in (5, 4, 50, 60, 55, 35, 20, None):
        tick(m)
    call.assert_not_called()
    assert tick(10)["reason"] == "requested_open"
    tick(5)
    tick(6)
    call.assert_called_once_with(
        "cover", "open_cover", {"entity_id": "gate"}, blocking=True
    )


@pytest.mark.parametrize("block", ["on", "unknown", "unavailable", "missing"])
@pytest.mark.parametrize("legacy", [True, False])
def test_veto(rig, block, legacy):
    c, s, call, tick = rig
    c.cfg["require_all_clear"] = legacy
    s["gate"].state = "open"
    if block == "missing":
        del s["block"]
    else:
        s["block"].state = block
    tick(5)
    tick(55)
    assert tick(70)["blocked"]
    s["block"] = NS(state="off")
    tick(80)
    call.assert_not_called()


def test_departure(rig):
    _c, s, call, tick = rig
    s["gate"].state = "open"
    tick(0)
    tick(55)
    tick(60)
    tick(65)
    call.assert_called_once_with(
        "cover", "close_cover", {"entity_id": "gate"}, blocking=True
    )


def test_switch(rig):
    c, _s, call, tick = rig
    sw = TeslaGarageGeoSwitch(c, c.entry)
    sw.hass = c.hass
    with patch.object(sw, "async_write_ha_state"):
        tick(60)
        tick(10)
        asyncio.run(sw.async_turn_off())
        assert (
            not sw.is_on
            and not c.hass.config_entries.async_update_entry.call_args.kwargs["data"][
                "auto_control"
            ]
        )
        assert tick(5)["reason"] == "disabled"
        asyncio.run(sw.async_turn_on())
        tick(5)
        tick(6)
    call.assert_not_called()


@pytest.mark.parametrize(
    "case",
    [
        "simulation",
        "plate",
        "stale",
        "inaccurate",
        "nan",
        "manual",
        "motion",
        "missing",
        "delayed",
    ],
)
def test_cancel_arrival(rig, case):
    c, s, call, tick = rig
    if case == "simulation":
        del c.cfg["simulation"]
    if case == "plate":
        c.cfg.update(license_plate_entity="plate", allowed_plates="ABC")
        s["plate"] = NS(state="ABC", last_changed=c.started)
    if case == "motion":
        c.cfg["require_moving"] = True
    tick(60)
    tick(15, speed=0)
    if case == "manual":
        s["gate"].last_changed = s["car"].last_updated
    if case == "stale":
        tick(seconds=61)
    if case == "inaccurate":
        tick(10, accuracy=60)
    if case == "nan":
        tick(float("nan"))
    if case == "missing":
        tick(10, accuracy=None)
    if case == "delayed":
        tick(10, seconds=80)
    result = tick(5)
    if case == "simulation":
        assert result["reason"] == "would_open"
    tick(4)
    call.assert_not_called()


@pytest.mark.parametrize(
    "case", ["other", "unprotected", "cancel", "changed", "obstacle"]
)
def test_close_cancel(rig, case):
    c, s, call, tick = rig
    s["gate"].state = "open"
    if case == "other":
        c.cfg["additional_trackers"] = ["second"]
    if case == "unprotected":
        del c.cfg["blocking_sensor"]

    async def check(data):
        if case == "cancel":
            c.reset()
        if case == "changed":
            s["gate"] = NS(state="closed")
        if case == "obstacle":
            s["block"].state = "on"
        return True

    c.check_camera = check
    tick(5, other=0)
    tick(50, other=0)
    tick(55, other=0)
    call.assert_not_called()


@pytest.mark.parametrize(
    "reply,allowed",
    [
        (None, False),
        ({}, False),
        ({"vehicle_detected": False, "confidence": 0.1}, True),
        ({"vehicle_detected": False, "confidence": 0.5}, False),
        ({"vehicle_detected": True, "confidence": 0.05}, False),
        ({"vehicle_detected": "false", "confidence": 0}, False),
        ({"vehicle_detected": False, "confidence": float("nan")}, False),
    ],
)
def test_endpoint(rig, reply, allowed):
    c, s, call, tick = rig
    c.cfg.update(
        detection_endpoint="http://example.invalid",
        camera_entity="camera.gate",
        snapshot_on_close=False,
    )
    c.image = AsyncMock(return_value=b"frame")
    s["gate"].state = "open"
    with patch.object(geo, "async_get_clientsession") as session:
        response = session.return_value.post.return_value.__aenter__.return_value
        response.status = 200
        response.json = AsyncMock(
            return_value=reply, side_effect=TimeoutError if reply is None else None
        )
        tick(0)
        tick(55)
        tick(70)
    assert call.called == allowed


def test_forms():
    for initial in (True, False):
        cfg = form(initial)(
            {"gps_entity": "device_tracker.car", "cover_entity": "cover.gate"}
        )
        assert valid(cfg) and cfg["simulation"]
        for bad in (
            {"open_radius": 35, "close_radius": 30},
            {"home_lat": 1},
            {"time_start": "12:00"},
            {"detection_endpoint": "http://example.invalid"},
            {"allowed_plates": "ABC"},
            {"notify_service": "mobile-app"},
        ):
            assert not valid({**cfg, **bad})
        # Entries saved without the legacy radius key must not crash validation
        bare = {k: v for k, v in cfg.items() if k != "radius"}
        assert valid(bare) == valid({**bare, "open_radius": 25})
    assert in_window(time(1), "22:00", "05:00")
    assert not in_window(time(12), "22:00", "05:00")


def test_other_vehicle_returns_to_buffer(rig):
    c, s, call, tick = rig
    s["gate"].state = "open"
    c.cfg["additional_trackers"] = ["second"]
    tick(0, other=80)
    tick(55, other=50)
    assert tick(60, other=35)["reason"] == "other_vehicle_or_unknown"
    call.assert_not_called()


def test_plate_confirms_and_notifies(rig):
    c, s, call, tick = rig
    c.cfg.update(
        license_plate_entity="plate",
        allowed_plates="abc",
        notify_service="mobile_app_test",
        camera_entity="camera.gate",
    )
    tick(90)
    tick(15)
    s["plate"] = NS(state="ABC", last_changed=s["car"].last_updated)
    assert tick(3)["reason"] == "requested_open"
    assert call.call_count == 2
    assert call.call_args.args[2]["data"]["image"] == "/api/camera_proxy/camera.gate"
    assert not c.plate_ok(s["car"].last_updated)


def test_multiple_garages():
    hass = MagicMock()
    hass.data = {}
    hass.services.has_service.return_value = False
    hass.config_entries.async_forward_entry_setups = AsyncMock()
    hass.config_entries.async_unload_platforms = AsyncMock(return_value=True)
    entries = [NS(entry_id=str(i)) for i in range(2)]
    with patch.object(geo, "TeslaGarageGeoCoordinator") as ctor:
        for i, e in enumerate(entries):
            ctor.return_value = NS(
                cfg={"cover_entity": f"cover.gate{i}"},
                async_config_entry_first_refresh=AsyncMock(),
                save_training_image=AsyncMock(),
                reset=MagicMock(),
            )
            asyncio.run(geo.async_setup_entry(hass, e))
            hass.services.has_service.return_value = True
        save = hass.services.async_register.call_args.args[2]
        with pytest.raises(ValueError):
            asyncio.run(save(NS(data={})))
        asyncio.run(save(NS(data={"cover": "cover.gate1", "label": "test"})))
        ctor.return_value.save_training_image.assert_awaited_once_with("test")
        asyncio.run(geo.async_unload_entry(hass, entries[0]))
        hass.services.async_remove.assert_not_called()
        asyncio.run(geo.async_unload_entry(hass, entries[1]))
        hass.services.async_remove.assert_called_once()


def test_translated_forms():
    import json
    from pathlib import Path

    root = Path(geo.__file__).parent
    for name in ("strings.json", "translations/en.json", "translations/de.json"):
        labels = json.loads((root / name).read_text(encoding="utf-8"))
        for initial, section, step in [
            (True, "config", "user"),
            (False, "options", "init"),
        ]:
            assert set(labels[section]["step"][step]["data"]) == set(
                map(str, form(initial).schema)
            )


def test_camera_import(rig):
    c, _, _, _ = rig
    c.cfg["camera_entity"] = "camera.gate"

    async def executor(func, *args):
        return func(*args)

    c.hass.async_add_executor_job = executor
    with patch(
        "homeassistant.components.camera.async_get_image", new_callable=AsyncMock
    ) as get_image:
        get_image.return_value = NS(content=b"frame")
        assert asyncio.run(c.image()) == b"frame"
        get_image.assert_awaited_once_with(c.hass, "camera.gate", timeout=5)
