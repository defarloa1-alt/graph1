// Phase 3 direct operations.
//
// Run each statement independently against the local `neo4j` database.
// Callers must provide deterministic IDs and parameters. Every write is
// retry-safe under the Phase 1 uniqueness constraints.
//
// Guarded writes return zero rows, and write nothing, when the request is
// refused (unknown endpoint, conflicting identity, illegal transition, Year
// outside the backbone). Callers must treat zero rows from a write as failure.
//
// Optional display parameters may be null. On a retry, null never erases an
// existing value, and identity-defining properties are never rewritten.

// ---------------------------------------------------------------------------
// Reads
// ---------------------------------------------------------------------------

// Get one node by its stable local ID.
MATCH (node:Entity {id: $id}) RETURN node, labels(node) AS nodeTypes
UNION MATCH (node:Subject {id: $id}) RETURN node, labels(node) AS nodeTypes
UNION MATCH (node:AuthorityRecord {id: $id}) RETURN node, labels(node) AS nodeTypes
UNION MATCH (node:SourceObservation {id: $id}) RETURN node, labels(node) AS nodeTypes
UNION MATCH (node:Assertion {id: $id}) RETURN node, labels(node) AS nodeTypes
UNION MATCH (node:Proposal {id: $id}) RETURN node, labels(node) AS nodeTypes;

// Get a subject and its focus entity.
MATCH (subject:Subject {id: $subjectId})
OPTIONAL MATCH (subject)-[:HAS_SUBJECT_FOCUS]->(focus:Entity)
RETURN subject, focus;

// Get an entity's compact accepted assertion neighborhood.
MATCH (subjectEntity:Entity {id: $entityId})
OPTIONAL MATCH (assertion:Assertion {status: "accepted"})
  -[:ASSERTION_SUBJECT|ASSERTION_OBJECT]->(subjectEntity)
OPTIONAL MATCH (assertion)-[:ASSERTION_SUBJECT]->(assertionSubject)
OPTIONAL MATCH (assertion)-[:ASSERTION_OBJECT]->(assertionObject)
WHERE assertionSubject IS NOT NULL AND assertionObject IS NOT NULL
RETURN
  assertionSubject,
  assertion.predicate AS predicate,
  assertion.label AS assertionLabel,
  assertion.status AS assertionStatus,
  assertionObject;

// Get a complete evidence trail for one assertion.
MATCH (assertion:Assertion {id: $assertionId})
OPTIONAL MATCH (assertion)-[:ASSERTION_SUBJECT]->(assertionSubject)
OPTIONAL MATCH (assertion)-[:ASSERTION_OBJECT]->(assertionObject)
OPTIONAL MATCH (assertion)-[:SUPPORTED_BY]->(observation:SourceObservation)
OPTIONAL MATCH (proposal:Proposal)-[:PROPOSES]->(assertion)
RETURN
  assertion,
  assertionSubject,
  assertionObject,
  collect(DISTINCT observation) AS sourceObservations,
  collect(DISTINCT proposal) AS proposals;

// Derive temporal context for an assertion through its object entity.
MATCH (assertion:Assertion {id: $assertionId})
      -[:ASSERTION_OBJECT]->(event:Entity)
OPTIONAL MATCH (event)-[:IN_YEAR]->(year:Year)
RETURN
  assertion,
  event,
  year.year AS eventYear,
  CASE
    WHEN year.year IS NULL THEN event.label
    WHEN year.year < 0 THEN event.label + ", " + toString(abs(year.year)) + " BCE"
    WHEN year.year > 0 THEN event.label + ", " + toString(year.year) + " CE"
    ELSE event.label
  END AS temporalContext;

// ---------------------------------------------------------------------------
// Idempotent writes
// ---------------------------------------------------------------------------

// Create or reuse a typed Entity. The `kind` parameter is the subtype name
// supplied by callers; it is written as a Neo4j label and never stored as a
// node property.
OPTIONAL MATCH (existing:Entity {id: $id})
WITH existing
WHERE $kind IN [
  "Person", "Place", "Event", "Group", "Work", "Object", "Period",
  "Office", "Concept", "Polity", "Type", "Question", "Position", "Law", "Decree", "Deity", "Other"
]
AND (existing IS NULL OR $kind IN labels(existing))
MERGE (node:Entity {id: $id})
ON CREATE SET
  node.label = $label,
  node.description = $description,
  node.status = $status,
  node.shortLabel = $shortLabel
ON MATCH SET
  node.label = coalesce($label, node.label),
  node.description = coalesce($description, node.description),
  node.status = coalesce($status, node.status),
  node.shortLabel = coalesce($shortLabel, node.shortLabel)
FOREACH (_ IN CASE WHEN $kind = "Person" THEN [1] ELSE [] END | SET node:Person)
FOREACH (_ IN CASE WHEN $kind = "Place" THEN [1] ELSE [] END | SET node:Place)
FOREACH (_ IN CASE WHEN $kind = "Event" THEN [1] ELSE [] END | SET node:Event)
FOREACH (_ IN CASE WHEN $kind = "Group" THEN [1] ELSE [] END | SET node:Group)
FOREACH (_ IN CASE WHEN $kind = "Work" THEN [1] ELSE [] END | SET node:Work)
FOREACH (_ IN CASE WHEN $kind = "Object" THEN [1] ELSE [] END | SET node:Object)
FOREACH (_ IN CASE WHEN $kind = "Period" THEN [1] ELSE [] END | SET node:Period)
FOREACH (_ IN CASE WHEN $kind = "Office" THEN [1] ELSE [] END | SET node:Office)
FOREACH (_ IN CASE WHEN $kind = "Concept" THEN [1] ELSE [] END | SET node:Concept)
FOREACH (_ IN CASE WHEN $kind = "Polity" THEN [1] ELSE [] END | SET node:Polity)
FOREACH (_ IN CASE WHEN $kind = "Type" THEN [1] ELSE [] END | SET node:Type)
FOREACH (_ IN CASE WHEN $kind = "Question" THEN [1] ELSE [] END | SET node:Question)
FOREACH (_ IN CASE WHEN $kind = "Position" THEN [1] ELSE [] END | SET node:Position)
FOREACH (_ IN CASE WHEN $kind = "Law" THEN [1] ELSE [] END | SET node:Law)
FOREACH (_ IN CASE WHEN $kind = "Decree" THEN [1] ELSE [] END | SET node:Decree)
FOREACH (_ IN CASE WHEN $kind = "Deity" THEN [1] ELSE [] END | SET node:Deity)
FOREACH (_ IN CASE WHEN $kind = "Other" THEN [1] ELSE [] END | SET node:Other)
RETURN node;

// Create or reuse a Subject.
MERGE (subject:Subject {id: $id})
ON CREATE SET
  subject.label = $label,
  subject.status = $status,
  subject.shortLabel = $shortLabel
ON MATCH SET
  subject.label = coalesce($label, subject.label),
  subject.status = coalesce($status, subject.status),
  subject.shortLabel = coalesce($shortLabel, subject.shortLabel)
RETURN subject;

// Link a Subject to its focus Entity.
MATCH (subject:Subject {id: $subjectId})
MATCH (entity:Entity {id: $entityId})
MERGE (subject)-[relationship:HAS_SUBJECT_FOCUS]->(entity)
RETURN subject, relationship, entity;

// Link an Entity to an existing backbone Year. Never creates a Year: a year
// outside the backbone, including year zero, is refused.
MATCH (entity:Entity {id: $entityId})
MATCH (year:Year {year: $year})
MERGE (entity)-[relationship:IN_YEAR]->(year)
RETURN entity, relationship, year;

// Create or reuse an AuthorityRecord and attach it to an Entity. The record is
// keyed by (system, identifier); a retry under a different local ID is refused.
// A re-fetch (2026-11-20) replaces the fetch's fields together: retrievedAt, sourceUri,
// sourceRevision, contentHash and rawPayloadUri always describe one payload (02 §1). Without
// a retrievedAt, only the words change and the record keeps the fetch it had.
MATCH (entity:Entity {id: $entityId})
OPTIONAL MATCH (existing:AuthorityRecord {system: $system, identifier: $identifier})
WITH entity, existing
WHERE existing IS NULL OR existing.id = $id
MERGE (record:AuthorityRecord {system: $system, identifier: $identifier})
ON CREATE SET
  record.id = $id,
  record.label = $label,
  record.shortLabel = $shortLabel,
  record.description = $description,
  record.retrievedAt = $retrievedAt,
  record.sourceUri = $sourceUri,
  record.sourceRevision = $sourceRevision,
  record.contentHash = $contentHash,
  record.rawPayloadUri = $rawPayloadUri
ON MATCH SET
  record.label = coalesce($label, record.label),
  record.shortLabel = coalesce($shortLabel, record.shortLabel),
  record.description = coalesce($description, record.description),
  record.sourceUri = CASE WHEN $retrievedAt IS NULL THEN record.sourceUri ELSE $sourceUri END,
  record.sourceRevision = CASE WHEN $retrievedAt IS NULL THEN record.sourceRevision ELSE $sourceRevision END,
  record.contentHash = CASE WHEN $retrievedAt IS NULL THEN record.contentHash ELSE $contentHash END,
  record.rawPayloadUri = CASE WHEN $retrievedAt IS NULL THEN record.rawPayloadUri ELSE $rawPayloadUri END,
  record.retrievedAt = coalesce($retrievedAt, record.retrievedAt)
MERGE (entity)-[relationship:HAS_AUTHORITY_RECORD]->(record)
ON CREATE SET
  relationship.role = $role,
  relationship.relation = $relation,
  relationship.status = $linkStatus
RETURN entity, relationship, record;

// Create or reuse a preserved SourceObservation. Source facts are immutable
// after creation; only display text and observed/superseded status may change.
MERGE (observation:SourceObservation {id: $id})
ON CREATE SET
  observation.label = $label,
  observation.shortLabel = $shortLabel,
  observation.sourceSystem = $sourceSystem,
  observation.sourceEntityId = $sourceEntityId,
  observation.predicateExternalId = $predicateExternalId,
  observation.objectExternalId = $objectExternalId,
  observation.externalStatementId = $externalStatementId,
  observation.qualifierPropertyIds = $qualifierPropertyIds,
  observation.sourceRevision = $sourceRevision,
  observation.retrievedAt = $retrievedAt,
  observation.contentHash = $contentHash,
  observation.rawPayloadUri = $rawPayloadUri,
  observation.status = $status
ON MATCH SET
  observation.label = coalesce($label, observation.label),
  observation.shortLabel = coalesce($shortLabel, observation.shortLabel),
  observation.status = coalesce($status, observation.status)
RETURN observation;

