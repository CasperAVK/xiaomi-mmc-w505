"""Automatically discover Xiaomi MMC-W505; manual MAC is a fallback."""
import re
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.components import bluetooth
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import callback

from .const import DOMAIN, PROFILES
from .parser import is_model


def normalize(value):
    clean = re.sub(r"[:-]", "", value.strip()).upper()
    if not re.fullmatch(r"[0-9A-F]{12}", clean):
        return None
    return ":".join(clean[i:i+2] for i in range(0, 12, 2))


class MMCW505ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self):
        self.address = None

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return MMCW505OptionsFlow()

    def _create(self):
        return self.async_create_entry(
            title=f"MMC-W505 {self.address[-5:].replace(':', '')}",
            data={CONF_ADDRESS: self.address},
        )

    async def async_step_bluetooth(self, discovery_info):
        if not is_model(discovery_info.service_data):
            return self.async_abort(reason="not_supported")
        self.address = discovery_info.address.upper()
        await self.async_set_unique_id(self.address)
        self._abort_if_unique_id_configured()
        self.context["title_placeholders"] = {"name": f"MMC-W505 {self.address[-5:]}"}
        return await self.async_step_confirm()

    async def async_step_confirm(self, user_input=None):
        if user_input is not None:
            return self._create()
        return self.async_show_form(step_id="confirm", description_placeholders={"address": self.address})

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            self.address = normalize(user_input[CONF_ADDRESS])
            if self.address:
                await self.async_set_unique_id(self.address)
                self._abort_if_unique_id_configured()
                return self._create()
            errors["address"] = "invalid_address"
        configured = {e.unique_id for e in self._async_current_entries()}
        found = [i.address.upper() for i in bluetooth.async_discovered_service_info(self.hass, False)
                 if is_model(i.service_data) and i.address.upper() not in configured]
        field = vol.Required(CONF_ADDRESS, default=found[0]) if found else vol.Required(CONF_ADDRESS)
        return self.async_show_form(step_id="user", data_schema=vol.Schema({field: str}), errors=errors,
                                    description_placeholders={"found": ", ".join(sorted(set(found))) or "—"})


class MMCW505OptionsFlow(config_entries.OptionsFlow):
    """Assign names to the three verified profiles, per thermometer."""

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            options = dict(self.config_entry.options)
            for p in PROFILES:
                key = f"p{p}_name"
                options[key] = user_input.get(key, "").strip() or f"P{p}"
            return self.async_create_entry(title="", data=options)
        schema = vol.Schema({
            vol.Optional(f"p{p}_name", default=self.config_entry.options.get(
                f"p{p}_name", f"P{p}")): str
            for p in PROFILES
        })
        return self.async_show_form(step_id="init", data_schema=schema)
