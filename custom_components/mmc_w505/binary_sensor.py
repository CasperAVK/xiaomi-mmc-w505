"""Session visibility and connection status."""
from homeassistant.components.binary_sensor import BinarySensorEntity, BinarySensorDeviceClass
from homeassistant.helpers.entity import EntityCategory

from .const import PROFILES
from .entity import ThermometerEntity


async def async_setup_entry(hass, entry, async_add_entities):
    t = entry.runtime_data
    entities = [ThermometerBinary(t, key) for key in
                ("measurement_active", "connected", "result_fresh", "result_recent")]
    entities.extend(ThermometerBinary(t, key, p) for p in PROFILES
                    for key in ("result_fresh", "result_recent"))
    async_add_entities(entities)


class ThermometerBinary(ThermometerEntity, BinarySensorEntity):
    def __init__(self, thermometer, key, profile=None):
        self.profile = profile
        self.base_key = key
        super().__init__(thermometer, key if profile is None else f"p{profile}_{key}", "binary_sensor")
        if key == "connected":
            self._attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        else:
            self._attr_icon = "mdi:thermometer"

    @property
    def is_on(self):
        t = self.thermometer
        return {"measurement_active": t.model.active,
                "connected": t.connected,
                "result_fresh": t.result_fresh(self.profile),
                "result_recent": t.result_recent(self.profile)}[self.base_key]