// Create or reuse a preserved passage SourceObservation: a located span of a
// specific edition. The passage text excludes editorial notes, which are kept
// separately so a modern editor's note is never cited as the source.
MERGE (observation:SourceObservation {id: $id})
ON CREATE SET
  observation.label = $label,
  observation.shortLabel = $shortLabel,
  observation.observationKind = "passage",
  observation.sourceSystem = $sourceSystem,
  observation.locator = $locator,
  observation.passageText = $passageText,
  observation.passageHash = $passageHash,
  observation.editorialNotes = $editorialNotes,
  observation.language = $language,
  observation.workTitle = $workTitle,
  observation.author = $author,
  observation.translator = $translator,
  observation.editionCitation = $editionCitation,
  observation.rights = $rights,
  observation.sourceUri = $sourceUri,
  observation.sourceRevision = $sourceRevision,
  observation.retrievedAt = $retrievedAt,
  observation.contentHash = $contentHash,
  observation.rawPayloadUri = $rawPayloadUri,
  observation.status = $status
ON MATCH SET
  observation.label = coalesce($label, observation.label),
  observation.shortLabel = coalesce($shortLabel, observation.shortLabel),
  observation.status = coalesce($status, observation.status)
RETURN observation;

// Create or reuse a normalized Assertion and connect its endpoints. A new
// Assertion is always `proposed`; status changes only through a Proposal
// decision. Predicate and endpoints are fixed at creation; a retry with a
// different predicate or endpoint is refused.
OPTIONAL MATCH (existing:Assertion {id: $id})
OPTIONAL MATCH (existing)-[:ASSERTION_SUBJECT]->(existingSubject)
OPTIONAL MATCH (existing)-[:ASSERTION_OBJECT]->(existingObject)
WITH existing,
     collect(DISTINCT existingSubject.id) AS existingSubjectIds,
     collect(DISTINCT existingObject.id) AS existingObjectIds
WHERE existing IS NULL
   OR (existing.predicate = $predicate
       AND existingSubjectIds = [$subjectId]
       AND existingObjectIds = [$objectId])
OPTIONAL MATCH (subjectEntity:Entity {id: $subjectId})
OPTIONAL MATCH (subjectSubject:Subject {id: $subjectId})
OPTIONAL MATCH (objectEntity:Entity {id: $objectId})
OPTIONAL MATCH (objectSubject:Subject {id: $objectId})
OPTIONAL MATCH (objectAuthority:AuthorityRecord {id: $objectId})
WITH coalesce(subjectEntity, subjectSubject) AS assertionSubject,
     coalesce(objectEntity, objectSubject, objectAuthority) AS assertionObject
WHERE assertionSubject IS NOT NULL AND assertionObject IS NOT NULL
MERGE (assertion:Assertion {id: $id})
ON CREATE SET
  assertion.label = $label,
  assertion.shortLabel = $shortLabel,
  assertion.predicate = $predicate,
  assertion.category = $category,
  assertion.status = "proposed",
  assertion.assertedBy = $assertedBy
ON MATCH SET
  assertion.label = coalesce($label, assertion.label),
  assertion.shortLabel = coalesce($shortLabel, assertion.shortLabel)
MERGE (assertion)-[:ASSERTION_SUBJECT]->(assertionSubject)
MERGE (assertion)-[:ASSERTION_OBJECT]->(assertionObject)
RETURN assertion, assertionSubject, assertionObject;

// Attach a SourceObservation to an Assertion. `quotation` is the verbatim
// supporting span for passage evidence (null for structured evidence); it is
// fixed when the link is created.
MATCH (assertion:Assertion {id: $assertionId})
MATCH (observation:SourceObservation {id: $observationId})
MERGE (assertion)-[support:SUPPORTED_BY]->(observation)
ON CREATE SET support.quotation = $quotation
RETURN assertion, observation;

// Create or reuse a Proposal for an Assertion. A new Proposal is always
// `submitted`; status changes only through the decision operation below. A
// Proposal proposes exactly one Assertion; a retry naming another is refused.
// Rationale and version provenance are fixed at creation.
MATCH (assertion:Assertion {id: $assertionId})
OPTIONAL MATCH (existing:Proposal {id: $id})
OPTIONAL MATCH (existing)-[:PROPOSES]->(existingTarget:Assertion)
WITH assertion, existing, collect(existingTarget.id) AS existingTargetIds
WHERE existing IS NULL OR existingTargetIds = [$assertionId]
MERGE (proposal:Proposal {id: $id})
ON CREATE SET
  proposal.label = $label,
  proposal.shortLabel = $shortLabel,
  proposal.operation = $operation,
  proposal.status = "submitted",
  proposal.createdBy = $createdBy,
  proposal.rationale = $rationale,
  proposal.draftSchemaVersion = $draftSchemaVersion,
  proposal.predicateRegistryVersion = $predicateRegistryVersion,
  proposal.promptVersion = $promptVersion,
  proposal.modelId = $modelId,
  proposal.inquiryId = $inquiryId,
  proposal.relevance = $relevance,
  proposal.ambiguities = $ambiguities
ON MATCH SET
  proposal.label = coalesce($label, proposal.label),
  proposal.shortLabel = coalesce($shortLabel, proposal.shortLabel)
MERGE (proposal)-[:PROPOSES]->(assertion)
RETURN proposal, assertion;

// Create or reuse an addEvidence Proposal: new evidence for an existing
// Assertion. The evidence waits on PROPOSES_EVIDENCE and becomes SUPPORTED_BY
// only after acceptance. A retry naming another
// Assertion is refused.
MATCH (assertion:Assertion {id: $assertionId})
MATCH (observation:SourceObservation {id: $observationId})
OPTIONAL MATCH (existing:Proposal {id: $id})
OPTIONAL MATCH (existing)-[:PROPOSES]->(existingTarget:Assertion)
WITH assertion, observation, existing, collect(existingTarget.id) AS existingTargetIds
WHERE existing IS NULL
   OR (existing.operation = "addEvidence" AND existingTargetIds = [$assertionId])
MERGE (proposal:Proposal {id: $id})
ON CREATE SET
  proposal.label = $label,
  proposal.shortLabel = $shortLabel,
  proposal.operation = "addEvidence",
  proposal.status = "submitted",
  proposal.createdBy = $createdBy,
  proposal.rationale = $rationale,
  proposal.draftSchemaVersion = $draftSchemaVersion,
  proposal.predicateRegistryVersion = $predicateRegistryVersion,
  proposal.promptVersion = $promptVersion,
  proposal.modelId = $modelId,
  proposal.inquiryId = $inquiryId,
  proposal.relevance = $relevance,
  proposal.ambiguities = $ambiguities
MERGE (proposal)-[:PROPOSES]->(assertion)
MERGE (proposal)-[evidence:PROPOSES_EVIDENCE]->(observation)
ON CREATE SET evidence.quotation = $quotation
RETURN proposal, assertion, observation;

// Attach pending evidence to a submitted Proposal. Evidence on a Proposal is
// attached to the Assertion only when the Proposal is accepted.
MATCH (proposal:Proposal {id: $proposalId, status: "submitted"})-[:PROPOSES]->(:Assertion)
MATCH (observation:SourceObservation {id: $observationId})
MERGE (proposal)-[evidence:PROPOSES_EVIDENCE]->(observation)
ON CREATE SET evidence.quotation = $quotation
RETURN proposal, observation;

// Move a Proposal through its lifecycle and, on a decision, synchronize its
// Assertion.
//
//   submitted  -> validating | rejected | deferred
//   validating -> accepted | rejected | deferred
//   deferred   -> validating | rejected
//   accepted, rejected: terminal
//
// Accepting requires a `proposed` or `accepted` Assertion and accepts a
// `proposed` one. Rejecting rejects the Proposal's evidence and leaves the
// Assertion open, unless `rejectClaim` is true: then the Assertion, which must
// still be `proposed`, is rejected as well. A rejection needs a reason code:
// false, unsupported, malformed, underspecified, or superseded-by-model.
// Repeating the current status is an idempotent no-op that preserves the
// original decision metadata.
MATCH (proposal:Proposal {id: $proposalId})-[:PROPOSES]->(assertion:Assertion)
WITH proposal, assertion,
     proposal.status = $proposalStatus AS isRetry,
     {
       submitted: ["validating", "rejected", "deferred"],
       validating: ["accepted", "rejected", "deferred"],
       deferred: ["validating", "rejected"]
     } AS allowedTransitions
WHERE isRetry
   OR $proposalStatus IN coalesce(allowedTransitions[proposal.status], [])
WITH proposal, assertion, isRetry,
     NOT isRetry AND $proposalStatus IN ["accepted", "rejected"] AS isDecision
WHERE isRetry
   OR $proposalStatus <> "accepted"
   OR assertion.status IN ["proposed", "accepted"]
WITH proposal, assertion, isRetry, isDecision
WHERE isRetry
   OR NOT ($proposalStatus = "rejected" AND $rejectClaim)
   OR assertion.status = "proposed"
WITH proposal, assertion, isRetry, isDecision
WHERE isRetry
   OR $proposalStatus <> "rejected"
   OR $reason IN ["false", "unsupported", "malformed", "underspecified", "superseded-by-model"]
SET
  proposal.status = $proposalStatus,
  proposal.decidedAt = CASE WHEN isDecision THEN $decidedAt ELSE proposal.decidedAt END,
  proposal.decidedBy = CASE WHEN isDecision THEN $decidedBy ELSE proposal.decidedBy END,
  proposal.decisionBasis = CASE WHEN isDecision THEN $decisionBasis ELSE proposal.decisionBasis END,
  proposal.rejectedClaim = CASE
    WHEN isDecision AND $proposalStatus = "rejected" THEN $rejectClaim
    ELSE proposal.rejectedClaim
  END,
  proposal.decisionReason = CASE
    WHEN isDecision AND $proposalStatus = "rejected" THEN $reason
    ELSE proposal.decisionReason
  END,
  assertion.acceptedAt = CASE
    WHEN isDecision AND $proposalStatus = "accepted" AND assertion.status = "proposed" THEN $decidedAt
    ELSE assertion.acceptedAt
  END,
  assertion.status = CASE
    WHEN NOT isDecision THEN assertion.status
    WHEN $proposalStatus = "accepted" THEN "accepted"
    WHEN $proposalStatus = "rejected" AND $rejectClaim THEN "rejected"
    ELSE assertion.status
  END
RETURN proposal, assertion;

