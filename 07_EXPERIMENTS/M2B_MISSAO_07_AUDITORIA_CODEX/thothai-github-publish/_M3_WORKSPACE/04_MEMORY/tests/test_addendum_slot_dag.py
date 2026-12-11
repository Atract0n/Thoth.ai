"""M1-F Addendum Structural Tests & Fixtures (INF-T01..INF-T10 structural scope,
Rollback/Reactivation Acyclicity Revalidation, and Ancestor Temporal Boundary Propagation).

NOTE: Full cognitive FDE inference execution of INF-T01..INF-T10 belongs to M2-B/M5.
These tests verify the M1-F structural gates, contracts, SQLite write-time cycle rejection
without ledger mutation, static rule bundle validation, rollback/reactivation cycle
revalidation (using legitimate REACTIVATE_JUSTIFICATION without any _test_* hooks per M1-R03),
canonical conflict IDs, and ancestor temporal boundary propagation.
"""

from __future__ import annotations

import random
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
import yaml
import pytest

from thoth_memory.attestation import (
    HmacKeyRecord,
    HmacKeyring,
    compute_canonical_write_digest,
    sign_decision_attestation,
)
from thoth_memory.owner_auth_ed25519 import (
    OwnerPublicKeyRecord,
    OwnerPublicKeyring,
    generate_ephemeral_ed25519_keypair,
    sign_owner_rollback_authorization,
)
from thoth_memory.slot_dependency_validator import (
    SlotEdge,
    collect_ancestor_temporal_boundaries,
    validate_slot_dag_acyclic,
    validate_static_rule_bundle,
)
from thoth_memory.thoth_norm_v1 import compute_canonical_conflict_id, compute_propkey_v1
from thoth_memory.write_policy import MemoryWritePolicyEngine, read_packaged_procedural_bytes
from thoth_runtime.errors import ThothError, ThothErrorCode

pytestmark = pytest.mark.m1_addendum

NOW = datetime(2026, 12, 7, 20, 0, 0, tzinfo=timezone.utc)
HEX64 = "d" * 64


def _pk(pred: str, dt: str = "BOOLEAN") -> str:
    return compute_propkey_v1(dt, "Sys-01", pred, "lab", {})


def _make_rule_bundle(rules: list[dict]) -> dict:
    return {
        "bundle_version": "positive-rules-v0.1.0-test",
        "fragment": "POSITIVE_ACYCLIC_SLOT_DAG_V01",
        "forbid_out_premises": True,
        "acyclic_slot_dag_required": True,
        "forbid_reflexive_slot_edges": True,
        "rules": rules,
    }


