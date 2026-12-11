"""M1-B Contract Tests: Draft 2020-12 JSON Schemas, Pydantic v2 & 0.7.1 -> 0.7.0 Compatibility."""

from __future__ import annotations

import copy
import pytest

from thoth_memory.thoth_norm_v1 import compute_propkey_v1
from thoth_runtime.errors import ThothError, ThothErrorCode
from thoth_runtime.models_pydantic import (
    EvidenceModel,
    IdentifiabilityDecisionModel,
    JustificationModel,
    PropositionSliceModel,
    QueryDecisionModel,
    RationalIntervalModel,
    RollbackRequestModel,
    ValidationDecisionResponseModel,
)
from thoth_runtime.schema_registry import ThothSchemaRegistry, negotiate_contract_version

pytestmark = pytest.mark.m1_contracts

HEX64_A = "a" * 64
HEX64_B = "b" * 64
HEX128_SIG = "c" * 128


@pytest.fixture(scope="module")
def registry() -> ThothSchemaRegistry:
    return ThothSchemaRegistry()


def _sample_pk(pred: str = "temperatura", dt: str = "NUMERIC_INTERVAL") -> str:
    return compute_propkey_v1(dt, "Reator-01", pred, "planta_piloto", {})


def _make_validation_decision_41(contract_version: str = "0.7.0-draft") -> dict:
    pk = _sample_pk()
    return {
        "envelope": {
            "contract_version": contract_version,
            "request_id": "req-7001",
            "idempotency_key": "idem-cog-7001",
            "source_component": f"thoth.cognitive@{contract_version}",
            "target_component": "thoth.orchestrator@0.7.0-draft",
            "timestamp_utc": "2026-12-07T20:15:00.000Z",
            "timeout_ms": 5000,
        },
        "status": "OK",
        "payload": {
            "validation_decision_id": "val-7001",
            "engine_version": "thoth-cognitive-positive-temporal-0.7.0-draft",
            "rule_bundle_version": "positive-rules-v0.1.0-draft",
            "decision_attestation": {
                "alg": "HMAC-SHA256",
                "key_id": "cog-mem-hmac-k01",
                "issuer": "thoth.cognitive",
                "audience": "thoth.memory.write_policy",
                "validation_decision_id": "val-7001",
                "request_id": "req-7001",
                "idempotency_key": "idem-cog-7001",
                "nonce": "nonce-test-0001",
                "issued_at_utc": "2026-12-07T20:15:00.000Z",
                "expires_at_utc": "2026-12-07T20:16:00.000Z",
                "target_layer": "SEMANTIC",
                "semantic_write_permitted": True,
                "observed_head_event_seq": 7,
                "observed_head_event_sha256": HEX64_A,
                "canonical_payload_sha256": HEX64_B,
                "attestation_mac": HEX64_A,
            },
            "query_decision": {
                "proposition_key": pk,
                "query_interval": {
                    "start_utc": "2026-12-07T18:00:00.000Z",
                    "end_utc": "2026-12-07T19:00:00.000Z",
                },
                "overall_decision_status": "TEMPORALLY_SEGMENTED",
                "overall_provenance_status": "PROVENANCE_UNIFORM",
                "slices": [
                    {
                        "segment_start_utc": "2026-12-07T18:00:00.000Z",
                        "segment_end_utc": "2026-12-07T18:30:00.000Z",
                        "raw_fde_value": "N",
                        "quarantine_state": "NONE",
                        "slot_consistency_status": "UNASSIGNED",
                        "feasible_region_exact": [
                            {"low_exact": "0/1", "low_closed": True, "high_exact": "+inf", "high_closed": False, "unit_si": "K"}
                        ],
                        "decision_status": "ABSTAINED_INSUFFICIENT_EVIDENCE",
                        "open_conflict_ids": [],
                        "provenance_tuple": {
                            "active_claim_ids": [],
                            "active_evidence_ids": [],
                            "active_justification_ids": [],
                            "active_source_ids": [],
                            "evidence_state": {},
                            "active_undercutter_ids": [],
                            "undercutter_records": [],
                            "fde_witnesses": {"positive_witness_claim_ids": [], "negative_witness_claim_ids": []},
                        },
                    },
                    {
                        "segment_start_utc": "2026-12-07T18:30:00.000Z",
                        "segment_end_utc": "2026-12-07T19:00:00.000Z",
                        "raw_fde_value": "N",
                        "quarantine_state": "UNVERIFIED_PROPOSAL",
                        "slot_consistency_status": "UNASSIGNED",
                        "feasible_region_exact": [
                            {"low_exact": "0/1", "low_closed": True, "high_exact": "+inf", "high_closed": False, "unit_si": "K"}
                        ],
                        "decision_status": "QUARANTINED_PROPOSAL",
                        "open_conflict_ids": [],
                        "provenance_tuple": {
                            "active_claim_ids": [],
                            "active_evidence_ids": [],
                            "active_justification_ids": [],
                            "active_source_ids": [],
                            "evidence_state": {},
                            "active_undercutter_ids": [],
                            "undercutter_records": [],
                            "fde_witnesses": {"positive_witness_claim_ids": [], "negative_witness_claim_ids": []},
                        },
                    },
                ],
            },
        },
        "extensions": {},
    }


