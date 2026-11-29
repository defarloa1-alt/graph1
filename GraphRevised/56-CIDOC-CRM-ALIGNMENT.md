---
status: assessment; §4 built as registry v23 (D-190); §7 choices decided (D-192), 2026-11-29
authority: none for meaning (02 governs); the assessment, and the record of how L2b was built. The mappings themselves are in proposals/predicates.v23.json
depends_on: [02-GRAPH-MODEL.md, 25-LIVES-AND-PLAYGROUND.md, 37-CANONICAL-EXPORT-REQUIREMENTS.md, 41-ENDGAME-PLAN.md]
superseded_by: null
last_reviewed: 2026-11-29
---

# CIDOC CRM: how well we align, and what it would add

**In one paragraph, for the curator.** Our model is closer to CIDOC CRM than its
names suggest. The parts that are hardest to get right in CRM (claims held
apart from facts, "according to Plutarch" voices, events that carry roles,
fuzzy dates) are the parts we already built, and they map onto CRM and its
argumentation extension CRMinf with little strain. Where we differ is the
everyday social facts of a Roman life (allied with, opposed, patron of, married
to, held an office): CRM has no property for most of them and expects each to be
told as an event. The work that was planned and never done (L2b) was small,
and is now built (registry v23, D-190, §4): a `crm` note on each kind and predicate. The export itself should wait for a
consumer. Its value is real but deferred: CRM is how a museum or a research
infrastructure would take our data, and it is the format you named for public
release (D-146). It would not change what users see, and the CRM classes should
not become our schema.

## 1. What exists today

| Where | What | State |
|---|---|---|
| Decisions | CRM is an interoperability profile for export, never the native schema (01 §5, 16, 48 §2). Public formats are CIDOC CRM and the Getty vocabularies (D-146, 41 §3.7, §9). | Decided |
| L2b (25 §3) | A `crm` mapping on every predicate and entity kind beside `wikidata`. Predicates CRM tells as events record the path; predicates with no CRM property say so. | **Built 2026-11-29 as registry v23 (D-190), §4.** Until then no predicate or kind had one |
| 39 §10 | "CIDOC mapping at creation": each new predicate carries its `crm` mapping | Was not followed for v17 to v22; now enforced by `tests/test_registry_v23.py` on the current registry |
| `curation/predicate-needs.json` | Legacy precedents with a `cidoc` code (E7 Activity, E85 Joining, E13 Attribute Assignment) | Leads only, as 39 says |
| 37 | Canonical export requirements | Says nothing about CRM. CRM would be one *view* of that export, not the export |
| [../CIDOC/](../CIDOC/) | CRM 7.1.2 JSON-LD context; CRMinf **v0.7** RDFS; 103-row CRM to Wikidata mapping | Out of date (§6) |
| [../docs/CHRYSTALLUM_CIDOC_MAPPING.md](../docs/CHRYSTALLUM_CIDOC_MAPPING.md), [../md/CIDOC/](../md/CIDOC/), `Key Files/3-1-26-16_cidoc_crm_mapping.cypher`, `.cursor/rules/cidoc-ontology.mdc` | Legacy mapping of the March 2026 model (RepertoirePattern, Fallacy, SubjectConcept, `SYS_CidocClass` nodes) | History. They describe node types that no longer exist; nothing in them should be loaded into this database |

## 2. Where we already align (the strong part)

### 2.1 Claims, voices and review: CRMinf

This is our best fit and what we would contribute that most CRM datasets do not
have. Most museum data states facts flat. Ours keeps who says what.

