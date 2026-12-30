"""Shared entity metadata and remote state updates."""
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.event import async_track_state_change_event
from .const import DOMAIN

class MagentaEntity(Entity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, ctl, key, name, icon):
        self.ctl = ctl
        self._attr_unique_id = f"{ctl.entry.entry_id}_{key}"
        self._attr_name = name
        self._attr_icon = icon
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, ctl.entry.entry_id)},
            name=ctl.entry.title, manufacturer="Telekom", model="MagentaTV One (2. Generation)"
        )

    @property
    def available(self):
        return self.ctl.available

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(async_track_state_change_event(self.hass, [self.ctl.remote], self._remote_changed))

    async def _remote_changed(self, event):
        self.async_write_ha_state()