def test_all_five_json_schemas_load_and_remain_draft(registry: ThothSchemaRegistry) -> None:
    assert len(registry.loaded_files) == 5
    for fname in registry.loaded_files:
        doc = registry._schemas[fname]
        assert doc["x-thoth-contract-version"] == "0.7.0-draft"


def test_rev71_example_41_validation_decision_valid(registry: ThothSchemaRegistry) -> None:
    payload = _make_validation_decision_41("0.7.0-draft")
    registry.validate("query_decision.schema.json", payload, def_name="ValidationDecisionResponse")
    model = ValidationDecisionResponseModel.model_validate(payload)
    assert model.envelope.contract_version == "0.7.0-draft"
    assert model.payload.query_decision.overall_provenance_status == "PROVENANCE_UNIFORM"


def test_rev71_example_41b_sustained_with_provenance_segmented(registry: ThothSchemaRegistry) -> None:
    pk = _sample_pk()
    payload = {
        "proposition_key": pk,
        "query_interval": {"start_utc": "2026-12-07T18:00:00.000Z", "end_utc": "2026-12-07T19:00:00.000Z"},
        "overall_decision_status": "SUSTAINED",
        "overall_provenance_status": "PROVENANCE_SEGMENTED",
        "slices": [
            {
                "segment_start_utc": "2026-12-07T18:00:00.000Z",
                "segment_end_utc": "2026-12-07T18:30:00.000Z",
                "raw_fde_value": "T",
                "quarantine_state": "NONE",
                "slot_consistency_status": "CONSISTENT_FEASIBLE_REGION",
                "feasible_region_exact": [
                    {"low_exact": "293/1", "low_closed": True, "high_exact": "295/1", "high_closed": True, "unit_si": "K"}
                ],
                "decision_status": "SUSTAINED",
                "open_conflict_ids": [],
                "provenance_tuple": {
                    "active_claim_ids": ["claim-a"],
                    "active_evidence_ids": ["ev-a"],
                    "active_justification_ids": [],
                    "active_source_ids": ["src-a"],
                    "evidence_state": {"ev-a": "EFFECTIVE_ACTIVE", "ev-b": "NOT_IN_SCOPE"},
                    "active_undercutter_ids": [],
                    "undercutter_records": [],
                    "fde_witnesses": {"positive_witness_claim_ids": ["claim-a"], "negative_witness_claim_ids": []},
                },
            },
            {
                "segment_start_utc": "2026-12-07T18:30:00.000Z",
                "segment_end_utc": "2026-12-07T19:00:00.000Z",
                "raw_fde_value": "T",
                "quarantine_state": "NONE",
                "slot_consistency_status": "CONSISTENT_FEASIBLE_REGION",
                "feasible_region_exact": [
                    {"low_exact": "293/1", "low_closed": True, "high_exact": "295/1", "high_closed": True, "unit_si": "K"}
                ],
                "decision_status": "SUSTAINED",
                "open_conflict_ids": [],
                "provenance_tuple": {
                    "active_claim_ids": ["claim-b"],
                    "active_evidence_ids": ["ev-b"],
                    "active_justification_ids": [],
                    "active_source_ids": ["src-b"],
                    "evidence_state": {"ev-a": "NOT_IN_SCOPE", "ev-b": "EFFECTIVE_ACTIVE"},
                    "active_undercutter_ids": [],
                    "undercutter_records": [],
                    "fde_witnesses": {"positive_witness_claim_ids": ["claim-b"], "negative_witness_claim_ids": []},
                },
            },
        ],
    }
    registry.validate("query_decision.schema.json", payload, def_name="QueryDecision")
    model = QueryDecisionModel.model_validate(payload)
    assert model.overall_decision_status == "SUSTAINED"
    assert model.overall_provenance_status == "PROVENANCE_SEGMENTED"


