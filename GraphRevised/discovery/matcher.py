"""The matcher: the indexer's triples against the graph, by script (D-184, doc 52).

Each triple an indexer returns is resolved to graph entities and sorted into one class:

- existingVoice: this source already holds the claim; nothing to do;
- existing: the graph holds a live fact with this subject, predicate and object (any voice): added as
  this source's voice by rule;
- near: both ends known, both within the inquiry's scope (the event and its one-hop neighbours, the
  reader's scope): the drafter writes it as a full claim;
- far: both ends known, not both in scope: a lead;
- unknownEntity: an end the graph does not hold: a lead, with the name as written;
- newPredicate: no registry predicate fits: a lead and a predicate need;
- setAside: the quotation is not in the passage verbatim, or the triple is malformed.

Deterministic and free: re-run it whenever the graph changes.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from GraphRevised.proposals.validator import normalize

CLASSES = ("existingVoice", "existing", "near", "far", "unknownEntity", "newPredicate", "setAside")
LEADS = ("far", "unknownEntity", "newPredicate")
LIVE = "NOT a.status IN ['rejected', 'superseded']"


def name_key(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", name.lower()).strip()


@dataclass
class GraphView:
    """What the matcher needs from the graph, read once."""
    entity_ids: set[str]
    by_name: dict[str, set[str]]  # a label, short label or alias, keyed by name_key -> ids
    facts: dict[tuple[str, str, str | None], set[str | None]]  # (s, p, o) -> works voicing it (None: asserted)
    scope: set[str]
    predicates: set[str]
    unary: set[str] = field(default_factory=set)


def read_graph(tx: Any, scope: set[str], registry: Any, aliases: dict[str, list[str]] | None = None) -> GraphView:
    entities = tx.run("MATCH (e:Entity) WHERE NOT coalesce(e.status, '') IN ['rejected', 'deprecated'] "
                      "RETURN e.id AS id, e.label AS label, e.shortLabel AS shortLabel").data()
    by_name: dict[str, set[str]] = {}
    for row in entities:
        for name in (row["label"], row["shortLabel"], *(aliases or {}).get(row["id"], [])):
            if name:
                by_name.setdefault(name_key(name), set()).add(row["id"])
    facts: dict[tuple[str, str, str | None], set[str | None]] = {}
    for row in tx.run(f"""
            MATCH (s:Entity)<-[:ASSERTION_SUBJECT]-(a:Assertion) WHERE {LIVE}
            OPTIONAL MATCH (a)-[:ASSERTION_OBJECT]->(o:Entity)
            OPTIONAL MATCH (a)-[:ATTRIBUTED_TO]->(w:Entity)
            RETURN s.id AS s, a.predicate AS p, o.id AS o, w.id AS w""").data():
        facts.setdefault((row["s"], row["p"], row["o"]), set()).add(row["w"])
    definitions = list(registry.predicates.values())
    return GraphView(entity_ids={r["id"] for r in entities}, by_name=by_name, facts=facts, scope=scope,
                     predicates={d.id for d in definitions}, unary={d.id for d in definitions if d.unary})


def resolve(name: str, given: str, view: GraphView) -> str | None:
    """The entity a triple's end names: the id the model gave when the graph holds it, else the one entity
    whose label, short label or alias is that name; None when there is none or more than one."""
    if given and given in view.entity_ids:
        return given
    ids = view.by_name.get(name_key(name or ""), set())
    return next(iter(ids)) if len(ids) == 1 else None


def classify(triple: dict[str, Any], passage_text: str, work_id: str, view: GraphView) -> dict[str, Any]:
    """The triple with its resolved ids and its class."""
    out = dict(triple)
    quote = normalize(triple.get("quotation") or "")
    if not quote or quote not in normalize(passage_text):
        return out | {"class": "setAside", "why": "the quotation is not in the passage verbatim"}
    predicate = triple.get("predicate") or ""
    if triple.get("new_predicate") or predicate not in view.predicates:
        return out | {"class": "newPredicate", "why": f"no registry predicate {predicate!r}"}
    unary = predicate in view.unary
    subject = resolve(triple.get("subject_name", ""), triple.get("subject_id", ""), view)
    obj = None if unary else resolve(triple.get("object_name", ""), triple.get("object_id", ""), view)
    out |= {"subject_id": subject or "", "object_id": obj or ""}
    if subject is None or (obj is None and not unary):
        return out | {"class": "unknownEntity", "why": "an end the graph does not hold, or more than one entity by that name"}
    if subject == obj:
        return out | {"class": "setAside", "why": "subject and object are the same entity"}
    voices = view.facts.get((subject, predicate, obj))
    if voices:
        return out | ({"class": "existingVoice", "why": "this source already voices the fact"} if work_id in voices
                      else {"class": "existing", "why": f"the graph holds the fact ({len(voices)} voice(s))"})
    if subject in view.scope and (unary or obj in view.scope):
        return out | {"class": "near", "why": "new, both ends within one hop of the event"}
    return out | {"class": "far", "why": "new, an end outside the event's one-hop scope"}