// Attach the pending evidence of an accepted Proposal to its Assertion.
// Idempotent; refused unless the Proposal is accepted. A Proposal stored
// before evidence became pending has none to attach and returns an empty list.
MATCH (proposal:Proposal {id: $proposalId, status: "accepted"})-[:PROPOSES]->(assertion:Assertion)
OPTIONAL MATCH (proposal)-[evidence:PROPOSES_EVIDENCE]->(observation:SourceObservation)
FOREACH (_ IN CASE WHEN observation IS NULL THEN [] ELSE [1] END |
  MERGE (assertion)-[support:SUPPORTED_BY]->(observation)
  ON CREATE SET support.quotation = evidence.quotation, support.addedByProposal = proposal.id,
                support.qualifierQuotations = evidence.qualifierQuotations
)
RETURN assertion, collect(observation.id) AS observationIds;

// Reopen a rejected Assertion so new evidence can be proposed for it. An
// explicit, recorded curator act; refused unless the Assertion is rejected.
MATCH (assertion:Assertion {id: $assertionId, status: "rejected"})
SET
  assertion.status = "proposed",
  assertion.reopenedAt = $decidedAt,
  assertion.reopenedBy = $decidedBy,
  assertion.reopenBasis = $decisionBasis
RETURN assertion;

// Supersede an Assertion by the Assertions that replace it. An explicit,
// recorded curator act with a reason code. Refused unless the Assertion is
// proposed or accepted and has no open Proposal (decide those first), every
// replacement exists, differs from it, and is proposed or accepted, and the
// reason is a known code. A retry naming the same replacements is a no-op that
// preserves the original decision metadata; any other retry is refused.
MATCH (old:Assertion {id: $assertionId})
OPTIONAL MATCH (old)-[:SUPERSEDED_BY]->(prior:Assertion)
WITH old, collect(prior.id) AS priorIds
OPTIONAL MATCH (replacement:Assertion)
WHERE replacement.id IN $replacementIds
  AND replacement.id <> old.id
  AND replacement.status IN ["proposed", "accepted"]
WITH old, priorIds, collect(replacement) AS replacements, old.status = "superseded" AS isRetry
WHERE size($replacementIds) > 0
  AND size(replacements) = size($replacementIds)
  AND $reason IN ["false", "unsupported", "malformed", "underspecified", "superseded-by-model"]
  AND (
    (isRetry AND size(priorIds) = size($replacementIds) AND all(id IN priorIds WHERE id IN $replacementIds))
    OR (old.status IN ["proposed", "accepted"]
        AND NOT EXISTS {
          MATCH (open:Proposal)-[:PROPOSES]->(old)
          WHERE open.status IN ["submitted", "validating", "deferred"]
        })
  )
SET
  old.supersededFrom = CASE WHEN isRetry THEN old.supersededFrom ELSE old.status END,
  old.supersededAt = CASE WHEN isRetry THEN old.supersededAt ELSE $decidedAt END,
  old.supersededBy = CASE WHEN isRetry THEN old.supersededBy ELSE $decidedBy END,
  old.supersedeBasis = CASE WHEN isRetry THEN old.supersedeBasis ELSE $decisionBasis END,
  old.supersedeReason = CASE WHEN isRetry THEN old.supersedeReason ELSE $reason END,
  old.status = "superseded"
FOREACH (item IN replacements | MERGE (old)-[:SUPERSEDED_BY]->(item))
RETURN old AS assertion, [item IN replacements | item.id] AS replacementIds;

// Retract an accepted Assertion: the curator finds an accepted claim wrong.
// An explicit, recorded act with a reason code; the claim becomes rejected and
// keeps its evidence links as audit history (reopen_assertion can return it to
// proposed). Refused unless the Assertion is accepted, has no open Proposal,
// and the reason is a known code. A retry is a no-op that preserves the
// original metadata.
MATCH (assertion:Assertion {id: $assertionId})
WITH assertion, assertion.status = "rejected" AND assertion.retractedAt IS NOT NULL AS isRetry
WHERE $reason IN ["false", "unsupported", "malformed", "underspecified", "superseded-by-model"]
  AND (
    isRetry
    OR (assertion.status = "accepted"
        AND NOT EXISTS {
          MATCH (open:Proposal)-[:PROPOSES]->(assertion)
          WHERE open.status IN ["submitted", "validating", "deferred"]
        })
  )
SET
  assertion.retractedAt = CASE WHEN isRetry THEN assertion.retractedAt ELSE $decidedAt END,
  assertion.retractedBy = CASE WHEN isRetry THEN assertion.retractedBy ELSE $decidedBy END,
  assertion.retractBasis = CASE WHEN isRetry THEN assertion.retractBasis ELSE $decisionBasis END,
  assertion.retractReason = CASE WHEN isRetry THEN assertion.retractReason ELSE $reason END,
  assertion.status = "rejected"
RETURN assertion;

// ---------------------------------------------------------------------------
// Qualified claims (22-CLAIM-QUALIFIERS.md)
// ---------------------------------------------------------------------------

// Create or reuse a qualified Assertion: one with a mode other than asserted,
// a context, a role, a time, a quantity, a stance or reception (registry v17),
// or no object (a unary predicate). The reception is part of what the claim
// says, so a retry cannot change it; the stance, like a quantity's precision,
// is kept as first given.
// Like upsert_assertion, it is created `proposed`, and its predicate,
// endpoints, mode, qualifier links, normalized time, and quantity are fixed at
// creation: a retry that changes any of them is refused. Every named node must
// exist; attribution must be a Work. The kinds a predicate allows for its
// context and role (registry contextKinds, roleKinds) are the validator's.
OPTIONAL MATCH (existing:Assertion {id: $id})
OPTIONAL MATCH (existing)-[:ASSERTION_SUBJECT]->(existingSubject)
OPTIONAL MATCH (existing)-[:ASSERTION_OBJECT]->(existingObject)
OPTIONAL MATCH (existing)-[:ASSERTION_CONTEXT]->(existingContext)
OPTIONAL MATCH (existing)-[:ASSERTION_ROLE]->(existingRole)
OPTIONAL MATCH (existing)-[:ATTRIBUTED_TO]->(existingWork)
WITH existing,
     collect(DISTINCT existingSubject.id) AS subjectIds,
     collect(DISTINCT existingObject.id) AS objectIds,
     collect(DISTINCT existingContext.id) AS contextIds,
     collect(DISTINCT existingRole.id) AS roleIds,
     collect(DISTINCT existingWork.id) AS workIds
WHERE existing IS NULL
   OR (existing.predicate = $predicate
       AND coalesce(existing.mode, "asserted") = $mode
       AND subjectIds = [$subjectId]
       AND objectIds = CASE WHEN $objectId IS NULL THEN [] ELSE [$objectId] END
       AND contextIds = CASE WHEN $contextId IS NULL THEN [] ELSE [$contextId] END
       AND roleIds = CASE WHEN $roleId IS NULL THEN [] ELSE [$roleId] END
       AND workIds = CASE WHEN $attributedToId IS NULL THEN [] ELSE [$attributedToId] END
       AND coalesce(existing.timeEdtf, "") = coalesce($timeEdtf, "")
       AND coalesce(existing.timeCalendar, "") = coalesce($timeCalendar, "")
       AND coalesce(existing.timeSourceExpression, "") = coalesce($timeSourceExpression, "")
       AND coalesce(existing.timeRelativeOffset, "") = coalesce($timeRelativeOffset, "")
       AND coalesce(existing.timeMode, "") = coalesce($timeMode, "")
       AND coalesce(existing.quantityMinimum, -1) = coalesce($quantityMinimum, -1)
       AND coalesce(existing.quantityMaximum, -1) = coalesce($quantityMaximum, -1)
       AND coalesce(existing.quantityTypical, -1) = coalesce($quantityTypical, -1)
       AND coalesce(existing.reception, "") = coalesce($reception, ""))
OPTIONAL MATCH (subjectNode:Entity {id: $subjectId})
OPTIONAL MATCH (objectNode:Entity {id: $objectId})
OPTIONAL MATCH (contextNode:Entity {id: $contextId})
OPTIONAL MATCH (roleNode:Entity {id: $roleId})
OPTIONAL MATCH (workNode:Entity:Work {id: $attributedToId})
WITH subjectNode, objectNode, contextNode, roleNode, workNode
WHERE subjectNode IS NOT NULL
  AND ($objectId IS NULL OR objectNode IS NOT NULL)
  AND ($contextId IS NULL OR contextNode IS NOT NULL)
  AND ($roleId IS NULL OR roleNode IS NOT NULL)
  AND (($mode = "asserted" AND $attributedToId IS NULL)
       OR ($mode = "attributed" AND workNode IS NOT NULL))
MERGE (assertion:Assertion {id: $id})
ON CREATE SET
  assertion.label = $label,
  assertion.shortLabel = $shortLabel,
  assertion.predicate = $predicate,
  assertion.category = $category,
  assertion.status = "proposed",
  assertion.assertedBy = $assertedBy,
  assertion.mode = $mode,
  assertion.contextBasis = $contextBasis,
  assertion.timeEdtf = $timeEdtf,
  assertion.timeCalendar = $timeCalendar,
  assertion.timePrecision = $timePrecision,
  assertion.timeApproximate = $timeApproximate,
  assertion.timeUncertain = $timeUncertain,
  assertion.timeSourceExpression = $timeSourceExpression,
  assertion.timeNormalizationBasis = $timeNormalizationBasis,
  assertion.timeRelativeOffset = $timeRelativeOffset,
  assertion.timeMode = $timeMode,
  assertion.startEarliestJdn = $startEarliestJdn,
  assertion.startLatestJdn = $startLatestJdn,
  assertion.endEarliestJdn = $endEarliestJdn,
  assertion.endLatestJdn = $endLatestJdn,
  assertion.quantityMinimum = $quantityMinimum,
  assertion.quantityMaximum = $quantityMaximum,
  assertion.quantityTypical = $quantityTypical,
  assertion.quantitySourceExpression = $quantitySourceExpression,
  assertion.quantityPrecision = $quantityPrecision,
  assertion.stance = $stance,
  assertion.reception = $reception
ON MATCH SET
  assertion.label = coalesce($label, assertion.label),
  assertion.shortLabel = coalesce($shortLabel, assertion.shortLabel)
MERGE (assertion)-[:ASSERTION_SUBJECT]->(subjectNode)
FOREACH (node IN CASE WHEN objectNode IS NULL THEN [] ELSE [objectNode] END |
  MERGE (assertion)-[:ASSERTION_OBJECT]->(node))
FOREACH (node IN CASE WHEN contextNode IS NULL THEN [] ELSE [contextNode] END |
  MERGE (assertion)-[:ASSERTION_CONTEXT]->(node))
FOREACH (node IN CASE WHEN roleNode IS NULL THEN [] ELSE [roleNode] END |
  MERGE (assertion)-[:ASSERTION_ROLE]->(node))
FOREACH (node IN CASE WHEN workNode IS NULL THEN [] ELSE [workNode] END |
  MERGE (assertion)-[:ATTRIBUTED_TO]->(node))
