# 55 — Economic and religious lenses: predicates, acts and entities

Status: **decided, D-189** (curator, 2026-11-29: "yes to all six recommendations"). Built 2026-11-29: registry v24 (the seven predicates and Deity, with doc 56 §4.3's CRM mappings), the act route (`curation/act-families.json`, matcher class `act`, the drafter's packet) and the seventeen roles; the index re-matched (21 acts). The per-source alias (Q4, `curation/source-aliases.json`: Dio and Plutarch re-matched, near 56 to 71) and the entities proposed for review (Q5, `curation/d189-entities.json`: eight gods, Herod, three cult places, the Actian Games). Drafted 2026-11-29 by
graph1-1a. No model calls were made: every number below comes from the Actium index (D-184,
doc 52; 15 sources) and from a simulation that runs the matcher's own `classify` against the local
graph with the candidates added.

## 1. In short

The economic and religious lenses get almost nothing from the approved drafter runs. Their
triples are tagged, but the registry has no predicate for them. The obvious fix is to add
predicates. **Doing only that makes 11 more triples draftable**, because nearly every one of
them also names an entity the graph does not hold: a god, a temple, Herod, or "Caesar" where the
source means Octavian.

So this proposal has three parts, and the third does most of the work:

1. **Seven predicates for states** (§4). They follow D-138: a state that holds between two
   entities over time is a predicate.
2. **Acts become depicted events with roles** (§5). These are dedications, sacrifices, building
   and founding, payments, grants, bequests, seizures and supply. D-138 already says so, and the
   roles `dedicator`, `dedicated` and `seized` already exist. What is missing is a route from the
   index to the drafter for act-shaped triples, plus a few roles.
3. **The entities** (§6): a Deity kind (the lenses asked for one in doc 39 §9; none exists), the
   cult places and gods of the Actium story, and a per-source alias for "Caesar".

About 160 triples have one end one hop from the battle and stop only at the missing entity (§7).
That is the realistic ceiling for Actium. Most of the rest, about 1,380 entity ends, sit in
material far from the battle (Josephus's tabernacle, Strabo's geography). They stay as leads for
later inquiries.

## 2. What the index holds

| | Economic | Religious |
|---|---:|---:|
| Triples tagged with the lens, no registry predicate (`newPredicate`) | 851 | 1,047 |
| Distinct proposed predicate names | 497 | 533 |
| Names covered by a family below (§4–§5) | 426 | 457 |
| Left unmapped (singletons, mostly far from Actium) | 425 | 590 |

The indexer was free to name a predicate when none fitted, so the names scatter
(`paidTributeTo`, `payedTributeTo`, `madeTributary`, `imposedTribute`). Grouped by meaning, they
fall into the families below.

## 3. The rule that sorts them (D-138)

> An act with its own time, place, or more than two participants is an Event, its actors joined by
> `participatedIn` (with a role where the source gives one) and its outcome by `resultedIn`; a
> state that holds between two entities over time is a predicate.

Most proposed names are acts. "Caesar dedicated to Apollo of Actium" has a dedicator, a thing
dedicated, a god, a date and a place. That is an event, and the graph already holds it as
depicted events from Dio ("Caesar dedicates captured ships to Apollo (Dio)"). Only a few names
describe a lasting state. Those are the predicates proposed in §4.

## 4. Proposed predicates (states)

Each row is a lasting relation. *Folds in* lists the proposed names mapped onto it; ⇄ means the
name is read in reverse (subject and object swap). *Triples* counts economic and religious tagged
triples only. *Draftable now* means both ends are in the graph and one hop from the battle, so the
drafter could write the claim at once.