def test_rev71_example_41c_undercutter_provenance_and_boolean_domain(registry: ThothSchemaRegistry) -> None:
    pk = _sample_pk(pred="valvula_aberta", dt="BOOLEAN")
    payload = {
        "proposition_key": pk,
        "query_interval": {"start_utc": "2026-12-07T18:00:00.000Z", "end_utc": "2026-12-07T19:00:00.000Z"},
        "overall_decision_status": "TEMPORALLY_SEGMENTED",
        "overall_provenance_status": "PROVENANCE_SEGMENTED",
        "slices": [
            {
                "segment_start_utc": "2026-12-07T18:00:00.000Z",
                "segment_end_utc": "2026-12-07T18:30:00.000Z",
                "raw_fde_value": "T",
                "quarantine_state": "NONE",
                "slot_consistency_status": "CONSISTENT_UNIQUE",
                "feasible_region_exact": None,
                "decision_status": "SUSTAINED",
                "open_conflict_ids": [],
                "provenance_tuple": {
                    "active_claim_ids": ["claim-bool-1"],
                    "active_evidence_ids": ["ev-1"],
                    "active_justification_ids": [],
                    "active_source_ids": ["src-sensor-1"],
                    "evidence_state": {"ev-1": "EFFECTIVE_ACTIVE"},
                    "active_undercutter_ids": [],
                    "undercutter_records": [
                        {
                            "undercutter_id": "u-cal-1",
                            "undercutter_status": "NOT_IN_SCOPE",
                            "target_evidence_id": "ev-1",
                            "target_justification_id": None,
                            "source_id": "src-audit-cal",
                            "scope": {
                                "domain": "planta_piloto",
                                "qualifiers": {},
                                "valid_from": "2026-12-07T18:30:00.000Z",
                                "valid_to": "2026-12-07T19:00:00.000Z",
                            },
                            "quarantine_state": "NONE",
                        }
                    ],
                    "fde_witnesses": {"positive_witness_claim_ids": ["claim-bool-1"], "negative_witness_claim_ids": []},
                },
            },
            {
                "segment_start_utc": "2026-12-07T18:30:00.000Z",
                "segment_end_utc": "2026-12-07T19:00:00.000Z",
                "raw_fde_value": "N",
                "quarantine_state": "NONE",
                "slot_consistency_status": "UNASSIGNED",
                "feasible_region_exact": None,
                "decision_status": "ABSTAINED_INSUFFICIENT_EVIDENCE",
                "open_conflict_ids": [],
                "provenance_tuple": {
                    "active_claim_ids": [],
                    "active_evidence_ids": [],
                    "active_justification_ids": [],
                    "active_source_ids": [],
                    "evidence_state": {"ev-1": "EFFECTIVE_UNDERCUT"},
                    "active_undercutter_ids": ["u-cal-1"],
                    "undercutter_records": [
                        {
                            "undercutter_id": "u-cal-1",
                            "undercutter_status": "EFFECTIVE_ACTIVE_UNDERCUT",
                            "target_evidence_id": "ev-1",
                            "target_justification_id": None,
                            "source_id": "src-audit-cal",
                            "scope": {
                                "domain": "planta_piloto",
                                "qualifiers": {},
                                "valid_from": "2026-12-07T18:30:00.000Z",
                                "valid_to": "2026-12-07T19:00:00.000Z",
                            },
                            "quarantine_state": "NONE",
                        }
                    ],
                    "fde_witnesses": {"positive_witness_claim_ids": [], "negative_witness_claim_ids": []},
                },
            },
        ],
    }
    registry.validate("query_decision.schema.json", payload, def_name="QueryDecision")
    model = QueryDecisionModel.model_validate(payload)
    assert model.slices[1].provenance_tuple.active_undercutter_ids == ["u-cal-1"]

    # Negative: mixing undercutter ID into direct evidence_state must fail
    bad = copy.deepcopy(payload)
    bad["slices"][1]["provenance_tuple"]["evidence_state"]["u-cal-1"] = "EFFECTIVE_ACTIVE"
    with pytest.raises(ThothError) as exc:
        QueryDecisionModel.model_validate(bad)
    assert exc.value.reason == "UNDERCUTTER_MIXED_INTO_DIRECT_EVIDENCE"


