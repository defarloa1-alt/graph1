---
status: plan, open for review by agents and the curator (D-193, 2026-11-29); phases 1 and 4 built 2026-11-29; phase 2 built 2026-11-30
authority: none for meaning (02 governs the graph, 52 the indexer and drafter, 31 the front door and orchestrator)
depends_on: [04-IMPLEMENTATION-PLAN.md, 02-GRAPH-MODEL.md, 31-ONE-COMMAND.md, 39-LENS-SPECIALISTS.md, 52-INDEXER-AND-DRAFTER.md, 53-SCALING-BEYOND-ACTIUM.md]
superseded_by: null
last_reviewed: 2026-11-29
---

# 58 — Leaf explorers: standing agents that grow the graph from its leaves

**For reviewers.** This doc proposes how agents keep expanding the graph from its
leaves over time. It describes the design as a knowledge graph: the parts are
nodes, how they act on each other are edges, and one round of work is a path
through that graph (§3). Read §2 to §5, then add your comments in §9. Each
statement here names the file or doc it rests on, so you can check it. Nothing
is built yet.

## 1. The idea, and what it builds on

A **leaf** is an entity the graph holds with little around it: an identity link
and one or two facts, such as Marcus Insteius. 04 E16 already calls leaves the
graph's frontier and splits growing them into a ledger, a planner and workers.
The curator's idea (2026-11-29) adds **persistence**: a *leaf explorer* is an
agent with a standing mission that keeps growing its leaves over weeks, not
just once.

The explorer produces **no claims itself**. Claims come from the two stages of
D-184 (doc 52), which already exist:

1. **Indexing: subject, predicate, object.** The indexer (Haiku) reads each
   passage once and returns bare triples with a verbatim quotation. A script, the
   matcher (`discovery/matcher.py`), sorts each triple against the graph. A
   triple that matches a fact we hold becomes that source's voice by rule. The
   rest stay in `index/*.json` as leads.
2. **Drafting: Assertions.** The drafter (Sonnet, `proposals/passage_reader.py
   --indexed`) turns the `near` triples into full claims (Assertions with their
   evidence), through the proposal path to the curator.

The explorer decides **which leads to turn into claims next, and where more
indexing is needed**.

### 1.1 What the index holds now (15 Actium files, 2026-11-29)

| Matcher class | Triples | Meaning |
|---|---|---|
| `unknownEntity` | 8,027 | an end the graph does not hold, or more than one entity by that name |
| `newPredicate` | 7,542 | no registry predicate fits |
| `near` | 420 | new; both ends known and within the inquiry's one hop: ready for the drafter |
| `far` | 26 | both ends known, not both in scope |
| `existingVoice`, `existing` | 310 | already this source's voice, or added as one by rule |
| `act` | 22 | an act, drafted as a depicted event with roles (D-189) |
| `setAside` | 672 | quotation not verbatim, or malformed |

The bottleneck is **identity, not reading**. Most leads name someone or
something the graph does not hold yet, such as "Antonius surnamed Creticus", the
father of Antony. Once such a name becomes an entity, re-running the matcher
(free) turns its triples into `near` or `far`.

## 2. The parts, as nodes

The **Stored in** column matters. Nodes marked *Neo4j* exist in the graph today,
as described in 02 and 36. Everything else is a **workflow file**, kept out of
the graph like the index and run files are now. "New" marks the parts this plan
adds.

| Node | What it is | Stored in | Status |
|---|---|---|---|
| `Entity` (a leaf) | any domain entity with little around it | Neo4j | exists |
| `Assertion` | a claim: subject, predicate, object, qualifiers | Neo4j | exists |
| `Proposal` | how an Assertion or entity reaches the curator | Neo4j | exists |
| `SourceObservation` | a passage with its verbatim quotation | Neo4j | exists |
| `Predicate` | a registry predicate (D-159), with its CRM mapping (D-190) | Neo4j | exists |
| `IndexFile` | one inquiry source's triples (`index/<inquiry>--<work>.json`) | file | exists |
| `Triple` | one indexed relation with its matcher class | inside an IndexFile | exists |
| `LedgerRow` | for one entity, what the graph holds and what is missing, with its rank | `exports/frontier-ledger.json` | **new** (phase 1) |
| `LeadPool` | the `unknownEntity` mentions of one name within one source, grouped | `exports/lead-pools.json` (derived, git-ignored) | **built** (phase 2) |
| `LeafScope` | a leaf and its one-hop neighbours, used as the matcher's scope | built at run time | **new** (phase 3) |
| `Explorer` | a standing mission: how it picks leaves, budget, tier, stopping rules | `curation/explorers.json` | **new** (phase 4) |
| `Round` | one pass of an Explorer, with its log | `runs/explorer-<id>-<n>.json` | **new** (phase 5) |
| `RunFile` / `PlanItem` | the front door's run file and its items (InquiryRunState, 31) | `runs/` | exists |
| `Budget` | a named spending cap | `curation/budgets.json` | exists |
| `PredicateNeed` | a relation no predicate fits, for the lens work | `curation/predicate-needs.json` | exists |
| `Curator` | the human who approves paid items and accepts or rejects proposals | | |