RETURN assertion;

// Record the qualifier quotations of one piece of pending evidence, each as
// "<role|time|context>:<verbatim span>". Fixed once set; refused unless the
// Proposal is submitted and already proposes that evidence.
MATCH (proposal:Proposal {id: $proposalId, status: "submitted"})
      -[evidence:PROPOSES_EVIDENCE]->(:SourceObservation {id: $observationId})
WHERE evidence.qualifierQuotations IS NULL OR evidence.qualifierQuotations = $qualifierQuotations
SET evidence.qualifierQuotations = $qualifierQuotations
RETURN proposal, evidence;

// Tether an Assertion to the backbone Years its time names, each link saying
// how (temporal.year_links): "during" for every Year of a point or definite
// span, "start" and "end" for a long span, "earliest" and "latest" for an
// uncertain window. The derived navigation projection of the time qualifier.
// Never creates a Year; refused unless every named Year exists.
MATCH (assertion:Assertion {id: $assertionId})
UNWIND $links AS link
OPTIONAL MATCH (year:Year {year: link.year})
WITH assertion, collect({year: year, how: link.as}) AS found
WHERE size(found) > 0 AND all(item IN found WHERE item.year IS NOT NULL)
CALL (assertion, found) {
  UNWIND found AS item
  WITH assertion, item.year AS year, item.how AS how
  MERGE (assertion)-[tether:IN_YEAR]->(year)
  ON CREATE SET tether.as = how
}
RETURN assertion, [item IN found | item.year.year] AS years;

// Link a passage observation to the Work it is a passage of. One Work per
// observation: refused if it is already in another Work.
MATCH (observation:SourceObservation {id: $observationId, observationKind: "passage"})
MATCH (work:Entity:Work {id: $workId})
OPTIONAL MATCH (observation)-[:IN_WORK]->(other:Entity)
WITH observation, work, collect(other.id) AS otherIds
WHERE all(id IN otherIds WHERE id = $workId)
MERGE (observation)-[:IN_WORK]->(work)
RETURN observation, work;

// Link a promoted asserted Assertion to the accepted attributed Assertions it
// rests on. Refused unless every source claim is accepted and attributed.
MATCH (promoted:Assertion {id: $assertionId})
WHERE coalesce(promoted.mode, "asserted") = "asserted"
OPTIONAL MATCH (source:Assertion {mode: "attributed", status: "accepted"})
WHERE source.id IN $sourceIds
WITH promoted, collect(source) AS sources
WHERE size($sourceIds) > 0 AND size(sources) = size($sourceIds)
FOREACH (source IN sources | MERGE (promoted)-[:PROMOTED_FROM]->(source))
RETURN promoted, [source IN sources | source.id] AS sourceIds;

// ---------------------------------------------------------------------------
// Annotations and curator transcriptions (23-NARRATIVE-AND-NOTES.md §3, §7)
// ---------------------------------------------------------------------------

// Create or reuse a curator transcription: a short quotation of a Work as the
// curator or a highlight import recorded it, with its edition and locator.
// Linked IN_WORK to its Work, which must exist. Source facts are fixed at
// creation; only display text and status may change.
MATCH (work:Entity:Work {id: $workId})
MERGE (observation:SourceObservation {id: $id})
ON CREATE SET
  observation.label = $label,
  observation.shortLabel = $shortLabel,
  observation.observationKind = "transcription",
  observation.sourceSystem = $sourceSystem,
  observation.locator = $locator,
  observation.locatorType = $locatorType,
  observation.passageText = $passageText,
  observation.passageHash = $passageHash,
  observation.editorialNotes = [],
  observation.language = $language,
  observation.workTitle = $workTitle,
  observation.author = $author,
  observation.editionCitation = $editionCitation,
  observation.rights = $rights,
  observation.visibility = $visibility,
  observation.capturedBy = $capturedBy,
  observation.capturedAt = $capturedAt,
  observation.retrievedAt = $capturedAt,
  observation.contentHash = $contentHash,
  observation.rawPayloadUri = $rawPayloadUri,
  observation.footnotes = coalesce($footnotes, []),
  observation.status = "observed"
ON MATCH SET
  observation.label = coalesce($label, observation.label),
  observation.shortLabel = coalesce($shortLabel, observation.shortLabel)
MERGE (observation)-[:IN_WORK]->(work)
RETURN observation;

// Add the book's footnotes to a transcription made before they were typed: each
// is a JSON string of the footnote's mark, the sentence it belongs to, and its
// words as printed. Footnotes already held are kept; a new one is appended.
MATCH (observation:SourceObservation {id: $id, observationKind: "transcription"})
WITH observation, coalesce(observation.footnotes, []) AS held
SET observation.footnotes = held + [f IN $footnotes WHERE NOT f IN held]
RETURN observation;

// Create or reuse an Annotation: commentary, never a claim. It may annotate a
// passage (with the verbatim quotation) and concerns one or more Entities.
// Refused if the passage or any concerned Entity is missing, or if a retry
// names a different set of concerned Entities. New Annotations are `flagged`.
OPTIONAL MATCH (existing:Annotation {id: $id})
OPTIONAL MATCH (existing)-[:CONCERNS]->(concerned:Entity)
WITH collect(concerned.id) AS existingConcerns, count(existing) > 0 AS exists
OPTIONAL MATCH (target:Entity) WHERE target.id IN $concerns
WITH existingConcerns, exists, collect(target) AS targets
OPTIONAL MATCH (observation:SourceObservation {id: $observationId})
WITH existingConcerns, exists, targets, observation
WHERE size($concerns) > 0
  AND size(targets) = size($concerns)
  AND ($observationId IS NULL OR observation IS NOT NULL)
  AND (NOT exists OR (size(existingConcerns) = size($concerns)
                      AND all(id IN existingConcerns WHERE id IN $concerns)))
  AND $visibility IN ["private", "team", "public"]
MERGE (annotation:Annotation {id: $id})
ON CREATE SET
  annotation.label = $label,
  annotation.kind = $kind,
  annotation.noteType = $noteType,
  annotation.note = $note,
  annotation.author = $author,
  annotation.visibility = $visibility,
  annotation.status = "flagged",
  annotation.createdAt = $createdAt
ON MATCH SET
  annotation.label = coalesce($label, annotation.label)
FOREACH (item IN CASE WHEN observation IS NULL THEN [] ELSE [observation] END |
  MERGE (annotation)-[link:ANNOTATES]->(item)
  ON CREATE SET link.quotation = $quotation)
FOREACH (item IN targets | MERGE (annotation)-[:CONCERNS]->(item))
RETURN annotation;

// Endorse, dismiss, or re-flag an Annotation, recording who and when.
MATCH (annotation:Annotation {id: $id})
WHERE $status IN ["flagged", "endorsed", "dismissed"]
SET annotation.status = $status, annotation.decidedBy = $decidedBy, annotation.decidedAt = $decidedAt
RETURN annotation;

// Delete an Annotation. Annotations are commentary and may be removed freely;
// the passages and Entities they pointed to are untouched.
MATCH (annotation:Annotation {id: $id})
WITH annotation, annotation.id AS deleted
DETACH DELETE annotation
RETURN deleted;

// ---------------------------------------------------------------------------
// Proposed entities (24-PERIODS-AND-TRANSFORMATION.md §3a; 23 §2)
// ---------------------------------------------------------------------------

// Decide a proposed Entity: accept it (provisional) or reject it (deprecated),
// recording who, when, and why. Refused unless the Entity is still proposed;
// repeating the same decision is a no-op that keeps the original record.
MATCH (entity:Entity {id: $id})
WHERE $status IN ["provisional", "deprecated"]
  AND (entity.status = "proposed" OR (entity.status = $status AND entity.decidedAt IS NOT NULL))
WITH entity, entity.status = $status AS isRetry
SET entity.decidedAt = CASE WHEN isRetry THEN entity.decidedAt ELSE $decidedAt END,
    entity.decidedBy = CASE WHEN isRetry THEN entity.decidedBy ELSE $decidedBy END,
    entity.decisionBasis = CASE WHEN isRetry THEN entity.decisionBasis ELSE $decisionBasis END,
    entity.status = $status
RETURN entity;

// ---------------------------------------------------------------------------
// Authority records (24-PERIODS-AND-TRANSFORMATION.md §7)
// ---------------------------------------------------------------------------

// Create or reuse a record observation: one entry of a reference dataset (a
// PeriodO period definition) as published by a Work. The passage text holds
// only the record's own wording, so quotations stay verbatim; the dataset's
// editorial notes are kept apart. Linked IN_WORK to its Work, which must
// exist. Source facts are fixed at creation.
MATCH (work:Entity:Work {id: $workId})
MERGE (observation:SourceObservation {id: $id})
ON CREATE SET
  observation.label = $label,
  observation.shortLabel = $shortLabel,
  observation.observationKind = "record",
  observation.sourceSystem = $sourceSystem,
  observation.sourceEntityId = $sourceEntityId,
  observation.locator = $locator,
  observation.passageText = $passageText,
  observation.passageHash = $passageHash,
  observation.editorialNotes = $editorialNotes,
  observation.language = $language,
  observation.workTitle = $workTitle,
  observation.author = $author,
  observation.editionCitation = $editionCitation,
  observation.rights = $rights,
  observation.sourceUri = $sourceUri,
  observation.sourceRevision = $sourceRevision,
  observation.retrievedAt = $retrievedAt,
  observation.contentHash = $contentHash,
  observation.rawPayloadUri = $rawPayloadUri,
  observation.status = "observed"
ON MATCH SET
  observation.label = coalesce($label, observation.label),
  observation.shortLabel = coalesce($shortLabel, observation.shortLabel)
MERGE (observation)-[:IN_WORK]->(work)
RETURN observation;

// Set a Work's form (history, biography, play, novel, ...), one of the
// registry's work forms (25-LIVES-AND-PLAYGROUND.md section 6, decision 3).
// A claim attributed to a Work of a creative form is stored as imaginative,
// so once any claim is attributed to the Work its form is fixed: a retry
// with the same form succeeds, a different form is refused.
MATCH (work:Entity:Work {id: $workId})
WHERE $form IN $allowedForms
  AND (work.form IS NULL OR work.form = $form OR NOT EXISTS { (:Assertion)-[:ATTRIBUTED_TO]->(work) })
SET work.form = $form
RETURN work;

