"""Smoke test with HA core and its real state machine. No hardware."""

import asyncio
from types import MappingProxyType

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from custom_components.tesla_garage_geo import DOMAIN, TeslaGarageGeoCoordinator
from custom_components.tesla_garage_geo.config_flow import form


def test_core(tmp_path):
    async def run():
        hass = HomeAssistant(str(tmp_path))
        cfg = form(True)(
            {
                "gps_entity": "device_tracker.car",
                "cover_entity": "cover.gate",
                "open_delay": 0,
                "home_lat": 0,
                "home_lon": 0,
            }
        )
        entry = ConfigEntry(
            domain=DOMAIN,
            title="Garage",
            data=cfg,
            options={},
            version=1,
            minor_version=1,
            source="user",
            unique_id=None,
            subentries_data=[],
            discovery_keys=MappingProxyType({}),
        )
        c = TeslaGarageGeoCoordinator(hass, entry)
        hass.states.async_set("cover.gate", "closed")
        await c.async_refresh()
        assert c.data["reason"] == "invalid_or_stale_gps"
        for lat, reason in [
            (0.001, "baseline"),
            (0.0001, "awaiting_confirmation"),
            (0.00005, "would_open"),
            (0, "steady"),
        ]:
            hass.states.async_set(
                "device_tracker.car",
                "home",
                {"latitude": lat, "longitude": 0, "gps_accuracy": 2},
            )
            await c.async_refresh()
            assert c.data["reason"] == reason
        await c.async_shutdown()

    asyncio.run(run())
