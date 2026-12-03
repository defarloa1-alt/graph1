"""The passage indexer: every relation a source states, as bare triples, read once (D-184, doc 52).

    python -m GraphRevised.discovery.passage_indexer GraphRevised/inquiries/actium-battle.json
        --source <workId> [--refs 1,2,3] [--model claude-haiku-5-5] [--batch 8] [--voices]

A small model reads every passage of a source in batches and returns, per passage, the relations it
states: subject, predicate (from the registry, or a proposed name), object, the shortest verbatim
words that state it, and the active lenses it bears on. It has no scope limit: relations far from
the event are kept as leads, to build out the graph later.

The matcher (discovery/matcher.py), a script, then sorts each triple against the graph. With
--voices, a triple that matches a live fact another source voices is added as this source's voice:
an attributed claim with the passage as evidence, accepted by rule (curator, 2026-11-25: "add
existing ones as voices automatically"). One that no longer validates (a required role or time the
bare triple lacks) goes to the drafter instead. Nothing else is stored in the graph.

The index is a workflow file in GraphRevised/index/, one per inquiry source.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from neo4j import GraphDatabase
from pydantic import BaseModel, ValidationError

from GraphRevised.adapters.sources import PassageSource, open_source
from GraphRevised.discovery.matcher import CLASSES, LEADS, GraphView, classify, for_passage, load_source_aliases, read_graph, split_lists
from GraphRevised.operations import load_operations, run_write
from GraphRevised.proposals.passage_reader import Inquiry, anthropic_client, load_inquiries, predicate_guide
from GraphRevised.proposals.prompt_version import prompt_version
from GraphRevised.proposals.registry import load_registry
from GraphRevised.proposals.schema import ProposalDraft, Quotation
from GraphRevised.proposals.store import Neo4jReader, accept, submit
from GraphRevised.proposals.validator import Outcome, validate
from GraphRevised import localdb

GRAPH_REVISED = Path(__file__).resolve().parents[1]
INDEX_DIRECTORY = GRAPH_REVISED / "index"
LENSES = GRAPH_REVISED / "curation" / "lenses.json"
DEFAULT_MODEL = "claude-haiku-5-5"
DEFAULT_BATCH = 8
PROPOSER_ID = "passage-indexer"
RULE = "rule: the indexer's triple matches a fact the graph holds (D-184)"
BASIS = ("Accepted by rule: the passage states, in the quoted words, a fact the graph already holds from "
         "another voice; added as this source's voice, attributed to it (curator, 2026-11-25; D-184).")

SYSTEM_PROMPT = """\
You index passages of a historical source for a knowledge graph. For each passage, list every \
relation it states between people, groups, polities, places, events, works, objects, offices and \
concepts, as subject - predicate - object triples. Rules:

1. Only what the passage itself states, never what you know from elsewhere.
2. The index is wide: include relations that have nothing to do with {event}, such as a marriage, an \
office held, a kinship, a place's location, as long as the passage states them.
3. Include relations between events: one event part of another (partOf), caused by another \
(triggeredBy), leading to another (resultedIn), before another (happenedBefore).
4. predicate: one from the list below, used as its definition says, with the subject and object kinds \
it allows. When none fits, give a short camelCase name of your own and set new_predicate to true.
5. subject_name and object_name: as the passage names them. subject_id and object_id: the id from the \
known entities below when the passage plainly means that entity; otherwise an empty string. A \
predicate with "no object" leaves the object empty.
6. quotation: the shortest run of the passage's own words that states the relation, copied exactly, \
at most 30 words. No ellipses, no paraphrase.
7. lenses: the ids of the lenses the relation bears on, from the list below; an empty list when none.
8. Give each triple the ref of its passage exactly as given. A passage that states no relation has no \
triples. Do not repeat a triple within a passage.

Lenses:
{lenses}

Predicates:
{predicates}

