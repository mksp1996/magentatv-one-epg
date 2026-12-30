"""Remote control buttons."""
from homeassistant.components.button import ButtonEntity
from .const import DOMAIN, KEYS
from .entity import MagentaEntity

async def async_setup_entry(hass, entry, async_add_entities):
    ctl = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([MagentaButton(ctl, key, meta) for key, meta in KEYS.items()])

class MagentaButton(MagentaEntity, ButtonEntity):
    def __init__(self, ctl, key, meta):
        name, icon, command = meta
        super().__init__(ctl, key, name, icon)
        self.command = command
        self.invalidate = key in ("next", "previous", "ok", "live", "home")

    async def async_press(self):
        await self.ctl.send([self.command] if self.command else self.ctl.guide_keys, invalidate=self.invalidate)
