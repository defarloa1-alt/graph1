"""Lead pools (D-193, 58 §5 phase 2): the index's unmatched names, grouped within one source.

    python -m GraphRevised.discovery.lead_pools                    # the top pools, in words
    python -m GraphRevised.discovery.lead_pools --source dio --top 40
    python -m GraphRevised.discovery.lead_pools --wikidata 20 --save

Each `unknownEntity` triple the matcher sorted (D-184) has an end the graph does not hold, with its name as
written. This script groups those ends by name (matcher.name_key) **within one source**, never across
sources: one bare family name in two histories makes two pools, each listing the other under "also in".
A pool's span is the inclusive range of its refs, read as matcher.in_refs reads a reading's span.

A script can pool but not split (58 §8 Q4). A pool is flagged when one name may mean more than one person:
a bare single name, or a name the graph holds for more than one entity. The split is a reasoning step that
cites passages, for later (it needs the API); its readings go to curation/source-aliases.json for the
curator, where the matcher applies them.

Ends that are not names (pronouns, descriptions such as "the men kept for gladiatorial combats",
possessives) are counted, not pooled. Each pool carries the kinds its predicates allow on that side
(registry v24), the nearest local entities (identity/local_candidates.similarity over labels, short labels,
accepted aliases and preserved Wikidata aliases), and, with --wikidata, label-search candidates from
Wikidata. A candidate whose item another Entity already holds as its identity is marked: that pool is
probably a name of that entity, and the guard in operations.run_write refuses a second Entity for it.

Read-only: nothing is written to the graph. A pool becomes an Entity only through the curator's path
(identity/queue.py resolve, or a curation manifest through slices/add_entity.py).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from GraphRevised.discovery.frontier_ledger import EXPORTS, GRAPH_REVISED, INDEX_DIRECTORY, WORKS, index_triples
from GraphRevised.discovery.matcher import in_refs, load_source_aliases, name_key, ref_key
from GraphRevised.identity.local_candidates import similarity

POOLS_PATH = EXPORTS / "lead-pools.json"
ARTICLE = re.compile(r"^(the|a|an)\s+", re.IGNORECASE)
PRONOUNS = frozenset("i me my we us our you your he him his she her it its they them their this that these "
                     "those who whom".split())
QUOTATIONS_KEPT = 3
CANDIDATE_THRESHOLD = 0.5
CANDIDATES_KEPT = 3


def key(name: str) -> str:
    """The matcher's own key (any script, accents dropped), so pools and source readings agree with it."""
    return name_key(name)


def proper_name(name: str) -> str | None:
    """The name without a leading article when it reads as a proper name; None for a pronoun or a description."""
    text = " ".join((name or "").split())
    bare = ARTICLE.sub("", text)
    if not bare or key(bare) in PRONOUNS:
        return None
    if not bare[0].isupper() or "'s " in bare or "’s " in bare or len(bare.split()) > 5:
        return None
    return bare


@dataclass
class Mention:
    work_id: str
    ref: str
    name: str
    side: str  # subject or object
    predicate: str
    other: str  # the triple's other end, as written
    other_id: str  # the other end's entity, when the graph holds it
    quotation: str


@dataclass
class Pool:
    id: str
    work_id: str
    work: str
    name: str  # the commonest spelling
    key: str
    mentions: int
    refs: list[str]
    span: dict[str, str | None]
    spellings: dict[str, int]
    predicates: dict[str, int]
    kind_hints: list[str]
    quotations: list[dict[str, str]]
    anchors: dict[str, int] = field(default_factory=dict)  # graph entities on the other end -> mentions
    readings: list[dict[str, Any]] = field(default_factory=list)  # source-aliases readings covering mentions
    flags: list[str] = field(default_factory=list)
    graph_matches: list[dict[str, str]] = field(default_factory=list)
    local_candidates: list[dict[str, Any]] = field(default_factory=list)
    also_in: list[str] = field(default_factory=list)
    wikidata: list[dict[str, Any]] = field(default_factory=list)


