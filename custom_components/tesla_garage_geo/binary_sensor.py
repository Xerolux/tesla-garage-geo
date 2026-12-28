"""Binary sensor for Tesla Garage Geo."""

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([TeslaGarageGeoBinarySensor(coordinator, entry)])


class TeslaGarageGeoBinarySensor(CoordinatorEntity, BinarySensorEntity):
    """Binary sensor that is on when the car is within the configured radius."""

    def __init__(self, coordinator, entry):
        super().__init__(coordinator)
        self._entry = entry
        self._attr_name = f"{entry.title} Near Garage"
        self._attr_unique_id = f"{entry.entry_id}_near_garage"
        self._attr_device_class = "presence"

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.data.get("near_home", False)

    @property
    def extra_state_attributes(self):
        return {
            **self.coordinator.data,
            "radius": self.coordinator.cfg.get("open_radius")
            or self.coordinator.cfg.get("radius", 30),
        }
