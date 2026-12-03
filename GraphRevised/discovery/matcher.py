"""The matcher: the indexer's triples against the graph, by script (D-184, doc 52).

Each triple an indexer returns is resolved to graph entities and sorted into one class:

- existingVoice: this source already holds the claim; nothing to do;
- existing: the graph holds a live fact with this subject, predicate and object (any voice): added as
  this source's voice by rule;
- near: both ends known, both within the inquiry's scope (the event and its one-hop neighbours, the
  reader's scope): the drafter writes it as a full claim;
- act: the proposed name is an act (curation/act-families.json, D-189) and both ends are within the
  scope: the drafter writes it as a depicted event with roles (D-138), never as a claim;
- far: both ends known, not both in scope: a lead;
- unknownEntity: an end the graph does not hold: a lead, with the name as written;
- newPredicate: no registry predicate fits: a lead and a predicate need;
- setAside: the quotation is not in the passage verbatim, or the triple is malformed.

A name may hold within one source only (curation/source-aliases.json, D-189): a reading says what a name
means in a span of a source's refs (a bare family name that means one man there), and a correction is a hand
reading of one quotation. Order: a correction, then the model's id when the graph holds it, then the
source's reading, then the graph's labels and aliases.

Deterministic and free: re-run it whenever the graph changes.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from GraphRevised.proposals.validator import normalize

CLASSES = ("existingVoice", "existing", "near", "act", "far", "unknownEntity", "newPredicate", "setAside")
ACT_FAMILIES = Path(__file__).resolve().parents[1] / "curation" / "act-families.json"
SOURCE_ALIASES = Path(__file__).resolve().parents[1] / "curation" / "source-aliases.json"
LEADS = ("far", "unknownEntity", "newPredicate")
LIVE = "NOT a.status IN ['rejected', 'superseded']"


def load_acts(path: Path = ACT_FAMILIES) -> dict[str, str]:
    """Each act name the indexer may propose, to its family's id (D-189). Empty when there is no file."""
    if not path.exists():
        return {}
    families = json.loads(path.read_text(encoding="utf-8"))["families"]
    return {name: f["id"] for f in families for name in (*f["names"], *f.get("passiveNames", []))}


def name_key(name: str) -> str:
    """Case and accents folded, any script kept (a Greek name keys to its letters, not to nothing)."""
    folded = "".join(c for c in unicodedata.normalize("NFKD", name.casefold()) if not unicodedata.combining(c))
    return re.sub(r"[\W_]+", " ", folded).strip()


@dataclass
class GraphView:
    """What the matcher needs from the graph, read once."""
    entity_ids: set[str]
    by_name: dict[str, set[str]]  # a label, short label or alias, keyed by name_key -> ids
    facts: dict[tuple[str, str, str | None], set[str | None]]  # (s, p, o) -> works voicing it (None: asserted)
    scope: set[str]
    predicates: set[str]
    unary: set[str] = field(default_factory=set)
    acts: dict[str, str] = field(default_factory=dict)  # an act name -> its family (D-189)
    readings: dict[str, str] = field(default_factory=dict)  # this passage's source-held names: name_key -> id
    corrections: dict[tuple[str, str], str] = field(default_factory=dict)  # (name_key, quotation) -> id


def ref_key(ref: str) -> tuple[int, ...] | None:
    """A dotted numeric ref ("50.12.3") as numbers for range tests; None when it is not one."""
    try:
        return tuple(int(part) for part in ref.split("."))
    except ValueError:
        return None


def in_refs(ref: str, span: dict[str, str | None]) -> bool:
    """Whether a ref falls in an inclusive span; an empty span is the whole source."""
    key, low, high = ref_key(ref), span.get("from"), span.get("to")
    if low is None and high is None:
        return True
    if key is None:
        return False
    return (low is None or key >= (ref_key(low) or ())) and (high is None or key <= (ref_key(high) or key))


def load_source_aliases(path: Path = SOURCE_ALIASES) -> dict[str, Any]:
    """The hand-recorded per-source names (D-189). Empty when there is no file."""
    if not path.exists():
        return {"names": [], "corrections": []}
    return json.loads(path.read_text(encoding="utf-8"))


def for_passage(view: GraphView, work_id: str, ref: str, aliases: dict[str, Any] | None = None) -> GraphView:
    """The view for one passage: its source's readings over the ref span and its corrections. A reading
    or correction naming an entity the graph does not hold is ignored."""
    aliases = load_source_aliases() if aliases is None else aliases
    readings = {name_key(n["name"]): n["entity"] for n in aliases.get("names", []) if n["entity"] in view.entity_ids
                for r in n.get("readings", []) if r["source"] == work_id and in_refs(ref, r.get("refs", {}))}
    corrections = {(name_key(c["name"]), normalize(c["quotation"])): c["entity"] for c in aliases.get("corrections", [])
                   if c["source"] == work_id and c["ref"] == ref and c["entity"] in view.entity_ids}
    if not readings and not corrections:
        return view
    return replace(view, readings=readings, corrections=corrections)


