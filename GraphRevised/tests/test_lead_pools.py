"""Lead pools (D-193, 58 §5 phase 2): offline, from plain triples."""

from __future__ import annotations

import unittest
from collections import Counter

from GraphRevised.discovery.matcher import name_key
from GraphRevised.discovery.lead_pools import cover, flag, is_ambiguous, mentions, pool, proper_name
from GraphRevised.proposals.registry import load_registry

DIO, PLUT = "chr:entity:cassius-dio-roman-history", "chr:entity:plutarch-life-of-antony"
WORKS = {DIO: "Roman History", PLUT: "Life of Antony"}


def t(ref, s, p, o, s_id="", o_id="", cls="unknownEntity", q="a quotation"):
    return {"ref": ref, "subject_name": s, "subject_id": s_id, "predicate": p, "object_name": o, "object_id": o_id,
            "quotation": q, "class": cls}


TRIPLES = [
    (DIO, t("50.3.1", "Titius", "defectedTo", "Caesar", o_id="chr:entity:augustus", q="Titius and Plancus")),
    (DIO, t("50.13.5", "Marcus Titius", "defectedTo", "Caesar", o_id="chr:entity:augustus")),
    (DIO, t("50.9.2", "Crassus", "heldPosition", "consul")),
    (DIO, t("51.4.3", "Crassus", "participatedIn", "Actium", o_id="chr:entity:battle-of-actium")),
    (DIO, t("50.2.6", "the consuls", "defectedTo", "Antony", o_id="chr:entity:mark-antony")),
    (DIO, t("50.5.1", "he", "alliedWith", "Antony", o_id="chr:entity:mark-antony")),
    (DIO, t("50.6.1", "Antony's cavalry", "defectedTo", "Caesar", o_id="chr:entity:augustus")),
    (PLUT, t("71.1", "Crassus", "defectedTo", "Antony", o_id="chr:entity:mark-antony")),
    (PLUT, t("12.1", "Antony", "alliedWith", "Crassus", s_id="chr:entity:mark-antony", cls="near")),
    ("chr:entity:res-gestae", t("34", "Ῥωμαίων", "memberOf", "Σεβαστός")),
]


class PoolTests(unittest.TestCase):
    def setUp(self):
        self.found, self.set_aside = mentions(TRIPLES)
        self.pools = pool(self.found, WORKS, load_registry())
        self.by = {(p.work, p.key): p for p in self.pools}

    def test_names_are_pooled_and_descriptions_and_pronouns_set_aside(self):
        self.assertIsNone(proper_name("the men kept for gladiatorial combats"))
        self.assertIsNone(proper_name("Antony's cavalry"))
        self.assertEqual(proper_name("the Bastarnae"), "Bastarnae")
        self.assertEqual(self.set_aside, Counter({"description": 3, "pronoun": 1}))  # the consuls, consul, the cavalry

    def test_only_unknown_entity_ends_without_an_id(self):
        names = {m.name for m in self.found}
        self.assertNotIn("Antony", names)
        self.assertNotIn("Caesar", names)  # held by id
        self.assertEqual(sum(1 for m in self.found if m.work_id == PLUT), 1)  # the near triple is no lead

    def test_a_pool_never_crosses_sources(self):
        dio, plut = self.by[("Roman History", "crassus")], self.by[("Life of Antony", "crassus")]
        self.assertEqual((dio.mentions, plut.mentions), (2, 1))
        self.assertEqual(dio.also_in, ["Life of Antony"])
        self.assertEqual(dio.span, {"from": "50.9.2", "to": "51.4.3"})

    def test_titius_and_marcus_titius_stay_apart_for_the_reader(self):
        self.assertIn(("Roman History", "titius"), self.by)
        self.assertIn(("Roman History", "marcus titius"), self.by)

    def test_anchors_rank_first(self):
        crassus = self.by[("Roman History", "crassus")]
        self.assertEqual(crassus.anchors, {"chr:entity:battle-of-actium": 1})
        self.assertEqual(self.pools[0].anchors and sum(self.pools[0].anchors.values()), 1)

    def test_kind_hints_come_from_the_predicates(self):
        self.assertEqual(self.by[("Roman History", "crassus")].kind_hints, ["Person"])

    def test_non_latin_names_keep_their_own_key(self):
        self.assertIn(("chr:entity:res-gestae", name_key("Ῥωμαίων")), self.by)
        self.assertTrue(name_key("Ῥωμαίων"))  # not the empty key every Greek name once shared


class FlagTests(unittest.TestCase):
    def setUp(self):
        self.pools = pool(mentions(TRIPLES)[0], WORKS, load_registry())
        self.by = {(p.work, p.key): p for p in self.pools}

    def test_flags_and_candidates(self):
        entities = [
            {"id": "chr:entity:crassus-a", "label": "Marcus Licinius Crassus", "kind": "Person", "names": ["Crassus"]},
            {"id": "chr:entity:crassus-b", "label": "Publius Canidius Crassus", "kind": "Person", "names": ["Crassus"]},
            {"id": "chr:entity:titius", "label": "Marcus Titius", "kind": "Person", "names": ["Marcus Titius"]},
        ]
        flag(self.pools, entities)
        crassus = self.by[("Roman History", "crassus")]
        self.assertTrue(is_ambiguous(crassus))
        self.assertTrue(any("2 entities" in f for f in crassus.flags))
        full = self.by[("Roman History", "marcus titius")]
        self.assertTrue(any("re-match" in f for f in full.flags))
        self.assertFalse(is_ambiguous(full))
        bare = self.by[("Roman History", "titius")]
        self.assertTrue(is_ambiguous(bare))  # a bare name
        self.assertEqual(bare.local_candidates[0]["id"], "chr:entity:titius")

    def test_a_source_reading_covers_its_span_only(self):
        aliases = {"names": [{"entity": "chr:entity:canidius", "name": "Crassus",
                              "readings": [{"source": DIO, "refs": {"from": "51.1.1", "to": "51.9.9"}}]}]}
        cover(self.pools, aliases, {})
        dio = self.by[("Roman History", "crassus")]
        self.assertEqual(dio.readings[0]["refsCovered"], 1)
        self.assertFalse(dio.readings[0]["inGraph"])
        self.assertEqual(self.by[("Life of Antony", "crassus")].readings, [])


if __name__ == "__main__":
    unittest.main()
