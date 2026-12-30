"""Delegate TV commands; fetch optional XMLTV asynchronously."""
import asyncio
from datetime import timedelta
import logging
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from .const import CONF_REMOTE, CONF_GUIDE, CONF_CHANNELS, CONF_FEED, CONF_ENTER, DEFAULT_GUIDE, DOMAIN, DEFAULT_FEED, CONF_ENABLE_EPG
from .model import MAX_XML, parse_channels, parse_keys, channel_keys, parse_catalog

_LOGGER = logging.getLogger(__name__)

class Controller:
    def __init__(self, hass, entry):
        self.hass = hass
        self.entry = entry
        values = {**entry.data, **entry.options}
        self.remote = values[CONF_REMOTE]
        self.guide_keys = parse_keys(values.get(CONF_GUIDE, DEFAULT_GUIDE))
        self.channels = parse_channels(values.get(CONF_CHANNELS, ""))
        self.confirm = values.get(CONF_ENTER, False)
        self.feed_url = values.get(CONF_FEED, "").strip() or DEFAULT_FEED
        self.feed_enabled = values.get(CONF_ENABLE_EPG, True)
        self.lock = asyncio.Lock()
        self.selected = None
        self.signal = f"{DOMAIN}_{entry.entry_id}_selected"
        self.coordinator = EPGCoordinator(hass, self.feed_url) if self.feed_enabled else None

    @property
    def available(self):
        state = self.hass.states.get(self.remote)
        return state is not None and state.state not in ("unknown", "unavailable") and self.hass.services.has_service("remote", "send_command")

    async def _send_unlocked(self, keys):
        if not self.available:
            raise HomeAssistantError("Android-TV-Fernbedienung nicht verfügbar")
        # Individual calls ensure predictable spacing, independent of driver.
        for index, key in enumerate(keys):
            if index:
                await asyncio.sleep(0.25)
            await self.hass.services.async_call(
                "remote", "send_command",
                {"entity_id": self.remote, "command": [key]}, blocking=True
            )

    async def send(self, keys, invalidate=False):
        async with self.lock:
            await self._send_unlocked(keys)
            if invalidate:
                self.selected = None
                async_dispatcher_send(self.hass, self.signal)

    async def tune(self, number):
        async with self.lock:
            # Unconfirmed request, not receiver feedback.
            self.selected = None
            try:
                await self._send_unlocked(channel_keys(number, self.confirm))
                self.selected = next((c for c in self.channels if c.number == number), None)
            finally:
                async_dispatcher_send(self.hass, self.signal)

class EPGCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, url):
        super().__init__(hass, _LOGGER, name=DOMAIN, update_interval=timedelta(hours=4) if url == DEFAULT_FEED else timedelta(minutes=30))
        self.url = url

    async def _async_update_data(self):
        try:
            session = async_get_clientsession(self.hass)
            async with asyncio.timeout(25):
                async with session.get(self.url) as response:
                    response.raise_for_status()
                    buffer = bytearray()
                    async for chunk in response.content.iter_chunked(65536):
                        buffer.extend(chunk)
                        if len(buffer) > MAX_XML:
                            raise ValueError("XMLTV-Datei zu groß")
            return await self.hass.async_add_executor_job(parse_catalog, bytes(buffer))
        except Exception as err:
            # Do not log full feed URLs, which may contain a private token.
            raise UpdateFailed(f"XMLTV-Abruf fehlgeschlagen ({type(err).__name__})") from None
