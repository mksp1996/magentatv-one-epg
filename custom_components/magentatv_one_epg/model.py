"""Pure data handling, independent of Home Assistant."""
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from io import BytesIO
import gzip
import re
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

MAX_XML = 30 * 1024 * 1024
MAX_CHANNELS = 300
KEY_RE = re.compile(r"(?:[A-Z][A-Z0-9_]*|[0-9])\Z")
TIME_RE = re.compile(r"(\d{14})(?:\s*([+-]\d{4}|Z))?\Z")

@dataclass(frozen=True)
class Channel:
    number: int
    name: str
    xmltv_id: str

def parse_channels(raw: str) -> list[Channel]:
    result = []
    names, numbers = set(), set()
    for line in raw.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = [part.strip() for part in line.split("|")]
        if len(parts) != 3 or not parts[0].isascii() or not parts[0].isdigit():
            raise ValueError("Format: Nummer | Name | XMLTV-ID")
        number = int(parts[0])
        name, xmltv_id = parts[1:]
        if not 1 <= number <= 9999 or not name or len(name) > 100 or len(xmltv_id) > 200:
            raise ValueError("Ungültige Senderdaten")
        if name in names or number in numbers:
            raise ValueError("Sendernamen und Nummern müssen eindeutig sein")
        names.add(name)
        numbers.add(number)
        result.append(Channel(number, name, xmltv_id))
        if len(result) > MAX_CHANNELS:
            raise ValueError("Zu viele Sender")
    return sorted(result, key=lambda x: x.number)

def parse_keys(raw: str) -> list[str]:
    keys = [key.strip().upper() for key in raw.split(",")]
    if not 1 <= len(keys) <= 12 or not all(KEY_RE.fullmatch(key) for key in keys):
        raise ValueError("Ungültige Tastenfolge")
    return keys

def validate_url(url: str) -> None:
    if not url:
        return
    parsed = urlsplit(url)
    if parsed.scheme not in ("https", "http") or not parsed.hostname or parsed.username or parsed.password or parsed.fragment:
        raise ValueError("HTTP(S)-URL ohne Zugangsdaten erforderlich")

def channel_keys(number: int, confirm: bool) -> list[str]:
    if not 1 <= number <= 9999:
        raise ValueError("Ungültige Sendernummer")
    return list(str(number)) + (["ENTER"] if confirm else [])

def parse_time(raw: str) -> datetime:
    match = TIME_RE.fullmatch(raw.strip())
    if not match:
        raise ValueError("Ungültige XMLTV-Zeit")
    stamp, offset = match.groups()
    zone = "+0000" if offset in (None, "Z") else offset
    return datetime.strptime(stamp + zone, "%Y%m%d%H%M%S%z").astimezone(timezone.utc)

def parse_xmltv(raw: bytes, ids: set[str], now: datetime | None = None) -> dict:
    if len(raw) > MAX_XML:
        raise ValueError("XMLTV-Datei zu groß")
    if raw.startswith(b"\x1f\x8b"):
        with gzip.GzipFile(fileobj=BytesIO(raw)) as stream:
            raw = stream.read(MAX_XML + 1)
    if len(raw) > MAX_XML:
        raise ValueError("XMLTV-Datei zu groß")
    # Accept only the standard, harmless external XMLTV DTD declaration;
    # strip it before parsing, and reject any other DTD/entity declarations.
    raw = re.sub(rb'''<!DOCTYPE\s+tv\s+SYSTEM\s+(?:"xmltv\.dtd"|'xmltv\.dtd')\s*>''', b"", raw, count=1)
    upper = raw.replace(b"\x00", b"").upper()
    if b"<!DOCTYPE" in upper or b"<!ENTITY" in upper:
        raise ValueError("XMLTV mit DTD/Entities wird nicht unterstützt")
    root = ET.fromstring(raw)
    if root.tag != "tv":
        raise ValueError("Kein XMLTV-Dokument")
    now = now or datetime.now(timezone.utc)
    result = {key: [] for key in ids}
    for item in root.iterfind("programme"):
        key = item.get("channel")
        if key not in result:
            continue
        try:
            start = parse_time(item.attrib["start"])
            stop = parse_time(item.attrib["stop"])
        except (KeyError, ValueError):
            continue
        if stop <= now or start > now + timedelta(days=7) or stop <= start:
            continue
        titles = item.findall("title")
        title = next((t.text for t in titles if t.get("lang") in ("de", "deu") and t.text), None)
        title = title or next((t.text for t in titles if t.text), "Unbekannt")
        result[key].append({"title": (title.strip() or "Unbekannt")[:250], "start": start.isoformat(), "stop": stop.isoformat()})
    return {key: sorted(items, key=lambda item: item["start"]) for key, items in result.items()}

def schedule(data: dict, xmltv_id: str, now: datetime | None = None, limit: int = 8) -> list[dict]:
    now = now or datetime.now(timezone.utc)
    return [dict(item) for item in data.get(xmltv_id, [])
            if datetime.fromisoformat(item["stop"]) > now][:limit]
