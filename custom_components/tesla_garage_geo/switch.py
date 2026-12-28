"""Persistent control switch."""

from homeassistant.components.switch import SwitchEntity

from .const import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([TeslaGarageGeoSwitch(hass.data[DOMAIN][entry.entry_id], entry)])


class TeslaGarageGeoSwitch(SwitchEntity):
    _attr_should_poll = False

    def __init__(self, coordinator, entry):
        self.coordinator = coordinator
        self._entry = entry
        self._attr_name = f"{entry.title} Auto Control"
        self._attr_unique_id = f"{entry.entry_id}_auto_control"

    @property
    def is_on(self):
        return self.coordinator.enabled

    def _set(self, enabled):
        self.coordinator.enabled = enabled
        self.coordinator.reset()
        self.hass.config_entries.async_update_entry(
            self._entry, data={**self._entry.data, "auto_control": enabled}
        )
        self.async_write_ha_state()

    async def async_turn_on(self, **kwargs):
        self._set(True)

    async def async_turn_off(self, **kwargs):
        self._set(False)
