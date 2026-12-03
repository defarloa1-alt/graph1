"""Registry v25: a Place takes part in an event through its role, as a land granted or seized (D-191). Offline."""
import unittest

from GraphRevised.proposals.registry import REGISTRY_PATH, load_registry


class RegistryV25Tests(unittest.TestCase):
    def setUp(self):
        self.registry = load_registry(REGISTRY_PATH.with_name("predicates.v25.json"))
        self.old = load_registry(REGISTRY_PATH.with_name("predicates.v24.json"))

    def test_only_involved_in_changes(self):
        self.assertEqual(self.registry.version, "predicates-v25")
        self.assertEqual(set(self.registry.predicates), set(self.old.predicates))
        self.assertEqual(self.registry.entity_kinds, self.old.entity_kinds)
        changed = {name for name, definition in self.old.predicates.items() if self.registry.get(name) != definition}
        self.assertEqual(changed, {"involvedIn"})

    def test_a_place_is_involved_in_an_event_only_through_its_role(self):
        new, old = self.registry.get("involvedIn"), self.old.get("involvedIn")
        self.assertEqual(new.subject_kinds - old.subject_kinds, {"Place"})
        self.assertEqual(new.object_kinds, frozenset({"Event"}))
        self.assertEqual(new.qualifiers.role, "required")
        self.assertIn("occurredAt", new.definition)  # where an event happened is not a part it played


if __name__ == "__main__":
    unittest.main()
