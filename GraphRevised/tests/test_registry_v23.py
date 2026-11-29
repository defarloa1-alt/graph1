"""Registry v23: CIDOC CRM mappings on every kind and predicate (L2b, D-190, doc 56). Offline."""
import json
import unittest
from dataclasses import replace
from pathlib import Path

from GraphRevised.proposals.registry import REGISTRY_PATH, load_registry
from GraphRevised.proposals.registry_graph import plan

CIDOC = Path(__file__).resolve().parents[2] / "CIDOC"
FITS = {"direct", "partial", "event", "crminf", "none"}


def vocabulary() -> tuple[dict, dict]:
    crm = json.loads((CIDOC / "CRM_v7.1.3_terms.json").read_text(encoding="utf-8"))
    inf = json.loads((CIDOC / "CRMinf_v1.2.1_terms.json").read_text(encoding="utf-8"))
    return crm, inf


class CurrentRegistryCrmTests(unittest.TestCase):
    """Holds for the current registry, whatever its version: a new predicate or kind carries its
    CRM mapping from its creation (39 §10, D-190)."""

    def setUp(self):
        self.registry = load_registry()
        crm, inf = vocabulary()
        self.known = set(crm["classes"]) | set(crm["properties"]) | set(inf["classes"]) | set(inf["properties"])

    def mappings(self):
        for name, definition in self.registry.predicates.items():
            yield f"predicate {name}", definition.crm
        for kind in self.registry.entity_kinds:
            yield f"kind {kind}", (self.registry.kind_crm or {}).get(kind)

    def test_every_kind_and_predicate_has_a_mapping(self):
        for what, mapping in self.mappings():
            with self.subTest(what):
                self.assertIsNotNone(mapping, f"{what} has no crm mapping")
                self.assertIn(mapping.fit, FITS)

    def test_every_term_exists_in_crm_7_1_3_or_crminf_1_2_1(self):
        for what, mapping in self.mappings():
            for term in mapping.terms if mapping else ():
                with self.subTest(what, term=term):
                    self.assertIn(term, self.known)

    def test_a_mapping_says_how_unless_it_is_one_property(self):
        for what, mapping in self.mappings():
            if mapping is None:
                continue
            with self.subTest(what):
                if mapping.fit == "none":
                    self.assertEqual(mapping.terms, (), "a predicate with no CRM property names no CRM term")
                    self.assertTrue(mapping.path, "say why there is no CRM property")
                else:
                    self.assertTrue(mapping.terms)
                if mapping.fit in {"partial", "event", "crminf"}:
                    self.assertTrue(mapping.path, "say the path, or which part is covered")
                if mapping.fit == "event":
                    self.assertTrue(any(t.startswith("E") for t in mapping.terms), "an event path names its event class")
                if mapping.fit == "crminf":
                    self.assertTrue(any(t[0] in "IJ" for t in mapping.terms) or what.startswith("kind"),
                                    "a CRMinf mapping uses a CRMinf term")

    def test_profile_names_the_versions_the_terms_were_checked_against(self):
        crm, inf = vocabulary()
        profile = self.registry.crm_profile
        self.assertEqual(profile["crm"]["version"], crm["version"])
        self.assertEqual(profile["crminf"]["version"], inf["version"])
        self.assertEqual(profile["crminf"]["namespace"], inf["namespace"])
        self.assertEqual(set(profile["fits"]), FITS)


class RegistryV23Tests(unittest.TestCase):
    def setUp(self):
        self.registry = load_registry(REGISTRY_PATH.with_name("predicates.v23.json"))
        self.old = load_registry(REGISTRY_PATH.with_name("predicates.v22.json"))

    def test_only_the_crm_mappings_are_new(self):
        self.assertEqual(self.registry.version, "predicates-v23")
        self.assertEqual(set(self.registry.predicates), set(self.old.predicates))
        self.assertEqual(self.registry.entity_kinds, self.old.entity_kinds)
        for name, definition in self.registry.predicates.items():
            self.assertEqual(replace(definition, crm=None), self.old.get(name))
        self.assertIsNone(self.old.kind_crm)

    def test_the_main_kinds(self):
        classes = {k: m.terms[0] for k, m in self.registry.kind_crm.items()}
        self.assertEqual(classes["Person"], "E21_Person")
        self.assertEqual(classes["Event"], "E5_Event")
        self.assertEqual(classes["Place"], "E53_Place")
        self.assertEqual(classes["Period"], "E4_Period")
        self.assertEqual(classes["Polity"], "E74_Group")  # a state is a Group, never the Period of its name
        self.assertEqual(classes["Office"], "E55_Type")  # a role, not an Actor
        self.assertEqual(self.registry.kind_crm["Position"].fit, "crminf")

    def test_examples_of_each_fit(self):
        get = self.registry.get
        self.assertEqual(get("participatedIn").crm.terms, ("P11i_participated_in",))
        self.assertEqual(get("bornAt").crm.fit, "event")
        self.assertIn("E67_Birth", get("bornAt").crm.terms)
        self.assertEqual(get("opposed").crm.fit, "none")
        self.assertEqual(get("alliedWith").crm.fit, "none")
        self.assertEqual(get("holds").crm.fit, "crminf")
        self.assertIn("J5_holds_to_be", get("holds").crm.terms)
        self.assertEqual(get("madeOf").crm.fit, "partial")  # an Object's material, not a kind's

    def test_imaginative_claims_are_never_told_as_beliefs(self):
        self.assertIn("Never an I2 Belief", self.registry.crm_profile["claims"]["imaginative"])

    def test_the_graph_carries_the_mapping(self):
        data = plan(self.registry, REGISTRY_PATH.with_name("predicates.v23.json"))
        by_name = {p["properties"]["name"]: p["properties"] for p in data["predicates"]}
        self.assertEqual(by_name["occurredAt"]["crmFit"], "direct")
        self.assertEqual(by_name["occurredAt"]["crm"], ["P7_took_place_at"])
        self.assertIsNone(by_name["opposed"]["crm"])  # no empty list stored
        self.assertTrue(by_name["opposed"]["crmPath"])
        kinds = {k["name"]: k for k in data["kinds"]}
        self.assertEqual(kinds["Person"]["crm"], ["E21_Person"])


if __name__ == "__main__":
    unittest.main()
