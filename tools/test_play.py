"""Public listing parser and offline Google Play snapshot checks."""
import gzip
import json
from pathlib import Path
import tempfile
import unittest

if __package__:
    from . import play
else:
    import play


def fixture():
    item = [None] * 16
    item[0] = ["com.example.real", 7]
    item[1] = [None, 2, [512,512], [None, None, "https://play-lh.googleusercontent.com/random"]]
    item[3] = " Пример \u202e "
    item[5] = "Головоломки"
    item[10] = [None] * 4 + [[None, None, play.DETAIL + item[0][0]]]
    item[13] = [None, "Description should never be copied"]
    item[14] = "Example"
    item[15] = "10\u00a0000\u00a0000+"
    return item


class PublicPages(unittest.TestCase):
    def test_extract_only_facts(self):
        html = ("AF_initDataCallback({key: 'ds:5', hash: '8', data:"
                + json.dumps([[fixture()]]) + ", sideChannel: {}});")
        blocks = list(play.data_blocks(html))
        (n, record), = list(play.cards(blocks))
        self.assertEqual(n, 10000000)
        self.assertEqual(record, {
            "id": "com.example.real", "name": "Пример",
            "source": "Google Play", "category": "Games", "author":"Example",
            "icon": "https://play-lh.googleusercontent.com/random=s144",
            "url": "https://play.google.com/store/apps/details?id=com.example.real",
            "summary": "10 млн+ скачиваний"
        })

    def test_mismatch_and_untrusted_fields(self):
        item = fixture()
        item[10][4][2] = play.DETAIL + "com.example.different"
        self.assertEqual([], list(play.cards(item)))
        item = fixture()
        item[0][0] = "com.example.real&redirect=other"
        item[10][4][2] = play.DETAIL + item[0][0]
        self.assertEqual([], list(play.cards(item)))
        item = fixture()
        item[1][3][2] = "https://play-lh.googleusercontent.com.bad.invalid/pic.png"
        item[15] = "250M"
        (_, record), = list(play.cards(item))
        self.assertNotIn("icon", record)
        self.assertNotIn("summary", record)

    def test_detail_identity(self):
        data = {"@type":"SoftwareApplication","name":"Real",
                "url":play.BASE + play.DETAIL + "com.example.real",
                "author":{"name":"Example"},"image":"https://play-lh.googleusercontent.com/img",
                "applicationCategory":"COMMUNICATION"}
        html = '<script type="application/ld+json">' + json.dumps(data) + '</script>'
        self.assertIsNone(play.detail(html, "com.example.other", []))
        _, item = play.detail(html, "com.example.real", [])
        self.assertEqual("Communication", item["category"])
        self.assertNotIn("summary", item)

    def test_offline_never_needs_network(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            (folder / "test.html.gz").write_bytes(gzip.compress(b"cached page"))
            pages = play.Pages(folder, True)
            self.assertEqual(pages.get("test","unused"), "cached page")
            self.assertEqual(pages.get("missing","unused"), "")


class Snapshot(unittest.TestCase):
    def test_real_catalog(self):
        seen = set()
        with gzip.open(play.OUT,"rt",encoding="utf-8") as file:
            for line in file:
                record = json.loads(line)
                pid = record["id"]
                self.assertNotIn(pid,seen)
                self.assertIsNotNone(play.PKG.fullmatch(pid))
                self.assertTrue(record["name"].strip())
                self.assertEqual(record["source"],"Google Play")
                self.assertEqual(record["url"],play.BASE + play.DETAIL + pid)
                self.assertNotIn("apk",record)
                if "icon" in record:
                    self.assertIsNotNone(play.ICON.fullmatch(record["icon"].removesuffix("=s144")))
                seen.add(pid)
        self.assertGreaterEqual(len(seen),4200)
        self.assertTrue(set(play.FEATURED[:12]).issubset(seen))


if __name__ == "__main__":
    unittest.main()
