"""Versioned predicate registry and deterministic assertion/proposal IDs."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from .schema import ProposalDraft

REGISTRY_PATH = Path(__file__).resolve().parent / "predicates.v23.json"

Requirement = Literal["none", "optional", "required"]
TimeRequirement = Literal["none", "optional", "required", "withRole"]


@dataclass(frozen=True)
class WikidataMapping:
    pid: str
    direction: Literal["forward", "inverse"]
    # A bound: the statement evidences only that end of the claim's interval (inception for the
    # start of a span, dissolution for its end), never the whole claim (registry v15).
    bound: Literal["start", "end"] | None = None


CrmFit = Literal["direct", "partial", "event", "crminf", "none"]


@dataclass(frozen=True)
class CrmMapping:
    """How a kind or predicate is told in CIDOC CRM 7.1.3 and CRMinf 1.2.1 (registry v23, D-190, doc 56).
    Metadata for export and for agents choosing a shape; nothing in the graph's behaviour reads it."""

    fit: CrmFit
    terms: tuple[str, ...] = ()  # CRM (E, P) and CRMinf (I, J) identifiers, checked against CIDOC/*_terms.json
    path: str | None = None  # in words: the event path, the part covered, or why there is no CRM property


def _crm(item: dict[str, Any] | None) -> CrmMapping | None:
    if item is None:
        return None
    return CrmMapping(fit=item["fit"], terms=tuple(item.get("terms", ())), path=item.get("path"))


@dataclass(frozen=True)
class Qualifiers:
    """Which qualifiers a predicate allows or requires. `withRole`: time is
    required when the claim has a role and allowed otherwise."""

    context: Requirement = "none"
    role: Requirement = "none"
    time: TimeRequirement = "none"
    quantity: Requirement = "none"
    stance: Requirement = "none"  # holds: originates, adopts, modifies (registry v17)
    reception: Requirement = "none"  # hadReception: dominant, contested, minority, abandoned (registry v17)


@dataclass(frozen=True)
class PredicateDefinition:
    id: str
    display: str
    subject_kinds: frozenset[str]
    object_kinds: frozenset[str]
    symmetric: bool
    wikidata: tuple[WikidataMapping, ...]
    definition: str | None = None
    qualifiers: Qualifiers = Qualifiers()
    modes: frozenset[str] = frozenset({"asserted"})
    category: Literal["factual", "interpretive"] = "factual"  # a claim may also be imaginative, from its Work
    context_kinds: frozenset[str] = frozenset({"Event"})
    role_kinds: frozenset[str] | None = None  # None: the registry's roleKind
    kind_pairs: frozenset[tuple[str, str]] | None = None  # None: any subject kind with any object kind
    once: bool = False  # a fact that happens once (born, occurred): differing sources dispute it
    # v20: the object's category (a Type's typeCategory or a Group's groupCategory) must be one of these
    object_categories: frozenset[str] | None = None
    crm: CrmMapping | None = None  # v23 (D-190): its CIDOC CRM mapping

    def allows_kinds(self, subject_kind: str, object_kind: str | None) -> bool:
        """Whether a subject of one kind may take an object of the other (kindPairs, when declared)."""
        if subject_kind not in self.subject_kinds:
            return False
        if object_kind is None:
            return self.unary
        if object_kind not in self.object_kinds:
            return False
        return self.kind_pairs is None or (subject_kind, object_kind) in self.kind_pairs

    @property
    def unary(self) -> bool:
        """A unary predicate has no object: its content is its qualifiers."""
        return not self.object_kinds


@dataclass(frozen=True)
class PredicateRegistry:
    version: str
    temporal_qualifier_pids: frozenset[str]
    role_qualifier_pids: frozenset[str]
    predicates: dict[str, PredicateDefinition]
    entity_kinds: tuple[str, ...] = ()
    role_kind: str = "Other"
    work_forms: frozenset[str] = frozenset()
    type_categories: frozenset[str] = frozenset()  # a Type's typeCategory (D-039)
    group_categories: frozenset[str] = frozenset()  # a Group's groupCategory (v20: gens)
    creative_forms: frozenset[str] = frozenset()  # a claim attributed to a Work of one of these forms is imaginative
    stances: tuple[str, ...] = ()  # how a Work holds a Position (v17)
    receptions: tuple[str, ...] = ()  # how a Position stood in scholarship over a span (v17)
    kind_crm: dict[str, CrmMapping] | None = None  # v23 (D-190): each entity kind's CIDOC CRM class
    crm_profile: dict[str, Any] | None = None  # v23: the CRM versions and how a claim itself is told

    def get(self, predicate_id: str) -> PredicateDefinition | None:
        return self.predicates.get(predicate_id)

    def role_kinds(self, definition: PredicateDefinition) -> frozenset[str]:
        return definition.role_kinds if definition.role_kinds is not None else frozenset({self.role_kind})

    def claim_category(self, definition: PredicateDefinition, work_form: str | None) -> str:
        """A claim attributed to a creative Work is imaginative, whatever its predicate;
        otherwise the predicate's own category (factual or interpretive)."""
        return "imaginative" if work_form in self.creative_forms else definition.category

    def for_wikidata(self, pid: str) -> list[tuple[PredicateDefinition, WikidataMapping]]:
        return [
            (definition, mapping)
            for definition in self.predicates.values()
            for mapping in definition.wikidata
            if mapping.pid == pid
        ]


