"""Doc 57 §4.5: a reader that drafts no claims says why, and the reason travels with its output. Offline."""
import unittest

from GraphRevised.proposals.historiography import HistoriographyOutput
from GraphRevised.proposals.passage_reader import (SYSTEM_PROMPT, HistoriographyLensOutput, LensReaderOutput,
                                                    ReaderOutput, from_lens_output)


class EmptyReasonTests(unittest.TestCase):
    def test_every_reader_output_has_the_field(self):
        for model in (ReaderOutput, LensReaderOutput, HistoriographyLensOutput):
            self.assertIn("empty_reason", model.model_fields, model.__name__)

    def test_the_rules_ask_for_it(self):
        self.assertIn("empty_reason", SYSTEM_PROMPT)

    def test_a_lens_reading_keeps_its_reason(self):
        lens = LensReaderOutput(claims=[], unresolved_mentions=[], notes=[], depicted_events=[], predicate_needs=[],
                                empty_reason="The passage concerns 32 BC; the inquiry is the battle.")
        self.assertEqual(from_lens_output(lens, {}).empty_reason, "The passage concerns 32 BC; the inquiry is the battle.")
        modern = HistoriographyLensOutput(claims=[], historiography=HistoriographyOutput(
            questions=[], positions=[], holdings=[], receptions=[]), empty_reason="No in-scope entity is named.")
        self.assertEqual(from_lens_output(modern, {}).empty_reason, "No in-scope entity is named.")

    def test_an_older_output_without_it_reads_as_empty(self):
        self.assertEqual(ReaderOutput(claims=[], unresolved_mentions=[], notes=[], periods=[]).empty_reason, "")


if __name__ == "__main__":
    unittest.main()
