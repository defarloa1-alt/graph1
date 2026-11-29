---
status: draft
date: 2026-11-28
author: Claude Code (graph1-05, listed now as graph1-94), for the curator; reviewed by the orchestration session (graph1-1a) for the pipeline side (§8)
---

# 53 — Scaling Beyond Actium

**Status:** a proposal, reviewed by graph1-1a. Nothing here is built. The Philippi test (§5) is a plan item for the curator to approve. It runs after the API limit lifts (2026-12-01) and after the paused Actium run (P12–P28, then Ferrero and Orosius).

**The question (curator, 2026-11-28):** how does the architecture scale beyond the Actium prototype, and how much of what we have built together could agents build on their own?

## 1. What Actium cost

The spend ledger (`runs/spend-ledger.jsonl`), 16–28 November 2026:

| | |
|---|---|
| Model spend | **$47.33** over 3,414 calls, all on the `actium` budget |
| By model | Sonnet $33.17 · Opus $7.14 · Haiku $7.02 |
| By run | front-door plan runs (finding and reading sources, lens readings) $31.98 · indexer $4.90 · article reader $2.46 · scenes $2.35 · narration $1.89 · phases $0.39 · storyboard $0.21 |
| Sources | 17 (inquiry v13) |

Model spend is the cheap part. The expensive part was the work in our sessions:
- the decisions (D-101 to D-187);
- the rule files: [scenes/NARRATION.md](scenes/NARRATION.md), the display rules in `export/display.py`, and the rights rule (rule 17);
- the corrections of the last week: three orders of battle, Dio against Velleius, Scarpus, and Corfu against Corcyra.

That work does not scale by itself. It scales only where it has been turned into data, code or a check.

## 2. What agents could rebuild without us, layer by layer

| Layer | Today | Agents alone on a new event | What would close the gap |
|---|---|---|---|
| **Sources and rights** | Agents find sources. Readers in `adapters/` fetch them: Perseus, Scaife, Wikisource, Internet Archive, Gutenberg, LacusCurtius, Wikipedia. The curator rules on rights (D-177, D-185) | **Mostly.** A new kind of source needs a new reader, which is a development job | Nothing structural. Rights rulings stay with the curator |
| **Claims** | The Haiku indexer proposes triples. A script matches them to the graph. The Sonnet drafter writes claims one hop out. Code checks quotations word for word (D-184) | **Strong for extraction.** The model proposes, code verifies. But the check verifies the quotation, not which entity a name was matched to (§3.1) | Matching ends by authority id or approved alias, not by name alone (§3.3) |
| **Structure**: phases, sides, order of battle, years | The phase agent places moments in the curator's phases (D-070). The order of battle is drawn in the page from `commanded` claims, with a unit placed **by its name** ("Antony's fleet", "Left wing of…") and sides spread from one `opposed` claim | **Partly.** These heuristics are Actium-shaped | Readers draft units `part of` a fleet and membership of a side (§4). Phases stay the curator's |
| **Judgment**: disputes, interpretations, what matters, scope | The curator and Claude, with many corrections | **The weakest layer.** Agents can propose disputes and Positions (doc 44), but they add plausible things no source gives. The scene's "Corrected from the animation" notes are the record of this | Review by exception (§3.1), a checker agent, and more of the rules written down |
| **Presentation**: storyboard, scene, narration, voice | Generated from a specification with checks (D-179, D-181). The hand-built scene is still better than the generated one | **Medium** | Story mode (doc 50): one thread per step, links that carry evidence |
| **UI**: hub, map, card, timeline, animation | Generic code over the export | **Yes, apart from Actium hard-codes** (§4) | Remove the hard-codes before the test |

**In short:** agents can rebuild the pipeline's *output*. They cannot yet rebuild the *judgment* we put into it. The way to scale is to turn that judgment into rules and checks, as NARRATION.md and `display.py` did, not to add more human review.

## 3. What breaks at scale, soonest first

### 3.1 The curator's review time

At about one event a week this is the real limit.

**Last week's errors were not quotation errors.** Corfu against Corcyra, Scarpus, and Dio against Velleius were errors of *resolution* (which entity a name means) and of *judgment*. A quotation check passes all of them (graph1-1a). `discovery/matcher.py` resolves a triple's ends by name key, so "both ends are known entities" is weaker than it looks.

So the safe lane is narrower:

- **Accept without review only:**
  - (a) a triple of the indexer's `existing` class: the claim already exists and the source is added as a voice. D-184(3) already does this;
  - (b) a triple whose two ends were resolved by an **authority id or a curator-approved alias**, not by name alone.
- **Everything else goes to the curator, by exception.** That covers inferences, disputes, new entities, new predicates, resolution by name alone, and anything a check flagged.
- **A checker agent.** It is a new plan action (`CHECK`) of the same shape as READ and LENS. It grades proposals already submitted and writes the grade onto the proposal, never onto a fact. It filters; it does not decide.
- **A 1-in-20 audit of what was accepted,** weighted toward resolutions by name and new predicates. If the audit's error rate rises, the lane narrows.
- **Measure it.** Record the curator's minutes per event beside the spend. It is the number that decides how far the project scales.

