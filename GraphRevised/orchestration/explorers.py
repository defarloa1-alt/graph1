"""Leaf explorer missions (D-193, 58 §5 phase 4): load and check curation/explorers.json.

    python -m GraphRevised.orchestration.explorers            # check the file and list the explorers

An explorer is a standing mission: how it picks its leaves (selectors, all of which must hold), the
curator's budget it spends from, a depth tier (53 §3.2), how many leaves a round takes, and when it
stops. This module only reads and checks the file; the round (58 §5 phase 5) is not built. An
explorer may run only when its status is `active` and its budget exists in curation/budgets.json,
which only the curator opens.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

GRAPH_REVISED = Path(__file__).resolve().parents[1]
EXPLORERS = GRAPH_REVISED / "curation" / "explorers.json"
BUDGETS = GRAPH_REVISED / "curation" / "budgets.json"

SELECTORS = frozenset({"participantsOf", "kinds", "ids"})
STATUSES = frozenset({"draft", "active", "paused", "stopped"})
TIERS = frozenset({1, 2, 3})


@dataclass(frozen=True)
class Explorer:
    id: str
    mission: str
    select: dict[str, Any]
    budget: str
    tier: int
    leaves_per_round: int
    stop_when_no_gaps: bool
    idle_rounds: int
    may_open_subjects: bool
    status: str

    def selects(self, row: dict[str, Any], participants: set[str] | None = None) -> bool:
        """Whether a ledger record (exports/frontier-ledger.json) falls in this mission; every selector must hold.
        `participants` is the participantsOf event's one hop, read from the graph by the caller."""
        if "kinds" in self.select and row["kind"] not in self.select["kinds"]:
            return False
        if "ids" in self.select and row["id"] not in self.select["ids"]:
            return False
        if "participantsOf" in self.select and row["id"] not in (participants or set()):
            return False
        return True


def problems(data: dict[str, Any], budgets: dict[str, Any], kinds: frozenset[str]) -> list[str]:
    """Everything wrong with the file, in words; empty when it is sound."""
    found: list[str] = []
    seen: set[str] = set()
    for item in data.get("explorers", ()):
        name = item.get("id") or "(no id)"
        if name in seen:
            found.append(f"{name}: the id is used twice")
        seen.add(name)
        if not (item.get("mission") or "").strip():
            found.append(f"{name}: no mission in words")
        select = item.get("select") or {}
        if not select:
            found.append(f"{name}: no selector, so it would take every entity")
        for key in set(select) - SELECTORS:
            found.append(f"{name}: unknown selector {key!r}")
        for kind in select.get("kinds", ()):
            if kind not in kinds:
                found.append(f"{name}: {kind!r} is not a registry kind")
        if item.get("status") not in STATUSES:
            found.append(f"{name}: status must be one of {sorted(STATUSES)}")
        if item.get("tier") not in TIERS:
            found.append(f"{name}: tier must be 1, 2 or 3")
        if not isinstance(item.get("leavesPerRound"), int) or item["leavesPerRound"] < 1:
            found.append(f"{name}: leavesPerRound must be a whole number of at least 1")
        stop = item.get("stop") or {}
        if not isinstance(stop.get("idleRounds"), int) or stop["idleRounds"] < 1:
            found.append(f"{name}: stop.idleRounds must be a whole number of at least 1")
        if item.get("status") == "active" and item.get("budget") not in budgets:
            found.append(f"{name}: active, but its budget {item.get('budget')!r} is not open in curation/budgets.json")
        if item.get("mayOpenSubjects"):
            found.append(f"{name}: mayOpenSubjects is held off until the pilot is scored (58 §6)")
    return found


def load(path: Path = EXPLORERS, budgets_path: Path = BUDGETS, kinds: frozenset[str] | None = None) -> list[Explorer]:
    """The explorers, or ValueError naming every problem."""
    if kinds is None:
        from GraphRevised.proposals.registry import load_registry
        kinds = frozenset(load_registry().entity_kinds)
    data = json.loads(path.read_text(encoding="utf-8"))
    budgets = json.loads(budgets_path.read_text(encoding="utf-8")).get("budgets", {})
    found = problems(data, budgets, kinds)
    if found:
        raise ValueError("curation/explorers.json: " + "; ".join(found))
    return [Explorer(id=i["id"], mission=i["mission"], select=i["select"], budget=i["budget"], tier=i["tier"],
                     leaves_per_round=i["leavesPerRound"], stop_when_no_gaps=bool(i["stop"].get("whenNoGaps")),
                     idle_rounds=i["stop"]["idleRounds"], may_open_subjects=bool(i.get("mayOpenSubjects")),
                     status=i["status"])
            for i in data["explorers"]]


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        explorers = load()
    except ValueError as error:
        print(error)
        return 1
    budgets = json.loads(BUDGETS.read_text(encoding="utf-8")).get("budgets", {})
    for e in explorers:
        budget = "open" if e.budget in budgets else "not open yet"
        print(f"{e.id} ({e.status}, tier {e.tier}, budget {e.budget!r} {budget}): {e.mission}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
