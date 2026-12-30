DOMAIN = "magentatv_one_epg"
PLATFORMS = ["button", "select", "sensor"]
CONF_REMOTE = "remote_entity"
CONF_GUIDE = "guide_keys"
CONF_CHANNELS = "channels"
CONF_FEED = "xmltv_url"
CONF_ENTER = "confirm_channel"
DEFAULT_GUIDE = "GUIDE"
KEYS = {
    "guide": ("EPG öffnen", "mdi:television-guide", None),
    "live": ("Live-TV", "mdi:television", "TV"),
    "up": ("Hoch", "mdi:chevron-up", "DPAD_UP"),
    "down": ("Runter", "mdi:chevron-down", "DPAD_DOWN"),
    "left": ("Links", "mdi:chevron-left", "DPAD_LEFT"),
    "right": ("Rechts", "mdi:chevron-right", "DPAD_RIGHT"),
    "ok": ("OK", "mdi:checkbox-blank-circle-outline", "DPAD_CENTER"),
    "back": ("Zurück", "mdi:arrow-u-left-top", "BACK"),
    "home": ("Home", "mdi:home", "HOME"),
    "info": ("Sendungsinfo", "mdi:information-outline", "INFO"),
    "next": ("Sender weiter", "mdi:skip-next", "CHANNEL_UP"),
    "previous": ("Sender zurück", "mdi:skip-previous", "CHANNEL_DOWN"),
}

CONF_ENABLE_EPG = "enable_epg"
DEFAULT_FEED = "https://www.free-epg.de/api/epg/de.xml.gz"
CARD_URL = "/magentatv_one_epg/static/epg-card.js?v=0.2.0"
