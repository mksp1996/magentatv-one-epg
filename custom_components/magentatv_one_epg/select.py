"""Source selection using configured logical channel numbers."""
from homeassistant.components.select import SelectEntity
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from .const import DOMAIN
from .entity import MagentaEntity

async def async_setup_entry(hass, entry, async_add_entities):
    ctl = hass.data[DOMAIN][entry.entry_id]
    if ctl.channels:
        async_add_entities([ChannelSelect(ctl)])

class ChannelSelect(MagentaEntity, SelectEntity):
    def __init__(self, ctl):
        super().__init__(ctl, "channel", "Sender (zuletzt gewählt)", "mdi:television-classic")
        self._attr_options = [c.name for c in ctl.channels]

    @property
    def current_option(self):
        return self.ctl.selected.name if self.ctl.selected else None

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(async_dispatcher_connect(self.hass, self.ctl.signal, self._changed))

    @callback
    def _changed(self):
        self.async_write_ha_state()

    async def async_select_option(self, option):
        channel = next((c for c in self.ctl.channels if c.name == option), None)
        if not channel:
            raise HomeAssistantError("Sender unbekannt")
        await self.ctl.tune(channel.number)
