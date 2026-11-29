# 52 — The indexer and the drafter (D-184)

2026-11-25. Status: decided by the curator; not built.

## Why

A lens reading today is one Sonnet call per batch of passages that drafts complete claims (subject,
predicate, object, quotation, rationale, role, time, ambiguities) and refuses anything outside the
inquiry's scope. Three costs follow:

- **Five reads per passage.** Each active lens reads the same passage again. For Actium, the lens
  finders chose 6,710 passage-readings across five lenses: about $195 at the $0.03 a passage the
  first six lens readings cost.
- **Relations off the event are lost.** A passage that says who married whom, or who held which
  office, is refused when it does not bear on the battle, though it would build out the graph.
- **No comparison with the graph.** A claim the graph already holds is drafted again from scratch
  instead of being added as another source's voice.

The curator: reading "should be focused on subject predicate object - compare to current graph";
"Perhaps it just documents the subjects, objects and predicates and then a seperate agent fleshes
it out?"; then "one hop, and add existing ones as voices automatically".

## The split

### 1. Indexer: cheap and wide

- **Model:** Haiku, in batches like the passage finder's.
- **Reads:** every passage of a source, once. No finder runs first, and no scope limit applies.
- **Returns, per passage, bare triples:**
  - subject and object as named in the text, with the in-scope entity id when the model can give
    one from the inquiry's entity list;
  - a predicate from the registry, or a proposed name when none fits (a predicate need, as now);
  - a short verbatim quotation, the words that carry the relation;
  - the lenses the triple bears on (the active lenses' own statements of relevance), with none
    allowed.
- **Includes event-to-event relations** (`triggeredBy`, `resultedIn`, `happenedBefore`, `partOf`).
  Story mode (doc 50) keys its "because" links to them.
- **Writes:** `index/<inquiry>--<work>.json`, a workflow file like the finds, with its prompt
  version, model, cost and refs.

### 2. Matcher: a script, not a model

Each triple is resolved and sorted:

| Class | Meaning | What happens |
|---|---|---|
| **existing voice** | this source already voices the fact | nothing new; a further passage adds evidence only to the source's own bare voice, never a second bare voice beside one drafted with a role, time or context |
| **existing** | the graph holds a non-rejected fact with this subject, predicate and object | added as this source's voice automatically (attributed, "according to" the Work), with the passage observation and the quotation; no approval needed, as verbatim extraction (2026-11-13) |
| **new, near** | both ends known, and both within the inquiry's scope (the event and its one-hop neighbours, the reader's scope) | goes to the drafter |
| **new, far** | both ends known, not both in scope | kept as a lead |
| **unknown entity** | an end the graph does not hold | kept as a lead, with the name as written |

The quotation must be found verbatim in the passage, or the triple is set aside, as the validator
does now. An automatic voice is still attributed, never asserted: only the curator promotes.

**Hops.** One hop: the event itself, or an entity linked to it by a fact that is not rejected or
superseded (the reader's current scope).

### 3. Drafter: the current reader, narrow

The Sonnet passage reader drafts full claims for the **new, near** triples only. It reads the
passage with its context window, as now, and is told which triples to draft. Lens readings become
drafter runs over the triples tagged with that lens, so a passage is read once by the indexer and
at most once more by the drafter.

### 4. Leads

Leads are kept in the index files and are shown in the Plan view as a count per source. A later
run, at the curator's choice, drafts leads around another entity: a person, a place, or the next
event. A lead is unreviewed: the explorer and story mode never voice one.

## What changes

- **Front door.** A new condition, `sourceNotIndexed`, plans one INDEX item per source. The READ
  conditions count new-near triples, not passages, so the price follows what will be drafted.
- **Recipes.** INDEX before READ. The lens FIND step from D-182 (4) is dropped. The finds already
  written stay as records.
- **Reader.** It gains a `--triples <index file>` mode, which drafts only the named triples.
- **Matcher.** A new module, `discovery/matcher.py`, with tests. It is deterministic and costs
  nothing to re-run when the graph changes.

## Cost, as estimated (to be checked on a pilot)

- **Indexing every passage of all fifteen Actium sources** (about 8,200 passages): roughly
  $30–40 at Haiku's prices. The finders cost $0.003 per 20-passage screen; triples need more
  output.
- **Drafting:** priced by the new-near count once the index exists, then brought to the curator
  as a plan.

## Pilot

Index one source first. Wikipedia, at 31 passages, is a good choice because it has already been
read by the general reader and the military lens. Compare the index with those readings: what did
the indexer miss, what did it add, and how many triples are existing, near and far. Then price
the full run.

## Pilot (2026-11-25): Wikipedia, *Battle of Actium*, 31 passages

Built: `discovery/passage_indexer.py`, `discovery/matcher.py`, `tests/test_matcher.py`. Index in
`index/actium-battle--wikipedia-en-battle-of-actium.json`.

- **Cost:** $0.024 for 31 passages (4 calls, prompt cached): about $0.0008 a passage, so all
  8,200 Actium passages would come to roughly $7, not the $30–40 first estimated.
- **94 triples:** 35 already Wikipedia's voice; 8 new voices added from facts other sources hold, and
  8 further passages as evidence; 27 near, for the drafter (two of them `died`, which needs a time);
  32 leads (1 far, 13 naming an entity not in the graph, 18 with no registry predicate). No
  quotation failed the verbatim check.
- **What it does not replace:** the general reader's Wikipedia reading holds 227 distinct claims, and
  the indexer matched 20. About 200 of the rest are the source's own narrated steps (depicted events:
  "Antony's fleet sails out of the straits (Wikipedia)") with their participants, places, parts and
  order. The indexer names such steps only as phrases (they fall to unknown entity). That narrative
  layer, which story mode is built on, still needs the general reader.
- **Fixed during the pilot:** a fact this source already voiced with a role or time got a second, bare
  voice (11 claims). They are superseded by the qualified voices, and the indexer now only adds
  evidence to a bare voice the source already has.
