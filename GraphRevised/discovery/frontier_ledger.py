"""The frontier ledger (D-193, 58 §5 phase 1): for each entity, what the graph holds and what it lacks.

    python -m GraphRevised.discovery.frontier_ledger [--kind Person ...] [--top 25] [--all] [--save]

Read-only, no model calls, free: re-run it whenever the graph or the index changes. For each entity
it counts the live claims that name it (accepted, proposed or contested; imaginative ones are
counted apart and never fill a gap), the claims a kind is expected to have and lacks
(curation/frontier.json), and the leads in the index (index/*.json, D-184) that name it: triples
whose other end the graph does not hold, that need a predicate the registry lacks, or that lie
outside their inquiry's scope. Reader demand comes from exports/reader-demand.json, the wireframe's
"Save counts" put there by the curator (only counts per entity id; a missing file is no demand). Then it ranks the entities and gives each a reason in words, never a
score alone (58 §9: a card must be able to say why an entity is a leaf).

Depicted events (`chr:entity:depicted:...`, one source's unit, entities.depicted_event_id) and
deprecated entities are left out: an explorer grows people, places and events, not one source's
telling. So are the kinds frontier.json skips.

The default prints the top of the ranking. --save writes one record per entity id to
exports/frontier-ledger.json (git-ignored), which the explorer rounds and the UI read.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

GRAPH_REVISED = Path(__file__).resolve().parents[1]
FRONTIER = GRAPH_REVISED / "curation" / "frontier.json"
INDEX_DIRECTORY = GRAPH_REVISED / "index"
EXPORTS = GRAPH_REVISED / "exports"
LEDGER_PATH = EXPORTS / "frontier-ledger.json"
DEMAND_PATH = EXPORTS / "reader-demand.json"  # the wireframe's "Save counts", put here by the curator (58 §6)

LIVE = ["accepted", "proposed", "contested"]
DEPICTED_PREFIX = "chr:entity:depicted:"
LEAD_CLASSES = {
    "unknownEntity": "names someone or something not in the graph",
    "newPredicate": "needs a predicate the registry lacks",
    "far": "lies outside its inquiry's scope",
}
READY_CLASSES = {"near", "act"}  # in an inquiry's scope, for the drafter (D-184, D-189)

ENTITIES = """
MATCH (e:Entity)
WHERE e.status <> 'deprecated' AND NOT e.id STARTS WITH $depicted
RETURN e.id AS id, e.label AS label, e.status AS status,
       [l IN labels(e) WHERE l <> 'Entity'][0] AS kind
"""

CLAIMS = """
MATCH (a:Assertion) WHERE a.status IN $live
OPTIONAL MATCH (a)-[:ASSERTION_SUBJECT]->(s:Entity)
OPTIONAL MATCH (a)-[:ASSERTION_OBJECT]->(o:Entity)
RETURN a.predicate AS predicate, a.status AS status, a.category AS category, s.id AS subject, o.id AS object
"""

AUTHORITIES = """
MATCH (e:Entity)-[:HAS_AUTHORITY_RECORD]->(r:AuthorityRecord)
RETURN e.id AS id, collect(DISTINCT r.system) AS systems
"""

WORKS = "MATCH (w:Entity:Work) RETURN w.id AS id, coalesce(w.shortLabel, w.label) AS label"


@dataclass
class Row:
    """One entity's line in the ledger."""

    id: str
    label: str
    kind: str
    status: str
    facts: int = 0  # live, not imaginative
    accepted: int = 0
    imaginative: int = 0
    by_predicate: dict[str, int] = field(default_factory=dict)
    gaps: list[str] = field(default_factory=list)  # expected, no live claim (frontier.json words)
    unaccepted: list[str] = field(default_factory=list)  # expected, only proposed or contested
    leads: dict[str, int] = field(default_factory=dict)  # matcher class -> triples
    lead_sources: dict[str, int] = field(default_factory=dict)  # Work label -> lead triples
    ready: int = 0  # near or act triples naming it, for the drafter
    authorities: list[str] = field(default_factory=list)
    opened: int = 0  # reader demand: times readers stood on it (exports/reader-demand.json)
    expanded: int = 0  # times readers opened one of its groups
    leaf: bool = False
    rank: int = 0
    reason: str = ""


