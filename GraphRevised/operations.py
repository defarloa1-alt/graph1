"""Named access to the Phase 3 direct Cypher operations."""

from __future__ import annotations

from pathlib import Path
from typing import Any

OPERATIONS_PATH = Path(__file__).resolve().parent / "13-PHASE-3-DIRECT-OPERATIONS.cypher"

# Statement order in the operations file.
OPERATION_NAMES = (
    "get_node",
    "get_subject",
    "get_neighborhood",
    "get_evidence",
    "get_temporal_context",
    "upsert_entity",
    "upsert_subject",
    "link_subject_focus",
    "link_year",
    "upsert_authority",
    "upsert_observation",
    "upsert_passage_observation",
    "upsert_assertion",
    "link_support",
    "upsert_proposal",
    "upsert_evidence_proposal",
    "link_pending_evidence",
    "decide_proposal",
    "apply_accepted_evidence",
    "reopen_assertion",
    "supersede_assertion",
    "retract_assertion",
    "upsert_qualified_assertion",
    "set_pending_qualifier_quotations",
    "link_assertion_years",
    "link_observation_work",
    "link_promoted_from",
    "upsert_transcription_observation",
    "add_transcription_footnotes",
    "upsert_annotation",
    "set_annotation_status",
    "delete_annotation",
    "decide_entity",
    "upsert_record_observation",
    "set_work_form",
    "upsert_subject_authority",
    "record_statement_time",
    "renormalize_statement_time",
    "unlink_assertion_years",
    "link_authority",
    "rename_authority_system",
    "merge_authority_into",
    "upsert_locations",
    "link_location_parents",
    "link_modern_locations",
    "link_place_locations",
    "upsert_image_observation",
    "set_entity_kind",
    "retire_entity_identity",
    "set_type_category",
    "drop_unlabelled_year_links",
    "set_work_standing",
    "set_claim_basis",
    "confirm_work_standing",
    "link_rests_on",
    "merge_unreviewed_entity",
    "record_statement_references",
    "upsert_heading_record",
    "link_subject_heading",
    "link_heading_relation",
    "restore_superseded_assertion",
    "relabel_entity",
    "set_claim_labels",
    "set_group_category",
    "set_name_parts",
    "upsert_alias_proposal",
    "decide_alias_proposal",
    "upsert_rests_on_check",
    "decide_rests_on_check",
)


class RefusedWrite(RuntimeError):
    """A guarded write returned zero rows: the operation refused the request."""


def load_operations(path: Path = OPERATIONS_PATH) -> dict[str, str]:
    """Return the operations file as {operation name: Cypher statement}."""
    lines = [
        line
        for line in path.read_text(encoding="utf-8").splitlines()
        if not line.strip().startswith("//")
    ]
    statements = [part.strip() for part in "\n".join(lines).split(";")]
    statements = [statement for statement in statements if statement]
    if len(statements) != len(OPERATION_NAMES):
        raise ValueError(
            f"{path.name} has {len(statements)} statements; expected {len(OPERATION_NAMES)}"
        )
    return dict(zip(OPERATION_NAMES, statements))


# D-193 (58 §4): no second Entity for an identifier already held. Read in the write's own transaction,
# so two writes cannot race past it. A deprecated or rejected holder (a merge's loser) does not count.
IDENTITY_HELD = """
MATCH (other:Entity)-[link:HAS_AUTHORITY_RECORD {role: 'entity_identity'}]->
      (:AuthorityRecord {system: $system, identifier: $identifier})
WHERE other.id <> $entityId AND NOT coalesce(other.status, '') IN ['deprecated', 'rejected']
RETURN other.id AS id, other.label AS label
"""


class IdentityHeld(RefusedWrite):
    """An authority identifier would become a second live Entity's identity."""


def identity_held_by(tx: Any, params: dict[str, Any]) -> list[dict]:
    """The other live entities that already hold this identifier as their identity; empty when none."""
    return tx.run(IDENTITY_HELD, {k: params.get(k) for k in ("system", "identifier", "entityId")}).data()


def run_write(tx: Any, operations: dict[str, str], name: str, params: dict[str, Any]) -> list[dict]:
    """Run a guarded write, raising RefusedWrite when it returns zero rows. An identity link
    (upsert_authority with role entity_identity) to an identifier another live Entity holds is refused
    with IdentityHeld (D-193): the curator merges or splits; a write never does."""
    if name == "upsert_authority" and params.get("role") == "entity_identity":
        holders = identity_held_by(tx, params)
        if holders:
            names = ", ".join(f"{h['label']} ({h['id']})" for h in holders)
            raise IdentityHeld(f"{params.get('system')} {params.get('identifier')} is already the identity of "
                               f"{names}; not linked to {params.get('entityId')}")
    rows = tx.run(operations[name], params).data()
    if not rows:
        raise RefusedWrite(f"{name} refused: {params}")
    return rows
