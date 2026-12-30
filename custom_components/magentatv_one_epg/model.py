"""Pure data handling, independent of Home Assistant."""
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from io import BytesIO
import gzip
import re
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

MAX_XML = 64 * 1024 * 1024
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

# Avoid putting thousands of programmes in the HA state machine/recorder.
# The dashboard asks for a small slice of this in-memory catalogue.
@dataclass(frozen=True)
class GuideData:
    channels: dict
    programmes: dict

def parse_catalog(raw: bytes, now: datetime | None = None) -> GuideData:
    """Parse feed metadata and current/future programmes; bound input and output."""
    if len(raw) > MAX_XML:
        raise ValueError("XMLTV-Datei zu groß")
    if raw.startswith(b"\x1f\x8b"):
        with gzip.GzipFile(fileobj=BytesIO(raw)) as stream:
            raw = stream.read(MAX_XML + 1)
    if len(raw) > MAX_XML:
        raise ValueError("XMLTV-Datei zu groß")
    raw = re.sub(rb'''<!DOCTYPE\s+tv\s+SYSTEM\s+(?:"xmltv\.dtd"|'xmltv\.dtd')\s*>''', b"", raw, count=1)
    upper = raw.replace(b"\x00", b"").upper()
    if b"<!DOCTYPE" in upper or b"<!ENTITY" in upper:
        raise ValueError("XMLTV mit DTD/Entities wird nicht unterstützt")
    del upper
    now = now or datetime.now(timezone.utc)
    channels, programmes = {}, {}
    root = None
    depth = 0
    count = 0
    for event, elem in ET.iterparse(BytesIO(raw), events=("start","end")):
        if event == "start":
            depth += 1
            if root is None:
                root = elem
                if root.tag != "tv":
                    raise ValueError("Kein XMLTV-Dokument")
            continue
        if depth == 2:
            if elem.tag == "channel":
                key = (elem.get("id") or "").strip()
                name = next((t.text.strip() for t in elem.findall("display-name") if t.text and t.text.strip()), key)
                if key and len(key) <= 200 and len(channels) < 4000:
                    channels[key] = name[:100]
            elif elem.tag == "programme":
                key = elem.get("channel")
                try:
                    start, stop = parse_time(elem.attrib["start"]), parse_time(elem.attrib["stop"])
                except (KeyError, ValueError):
                    start = stop = None
                if (key and len(key) <= 200 and start and stop and start < stop
                        and stop > now - timedelta(hours=6) and start < now + timedelta(days=7)
                        and count < 180000):
                    texts = elem.findall("title")
                    title = next((t.text for t in texts if t.get("lang") in ("de","deu") and t.text), None)
                    title = title or next((t.text for t in texts if t.text), "Unbekannt")
                    desc = elem.findtext("desc") or ""
                    category = elem.findtext("category") or ""
                    programmes.setdefault(key, []).append({
                        "title": (title.strip() or "Unbekannt")[:250],
                        "start": start.isoformat(), "stop": stop.isoformat(),
                        "description": desc.strip()[:400], "category": category.strip()[:80],
                    })
                    count += 1
            root.remove(elem)
        depth -= 1
    if not programmes:
        raise ValueError("Keine aktuellen Programme in der XMLTV-Quelle")
    programmes = {key: sorted(items, key=lambda x:x["start"]) for key, items in programmes.items()}
    for key in programmes:
        channels.setdefault(key, key)
    return GuideData(channels, programmes)

def _norm(name: str) -> str:
    return "".join(c for c in name.casefold() if c.isalnum()).removesuffix("hd")

PREFERRED = ["daserste", "ard", "zdf", "rtl", "sat1", "prosieben", "vox", "rtl2", "kabeleins",
             "3sat", "arte", "superrtl", "zdfneo", "phoenix", "ntv", "welt", "dmax",
             "n24doku", "tele5", "sport1", "eurosport1", "kika"]

def guide_slice(data: GuideData, mapped: list[Channel], start: datetime, hours: int,
                query: str = "", offset: int = 0, limit: int = 24, mapped_only: bool = False) -> dict:
    end = start + timedelta(hours=hours)
    mapping = {}
    for c in mapped:
        if c.xmltv_id:
            mapping[c.xmltv_id] = c
        else:
            matches = [key for key, name in data.channels.items() if _norm(name) == _norm(c.name)]
            if len(matches) == 1:
                mapping[matches[0]] = c
    query = query.strip().casefold()
    keys = [key for key in data.channels if key in data.programmes or key in mapping]
    keys.extend(key for key in mapping if key not in keys)
    def rank(key):
        if key in mapping:
            return (0, mapping[key].number, "")
        name = data.channels.get(key, key)
        norm = _norm(name)
        return (1, PREFERRED.index(norm) if norm in PREFERRED else len(PREFERRED), name.casefold())
    keys = [key for key in keys if (not mapped_only or key in mapping)
            and (not query or query in data.channels.get(key,key).casefold() or query in key.casefold()
                 or (key in mapping and query in mapping[key].name.casefold()))]
    keys.sort(key=rank)
    rows = []
    for key in keys[offset:offset+limit]:
        ch = mapping.get(key)
        programmes = [p for p in data.programmes.get(key, [])
                      if datetime.fromisoformat(p["start"]) < end
                      and datetime.fromisoformat(p["stop"]) > start][:100]
        rows.append({"id": key, "name": ch.name if ch else data.channels.get(key,key),
                     "number": ch.number if ch else None, "programmes": programmes})
    return {"start": start.isoformat(), "end": end.isoformat(), "rows": rows, "total": len(keys),
            "offset": offset, "mapped_count": len(mapping)}