def mentions(triples: Iterable[tuple[str, dict[str, Any]]]) -> tuple[list[Mention], Counter]:
    """The named unmatched ends of the unknownEntity triples, and a count of the ends set aside and why."""
    found: list[Mention] = []
    set_aside: Counter = Counter()
    for work_id, triple in triples:
        if triple.get("class") != "unknownEntity":
            continue
        for side, other in (("subject", "object"), ("object", "subject")):
            written = triple.get(f"{side}_name") or ""
            if triple.get(f"{side}_id") or not written.strip():
                continue
            name = proper_name(written)
            if name is None:
                set_aside["pronoun" if key(ARTICLE.sub("", written)) in PRONOUNS else "description"] += 1
                continue
            found.append(Mention(work_id, triple.get("ref", ""), name, side, triple.get("predicate", ""),
                                 triple.get(f"{other}_name") or "", triple.get(f"{other}_id") or "",
                                 triple.get("quotation", "")))
    return found, set_aside


def _ref_sort(ref: str) -> tuple:
    key = ref_key(ref)
    return (0, key, "") if key is not None else (1, (), ref)


def kind_hints(predicates: Counter, sides: dict[str, set[str]], registry: Any) -> list[str]:
    """The kinds every predicate this name took allows on its side; empty when they disagree or none is known."""
    allowed: set[str] | None = None
    for predicate in predicates:
        definition = registry.get(predicate) if registry else None
        if definition is None:
            continue
        for side in sides[predicate]:
            kinds = set(definition.subject_kinds if side == "subject" else definition.object_kinds)
            allowed = kinds if allowed is None else allowed & kinds
    return sorted(allowed or ())


def pool(found: list[Mention], works: dict[str, str] | None = None, registry: Any = None) -> list[Pool]:
    """One pool per (source, name key), ranked by mentions tied to an entity the graph holds (the pool's
    link into the graph), then all mentions, then distinct refs."""
    groups: dict[tuple[str, str], list[Mention]] = defaultdict(list)
    for m in found:
        groups[(m.work_id, key(m.name))].append(m)
    sources_by_key: dict[str, set[str]] = defaultdict(set)
    for work_id, name in groups:
        sources_by_key[name].add(work_id)
    pools = []
    for (work_id, pool_key), items in groups.items():
        refs = sorted({m.ref for m in items}, key=_ref_sort)
        numeric = [r for r in refs if ref_key(r) is not None]
        spellings = Counter(m.name for m in items)
        predicates = Counter(m.predicate for m in items)
        sides: dict[str, set[str]] = defaultdict(set)
        for m in items:
            sides[m.predicate].add(m.side)
        seen, quotations = set(), []
        for m in sorted(items, key=lambda m: _ref_sort(m.ref)):
            if m.quotation and m.quotation not in seen and len(quotations) < QUOTATIONS_KEPT:
                seen.add(m.quotation)
                quotations.append({"ref": m.ref, "quotation": m.quotation})
        slug = re.sub(r"[^a-z0-9]+", "-", work_id.split(":")[-1]).strip("-")
        pools.append(Pool(
            id=f"{slug}:{pool_key.replace(' ', '-')}", work_id=work_id, work=(works or {}).get(work_id, work_id),
            name=spellings.most_common(1)[0][0], key=pool_key, mentions=len(items), refs=refs,
            span={"from": numeric[0], "to": numeric[-1]} if numeric else {},
            spellings=dict(spellings), predicates=dict(predicates),
            kind_hints=kind_hints(predicates, sides, registry), quotations=quotations,
            anchors=dict(Counter(m.other_id for m in items if m.other_id).most_common()),
            also_in=sorted((works or {}).get(w, w) for w in sources_by_key[pool_key] - {work_id}),
        ))
    return sorted(pools, key=lambda p: (-sum(p.anchors.values()), -p.mentions, -len(p.refs), p.work, p.key))


