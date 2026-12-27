"""Shared entity base."""
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.device_registry import DeviceInfo

from .const import DOMAIN


class ThermometerEntity(Entity):
    _attr_should_poll = False
    _attr_has_entity_name = True

    def __init__(self, thermometer, key, platform):
        self.thermometer = thermometer
        self.key = key
        self._attr_unique_id = f"{thermometer.address}_{key}"
        # Deterministic suggested entity IDs for dashboard YAML. HA can add
        # a numeric suffix if an ID is already in use.
        self.entity_id = f"{platform}.{DOMAIN}_{thermometer.suffix}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, thermometer.address)},
            manufacturer="Miaomiaoce / Xiaomi",
            model="MMC-W505",
            name=thermometer.name,
        )

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(self.thermometer.async_subscribe(self.async_write_ha_state))
