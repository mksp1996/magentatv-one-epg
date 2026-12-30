import gzip
import importlib.util
import sys
import unittest
from pathlib import Path
from datetime import datetime, timezone

path = Path(__file__).resolve().parents[1] / "custom_components/magentatv_one_epg/model.py"
spec = importlib.util.spec_from_file_location("epg_model", path)
model = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = model
spec.loader.exec_module(model)

NOW = datetime(2026, 12, 30, 19, 0, tzinfo=timezone.utc)
XML = b"""<?xml version="1.0"?>
<!DOCTYPE tv SYSTEM "xmltv.dtd">
<tv>
 <programme channel="a" start="20261230200000 +0100" stop="20261230201500 +0100"><title lang="de">Nachrichten</title></programme>
 <programme channel="a" start="20261230201500 +0100" stop="20261230210000 +0100"><title>Film</title></programme>
 <programme channel="a" start="20261230190000 +0100" stop="20261230200000 +0100"><title>Vorbei</title></programme>
 <programme channel="z" start="20261230200000 +0100" stop="20261230210000 +0100"><title>Anderer Sender</title></programme>
 <programme channel="a" start="broken" stop="20261230210000 +0100"><title>Fehler</title></programme>
</tv>"""

class ModelTests(unittest.TestCase):
    def test_channels(self):
        channels = model.parse_channels("2 | ZDF | z\n# Kommentar\n1 | ARD | a\n3 | Ohne EPG | ")
        self.assertEqual([x.number for x in channels], [1, 2, 3])
        self.assertEqual(channels[2].xmltv_id, "")
    def test_duplicates(self):
        for text in ("1 | A | a\n1 | B | b", "1 | A | a\n2 | A | b", "0 | A | a", "1|A"):
            with self.assertRaises(ValueError):
                model.parse_channels(text)
    def test_remote_keys(self):
        self.assertEqual(model.parse_keys("guide, dpad_up"), ["GUIDE", "DPAD_UP"])
        self.assertEqual(model.channel_keys(12, True), ["1", "2", "ENTER"])
        self.assertEqual(model.channel_keys(9, False), ["9"])
        with self.assertRaises(ValueError):
            model.parse_keys("shell command")
    def test_url(self):
        for url in ("", "https://example.com/guide.xml.gz", "http://192.168.1.2/epg.xml"):
            model.validate_url(url)
        for url in ("file:///etc/passwd", "https://user:password@example.com/feed", "https://"):
            with self.assertRaises(ValueError):
                model.validate_url(url)
    def test_xml_and_gzip(self):
        for raw in (XML, gzip.compress(XML)):
            data = model.parse_xmltv(raw, {"a"}, NOW)
            self.assertEqual([p["title"] for p in data["a"]], ["Nachrichten", "Film"])
            self.assertEqual(data["a"][0]["start"], NOW.isoformat())
            self.assertEqual(len(model.schedule(data, "a", NOW, 1)), 1)
    def test_reject_dtd(self):
        with self.assertRaises(ValueError):
            model.parse_xmltv(b'<!DOCTYPE tv [<!ENTITY x "x">]><tv/>', {"a"}, NOW)
    def test_reject_large_gzip(self):
        old = model.MAX_XML
        try:
            model.MAX_XML = 256
            with self.assertRaises(ValueError):
                model.parse_xmltv(gzip.compress(b"x" * 1000), {"a"}, NOW)
        finally:
            model.MAX_XML = old
    def test_time(self):
        self.assertEqual(model.parse_time("20261230190000 +0000"), NOW)
        self.assertEqual(model.parse_time("20261230200000 +0100"), NOW)
        self.assertEqual(model.parse_time("20261230190000"), NOW)

class GuideTests(unittest.TestCase):
    def setUp(self):
        raw = XML.replace(b"<tv>", b'<tv><channel id="a"><display-name>Das Erste HD</display-name></channel><channel id="z"><display-name>ZDF</display-name></channel>')
        self.data = model.parse_catalog(gzip.compress(raw), NOW)
    def test_auto_catalog_without_mapping(self):
        self.assertEqual(self.data.channels["a"], "Das Erste HD")
        guide = model.guide_slice(self.data, [], NOW, 3)
        self.assertEqual([x["name"] for x in guide["rows"]], ["Das Erste HD", "ZDF"])
        self.assertIsNone(guide["rows"][0]["number"])
        self.assertEqual([x["title"] for x in guide["rows"][0]["programmes"]], ["Nachrichten", "Film"])
    def test_mapping_and_search(self):
        channels = model.parse_channels("12 | ZDF | z")
        guide = model.guide_slice(self.data, channels, NOW, 3, mapped_only=True)
        self.assertEqual(guide["rows"][0]["number"], 12)
        self.assertEqual(guide["total"], 1)
        self.assertEqual(model.guide_slice(self.data, [], NOW, 3, query="ZDF")["total"], 1)
    def test_pagination(self):
        self.assertEqual(model.guide_slice(self.data, [], NOW, 3, offset=1, limit=1)["rows"][0]["id"], "z")
    def test_window_excludes_ended_programmes(self):
        from datetime import timedelta
        guide = model.guide_slice(self.data, [], NOW + timedelta(minutes=15), 1)
        self.assertEqual([x["title"] for x in guide["rows"][0]["programmes"]], ["Film"])
    def test_empty_feed_fails(self):
        with self.assertRaises(ValueError):
            model.parse_catalog(b"<tv/>", NOW)
    def test_reject_unsafe_dtd(self):
        with self.assertRaises(ValueError):
            model.parse_catalog(b'<!DOCTYPE tv [<!ENTITY x "x">]><tv/>', NOW)

if __name__ == "__main__":
    unittest.main()