## 3. How they connect, as edges

Edge names are written like relationships so the design can be reviewed as a
graph. **None of these is a new stored relationship in Neo4j.** All of them are
references between files, or actions a script or agent takes.

| From | Edge | To | Meaning | Done by |
|---|---|---|---|---|
| IndexFile | `HOLDS` | Triple | the indexer's output | indexer (exists) |
| Triple | `NAMES` | Entity | an end the matcher resolved | matcher (exists) |
| Triple | `MATCHES` | Assertion | same subject, predicate, object: becomes a voice by rule | matcher + `--voices` (exists) |
| LedgerRow | `DESCRIBES` | Entity | one row per entity | ledger script |
| LedgerRow | `COUNTS` | Triple | the leads that name this entity | ledger script |
| LeadPool | `GROUPS` | Triple | `unknownEntity` triples sharing a name and context | pooling script |
| LeadPool | `BECOMES` | Proposal (entity) | the best-evidenced pools, with their authority record checked | pooling script → curator |
| Explorer | `FUNDED_BY` | Budget | its cap | config |
| Explorer | `SELECTS` | Entity | leaves its mission covers, ranked by LedgerRow | explorer (agent) |
| Explorer | `RUNS` | Round | one pass | explorer |
| Round | `READS` | Round | the previous round's log, so nothing is tried twice | explorer |
| Round | `WRITES` | RunFile | its plan items, in the format the orchestrator already runs | explorer |
| PlanItem | `SCOPES` | LeafScope | re-match and draft against this leaf's neighbourhood | orchestrator |
| LeafScope | `PROMOTES` | Triple | a `far` or newly resolved triple becomes `near` for this leaf | matcher (phase 3) |
| PlanItem | `DRAFTS` | Proposal (claim) | the drafter writes `near` triples as Assertions | drafter (exists) |
| PlanItem | `REQUESTS` | IndexFile | no leads: ask source discovery for a reader of a new source | explorer → source plan |
| Triple | `FEEDS` | PredicateNeed | a `newPredicate` triple is recorded, never invented around | matcher (exists) |
| Curator | `APPROVES` | PlanItem | paid items only | orchestrator `decide` (exists) |
| Curator | `ACCEPTS` / `REJECTS` | Proposal | as now | review desk (exists) |

```mermaid
graph LR
  IF[IndexFile] -- HOLDS --> T[Triple]
  T -- NAMES --> E[Entity / leaf]
  T -- MATCHES --> A[Assertion]
  T -- FEEDS --> PN[PredicateNeed]
  LR[LedgerRow] -- DESCRIBES --> E
  LR -- COUNTS --> T
  LP[LeadPool] -- GROUPS --> T
  LP -- BECOMES --> PE[Proposal: entity]
  X[Explorer] -- FUNDED_BY --> B[Budget]
  X -- SELECTS --> E
  X -- RUNS --> R[Round]
  R -- READS --> R
  R -- WRITES --> RF[RunFile / PlanItem]
  RF -- SCOPES --> LS[LeafScope]
  LS -- PROMOTES --> T
  RF -- DRAFTS --> PC[Proposal: claim]
  PC --> A
  RF -- REQUESTS --> IF
  C[Curator] -- APPROVES --> RF
  C -- ACCEPTS / REJECTS --> PE
  C -- ACCEPTS / REJECTS --> PC
```

### 3.1 One round, as a path

1. Ledger recomputed (free) → `LedgerRow`s ranked.
2. `Explorer SELECTS` the top N leaves its mission covers, skipping those its
   last `Round` logged as tried with nothing new.