def load_frontier(path: Path = FRONTIER) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_demand(path: Path = DEMAND_PATH) -> dict[str, dict[str, int]]:
    """Reader demand counts per entity id; a missing file is no demand."""
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("kind") != "reader-demand":
        raise ValueError(f"{path}: not a reader-demand file")
    return data.get("entities", {})


def index_triples(directory: Path = INDEX_DIRECTORY) -> Iterable[tuple[str, dict[str, Any]]]:
    """Every indexed triple, with its source's Work id."""
    for path in sorted(directory.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        for triples in (data.get("triples") or {}).values():
            for triple in triples:
                yield data.get("workId", ""), triple


def _words(items: list[str], last: str = "and") -> str:
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + f" {last} " + items[-1]


def reason(row: Row) -> str:
    """Why the entity stands where it does, in words."""
    parts = [f"{row.facts} fact{'s' if row.facts != 1 else ''}"
             + (f" ({row.accepted} accepted)" if row.facts and row.accepted != row.facts else "")]
    if row.gaps:
        parts.append("no " + _words(row.gaps, "or"))
    if row.unaccepted:
        parts.append(_words(row.unaccepted) + " proposed, not accepted")
    n_leads = sum(row.leads.values())
    if n_leads:
        sources = sorted(row.lead_sources.items(), key=lambda kv: (-kv[1], kv[0]))
        named = _words([label for label, _ in sources[:3]]) + (" and others" if len(sources) > 3 else "")
        parts.append(f"{n_leads} lead{'s' if n_leads != 1 else ''} in {named}")
    if row.ready:
        parts.append(f"{row.ready} indexed relation{'s' if row.ready != 1 else ''} ready to draft")
    if row.opened or row.expanded:
        parts.append(f"readers opened it {row.opened} time{'s' if row.opened != 1 else ''}"
                     + (f" and expanded it {row.expanded}" if row.expanded else ""))
    if row.imaginative:
        parts.append(f"{row.imaginative} imaginative, not counted")
    if not row.authorities:
        parts.append("no authority record")
    return "; ".join(parts)


def build(entities: list[dict[str, Any]], claims: list[dict[str, Any]], triples: Iterable[tuple[str, dict[str, Any]]],
          frontier: dict[str, Any], works: dict[str, str] | None = None,
          authorities: dict[str, list[str]] | None = None,
          demand: dict[str, dict[str, int]] | None = None) -> list[Row]:
    """The ledger from plain rows: pure, so it is tested without a graph."""
    works = works or {}
    authorities = authorities or {}
    demand = demand or {}
    skip = set(frontier.get("skipKinds", ()))
    expected = frontier.get("expected", {})
    leaf_at_most = frontier.get("leafAtMost", 3)
    rows = {e["id"]: Row(id=e["id"], label=e["label"], kind=e["kind"] or "Entity", status=e["status"],
                         authorities=sorted(authorities.get(e["id"], ())))
            for e in entities if e["kind"] not in skip and not e["id"].startswith(DEPICTED_PREFIX)}

    sides: dict[str, dict[tuple[str, str], list[str]]] = defaultdict(lambda: defaultdict(list))
    for claim in claims:
        for side in ("subject", "object"):
            row = rows.get(claim.get(side) or "")
            if row is None:
                continue
            if claim.get("category") == "imaginative":
                row.imaginative += 1
                continue
            row.facts += 1
            row.accepted += claim["status"] == "accepted"
            row.by_predicate[claim["predicate"]] = row.by_predicate.get(claim["predicate"], 0) + 1
            sides[row.id][(claim["predicate"], side)].append(claim["status"])

    for work_id, triple in triples:
        cls = triple.get("class")
        for end in ("subject_id", "object_id"):
            row = rows.get(triple.get(end) or "")
            if row is None:
                continue
            if cls in LEAD_CLASSES:
                row.leads[cls] = row.leads.get(cls, 0) + 1
                label = works.get(work_id, work_id.rsplit(":", 1)[-1])
                row.lead_sources[label] = row.lead_sources.get(label, 0) + 1
            elif cls in READY_CLASSES:
                row.ready += 1

    for row in rows.values():
        row.opened = int(demand.get(row.id, {}).get("open", 0))
        row.expanded = int(demand.get(row.id, {}).get("expand", 0))
        for item in expected.get(row.kind, ()):
            statuses = sides[row.id].get((item["predicate"], item["side"]), [])
            if not statuses:
                row.gaps.append(item["words"])
            elif "accepted" not in statuses:
                row.unaccepted.append(item["words"])
        row.leaf = row.facts <= leaf_at_most
        row.reason = reason(row)

    # Leaves first; then the most material to grow from (leads and relations ready to draft); then reader
    # demand; then the most gaps; then the fewest facts.
    ranked = sorted(rows.values(), key=lambda r: (not r.leaf, -(sum(r.leads.values()) + r.ready),
                                                  -(r.opened + r.expanded), -len(r.gaps), r.facts, r.label))
    for i, row in enumerate(ranked, 1):
        row.rank = i
    return ranked


def read(tx) -> tuple[list[dict], list[dict], dict[str, str], dict[str, list[str]]]:
    entities = tx.run(ENTITIES, depicted=DEPICTED_PREFIX).data()
    claims = tx.run(CLAIMS, live=LIVE).data()
    works = {r["id"]: r["label"] for r in tx.run(WORKS).data()}
    auth = {r["id"]: r["systems"] for r in tx.run(AUTHORITIES).data()}
    return entities, claims, works, auth


def document(rows: list[Row], frontier: dict[str, Any]) -> dict[str, Any]:
    return {
        "createdAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "decision": "D-193",
        "frontierVersion": frontier.get("version"),
        "leafAtMost": frontier.get("leafAtMost", 3),
        "readerDemand": DEMAND_PATH.exists(),
        "counts": {"entities": len(rows), "leaves": sum(r.leaf for r in rows),
                   "byKind": dict(Counter(r.kind for r in rows if r.leaf))},
        "entities": [asdict(r) for r in rows],
    }


def text(rows: list[Row], top: int, show_all: bool) -> str:
    shown = rows if show_all else [r for r in rows if r.leaf][:top]
    leaves = sum(r.leaf for r in rows)
    lines = [f"Frontier ledger: {len(rows)} entities, {leaves} leaves", ""]
    for r in shown:
        lines.append(f"{r.rank:>4}. {r.label} ({r.kind}{', leaf' if r.leaf else ''}): {r.reason}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--kind", action="append", help="only these kinds (repeatable)")
    parser.add_argument("--top", type=int, default=25)
    parser.add_argument("--all", action="store_true", help="print every entity in rank order, not only the top leaves")
    parser.add_argument("--save", action="store_true", help=f"write {LEDGER_PATH.relative_to(GRAPH_REVISED.parent)}")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")

    from neo4j import GraphDatabase
    from GraphRevised import localdb

    frontier = load_frontier()
    driver = GraphDatabase.driver(localdb.uri(), auth=localdb.auth(), notifications_min_severity="OFF")
    try:
        with driver.session(database=localdb.database()) as session:
            entities, claims, works, auth = session.execute_read(read)
    finally:
        driver.close()
    if args.kind:
        entities = [e for e in entities if e["kind"] in set(args.kind)]
    demand = load_demand()
    rows = build(entities, claims, index_triples(), frontier, works, auth, demand)
    print(text(rows, args.top, args.all))
    if args.save:
        EXPORTS.mkdir(exist_ok=True)
        LEDGER_PATH.write_text(json.dumps(document(rows, frontier), indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"\nsaved {LEDGER_PATH.relative_to(GRAPH_REVISED.parent)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