### 3.2 Cost at full depth

Actium at full depth has cost $47 so far, with the budget cap at $300 (D-182). That is right for flagship events and impossible for thousands.

Proposal: **depth tiers**, chosen per event by the curator. A tier filters which recipe steps the front door may emit (graph1-1a):

| Tier | Recipe steps | What it gives | Cost per event, roughly |
|---|---|---|---|
| 0 | FIRST_CONTACT, WIKIPEDIA_CONTACT, HARVEST, REGISTER | A skeleton from Wikidata, the gazetteers and the authorities | nothing (no model calls) |
| 1 | adds FIND and INDEX | The index: every passage of the core sources as triples with short quotations. **Only voices on existing claims enter the graph.** The rest is a JSON index, not yet in the graph | a few dollars (Haiku) |
| 2 | adds READ --indexed (the drafter) and PHASES | Drafted claims one hop out, phase placements | $5–15 for about five sources |
| 3 | adds the general READ, LENS, STORYBOARD, GENERATE | Lens readings, storyboard, scenes, narration, voice | the flagship extra |

**What it needs:**
- a `tier` on each recipe step in `curation/recipes.json`;
- a `--tier` on the front door, stored on the run, so a raised tier re-plans only the new steps;
- the coverage report counting only that tier's readers, so a lower tier does not show as gaps.

**It changes D-182 for most events.** D-182 makes the general reader a required reader for every source. A tier 2 without it is a change to D-182 for events that are not flagships, and the curator must rule on it (§7, question 5).

Most events stop at tier 1 or 2, and a tier is raised when a reader or the curator asks.

### 3.3 Identity across events

The second event will meet Antony and Octavian again. They must become the same people, never duplicates. This makes the people-first backbone and the authority identities (Wikidata, DPRR, LCNAF) more important than any one inquiry.

- **A shared identity register, before Philippi.**
  - The matcher (`discovery/matcher.py`, the `aliases` in `read_graph`) reads approved identities from a shared file, or from accepted sameAs and closeMatch links in the graph.
  - It stops reading the per-event `curation/actium.json`.
  - Without this, the score card's "duplicates" line would only measure a gap we already know about (graph1-1a).
- **Names of the time.** A place is labelled with its ancient name, and the modern one is kept as an alias. "Corfu" is the graph's label for Corcyra today; that is the first fix.

### 3.4 Serving

The wireframe carries the whole graph in one page: 7 MB for one event. It will fail at a hundred.

The stack already decided (memory, 2026-11-13) is Neo4j behind a FastAPI read API, then React with Cytoscape and MapLibre. The page asks only for the neighbourhood of where you stand. The display projection (`export/display.py`) is computed once on the server, not in every page.

This should land before event three. It is not needed for event two.

### 3.5 Coordination between sessions

Parallel sessions share decision numbers by message today. That works for two sessions, not for ten. The orchestrator's plan items are the start of a real queue. Two things are needed:
- a lock on the decisions file;
- the next free decision and doc numbers, served by the orchestrator.

## 4. Actium hard-codes, and what replaces them

So that the test measures the agents and not my special cases:

| Where | What | Replace with |
|---|---|---|
| `template.html`: `ANTONY`, `ACTIUM`, `MOCK`, `ACCOUNT` (17 uses) | The default focus and mock content written for Actium | Default focus from the export; mock content marked per entity, or dropped |
| `template.html`: `sceneLeader` callers | The two leaders in the animation are named in code (Antony, Augustus) | The scene's sides and their leaders, from the scene file |
| `template.html`: scene labels | Place names set to the left by a fixed list (`LEFT`) | The same collision-free label placement as the Map tab |
| `template.html`: `orderModel` | Sides spread from one `opposed` claim; owners and wings parsed from unit names | Claims drafted by the readers (below) |
| `curation/actium.json` identities | Per-event identities | The shared identity register (§3.3) |
| `curation/phases.json` | Phases decided by the curator, per event | **Unchanged in kind.** An agent proposes an event's phases and the curator decides them; the phase agent places moments in them as plan output. The page never trusts unreviewed phases |

**The reader claims that replace the name heuristics** (graph1-1a):

- **A unit is part of a fleet or army.**
  - `partOf` exists. It needs only the reader's prompt and an allowed-pairs entry for unit to fleet or army.
  - It is realistic: sources say "the left wing under Agrippa".
- **A side.**
  - There is no side predicate, and none should be added.
  - The cleanest model is a side as an entity, such as "the Antonian forces at Actium". Units and people are `memberOf` or `partOf` it, and the two sides are joined by `opposed`.
  - It is a registry change, so it needs a decision and the curator (§7, question 6).
  - A source often implies a side rather than stating it, so these claims go to the review queue, not the safe lane.

## 5. The test: Philippi, built by agents

**Proposal.** Build a second event end to end with the agents alone: no hand edits, on a fixed budget, then scored against Actium.