def _setup_engine_with_claims(
    tmp_path: Path,
    claim_specs: list[tuple[str, str, str, object, dict]],
    *,
    rules: list[dict] | None = None,
):
    k1 = HmacKeyRecord("hmac-k01", secrets.token_bytes(32), NOW - timedelta(hours=1), NOW + timedelta(hours=2), False)
    owner_priv, _ = generate_ephemeral_ed25519_keypair()
    hmac_ring = HmacKeyring([k1])
    owner_ring = OwnerPublicKeyring(
        [OwnerPublicKeyRecord("owner-k01", owner_priv.public_key(), NOW - timedelta(hours=1), NOW + timedelta(hours=2), False)]
    )
    bundle = _make_rule_bundle(rules or [])
    db_path = tmp_path / "m1f_dag.db"
    engine = MemoryWritePolicyEngine(
        db_path,
        hmac_keyring=hmac_ring,
        owner_keyring=owner_ring,
        positive_rules_bundle=bundle,
    )

    def send(op: str, payload: dict, tag: str, target_engine: MemoryWritePolicyEngine | None = None) -> dict:
        eng = target_engine or engine
        head = eng.get_head()
        digest = compute_canonical_write_digest(
            contract_version="0.7.0-draft",
            target_layer="SEMANTIC",
            operation=op,
            payload=payload,
        )
        att = sign_decision_attestation(
            key=k1, validation_decision_id=f"v-{tag}", request_id=f"r-{tag}", idempotency_key=f"i-{tag}",
            nonce=f"n-{tag}-0001", target_layer="SEMANTIC", semantic_write_permitted=True,
            observed_head_event_seq=head["head_event_seq"], observed_head_event_sha256=head["head_event_sha256"],
            canonical_payload_sha256=digest, issued_at_utc=NOW, ttl_seconds=30,
        )
        return eng.execute_semantic_write(
            request_id=f"r-{tag}", idempotency_key=f"i-{tag}", target_layer="SEMANTIC",
            operation=op, payload=payload, decision_attestation=att, now_utc=NOW,
        )

    send(
        "REGISTER_SOURCE",
        {
            "source_id": "src-1", "source_type": "SENSOR", "name": "S1", "author_or_org": "Lab",
            "uri_or_location": "local://s1", "acquired_at_utc": "2026-12-07T18:00:00.000Z",
            "license_spdx": "PROPRIETARY", "content_sha256": HEX64,
            "independence_group_id": "g1", "reliability_tier": "TIER_1_VERIFIED_PRIMARY", "status": "ACTIVE",
        },
        "src1",
    )

    for cid, pred, dt, val, cfg in claim_specs:
        pk = _pk(pred, dt)
        send(
            "APPEND_CLAIM",
            {
                "claim_id": cid, "proposition_key": pk, "subject_id": "Sys-01", "predicate_id": pred,
                "value_domain_type": dt, "domain_config": cfg, "polarity": "AFFIRM", "object_value": val,
                "scope": {"domain": "lab", "qualifiers": {}, "valid_from": "2026-12-07T18:00:00.000Z", "valid_to": "2026-12-07T20:00:00.000Z"},
                "origin_source_id": "src-1", "origin_type": "DIRECT_ASSERTION",
                "quarantine_state": "NONE", "lifecycle_status": "ACTIVE",
            },
            f"cl-{cid}",
        )
    return engine, send, owner_priv, db_path, hmac_ring, owner_ring


def _just_payload(jid: str, target_claim_id: str, target_pk: str, prem_pks: list[str]) -> dict:
    return {
        "justification_id": jid,
        "target_claim_id": target_claim_id,
        "target_proposition_key": target_pk,
        "inference_id": f"inf-{jid}",
        "in_premises": [
            {"proposition_key": pk, "target_query_spec": {"polarity": "AFFIRM"}, "required_polarity": "AFFIRM"}
            for pk in prem_pks
        ],
        "scope": {"domain": "lab", "qualifiers": {}, "valid_from": "2026-12-07T18:00:00.000Z", "valid_to": "2026-12-07T20:00:00.000Z"},
        "evidence_ids": [],
        "rule_id": f"rule-{jid}",
        "rule_version": "0.1.0",
        "intrinsic_status": "ASSERTED_ACTIVE",
    }


def _ledger_size(db_path: Path) -> tuple[int, int]:
    conn = sqlite3.connect(str(db_path))
    try:
        ev = conn.execute("SELECT COUNT(*) FROM event_log;").fetchone()[0]
        led = conn.execute("SELECT COUNT(*) FROM idempotency_ledger;").fetchone()[0]
        return ev, led
    finally:
        conn.close()


