# 57 — A reader for modern authors: the judgements a curator's session made by hand, written down for the reader

*Author: Claude Code (graph1-94), for the curator. 2026-12-02. Status: accepted as D-194 (curator, 2026-12-03: "yes to all four"); steps 1 and 2 built 2026-12-03, steps 3 to 7 after the Philippi test. The wider inquiry (§7 q4) covers the civil wars of 44–30 BC.*

## 1. Why this doc

On 2026-12-02 two of the curator's book notes on Mary Beard, *SPQR* (ch. 9), went through the system: "Beard on Background to Actium" and "Beard on Antony Will". The first needed a session of hand work before anything reached the graph. The second went through the system's own pipeline (triage, apply, read) and **drafted nothing**.

Most of the hand work was judgement that a reader could make if it were told how and given the tools to check itself. This doc lists that judgement, says where each piece belongs (the reader, code, or the curator), and proposes a reader for modern authors.

**Every reader drafts the same way, ancient or modern:** proposals with reasons, quotations checked verbatim in held text, and nothing accepted without the curator.

## 2. What happened

### 2.1 The first note: done by hand

The note quoted Beard on the 30s BC: the carve-up of 40 BC, the luxury in Alexandria, and the pearl wager. Getting it into the graph took:

- **Tracing a modern claim to its ancient source.** Beard's "deeply disapproving Roman account" is Pliny, *Natural History* 9.58 (Bostock's numbering; modern 9.119–121). The Alexandrian "triumph" is Plutarch, *Antony* 50.4 and Dio 49.40. The Donations are Plutarch 54.4 and Dio 49.41.
- **Checking against held text, not memory.** An outside summary credited Plutarch's sentence on "the honourable and solemn rites" to Dio. The held Plutarch index showed it is *Antony* 50.4, almost word for word.
- **Reading bare names in context.** "Alexander" and "Ptolemy" in the Donation passages are Antony's sons (but "Ptolemy, whom they named Caesarion" in Dio 49.41.1 is Caesarion). "Egypt" in Dio 49.41.2 is the Ptolemaic kingdom.
- **Choosing among authority records.** Artavasdes II of Armenia, not Artavasdes I of Media Atropatene. Plutarch's "Media" is Media Atropatene (its king was Antony's ally, and Dio 49.40.2 betroths his daughter to Alexander), not greater Media, which was Parthian.
- **Telling acts from states (D-138).** A triumph, a seizure and a grant are depicted events with roles, not predicates. The act families gained "triumph" and six names for land grants.
- **Splitting lists.** "Armenia, Media and Parthia" is three lands. This is now done in code (`discovery/matcher.py`, `split_lists`).
- **Finding gaps in the model.** No predicate tied a land or a kingdom to the event that gave it away. D-191 let `involvedIn` take a Place (registry v25) and a Polity (v26).
- **Keeping runs safe.** Running the indexer with `--refs` would have overwritten Dio's whole index, and the `--fill` mode did not load the new passages' text (fixed). Every paid step was a dry run first.

### 2.2 The second note: the pipeline drafted nothing

| Step | Result | Cause |
|---|---|---|
| Triage | Found Caesarion, Cleopatra, Alexandria, Rome and Julius Caesar. Missed Antony, Octavian and Octavia (added by hand). | Candidates came from label words only (`notes.suggest_concerns`), and only the top 40 reach the model. "Octavian" is in no label ("Augustus"); "Mark Antony" and "Octavia the Younger" matched half their label and ranked below two dozen "Antony's Legion" entities that matched as much. The graph's own search (`find_entities`) finds Augustus under "Octavian", but triage did not use aliases. Fixed by step 2 (§6). |
| Lens choice | Communication, cultural and biographic. | None has a Roman Republic grounding, so none can read. Only general, military, political, economic, social and religious can. |
| Read (political, then general) | Zero claims, notes and events: the model answered empty on purpose. | Rule 2 of the reader's prompt (`proposals/passage_reader.py`): "Draft only claims that bear on the inquiry's subject … a true claim that does not bear on the subject is out of scope." The subject is *History of the Battle of Actium*, and the model judged a will read out in 32 BC to be outside it. |
| Why it was empty | Unknown until a debug run and a search of the 260 KB prompt. | The reader is not asked to say why it drafted nothing. |

