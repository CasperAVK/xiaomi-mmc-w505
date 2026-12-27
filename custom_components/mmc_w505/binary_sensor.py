"""Session visibility and connection status."""
from homeassistant.components.binary_sensor import BinarySensorEntity, BinarySensorDeviceClass
from homeassistant.helpers.entity import EntityCategory

from .entity import ThermometerEntity

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([ThermometerBinary(entry.runtime_data, key)
                        for key in ("measurement_active", "connected", "result_fresh")])


class ThermometerBinary(ThermometerEntity, BinarySensorEntity):
    def __init__(self, thermometer, key):
        super().__init__(thermometer, key, "binary_sensor")
        if key == "connected":
            self._attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        else:
            self._attr_icon = "mdi:thermometer"

    @property
    def is_on(self):
        t = self.thermometer
        return {"measurement_active": t.model.active,
                "connected": t.connected, "result_fresh": t.fresh}[self.key]