def flag(pools: list[Pool], entities: list[dict[str, Any]]) -> None:
    """Mark the pools a script cannot settle, and list the nearest local entities (in place).
    `entities` rows: id, label, kind, status, names (labels, short labels and aliases)."""
    by_key: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for e in entities:
        for n in {key(n) for n in e["names"] if n}:
            by_key[n].append(e)
    for p in pools:
        held = by_key.get(p.key, [])
        p.graph_matches = [{"id": e["id"], "label": e["label"], "kind": e["kind"]} for e in held]
        if len(held) > 1:
            p.flags.append(f"the graph holds {len(held)} entities by this name; the split step reads which")
        elif len(held) == 1:
            p.flags.append(f"the graph now holds {held[0]['label']} by this name; re-match the index")
        if len(p.key.split()) == 1 and (not p.kind_hints or "Person" in p.kind_hints):
            p.flags.append("a bare single name; it may mean more than one person in this source")
        if len(p.spellings) > 1:
            p.flags.append("written more than one way: " + ", ".join(sorted(p.spellings)))
        scored = []
        for e in entities:
            if p.kind_hints and e["kind"] not in p.kind_hints:
                continue
            best = max((similarity(p.name, n), n) for n in e["names"] if n) if any(e["names"]) else (0.0, "")
            if best[0] >= CANDIDATE_THRESHOLD:
                scored.append({"id": e["id"], "label": e["label"], "kind": e["kind"], "score": round(best[0], 2),
                               "matched": best[1]})
        p.local_candidates = sorted(scored, key=lambda c: (-c["score"], c["label"]))[:CANDIDATES_KEPT]


def cover(pools: list[Pool], aliases: dict[str, Any], labels: dict[str, str]) -> None:
    """Note the source readings (curation/source-aliases.json, D-189) that already say what a pool's name
    means over some of its refs (in place). Such mentions wait for a re-match, or for the reading's entity."""
    for p in pools:
        for entry in aliases.get("names", []):
            if key(entry["name"]) != p.key:
                continue
            for r in entry.get("readings", []):
                if r["source"] != p.work_id:
                    continue
                covered = sum(1 for ref in p.refs if in_refs(ref, r.get("refs", {})))
                if covered:
                    held = entry["entity"] in labels
                    p.readings.append({"entity": entry["entity"], "label": labels.get(entry["entity"]),
                                       "refs": r.get("refs", {}), "refsCovered": covered, "inGraph": held})
                    p.flags.append(f"a source reading says {covered} of its {len(p.refs)} refs mean "
                                   + (f"{labels[entry['entity']]}; re-match the index" if held else
                                      f"{entry['entity']}, not in the graph yet"))


def is_ambiguous(p: Pool) -> bool:
    return any(f.startswith(("the graph holds", "a bare single name")) for f in p.flags)


def read(tx) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """Live entities with every name they go by, and the Works' labels."""
    from GraphRevised.adapters.wikidata_context import entity_context

    rows = tx.run("""
        MATCH (e:Entity) WHERE NOT coalesce(e.status, '') IN ['rejected', 'deprecated']
          AND NOT e.id STARTS WITH 'chr:entity:depicted:'
        OPTIONAL MATCH (e)-[link:HAS_AUTHORITY_RECORD {role: 'entity_identity'}]->(r:AuthorityRecord {system: 'Wikidata'})
        RETURN e.id AS id, e.label AS label, e.shortLabel AS shortLabel, coalesce(e.status, '') AS status,
               coalesce(e.alternativeNames, []) AS alternativeNames,
               head([l IN labels(e) WHERE l <> 'Entity']) AS kind,
               head(collect(r.identifier)) AS qid, head(collect(r.rawPayloadUri)) AS payloadUri""").data()
    entities = []
    for r in rows:
        names = [r["label"], r["shortLabel"], *r["alternativeNames"]]
        names += entity_context(r["payloadUri"], r["qid"]).get("aliases", []) if r["payloadUri"] else []
        entities.append({"id": r["id"], "label": r["label"], "kind": r["kind"], "status": r["status"],
                         "qid": r["qid"], "names": [n for n in names if n]})
    works = {r["id"]: r["label"] for r in tx.run(WORKS).data()}
    return entities, works


def search(pools: list[Pool], count: int, entities: list[dict[str, Any]]) -> int:
    """Wikidata label search for the top `count` pools that are not flagged ambiguous (in place). A candidate
    another Entity already holds as its identity is marked with that entity. Returns the searches made."""
    from GraphRevised.identity.queue import search_wikidata

    held = {e["qid"]: e for e in entities if e.get("qid")}
    done = 0
    for p in pools:
        if done >= count:
            break
        if is_ambiguous(p):
            continue
        p.wikidata = []
        for c in search_wikidata(p.name)[:5]:
            item = {"qid": c["qid"], "label": c["label"], "description": c.get("description")}
            if c["qid"] in held:
                item["heldBy"] = {"id": held[c["qid"]]["id"], "label": held[c["qid"]]["label"]}
            p.wikidata.append(item)
        done += 1
    return done


