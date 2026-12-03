"""Registry v24: the economic and religious lenses' states and a kind for a god (D-189, doc 55). Offline."""
import json
import unittest
from pathlib import Path

from GraphRevised.proposals.registry import REGISTRY_PATH, load_registry

NEW = {"sacredTo", "worshipped", "identifiedWith", "buriedAt", "owned", "tributaryTo", "locatedIn"}
ACT_FAMILIES = Path(__file__).resolve().parents[1] / "curation" / "act-families.json"


class RegistryV24Tests(unittest.TestCase):
    def setUp(self):
        self.registry = load_registry(REGISTRY_PATH.with_name("predicates.v24.json"))
        self.old = load_registry(REGISTRY_PATH.with_name("predicates.v23.json"))

    def test_only_the_seven_predicates_and_deity_are_new(self):
        self.assertEqual(self.registry.version, "predicates-v24")
        self.assertEqual(set(self.registry.predicates) - set(self.old.predicates), NEW)
        self.assertEqual(set(self.old.predicates) - set(self.registry.predicates), set())
        for name, definition in self.old.predicates.items():
            self.assertEqual(self.registry.get(name), definition, name)  # crm included
        self.assertEqual(set(self.registry.entity_kinds) - set(self.old.entity_kinds), {"Deity"})
        self.assertEqual(set(self.old.entity_kinds) - set(self.registry.entity_kinds), set())
        for kind, mapping in self.old.kind_crm.items():
            self.assertEqual(self.registry.kind_crm[kind], mapping, kind)

    def test_the_god_kind_is_never_an_actor(self):
        mapping = self.registry.kind_crm["Deity"]
        self.assertEqual((mapping.fit, mapping.terms), ("direct", ("E28_Conceptual_Object",)))
        for definition in self.registry.predicates.values():
            if definition.id in {"participatedIn", "commanded", "servedUnder", "alliedWith", "opposed"}:
                self.assertNotIn("Deity", definition.subject_kinds, definition.id)

    def test_the_kinds_at_each_end(self):
        get = self.registry.get
        self.assertTrue(get("sacredTo").allows_kinds("Place", "Deity"))
        self.assertFalse(get("sacredTo").allows_kinds("Person", "Deity"))  # a person's dedication is an act
        self.assertTrue(get("worshipped").allows_kinds("Polity", "Deity"))
        self.assertTrue(get("identifiedWith").allows_kinds("Person", "Deity"))
        self.assertTrue(get("identifiedWith").allows_kinds("Deity", "Deity"))
        self.assertTrue(get("owned").allows_kinds("Person", "Place"))
        self.assertFalse(get("owned").allows_kinds("Person", "Person"))  # slavery is a status, not property
        self.assertTrue(get("tributaryTo").allows_kinds("Polity", "Polity"))
        self.assertTrue(get("locatedIn").allows_kinds("Object", "Place"))
        self.assertFalse(get("locatedIn").allows_kinds("Event", "Place"))  # occurredAt

    def test_identified_with_is_interpretive_and_burial_happens_once(self):
        self.assertEqual(self.registry.get("identifiedWith").category, "interpretive")
        self.assertIn("never of divinity", self.registry.get("identifiedWith").definition)
        self.assertTrue(self.registry.get("buriedAt").once)
        self.assertEqual(self.registry.get("tributaryTo").qualifiers.quantity, "optional")
        for name in NEW:
            self.assertEqual(self.registry.get(name).wikidata, (), f"{name}: no Wikidata mapping until checked")

    def test_the_crm_mappings_are_doc_56s(self):
        get = self.registry.get
        self.assertEqual(get("owned").crm.terms, ("P51i_is_former_or_current_owner_of",))
        self.assertEqual(get("identifiedWith").crm.fit, "crminf")
        self.assertEqual((get("sacredTo").crm.fit, get("tributaryTo").crm.fit), ("none", "none"))
        self.assertIn("E7_Activity", get("worshipped").crm.terms)

    def test_no_act_is_a_predicate(self):
        families = json.loads(ACT_FAMILIES.read_text(encoding="utf-8"))["families"]
        names = {n for f in families for n in (*f["names"], *f["passiveNames"])}
        self.assertEqual(names & set(self.registry.predicates), set())


if __name__ == "__main__":
    unittest.main()
