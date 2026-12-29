"""Config flow for Tesla Garage Geo."""

from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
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
        errors = {}
        if user_input is not None:
            if valid(user_input):
                self._async_abort_entries_match(
                    {CONF_COVER_ENTITY: user_input[CONF_COVER_ENTITY]}
                )
                return self.async_create_entry(
                    title="Tesla Garage Geo " + user_input[CONF_COVER_ENTITY],
                    data=user_input,
                )
            errors["base"] = "invalid_settings"
        return self.async_show_form(
            step_id="user", data_schema=form(True), errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return TeslaGarageGeoOptionsFlow()


class TeslaGarageGeoOptionsFlow(config_entries.OptionsFlowWithReload):
    async def async_step_init(self, user_input=None):
        current = self.config_entry.options or self.config_entry.data
        errors = {}
        if user_input is not None:
            if (
                valid(user_input)
                and user_input["cover_entity"] == current["cover_entity"]
            ):
                return self.async_create_entry(title="", data=user_input)
            errors["base"] = "invalid_settings"
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(form(False), current),
            errors=errors,
        )


def valid(cfg):
    inner = cfg.get("open_radius") or cfg.get("radius", DEFAULT_RADIUS)
    service = cfg.get("notify_service", "")
    return (
        cfg.get("close_radius", inner + 10) > inner
        and ("home_lat" in cfg) == ("home_lon" in cfg)
        and bool(cfg.get("time_start")) == bool(cfg.get("time_end"))
        and bool(cfg.get("license_plate_entity"))
        == bool(cfg.get("allowed_plates", "").strip())
        and (not cfg.get("detection_endpoint") or cfg.get("camera_entity") is not None)
        and cfg.get("uncertain_low", 0.35) < cfg.get("uncertain_high", 0.75)
        and (not service or service.replace("_", "").isalnum() and service.islower())
    )


def form(initial):
    return vol.Schema(
        {
            vol.Required(
                CONF_SOURCE, default=SOURCE_DEVICE_TRACKER
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[
                        {
                            "label": "Device Tracker / GPS Entity",
                            "value": SOURCE_DEVICE_TRACKER,
                        },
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
                selector.NumberSelectorConfig(min=-90, max=90, step="any", mode="box")
            ),
            vol.Optional(CONF_HOME_LON): selector.NumberSelector(
                selector.NumberSelectorConfig(min=-180, max=180, step="any", mode="box")
            ),
            vol.Required(CONF_RADIUS, default=DEFAULT_RADIUS): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=5, max=500, unit_of_measurement="m", mode="box"
                )
            ),
            vol.Optional(CONF_OPEN_RADIUS): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=5, max=500, unit_of_measurement="m", mode="box"
                )
            ),
            vol.Optional(CONF_CLOSE_RADIUS): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=5, max=500, unit_of_measurement="m", mode="box"
                )
            ),
            vol.Required(
                CONF_OPEN_DELAY, default=DEFAULT_OPEN_DELAY
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0, max=120, unit_of_measurement="s", mode="box"
                )
            ),
            vol.Required(
                CONF_CLOSE_DELAY, default=DEFAULT_CLOSE_DELAY
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0, max=300, unit_of_measurement="s", mode="box"
                )
            ),
            vol.Optional(CONF_TIME_START): selector.TimeSelector(),
            vol.Optional(CONF_TIME_END): selector.TimeSelector(),
            vol.Optional(
                CONF_REQUIRE_MOVING, default=False
            ): selector.BooleanSelector(),
            **(
                {
                    vol.Optional(
                        CONF_AUTO_CONTROL, default=True
                    ): selector.BooleanSelector()
                }
                if initial
                else {}
            ),
            # Safety
            vol.Optional(CONF_CAMERA_ENTITY): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="camera")
            ),
            vol.Optional(CONF_BLOCKING_SENSOR): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="binary_sensor")
            ),
            vol.Optional(
                CONF_SNAPSHOT_ON_CLOSE, default=True
            ): selector.BooleanSelector(),
            vol.Optional(CONF_DETECTION_ENDPOINT): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.URL)
            ),
            vol.Optional(
                CONF_DETECTION_THRESHOLD, default=DEFAULT_DETECTION_THRESHOLD
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=0.1, max=1.0, step=0.05, mode="slider"
                )
            ),
            vol.Optional("simulation", default=True): selector.BooleanSelector(),
            vol.Optional("additional_trackers"): selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain=["device_tracker", "sensor"], multiple=True
                )
            ),
            vol.Optional("notify_service"): selector.TextSelector(),
            # Active Learning
            vol.Optional(
                CONF_ACTIVE_LEARNING, default=False
            ): selector.BooleanSelector(),
            vol.Optional(
                CONF_UNCERTAIN_LOW, default=DEFAULT_UNCERTAIN_LOW
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(min=0.1, max=0.9, step=0.05, mode="box")
            ),
            vol.Optional(
                CONF_UNCERTAIN_HIGH, default=DEFAULT_UNCERTAIN_HIGH
            ): selector.NumberSelector(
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