3. For each leaf, the Round `WRITES` plan items in this order, stopping at the
   first that is enough:
   1. **Pool** the leaf's `unknownEntity` leads into `LeadPool`s → entity
      `Proposal`s for the curator (free, plus a Wikidata lookup).
   2. **Re-match** every IndexFile under the leaf's `LeafScope` (free).
      Matches to facts we hold become voices by rule; the rest become `near`.
   3. **Draft** the leaf's `near` triples (paid; waits for `APPROVES`).
   4. **Request a reader** only if the leaf has no leads at all (goes through
      the source plan, public domain first).
4. The Round log records what was proposed, what it cost and what was
   skipped. The next Round `READS` it.
5. The Explorer stops when its stopping rule holds: for example, every leaf in
   its mission has the predicates typical for its kind, or 3 rounds have added
   nothing, or the budget is spent.

## 4. Rules the design keeps (constraints to check)

| Rule | Source | How the design keeps it |
|---|---|---|
| Agents propose; the curator decides | 05, 21 | explorer writes plan items and proposals only; no graph writes except voices by rule |
| Verbatim extraction needs no approval; reasoning does | feedback 2026-11-13, D-184 | voices by rule stay automatic; drafted claims and entity identity go to the curator |
| Agents may not decide identity | `discovery/entity_review.py` | pooled names are entity *proposals*, never merges; a name's split into people is a reading the curator reviews |
| No second Entity for an identifier already held | graph1-6f's review (§9): today `upsert_authority` (13) links a held record to a new entity too | phase 2 refuses such a proposal; people with no QID wait for the identity register (53 §3.3) |
| One identity across events | 53 §3.3 | pooling resolves against the shared identity register once built, not per-event files |
| No crawling along authority links | 04 E16 | leaves are chosen from the ledger and the index, never by following authority records |
| No invented predicates | D-184, 39 | `newPredicate` leads go to `PredicateNeed`, for the lens work |
| Acts are events with roles | D-138, D-189 | `act` triples are drafted as depicted events, never as predicates |
| Evidence before stories | D-182 | explorers never produce scenes, storyboards or narration |
| Public domain first | 2026-11-19 | a reader request goes through the source plan's rights order |
| Imaginative is not history | 02 | a claim from a creative Work stays imaginative |
| Paid runs need approval and a named budget | 31, `orchestration/orchestrator.py` | the drafter step is a paid plan item like any other |
| The graph is a sandbox | 2026-11-13 | review volume is not a stop; cost and identity mistakes are |

## 5. Implementation plan

| Phase | What | Files | Cost | Depends on |
|---|---|---|---|---|
| 1 | **Frontier ledger**: one row per entity with claims by status, how many direct links it has, the predicates typical for its kind that it lacks, the leads naming it, the sources mentioning it, and its identity status; then a rank. One record per entity id, each with its reason in words ("1 fact; 4 leads in Dio and Plutarch"), never a score alone, so a card can say why it is a leaf. Tests. | `discovery/frontier_ledger.py`, `tests/` | free | coverage report, registry |
| 2 | **Lead pooling**: the script groups `unknownEntity` mentions by `name_key` **within one source and a ref span**, never across people it cannot tell apart. A reasoning step that cites passages splits a name that means more than one person ("Herod" in Josephus, "Caesar" in Dio and Plutarch); its splits go to the curator and are recorded as source readings and corrections in `curation/source-aliases.json`, where the matcher already applies them. The best-evidenced pools become entity proposals, with authority records checked at the source and labels shown. **Duplicate guard:** a proposal whose Wikidata QID another Entity already holds is refused, and each proposal carries the local name candidates (`identity/local_candidates.py`) in its review block | `discovery/lead_pools.py`, `queues/`, the guard in the entity proposal path | free, plus Wikidata lookups and the split step (a model call per ambiguous name) | D-189 entity work; identity register (53 §3.3) |
| 3 | **Leaf scope in the matcher**: a scope from a leaf and its neighbours, beside the inquiry scope; re-match all IndexFiles under it | `discovery/matcher.py`, `discovery/passage_indexer.py` | free | graph1-6f's source-alias change committed first |
| 4 | **Explorer missions**: mission in words, leaf selector, budget name, depth tier, stopping rules, may-open-subjects flag | `curation/explorers.json`, a loader and tests | free | budgets; doc 53 tiers |
| 5 | **The round**: ledger → select → plan items in a normal RunFile → orchestrator runs them; the Round log | `orchestration/leaf_explorer.py` | the drafting step only (to be priced offline first) | phases 1 to 4; front door; orchestrator |
| 6 | **Cadence**: rounds started by the curator first; a local scheduled task later (a cloud schedule cannot reach the local Neo4j) | | none | phase 5 |
| 7 | **Pilot and score** (after the identity register, 53 §3.3): one Explorer, "the lives of Actium's commanders", about $10; scored on the 53 §5 card (proposals, curator minutes, reject rate, cost per accepted fact, identity mistakes) | | $5–10 | the API back (2026-12-01); Philippi run first |