| Predicate | Subject → object | Definition (draft) | Folds in | Triples | Draftable now | Precedent |
|---|---|---|---|---:|---:|---|
| `sacredTo` | Place, Object → Deity | A place, temple or object belongs to a god: a sanctuary, a consecrated precinct, an offering. A state, dated when the source dates the consecration. The act of dedicating is an event (§5). | sacredTo, consecratedTo; ⇄ hasTemple, containsTemple(Of), worshippedAt, patronDeityOf, guardianOf | 46 | 0 | `dedicatedTo` (open, religious analyst) |
| `worshipped` | Person, Group, Polity → Deity | A person or community worshipped a god over a time, as a source says. Not one act of sacrifice or prayer (§5). | worships, worshipped, venerates, venerated, worshipperOf, devotedTo, adoptedRitesOf | 47 | 0 | — |
| `identifiedWith` | Person, Deity → Deity | **Interpretive.** A person was called, hailed as, or claimed to be a god or a god's descendant, or one god was identified with another. Asserted only when the thing says it of itself (a coin legend); otherwise attributed. Evidence of a claim of divinity, never of divinity. | identifiedWith, claimedDivineAssociation, associatedWithDeity, hailedAs, wearsInsigniaOf, claimedDescentFrom | 23 | 0 | `claimedDivineAssociation` (open) |
| `buriedAt` | Person → Place | Where a person's body or ashes lie, as a source says. Mirrors `diedAt`; at most one per source. | buriedAt; ⇄ tombOf | 11 | 0 | — |
| `owned` | Person, Group, Polity → Object, Place | A person or body owned property (an estate, a house, treasure) over a time. Not rule over a territory (that is political; see Q6), and not slavery (a status for the social lens; see Q6). | possessed, possesses; ⇄ ownedBy, belongedTo, belongsTo, possessedBy | 78 | 0 | — |
| `tributaryTo` | Polity, Place, Group → Polity, Person | A community paid tribute to a power over a time. The act of imposing or levying a tribute is an event (§5). | paidTributeTo, payedTributeTo; ⇄ madeTributary, imposedTribute, exactedTribute, demandedTributeFrom | 36 | 0 | `leviedOn` (open, economic analyst) |
| `locatedIn` | Place, Object → Place | A place lies within or at another; an object stands or is kept at a place. General, not lens-bound: 360 triples across all lenses (303 untagged). | locatedIn, locatedAt, locatedNear; ⇄ contains, contained | 59 | 0 | `locatedAt` (open, curator 2026-11-13) |

**Already in the registry:** `producedAt` (Type → Place) takes Strabo's "Britain produces gold"
when read in reverse (4 triples). Priesthoods (`priestOf`, `ministerOf`, `appointedHighPriest`: 20
triples) are Office entities held through `heldPosition`. That rule is already recorded in
`curation/event-roles.json` under `notIncluded.offices`.

**Not proposed:** prophecy and omens (`foretold`, `omenOf`, `warned`, 25 triples). The open
request `reportsOmen` is the right place for them: an omen is something a source reports, which
makes it closer to an interpretive claim than to a relation. It is left for a later decision.

Wikidata mappings for the new predicates are not given here. Each one is checked at Wikidata,
with its label, before adoption.

## 5. Acts: depicted events with roles

Each family is an event with roles under D-138, not a predicate. Five roles exist
(`curation/event-roles.json`), and `involvedIn` carries an object's part in the event.

| Act family | Proposed names (examples) | Triples | Draftable now | Roles held | Roles to add |
|---|---|---:|---:|---|---|
| Dedication | dedicatedTo, dedicated, vowedTo, madeVow, permittedDedicationAt | 81 | 1 | dedicator, dedicated | — (the god: see Q3) |
| Sacrifice or prayer | sacrificedTo, offeredSacrificeTo, prayedTo, invoked | 37 | 0 | — | officiant |
| Building | built, builtBy, constructed, erected, rebuilt, restored | 107 | 0 | — | builder |
| Founding | founded, foundedBy, instituted, settledAt | 37 | 0 | — | founder, settler |
| Games or festival | heldGames, celebratedFestivalFor | 14 | 1 | — | giver (of games) |
| Payment | paidTo, gaveMoneyTo, financed, bribed, rewarded, borrowedFrom | 76 | 0 | — | payer, payee |
| Gift or grant | gaveGiftsTo, grantedTerritoryTo, bestowedOn, grantedLandTo | 72 | **8** | — | grantor, recipient, granted (the thing given) |
| Bequest | bequeathedTo, bequeathed | 14 | 0 | witness | testator, heir |
| Seizure | plundered, confiscated, seized, tookTerritoryFrom, laidWaste | 63 | 0 | captor, seized | — |
| Supply | suppliedTo, furnished, sentSuppliesTo | 21 | 1 | — | supplier, recipient |
| Levy | taxedAt, orderedToContribute, levied | 14 | 0 | conscript | taxpayer |
| Trade | purchased, soldTo, soldFor | 18 | 0 | — | buyer, seller |

The eight draftable gifts and grants are the core of the Donations of Alexandria, and of Antony's
gifts to Cleopatra as Plutarch and Weigall tell them:

- Plutarch, *Antony* 36.2: "he made her a present of no slight or insignificant addition to her
  dominions"
- Plutarch, *Antony* 58.5: "he had bestowed upon her the libraries from Pergamum"
- Weigall 14.19: "He therefore gave to the Queen Sinai"
- Strabo 14.6.6: "Antony had given it to Cleopatra and her sister Arsinoë"
- Plutarch, *Antony* 56.1 (supply): "Cleopatra furnished two hundred, besides twenty thousand
  talents"

**What is missing is the route.** The matcher classes every one of these triples `newPredicate`,
so the drafter never sees them. The proposal adds:

- a class `act` to the matcher, for a triple whose proposed name is in an act family;
- the drafter, given an `act` triple with both ends resolved, drafts a depicted event with the
  roles above.

This is a code change in `discovery/matcher.py` and `proposals/passage_reader.py`, with tests. The
family lists live in a curation file, so they can grow without code.

