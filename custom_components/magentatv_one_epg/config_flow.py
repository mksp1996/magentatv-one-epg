"""Configuration and editable settings."""
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector
from .const import DOMAIN, CONF_REMOTE, CONF_GUIDE, CONF_CHANNELS, CONF_FEED, CONF_ENTER, DEFAULT_GUIDE, CONF_ENABLE_EPG
from .model import parse_channels, parse_keys, validate_url

def schema(values):
    return vol.Schema({
        vol.Required(CONF_REMOTE, **({"default": values[CONF_REMOTE]} if values.get(CONF_REMOTE) else {})):
            selector.EntitySelector(selector.EntitySelectorConfig(domain="remote", integration="androidtv_remote")),
        vol.Required(CONF_GUIDE, default=values.get(CONF_GUIDE, DEFAULT_GUIDE)): str,
        vol.Optional(CONF_CHANNELS, default=values.get(CONF_CHANNELS, "")):
            selector.TextSelector(selector.TextSelectorConfig(multiline=True)),
        vol.Required(CONF_ENABLE_EPG, default=values.get(CONF_ENABLE_EPG, True)): bool,
        vol.Optional(CONF_FEED, default=values.get(CONF_FEED, "")): str,
        vol.Required(CONF_ENTER, default=values.get(CONF_ENTER, False)): bool,
    })

def validate(data):
    errors = {}
    for key, validator in ((CONF_GUIDE, parse_keys), (CONF_CHANNELS, parse_channels), (CONF_FEED, validate_url)):
        try:
            validator(data.get(key, "").strip())
        except ValueError:
            errors[key] = "invalid_" + key
    return errors

class MagentaTVConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            errors = validate(user_input)
            if not errors:
                await self.async_set_unique_id(user_input[CONF_REMOTE])
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title="MagentaTV One EPG", data=user_input)
        return self.async_show_form(step_id="user", data_schema=schema(user_input or {}), errors=errors)

    @staticmethod
    def async_get_options_flow(config_entry):
        return MagentaTVOptionsFlow()

class MagentaTVOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        errors = {}
        values = {**self.config_entry.data, **self.config_entry.options}
        if user_input is not None:
            errors = validate(user_input)
            if user_input[CONF_REMOTE] != values[CONF_REMOTE]:
                errors[CONF_REMOTE] = "remote_fixed"
            if not errors:
                return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(step_id="init", data_schema=schema(user_input or values), errors=errors)