| Ours (02) | CRMinf 1.2.1 / CRM | Notes |
|---|---|---|
| `Assertion` (the claim, its predicate and endpoints) | **I17 One-Proposition Set**: J30 *has domain* the subject, J31 *has range* the object, J32 *has property type* the predicate's CRM property | One statement, which is what an Assertion is. Its qualifiers come from the event path (P4, P7, P14.1) |
| `attributed` claim `ATTRIBUTED_TO` a Work | **I2 Belief** (J4 *that* → the I4; J5 *holds to be* "true"), concluded by an **I1 Argumentation** carried out (P14) by the Work's author and documented in the Work | "According to Plutarch" becomes Plutarch's belief, which is what it is |
| `asserted` claim, accepted by the curator | **I7 Belief Adoption** by Chrystallum that J2 *concluded that* the I2 Belief | Our own statement, on the record as ours. CRMinf 1.2.1 has no J6 *adopted* (v0.7 had it); I7 is an I1, so J2 serves |
| `SUPPORTED_BY` a passage, with its quotation | J7 *is based on evidence from* → the passage as **E33 Linguistic Object**, part of (P106i) the edition | A direct fit: CRMinf's evidence property points to E73, and E33 is one |
| `holds` / `rejects` (Work → Position) | I2 Belief, J5 *holds to be* TRUE / FALSE (I6 Belief Value), J4 *that* the Position | Positions are I4 Proposition Sets |
| `Question` | **E89 Propositional Object**; `about` is P129 *is about* | |
| `proposed` / `rejected` status, `Proposal` lifecycle | Not CRM. **PROV-O** (prov:Activity, prov:wasGeneratedBy), as the earlier review advised | A public CRM profile would export accepted and proposed beliefs, labelled; workflow stays in PROV-O |
| Attestation in words (computed, never stored, D-033) | Nothing to export | Export the voices; a consumer computes its own reading. Do **not** turn "well attested" into J5 values |

Plain CRM has a simpler form of the same idea, **E13 Attribute Assignment**
(P140 *assigned attribute to*, P141 *assigned*, P177 *assigned property of
type*, P14 *carried out by*). Linked Art uses it ("AttributeAssignment"). It
is enough for "Plutarch says X", though it cannot express belief adoption or
an argument. A Linked Art export would use E13; a scholarly export would use
CRMinf.

### 2.2 Events with roles (D-138)

CRM is event-centred: a birth, a battle, a tenure of office are all events with
participants. Our rule that acts are Events with roles and states are
predicates (D-138) is the same choice CRM makes. Roles map to P14.1 *in the
role of* (in RDF, through the PC14 property class). An event's time is P4 *has
time-span*, its place P7 *took place at*.

### 2.3 Time

Our Year backbone and time qualifiers map onto **E52 Time-Span**. CRM's
P82a *begin of the begin* and P82b *end of the end* express a window such as
"sometime 68–50 BCE" exactly, which few models do. (They belong to CRM's
official RDF encoding, which Linked Art uses; the numbered text of 7.1.3 has
P82 *at some time within* and P81 *ongoing throughout* instead.) Temporal order between
events and periods uses CRM 7's Allen properties (P183 *ends before the start
of*, P182 *ends before or with the start of*).

### 2.4 Places, periods, identifiers, types

- **Place** is E53; coordinates are P168 *place is defined by*. Pleiades and
  GeoNames links are identifiers.
- **Period** is E4, which in CRM is a phenomenon in space and time, not a
  state. Your veto of merging the Roman Republic (Polity) with the Roman
  Republic (Period) (39 §10) is the CRM view: the Polity is an **E74 Group**.
- **AuthorityRecord** crosswalks are P1 *is identified by* (E42 Identifier),
  or `equivalent` / skos:exactMatch in Linked Art.
- **Type** is E55 and is where the Getty AAT links you chose (D-146, D-160)
  land. Linked Art relies on AAT classification throughout, so this choice
  already pays.

## 3. Where we do not align (the gaps)

### 3.1 Social bonds have no CRM property

CRM was built for museum objects. It has membership (P107 *has current or
former member*) and birth parents (P96 *by mother*, P97 *from father*), and
almost nothing else for relations between people. Every bond must be told as
an event (a marriage, a tenure, a joining) or put in our own namespace. This is
the bulk of a political lens (48 §3).

### 3.2 Rules about offices are type-level

`electedBy`, `exercisedPower`, `precedes` (the cursus honorum) and the
Type-to-Type predicates (`madeFrom`, `subtypeOf` for taxa) say what is true of
*every* consulship or every murex dye. CRM's properties are almost all about
individual things and events. These stay ours, or become SKOS for the
hierarchies.

