"""Internet Archive OCR (D-182): printed pages as passages, the US public-domain rule, read from the
preserved Rice Holmes item (no network)."""

import unittest
from datetime import datetime, timezone
from pathlib import Path

from GraphRevised.adapters import archive_texts as a
from GraphRevised.adapters.sources import open_source

BASE = Path(__file__).resolve().parents[1]
TEXT = BASE / "phase-9-source" / "archive-architectofroman0000tric.searchtext.txt.gz"
NOW = datetime(2026, 11, 25, tzinfo=timezone.utc)


class RuleTests(unittest.TestCase):
    def test_old_enough_and_open(self):
        reason = a.public_domain_reason({"identifier": "x", "date": "1928-01-01"}, "OXFORD 1928", NOW)
        self.assertIn("public domain in the USA", reason)

    def test_too_recent(self):
        with self.assertRaises(ValueError):
            a.public_domain_reason({"identifier": "x", "date": "1931"}, "1931", NOW)

    def test_lending_copy(self):
        with self.assertRaises(ValueError):
            a.public_domain_reason({"identifier": "x", "date": "1900", "access-restricted-item": "true"}, "1900", NOW)

    def test_year_must_be_on_the_title_pages(self):
        with self.assertRaises(ValueError):
            a.public_domain_reason({"identifier": "x", "date": "1928"}, "no year here", NOW)


@unittest.skipUnless(TEXT.exists(), "the preserved Rice Holmes item is not here")
class HolmesTests(unittest.TestCase):
    def setUp(self):
        self.source = open_source({"type": "archive-ocr", "text": TEXT.relative_to(BASE).as_posix(),
                                   "author": "T. Rice Holmes", "title": "The Architect of the Roman Empire"}, BASE)

    def test_printed_pages_in_order(self):
        refs = self.source.refs(None)
        numbers = [int(r) for r in refs]
        self.assertEqual(numbers, sorted(numbers))
        self.assertTrue({"153", "154", "155"} <= set(refs))

    def test_page_153_is_the_fleets(self):
        o = self.source.observation("153")
        self.assertIn("Twenty thousand legionaries", o["passageText"])
        self.assertNotIn("BETWEEN OCTAVIAN AND ANTONY 153", o["passageText"])  # the running header is left out
        self.assertIn("uncorrected OCR", o["editorialNotes"][0])
        self.assertIn("public domain in the USA", o["rights"])


class DjvuTests(unittest.TestCase):
    """An older item's DjVu text layer, read page by page (D-185)."""

    def test_pages_and_lines(self):
        xml = (b'<?xml version="1.0"?><DjVuXML><BODY>'
               b'<OBJECT><HIDDENTEXT><LINE><WORD>LIBER</WORD><WORD>VI</WORD></LINE>'
               b'<LINE><WORD>Actium</WORD><WORD>ubi</WORD></LINE></HIDDENTEXT></OBJECT>'
               b'<OBJECT><HIDDENTEXT><LINE><WORD>secunda</WORD></LINE></HIDDENTEXT></OBJECT></BODY></DjVuXML>')
        self.assertEqual(a._djvu_pages(xml), [["LIBER VI", "Actium ubi"], ["secunda"]])

    def test_language_codes(self):
        self.assertEqual(a._language("lat"), "la")
        self.assertEqual(a._language(["eng"]), "en")
        self.assertEqual(a._language(None), "en")


if __name__ == "__main__":
    unittest.main()
