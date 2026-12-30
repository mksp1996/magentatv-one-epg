"""EPG for the last requested mapped channel, not actual playback."""
from datetime import timedelta, datetime, timezone
from homeassistant.components.sensor import SensorEntity
from homeassistant.core import callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.event import async_track_time_interval
from .const import DOMAIN
from .entity import MagentaEntity
from .model import schedule

async def async_setup_entry(hass, entry, async_add_entities):
    ctl = hass.data[DOMAIN][entry.entry_id]
    if ctl.coordinator and ctl.channels:
        async_add_entities([ProgrammeSensor(ctl)])

class ProgrammeSensor(MagentaEntity, SensorEntity):
    def __init__(self, ctl):
        super().__init__(ctl, "programme", "Programmübersicht", "mdi:calendar-clock")

    @property
    def available(self):
        return self.ctl.coordinator.last_update_success and self.ctl.coordinator.data is not None

    def _programmes(self):
        selected = self.ctl.selected
        if not selected or not self.ctl.coordinator.data:
            return []
        return schedule(self.ctl.coordinator.data, selected.xmltv_id)

    @property
    def native_value(self):
        now = datetime.now(timezone.utc)
        current = next((p for p in self._programmes()
                        if datetime.fromisoformat(p["start"]) <= now < datetime.fromisoformat(p["stop"])), None)
        return current["title"] if current else None

    @property
    def extra_state_attributes(self):
        return {"sender": self.ctl.selected.name if self.ctl.selected else None,
                "programme": self._programmes(), "quelle": "XMLTV", "sender_bestaetigt": False}

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(async_dispatcher_connect(self.hass, self.ctl.signal, self._changed))
        self.async_on_remove(self.ctl.coordinator.async_add_listener(self._changed))
        self.async_on_remove(async_track_time_interval(self.hass, self._changed, timedelta(seconds=30)))
        # Feed failure does not prevent remote buttons from working.
        await self.ctl.coordinator.async_request_refresh()

    @callback
    def _changed(self, now=None):
        self.async_write_ha_state()