def test_rev71_example_42_identifiability_and_incomplete_totals_guard(registry: ThothSchemaRegistry) -> None:
    payload = {
        "query_target": "x",
        "decision_status": "ABSTAINED_UNIDENTIFIABLE",
        "observation_model_ref": {
            "model_id": "obs-model-positive-int-sum",
            "model_version": "0.3.0",
            "admissibility_basis": "H_admissible = {(x,y) : 1 <= x,y <= 9}",
            "enumeration_order_spec": "lexicographic_tuple_asc(x, y)",
            "max_hypotheses": 81,
            "enumeration_complete": False,
            "evaluated_hypothesis_count": 17,
            "observed_consistent_count": 2,
            "observed_distinct_answer_count": 2,
            "total_consistent_hypothesis_count": None,
            "total_distinct_query_answer_count": None,
            "observation_set_sha256": HEX64_A,
            "observed_output": {"x_plus_y": 10},
            "divergent_witness_hypotheses": [{"x": 1, "y": 9}, {"x": 2, "y": 8}],
            "divergent_query_values": [1, 2],
            "missing_discriminating_observation": "Need independent observation.",
        },
    }
    registry.validate("query_decision.schema.json", payload, def_name="IdentifiabilityDecision")
    IdentifiabilityDecisionModel.model_validate(payload)

    # Negative: incomplete enumeration cannot report non-null totals (ACH-07)
    bad = copy.deepcopy(payload)
    bad["observation_model_ref"]["total_consistent_hypothesis_count"] = 9
    with pytest.raises(ThothError) as exc_schema:
        registry.validate("query_decision.schema.json", bad, def_name="IdentifiabilityDecision")
    assert exc_schema.value.code == ThothErrorCode.SCHEMA_400
    with pytest.raises(ThothError) as exc_pyd:
        IdentifiabilityDecisionModel.model_validate(bad)
    assert exc_pyd.value.reason == "INCOMPLETE_ENUMERATION_NON_NULL_TOTALS"


def test_rev71_example_43_rollback_request_and_mirrored_mismatch(registry: ThothSchemaRegistry) -> None:
    rb = {
        "operation": "ROLLBACK_CHECKPOINT_SWITCH",
        "target_event_seq": 4,
        "allow_cross_branch_restore": True,
        "owner_rollback_authorization": {
            "alg": "Ed25519",
            "owner_key_id": "owner-ed25519-k01",
            "operation": "ROLLBACK_CHECKPOINT_SWITCH",
            "target_event_seq": 4,
            "allow_cross_branch_restore": True,
            "observed_head_event_seq": 7,
            "observed_head_event_sha256": HEX64_A,
            "nonce": "owner-nonce-0001",
            "issued_at_utc": "2026-12-07T20:15:00.000Z",
            "expires_at_utc": "2026-12-07T20:20:00.000Z",
            "reason": "Reverter rollback 5 restaurando estado do ramo 4.",
            "signature_hex": HEX128_SIG,
        },
    }
    registry.validate("write_requests.schema.json", rb, def_name="RollbackRequest")
    RollbackRequestModel.model_validate(rb)

    # Mirrored mismatch -> AUTH-401 UNSIGNED_FIELD_MISMATCH
    bad_mirror = copy.deepcopy(rb)
    bad_mirror["allow_cross_branch_restore"] = False
    with pytest.raises(ThothError) as exc:
        RollbackRequestModel.model_validate(bad_mirror)
    assert exc.value.code == ThothErrorCode.AUTH_401
    assert exc.value.reason == "UNSIGNED_FIELD_MISMATCH"

    # No-op target == observed_head -> SCHEMA-400 INVALID_ROLLBACK_TARGET
    bad_noop = copy.deepcopy(rb)
    bad_noop["target_event_seq"] = 7
    bad_noop["owner_rollback_authorization"]["target_event_seq"] = 7
    with pytest.raises(ThothError) as exc2:
        RollbackRequestModel.model_validate(bad_noop)
    assert exc2.value.code == ThothErrorCode.SCHEMA_400
    assert exc2.value.reason == "INVALID_ROLLBACK_TARGET"