Cost of the second note: $0.69 over four calls.

The ancient readers rarely hit rule 2, because the finder had already chosen their passages for the battle. A survey author tells the background around the event, which is exactly what rule 2 drops.

## 3. Where each judgement belongs

| Judgement | Reader | Code | Curator |
|---|---|---|---|
| Trace a modern claim to the ancient passage it retells | proposes `basis` (reports or reconstructs) and the `restsOn` passage | searches the held editions | accepts or rejects the link |
| Check a claim against held text | must cite held text, never memory | verbatim check (exists) | |
| Read a bare name in one passage span | proposes a source reading with its basis (the shape of `curation/source-aliases.json`) | applies it in the matcher (exists) | vetoes |
| Choose among authority records | proposes one, with the reason against each other candidate | lists the candidates (Pleiades, Wikidata) and checks the dates | confirms identity |
| Act or state | proposes act-family names | classes triples as acts (exists) | approves new family names |
| Relevance | tags each claim with its relevance step (§4.1) | | sets the inquiry's scope |
| Split lists, fill the index, dry-run each paid step | | done or fixed | |
| Change the registry | records a predicate need (exists: `predicateNeedsDrafted`) | | decides (as D-191) |

## 4. Proposal: the reader for modern authors

A reader mode for Works whose `standing` is secondary or tertiary: book notes, articles and modern histories. Ancient readers are unchanged, except for §4.5, which helps every reader.

### 4.1 Relevance in steps, not in or out

Replace rule 2 for this mode with four steps. Each claim carries its step in `relevance`:

1. **the event**: what happened in it;
2. **cause or precondition**: what led to it (the will, the divorce, the Donations);
3. **consequence or memory**: what followed from it or how it was remembered;
4. **background**: the wider world. Drafted only as a note, never as a claim.

The curator can narrow an inquiry to steps 1 and 2 at any time. Nothing is dropped silently: background becomes a note.

### 4.2 The duty to trace

For each claim, the reader asks: *does the author report a source, or argue?*

- **Reports:** `basis: reports`, with the ancient passage it rests on, found in the held editions. If the source is known but not held, record it as a lead (for example, "Pliny NH 9.58: not held"), which the finder can pick up.
- **Argues:** `basis: reconstructs`, which is the author's own line under D-148. If the argument answers a debate, it becomes a Position under a Question (D-153).
- **Unclear:** `basis: unknown`, never guessed.

### 4.3 Names and identities, with reasons

- **Short names and aliases.** Triage and the reader both take candidates from the graph's search, which knows Wikidata aliases (so "Octavian" finds Augustus), as well as from whole labels.
- **A bare name in one span** ("Alexander" in Plutarch 54.4–6) is proposed as a source reading: the entity, the span, and one sentence of basis.
- **Choosing among records** follows a checklist and writes the result into the proposal:
  1. the candidates;
  2. whether the dates fit;
  3. what the passage says around the name;
  4. related passages already held (the betrothal in Dio 49.40.2 for Media).

### 4.4 Tools, not only rules

The reader traces only what it can look up. `--graph-lookup` already lets a reader call `find_entities`, `get_entity` and `lookup_authority` (`discovery/passage_graph_lookup.py`, at most 8 tool calls). Three more tools are needed:

| Tool | What it answers | Built on |
|---|---|---|
| `search_passages` | Where do the held editions say this? (words, a work, a ref span) | the SourceObservations and the adapters in `adapters/` |
| `lookup_place` | Which Pleiades records answer to this name, with their type and description? | the local gazetteer (Location nodes, 42,399 Pleiades) |
| `name_candidates` | Who in scope could this bare name be in this passage, with aliases and source readings? | `find_entities` and `curation/source-aliases.json` |

