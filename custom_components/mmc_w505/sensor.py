"""Live stream and stored measurement results."""
from datetime import datetime, timezone
from homeassistant.components.sensor import SensorEntity, SensorDeviceClass
from homeassistant.const import UnitOfTemperature, UnitOfTime, SIGNAL_STRENGTH_DECIBELS_MILLIWATT, PERCENTAGE
from homeassistant.helpers.entity import EntityCategory

from .entity import ThermometerEntity

TEMPS = {"temperature_live", "temperature_fast", "temperature_full", "temperature_result"}
TIMES = {"fast_time", "full_time", "measurement_time"}
KEYS = (
    "temperature_live", "temperature_fast", "temperature_full",
    "temperature_result", "measurement_type", "measurement_status", "fast_time", "full_time",
    "measurement_time", "elapsed", "remaining", "progress", "rssi", "proxy",
)


def stamp(value):
    return datetime.fromtimestamp(value, tz=timezone.utc) if value is not None else None


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([ThermometerSensor(entry.runtime_data, key) for key in KEYS])


class ThermometerSensor(ThermometerEntity, SensorEntity):
    def __init__(self, thermometer, key):
        super().__init__(thermometer, key, "sensor")
        if key in TEMPS:
            self._attr_device_class = SensorDeviceClass.TEMPERATURE
            self._attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
            self._attr_suggested_display_precision = 2
            self._attr_icon = "mdi:thermometer"
        elif key in TIMES:
            self._attr_device_class = SensorDeviceClass.TIMESTAMP
            self._attr_icon = "mdi:clock-outline"
        elif key in ("elapsed", "remaining"):
            self._attr_device_class = SensorDeviceClass.DURATION
            self._attr_native_unit_of_measurement = UnitOfTime.SECONDS
        elif key == "progress":
            self._attr_native_unit_of_measurement = PERCENTAGE
            self._attr_icon = "mdi:progress-clock"
        elif key == "rssi":
            self._attr_device_class = SensorDeviceClass.SIGNAL_STRENGTH
            self._attr_native_unit_of_measurement = SIGNAL_STRENGTH_DECIBELS_MILLIWATT
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        elif key == "proxy":
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
            self._attr_icon = "mdi:bluetooth-connect"
        else:
            self._attr_icon = "mdi:information-outline"

    @property
    def native_value(self):
        t = self.thermometer
        m, r = t.model, t.model.results
        return {
            "temperature_live": m.live if m.active and t.connected else None,
            "temperature_fast": r.fast,
            "temperature_full": r.full,
            "temperature_result": r.latest,
            "measurement_type": r.kind,
            "measurement_status": m.status,
            "fast_time": stamp(r.fast_time),
            "full_time": stamp(r.full_time),
            "measurement_time": stamp(r.timestamp),
            "elapsed": m.elapsed,
            "remaining": m.remaining,
            "progress": m.progress,
            "rssi": t.rssi,
            "proxy": t.source,
        }[self.key]

    @property
    def extra_state_attributes(self):
        if self.key != "temperature_result":
            return None
        result = self.thermometer.model.results
        return {
            "fast_temperature": result.fast,
            "fast_time": stamp(result.fast_time),
            "full_temperature": result.full,
            "full_time": stamp(result.full_time),
            "measurement_type": result.kind,
            "measurement_time": stamp(result.timestamp),
        }
