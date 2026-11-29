"""Wikisource text pages (D-182): chapters as book.chapter passages, the public-domain notice kept,
read from the preserved Eutropius page (no network)."""

import unittest
from pathlib import Path

from GraphRevised.adapters import wikisource_texts as w
from GraphRevised.adapters.sources import open_source

BASE = Path(__file__).resolve().parents[1]
PAGES = sorted((BASE / "phase-9-source").glob("wikisource-en-abridgement-of-roman-history-book-vii-r*.json"))
PAGES = [p for p in PAGES if not p.name.endswith(".metadata.json")]


class RomanTests(unittest.TestCase):
    def test_numerals(self):
        self.assertEqual([w.roman(n) for n in ("I", "IV", "VII", "XIX", "XXIII", "12", "Notes")],
                         [1, 4, 7, 19, 23, 12, None])


@unittest.skipUnless(PAGES, "the preserved Eutropius page is not here")
class EutropiusTests(unittest.TestCase):
    def setUp(self):
        self.source = open_source({"type": "wikisource-text", "pages": [PAGES[-1].relative_to(BASE).as_posix()],
                                   "books": ["7"], "author": "Eutropius", "title": "Abridgement of Roman History",
                                   "translator": "John Selby Watson"}, BASE)

    def test_chapters_are_book_dot_chapter(self):
        refs = self.source.refs(None)
        self.assertIn("7.7", refs)
        self.assertEqual(refs[0], "7.1")
        self.assertEqual(self.source.refs("7.6-7.7"), ["7.6", "7.7"])

    def test_observation_keeps_text_and_rights(self):
        o = self.source.observation("7.7")
        self.assertIn("sea-fight at Actium", o["passageText"])
        self.assertIn("public domain", o["rights"])
        self.assertEqual(o["sourceSystem"], "Wikisource")
        self.assertEqual(o["translator"], "John Selby Watson")
        self.assertTrue(o["id"].startswith("chr:observation:wikisource:en:eutropius-"))

    def test_navigation_is_not_a_passage(self):
        self.assertFalse(any(" - II - III" in self.source.observation(r)["passageText"] for r in self.source.refs(None)))


class MarkedChapterTests(unittest.TestCase):
    """Latin Wikisource marks chapters "[n]" in the text, not with headings (D-185)."""

    def test_chapters_by_marks(self):
        html = ('<div class="mw-parser-output"><h3>LIBER SEXTUS ( i - xii )</h3>'
                '<p>[18] Caesar Siciliam recepit et multa alia fecit.</p>'
                '<p>[19] Antonius uero postquam Araxim transmisit, uix rediit.</p>'
                '<p>2 inde in Graeciam transiit iussitque Pompeium uenire.</p></div>')
        chapters = w.parse_chapters(html)
        self.assertEqual(sorted(chapters), [18, 19])
        self.assertTrue(chapters[19].startswith("Antonius uero"))
        self.assertIn("2 inde in Graeciam", chapters[19])


OROSIUS = Path(__file__).resolve().parents[1] / "phase-9-source" / "wikisource-la-historiae-adversum-paganos-vi-r135525.json"


@unittest.skipUnless(OROSIUS.exists(), "the preserved Orosius book VI is not here")
class OrosiusTests(unittest.TestCase):
    def test_actium_chapter_and_the_ruling_as_rights(self):
        edition = w.load_edition([OROSIUS], ["6"], author="Orosius", title="Historiae adversum paganos")
        self.assertEqual(len(edition.all_refs()), 22)
        o = w.passage_observation(edition, "6.19")
        self.assertIn("Actium", o["passageText"])
        self.assertEqual(o["language"], "la")
        self.assertIn("ruling by the curator", o["rights"])


if __name__ == "__main__":
    unittest.main()
