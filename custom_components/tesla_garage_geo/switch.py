"""Switch for enabling/disabling auto control."""
from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import Entity

from .const import DOMAIN, CONF_AUTO_CONTROL


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities):
    async_add_entities([TeslaGarageGeoSwitch(hass, entry)])


class TeslaGarageGeoSwitch(SwitchEntity):
    """Enable/disable automatic garage control."""

    def __init__(self, hass, entry):
        self.hass = hass
        self._entry = entry
        self._attr_name = "Tesla Garage Auto Control"
        self._attr_unique_id = f"{entry.entry_id}_auto_control"
        self._is_on = entry.data.get(CONF_AUTO_CONTROL, True)

    @property
    def is_on(self) -> bool:
        return self._is_on

    async def async_turn_on(self, **kwargs):
        self._is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs):
        self._is_on = False
        self.async_write_ha_state()