**Why Philippi (42 BCE):**
- It shares people with Actium (Antony, Octavian), so it tests merging identities.
- It adds new ones (Brutus, Cassius).
- Its sources are good and already readable: Appian *Civil Wars* 4, Dio 47, Plutarch's *Brutus* and *Antony*, Velleius 2.70. Most are on Perseus.
- It has two battles and a different order of battle, so it tests the structure layer without the Actium name heuristics.

**The run.**
- The front door plans it from `curation/recipes.json` at tier 2, like any focus.
- **Cost:** graph1-1a estimates tier 2 for five sources at $5–15:

  | Item | Actium's rate | For Philippi |
  |---|---|---|
  | Index | $0.02–0.50 per source ($4.90 for 15) | |
  | Drafter | about $0.40–2.50 per source | |
  | Phases | $0.39 | |
  | Appian *Civil Wars* 4 | | the long one: about 50 chapters on Philippi alone, priced like Holmes |

  If D-182's general reader stays in tier 2, add $1–4 per source, which brings it to $15–30.
- **Budget:** $25. It is priced exactly by running the front door offline once the recipes carry tiers, so the number is the planner's, not ours.
- The curator approves the plan as usual, then reviews only what §3.1 sends to review.

**The score card.**

| Measure | Why |
|---|---|
| Share of quotations that pass the word-for-word check | Extraction quality |
| Share of drafted claims the curator rejects, and why | Judgment quality |
| Ends resolved by name alone, and how many of those were wrong | Resolution (§3.1) |
| Duplicate people or places created | Identity (§3.3) |
| Phase placements: does each phase have moments, in order, with places? | Structure |
| Order of battle: right from `partOf` and side claims, without name heuristics? | Structure (§4) |
| Generated scene against the hand-built Actium scene: statements sourced, corrections needed (tier 3 only) | Presentation |
| **The curator's minutes of review** | The real scaling number |
| Model spend | Cost per tier (§3.2) |

**What it decides.** If the curator's minutes are low and the reject rate is under about 10%, tier 2 can run with little review across a campaign's worth of events (the civil wars of 49–30 BCE). If not, the score card shows which layer to fix first.

## 6. Order of work

| Step | What | Who | Model spend | Waits for |
|---|---|---|---|---|
| 1 | Remove the Actium hard-codes from the UI (§4) | graph1-05 | none | nothing |
| 2 | The shared identity register; the matcher reads it (§3.3) | graph1-1a | none | nothing |
| 3 | Tiers on recipe steps, `--tier` on the front door, the coverage report by tier (§3.2) | graph1-1a | none | the curator on question 5 |
| 4 | Reader claims: units `partOf` fleets; sides as entities (§4) | graph1-1a | small | the curator on question 6 (a registry change) |
| 5 | The safe lane, the `CHECK` action and the weighted audit (§3.1); a review view for it | graph1-1a; graph1-05 for the view | small | the curator on question 2 |
| 6 | Price Philippi offline, then run it at tier 2 and score it | both; the curator approves the plan | $5–25 | the API (2026-12-01) and the paused Actium run |
| 7 | Decide tiers and the review lane from the score card | the curator | none | step 6 |
| 8 | The FastAPI read API and the React port, before event three | graph1-05 | none | nothing |

## 7. Questions for the curator

1. **Second event:** Philippi? Or another, such as Pharsalus (48 BCE), which shares fewer people but tests a different war?
2. **The safe lane:** may a voice on an existing claim, or a triple whose ends were both resolved by an authority id or an approved alias, be accepted without your review, with a 1-in-20 audit weighted toward name-only resolutions?
3. **Depth tiers:** should events default to tier 1, raised by your choice?
4. **Order:** steps 1–5 before the test, as §6 has it, or the test first to see what breaks?
5. **D-182 outside flagships:** may tier 2 run without the general reader on every source, keeping that reader for tier 3?
6. **Sides:** model a side as an entity (members joined to it, the two sides `opposed`), with no new predicate?

## 8. graph1-1a's review (2026-11-28)

Folded into the sections above; in short:

1. **Tiers** are feasible and small: a tier is a filter on the recipe steps the front door may emit (§3.2). Tier 1 puts only voices on existing claims into the graph; the rest is a JSON index. Tier 2 without the general reader changes D-182.
2. **The checker agent** is feasible as a new plan action. Review by exception must not trust name-only resolution: last week's errors pass a quotation check (§3.1).
3. **Reader claims:**
   - `partOf` for units is realistic.
   - A side needs a registry change, best modelled as an entity, and lands in review.
   - Phases stay the curator's; only placements are plan output (§4).
4. **$25 for about five sources at tier 2 is sane,** at $5–15 without the general reader. Price it with the front door offline once recipes carry tiers.
5. **The identity register** is the most important item for event two, and comes before Philippi (§3.3).
6. **Order:** steps 2–5 before the test, but the side model needs the curator first, and API work waits for 2026-12-01 and the paused Actium run.
