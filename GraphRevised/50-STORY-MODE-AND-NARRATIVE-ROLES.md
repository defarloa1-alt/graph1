---
status: draft
date: 2026-11-25
author: Claude Code (graph1-05), for the curator; sent to graph1-1a for review
---

# 50 — Story Mode: a Narrative Thread over the Evidence

**Status:** a draft for the curator and the orchestration session (graph1-1a). Nothing here is built. Under D-182, building waits until the Actium readers and lens runs are done.

## 1. Why

The curator, 2026-11-25: the Actium animation "is a bit disjointed with focus on the sources and not the narrative". It is disjointed in both what is heard and what is seen.

The cause is the design, not the sources:

1. **The narrator is held to one statement at a time** ([scenes/NARRATION.md](scenes/NARRATION.md) §1). Rule 1 also forbids it to add anything. A "so", a "because" or a "meanwhile" is a claim, so the narrator cannot join one event to the next. The only unkeyed line allowed is an empty transition ("Now to the battle itself").
2. **Steps are built from voices.** Each correction this week added a source-against-source sentence, and each one was right as evidence:
   - three orders of battle;
   - Dio's panic against Velleius's "her initiative";
   - Dio and Plutarch on Scarpus.

   Step 8 is now narrated like this:
   > Then, in Plutarch's words, "suddenly the sixty ships of Cleopatra…" … Dio says she turned to flight from the strain of waiting … Velleius puts it on her … Panic, her initiative, or a planned breakout? … These questions are still open.

   Of the campaign's 60 lines, 16 name a source or a teller. Every one is accurate, but taken together they read as a bibliography.
3. **The player gives every statement, quotation and disagreement the same weight.** The side panel dims all but the spoken part, but it still lists everything. Nothing marks the main thread.

## 2. What we take from the outside suggestion, and what we don't

The curator shared a chat on "historian agents versus retrieval agents".

**We take:**
- A story is read as an arc: setup, tension, turning point, consequence. Each sentence can still point to its evidence.
- The same claims can tell a military, a political, a cultural or a memory story. Actium is a gateway to the Principate.
- Store claims, evidence and relationships, then assemble the story. We already do this: a scene is a spec and its narration is generated (26a).

**We do not take:**
- **An animation as evidence.** A made presentation is never evidence (26a §1; D-172). The scene stands on its passages.
- **A stored confidence** ("confidence: medium"). Attestation is computed from the voices and said in words.
- **Interpretations as fact.** "Rome discovered it could no longer be governed by Republican institutions" is a historian's reading. It is a Position held by someone (doc 44), voiced as theirs. This content is a focus of ours (historical thinking), not a sentence for the narrator to assert.
- **A narrative role stored on a fact.** Cleopatra's withdrawal is the turning point of a military story and a theme of an Augustan one. The role belongs to the story being told, so it lives on the storyboard (§3.3), not in the graph.

## 3. The proposal

### 3.1 Story mode is the default; the evidence is one tap away

The player gets two modes for the same scene.

- **Story (default).**
  - One running caption in the narrator's voice, and the map with its zoom.
  - The side panel shows the step's thread only: the title, the time, and the statements marked `thread`.
  - Every sentence carries a small mark. Tapping it opens "why we say this": the statement, its basis, its passages and quotations, and any disagreement.
- **Evidence (a toggle).** Today's panel: every statement, every voice, the orders of battle, routes, disputes and corrections.

The narration's keys already join each line to its statements, so the mark needs no new data.

### 3.2 One thread per step, the rest as asides

Each statement in a scene gains a `weight`:

| weight | What it is | Story mode | Narrated |
|---|---|---|---|
| `thread` | the step's main line of events | shown | yes |
| `aside` | a second voice, a detail, a disagreement | behind the mark | one short line at most, or not at all |
| `apparatus` | a note on the record (uncited modern summary, a correction) | Evidence mode only | no |

- **The scene builder or author sets the weight; code checks it.** Every step has at least one `thread` statement. A `thread` statement is `sourced` or `inferred`, never `not-checked`.
- **A disagreement is folded into one line:** "The sources disagree on who held the left wing — the panel shows all three." It does not voice each version aloud.
- **Rule 5 still holds in a weaker form.** The narrator never chooses between versions. It names the disagreement and leaves the versions to the panel.
- **Open debates stay open (rule 6).** Each gets one line: "Whether she planned it is still argued."

### 3.3 Narrative roles on the storyboard, per lens

A storyboard segment (shape 10) already chooses the form for a stretch of the timeline. It also gains:

- `arc`: the lens it tells the stretch through (military, political, memory…);
- `roles`: one role per scene step, from a closed list: `setup`, `tension`, `catalyst`, `turning-point`, `consequence`, `aftermath`, `memory`.

The storyboard specialist proposes the roles from the profile, and the curator approves them with the segment. Code checks that a turning point has a step before it and a consequence after it.

The roles shape only the transitions and the pacing: a turning point gets a pause, and an aftermath gets a time jump. They add no fact.