def test_inf_t01_exclusive_enum_reflexive_counterexample_rejected_without_ledger_mutation(tmp_path: Path) -> None:
    """INF-T01 (M1-F structural): vermelho -> azul on same EXCLUSIVE_ENUM slot rejected with 422, ZERO mutation."""
    cfg = {"allowed_values": ["vermelho", "azul"]}
    _, send, _, db_path, _, _ = _setup_engine_with_claims(
        tmp_path,
        [
            ("c-vermelho", "cor", "EXCLUSIVE_ENUM", "vermelho", cfg),
            ("c-azul", "cor", "EXCLUSIVE_ENUM", "azul", cfg),
        ],
    )
    pk_cor = _pk("cor", "EXCLUSIVE_ENUM")
    before = _ledger_size(db_path)

    with pytest.raises(ThothError) as exc:
        send("APPEND_JUSTIFICATION", _just_payload("j-self-cor", "c-azul", pk_cor, [pk_cor]), "j-t01")
    assert exc.value.code == ThothErrorCode.CYCLE_422
    assert exc.value.reason == "REFLEXIVE_SLOT_DEPENDENCY_FORBIDDEN"
    assert _ledger_size(db_path) == before  # ZERO ledger/event_log mutation!

    # Query-mode defense in depth -> BLOCKED_CYCLE
    with pytest.raises(ThothError) as exc_q:
        validate_slot_dag_acyclic([SlotEdge(pk_cor, pk_cor, "j-self-cor")], query_mode=True)
    assert exc_q.value.code == ThothErrorCode.CYCLE_422
    assert exc_q.value.reason == "BLOCKED_CYCLE"


def test_inf_t02_reflexive_rejection_across_boolean_freetext_and_numeric_domains() -> None:
    """INF-T02 (M1-F structural): reflexive slot edges forbidden in BOOLEAN, FREE_TEXT, NUMERIC_INTERVAL."""
    for dt, pred in (("BOOLEAN", "p_b"), ("NUMERIC_INTERVAL", "p_n")):
        pk = _pk(pred, dt)
        with pytest.raises(ThothError) as exc:
            validate_slot_dag_acyclic([SlotEdge(pk, pk, f"j-{dt}")])
        assert exc.value.code == ThothErrorCode.CYCLE_422
        assert exc.value.reason == "REFLEXIVE_SLOT_DEPENDENCY_FORBIDDEN"
    pk_ft = compute_propkey_v1("FREE_TEXT", "Sys-01", "nota", "lab", {}, canonical_text="texto a")
    with pytest.raises(ThothError) as exc_ft:
        validate_slot_dag_acyclic([SlotEdge(pk_ft, pk_ft, "j-ft")])
    assert exc_ft.value.reason == "REFLEXIVE_SLOT_DEPENDENCY_FORBIDDEN"


def test_inf_t03_and_inf_t04_direct_indirect_and_mutual_defeat_cycles_rejected_atomically(tmp_path: Path) -> None:
    """INF-T03 & INF-T04 (M1-F structural): A->B->A, p1->p2->p3->p4->p1, and mutual defeat p<->q rejected."""
    chain_rules = [
        {"rule_id": "rule-j12", "rule_version": "0.1.0", "in_premises": [{"predicate_slot": "p1", "required_polarity": "AFFIRM"}], "target_predicate_slot": "p2"},
        {"rule_id": "rule-j23", "rule_version": "0.1.0", "in_premises": [{"predicate_slot": "p2", "required_polarity": "AFFIRM"}], "target_predicate_slot": "p3"},
        {"rule_id": "rule-j34", "rule_version": "0.1.0", "in_premises": [{"predicate_slot": "p3", "required_polarity": "AFFIRM"}], "target_predicate_slot": "p4"},
    ]
    _, send, _, db_path, _, _ = _setup_engine_with_claims(
        tmp_path,
        [
            ("c-p1", "p1", "BOOLEAN", True, {}),
            ("c-p2", "p2", "BOOLEAN", True, {}),
            ("c-p3", "p3", "BOOLEAN", True, {}),
            ("c-p4", "p4", "BOOLEAN", True, {}),
        ],
        rules=chain_rules,
    )
    pk1, pk2, pk3, pk4 = _pk("p1"), _pk("p2"), _pk("p3"), _pk("p4")
    # Build valid chain p1 -> p2 -> p3 -> p4
    send("APPEND_JUSTIFICATION", _just_payload("j12", "c-p2", pk2, [pk1]), "j12")
    send("APPEND_JUSTIFICATION", _just_payload("j23", "c-p3", pk3, [pk2]), "j23")
    send("APPEND_JUSTIFICATION", _just_payload("j34", "c-p4", pk4, [pk3]), "j34")

    before = _ledger_size(db_path)
    # Direct 2-cycle p2 -> p1 (also mutual defeat INF-T04)
    with pytest.raises(ThothError) as e_2c:
        send("APPEND_JUSTIFICATION", _just_payload("j21", "c-p1", pk1, [pk2]), "j21")
    assert e_2c.value.code == ThothErrorCode.CYCLE_422
    assert e_2c.value.reason == "CYCLIC_SLOT_DEPENDENCY_FORBIDDEN"
    assert _ledger_size(db_path) == before

    # Indirect 4-cycle p4 -> p1
    with pytest.raises(ThothError) as e_4c:
        send("APPEND_JUSTIFICATION", _just_payload("j41", "c-p1", pk1, [pk4]), "j41")
    assert e_4c.value.code == ThothErrorCode.CYCLE_422
    assert e_4c.value.reason == "CYCLIC_SLOT_DEPENDENCY_FORBIDDEN"
    assert _ledger_size(db_path) == before


