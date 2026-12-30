"""MagentaTV One EPG - service registration and entry lifecycle."""
from datetime import datetime, timezone, timedelta
from pathlib import Path
import voluptuous as vol
from homeassistant.components.frontend import add_extra_js_url, remove_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from .const import DOMAIN, PLATFORMS, CARD_URL, DEFAULT_FEED
from .controller import Controller
from .model import schedule, guide_slice

ENTRY = {vol.Optional("entry_id"): cv.string}
async def async_setup(hass, config):
    hass.data.setdefault(DOMAIN, {})
    await hass.http.async_register_static_paths([StaticPathConfig("/magentatv_one_epg/static", str(Path(__file__).parent / "www"), False)])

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
                "programmes": schedule(ctl.coordinator.data.programmes, channel.xmltv_id, limit=call.data["limit"])}

    async def get_guide(call):
        ctl = controller(call)
        if ctl.coordinator is None:
            raise HomeAssistantError("EPG ist in den Integrationsoptionen deaktiviert.")
        if not ctl.coordinator.last_update_success or ctl.coordinator.data is None:
            raise HomeAssistantError("EPG-Daten noch nicht verfügbar. Quelle prüfen und in Kürze erneut versuchen.")
        now = datetime.now(timezone.utc)
        try:
            start = datetime.fromisoformat(call.data["start"].replace("Z", "+00:00")) if call.data.get("start") else now
            if start.tzinfo is None:
                raise ValueError()
            start = start.astimezone(timezone.utc)
            if not now - timedelta(hours=6) <= start <= now + timedelta(days=7):
                raise ValueError()
        except (ValueError, OverflowError):
            raise HomeAssistantError("Ungültiger EPG-Zeitbereich.")
        result = await hass.async_add_executor_job(guide_slice, ctl.coordinator.data, ctl.channels, start, call.data["hours"],
                             call.data["query"], call.data["offset"], call.data["limit"], call.data["mapped_only"])
        result.update(source="FreeEPG Deutschland" if ctl.feed_url == DEFAULT_FEED else "Eigene XMLTV-Quelle",
                      entry_id=ctl.entry.entry_id)
        return result

    hass.services.async_register(DOMAIN, "get_guide", get_guide, supports_response=SupportsResponse.ONLY,
        schema=vol.Schema({**ENTRY,
            vol.Optional("start"): cv.string,
            vol.Optional("hours", default=3): vol.All(vol.Coerce(int), vol.Range(min=1, max=12)),
            vol.Optional("query", default=""): vol.All(cv.string, vol.Length(max=100)),
            vol.Optional("offset", default=0): vol.All(vol.Coerce(int), vol.Range(min=0, max=4000)),
            vol.Optional("limit", default=24): vol.All(vol.Coerce(int), vol.Range(min=1, max=50)),
            vol.Optional("mapped_only", default=False): cv.boolean}))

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
    add_extra_js_url(hass, CARD_URL)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_reload))
    return True

async def async_unload_entry(hass, entry):
    if await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        hass.data[DOMAIN].pop(entry.entry_id, None)
        if not hass.data[DOMAIN]:
            remove_extra_js_url(hass, CARD_URL)
        return True
    return False

async def _reload(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)
