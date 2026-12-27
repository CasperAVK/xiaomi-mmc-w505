"""MMC-W505 custom integration."""
from homeassistant.const import CONF_ADDRESS
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN, PLATFORMS
from .coordinator import Thermometer


async def async_setup_entry(hass, entry):
    device = Thermometer(hass, entry.data[CONF_ADDRESS])
    await device.async_load()
    entry.runtime_data = device
    # Remove the obsolete v0.1.0 display sensor only; preserve all other
    # entity IDs and the per-device result store.
    registry = er.async_get(hass)
    old_id = registry.async_get_entity_id(
        "sensor", DOMAIN, f"{device.address}_temperature_display"
    )
    if old_id is not None:
        old = registry.async_get(old_id)
        if old is not None and old.config_entry_id == entry.entry_id:
            registry.async_remove(old_id)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    device.async_start()
    return True


async def async_unload_entry(hass, entry):
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    await entry.runtime_data.async_stop()
    return True