def load_registry(path: Path = REGISTRY_PATH) -> PredicateRegistry:
    data = json.loads(path.read_text(encoding="utf-8"))
    predicates = {
        item["id"]: PredicateDefinition(
            id=item["id"],
            display=item["display"],
            subject_kinds=frozenset(item["subjectKinds"]),
            object_kinds=frozenset(item["objectKinds"]),
            symmetric=item["symmetric"],
            wikidata=tuple(WikidataMapping(**mapping) for mapping in item["wikidata"]),
            definition=item.get("definition"),
            qualifiers=Qualifiers(**item.get("qualifiers", {})),
            modes=frozenset(item.get("modes", ["asserted"])),
            category=item.get("category", "factual"),
            context_kinds=frozenset(item.get("contextKinds", ["Event"])),
            role_kinds=frozenset(item["roleKinds"]) if "roleKinds" in item else None,
            kind_pairs=frozenset(tuple(pair) for pair in item["kindPairs"]) if "kindPairs" in item else None,
            once=item.get("once", False),
            object_categories=frozenset(item["objectCategories"]) if "objectCategories" in item else None,
            crm=_crm(item.get("crm")),
        )
        for item in data["predicates"]
    }
    return PredicateRegistry(
        version=data["version"],
        temporal_qualifier_pids=frozenset(data["temporalQualifierPropertyIds"]),
        role_qualifier_pids=frozenset(data.get("roleQualifierPropertyIds", [])),
        predicates=predicates,
        entity_kinds=tuple(data.get("entityKinds", ())),
        role_kind=data.get("roleKind", "Other"),
        work_forms=frozenset(data.get("workForms", ())),
        creative_forms=frozenset(data.get("creativeForms", ())),
        type_categories=frozenset(data.get("typeCategories", ())),
        group_categories=frozenset(data.get("groupCategories", ())),
        stances=tuple(data.get("stances", ())),
        receptions=tuple(data.get("receptions", ())),
        kind_crm={k: _crm(v) for k, v in data["entityKindCrm"].items()} if "entityKindCrm" in data else None,
        crm_profile=data.get("crmProfile"),
    )


def canonical_endpoints(
    definition: PredicateDefinition, subject_id: str, object_id: str | None
) -> tuple[str, str | None]:
    """Symmetric predicates store their endpoints in sorted order."""
    if definition.symmetric and object_id is not None:
        return tuple(sorted((subject_id, object_id)))  # type: ignore[return-value]
    return subject_id, object_id


def qualifier_signature(draft: ProposalDraft) -> dict[str, Any]:
    """The identity-defining qualifiers of a draft, in canonical form. Empty
    for an unqualified asserted claim, whose ID then has no qualifier suffix."""
    signature: dict[str, Any] = {}
    if draft.mode != "asserted":
        signature["mode"] = draft.mode
        signature["attributedTo"] = draft.attributed_to
    if draft.context_id:
        signature["context"] = draft.context_id
    if draft.role_id:
        signature["role"] = draft.role_id
    if draft.time is not None:
        time = draft.time
        if time.edtf:
            signature["time"] = {"edtf": time.edtf, "calendar": time.calendar}
            if time.mode != "during":  # an uncertain window is a different claim from a definite span
                signature["time"]["mode"] = time.mode
        elif time.relative_offset:
            signature["time"] = {"relativeOffset": time.relative_offset}
        else:
            signature["time"] = {"sourceExpression": time.source_expression}
    if draft.quantity is not None:
        signature["quantity"] = draft.quantity.signature()
    if draft.reception is not None:  # the stance is not: it never makes a different claim
        signature["reception"] = draft.reception
    return signature


def assertion_id(
    predicate_id: str,
    subject_id: str,
    object_id: str | None,
    qualifiers: dict[str, Any] | None = None,
) -> str:
    """chr:assertion:<subject slug>:<predicate-kebab>[:<object slug>][:q<digest>].

    Unqualified claims keep the original form; qualifiers append a digest of
    their canonical serialization, so differently qualified claims differ."""
    predicate_slug = re.sub(r"(?<!^)(?=[A-Z])", "-", predicate_id).lower()
    identifier = f"chr:assertion:{_slug(subject_id)}:{predicate_slug}"
    if object_id is not None:
        identifier += f":{_slug(object_id)}"
    if qualifiers:
        canonical = json.dumps(qualifiers, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        identifier += ":q" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:10]
    return identifier


def proposal_id(draft: ProposalDraft, canonical_assertion_id: str) -> str:
    """Same assertion and same evidence set always yield the same proposal ID."""
    normalized = json.dumps(
        {
            "schema": draft.schema_version,
            "assertion": canonical_assertion_id,
            "observations": sorted(draft.observation_ids),
        },
        sort_keys=True,
    )
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:12]
    return f"chr:proposal:{canonical_assertion_id.removeprefix('chr:assertion:')}:{digest}"


def _slug(local_id: str) -> str:
    return local_id.split(":", 2)[2]
