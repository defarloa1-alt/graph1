"""The frontier ledger (D-193, 58 §5 phase 1): offline, from plain rows."""

from __future__ import annotations

import unittest

import json
import tempfile
from pathlib import Path

from GraphRevised.discovery.frontier_ledger import build, load_demand, load_frontier, reason
from GraphRevised.proposals.registry import load_registry

FRONTIER = {
    "leafAtMost": 2,
    "expected": {
        "Person": [
            {"predicate": "born", "side": "subject", "words": "birth"},
            {"predicate": "childOf", "side": "subject", "words": "parents"},
        ],
        "Event": [{"predicate": "participatedIn", "side": "object", "words": "participants"}],
    },
    "skipKinds": ["Type"],
}


def entity(id_, label, kind, status="proposed"):
    return {"id": id_, "label": label, "kind": kind, "status": status}


def claim(predicate, subject, object_=None, status="accepted", category="factual"):
    return {"predicate": predicate, "subject": subject, "object": object_, "status": status, "category": category}


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.entities = [
            entity("chr:entity:sextus", "Sextus Pompey", "Person"),
            entity("chr:entity:antony", "Mark Antony", "Person"),
            entity("chr:entity:actium", "Battle of Actium", "Event"),
            entity("chr:entity:depicted:plutarch:the-flight", "the flight", "Event"),
            entity("chr:entity:trireme", "trireme", "Type"),
        ]
        self.claims = [
            claim("born", "chr:entity:antony"),
            claim("childOf", "chr:entity:antony", None, status="proposed"),
            claim("participatedIn", "chr:entity:antony", "chr:entity:actium"),
            claim("participatedIn", "chr:entity:antony", "chr:entity:actium", status="proposed"),
            claim("diedAt", "chr:entity:sextus", None, category="imaginative"),
        ]
        self.triples = [
            ("chr:entity:work-dio", {"class": "unknownEntity", "subject_id": "chr:entity:sextus", "object_id": ""}),
            ("chr:entity:work-dio", {"class": "unknownEntity", "subject_id": "", "object_id": "chr:entity:sextus"}),
            ("chr:entity:work-plutarch", {"class": "newPredicate", "subject_id": "chr:entity:sextus", "object_id": ""}),
            ("chr:entity:work-plutarch", {"class": "near", "subject_id": "chr:entity:sextus", "object_id": "chr:entity:antony"}),
            ("chr:entity:work-plutarch", {"class": "existingVoice", "subject_id": "chr:entity:antony", "object_id": ""}),
        ]
        self.works = {"chr:entity:work-dio": "Roman History", "chr:entity:work-plutarch": "Life of Antony"}
        self.rows = {r.id: r for r in build(self.entities, self.claims, self.triples, FRONTIER, self.works,
                                            {"chr:entity:antony": ["wikidata"]})}

    def test_depicted_events_and_skipped_kinds_are_left_out(self):
        self.assertNotIn("chr:entity:depicted:plutarch:the-flight", self.rows)
        self.assertNotIn("chr:entity:trireme", self.rows)

    def test_gaps_and_unaccepted_come_from_the_expectations(self):
        sextus, antony = self.rows["chr:entity:sextus"], self.rows["chr:entity:antony"]
        self.assertEqual(sextus.gaps, ["birth", "parents"])
        self.assertEqual(antony.gaps, [])
        self.assertEqual(antony.unaccepted, ["parents"])
        self.assertEqual(self.rows["chr:entity:actium"].gaps, [])  # participants, on the object side

    def test_imaginative_claims_never_count_or_fill_a_gap(self):
        sextus = self.rows["chr:entity:sextus"]
        self.assertEqual(sextus.facts, 0)
        self.assertEqual(sextus.imaginative, 1)

    def test_leads_by_class_and_source_and_ready_relations(self):
        sextus = self.rows["chr:entity:sextus"]
        self.assertEqual(sextus.leads, {"unknownEntity": 2, "newPredicate": 1})
        self.assertEqual(sextus.lead_sources, {"Roman History": 2, "Life of Antony": 1})
        self.assertEqual(sextus.ready, 1)
        self.assertEqual(self.rows["chr:entity:antony"].leads, {})  # an existing voice is no lead

    def test_a_leaf_is_few_facts_not_a_gap(self):
        self.assertTrue(self.rows["chr:entity:sextus"].leaf)
        self.assertFalse(self.rows["chr:entity:antony"].leaf)  # 4 facts, though parents are not accepted

    def test_leaves_rank_first_and_material_breaks_ties(self):
        self.assertEqual(self.rows["chr:entity:sextus"].rank, 1)
        self.assertGreater(self.rows["chr:entity:antony"].rank, self.rows["chr:entity:actium"].rank)

    def test_the_reason_is_words(self):
        text = self.rows["chr:entity:sextus"].reason
        self.assertEqual(text, "0 facts; no birth or parents; 3 leads in Roman History and Life of Antony; "
                               "1 indexed relation ready to draft; 1 imaginative, not counted; no authority record")
        self.assertIn("parents proposed, not accepted", reason(self.rows["chr:entity:antony"]))


class DemandTests(unittest.TestCase):
    def test_demand_is_counted_worded_and_breaks_ties(self):
        entities = [entity("chr:entity:a", "A", "Place"), entity("chr:entity:b", "B", "Place")]
        rows = {r.id: r for r in build(entities, [], [], FRONTIER, demand={"chr:entity:b": {"open": 4, "expand": 1}})}
        self.assertEqual((rows["chr:entity:b"].opened, rows["chr:entity:b"].expanded), (4, 1))
        self.assertIn("readers opened it 4 times and expanded it 1", rows["chr:entity:b"].reason)
        self.assertLess(rows["chr:entity:b"].rank, rows["chr:entity:a"].rank)

    def test_a_missing_file_is_no_demand_and_a_wrong_file_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(load_demand(Path(d) / "reader-demand.json"), {})
            good, bad = Path(d) / "good.json", Path(d) / "bad.json"
            good.write_text(json.dumps({"kind": "reader-demand", "version": 1, "entities": {"x": {"open": 1, "expand": 0}}}))
            bad.write_text(json.dumps({"kind": "something-else"}))
            self.assertEqual(load_demand(good), {"x": {"open": 1, "expand": 0}})
            with self.assertRaises(ValueError):
                load_demand(bad)


class FrontierFileTests(unittest.TestCase):
    def test_each_expectation_is_a_current_predicate_on_an_allowed_side(self):
        frontier, registry = load_frontier(), load_registry()
        for kind, items in frontier["expected"].items():
            self.assertIn(kind, registry.entity_kinds, kind)
            for item in items:
                definition = registry.get(item["predicate"])
                self.assertIsNotNone(definition, item["predicate"])
                kinds = definition.subject_kinds if item["side"] == "subject" else definition.object_kinds
                self.assertIn(kind, kinds, f"{kind} {item['side']} of {item['predicate']}")
                self.assertTrue(item["words"])
        for kind in frontier["skipKinds"]:
            self.assertIn(kind, registry.entity_kinds)


if __name__ == "__main__":
    unittest.main()
