import io
import json
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import Mock
import observatory as o

NS = {"s": "http://www.w3.org/2000/svg"}
ROWS = json.loads(o.DATA.read_text())

class ObservatoryTests(unittest.TestCase):
    def test_snapshot_matches_generated_assets(self):
        for name, expected in o.outputs(ROWS).items():
            self.assertEqual((o.ROOT / "assets" / name).read_text(), expected)

    def test_svg_safety_and_accessibility(self):
        for name, data in o.outputs(ROWS).items():
            root = ET.fromstring(data)
            self.assertIsNotNone(root.find("s:title", NS))
            self.assertIsNotNone(root.find("s:desc", NS))
            self.assertEqual(root.attrib["role"], "img")
            for element in root.iter():
                self.assertNotIn(element.tag.split("}")[-1], {"script", "foreignObject", "image"})
                for key in element.attrib:
                    self.assertFalse(key.lower().startswith("on"))
                    self.assertNotIn("href", key)
            self.assertNotIn("http://", data.replace(NS["s"], ""))

    def test_eight_searchers_and_static_fallback(self):
        for animated in (False, True):
            root = ET.fromstring(o.swarm(animated))
            self.assertEqual(len(root.findall(".//s:g[@class='agent']", NS)), 8)
            self.assertEqual(len(root.findall(".//s:animateTransform", NS)), 8 if animated else 0)

    def test_evidence_labels_and_values(self):
        s = o.dashboard()
        for phrase in ("98%", "38%", "40.50 / 80", "5 of 6", "P3 refuted", "self-tested", "No radio"):
            self.assertIn(phrase, s)

    def test_network_uses_every_tip(self):
        root = ET.fromstring(o.network(ROWS))
        texts = [e.text for e in root.findall(".//s:text", NS)]
        for row in ROWS:
            self.assertIn(row["sha"][:12], texts)

    def test_reject_bad_rows(self):
        for rows in (ROWS[:-1], list(reversed(ROWS)), [dict(ROWS[0],sha="bogus")] + ROWS[1:]):
            with self.assertRaises(ValueError):
                o.validate(rows)

    def test_refresh_public_and_atomic_input(self):
        items = []
        for name, _, _ in o.PROJECTS:
            items += [{"private":False,"full_name":f"holland202/{name}"},{"name":"main","commit":{"sha":"a"*40}}]
        opener = Mock(side_effect=[io.BytesIO(json.dumps(i).encode()) for i in items])
        next_rows = o.refresh(ROWS, opener)
        self.assertTrue(all(row["sha"]=="a"*40 for row in next_rows))
        self.assertNotEqual(ROWS,next_rows)
        self.assertEqual(opener.call_count,12)
        self.assertTrue(all(call.args[0].full_url.startswith("https://api.github.com/repos/holland202/") for call in opener.call_args_list))

    def test_refresh_rejects_private_or_failure(self):
        opener = Mock(return_value=io.BytesIO(b'{"private":true}'))
        with self.assertRaises(ValueError):
            o.refresh(ROWS, opener)
        with self.assertRaises(OSError):
            o.refresh(ROWS, Mock(side_effect=OSError("offline")))

    def test_readme_keeps_3d_contributions_and_links(self):
        readme = (o.ROOT/"README.md").read_text()
        self.assertIn("profile-green-animate.svg", readme)
        for name in o.outputs(ROWS):
            self.assertIn("assets/"+name, readme)
        self.assertIn(o.K10, readme)
        self.assertIn("not an experimental replay", readme)

if __name__ == "__main__":
    unittest.main()