def test_inf_t05_t06_t07_t08_diamond_dag_ranks_permutation_invariance_and_conflict_ids() -> None:
    """INF-T05..T08 (M1-F structural): diamond DAG canonical ranks + edge permutation invariance + canonical conflict_id."""
    s, q1, q2, p, r = _pk("s"), _pk("q1"), _pk("q2"), _pk("p", "EXCLUSIVE_ENUM"), _pk("r")
    edges = [
        SlotEdge(s, q1, "j-sq1"),
        SlotEdge(s, q2, "j-sq2"),
        SlotEdge(q1, p, "j-q1p"),
        SlotEdge(q2, p, "j-q2p"),
        SlotEdge(p, r, "j-pr"),
    ]
    res0 = validate_slot_dag_acyclic(edges)
    assert res0.ranks == {s: 0, q1: 1, q2: 1, p: 2, r: 3}

    # Invariance across 25 random edge permutations
    rng = random.Random(20261207)
    for _ in range(25):
        shuffled = list(edges)
        rng.shuffle(shuffled)
        res = validate_slot_dag_acyclic(shuffled)
        assert res.canonical_order == res0.canonical_order
        assert res.ranks == res0.ranks

    # Canonical conflict ID invariance for diamond conflict on slot p
    cf_a = compute_canonical_conflict_id(p, "EXCLUSIVE_VALUE_MISMATCH", ["c-azul", "c-vermelho"], "2026-12-07T18:00:00Z", "2026-12-07T19:00:00Z")
    cf_b = compute_canonical_conflict_id(p, "EXCLUSIVE_VALUE_MISMATCH", ["c-vermelho", "c-azul"], "2026-12-07T18:00:00.000Z", "2026-12-07T19:00:00.000Z")
    assert cf_a == cf_b