def test_evidence_undercuts_claim_id_null_and_xor_targets(registry: ThothSchemaRegistry) -> None:
    base_ev = {
        "evidence_id": "u-1",
        "source_id": "src-audit",
        "stance": "UNDERCUTS",
        "claim_id": None,
        "target_evidence_id": "ev-1",
        "target_justification_id": None,
        "evidence_kind": "AUDIT",
        "strength_class": "HIGH",
        "scope": {
            "domain": "planta_piloto",
            "qualifiers": {},
            "valid_from": "2026-12-07T18:30:00.000Z",
            "valid_to": "2026-12-07T19:00:00.000Z",
        },
        "method": "CALIBRATION",
        "excerpt_or_payload_hash": HEX64_A,
        "rationale": "Sensor drifted.",
        "quarantine_state": "NONE",
        "intrinsic_status": "ASSERTED_ACTIVE",
        "created_at_utc": "2026-12-07T18:31:00.000Z",
    }
    registry.validate("entities.schema.json", base_ev, def_name="Evidence")
    EvidenceModel.model_validate(base_ev)

    # UNDERCUTS with non-null claim_id rejected in BOTH JSON Schema and Pydantic
    bad_claim = {**base_ev, "claim_id": "c-1"}
    with pytest.raises(ThothError):
        registry.validate("entities.schema.json", bad_claim, def_name="Evidence")
    with pytest.raises(ThothError) as exc:
        EvidenceModel.model_validate(bad_claim)
    assert exc.value.reason == "UNDERCUT_MUST_HAVE_NULL_CLAIM_ID"

    # Self-undercut rejected
    bad_self = {**base_ev, "target_evidence_id": "u-1"}
    with pytest.raises(ThothError) as exc_self:
        EvidenceModel.model_validate(bad_self)
    assert exc_self.value.reason == "SELF_UNDERCUT_FORBIDDEN"


def test_rational_interval_semantic_checks_and_degenerate_point() -> None:
    # Degenerate closed point [15/1, 15/1] is ALLOWED (REV7.1-N4)
    pt = RationalIntervalModel(low_exact="15/1", low_closed=True, high_exact="15/1", high_closed=True)
    assert pt.low_exact == "15/1"

    # Non-reduced "2/4" passes basic digit pattern but MUST be rejected semantically!
    with pytest.raises(ThothError) as exc:
        RationalIntervalModel(low_exact="2/4", low_closed=True, high_exact="1/1", high_closed=True)
    assert exc.value.reason == "NON_CANONICAL_RATIONAL"

    # Open point (15/1, 15/1) is empty -> rejected
    with pytest.raises(ThothError) as exc2:
        RationalIntervalModel(low_exact="15/1", low_closed=False, high_exact="15/1", high_closed=True)
    assert exc2.value.reason == "EMPTY_NUMERIC_INTERVAL"

    # Closed -inf rejected
    with pytest.raises(ThothError) as exc3:
        RationalIntervalModel(low_exact="-inf", low_closed=True, high_exact="0/1", high_closed=True)
    assert exc3.value.reason == "INVALID_INFINITE_BOUND_CLOSURE"