The `--graph-lookup` option says "no spend cap" in its help text. Before it is used more widely it should run under the spend meter like every other model call.

### 4.5 A reason for every empty answer (all readers)

The output gains one required field: when no claims are drafted, one sentence saying why (for example, "the passage is about 32 BC; the inquiry is the battle"). It is logged with the run. Cheap, and it would have saved a debug run on 2026-12-02.

### 4.6 What the curator sees

For one modern passage, all proposed:
- claims, each with its relevance step and its basis ("reports Plutarch 58.3", "reconstructs");
- rests-on links to held ancient passages, and leads for sources not held;
- source readings and identity choices, each with its reason;
- predicate needs, as now.

The curator's work stays review and veto (feedback, 2026-11-13: review reasoning, not extraction).

## 5. Risks

- **More judgement means more plausible mistakes.** The system review rates name-based entity resolution as High (Corfu for Corcyra passed the quotation check). Mitigations: every identity choice names the candidates it rejected; quotations are checked verbatim; the reader's own judgements are never accepted by rule (rule acceptance stays for extraction and for a held fact gaining another voice, as now: D-145).
- **Rests-on links can be wrong** when two ancient authors tell the same story (Dio and Plutarch on the triumph). The reader links to every held telling, the existing rests-on check (`proposals/rests_on_check.py`) reviews them, and D-148 still counts lines of evidence, not authors.
- **Cost.** Tool calls add model turns. Cap them per passage, and dry-run every paid step first, as now.
- **Copyright.** Modern works are read where they lie, in short transcriptions (D-156), never stored whole. Unchanged.

## 6. How to build it, in order

1. **The empty-answer reason** (§4.5) for every reader. Small; no decision needed beyond this doc.
2. **Alias-aware triage** (§4.3): candidates from `find_entities` as well as labels. Code only.
3. **The relevance steps** (§4.1) for secondary and tertiary Works; a reading-rules version bump.
4. **The tracing duty** (§4.2) and the identity checklist (§4.3) in the prompt for modern works.
5. **The three tools** (§4.4), with `--graph-lookup` under the spend meter.
6. **Groundings** for the communication, cultural and biographic lenses (drafted, then reviewed), so triage's picks can read.
7. **A test on the two Beard notes and one Strauss note**, scored against the hand work of 2026-12-02 (§2.1): did it find Pliny 9.58, Plutarch 50.4 and the Donations' children, and read Media correctly?

Steps 1 and 2 are a few hours' work. Steps 3 to 5 are the reader. Step 7 tells whether it works.

**Built 2026-12-03 (D-194).** Step 1: `empty_reason` on every reader output, asked for by a closing paragraph of the base rules, logged as `emptyReason` and printed (`tests/test_empty_reason.py`). Step 2: triage matches every name (label, short label, alternative names, Wikidata aliases), counts a note word of seven letters or more that starts a name's word, and breaks ties by the entity's relations; the model is told which name matched (`tests/test_notes.py`). On the will note, Octavia, Augustus and Mark Antony now rank 2nd, 9th and 19th of the 40 candidates. Not yet tried against the API: the new field adds to the output grammar, which the historiography output once pushed past the API's limit (see the note on `HistoriographyLensOutput` in `proposals/passage_reader.py`); the first paid run will show it, and a refused grammar costs nothing.

## 7. Questions for the curator

1. **Relevance steps:** do the four steps of §4.1 suit you, and should background stay a note only?
2. **Basis by the reader:** may the reader propose `basis: reports` with a rests-on link (reviewed like any proposal), or should basis stay the curator's call?
3. **Order:** start with steps 1 and 2 now, and the rest after the Philippi test (doc 53)?
4. **A wider inquiry:** should modern surveys be read under an inquiry for the war of 32–30 BC rather than the battle? That would be a scope decision of yours, separate from this reader.