def test_inf_t09_ancestor_temporal_boundary_propagation_and_orthogonal_isolation() -> None:
    """INF-T09 + ATA_M0 §5: Ancestor undercutter boundaries propagate A->B->C while orthogonal D->E stays isolated."""
    a, b, c, d, e = _pk("a"), _pk("b"), _pk("c"), _pk("d"), _pk("e")
    edges = [SlotEdge(a, b, "jab"), SlotEdge(b, c, "jbc"), SlotEdge(d, e, "jde")]
    scopes = {
        a: [
            ("2026-12-07T18:00:00.000Z", "2026-12-07T20:00:00.000Z"),
            ("2026-12-07T18:30:00.000Z", "2026-12-07T19:00:00.000Z"),
        ],
        b: [("2026-12-07T18:00:00.000Z", "2026-12-07T20:00:00.000Z")],
        c: [("2026-12-07T18:00:00.000Z", "2026-12-07T20:00:00.000Z")],
        d: [("2026-12-07T18:00:00.000Z", "2026-12-07T20:00:00.000Z")],
        e: [("2026-12-07T18:00:00.000Z", "2026-12-07T20:00:00.000Z")],
    }
    bounds_c, slices_c = collect_ancestor_temporal_boundaries(
        target_slot=c,
        query_start_utc="2026-12-07T18:00:00.000Z",
        query_end_utc="2026-12-07T20:00:00.000Z",
        slot_edges=edges,
        scopes_by_slot=scopes,
    )
    assert len(slices_c) == 3
    assert bounds_c == (
        "2026-12-07T18:00:00.000Z",
        "2026-12-07T18:30:00.000Z",
        "2026-12-07T19:00:00.000Z",
        "2026-12-07T20:00:00.000Z",
    )

    # Orthogonal subgraph D -> E must NOT split at 18:30 / 19:00!
    bounds_e, slices_e = collect_ancestor_temporal_boundaries(
        target_slot=e,
        query_start_utc="2026-12-07T18:00:00.000Z",
        query_end_utc="2026-12-07T20:00:00.000Z",
        slot_edges=edges,
        scopes_by_slot=scopes,
    )
    assert len(slices_e) == 1
    assert bounds_e == ("2026-12-07T18:00:00.000Z", "2026-12-07T20:00:00.000Z")


def test_inf_t10_static_rule_bundle_validation_and_out_premises_rejection() -> None:
    """INF-T10 (M1-F structural): shipped YAML valid; out_premises, empty premises, and cyclic schemas rejected."""
    shipped = yaml.safe_load(read_packaged_procedural_bytes("positive_rules_v0.1.yaml").decode("utf-8"))
    assert validate_static_rule_bundle(shipped).node_count == 0

    valid_bundle = {
        **shipped,
        "rules": [
            {
                "rule_id": "r1",
                "rule_version": "0.1.0",
                "in_premises": [{"predicate_slot": "temperatura", "required_polarity": "AFFIRM"}],
                "target_predicate_slot": "alerta_termico",
            }
        ],
    }
    res = validate_static_rule_bundle(valid_bundle)
    assert res.canonical_order == ("temperatura", "alerta_termico")

    # out_premises forbidden -> 400 UNSUPPORTED_RULE_FRAGMENT_IN_V01
    bad_out = {
        **shipped,
        "rules": [
            {
                "rule_id": "r-out",
                "rule_version": "0.1.0",
                "in_premises": [{"predicate_slot": "a", "required_polarity": "AFFIRM"}],
                "out_premises": [{"predicate_slot": "b"}],
                "target_predicate_slot": "c",
            }
        ],
    }
    with pytest.raises(ThothError) as e_out:
        validate_static_rule_bundle(bad_out)
    assert e_out.value.code == ThothErrorCode.SCHEMA_400
    assert e_out.value.reason == "UNSUPPORTED_RULE_FRAGMENT_IN_V01"

    # Static cyclic schema -> 422 CYCLIC_RULE_SCHEMA_FORBIDDEN
    bad_cyc = {
        **shipped,
        "rules": [
            {"rule_id": "r1", "rule_version": "0.1.0", "in_premises": [{"predicate_slot": "a", "required_polarity": "AFFIRM"}], "target_predicate_slot": "b"},
            {"rule_id": "r2", "rule_version": "0.1.0", "in_premises": [{"predicate_slot": "b", "required_polarity": "AFFIRM"}], "target_predicate_slot": "a"},
        ],
    }
    with pytest.raises(ThothError) as e_cyc:
        validate_static_rule_bundle(bad_cyc)
    assert e_cyc.value.code == ThothErrorCode.CYCLE_422
    assert e_cyc.value.reason == "CYCLIC_RULE_SCHEMA_FORBIDDEN"