def test_decision_table_44_semantic_enforcement_for_domain_exhaustion() -> None:
    bad_slice = {
        "segment_start_utc": "2026-12-07T18:00:00.000Z",
        "segment_end_utc": "2026-12-07T19:00:00.000Z",
        "raw_fde_value": "F",
        "quarantine_state": "NONE",
        "slot_consistency_status": "DOMAIN_EXHAUSTED_BY_NEGATIONS",
        "feasible_region_exact": None,
        "decision_status": "CONTESTED",  # WRONG! Must be ABSTAINED_UNRESOLVED_CONFLICT per §4.4 Order 1!
        "open_conflict_ids": [],
        "provenance_tuple": {
            "active_claim_ids": [],
            "active_evidence_ids": [],
            "active_justification_ids": [],
            "active_source_ids": [],
            "evidence_state": {},
            "active_undercutter_ids": [],
            "undercutter_records": [],
            "fde_witnesses": {"positive_witness_claim_ids": [], "negative_witness_claim_ids": []},
        },
    }
    with pytest.raises(ThothError) as exc:
        PropositionSliceModel.model_validate(bad_slice)
    assert exc.value.reason == "DECISION_STATUS_TABLE_VIOLATION"


def test_reflexive_justification_rejected_in_pydantic_contract() -> None:
    pk = _sample_pk(pred="cor", dt="EXCLUSIVE_ENUM")
    with pytest.raises(ThothError) as exc:
        JustificationModel(
            justification_id="j-reflexive",
            target_claim_id="c-azul",
            target_proposition_key=pk,
            inference_id="inf-1",
            in_premises=[{"proposition_key": pk, "target_query_spec": {"value": "vermelho"}, "required_polarity": "AFFIRM"}],
            scope={
                "domain": "planta_piloto",
                "qualifiers": {},
                "valid_from": "2026-12-07T18:00:00.000Z",
                "valid_to": "2026-12-07T19:00:00.000Z",
            },
            evidence_ids=[],
            rule_id="r-self",
            rule_version="0.1.0",
            intrinsic_status="ASSERTED_ACTIVE",
        )
    assert exc.value.code == ThothErrorCode.CYCLE_422
    assert exc.value.reason == "REFLEXIVE_SLOT_DEPENDENCY_FORBIDDEN"


def test_producer_071_to_consumer_070_compatibility_and_incompatible_rejection(registry: ThothSchemaRegistry) -> None:
    # EXP-I3 (M1 contract scope): producer 0.7.1 with additive fields inside `extensions` -> accepted by 0.7.0 consumer!
    res = negotiate_contract_version("0.7.1", "0.7.0-draft")
    assert res["compatible"] is True
    assert res["mode"] == "FORWARD_COMPATIBLE_EXTENSIONS"

    payload_071 = _make_validation_decision_41("0.7.1")
    payload_071["extensions"] = {"trace_hint_v071": {"distinct_independence_group_count": 2}}
    registry.validate("query_decision.schema.json", payload_071, def_name="ValidationDecisionResponse")
    model = ValidationDecisionResponseModel.model_validate(payload_071)
    assert model.extensions["trace_hint_v071"]["distinct_independence_group_count"] == 2

    # Unknown top-level field outside `extensions` MUST be rejected!
    bad_top_level = copy.deepcopy(payload_071)
    bad_top_level["unexpected_top_field"] = 123
    with pytest.raises(ThothError) as exc_top:
        registry.validate("query_decision.schema.json", bad_top_level, def_name="ValidationDecisionResponse")
    assert exc_top.value.code == ThothErrorCode.SCHEMA_400

    # Incompatible contract versions (0.6.0, 0.8.0, 1.0.0) MUST be rejected with THOTH-ERR-VERSION-400!
    for bad_ver in ("0.6.0", "0.6.0-draft", "0.8.0", "1.0.0", "not-a-version"):
        with pytest.raises(ThothError) as exc_v:
            negotiate_contract_version(bad_ver, "0.7.0-draft")
        assert exc_v.value.code == ThothErrorCode.VERSION_400