// Create or reuse an AuthorityRecord and attach it to a Subject: a library
// subject heading (LCSH, FAST) with role subject_access. Keyed by (system,
// identifier) like Entity authority records; a retry under a different
// local ID is refused. The label comes from the authority's own record, so a
// code is never stored without its words.
MATCH (subject:Subject {id: $subjectId})
OPTIONAL MATCH (existing:AuthorityRecord {system: $system, identifier: $identifier})
WITH subject, existing
WHERE (existing IS NULL OR existing.id = $id) AND $label IS NOT NULL
MERGE (record:AuthorityRecord {system: $system, identifier: $identifier})
ON CREATE SET
  record.id = $id,
  record.label = $label,
  record.shortLabel = $shortLabel,
  record.description = $description,
  record.retrievedAt = $retrievedAt,
  record.sourceUri = $sourceUri,
  record.contentHash = $contentHash,
  record.rawPayloadUri = $rawPayloadUri,
  record.license = $license
ON MATCH SET
  record.label = coalesce($label, record.label),
  record.shortLabel = coalesce($shortLabel, record.shortLabel),
  record.retrievedAt = coalesce($retrievedAt, record.retrievedAt)
MERGE (subject)-[relationship:HAS_AUTHORITY_RECORD]->(record)
ON CREATE SET
  relationship.role = $role,
  relationship.relation = $relation,
  relationship.status = $linkStatus
RETURN subject, relationship, record;

// Record what a Wikidata statement observation states about time, normalized
// by the adapter (start/end, point, or earliest/latest qualifiers, or the
// statement's own time value), and its other qualifiers as JSON. Source facts:
// fixed once set; a retry with the same values succeeds, different ones are refused.
MATCH (observation:SourceObservation {id: $id, sourceSystem: "Wikidata"})
WHERE (observation.statementQualifiers IS NULL
       OR (coalesce(observation.statementTimeEdtf, "") = coalesce($statementTimeEdtf, "")
           AND coalesce(observation.statementTimeMode, "") = coalesce($statementTimeMode, "")
           AND observation.statementQualifiers = $statementQualifiers))
SET observation.statementTimeEdtf = $statementTimeEdtf,
    observation.statementTimeCalendar = $statementTimeCalendar,
    observation.statementTimeMode = $statementTimeMode,
    observation.statementTimeDisplay = $statementTimeDisplay,
    observation.statementQualifiers = $statementQualifiers
RETURN observation;

// Correct how a recorded statement time is read: from "during" to "within",
// for a value known only to its decade or century, which is sometime within
// that span, never throughout it. The source facts (the value, its calendar,
// the qualifiers) stay fixed: refused unless the normalized value is the one
// recorded and the mode moves from during to within. A retry is a no-op.
MATCH (observation:SourceObservation {id: $id, sourceSystem: "Wikidata"})
WHERE observation.statementTimeEdtf = $statementTimeEdtf
  AND (observation.statementTimeMode = "during" OR observation.statementTimeMode = "within")
  AND $statementTimeMode = "within"
SET observation.statementTimeRenormalizedFrom = coalesce(observation.statementTimeRenormalizedFrom,
                                                         CASE WHEN observation.statementTimeMode = "during" THEN "during" END),
    observation.statementTimeRenormalizedAt = coalesce(observation.statementTimeRenormalizedAt,
                                                       CASE WHEN observation.statementTimeMode = "during" THEN $decidedAt END),
    observation.statementTimeRenormalizedBasis = coalesce(observation.statementTimeRenormalizedBasis,
                                                          CASE WHEN observation.statementTimeMode = "during" THEN $basis END),
    observation.statementTimeMode = "within"
RETURN observation;

// Remove the Year links of a claim that has left the live graph (superseded or
// rejected): Year links are a rebuildable navigation projection of live claims.
MATCH (assertion:Assertion {id: $assertionId})
WHERE assertion.status IN ["superseded", "rejected"]
OPTIONAL MATCH (assertion)-[link:IN_YEAR]->(:Year)
WITH assertion, collect(link) AS links
FOREACH (link IN links | DELETE link)
RETURN assertion.id AS id, size(links) AS removed;

// Link an Entity to an AuthorityRecord that already exists, by (system,
// identifier), without changing the record: its label and provenance stay
// its own (a Subject's heading keeps the heading's words). The link records
// the source statement's rank and reference count, refreshed on a retry.
MATCH (entity:Entity {id: $entityId})
MATCH (record:AuthorityRecord {system: $system, identifier: $identifier})
MERGE (entity)-[link:HAS_AUTHORITY_RECORD]->(record)
ON CREATE SET
  link.role = $role,
  link.relation = $relation,
  link.status = $linkStatus
SET link.statementRank = $statementRank,
    link.statementReferences = $statementReferences
RETURN entity, link, record;

// Move an AuthorityRecord to another system, under the local ID that system
// gives it, with its display text recomposed. Refused if a record already
// holds that system and identifier (merge into it instead) or the new ID.
// The former ID is kept.
MATCH (record:AuthorityRecord {id: $id})
WHERE NOT EXISTS { MATCH (other:AuthorityRecord {system: $system, identifier: record.identifier}) WHERE other <> record }
  AND NOT EXISTS { MATCH (other:AuthorityRecord {id: $newId}) WHERE other <> record }
SET record.formerId = coalesce(record.formerId, record.id),
    record.id = $newId,
    record.system = $system,
    record.label = $label,
    record.shortLabel = $shortLabel
RETURN record;

// Retire a duplicate AuthorityRecord into the record for the same identifier
// that stays: its links move there with their properties (a link the target
// already has is kept as it is), and the duplicate is deleted, its ID kept on
// the target. Refused unless both exist with the same identifier and the
// duplicate has no relationships other than authority links.
MATCH (duplicate:AuthorityRecord {id: $id}), (target:AuthorityRecord {id: $targetId})
WHERE duplicate <> target AND duplicate.identifier = target.identifier
  AND NOT EXISTS { MATCH (duplicate)-[r]-() WHERE type(r) <> "HAS_AUTHORITY_RECORD" }
CALL (duplicate, target) {
  MATCH (node)-[old:HAS_AUTHORITY_RECORD]->(duplicate)
  MERGE (node)-[moved:HAS_AUTHORITY_RECORD]->(target)
  ON CREATE SET moved = properties(old)
  RETURN count(old) AS moved
}
SET target.mergedIds = coalesce(target.mergedIds, []) + duplicate.id
DETACH DELETE duplicate
RETURN target, moved;

// ---------------------------------------------------------------------------
// Gazetteer (27-GAZETTEER.md): Locations, off the canvas like Years. Batched:
// each takes $rows and is refused (zero rows) unless every row is written.
// ---------------------------------------------------------------------------

// Upsert a batch of Locations. A Location's system and identifier are fixed
// at creation: a row naming an existing id under another system or
// identifier refuses the batch. Coordinates become a point when given.
UNWIND $rows AS row
MERGE (location:Location {id: row.id})
ON CREATE SET location.system = row.system, location.identifier = row.identifier
WITH location, row
WHERE location.system = row.system AND location.identifier = row.identifier
SET location.label = row.label,
    location.kind = row.kind,
    location.dataset = row.dataset,
    location.location = CASE WHEN row.lat IS NULL OR row.lon IS NULL THEN null
                             ELSE point({longitude: row.lon, latitude: row.lat}) END,
    location.population = row.population,
    location.placeTypes = row.placeTypes,
    location.names = row.names,
    location.nameAttestations = row.nameAttestations
WITH count(location) AS written
WHERE written = size($rows)
RETURN written;

// Link a batch of Locations to their parents. In the modern tree a Location
// has one parent: a link to another modern parent is replaced. In the ancient
// tree several parents are kept, one link per relation, with Pleiades'
// period keys. Refused unless both ends of every row exist.
UNWIND $rows AS row
MATCH (child:Location {id: row.child}), (parent:Location {id: row.parent})
WHERE child <> parent
CALL (child, parent, row) {
  MATCH (child)-[old:WITHIN {tree: "modern"}]->(other)
  WHERE row.tree = "modern" AND other <> parent
  DELETE old
}
MERGE (child)-[within:WITHIN {tree: row.tree, relation: row.relation}]->(parent)
SET within.periods = row.periods
WITH count(within) AS written
WHERE written = size($rows)
RETURN written;

// Link a batch of ancient Locations to the modern Location they lie in: how
// the link was made ("pleiades reference" or "nearest place"), the distance,
// and the populated place it went through. One link per pair.
UNWIND $rows AS row
MATCH (ancient:Location {id: row.ancient}), (modern:Location {id: row.modern})
MERGE (ancient)-[link:MODERN_LOCATION]->(modern)
SET link.how = row.how,
    link.distanceKm = row.distanceKm,
    link.viaId = row.viaId,
    link.viaLabel = row.viaLabel
WITH count(link) AS written
WHERE written = size($rows)
RETURN written;

// Link a batch of Place Entities to their gazetteer Locations, by an
// identifier the Entity already holds (`basis`). Refused unless every Entity
// is of kind Place and every Location exists.
UNWIND $rows AS row
MATCH (place:Entity:Place {id: row.entity}), (location:Location {id: row.location})
MERGE (place)-[link:AT_LOCATION]->(location)
ON CREATE SET link.status = row.status
SET link.basis = row.basis
WITH count(link) AS written
WHERE written = size($rows)
RETURN written;

// upsert_image_observation (2026-10-18; 32 §2.1b): an image the curator gathered, recorded by the
// hash of its file. It shows what `depicts` says; it is never evidence for a claim (the validator
// takes passages, transcriptions, records, and Wikidata statements only). Its facts are fixed once
// recorded; the file stays in the curator's folder, never in Neo4j.
MERGE (image:SourceObservation {id: $id})
ON CREATE SET
  image.label = $label,
  image.shortLabel = $shortLabel,
  image.observationKind = "image",
  image.sourceSystem = "curator",
  image.depicts = $depicts,
  image.madeBy = $madeBy,
  image.madeOn = $madeOn,
  image.rights = $rights,
  image.collection = $collection,
  image.accession = $accession,
  image.sourceUri = $sourceUri,
  image.visibility = $visibility,
  image.capturedBy = $capturedBy,
  image.capturedAt = $capturedAt,
  image.retrievedAt = $capturedAt,
  image.contentHash = $contentHash,
  image.rawPayloadUri = $rawPayloadUri,
  image.status = "observed"
ON MATCH SET
  image.label = coalesce($label, image.label),
  image.shortLabel = coalesce($shortLabel, image.shortLabel)
RETURN image;