## 6. The entities: the real bottleneck

With the predicates and act routes in place, the simulation stops at an unknown entity for 880
of the 891 mapped triples. Of those blocked ends:

| | Economic | Religious |
|---|---:|---:|
| The other end is one hop from the battle (only this entity is missing) | 78 | 85 |
| The other end is in the graph but far from the battle | 4 | 2 |
| Both ends are missing (material far from Actium) | 658 | 720 |

Among the 85 religious ends, 45 name a god and 25 a temple or shrine. The entities that recur
next to Actium's people:

- **Gods:** Apollo (under three names: "Apollo", "Apollo of Actium", "Apollo Aktios"), Dionysus
  ("Dionysos", "the New Dionysus", "Father Liber"), Isis, Venus Genetrix, Neptune, Serapis,
  Osiris, Heracles.
- **Cult places:** the temple of Apollo at Actium (Dio 50.12.7: "Actium is a place sacred to
  Apollo"), the temple of Apollo on the Palatine, the Capitolium.
- **People:** Herod, who appears in economic triples 15 times (gifts, payments, building) and is
  not in the graph.
- **"Caesar":** in Dio and Plutarch it usually means Octavian. The graph holds Augustus and Julius
  Caesar, so the bare name is ambiguous and the matcher, correctly, resolves neither. 17 triples.
- **The Actian Games** and **Nicopolis's foundation** are held only as scene captions (depicted
  events), not as entities a triple can reach.

The registry's 16 entity kinds have none for a god. Doc 39 §9 records that the lenses asked for
Deity, Festival or Ritual, and Law, and that none exists. Without a Deity kind, §4's
`sacredTo`, `worshipped` and `identifiedWith` cannot be validated.

## 7. What it buys, and what it costs

| Step | Cost | Draftable afterwards (economic + religious) |
|---|---|---:|
| Predicates and act routes only | free (script and code) | 11 |
| Plus the entities above, linked one hop from the battle | free to propose; curator review | up to about 160 |
| Matcher re-run (`passage_indexer --rematch`, per source) | free, no model calls | — |
| Drafter over the passages that become draftable | about $0.027 a passage plus $0.30 a source start | 11 triples: under $2; 160: about $4–6 |

The ceiling is low because the economic and religious material in these 15 sources mostly lies
away from Actium. This finding matters beyond the cost: these lenses will only fill up in
inquiries about Augustus's building, Egypt's tribute or the cult of Apollo, not from the battle's
sources. The far triples stay in the index as leads, so nothing is lost.

## 8. Questions for the curator

1. **The state predicates (§4).** Adopt `sacredTo`, `worshipped`, `identifiedWith`, `buriedAt`,
   `owned`, `tributaryTo` and `locatedIn` as drafted? Recommended: all seven, as registry v24 (v23 holds D-190's CRM mappings).
2. **A Deity kind.** Add it to the entity kinds? Recommended: yes, defined as "a god as worshipped:
   claims about a Deity are claims about cult and belief, never that the god acted". Festival can
   wait: the Actian Games can be an Event.
3. **Acts as depicted events (§5).** Build the `act` route and add the roles listed? For a
   dedication, the god is the object of the act. Recommended: the god takes part through a role
   `honoured` (an `involvedIn`-like link for a Deity), so no new predicate is needed.
4. **"Caesar" per source.** Allow an alias that holds only within one source (Dio's and Plutarch's
   "Caesar" = Augustus, before 27 BC)? It resolves 17 triples. Dating each name a person bore by
   reasoning (Octavian, Caesar, Augustus) is not yet built, so the alias would be recorded by hand
   with its source and date range.
5. **The entities (§6).** May I propose the gods, cult places and Herod as entities for review, each
   with its authority record and label checked at the source? Recommended: yes, about 15 entities.
6. **Out of scope here, flagged.** Territorial rule ("Sextus Pompeius was holding Sicily",
   "Libya … belonged to Caesar") is the political lens's: `heldPower` takes a Type, not a Place,
   so it does not fit. Slavery ("Antony had a trusty slave named Eros") is a social status. Each
   needs its own proposal.

## 9. How the numbers were made

- **Per-lens classes:** `index/actium-battle--*.json`, counting triples by their `lenses` tags and
  `class`.
- **Families:** the proposed names, read and grouped by hand. The full mapping is in the
  simulation script, so it can be checked and re-run.
- **Simulation:** for each source's inquiry, the indexer's own scope and aliases, `read_graph`,
  then `matcher.classify` on each mapped triple with the candidate predicate added to the view and
  reversed names swapped. Act families used a registry predicate as a stand-in, so only the
  resolution of the ends was tested.
- **Not checked:** the subject and object kinds against the proposed definitions. The validator
  does that at draft time, so some draftable triples may still fail there.