def read_graph(tx: Any, scope: set[str], registry: Any, aliases: dict[str, list[str]] | None = None,
               acts: dict[str, str] | None = None) -> GraphView:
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
                     predicates={d.id for d in definitions}, unary={d.id for d in definitions if d.unary},
                     acts=load_acts() if acts is None else acts)


def resolve(name: str, given: str, view: GraphView, quotation: str = "") -> str | None:
    """The entity a triple's end names: a hand correction of this quotation; else the id the model gave
    when the graph holds it; else what the name means in this source here; else the one entity whose
    label, short label or alias is that name; None when there is none or more than one."""
    key = name_key(name or "")
    corrected = view.corrections.get((key, normalize(quotation))) if quotation else None
    if corrected:
        return corrected
    if given and given in view.entity_ids:
        return given
    if key in view.readings:
        return view.readings[key]
    ids = view.by_name.get(key, set())
    return next(iter(ids)) if len(ids) == 1 else None


LIST_SEPARATOR = re.compile(r",\s*(?:and\s+)?|\s+and\s+")
CLAUSE_START = re.compile(r"^(who|whom|whose|which|that|when|where|whereas|while|as|being|called|named)\b", re.I)


def list_parts(name: str) -> list[str]:
    """A name that is a list ("Armenia, Media and Parthia") as its items; [] when it is not one: fewer than
    two items, an empty item, or an item that starts a clause ("Ptolemy, whom they named Caesarion")."""
    parts = [p.strip() for p in LIST_SEPARATOR.split(name or "")]
    if len(parts) < 2 or any(not p or CLAUSE_START.match(p) for p in parts):
        return []
    return parts


def split_lists(triple: dict[str, Any], view: GraphView) -> list[dict[str, Any]]:
    """One triple per item when an end names a list the graph does not hold as one name (curator,
    2026-12-02: "split list"). Each item keeps the triple's quotation and records the list it came from
    (`splitFrom`); an end the graph resolves whole, or that is not a list, is left as it is."""
    ends: dict[str, list[str]] = {}
    for end in ("subject", "object"):
        name = triple.get(f"{end}_name") or ""
        whole = resolve(name, triple.get(f"{end}_id", ""), view, triple.get("quotation", ""))
        parts = [] if whole else list_parts(name)
        ends[end] = parts or [name]
    if len(ends["subject"]) == 1 and len(ends["object"]) == 1:
        return [triple]
    out = []
    for subject in ends["subject"]:
        for obj in ends["object"]:
            split = dict(triple)
            split["splitFrom"] = {"subject_name": triple.get("subject_name"), "object_name": triple.get("object_name")}
            if subject != triple.get("subject_name"):
                split |= {"subject_name": subject, "subject_id": ""}
            if obj != triple.get("object_name"):
                split |= {"object_name": obj, "object_id": ""}
            out.append(split)
    return out


def classify(triple: dict[str, Any], passage_text: str, work_id: str, view: GraphView) -> dict[str, Any]:
    """The triple with its resolved ids and its class."""
    out = dict(triple)
    quote = normalize(triple.get("quotation") or "")
    if not quote or quote not in normalize(passage_text):
        return out | {"class": "setAside", "why": "the quotation is not in the passage verbatim"}
    predicate = triple.get("predicate") or ""
    known = predicate in view.predicates and not triple.get("new_predicate")
    family = None if known else view.acts.get(predicate)
    if not known and family is None:
        return out | {"class": "newPredicate", "why": f"no registry predicate {predicate!r}"}
    if family is not None:
        return out | act(triple, family, view)
    unary = predicate in view.unary
    subject = resolve(triple.get("subject_name", ""), triple.get("subject_id", ""), view, triple.get("quotation", ""))
    obj = None if unary else resolve(triple.get("object_name", ""), triple.get("object_id", ""), view, triple.get("quotation", ""))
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


def act(triple: dict[str, Any], family: str, view: GraphView) -> dict[str, Any]:
    """An act's ends, resolved, and its class: a depicted event to draft (act), a lead (far,
    unknownEntity), or set aside. Never existing: an act is not a predicate, so no fact can match it."""
    subject = resolve(triple.get("subject_name", ""), triple.get("subject_id", ""), view, triple.get("quotation", ""))
    obj = resolve(triple.get("object_name", ""), triple.get("object_id", ""), view, triple.get("quotation", ""))
    ids = {"subject_id": subject or "", "object_id": obj or "", "act": family}
    if subject is None or obj is None:
        return ids | {"class": "unknownEntity", "why": f"an act ({family}) with an end the graph does not hold, "
                                                       "or more than one entity by that name"}
    if subject == obj:
        return ids | {"class": "setAside", "why": "subject and object are the same entity"}
    if subject in view.scope and obj in view.scope:
        return ids | {"class": "act", "why": f"an act ({family}), both ends within one hop of the event: "
                                             "a depicted event"}
    return ids | {"class": "far", "why": f"an act ({family}), an end outside the event's one-hop scope"}