// set_entity_kind (2026-11-12): move an Entity from one subtype to another when it was filed under
// the wrong kind (matrona, a status, filed as an Office). The caller names the kind it expects the
// Entity to have now ($from), so a stale decision cannot move the wrong thing. Refused while any
// claim that is not rejected or superseded names the Entity: settle those claims first, since a
// predicate's allowed kinds were checked against the old kind; a cited Work cannot stop being a
// Work (moving to Work is allowed). Records the previous kind and who
// decided, with the basis. A retry with the same target kind changes nothing.
MATCH (entity:Entity {id: $id})
WHERE $kind IN ["Person", "Place", "Event", "Group", "Work", "Object", "Period", "Office", "Concept", "Polity", "Type", "Question", "Position", "Law", "Decree", "Deity", "Other"] AND $from IN ["Person", "Place", "Event", "Group", "Work", "Object", "Period", "Office", "Concept", "Polity", "Type", "Question", "Position", "Law", "Decree", "Deity", "Other"] AND $kind <> $from
  AND ($from IN labels(entity) OR ($kind IN labels(entity) AND entity.previousKind = $from))
  AND NOT EXISTS {
    MATCH (claim:Assertion)-[:ASSERTION_SUBJECT|ASSERTION_OBJECT|ASSERTION_ROLE|ASSERTION_CONTEXT]->(entity)
    WHERE NOT claim.status IN ["rejected", "superseded"]
  }
  // A Work that claims cite ("according to") or observations come from stays a Work.
  AND ($kind = "Work" OR NOT EXISTS {
    MATCH (claim:Assertion)-[:ATTRIBUTED_TO]->(entity) WHERE NOT claim.status IN ["rejected", "superseded"]
  })
  AND ($kind = "Work" OR NOT EXISTS { MATCH (:SourceObservation)-[:IN_WORK]->(entity) })
WITH entity, ($kind IN labels(entity) AND NOT $from IN labels(entity)) AS isRetry
SET entity.previousKind = CASE WHEN isRetry THEN entity.previousKind ELSE $from END,
    entity.kindChangedAt = CASE WHEN isRetry THEN entity.kindChangedAt ELSE $decidedAt END,
    entity.kindChangedBy = CASE WHEN isRetry THEN entity.kindChangedBy ELSE $decidedBy END,
    entity.kindChangeBasis = CASE WHEN isRetry THEN entity.kindChangeBasis ELSE $decisionBasis END
FOREACH (_ IN CASE WHEN NOT isRetry AND $from = "Person" THEN [1] ELSE [] END | REMOVE entity:Person)
FOREACH (_ IN CASE WHEN NOT isRetry AND $from = "Place" THEN [1] ELSE [] END | REMOVE entity:Place)
FOREACH (_ IN CASE WHEN NOT isRetry AND $from = "Event" THEN [1] ELSE [] END | REMOVE entity:Event)
FOREACH (_ IN CASE WHEN NOT isRetry AND $from = "Group" THEN [1] ELSE [] END | REMOVE entity:Group)
FOREACH (_ IN CASE WHEN NOT isRetry AND $from = "Work" THEN [1] ELSE [] END | REMOVE entity:Work)
FOREACH (_ IN CASE WHEN NOT isRetry AND $from = "Object" THEN [1] ELSE [] END | REMOVE entity:Object)
FOREACH (_ IN CASE WHEN NOT isRetry AND $from = "Period" THEN [1] ELSE [] END | REMOVE entity:Period)
FOREACH (_ IN CASE WHEN NOT isRetry AND $from = "Office" THEN [1] ELSE [] END | REMOVE entity:Office)
FOREACH (_ IN CASE WHEN NOT isRetry AND $from = "Concept" THEN [1] ELSE [] END | REMOVE entity:Concept)
FOREACH (_ IN CASE WHEN NOT isRetry AND $from = "Polity" THEN [1] ELSE [] END | REMOVE entity:Polity)
FOREACH (_ IN CASE WHEN NOT isRetry AND $from = "Type" THEN [1] ELSE [] END | REMOVE entity:Type)
FOREACH (_ IN CASE WHEN NOT isRetry AND $from = "Question" THEN [1] ELSE [] END | REMOVE entity:Question)
FOREACH (_ IN CASE WHEN NOT isRetry AND $from = "Position" THEN [1] ELSE [] END | REMOVE entity:Position)
FOREACH (_ IN CASE WHEN NOT isRetry AND $from = "Law" THEN [1] ELSE [] END | REMOVE entity:Law)
FOREACH (_ IN CASE WHEN NOT isRetry AND $from = "Decree" THEN [1] ELSE [] END | REMOVE entity:Decree)
FOREACH (_ IN CASE WHEN NOT isRetry AND $from = "Deity" THEN [1] ELSE [] END | REMOVE entity:Deity)
FOREACH (_ IN CASE WHEN NOT isRetry AND $from = "Other" THEN [1] ELSE [] END | REMOVE entity:Other)
FOREACH (_ IN CASE WHEN $kind = "Person" THEN [1] ELSE [] END | SET entity:Person)
FOREACH (_ IN CASE WHEN $kind = "Place" THEN [1] ELSE [] END | SET entity:Place)
FOREACH (_ IN CASE WHEN $kind = "Event" THEN [1] ELSE [] END | SET entity:Event)
FOREACH (_ IN CASE WHEN $kind = "Group" THEN [1] ELSE [] END | SET entity:Group)
FOREACH (_ IN CASE WHEN $kind = "Work" THEN [1] ELSE [] END | SET entity:Work)
FOREACH (_ IN CASE WHEN $kind = "Object" THEN [1] ELSE [] END | SET entity:Object)
FOREACH (_ IN CASE WHEN $kind = "Period" THEN [1] ELSE [] END | SET entity:Period)
FOREACH (_ IN CASE WHEN $kind = "Office" THEN [1] ELSE [] END | SET entity:Office)
FOREACH (_ IN CASE WHEN $kind = "Concept" THEN [1] ELSE [] END | SET entity:Concept)
FOREACH (_ IN CASE WHEN $kind = "Polity" THEN [1] ELSE [] END | SET entity:Polity)
FOREACH (_ IN CASE WHEN $kind = "Type" THEN [1] ELSE [] END | SET entity:Type)
FOREACH (_ IN CASE WHEN $kind = "Question" THEN [1] ELSE [] END | SET entity:Question)
FOREACH (_ IN CASE WHEN $kind = "Position" THEN [1] ELSE [] END | SET entity:Position)
FOREACH (_ IN CASE WHEN $kind = "Law" THEN [1] ELSE [] END | SET entity:Law)
FOREACH (_ IN CASE WHEN $kind = "Decree" THEN [1] ELSE [] END | SET entity:Decree)
FOREACH (_ IN CASE WHEN $kind = "Deity" THEN [1] ELSE [] END | SET entity:Deity)
FOREACH (_ IN CASE WHEN $kind = "Other" THEN [1] ELSE [] END | SET entity:Other)
RETURN entity;

// retire_entity_identity (2026-11-12): an Entity's accepted Wikidata identity names the wrong thing
// (Tarentum, the port city, linked to the Tarentum precinct in the Campus Martius). The link is kept
// as history with status rejected and who decided, with the basis; readers follow accepted links
// only. The Entity, its claims and its mentions are unchanged: the caller then links the right
// identity. A retry changes nothing.
MATCH (entity:Entity {id: $id})-[link:HAS_AUTHORITY_RECORD {role: "entity_identity"}]->
      (record:AuthorityRecord {system: "Wikidata", identifier: $qid})
WHERE link.status = "accepted" OR (link.status = "rejected" AND link.decidedAt IS NOT NULL)
WITH entity, link, record, link.status = "rejected" AS isRetry
SET link.decidedAt = CASE WHEN isRetry THEN link.decidedAt ELSE $decidedAt END,
    link.decidedBy = CASE WHEN isRetry THEN link.decidedBy ELSE $decidedBy END,
    link.decisionBasis = CASE WHEN isRetry THEN link.decisionBasis ELSE $decisionBasis END,
    link.status = "rejected"
RETURN entity, link, record;

// set_type_category (2026-11-13): a Type's category (D-039), one of the registry's typeCategories
// (role, unit type, organizational pattern, power, status). Who set it, when, and why are kept on
// the node, so a later change shows what it replaced. A retry with the same category changes nothing.
MATCH (type:Entity:Type {id: $id})
WHERE $category IN $allowedCategories
WITH type, coalesce(type.typeCategory = $category, false) AS isRetry
SET type.typeCategoryPrevious = CASE WHEN isRetry THEN type.typeCategoryPrevious ELSE type.typeCategory END,
    type.typeCategorySetAt = CASE WHEN isRetry THEN type.typeCategorySetAt ELSE $decidedAt END,
    type.typeCategorySetBy = CASE WHEN isRetry THEN type.typeCategorySetBy ELSE $decidedBy END,
    type.typeCategoryBasis = CASE WHEN isRetry THEN type.typeCategoryBasis ELSE $decisionBasis END,
    type.typeCategory = $category
RETURN type;

// drop_unlabelled_year_links (2026-11-13): Year links made before each link said how (as: start,
// end, during, earliest, latest) are removed, so link_assertion_years can tether the claim again by
// temporal.year_links. Only links without `as` go; labelled links and the claim are unchanged.
// Refused when the claim has no unlabelled link.
MATCH (assertion:Assertion {id: $assertionId})-[link:IN_YEAR]->(:Year)
WHERE link.as IS NULL
WITH assertion, collect(link) AS links
FOREACH (link IN links | DELETE link)
RETURN assertion.id AS id, size(links) AS removed;

// set_work_standing (2026-11-15, D-148): a Work's standing for attestation (42): primary (an
// ancient source), secondary (a modern study), or tertiary (a reference work). Who set it, when,
// and why are kept on the node, so a later change shows what it replaced. A retry with the same
// standing changes nothing.
MATCH (work:Entity:Work {id: $id})
WHERE $standing IN ["primary", "secondary", "tertiary"]
WITH work, coalesce(work.standing = $standing, false) AS isRetry
SET work.standingPrevious = CASE WHEN isRetry THEN work.standingPrevious ELSE work.standing END,
    work.standingSetAt = CASE WHEN isRetry THEN work.standingSetAt ELSE $decidedAt END,
    work.standingSetBy = CASE WHEN isRetry THEN work.standingSetBy ELSE $decidedBy END,
    work.standingBasis = CASE WHEN isRetry THEN work.standingBasis ELSE $decisionBasis END,
    work.standing = $standing
RETURN work;

// set_claim_basis (2026-11-15, D-148): what an attributed claim of a modern or reference Work is
// doing (42 §3): reports (retells an ancient source, with a rests-on link), reconstructs (the
// author's own argument), or unknown (not yet traced). Only an attributed claim; a retry with the
// same basis changes nothing.
MATCH (assertion:Assertion {id: $assertionId})-[:ATTRIBUTED_TO]->(:Entity:Work)
WHERE $basis IN ["reports", "reconstructs", "unknown"]
WITH assertion, coalesce(assertion.basis = $basis, false) AS isRetry
SET assertion.basisSetAt = CASE WHEN isRetry THEN assertion.basisSetAt ELSE $decidedAt END,
    assertion.basisSetBy = CASE WHEN isRetry THEN assertion.basisSetBy ELSE $decidedBy END,
    assertion.basis = $basis
