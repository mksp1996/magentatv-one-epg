"""MagentaTV One EPG - service registration and entry lifecycle."""
import voluptuous as vol
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from .const import DOMAIN, PLATFORMS
from .controller import Controller
from .model import schedule

ENTRY = {vol.Optional("entry_id"): cv.string}
async def async_setup(hass, config):
    hass.data.setdefault(DOMAIN, {})

    def controller(call):
        entries = hass.data[DOMAIN]
        entry_id = call.data.get("entry_id")
        if entry_id is None and len(entries) == 1:
            return next(iter(entries.values()))
        if entry_id in entries:
            return entries[entry_id]
        raise HomeAssistantError("MagentaTV-Integration nicht eindeutig. entry_id angeben.")

    async def open_guide(call):
        ctl = controller(call)
        await ctl.send(ctl.guide_keys)

    async def tune(call):
        await controller(call).tune(call.data["number"])

    async def get_schedule(call):
        ctl = controller(call)
        channel = next((x for x in ctl.channels if x.number == call.data["number"]), None)
        if channel is None or not channel.xmltv_id:
            raise HomeAssistantError("Sender ohne XMLTV-Zuordnung")
        if not ctl.coordinator or not ctl.coordinator.last_update_success or ctl.coordinator.data is None:
            raise HomeAssistantError("Keine aktuellen XMLTV-Daten verfügbar")
        return {"channel": channel.name, "number": channel.number,
                "programmes": schedule(ctl.coordinator.data, channel.xmltv_id, limit=call.data["limit"])}

    hass.services.async_register(DOMAIN, "open_guide", open_guide, schema=vol.Schema(ENTRY))
    hass.services.async_register(DOMAIN, "tune", tune, schema=vol.Schema({**ENTRY,
        vol.Required("number"): vol.All(vol.Coerce(int), vol.Range(min=1, max=9999))}))
    hass.services.async_register(DOMAIN, "get_schedule", get_schedule, supports_response=SupportsResponse.ONLY,
        schema=vol.Schema({**ENTRY, vol.Required("number"): vol.All(vol.Coerce(int), vol.Range(min=1, max=9999)),
                          vol.Optional("limit", default=8): vol.All(vol.Coerce(int), vol.Range(min=1, max=48))}))
    return True

async def async_setup_entry(hass, entry):
    ctl = Controller(hass, entry)
    hass.data[DOMAIN][entry.entry_id] = ctl
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_reload))
    return True

async def async_unload_entry(hass, entry):
    if await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        hass.data[DOMAIN].pop(entry.entry_id, None)
        return True
    return False

async def _reload(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)
