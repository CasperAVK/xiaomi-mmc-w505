"""Live stream and stored measurement results."""
from datetime import datetime, timezone
from homeassistant.components.sensor import SensorEntity, SensorDeviceClass
from homeassistant.const import UnitOfTemperature, UnitOfTime, SIGNAL_STRENGTH_DECIBELS_MILLIWATT, PERCENTAGE
from homeassistant.helpers.entity import EntityCategory

from .const import PROFILES
from .entity import ThermometerEntity

TEMPS = {"temperature_live", "temperature_fast", "temperature_full", "temperature_result"}
TIMES = {"fast_time", "full_time", "measurement_time"}
RESULT_KEYS = (
    "temperature_fast", "temperature_full", "temperature_result",
    "measurement_type", "fast_time", "full_time", "measurement_time",
)
KEYS = (
    "temperature_live", "temperature_fast", "temperature_full",
    "temperature_result", "measurement_type", "measurement_status", "fast_time", "full_time",
    "measurement_time", "elapsed", "remaining", "progress", "rssi", "proxy",
    "profile", "profile_name", "result_profile", "result_profile_name",
)


def stamp(value):
    return datetime.fromtimestamp(value, tz=timezone.utc) if value is not None else None


def profile_label(value):
    return f"P{value}" if value in PROFILES else None


async def async_setup_entry(hass, entry, async_add_entities):
    t = entry.runtime_data
    entities = [ThermometerSensor(t, key) for key in KEYS]
    entities.extend(ThermometerSensor(t, key, p) for p in PROFILES for key in RESULT_KEYS)
    async_add_entities(entities)


class ThermometerSensor(ThermometerEntity, SensorEntity):
    def __init__(self, thermometer, key, profile=None):
        self.profile = profile
        self.base_key = key
        super().__init__(thermometer, key if profile is None else f"p{profile}_{key}", "sensor")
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
        elif key in ("profile", "profile_name", "result_profile", "result_profile_name"):
            self._attr_icon = "mdi:account"
        else:
            self._attr_icon = "mdi:information-outline"

    @property
    def native_value(self):
        t = self.thermometer
        m, r = t.model, t.model.result_for(self.profile)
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
            "profile": profile_label(m.profile),
            "profile_name": t.profile_name(m.profile),
            "result_profile": profile_label(r.profile),
            "result_profile_name": t.profile_name(r.profile),
        }[self.base_key]

    @property
    def extra_state_attributes(self):
        if self.base_key != "temperature_result":
            return None
        t = self.thermometer
        result = t.model.result_for(self.profile)
        profile = self.profile if self.profile is not None else result.profile
        return {
            "fast_temperature": result.fast,
            "fast_time": stamp(result.fast_time),
            "full_temperature": result.full,
            "full_time": stamp(result.full_time),
            "measurement_type": result.kind,
            "measurement_time": stamp(result.timestamp),
            "profile": profile_label(profile),
            "profile_name": t.profile_name(profile),
            "fast_profile": profile_label(result.fast_profile),
            "full_profile": profile_label(result.full_profile),
        }
