"""Journey diagnostics."""

from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(
        [
            GarageSensor(hass.data[DOMAIN][entry.entry_id], entry, key)
            for key in ("distance", "direction", "last_decision")
        ]
    )


class GarageSensor(CoordinatorEntity, SensorEntity):
    def __init__(self, coordinator, entry, key):
        super().__init__(coordinator)
        self.key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_name = f"{entry.title} {key.replace('_', ' ')}"
        if key == "distance":
            self._attr_native_unit_of_measurement = "m"
            self._attr_device_class = "distance"

    @property
    def native_value(self):
        return self.coordinator.data.get(self.key)