The same scene can then be narrated as two arcs: the military (blockade, battle, flight) and the political (coalition, desertions, collapse). Each is a separate narration, keyed to the same statements.

### 3.4 Links that carry a claim must carry their evidence

Joining sentences is what makes a story, so a join becomes a keyable thing. A step may hold `links`:

```json
{"id": "chr:scene:actium-campaign-31bc#4~5", "from": "#4", "to": "#5", "kind": "because",
 "text": "Cut off by sea, Antony had to fight or starve.",
 "basis": "inferred", "by": "...", "note": "Our reading of Dio 50.12–15 and Plutarch 63."}
```

- `kind` is one of `because`, `so`, `meanwhile`, `despite`, `then`.
- The basis is `inferred` (ours, said as a reading: "it seems"), or `sourced` when a passage states the cause.
- **Interpretive frames.** A large reading, such as "a constitutional crisis rather than a naval one", is a link of `kind: "frame"` keyed to a Position (doc 44). It is voiced as the historian's: "Syme read it as…".
- **The narration check accepts a connective only when it voices a link.** An unkeyed "because" is still rejected, so the narration gains connective tissue without losing its provenance.
- **Sourced links come from the readers' event relations** (graph1-1a, 2026-11-25). The readers already draft `triggeredBy`, `resultedIn` and `happenedBefore` between depicted events. Two examples:
  - Wikipedia 2.3 has "Antony is forced to order the attack" `triggeredBy` "Octavian's ships steer right past the enemy".
  - Velleius 2.85.3 has "Cleopatra initiates the flight" `happenedBefore` "Antony deserts his soldiers".

  A `because` link keys such an assertion id with basis `sourced`. It is attributed, so it is voiced as the source's ("Velleius has it that…"), not as ours.
- **Frames need Positions, not notes.** The lens readers write interpretation notes (annotations of kind `interpretation`), and a note is not a Position. A note becomes keyable only after a curator-approved step promotes it into a doc-44 Position. The first pair to promote: Velleius's account of the flight, and the planned-breakout reading.
- **Under the indexer and drafter split (D-184, doc 52)**, event-to-event triples whose two ends are within one hop of the event become sourced claims, and a link can key them. The rest are leads, which have only a short quote and no validation. A lead is never voiced (graph1-1a, 2026-11-25).
- **Links can go stale.** The narration check refuses a link whose claim the curator has rejected. A link on a claim that is only proposed is shown as unreviewed.

### 3.5 The narration rules change accordingly

[scenes/NARRATION.md](scenes/NARRATION.md):

- §1 narrates **thread by thread, joined by links**, not statement by statement.
- New rule: name a source **only** where the sources disagree, where a quotation is read aloud, or at most once per step for flavour. Otherwise the story is told plainly, and the source sits behind the mark.
- Rules 1–4 and 6–8 are unchanged.

The step fingerprints (built today) mean adding weights and links re-narrates only the steps that change.

## 4. Who does what

| Part | Where | Who |
|---|---|---|
| `weight` and `links` on statements and steps (shape 7) | 26a §3; `scenes/build_scene.py`; `scenes/actium_campaign_31bc.py` | graph1-05 |
| `arc` and `roles` on storyboard segments (shape 10) | 26a §5a; `narrative/storyboard.py`; `curation/presentations.json` | graph1-05; graph1-1a to review the plan items |
| Narration rules and check | `scenes/NARRATION.md`; `narrative/narration_check.py`; `narrative/narrate_scene.py` | graph1-05 |
| Story and Evidence modes, the "why we say this" mark | `explorer/wireframes/template.html` | graph1-05 |
| `frame` links keyed to Positions | doc 44 data; the lens runs may produce Positions | graph1-1a to say whether the lens readers yield them |

The graph gains no new predicate. Weights, roles and links belong to made presentations (scene and storyboard), not to facts.

## 5. Questions for the curator

1. **Default mode:** Story by default, with Evidence as a toggle. Or the other way round?
2. **Naming sources aloud:** only where sources disagree or a quotation is read, or at most once per step?
3. **Inferred links:** may the narrator say our own causal readings ("it seems the blockade forced the battle"), marked as ours? Or should only sourced links and attributed Positions be voiced?
4. **Arcs:** start with military and political for Actium, and memory once segment 4 is built?

## 6. graph1-1a's answers (2026-11-25)

1. **Lens readers and links.** A `because` link can be keyed now, from the readers' sourced causal relations (§3.4). A `frame` link cannot: a frame needs a doc-44 Position, promoted from an interpretation note by a curator-approved step.
2. **Approving arc and roles.** They are approved with the segment in the Storyboard view. They are choices of form, not paid work. The STORYBOARD run that proposes them is the plan item.
3. **Conflicts.**
   - None with the plan contracts: no PlanItem change and no new action.
   - Under D-182 this document is design only. Building it waits until the readings are done.
   - GENERATE items for many segments can be decided in one batch with `orchestrator decide-many`.

D-183 is free for this decision when the curator makes it.