def text(pools: list[Pool], top: int, set_aside: Counter, labels: dict[str, str] | None = None) -> str:
    labels = labels or {}
    lines = [f"{sum(p.mentions for p in pools)} named mentions in {len(pools)} pools "
             f"({sum(1 for p in pools if is_ambiguous(p))} for the split step); "
             f"set aside: {set_aside.get('description', 0)} descriptions, {set_aside.get('pronoun', 0)} pronouns", ""]
    for i, p in enumerate(pools[:top], 1):
        span = f"{p.span['from']}–{p.span['to']}" if p.span else "refs not numeric"
        kinds = "/".join(p.kind_hints) or "kind unknown"
        lines.append(f"{i:>3}. {p.name} in {p.work}: {p.mentions} mentions, {len(p.refs)} refs ({span}); {kinds}")
        if p.anchors:
            linked = ", ".join(f"{labels.get(k, k)} ×{n}" for k, n in list(p.anchors.items())[:4])
            lines.append(f"       linked to {linked}")
        for f in p.flags:
            lines.append(f"       ! {f}")
        for c in p.local_candidates:
            lines.append(f"       ~ near {c['label']} ({c['kind']}, {c['score']}, by \"{c['matched']}\")")
        for c in p.wikidata:
            held = f"; already the identity of {c['heldBy']['label']}" if "heldBy" in c else ""
            lines.append(f"       ? {c['label']} ({c['qid']}): {c.get('description') or 'no description'}{held}")
        if p.also_in:
            lines.append(f"       also named in {', '.join(p.also_in)} (pooled apart)")
    return "\n".join(lines)


def document(pools: list[Pool], set_aside: Counter, searched: int) -> dict[str, Any]:
    return {
        "kind": "lead-pools", "version": 1, "decision": "D-193", "createdAt": datetime.now(timezone.utc).isoformat(),
        "indexFiles": sorted(p.name for p in INDEX_DIRECTORY.glob("*.json")),
        "counts": {"mentions": sum(p.mentions for p in pools), "pools": len(pools),
                   "forSplit": sum(1 for p in pools if is_ambiguous(p)), "wikidataSearched": searched,
                   "setAside": dict(set_aside)},
        "pools": [asdict(p) for p in pools],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", help="only Works whose id or label contains this text")
    parser.add_argument("--top", type=int, default=25)
    parser.add_argument("--wikidata", type=int, default=0, metavar="N",
                        help="search Wikidata for the top N unflagged pools (polite, about 2 s each)")
    parser.add_argument("--save", action="store_true", help=f"write {POOLS_PATH.relative_to(GRAPH_REVISED.parent)}")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")

    from neo4j import GraphDatabase
    from GraphRevised import localdb
    from GraphRevised.proposals.registry import load_registry

    driver = GraphDatabase.driver(localdb.uri(), auth=localdb.auth(), notifications_min_severity="OFF")
    try:
        with driver.session(database=localdb.database()) as session:
            entities, works = session.execute_read(read)
    finally:
        driver.close()
    found, set_aside = mentions(index_triples())
    if args.source:
        needle = args.source.lower()
        found = [m for m in found if needle in m.work_id.lower() or needle in works.get(m.work_id, "").lower()]
    pools = pool(found, works, load_registry())
    flag(pools, entities)
    cover(pools, load_source_aliases(), {e["id"]: e["label"] for e in entities})
    searched = search(pools, args.wikidata, entities) if args.wikidata else 0
    print(text(pools, args.top, set_aside, {e["id"]: e["label"] for e in entities}))
    if args.save:
        EXPORTS.mkdir(exist_ok=True)
        POOLS_PATH.write_text(json.dumps(document(pools, set_aside, searched), indent=2, ensure_ascii=False),
                              encoding="utf-8")
        print(f"\nsaved {POOLS_PATH.relative_to(GRAPH_REVISED.parent)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
