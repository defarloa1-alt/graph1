"""Registry v26: a Polity takes part in an event through its role, as a kingdom given away (D-191). Offline."""
import unittest

from GraphRevised.proposals.registry import REGISTRY_PATH, load_registry


class RegistryV26Tests(unittest.TestCase):
    def setUp(self):
        self.registry = load_registry(REGISTRY_PATH.with_name("predicates.v26.json"))
        self.old = load_registry(REGISTRY_PATH.with_name("predicates.v25.json"))

    def test_v26_is_current(self):
        self.assertEqual(load_registry().version, "predicates-v26")

    def test_only_involved_in_gains_polity(self):
        changed = {name for name, definition in self.old.predicates.items() if self.registry.get(name) != definition}
        self.assertEqual(changed, {"involvedIn"})
        new, old = self.registry.get("involvedIn"), self.old.get("involvedIn")
        self.assertEqual(new.subject_kinds - old.subject_kinds, {"Polity"})
        self.assertEqual(new.qualifiers.role, "required")


if __name__ == "__main__":
    unittest.main()