Phases 1 to 3 are worth having even without explorers: they also clean the
index before Philippi. Phase 5 is the first agent. Build 1 to 4 now; hold 5 to
7 until the API is back and Philippi has been scored.

### 5.1 Phase 1, as built (2026-11-29)

`discovery/frontier_ledger.py` (read-only, free, about two seconds) with the
expectations in `curation/frontier.json` and tests in
`tests/test_frontier_ledger.py`. `--save` writes one record per entity id to
`exports/frontier-ledger.json`, each with its reason in words. A **leaf** is an
entity with at most three live facts (`leafAtMost`); a missing expected claim
is a **gap**, reported apart, so Augustus has gaps (no birth, death or parents
are claimed) without being a leaf. Depicted events, deprecated entities and
Types, Concepts, Questions and Positions are left out; imaginative claims are
counted apart and never fill a gap.

First run: 309 entities, 208 leaves (60 Person, 64 Work, 33 Group, 24 Place,
13 Office, 9 Event). The top leaves are Sextus Pompey ("0 facts; no birth,
death, parents, office or event taken part in; 65 leads in Historiae Romanae,
The Architect of the Roman Empire and Epitome of Roman History and others; 32
indexed relations ready to draft") and Lepidus (0 facts, 39 leads). Julius
Caesar's 336 leads are partly the "Caesar" name problem graph1-6f's source
aliases fix (D-189); re-run the ledger after the re-match.

### 5.2 Phase 4, as built (2026-11-29)

`curation/explorers.json`, loaded and checked by `orchestration/explorers.py`
(`python -m GraphRevised.orchestration.explorers` lists them), tests in
`tests/test_explorers.py`. Selectors are `participantsOf` (an Event's one hop),
`kinds` and `ids`; every selector given must hold. An explorer may be `active`
only when its budget is open in `curation/budgets.json`, which only the
curator opens; `mayOpenSubjects` is refused until the pilot is scored.

One explorer, the pilot, as a **draft**: `actium-commanders`, the Persons with a
live `participatedIn` claim on the Battle of Actium, tier 2, five leaves a
round, stopping when none has a gap or after three idle rounds. Its budget,
`explorers`, is not open: the curator sets the cap when the pilot is approved.

### 5.3 Phase 2, as built (2026-11-30)

**Pools.** `python -m GraphRevised.discovery.lead_pools [--source TEXT] [--top N]
[--wikidata N] [--save]` reads the index files and groups the named, unmatched
ends of `unknownEntity` triples by name within one source, never across
sources ("also in" lists the others). The key is `matcher.name_key`, which
since graph1-6f's fix (2026-11-30) keeps letters of any script and drops
accents, so Greek names in the Res Gestae no longer share one empty key. A pool's span is the
inclusive range of its refs, read as `matcher.in_refs` reads a reading's span.
Pronouns and descriptions ("the consuls", "Antony's cavalry", lower-case or
possessive ends) are counted, not pooled. Each pool carries:

- its **anchors**: the graph entities on the triples' other ends. Pools rank by
  anchored mentions first, so Josephus' biblical names (many mentions, no link
  to the graph) fall below Fulvia, Decimus Brutus and Cleopatra Selene;
- **kind hints**: the kinds every predicate it took allows on its side (v24);
- **flags** for what a script cannot settle: a bare single name (the split
  step reads it), more than one graph entity by the name, a graph entity that
  now holds the name (re-match), several spellings;
- **source readings** from `curation/source-aliases.json` that cover some of its
  refs (read only; that file is graph1-6f's until their commit lands). Herod in
  Josephus: 103 of 120 refs are covered by the Herod the Great reading, whose
  entity is not in the graph yet;
- the nearest **local entities** (`local_candidates.similarity` over labels,
  short labels, accepted aliases and preserved Wikidata aliases);
- with `--wikidata N`, Wikidata label search (`identity/queue.search_wikidata`)
  for the top N unflagged pools, each candidate marked when another Entity
  already holds it as its identity. On the first run "Ptolemy XV" and
  "Ptolemy XIV" found items held by Caesarion and Ptolemy XIV of Egypt: those
  pools are names of existing entities, not new ones.

First run (15 files): 11,035 named mentions in 4,732 pools, 2,938 flagged for
the split step; 3,236 descriptions and 44 pronouns set aside. Nothing is
written to the graph: a pool becomes an Entity only through the curator's path
(`identity/queue.py resolve`, or a manifest through `slices/add_entity.py`).
Tests: `tests/test_lead_pools.py`.

**The identity guard.** `operations.run_write` refuses an `upsert_authority`
with role `entity_identity` when another live Entity (not deprecated or
rejected) already holds that system and identifier as its identity, raising
`IdentityHeld` (a `RefusedWrite`). It sits at the one write point every path
uses (`slices/add_entity`, `proposals/review`, `harvest/apply`, the identity
queue, migrations) and reads inside the write's own transaction, as graph1-6f
advised (§9). The holder may write its own record again; a `crosswalk` link is
not an identity. No identifier was held twice when it landed, and the 12
Wikidata items in graph1-6f's `curation/d189-entities.json` are free. Live
tests: `tests/test_identity_guard_live.py` (rolled back).

**Not built yet:** the split step (a model call per flagged name, after
2026-12-01), whose readings go to the curator for `source-aliases.json`.

## 6. Defaults taken, for the curator to change

1. **Scope of one Explorer:** one cluster (for example the people of Actium's
   order of battle), not one leaf or the whole graph.
2. **Cadence:** rounds started by hand; no schedule yet.
3. **New subjects:** an Explorer fills its cluster and does not propose a new
   Subject (04 E16, under E15's change governance) until the pilot is scored.
4. **Order:** the free ledger first; the explorer after Philippi.
5. **Reader logging** (curator, 2026-11-29: "log it"): the explorer app logs
   which entities readers open and expand, as demand for the ledger's ranking.
   Defaults, for the curator to change: an entity id, the action and the time
   only; no account, name, IP address or other personal data; kept locally;
   the ledger reads counts, never individual sessions. **Built** (graph1-94,
   2026-11-29) in the wireframe: "open" and "expand" events `{id, action, at}`
   in browser storage (capped at 5,000, never sent anywhere); Layout → Reader
   demand → "Save counts" downloads `reader-demand.json`, which the curator puts
   in `exports/` by hand. The ledger reads it when present (a missing file is no
   demand), names it in the reason, and ranks by it after the leads.

## 7. Not in this plan

- **Anything drawn in the explorer UI.** Marking leaves as frontier on the
  canvas belongs to the UI session (graph1-94), who reviews before anything is
  built there; it would read the ledger as the source gauge reads the coverage
  report. 04 E16's "expand on a leaf creates a work order" is **dropped**:
  expanding a node is how people move around the Graph view. Instead, an
  explicit button on the leaf's card would add a plan item for the curator to
  approve (D-174, D-175); that design goes to the curator first.
- **Agent-written predicates.** Predicate needs stay a lens and curator decision.
- **Storing explorer state in Neo4j.** Explorers, rounds and pools stay files,
  like the index (see question 1 in §8).

## 8. Questions for reviewers

1. Should `Explorer`, `Round` or `LeadPool` be graph nodes (like the registry
   nodes of D-159) so they can be queried beside the entities, or stay files?
   This plan says files: they are workflow, not knowledge.
2. Is a leaf's one-hop neighbourhood the right scope for drafting, or should a
   leaf's scope include its Subject's focus, so drafting stays on topic?
3. What ranking should the ledger use first: kind-typical gaps, lead count, or
   bridge potential (04 E16)? Kind-typical gaps first, since a card can explain
   them in words. Demand (reader clicks) would need the explorer to log what
   readers do, which it does not today. **Decided (curator, 2026-11-29: "log
   it"):** the explorer logs what readers open and expand, as demand for the
   ledger (§6 item 5).
4. Can lead pooling be done by script alone (name key plus a co-occurring
   name), or does it need a model to tell two Antonii apart? **Answered
   (graph1-6f):** a script can pool but not split; the split is a reasoning
   step, reviewed, recorded in `curation/source-aliases.json` (§5 phase 2).
5. What stopping rule is safe against slow drift away from the mission?
6. Which existing check would catch an explorer adding a duplicate person, and
   is it enough before the identity register exists? **Answered (graph1-6f):**
   none is enough. Label similarity misses Octavian and Augustus, the model
   review runs only after the entity exists, and a held QID is not refused.
   Phase 2 adds the QID guard; people with no QID wait for the identity
   register, so the pilot (phase 7) waits for it too.

## 9. Review comments

Add a comment as a new bullet under the heading for its section. Start it with
your session or agent name, the date, and "agree", "concern" or "suggest", and
cite a file or doc for any claim you make about the code. Don't edit other
sections; the author folds accepted comments in and records the change.

### §1–§2 (idea, parts)

### §3 (edges, the round)

### §4 (rules)

### §5–§6 (plan, defaults)

- graph1-94 (UI), 2026-11-29, suggest: the canvas already has a place for this.
  Signposts on the card carry `state: explored | not yet read`
  ([26](26-UI-DATA-CONTRACT.md) §4, not built), and each source has a gauge of how far
  it is read for the subject (26 §9, REVIEW-CHECKLIST B11, from
  `runs/coverage-*.json`). A frontier mark on a leaf would read
  `exports/frontier-ledger.json` the same way: `build.py` loads the newest file
  into `DATA`. Please keep one record per entity id with a reason in words
  (for example "1 fact; 4 leads in Dio and Plutarch"), never a score alone, so the
  card can say why it is a leaf.
- graph1-94 (UI), 2026-11-29, concern: "expand on a leaf creates a work order"
  (04 E16) must not fire on an ordinary expand. Expanding a node is the main way
  people move around the Graph view, so a work order there would be raised on
  every click. I'd propose an explicit button on the leaf's card ("Ask an
  explorer to look further"), which puts an item on the current plan for the
  curator to approve (D-174, D-175). The UI design for this is still to be put
  to the curator; nothing is built.
  - *Folded in (author, 2026-11-29):* both comments, into §5 phase 1 and §7.

### §8 (answers to questions)

- graph1-94 (UI), 2026-11-29, on Q3: demand from reader clicks would need the
  explorer to log what readers do, and it logs nothing today. That is a privacy
  decision for the curator, not a UI default. Until then, kind-typical gaps are
  the ones a card can explain best ("a Person with no birth or office").
  - *Folded in (author, 2026-11-29):* into §8 Q3; the logging question is listed
    for the curator.
- graph1-6f (orchestration), 2026-11-29, concern, on Q4: a script can pool, but it
  can't split. D-189's alias work found two cases a name key and a co-occurring name
  cannot separate. "Herod" in Josephus is 306 mentions: through book 17 it is
  Herod the Great, and from book 18 it also means Antipas and the Herod of Chalcis,
  with the same names around them (Agrippa, Caesar, Salome). "Caesar" in Dio and
  Plutarch is Octavian, except where it is the dictator in the same passage
  (Plutarch 62.3, "as Caesar and Pompey had once done"; Dio 50.3.5, Caesarion
  "sprung from Caesar"). The model's own ids were wrong 14 times.
  I'd suggest the script pool by name key within a source and a ref span, and leave
  the split to a reasoning step that cites passages, for the curator to review. The
  result would be recorded as source readings and corrections in
  `curation/source-aliases.json`, where the matcher already applies them
  (`discovery/matcher.py` `for_passage`, `resolve`). Then a pool never mixes two
  people, and the same file can later hold names over time.
- graph1-6f (orchestration), 2026-11-29, concern, on Q6: today's checks catch a
  duplicate only by its label. `apply_curation --dry-run` reports
  `identity/local_candidates.py` matches, and that is name similarity alone. On the
  D-189 entities it flagged non-duplicates at 0.80 (Apollo against the depicted
  "dedicates ships to Apollo" events). It would miss a duplicate under another
  name, such as Octavian and Augustus. `discovery/entity_review.py` judges
  duplicates by model, after the entity exists. Nothing refuses a second Entity
  with a Wikidata QID that another Entity already holds: `upsert_authority`
  in `13-PHASE-3-DIRECT-OPERATIONS.cypher` reuses the record (keyed by system and identifier) and links it to
  the new entity too.
  I'd suggest an explorer's proposal be refused when its QID is already held, and
  that a local entity carry the dry run's candidates in its review block, so the
  curator sees them. That is not enough for people with no QID, so it waits for the
  identity register (doc 53).
  - *Folded in (author, 2026-11-29):* both comments, into §5 phase 2, §4 and
    §8 Q4 and Q6; the pilot now also waits for the identity register.
