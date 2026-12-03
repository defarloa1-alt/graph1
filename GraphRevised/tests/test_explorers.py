"""Leaf explorer missions (D-193, 58 §5 phase 4): the file loads, and each rule is checked."""

from __future__ import annotations

import copy
import json
import unittest

from GraphRevised.orchestration.explorers import BUDGETS, EXPLORERS, load, problems

KINDS = frozenset({"Person", "Event", "Place"})
GOOD = {
    "explorers": [{
        "id": "x", "mission": "grow them", "select": {"kinds": ["Person"]}, "budget": "b", "tier": 2,
        "leavesPerRound": 5, "stop": {"whenNoGaps": True, "idleRounds": 3}, "mayOpenSubjects": False,
        "status": "draft",
    }]
}


def with_(**changes):
    data = copy.deepcopy(GOOD)
    data["explorers"][0].update(changes)
    return data


class ExplorerFileTests(unittest.TestCase):
    def test_the_file_loads_and_the_pilot_is_a_draft(self):
        explorers = {e.id: e for e in load(EXPLORERS, BUDGETS)}
        pilot = explorers["actium-commanders"]
        self.assertEqual(pilot.status, "draft")
        self.assertFalse(pilot.may_open_subjects)
        budgets = json.loads(BUDGETS.read_text(encoding="utf-8"))["budgets"]
        for e in explorers.values():
            if e.status == "active":
                self.assertIn(e.budget, budgets)

    def test_a_sound_entry_has_no_problems(self):
        self.assertEqual(problems(GOOD, {}, KINDS), [])

    def test_each_rule(self):
        cases = {
            "no mission": with_(mission=" "),
            "no selector": with_(select={}),
            "unknown selector": with_(select={"near": "x"}),
            "not a registry kind": with_(select={"kinds": ["Deity?"]}),
            "status must be": with_(status="running"),
            "tier must be": with_(tier=4),
            "leavesPerRound": with_(leavesPerRound=0),
            "idleRounds": with_(stop={"idleRounds": 0}),
            "is not open": with_(status="active", budget="nobody-opened-this"),
            "held off": with_(mayOpenSubjects=True),
        }
        for words, data in cases.items():
            with self.subTest(words):
                self.assertTrue(any(words in p for p in problems(data, {}, KINDS)), problems(data, {}, KINDS))
        twice = copy.deepcopy(GOOD)
        twice["explorers"].append(copy.deepcopy(GOOD["explorers"][0]))
        self.assertTrue(any("used twice" in p for p in problems(twice, {}, KINDS)))

    def test_an_active_explorer_with_an_open_budget_is_sound(self):
        self.assertEqual(problems(with_(status="active"), {"b": {"capUSD": "10"}}, KINDS), [])

    def test_every_selector_must_hold(self):
        pilot = {e.id: e for e in load(EXPLORERS, BUDGETS)}["actium-commanders"]
        person = {"id": "chr:entity:sosius", "kind": "Person"}
        self.assertTrue(pilot.selects(person, {"chr:entity:sosius"}))
        self.assertFalse(pilot.selects(person, set()))  # not a participant
        self.assertFalse(pilot.selects({"id": "chr:entity:fleet", "kind": "Group"}, {"chr:entity:fleet"}))


if __name__ == "__main__":
    unittest.main()