RETURN assertion.id AS id, assertion.basis AS basis;

// confirm_work_standing (2026-11-15, D-148): the curator confirms a Work's standing as set. The
// standing itself is unchanged; refused when the Work has none or a different one. A retry keeps
// the first confirmation.
MATCH (work:Entity:Work {id: $id})
WHERE work.standing = $standing
SET work.standingConfirmedAt = coalesce(work.standingConfirmedAt, $decidedAt),
    work.standingConfirmedBy = coalesce(work.standingConfirmedBy, $decidedBy)
RETURN work.id AS id, work.standing AS standing;

// link_rests_on (2026-11-15, D-148): a modern or reference claim rests on what it retells: an
// ancient passage we hold (a SourceObservation) or, when the passage is not held, the ancient
// Work. Made by code from a citation (a footnote): a code-made extraction, accepted by rule
// (D-145), signed with the rule and the citation's words. A retry keeps the first link.
MATCH (assertion:Assertion {id: $assertionId})
MATCH (target) WHERE (target:SourceObservation OR target:Work) AND target.id = $targetId
MERGE (assertion)-[link:RESTS_ON]->(target)
ON CREATE SET link.status = "accepted", link.createdAt = $decidedAt, link.createdBy = $decidedBy,
              link.decisionBasis = $decisionBasis, link.citation = $citation, link.quotation = $quotation
RETURN assertion.id AS id, target.id AS target, link.status AS status;

// merge_unreviewed_entity (2026-11-15, D-152): the curator merges a code-made duplicate into the
// Entity that stays. Refused unless both exist, differ, and have the same labels; the duplicate has
// no identity (no AuthorityRecord) and nothing but its claims and derived fact edges; and no
// Proposal on its claims was decided by a person (rule acceptances only). Its claims and their
// Proposals are removed: the code that made them re-derives the evidence onto the Entity that
// stays. The merge is recorded there (mergedIds, alternativeNames, mergeLog). Rebuild the fact
// layer afterwards. A retry after the merge finds no duplicate and returns zero rows.
MATCH (duplicate:Entity {id: $duplicateId}), (survivor:Entity {id: $survivorId})
WHERE duplicate <> survivor AND labels(duplicate) = labels(survivor)
  AND NOT (duplicate)-[:HAS_AUTHORITY_RECORD]->()
  AND NOT EXISTS { MATCH (duplicate)-[r]-(n) WHERE NOT n:Assertion AND r.derived IS NULL }
  AND NOT EXISTS { MATCH (duplicate)<-[]-(:Assertion)<-[:PROPOSES]-(p:Proposal)
                   WHERE p.decidedBy IS NOT NULL AND NOT p.decidedBy STARTS WITH "rule:" }
OPTIONAL MATCH (duplicate)<-[]-(claim:Assertion)
WITH duplicate, survivor, collect(DISTINCT claim) AS claims
CALL (claims) { UNWIND claims AS claim OPTIONAL MATCH (claim)<-[:PROPOSES]-(p:Proposal) DETACH DELETE p }
CALL (claims) { UNWIND claims AS claim DETACH DELETE claim }
WITH duplicate, survivor, duplicate.id AS removedId, size(claims) AS removedClaims
SET survivor.mergedIds = coalesce(survivor.mergedIds, []) + removedId,
    survivor.alternativeNames = coalesce(survivor.alternativeNames, []) +
      [name IN [$alternativeName] WHERE name IS NOT NULL AND NOT name IN coalesce(survivor.alternativeNames, [])],
    survivor.mergeLog = coalesce(survivor.mergeLog, []) +
      (removedId + " merged " + $decidedAt + " by " + $decidedBy + ": " + $decisionBasis)
DETACH DELETE duplicate
RETURN survivor.id AS id, removedId, removedClaims;

// record_statement_references (2026-11-16): the works a Wikidata statement's own references cite
// ("stated in", P248, as QIDs) and the references as the payload gives them (JSON), read from the
// preserved payload. Fixed once set, like the statement's time: a retry keeps the first values.
MATCH (observation:SourceObservation {id: $id})
WHERE observation.sourceSystem = "Wikidata" AND observation.externalStatementId IS NOT NULL
SET observation.statementStatedIn = coalesce(observation.statementStatedIn, $statedIn),
    observation.statementReferences = coalesce(observation.statementReferences, $references)
RETURN observation.id AS id, observation.statementStatedIn AS statedIn;

// upsert_heading_record (2026-11-16): a library heading (LCSH, LCNAF) as an AuthorityRecord of its
// own, not attached to an Entity: a book's subject, or a heading's broader or related one. Keyed by
// (system, identifier); a retry under a different local ID is refused. Which Entity a heading is
// stays the curator's (an Entity's HAS_AUTHORITY_RECORD).
OPTIONAL MATCH (existing:AuthorityRecord {system: $system, identifier: $identifier})
WITH existing WHERE existing IS NULL OR existing.id = $id
MERGE (record:AuthorityRecord {system: $system, identifier: $identifier})
ON CREATE SET record.id = $id, record.label = $label, record.shortLabel = $label, record.sourceUri = $sourceUri,
              record.retrievedAt = $retrievedAt, record.contentHash = $contentHash, record.rawPayloadUri = $rawPayloadUri
ON MATCH SET record.label = coalesce(record.label, $label)
RETURN record.id AS id, record.label AS label;

// link_subject_heading (2026-11-16): a book's catalog record assigns it a subject heading. Read from
// the record by code: a code-made extraction, accepted by rule (D-145), signed with the rule and the
// heading as the record words it. A retry keeps the first link.
MATCH (work:Entity:Work {id: $workId})
MATCH (record:AuthorityRecord {system: $system, identifier: $identifier})
MERGE (work)-[link:HAS_SUBJECT_HEADING]->(record)
ON CREATE SET link.status = "accepted", link.heading = $heading, link.observationId = $observationId,
              link.createdAt = $decidedAt, link.createdBy = $decidedBy, link.decisionBasis = $decisionBasis
RETURN work.id AS work, record.id AS record;

// link_heading_relation (2026-11-16): a heading's record names a broader or a related heading
// (skos:broader, skos:narrower read in reverse, skos:related). Code-made, accepted by rule (D-145).
// Refused for any other relation. A retry keeps the first link.
MATCH (from:AuthorityRecord {system: $system, identifier: $from})
MATCH (to:AuthorityRecord {system: $system, identifier: $to})
WHERE $relation IN ["broader", "related"] AND from <> to
FOREACH (_ IN CASE WHEN $relation = "broader" THEN [1] ELSE [] END |
  MERGE (from)-[link:BROADER_HEADING]->(to)
  ON CREATE SET link.status = "accepted", link.createdAt = $decidedAt, link.createdBy = $decidedBy,
                link.sourceIdentifier = $sourceIdentifier)
FOREACH (_ IN CASE WHEN $relation = "related" THEN [1] ELSE [] END |
  MERGE (from)-[link:RELATED_HEADING]->(to)
  ON CREATE SET link.status = "accepted", link.createdAt = $decidedAt, link.createdBy = $decidedBy,
                link.sourceIdentifier = $sourceIdentifier)
RETURN from.id AS from, to.id AS to, $relation AS relation;

// restore_superseded_assertion (2026-11-19): undo a supersession the curator finds was wrong
// (a Question keeps every link its source evidences). An explicit, recorded curator act: the claim
// returns to the status it had (supersededFrom), its SUPERSEDED_BY links are removed and their
// targets kept in formerReplacementIds, and the supersede fields stay as history. Refused unless
// the claim is superseded from proposed or accepted. A retry is a no-op that keeps the first
// restoration's metadata.
MATCH (assertion:Assertion {id: $assertionId})
WITH assertion,
     assertion.status IN ["proposed", "accepted"] AND assertion.restoredAt IS NOT NULL
       AND coalesce(assertion.restoredAt, "") >= coalesce(assertion.supersededAt, "") AS isRetry
WHERE isRetry OR (assertion.status = "superseded" AND assertion.supersededFrom IN ["proposed", "accepted"])
OPTIONAL MATCH (assertion)-[link:SUPERSEDED_BY]->(replacement:Assertion)
WITH assertion, isRetry, collect(link) AS links, collect(replacement.id) AS replacementIds
SET
  assertion.formerReplacementIds = CASE WHEN isRetry THEN assertion.formerReplacementIds ELSE replacementIds END,
  assertion.restoredAt = CASE WHEN isRetry THEN assertion.restoredAt ELSE $decidedAt END,
  assertion.restoredBy = CASE WHEN isRetry THEN assertion.restoredBy ELSE $decidedBy END,
  assertion.restoreBasis = CASE WHEN isRetry THEN assertion.restoreBasis ELSE $decisionBasis END,
  assertion.status = CASE WHEN isRetry THEN assertion.status ELSE assertion.supersededFrom END
FOREACH (link IN links | DELETE link)
RETURN assertion, assertion.formerReplacementIds AS formerReplacementIds;

// relabel_entity (2026-11-19): rename an Entity, with a decision trail (closes the gap that an
// upsert_entity label change records nothing). A null label or shortLabel keeps the current one.
// Each change appends one line to labelHistory: when, who, the old and new label and short label,
// and why. Refused unless the Entity exists and the curator gives a basis. A retry that changes
// nothing writes nothing. The claims that name the Entity are relabelled by set_claim_labels.
MATCH (entity:Entity {id: $id})
WHERE $decisionBasis IS NOT NULL AND trim($decisionBasis) <> ""
WITH entity, coalesce($label, entity.label) AS newLabel, coalesce($shortLabel, entity.shortLabel) AS newShort
WITH entity, newLabel, newShort,
     newLabel <> entity.label OR coalesce(newShort, "") <> coalesce(entity.shortLabel, "") AS changes
FOREACH (_ IN CASE WHEN changes THEN [1] ELSE [] END |
  SET entity.labelHistory = coalesce(entity.labelHistory, []) +
        [$decidedAt + " | " + $decidedBy + " | " + entity.label + " (" + coalesce(entity.shortLabel, "-") + ") -> "
         + newLabel + " (" + coalesce(newShort, "-") + ") | " + $decisionBasis],
      entity.label = newLabel,
      entity.shortLabel = newShort,
      entity.relabeledAt = $decidedAt,
      entity.relabeledBy = $decidedBy)
RETURN entity, changes;

