"""Config flow for Tesla Garage Geo."""
from __future__ import annotations

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector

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
    CONF_SOURCE,
    CONF_TIME_END,
    CONF_TIME_START,
    CONF_UNCERTAIN_HIGH,
    CONF_UNCERTAIN_LOW,
    DEFAULT_CLOSE_DELAY,
    DEFAULT_DETECTION_THRESHOLD,
    DEFAULT_OPEN_DELAY,
    DEFAULT_RADIUS,
    DEFAULT_UNCERTAIN_HIGH,
    DEFAULT_UNCERTAIN_LOW,
    DOMAIN,
    SOURCE_DEVICE_TRACKER,
    SOURCE_TESLALOGGER,
    SOURCE_TESSIE,
)

class TeslaGarageGeoConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Tesla Garage Geo."""

    VERSION = 1

    async def async_step_user(self, user_input=None) -> FlowResult:
        """Handle the initial step."""
        if user_input is not None:
            return self.async_create_entry(title="Tesla Garage Geo", data=user_input)

        schema = vol.Schema(
            {
                vol.Required(CONF_SOURCE, default=SOURCE_DEVICE_TRACKER): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=[
                            {"label": "Device Tracker / GPS Entity", "value": SOURCE_DEVICE_TRACKER},
                            {"label": "TeslaLogger", "value": SOURCE_TESLALOGGER},
                            {"label": "Tessie", "value": SOURCE_TESSIE},
                        ]
                    )
                ),
                vol.Required(CONF_GPS_ENTITY): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain=["device_tracker", "sensor"])
                ),
                vol.Required(CONF_COVER_ENTITY): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="cover")
                ),
                vol.Optional(CONF_HOME_LAT): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=-90, max=90, step=0.000001, mode="box")
                ),
                vol.Optional(CONF_HOME_LON): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=-180, max=180, step=0.000001, mode="box")
                ),
                vol.Required(CONF_RADIUS, default=DEFAULT_RADIUS): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=5, max=500, unit_of_measurement="m", mode="box")
                ),
                vol.Optional(CONF_OPEN_RADIUS): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=5, max=500, unit_of_measurement="m", mode="box")
                ),
                vol.Optional(CONF_CLOSE_RADIUS): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=5, max=500, unit_of_measurement="m", mode="box")
                ),
                vol.Required(CONF_OPEN_DELAY, default=DEFAULT_OPEN_DELAY): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=0, max=120, unit_of_measurement="s", mode="box")
                ),
                vol.Required(CONF_CLOSE_DELAY, default=DEFAULT_CLOSE_DELAY): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=0, max=300, unit_of_measurement="s", mode="box")
                ),
                vol.Optional(CONF_TIME_START): selector.TimeSelector(),
                vol.Optional(CONF_TIME_END): selector.TimeSelector(),
                vol.Optional(CONF_REQUIRE_MOVING, default=False): selector.BooleanSelector(),
                vol.Optional(CONF_AUTO_CONTROL, default=True): selector.BooleanSelector(),
                # Safety
                vol.Optional(CONF_CAMERA_ENTITY): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="camera")
                ),
                vol.Optional(CONF_BLOCKING_SENSOR): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="binary_sensor")
                ),
                vol.Optional(CONF_SNAPSHOT_ON_CLOSE, default=True): selector.BooleanSelector(),
                vol.Optional(CONF_DETECTION_ENDPOINT): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.URL)
                ),
                vol.Optional(CONF_DETECTION_THRESHOLD, default=DEFAULT_DETECTION_THRESHOLD): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=0.1, max=1.0, step=0.05, mode="slider")
                ),
                vol.Optional(CONF_REQUIRE_ALL_CLEAR, default=False): selector.BooleanSelector(),
                # Active Learning
                vol.Optional(CONF_ACTIVE_LEARNING, default=True): selector.BooleanSelector(),
                vol.Optional(CONF_UNCERTAIN_LOW, default=DEFAULT_UNCERTAIN_LOW): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=0.1, max=0.9, step=0.05, mode="box")
                ),
                vol.Optional(CONF_UNCERTAIN_HIGH, default=DEFAULT_UNCERTAIN_HIGH): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=0.2, max=0.95, step=0.05, mode="box")
                ),
                # License plate
                vol.Optional(CONF_LICENSE_PLATE_ENTITY): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain=["sensor", "text"])
                ),
                vol.Optional(CONF_ALLOWED_PLATES): selector.TextSelector(
                    selector.TextSelectorConfig(multiline=True)
                ),
            }
        )

        return self.async_show_form(step_id="user", data_schema=schema)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return TeslaGarageGeoOptionsFlow(config_entry)


class TeslaGarageGeoOptionsFlow(config_entries.OptionsFlow):
    """Handle options."""

    def __init__(self, config_entry):
        self.config_entry = config_entry

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        return self.async_show_form(step_id="init", data_schema=vol.Schema({}))