### 3.3 Depicted events

Most of our 487 Events are depicted events, one set per source, joined by
`depictsSameAs` (CURRENT-STATE §2). A CRM consumer expects one E5 Event for
the Battle of Actium with beliefs about it. The export must choose: one E5 per
historical action with each source's version as I2 Beliefs, or each depicted
event as its own E5 linked by an identity belief. This is the one place where
the export could mislead if done carelessly.

### 3.4 Imaginative claims are not beliefs

A claim from the *Aeneid* or Shakespeare (`imaginative`) must not become an
I2 Belief, which would say Virgil held it to be true. It is a representation:
the Work P138 *represents* or P67 *refers to* the event. This keeps our rule
that imaginative facts are never shown as history (25 §6.3).

### 3.5 Small fits to watch

- `childOf` is neutral as to parent; CRM splits it into mother (P96) and father
  (P97). The export needs the parent's `gender`; without it, it falls back to
  E67 Birth with the parent as participant.
- `hadStrength` (a fleet's ship count) has no home: P43 *has dimension* is
  defined for physical things, and an E74 Group is not one.
- Our `Office` is a node; in CRM it is an E55 Type used as a role. Nothing is
  lost, but it is not an Actor.

## 4. The L2b mappings, as built (registry v23)

The mappings are in [proposals/predicates.v23.json](proposals/predicates.v23.json):
`crm` on each predicate, `entityKindCrm` for the 16 kinds, and `crmProfile`
for how a claim itself is told (§2.1). Each mapping has a **fit**, the
**terms** it uses, and the **path** in words:

| Fit | Meaning | Predicates (55) |
|---|---|---|
| direct | one CRM property states it | 15: participatedIn, involvedIn, occurredAt, occurred, partOf, happenedBefore, subperiodOf, followedBy, describedBy, instanceOf, memberOf, about, subtypeOf, ofGens, depicts |
| partial | a CRM property states part of it; the path says which part | 5: triggeredBy, resultedIn, madeOf, hadColour, commemorates |
| event | CRM tells it as an event; the path gives it | 15: commanded, bornAt, diedAt, born, died, childOf, adoptedBy, spouseOf, heldPosition, authorOf, captured, surrenderedTo, defectedTo, struckIn, producedAt |
| crminf | an interpretive claim, told as a CRMinf belief | 7: depictsSameAs, exemplifies, ledTo, answers, holds, rejects, hadReception |
| none | no CRM property; ours, said so | 13: heldAuthorityOver, alliedWith, opposed, siblingOf, distinctFrom, precedes, electedBy, exercisedPower, heldPower, servedUnder, hadStrength, madeFrom, patronOf |

Kinds: Person E21, Group and Polity E74, Event E5 (E7 when people acted on
purpose), Place E53, Period E4, Work, Law and Decree E73, Object E22 (E20 for
a living thing), Office, Concept and Type E55 (E57 Material, E99 Product
Type), Question E89, Position I4, Other E1.

**How it differs from the first draft of this doc:** a fifth fit, `partial`,
for a CRM property that covers only some uses (the draft called these
"loose"); `heldPosition` is a tenure, an E7 Activity with the Office as its
role, not E85 Joining, which suits a college better than an office;
`hadReception` is a CRMinf belief, with Linked Art's E13 as its plain form;
`distinctFrom` is `none` (it is owl:differentFrom, not CRM); the v22
predicates `commemorates` (partial) and `depicts` (direct) are added.

**Checks** (`tests/test_registry_v23.py`): every term is in CRM 7.1.3
([../CIDOC/CRM_v7.1.3_terms.json](../CIDOC/CRM_v7.1.3_terms.json), from the
official RDF file) or CRMinf 1.2.1
([../CIDOC/CRMinf_v1.2.1_terms.json](../CIDOC/CRMinf_v1.2.1_terms.json), from
its declarations page); a `none` names no term and says why; `partial`,
`event` and `crminf` give their path. These checks run on the current
registry, whatever its version, so a predicate or kind added later must carry
its mapping. The check caught one slip while building: `hadReception` was
marked crminf with no CRMinf term.

**In the graph:** `Predicate` and `EntityKind` nodes carry `crmFit`, `crm`
and `crmPath` (02, 36 §2.10), so this is a query:

```cypher
MATCH (p:Predicate {status: "current", crmFit: "none"}) RETURN p.name, p.crmPath
```

### 4.3 Added in v24 (D-189, doc 55)

Mapped here from the D-189 definitions before v24 was built, and carried into
`predicates.v24.json` unchanged (2026-11-29). Each term is checked in the same
vocabulary, and `CurrentRegistryCrmTests` passes on v24.

| Predicate or kind | Fit | Terms | Path |
|---|---|---|---|
| Deity (kind) | direct | E28_Conceptual_Object | The god as conceived and worshipped, never an Actor: in CRM a god cannot carry out (P14) or take part (P11) in anything |
| sacredTo | none | | A standing, not an act; the dedication that made it is an E7 Activity, P17 was motivated by the Deity |
| worshipped | event | E7_Activity, P14_carried_out_by, P2_has_type, P17_was_motivated_by | Cult as an E7 Activity of type worship, P14 carried out by the worshipper, P17 was motivated by the Deity; the span stays on our claim |
| identifiedWith | crminf | I2_Belief, I17_One-Proposition_Set | The belief, held by whoever says it of themselves, that the subject is the god: evidence of a claim of divinity, never of divinity |
| buriedAt | event | E7_Activity, P2_has_type, P12_occurred_in_the_presence_of, P7_took_place_at | A burial as an E7 Activity of type burial, P12 occurred in the presence of the dead, P7 took place at the Place |
| owned | direct | P51i_is_former_or_current_owner_of | The owner P51i is former or current owner of the Object or Place (as land, an E27 Site); a change of owner is an E8 Acquisition |
| tributaryTo | none | | CRM has no property for tribute owed; a payment is an E7 Activity (D-189's acts) |
| locatedIn | direct | P89_falls_within, P53_has_former_or_current_location | Place to Place P89 falls within; Object to Place P53 has former or current location |

## 5. The value it may add

### 5.1 What it is worth

1. **Reaching institutions.** D-146 says the graph is "ultimately public for
   researchers, institutions and museums". CRM (ISO 21127) and its profile
   Linked Art are how those institutions take in data. Without a CRM view,
   they would have to write the mapping themselves.
2. **Showing our provenance to other systems.** Our claim layer (§2.1) maps onto
   CRMinf in full, which most published datasets cannot do. It is the part of
   Chrystallum a research infrastructure would most want, and CRMinf is the
   standard way to say it.
3. **A check on the model.** Mapping each predicate asks "is this a state or
   an act?", the same question D-138 asks. Three current predicates
   (`spouseOf`, `adoptedBy`, `heldPosition`) are states for us and events for
   CRM. That is a defensible choice for one-hop navigation (D-144), but the
   mapping makes it visible and records the event path we would export.
4. **A guide for agents, at low cost.** A `crm` note on each predicate gives
   the lens specialists and the predicate-needs collector one more precedent:
   "CRM tells this as an event" is a good reason for an Event-with-roles shape.
5. **Partners' data.** Pleiades, Nomisma, PeriodO and the Getty vocabularies
   publish linked data that is either CRM-based or sits beside it. A CRM view
   makes our federation links into links another system can follow.

### 5.2 What it is not worth

- **It is not a native schema.** Our one-hop fact layer (D-144) and the
  graph type (D-158) are what make navigation and agent writes safe. CRM as
  storage would put a Birth and a Time-Span between every person and their
  birthplace: the multi-hop shape the primary UI rule (core facts one hop
  from the entity) rules out.
- **It is nothing the user sees.** It is quiet provenance (25 §5).
- **It is not urgent.** No consumer has asked. 25 §3 already says the
  JSON-LD / Linked Art export waits for a consumer, after the read API.

### 5.3 Neighbours worth knowing

- **LRMoo** (the bibliographic extension, formerly FRBRoo): F1 Work, F2
  Expression, F3 Manifestation. 41 §3.7 needs quotation visibility "by Work
  and edition" (the Greek text against Perrin's translation). We hold the
  edition as properties on the passage; LRMoo would make it an Expression.
  Not needed yet; the right frame if editions become things in the graph.
- **PROV-O** for the Proposal lifecycle and agent runs (§2.1).
- **SKOS** for Subjects and Type hierarchies; LCSH and FAST already speak it.

## 6. The legacy folder is out of date

Checked at cidoc-crm.org on 2026-11-29:

| Asset | Ours | Current |
|---|---|---|
| CRM | JSON-LD context for 7.1.2 | **7.1.3** (February 2024) is the official version matching ISO 21127:2023; 7.3.2 (March 2026) is the latest release and 7.4 is a draft |
| CRMinf | RDFS **v0.7** | **1.2.1** (April 2026), linked to CRM 7.1.3 and said to be the stable version. J7 is now *is based on evidence from*; J5's range is I6 Belief Value (TRUE, FALSE, UNKNOWN); J6 *adopted* is gone; I4 is now an E89, not an E73; new I17 One-Proposition Set. No RDF file is published at the usual paths, so the terms were read from the declarations page |
| Linked Art | none | Model 1.0 (February 2025), a subset of CRM 7.1.3 |
| CRM to Wikidata CSV | 103 rows | Mapped against the old model's node types (Artifact, SubjectConcept, "facets"); some pairs are loose (E1 CRM Entity to "entity"). Leads only, as 16 says |

So: target **CRM 7.1.3 and CRMinf 1.2.1**, the pair the ISO standard and
Linked Art use, not the newest draft. The 7.1.3 JSON-LD context the site
serves is byte-identical to our 7.1.2 copy, so it was not replaced; the two
term lists were added beside the old files, which stay as history.

## 7. Choices for the curator

1. **Build L2b now?** Done (curator, 2026-11-29): registry v23, D-190, §4.
   v22 was already taken by D-180 and v23 by D-189, which agreed to move to
   v24.
2. **Which profile, when the export comes?** Linked Art (E13, simple, what
   museums ingest) or full CRM with CRMinf (keeps belief adoption and
   argument, what research infrastructures want). **Decided (D-192):** CRMinf
   as the reference mapping, Linked Art derived from it by rule, with known
   losses (a rejection or false belief becomes a note; an imaginative claim
   becomes P67 *refers to*). Built only when a consumer asks, after the read
   API; CRMinf first.
3. **Depicted events in export (§3.3):** one E5 per historical action with
   per-source beliefs, or one E5 per depicted event linked by an identity
   belief. **Decided (D-192):** one per historical action where
   `depictsSameAs` is accepted, separate where it is only proposed.
   Imaginative depictions are never merged into the historical event.
4. **The "none" predicates (15 in v24):** publish them in a `chr:` namespace,
   documented (each a subproperty of nothing in CRM), or tell each as a typed
   E7 Activity. **Decided (D-192): extend beyond CRM in our own namespace.** Inventing events that no source describes would be a
   Generalized Abstraction of the kind D-172 warns against.
5. **Refresh the legacy `CIDOC/` folder.** Done in part with L2b: the
   7.1.3 and 1.2.1 term lists. The legacy mapping docs and the `.cursor` rule
   still describe the old model; retire or rewrite them when they next mislead.

## Sources

- [Versions of the CIDOC CRM](https://cidoc-crm.org/versions-of-the-cidoc-crm)
- [CRMinf versions](https://cidoc-crm.org/crminf/fm_releases)
- [CRMinf 1.2.1 classes and properties](https://cidoc-crm.org/extensions/crminf/html/CRMinf_v1.2.1.html)
- [Linked Art Model 1.0](https://linked-art.netlify.app/model/)
- [CIDOC CRM 7.1.3 RDF](https://cidoc-crm.org/rdfs/7.1.3/CIDOC_CRM_v7.1.3.rdf) and [declarations](https://cidoc-crm.org/html/cidoc_crm_v7.1.3.html)