def test_rollback_and_reactivation_acyclicity_revalidation(tmp_path: Path) -> None:
    """ATA_M0 §5, M1-F & M1-R03: Legitimate REACTIVATE_JUSTIFICATION and ROLLBACK_CHECKPOINT_SWITCH
    both revalidate slot DAG acyclicity before commit with ZERO _test_* hooks."""
    rules_ab = [
        {"rule_id": "rule-jab", "rule_version": "0.1.0", "in_premises": [{"predicate_slot": "a", "required_polarity": "AFFIRM"}], "target_predicate_slot": "b"},
    ]
    engine_ab, send, owner_priv, db_path, hmac_ring, owner_ring = _setup_engine_with_claims(
        tmp_path,
        [("c-a", "a", "BOOLEAN", True, {}), ("c-b", "b", "BOOLEAN", True, {})],
        rules=rules_ab,
    )
    pka, pkb = _pk("a"), _pk("b")
    rec_j = send("APPEND_JUSTIFICATION", _just_payload("jab", "c-b", pkb, [pka]), "jab")

    # Retract jab legitimately -> active edges = {}
    send("APPEND_RETRACTION", {"target_kind": "JUSTIFICATION", "target_id": "jab", "reason": "Temporarily retract a->b"}, "ret-jab")

    # Boot session with acyclic v2 rule bundle authorizing b->a and append jba (active edges = {b->a})
    engine_ba = MemoryWritePolicyEngine(
        db_path,
        hmac_keyring=hmac_ring,
        owner_keyring=owner_ring,
        positive_rules_bundle=_make_rule_bundle(
            [{"rule_id": "rule-jba", "rule_version": "0.1.0", "in_premises": [{"predicate_slot": "b", "required_polarity": "AFFIRM"}], "target_predicate_slot": "a"}]
        ),
    )
    send("APPEND_JUSTIFICATION", _just_payload("jba", "c-a", pka, [pkb]), "jba", target_engine=engine_ba)

    # Attempting legitimate REACTIVATE_JUSTIFICATION(jab) while jba is active closes cycle a->b->a -> 422 atomic abort!
    before = _ledger_size(db_path)
    head_before = engine_ab.get_head()
    with pytest.raises(ThothError) as exc:
        send("REACTIVATE_JUSTIFICATION", {"justification_id": "jab", "reason": "Attempt reactivate creating cycle"}, "reac-cyc", target_engine=engine_ab)
    assert exc.value.code == ThothErrorCode.CYCLE_422
    assert exc.value.reason == "CYCLIC_SLOT_DEPENDENCY_FORBIDDEN"
    assert _ledger_size(db_path) == before  # ZERO ledger/event_log mutation!
    assert engine_ab.get_head()["head_event_seq"] == head_before["head_event_seq"]

    # Valid rollback to acyclic checkpoint before jab succeeds cleanly and preserves history
    auth_ok = sign_owner_rollback_authorization(
        private_key=owner_priv, owner_key_id="owner-k01", target_event_seq=rec_j["event_seq"] - 1,
        allow_cross_branch_restore=False, observed_head_event_seq=head_before["head_event_seq"],
        observed_head_event_sha256=head_before["head_event_sha256"], nonce="owner-reval-ok01",
        reason="Rollback to clean acyclic checkpoint", issued_at_utc=NOW,
    )
    rec_rb = engine_ab.execute_owner_rollback(
        rollback_request={
            "operation": "ROLLBACK_CHECKPOINT_SWITCH",
            "target_event_seq": rec_j["event_seq"] - 1,
            "allow_cross_branch_restore": False,
            "owner_rollback_authorization": auth_ok,
        },
        now_utc=NOW,
    )
    assert rec_rb["status"] == "OK" and rec_rb["history_deleted"] is False