Known entities (id | label | kind):
{entities}
"""


class IndexTriple(BaseModel):
    ref: str
    subject_name: str
    subject_id: str
    predicate: str
    new_predicate: bool
    object_name: str
    object_id: str
    quotation: str
    lenses: list[str]


class IndexOutput(BaseModel):
    triples: list[IndexTriple]


def active_lenses(path: Path = LENSES) -> list[dict[str, Any]]:
    return [lens for lens in json.loads(path.read_text(encoding="utf-8"))["lenses"]
            if lens["id"] != "general" and not lens.get("status")]


def system_text(event: dict[str, Any], lenses: list[dict[str, Any]], registry: Any, entities: list[dict[str, Any]]) -> str:
    return SYSTEM_PROMPT.format(
        event=event["label"],
        lenses="\n".join(f"- {lens['id']}: {lens['relevance']}" for lens in lenses),
        predicates=predicate_guide(registry),
        entities="\n".join(f"{e['id']} | {e['label']} | {e['kind']}" for e in entities))


def index_batch(client, model: str, system: str, batch: list[tuple[str, str]]) -> tuple[IndexOutput | None, dict]:
    user = "Passages:\n" + "\n\n".join(f"[{ref}] {text}" for ref, text in batch)
    try:
        response = client.beta.messages.parse(
            model=model, max_tokens=16000,
            system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": user}], output_format=IndexOutput)
    except ValidationError:
        # an answer that is not the schema's JSON (cut short, or malformed): no parsed answer, retried
        return None, {"stopReason": "invalid_json"}
    meta = {"stopReason": response.stop_reason, "inputTokens": response.usage.input_tokens,
            "cacheReadTokens": response.usage.cache_read_input_tokens or 0,
            "cacheWriteTokens": response.usage.cache_creation_input_tokens or 0,
            "outputTokens": response.usage.output_tokens}
    return (None if response.stop_reason == "refusal" else response.parsed_output), meta


PROMPT_VERSION = prompt_version("passage-indexer-v1", SYSTEM_PROMPT, system_text, index_batch, IndexTriple)


def index_path(inquiry_id: str, work_id: str, directory: Path = INDEX_DIRECTORY) -> Path:
    return directory / f"{inquiry_id.rsplit(':', 1)[-1]}--{work_id.rsplit(':', 1)[-1]}.json"


def load_index(inquiry_id: str, work_id: str, directory: Path = INDEX_DIRECTORY) -> dict[str, Any] | None:
    path = index_path(inquiry_id, work_id, directory)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def near_triples(inquiry_id: str, work_id: str, directory: Path = INDEX_DIRECTORY) -> dict[str, list[dict]] | None:
    """The drafter's work: each passage's new triples within one hop of the event, by ref: claims to draft
    (near) and acts to depict (act, D-189). None: no index."""
    index = load_index(inquiry_id, work_id, directory)
    if index is None:
        return None
    near = {ref: [t for t in rows if t["class"] in ("near", "act")] for ref, rows in index["triples"].items()}
    return {ref: rows for ref, rows in near.items() if rows}


def index_source(client, model: str, system: str, source: PassageSource, refs: list[str],
                 batch_size: int) -> tuple[dict[str, list[dict]], dict[str, Any]]:
    """Every passage's raw triples, and the usage. A batch with no parsed answer is retried once; its
    passages are then recorded as unindexed, never silently empty."""
    texts = {ref: source.observation(ref)["passageText"] for ref in refs}
    triples: dict[str, list[dict]] = {ref: [] for ref in refs}
    usage = {"inputTokens": 0, "cacheReadTokens": 0, "cacheWriteTokens": 0, "outputTokens": 0, "calls": 0}
    unindexed: list[str] = []
    for start in range(0, len(refs), batch_size):
        batch = [(ref, texts[ref]) for ref in refs[start:start + batch_size]]
        output = None
        for _ in (1, 2):
            output, meta = index_batch(client, model, system, batch)
            usage = {k: usage[k] + meta.get(k, 0) for k in usage if k != "calls"} | {"calls": usage["calls"] + 1}
            if output is not None and meta["stopReason"] != "max_tokens":
                break
        if output is None:
            unindexed += [ref for ref, _ in batch]
            continue
        for triple in output.triples:
            ref = triple.ref.strip().strip("[]").strip()
            if ref in triples:
                triples[ref].append(triple.model_dump() | {"ref": ref})
        print(f"  {batch[0][0]}..{batch[-1][0]}: {sum(len(triples[r]) for r, _ in batch)} triples", flush=True)
    return triples, usage | {"unindexed": unindexed}


def match(triples: dict[str, list[dict]], texts: dict[str, str], work_id: str, view: GraphView) -> dict[str, list[dict]]:
    aliases = load_source_aliases()  # D-189: names that hold within one source
    out: dict[str, list[dict]] = {}
    for ref, rows in triples.items():
        passage_view = for_passage(view, work_id, ref, aliases)
        # a list end ("Armenia, Media and Parthia") becomes one triple per item before it is classed
        out[ref] = [classify(s, texts[ref], work_id, passage_view) for t in rows for s in split_lists(t, passage_view)]
    return out


def voice_draft(triple: dict[str, Any], observation_id: str, inquiry: Inquiry, model: str) -> ProposalDraft:
    return ProposalDraft(
        predicate=triple["predicate"], subject_id=triple["subject_id"], object_id=triple["object_id"] or None,
        observation_ids=(observation_id,), quotations=(Quotation(observation_id=observation_id, text=triple["quotation"]),),
        rationale=f"The passage states it in the quoted words; the graph already holds this fact from another "
                  f"voice ({triple['why']}). Indexed, not drafted (D-184).",
        proposed_by=PROPOSER_ID, prompt_version=PROMPT_VERSION, model_id=model, inquiry_id=inquiry.id,
        relevance=f"lenses: {', '.join(triple['lenses']) or 'none'}", mode="attributed", attributed_to=inquiry.work_id)


def add_voices(session, inquiry: Inquiry, source: PassageSource, matched: dict[str, list[dict]], model: str) -> dict[str, int]:
    """Each `existing` triple becomes this source's accepted, attributed voice; one that does not validate
    as a bare triple is re-classed `near`, for the drafter. One transaction per passage."""
    from GraphRevised.export.fact_layer import rebuild  # export imports proposals; import late
    operations, registry = load_operations(), load_registry()
    counts = {"added": 0, "evidence": 0, "toDrafter": 0}
    at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    for ref, rows in matched.items():
        # existingVoice too: another passage of this source may give the voice more evidence
        wanted = [t for t in rows if t["class"] in ("existing", "existingVoice")]
        if not wanted:
            continue
        passage = source.observation(ref)
        tx = session.begin_transaction()
        try:
            run_write(tx, operations, "upsert_passage_observation", passage)
            run_write(tx, operations, "link_observation_work", {"observationId": passage["id"], "workId": inquiry.work_id})
            for triple in wanted:
                if len(triple["quotation"].strip()) < 15:  # too short to stand as a voice's quotation
                    triple |= {"class": "near", "why": "quotation too short for a voice; the drafter quotes more"}
                    counts["toDrafter"] += 1
                    continue
                draft = voice_draft(triple, passage["id"], inquiry, model)
                if triple["class"] == "existingVoice" and validate(draft, Neo4jReader(tx), registry).outcome is not Outcome.ADDS_EVIDENCE:
                    # only more evidence for this source's own bare voice; never a second, bare voice beside
                    # one the reader drafted with a role, time or context
                    continue
                result = submit(tx, draft, registry, operations)
                outcome = result.validation.outcome
                if outcome is Outcome.DUPLICATE or (triple["class"] == "existingVoice" and not result.stored):
                    continue  # this passage is already evidence for this voice
                if result.stored and outcome in (Outcome.VALID, Outcome.ADDS_EVIDENCE):
                    accept(tx, result.validation.proposal_id, decided_by=RULE, decision_basis=BASIS, decided_at=at,
                           registry=registry, operations=operations)
                    triple |= {"voice": result.validation.assertion_id}
                    counts["added" if outcome is Outcome.VALID else "evidence"] += 1
                else:
                    triple |= {"class": "near", "why": f"matches a fact but does not validate as a bare triple "
                                                       f"({result.validation.outcome.value}: {'; '.join(result.validation.reasons)[:200]})"}
                    counts["toDrafter"] += 1
            tx.commit()
        except BaseException:
            if not tx.closed():
                tx.rollback()
            raise
    if counts["added"] or counts["evidence"]:
        session.execute_write(rebuild)
    return counts


def summary(matched: dict[str, list[dict]]) -> dict[str, int]:
    counts = {c: 0 for c in CLASSES}
    for rows in matched.values():
        for t in rows:
            counts[t["class"]] += 1
    return counts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("inquiry", type=Path)
    parser.add_argument("--source", required=True, help="the source's workId")
    parser.add_argument("--refs", help="only these refs, comma-separated (a pilot)")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--batch", type=int, default=DEFAULT_BATCH)
    parser.add_argument("--voices", action="store_true", help="add triples matching a held fact as this source's voices")
    parser.add_argument("--rematch", action="store_true", help="re-match the existing index against the graph; no model call")
    parser.add_argument("--fill", action="store_true",
                        help="index only the passages the existing index records as unindexed, and merge them in")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    registry = load_registry()

    driver = GraphDatabase.driver(localdb.uri(), auth=localdb.auth(), notifications_min_severity="OFF")
    try:
        with driver.session(database=localdb.database()) as session:
            inquiry = next((i for i in session.execute_read(lambda tx: load_inquiries(args.inquiry, tx))
                            if i.work_id == args.source), None)
            if inquiry is None:
                raise ValueError(f"no source {args.source} in {args.inquiry}")
            event = session.run("MATCH (e:Entity {id: $id}) RETURN e {.id, .label, .description} AS e",
                                id=inquiry.narrative_event_id).single()["e"]
            scope = {e["id"] for e in inquiry.scope} | {event["id"]}
            aliases = {e["id"]: e.get("aliases", []) for e in inquiry.scope}
            source = open_source(inquiry.source, GRAPH_REVISED)
            refs = args.refs.split(",") if args.refs else source.refs(None)
            texts = {ref: source.observation(ref)["passageText"] for ref in refs}
            path = index_path(inquiry.id, inquiry.work_id)
            fill: list[str] | None = None  # --fill: the refs indexed now, into an existing index
            if args.rematch or args.fill:
                record = json.loads(path.read_text(encoding="utf-8"))
                raw = {ref: [{k: v for k, v in t.items() if k not in ("class", "why", "voice")} for t in rows]
                       for ref, rows in record["triples"].items()}
                texts = {ref: source.observation(ref)["passageText"] for ref in raw}
                if args.fill:
                    fill = list(record["usage"].get("unindexed", []))
                    entities = [{"id": event["id"], "label": event["label"], "kind": "Event"}] + list(inquiry.scope)
                    system = system_text(event, active_lenses(), registry, entities)
                    filled, usage = (index_source(anthropic_client(), args.model, system, source, fill, args.batch)
                                     if fill else ({}, {"unindexed": []}))
                    raw |= filled
                    texts |= {ref: source.observation(ref)["passageText"] for ref in filled}  # the filled refs' text, for matching
                    record["usage"] = {k: record["usage"].get(k, 0) + v for k, v in usage.items() if k != "unindexed"} \
                        | {"unindexed": usage["unindexed"], "filledAt": datetime.now(timezone.utc).isoformat()}
            else:
                entities = [{"id": event["id"], "label": event["label"], "kind": "Event"}] + list(inquiry.scope)
                system = system_text(event, active_lenses(), registry, entities)
                raw, usage = index_source(anthropic_client(), args.model, system, source, refs, args.batch)
                record = {"inquiry": inquiry.id, "inquiryVersion": inquiry.version, "workId": inquiry.work_id,
                          "createdAt": datetime.now(timezone.utc).isoformat(), "promptVersion": PROMPT_VERSION,
                          "model": args.model, "predicateRegistryVersion": registry.version, "usage": usage,
                          "passages": len(refs), "refs": refs}
            view = session.execute_read(lambda tx: read_graph(tx, scope, registry, aliases))
            matched = match(raw, texts, inquiry.work_id, view)
            record |= {"matchedAt": datetime.now(timezone.utc).isoformat()}
            # written before the voices, so a failure there never loses the paid index
            INDEX_DIRECTORY.mkdir(exist_ok=True)
            path.write_bytes((json.dumps(record | {"classes": summary(matched), "triples": matched},
                                         ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
            if args.voices and fill is not None:  # only the passages indexed now; the rest had their voices
                added = add_voices(session, inquiry, source, {ref: matched[ref] for ref in fill if ref in matched},
                                   args.model)
                record["voices"] = {k: record.get("voices", {}).get(k, 0) + v for k, v in added.items()}
            elif args.voices:
                record["voices"] = add_voices(session, inquiry, source, matched, args.model)
    finally:
        driver.close()

    record |= {"classes": summary(matched), "triples": matched}
    INDEX_DIRECTORY.mkdir(exist_ok=True)
    path.write_bytes((json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    print(f"{inquiry.work_id}: {len(refs)} passages, {sum(len(r) for r in matched.values())} triples -> "
          f"{path.relative_to(GRAPH_REVISED.parent).as_posix()}")
    print("  " + ", ".join(f"{k} {v}" for k, v in record["classes"].items()))
    print(f"  leads: {sum(record['classes'][c] for c in LEADS)}" + (f"; voices: {record['voices']}" if args.voices else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