// set_claim_labels (2026-11-19): write a claim's label and short caption, rebuilt by code from its
// stored parts after an entity it names is renamed, and the labels of its Proposals with them.
// Display text only: never the claim's meaning, its id, or its evidence. Refused for an unknown claim.
MATCH (assertion:Assertion {id: $assertionId})
SET assertion.label = $label, assertion.shortLabel = $shortLabel
WITH assertion
OPTIONAL MATCH (proposal:Proposal)-[:PROPOSES]->(assertion)
FOREACH (_ IN CASE WHEN proposal IS NULL THEN [] ELSE [1] END |
  SET proposal.label = CASE WHEN proposal.operation = "addEvidence"
                            THEN "Proposal to add evidence: " + $label ELSE "Proposal to accept: " + $label END,
      proposal.shortLabel = CASE WHEN proposal.operation = "addEvidence"
                                 THEN "+evidence: " + $shortLabel ELSE $shortLabel END)
RETURN assertion.id AS id, count(proposal) AS proposals;

// set_group_category (2026-11-19, registry v20): a Group's groupCategory (gens), with who set it
// and why, like set_type_category. Refused for a category the registry does not list, or a
// non-Group. A retry with the same category keeps the first decision.
MATCH (group:Entity:Group {id: $id})
WHERE $category IN $allowedCategories
WITH group, coalesce(group.groupCategory = $category, false) AS isRetry
SET group.groupCategoryPrevious = CASE WHEN isRetry THEN group.groupCategoryPrevious ELSE group.groupCategory END,
    group.groupCategorySetAt = CASE WHEN isRetry THEN group.groupCategorySetAt ELSE $decidedAt END,
    group.groupCategorySetBy = CASE WHEN isRetry THEN group.groupCategorySetBy ELSE $decidedBy END,
    group.groupCategoryBasis = CASE WHEN isRetry THEN group.groupCategoryBasis ELSE $decisionBasis END,
    group.groupCategory = $category
RETURN group;

// set_name_parts (2026-11-19, 46 §4.3): a Person's praenomen, nomen, cognomen and agnomen, as words
// read by code from an authority record (Wikidata P2358, P2359, P2365, P2366) or from a source's
// entry heading (a SourceObservation: "Scarpus, L. Pinarius"): a code-made extraction, accepted by
// rule (D-145). Display only, never evidence. nameSource names the record or passage (and a
// record's revision). A null part is left unset. Refused for a non-Person or an unknown source.
MATCH (person:Entity:Person {id: $id})
MATCH (source {id: $sourceId}) WHERE source:AuthorityRecord OR source:SourceObservation
SET person.praenomen = $praenomen, person.nomen = $nomen, person.cognomen = $cognomen,
    person.agnomen = $agnomen,
    person.nameSource = source.label + CASE WHEN source:AuthorityRecord
                          THEN " revision " + coalesce(toString(source.sourceRevision), "unknown") ELSE "" END,
    person.nameSetAt = $decidedAt, person.nameSetBy = $decidedBy
RETURN person;

// upsert_alias_proposal (2026-11-19, 46 §4.5): an agent suggests an alias for an Entity, with its
// kind (convention, attested), reason, the other entities that bear the name (sharedWith), and,
// when attested, the passage that writes it (PROPOSES_EVIDENCE). Only the curator decides it
// (decide_alias_proposal). Refused when the Entity already bears the name, or a named passage does
// not exist. A retry keeps the first proposal.
MATCH (entity:Entity {id: $entityId})
WHERE NOT toLower($alias) IN [name IN [entity.label, entity.shortLabel] + coalesce(entity.alternativeNames, [])
                              WHERE name IS NOT NULL | toLower(name)]
  AND ($observationId IS NULL OR EXISTS { MATCH (:SourceObservation {id: $observationId}) })
MERGE (proposal:Proposal {id: $id})
ON CREATE SET proposal.operation = "addAlias", proposal.alias = $alias, proposal.aliasKind = $aliasKind,
              proposal.sharedWith = $sharedWith, proposal.label = $label, proposal.shortLabel = $shortLabel,
              proposal.status = "submitted", proposal.createdBy = $createdBy, proposal.createdAt = $createdAt,
              proposal.rationale = $rationale, proposal.draftSchemaVersion = $draftSchemaVersion,
              proposal.predicateRegistryVersion = $predicateRegistryVersion
MERGE (proposal)-[:PROPOSES_ALIAS]->(entity)
WITH proposal
OPTIONAL MATCH (observation:SourceObservation {id: $observationId})
FOREACH (_ IN CASE WHEN observation IS NULL THEN [] ELSE [1] END |
  MERGE (proposal)-[evidence:PROPOSES_EVIDENCE]->(observation) ON CREATE SET evidence.quotation = $quotation)
RETURN proposal;

// decide_alias_proposal (2026-11-19): the curator accepts an alias (it joins the Entity's
// alternativeNames) or rejects it with a reason code. Refused for anything but an open alias
// proposal, or a rejection without a known reason. A retry with the same decision is a no-op.
MATCH (proposal:Proposal {id: $proposalId, operation: "addAlias"})-[:PROPOSES_ALIAS]->(entity:Entity)
WHERE $status IN ["accepted", "rejected"]
  AND (proposal.status = "submitted" OR proposal.status = $status)
  AND ($status = "accepted" OR $reason IN ["false", "unsupported", "malformed", "underspecified", "superseded-by-model"])
WITH proposal, entity, proposal.status = $status AS isRetry
SET proposal.decidedAt = CASE WHEN isRetry THEN proposal.decidedAt ELSE $decidedAt END,
    proposal.decidedBy = CASE WHEN isRetry THEN proposal.decidedBy ELSE $decidedBy END,
    proposal.decisionBasis = CASE WHEN isRetry THEN proposal.decisionBasis ELSE $decisionBasis END,
    proposal.decisionReason = CASE WHEN isRetry THEN proposal.decisionReason ELSE $reason END,
    proposal.status = $status
FOREACH (_ IN CASE WHEN $status = "accepted" AND NOT proposal.alias IN coalesce(entity.alternativeNames, [])
                   THEN [1] ELSE [] END |
  SET entity.alternativeNames = coalesce(entity.alternativeNames, []) + [proposal.alias])
RETURN proposal, entity;

// upsert_rests_on_check (2026-11-21, D-169): a reasoning check of the RESTS_ON links code made from
// a footnote (wikipedia_footnotes). One Proposal per claim, citing the claim (CHECKS_CLAIM) and each
// passage it was linked to (CHECKS_PASSAGE: the verdict states, partly or absent, the passage's own
// words that carry it, the reason, and whether those words were found verbatim). The status is
// given: accepted by rule when every link is confirmed in verified words (the links keep their
// acceptance), else submitted for the curator (decide_rests_on_check). Each link records the check.
// A newer check (another prompt version) supersedes the claim's open checks: rejected,
// superseded-by-model, kept as history, and the links take the newer verdicts. Refused unless every
// passage named is one the claim RESTS_ON. A retry keeps the first check.
MATCH (assertion:Assertion {id: $assertionId})
WHERE size($checks) > 0 AND $status IN ["accepted", "submitted"]
  AND all(c IN $checks WHERE EXISTS { MATCH (assertion)-[:RESTS_ON]->(:SourceObservation {id: c.observationId}) })
CALL (assertion) {
  MATCH (older:Proposal {operation: "checkRestsOn", status: "submitted"})-[:CHECKS_CLAIM]->(assertion)
  WHERE older.id <> $id
  SET older.status = "rejected", older.decisionReason = "superseded-by-model", older.decidedAt = $createdAt,
      older.decidedBy = $createdBy, older.decisionBasis = "Superseded by a newer check: " + $id
  RETURN count(older) AS superseded
}
MERGE (proposal:Proposal {id: $id})
ON CREATE SET proposal.operation = "checkRestsOn", proposal.label = $label, proposal.shortLabel = $shortLabel,
              proposal.status = $status, proposal.checkVerdict = $verdict, proposal.createdBy = $createdBy,
              proposal.createdAt = $createdAt, proposal.rationale = $rationale, proposal.modelId = $modelId,
              proposal.promptVersion = $promptVersion, proposal.draftSchemaVersion = $draftSchemaVersion,
              proposal.predicateRegistryVersion = $predicateRegistryVersion, proposal.decidedAt = $decidedAt,
              proposal.decidedBy = $decidedBy, proposal.decisionBasis = $decisionBasis
MERGE (proposal)-[:CHECKS_CLAIM]->(assertion)
WITH proposal, assertion
UNWIND $checks AS c
MATCH (assertion)-[link:RESTS_ON]->(observation:SourceObservation {id: c.observationId})
MERGE (proposal)-[checked:CHECKS_PASSAGE]->(observation)
ON CREATE SET checked.verdict = c.verdict, checked.words = c.words, checked.reason = c.reason,
              checked.verified = c.verified
SET link.check = checked.verdict, link.checkProposal = proposal.id, link.checkedAt = proposal.createdAt
RETURN proposal.id AS id, proposal.status AS status, count(checked) AS passages;

// decide_rests_on_check (2026-11-21, D-169): the curator accepts a check, and its verdicts apply (a
// link whose passage does not state the claim is rejected and kept as history, one that states it
// in part is marked partial), or rejects it with a reason code, and every link stays as it was.
// Refused for anything but an open check, or a rejection without a known reason. Rebuild the fact
// layer afterwards. A retry with the same decision is a no-op.
MATCH (proposal:Proposal {id: $proposalId, operation: "checkRestsOn"})-[:CHECKS_CLAIM]->(assertion:Assertion)
WHERE $status IN ["accepted", "rejected"]
  AND (proposal.status = "submitted" OR proposal.status = $status)
  AND ($status = "accepted" OR $reason IN ["false", "unsupported", "malformed", "underspecified", "superseded-by-model"])
WITH proposal, assertion, proposal.status = $status AS isRetry
SET proposal.decidedAt = CASE WHEN isRetry THEN proposal.decidedAt ELSE $decidedAt END,
    proposal.decidedBy = CASE WHEN isRetry THEN proposal.decidedBy ELSE $decidedBy END,
    proposal.decisionBasis = CASE WHEN isRetry THEN proposal.decisionBasis ELSE $decisionBasis END,
    proposal.decisionReason = CASE WHEN isRetry THEN proposal.decisionReason ELSE $reason END,
    proposal.status = $status
WITH proposal, assertion, isRetry
CALL (proposal, assertion, isRetry) {
  MATCH (proposal)-[checked:CHECKS_PASSAGE]->(:SourceObservation)<-[link:RESTS_ON]-(assertion)
  WHERE $status = "accepted" AND NOT isRetry AND checked.verdict IN ["absent", "partly"]
  SET link.status = CASE WHEN checked.verdict = "absent" THEN "rejected" ELSE link.status END,
      link.support = CASE WHEN checked.verdict = "partly" THEN "partial" ELSE link.support END,
      link.statusChangedAt = $decidedAt, link.statusChangedBy = $decidedBy
  RETURN count(link) AS applied
}
RETURN proposal.id AS id, proposal.status AS status, applied;
