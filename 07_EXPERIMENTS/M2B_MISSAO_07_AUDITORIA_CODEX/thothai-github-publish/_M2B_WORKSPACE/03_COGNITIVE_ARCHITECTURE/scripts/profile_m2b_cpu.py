"""Reproducible Pure-CPU Profiling & Independent Brute-Force Oracle Runner for THOTH.ai M2-B (0.7.0.dev7).

Private & Proprietary (D-019).
Executes 100% on local CPU (ZERO PyTorch, ZERO GPU, ZERO Colab credits).
Measures all 8 mandatory Mission 05 §7 metrics and emits:
  - oracle_results_m2b.json
  - cpu_profiling_metrics_m2b.json
"""

from __future__ import annotations

import argparse
import ctypes
import json
import math
import os
import platform
import random
import statistics
import sys
import tempfile
import time
import tracemalloc
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from pathlib import Path
from typing import Any

# Allow running both from workspace checkout and installed wheel
_SCRIPT_DIR = Path(__file__).resolve().parent
_TESTS_DIR = _SCRIPT_DIR.parent / "tests"
if _TESTS_DIR.exists() and str(_TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(_TESTS_DIR))

from thoth_cognitive import CONTRACT_VERSION, __version__
from thoth_cognitive.engine import ThothCognitiveEngine
from thoth_cognitive.entities import (
    ClaimRecord,
    CognitiveGraphSnapshot,
    EvidenceRecord,
    JustificationRecord,
    OperationTelemetry,
    PremiseSpec,
    PropositionRecord,
    QueryTargetSpec,
    SnapshotHead,
    SourceRecord,
)
from thoth_cognitive.identifiability import FiniteObservationModel
from thoth_cognitive.positive_graph import collect_structural_ancestor_subgraph, evaluate_slice_on_dag
from thoth_cognitive.propkey_v1 import make_propkey_v1
from thoth_cognitive.rational_intervals import RationalIntervalExact
from thoth_cognitive.scope import QueryIntervalRecord, ScopeRecord
from thoth_cognitive.temporal_slicer import _collect_scopes_by_slot, coalesce_adjacent_slices
from thoth_cognitive.witness_fde_1d import (
    ClaimInterval,
    canonical_neg_aff_witness,
    canonical_pos_witness_nlogn,
    greedy_neg_cover_mlogm,
)
from thoth_memory.attestation import HmacKeyRecord, HmacKeyring, compute_canonical_write_digest, sign_decision_attestation
from thoth_memory.owner_auth_ed25519 import OwnerPublicKeyRecord, OwnerPublicKeyring, generate_ephemeral_ed25519_keypair
from thoth_memory.rfc8785_jcs import sha256_jcs
from thoth_memory.slot_dependency_validator import collect_ancestor_temporal_boundaries
from thoth_memory.thoth_norm_v1 import format_utc_rfc3339
from thoth_memory.write_policy import MemoryWritePolicyEngine
from thoth_runtime.models_pydantic import (
    ClaimLifecycleStatus,
    ClaimPolarity,
    EvidenceStance,
    IntrinsicEvidenceStatus,
    IntrinsicJustificationStatus,
    QuarantineState,
    ReliabilityTier,
    SourceStatus,
    ValueDomainType,
)

from oracles.brute_force_1d import oracle_brute_neg_cover_1d, oracle_brute_subsets_1d
from oracles.brute_force_dag import oracle_brute_fixed_point_dag, oracle_brute_temporal_ref


NOW = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
T0 = "2026-01-01T18:00:00.000Z"
T_END = "2026-01-01T20:00:00.000Z"
BASE_DT = datetime(2026, 1, 1, 18, 0, 0, tzinfo=timezone.utc)


def _get_rss_bytes() -> int | None:
    """Measure process RSS in bytes without requiring external dependencies."""
    if sys.platform == "win32":
        try:
            class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
                _fields_ = [
                    ("cb", ctypes.c_ulong),
                    ("PageFaultCount", ctypes.c_ulong),
                    ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t),
                ]
            counters = PROCESS_MEMORY_COUNTERS()
            counters.cb = ctypes.sizeof(counters)
            handle = ctypes.windll.kernel32.GetCurrentProcess()
            if ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
                return int(counters.WorkingSetSize)
        except Exception:
            return None
    else:
        try:
            with open("/proc/self/statm", "r", encoding="utf-8") as fh:
                rss_pages = int(fh.read().split()[1])
                return rss_pages * os.sysconf("SC_PAGE_SIZE")
        except Exception:
            return None
    return None


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    k = (len(s) - 1) * pct / 100.0
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return s[int(k)]
    return s[f] + (s[c] - s[f]) * (k - f)


def _make_src(sid: str) -> SourceRecord:
    return SourceRecord(
        source_id=sid, source_type="primary", name=sid, author_or_org="THOTH",
        uri_or_location=f"local://{sid}", acquired_at_utc=T0, license_spdx="PROPRIETARY",
        content_sha256="a" * 64, independence_group_id=f"ig-{sid}",
        reliability_tier=ReliabilityTier.TIER_1_VERIFIED_PRIMARY, status=SourceStatus.ACTIVE,
    )


def _make_prop(subj: str, pred: str, dt: ValueDomainType = ValueDomainType.BOOLEAN, cfg: dict[str, Any] | None = None) -> PropositionRecord:
    pk = make_propkey_v1(domain_type=dt, subject_id=subj, predicate_id=pred, domain="ops", qualifiers={})
    return PropositionRecord(proposition_key=pk, subject_id=subj, predicate_id=pred, value_domain_type=dt, domain="ops", qualifiers=(), domain_config=cfg or {})


def _make_claim(cid: str, prop: PropositionRecord, *, pol: ClaimPolarity = ClaimPolarity.AFFIRM, val: Any = True, scope: ScopeRecord | None = None) -> ClaimRecord:
    return ClaimRecord(
        claim_id=cid, proposition_key=prop.proposition_key, polarity=pol, object_value=val,
        scope=scope or ScopeRecord.from_raw(domain="ops", qualifiers={}, valid_from=T0, valid_to=T_END),
        origin_source_id="s1", origin_type="sensor", quarantine_state=QuarantineState.NONE, lifecycle_status=ClaimLifecycleStatus.ACTIVE, event_seq_created=1,
    )


def _make_ev(eid: str, src_id: str = "s1", *, stance: EvidenceStance = EvidenceStance.SUPPORTS, claim_id: str | None = None, target_ev: str | None = None, target_just: str | None = None, scope: ScopeRecord | None = None) -> EvidenceRecord:
    return EvidenceRecord(
        evidence_id=eid, source_id=src_id, stance=stance, claim_id=claim_id, target_evidence_id=target_ev, target_justification_id=target_just,
        evidence_kind="telemetry", strength_class="HIGH",
        scope=scope or ScopeRecord.from_raw(domain="ops", qualifiers={}, valid_from=T0, valid_to=T_END),
        method="direct", excerpt_or_payload_hash="b" * 64, rationale="prof",
        quarantine_state=QuarantineState.NONE, intrinsic_status=IntrinsicEvidenceStatus.ASSERTED_ACTIVE, created_at_utc=T0, event_seq_created=1,
    )


def _make_just(jid: str, tc: ClaimRecord, prems: list[PremiseSpec]) -> JustificationRecord:
    return JustificationRecord(
        justification_id=jid, target_claim_id=tc.claim_id, target_proposition_key=tc.proposition_key,
        inference_id=f"inf-{jid}", in_premises=tuple(prems),
        scope=ScopeRecord.from_raw(domain="ops", qualifiers={}, valid_from=T0, valid_to=T_END),
        evidence_ids=(), rule_id="r-prof", rule_version="1.0.0",
        intrinsic_status=IntrinsicJustificationStatus.ASSERTED_ACTIVE, event_seq_created=1,
    )


def _rand_iv(rng: random.Random, *, allow_inf: bool = False) -> RationalIntervalExact:
    vals = [Fraction(k, 2) for k in range(-6, 15)]
    if allow_inf and rng.random() < 0.08:
        lo: Fraction | None = None; lc = False
    else:
        lo = rng.choice(vals); lc = rng.choice([True, False])
    if allow_inf and rng.random() < 0.08:
        hi: Fraction | None = None; hc = False
    else:
        hi = rng.choice([v for v in vals if lo is None or v >= lo])
        lc, hc = (True, True) if (lo is not None and hi == lo) else (lc, rng.choice([True, False]))
    return RationalIntervalExact(lo, lc, hi, hc, "u")


def run_brute_force_oracles() -> dict[str, Any]:
    """Run all 4 independent brute-force oracles and verify 0 divergences."""
    results: dict[str, Any] = {
        "engine_version": __version__,
        "contract_version": CONTRACT_VERSION,
        "torch_imported": "torch" in sys.modules,
        "oracles": {},
    }

    # 1. oracle_brute_subsets_1d: 5,000 trials (n in 0..7)
    t0 = time.perf_counter()
    rng1 = random.Random(20260707)
    div1 = 0
    for _ in range(5000):
        n = rng1.randint(0, 7)
        a_set = [ClaimInterval(f"c{i}", _rand_iv(rng1, allow_inf=True)) for i in range(n)]
        k_iv = _rand_iv(rng1, allow_inf=False)
        e_pos, w_pos = canonical_pos_witness_nlogn(a_set, k_iv)
        w_neg_aff = canonical_neg_aff_witness(a_set, k_iv)
        bf_pos, bf_neg_aff, bf_w_pos = oracle_brute_subsets_1d(a_set, k_iv)
        if (e_pos != bf_pos) or (w_pos != bf_w_pos) or (bool(w_neg_aff) != bf_neg_aff):
            div1 += 1
    results["oracles"]["oracle_brute_subsets_1d"] = {
        "seed": 20260707,
        "trials": 5000,
        "cardinality_range": "n in 0..7",
        "divergences": div1,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "status": "PASS" if div1 == 0 else "FAIL",
    }

    # 2. oracle_brute_neg_cover_1d: 3,000 trials (m in 0..6)
    t0 = time.perf_counter()
    rng2 = random.Random(20260708)
    div2 = 0
    for _ in range(3000):
        m = rng2.randint(0, 6)
        n_set = [ClaimInterval(f"n{i}", _rand_iv(rng2, allow_inf=True)) for i in range(m)]
        k_iv = _rand_iv(rng2, allow_inf=False)
        cov, w_neg = greedy_neg_cover_mlogm(n_set, k_iv)
        bf_cov, bf_card = oracle_brute_neg_cover_1d(n_set, k_iv)
        if cov != bf_cov or (bf_cov and len(w_neg) != bf_card) or (not bf_cov and w_neg != ()):
            div2 += 1
    results["oracles"]["oracle_brute_neg_cover_1d"] = {
        "seed": 20260708,
        "trials": 3000,
        "cardinality_range": "m in 0..6",
        "divergences": div2,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "status": "PASS" if div2 == 0 else "FAIL",
    }

    # 3. oracle_brute_fixed_point_dag: 500 random multi-domain DAGs (card(J) <= 7)
    t0 = time.perf_counter()
    rng3 = random.Random(20260909)
    div3 = 0
    non_unique_fp = 0
    sl_iv = QueryIntervalRecord.from_utc(T0, T_END)
    u_cfg = {"u_pred": {"low_exact": "0/1", "low_closed": True, "high_exact": "100/1", "high_closed": True, "unit_si": "K"}}
    for t in range(500):
        p0 = _make_prop(f"D{t}", "p0", ValueDomainType.BOOLEAN)
        p1 = _make_prop(f"D{t}", "p1", ValueDomainType.EXCLUSIVE_ENUM, {"allowed_values": ["a", "b"]})
        p2 = _make_prop(f"D{t}", "p2", ValueDomainType.NUMERIC_INTERVAL, u_cfg)
        p3 = _make_prop(f"D{t}", "p3", ValueDomainType.BOOLEAN)
        p4 = _make_prop(f"D{t}", "p4", ValueDomainType.BOOLEAN)
        c0a, c0n = _make_claim("c0a", p0), _make_claim("c0n", p0, pol=ClaimPolarity.NEGATE)
        c1a, c1b = _make_claim("c1a", p1, val="a"), _make_claim("c1b", p1, pol=ClaimPolarity.NEGATE, val="b")
        c2a = _make_claim("c2a", p2, val={"low_exact": "10/1", "low_closed": True, "high_exact": "20/1", "high_closed": True, "unit_si": "K"})
        c2b = _make_claim("c2b", p2, val={"low_exact": "30/1", "low_closed": True, "high_exact": "40/1", "high_closed": True, "unit_si": "K"})
        c3a, c3n, c4a = _make_claim("c3a", p3), _make_claim("c3n", p3, pol=ClaimPolarity.NEGATE), _make_claim("c4a", p4)
        evs = [_make_ev(f"ev_{i}", claim_id=c.claim_id) for i, c in enumerate((c0a, c0n, c1b, c2a)) if rng3.random() < 0.45]
        cand_j = [
            _make_just("j1", c1a, [PremiseSpec(p0.proposition_key, {}, rng3.choice([ClaimPolarity.AFFIRM, ClaimPolarity.NEGATE]))]),
            _make_just("j2", c2b, [PremiseSpec(p1.proposition_key, {"value": "a"}, rng3.choice([ClaimPolarity.AFFIRM, ClaimPolarity.NEGATE]))]),
            _make_just("j3", c3a, [PremiseSpec(p2.proposition_key, {"interval": {"low_exact": "0/1", "low_closed": True, "high_exact": "25/1", "high_closed": True, "unit_si": "K"}}, ClaimPolarity.AFFIRM)]),
            _make_just("j4", c3n, [PremiseSpec(p0.proposition_key, {}, ClaimPolarity.NEGATE)]),
            _make_just("j5", c4a, [PremiseSpec(p3.proposition_key, {}, rng3.choice([ClaimPolarity.AFFIRM, ClaimPolarity.NEGATE]))]),
            _make_just("j6", c4a, [PremiseSpec(p1.proposition_key, {"value": "b"}, ClaimPolarity.NEGATE)]),
            _make_just("j7", c3a, [PremiseSpec(p2.proposition_key, {"interval": {"low_exact": "50/1", "low_closed": True, "high_exact": "60/1", "high_closed": True, "unit_si": "K"}}, ClaimPolarity.NEGATE)]),
        ]
        justs = rng3.sample(cand_j, rng3.randint(1, len(cand_j)))
        if evs and rng3.random() < 0.3:
            evs.append(_make_ev("u_ev", "s2", stance=EvidenceStance.UNDERCUTS, target_ev=evs[0].evidence_id))
        if justs and rng3.random() < 0.25:
            evs.append(_make_ev("u_j", "s2", stance=EvidenceStance.UNDERCUTS, target_just=justs[0].justification_id))
        snap = CognitiveGraphSnapshot.build(
            head=SnapshotHead(1, "0" * 64, 1, T0), sources=[_make_src("s1"), _make_src("s2")],
            propositions=[p0, p1, p2, p3, p4], claims=[c0a, c0n, c1a, c1b, c2a, c2b, c3a, c3n, c4a],
            evidences=evs, justifications=justs, conflicts=[],
        )
        fps, info = oracle_brute_fixed_point_dag(snapshot=snap, target_slot=p4.proposition_key, slice_interval=sl_iv, query_interval=sl_iv)
        if info["fixed_point_count"] != 1:
            non_unique_fp += 1
            div3 += 1
            continue
        agg = evaluate_slice_on_dag(snapshot=snap, target_slot=p4.proposition_key, target_query=QueryTargetSpec.for_boolean(), slice_interval=sl_iv, query_interval=sl_iv)
        p4_jids = {j.justification_id for j in justs if j.target_proposition_key == p4.proposition_key}
        if (set(agg.model.provenance_tuple.active_justification_ids) & p4_jids) != (set(fps[0]) & p4_jids):
            div3 += 1
    results["oracles"]["oracle_brute_fixed_point_dag"] = {
        "seed": 20260909,
        "trials": 500,
        "cardinality_range": "card(J) in 1..7 (multi-domain + AFFIRM/NEGATE + UNDERCUTS)",
        "non_unique_fixed_points": non_unique_fp,
        "divergences": div3,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "status": "PASS" if div3 == 0 else "FAIL",
    }

    # 4. oracle_brute_temporal_ref: 200 multi-interval temporal queries
    t0 = time.perf_counter()
    rng4 = random.Random(20261010)
    div4 = 0
    for t in range(200):
        pa, pb, pc = _make_prop(f"Tmp{t}", "a"), _make_prop(f"Tmp{t}", "b"), _make_prop(f"Tmp{t}", "c")
        ca_p, ca_n, cb, cc = _make_claim("ca_p", pa), _make_claim("ca_n", pa, pol=ClaimPolarity.NEGATE), _make_claim("cb", pb), _make_claim("cc", pc)
        evs = []
        for i in range(rng4.randint(1, 10)):
            m1 = rng4.randint(0, 100)
            m2 = rng4.randint(m1 + 5, 120)
            sc = ScopeRecord.from_raw(domain="ops", qualifiers={}, valid_from=format_utc_rfc3339(BASE_DT + timedelta(minutes=m1)), valid_to=format_utc_rfc3339(BASE_DT + timedelta(minutes=m2)))
            if i % 3 == 2 and evs and evs[0].stance != EvidenceStance.UNDERCUTS:
                evs.append(_make_ev(f"u_{i}", "s2", stance=EvidenceStance.UNDERCUTS, target_ev=evs[0].evidence_id, scope=sc))
            else:
                evs.append(_make_ev(f"e_{i}", "s1" if i % 2 == 0 else "s2", claim_id=rng4.choice(["ca_p", "ca_n"]), scope=sc))
        justs = [_make_just("j_ab", cb, [PremiseSpec(pa.proposition_key, {}, ClaimPolarity.AFFIRM)]), _make_just("j_bc", cc, [PremiseSpec(pb.proposition_key, {}, ClaimPolarity.AFFIRM)])]
        snap = CognitiveGraphSnapshot.build(
            head=SnapshotHead(1, "0" * 64, 1, T0), sources=[_make_src("s1"), _make_src("s2")],
            propositions=[pa, pb, pc], claims=[ca_p, ca_n, cb, cc], evidences=evs, justifications=justs, conflicts=[],
        )
        rel, edges, order = collect_structural_ancestor_subgraph(snapshot=snap, target_slot=pc.proposition_key)
        scopes = _collect_scopes_by_slot(snap, rel)
        _, raw_slices = collect_ancestor_temporal_boundaries(target_slot=pc.proposition_key, query_start_utc=T0, query_end_utc=T_END, slot_edges=edges, scopes_by_slot=scopes)
        elems = [evaluate_slice_on_dag(snapshot=snap, target_slot=pc.proposition_key, target_query=QueryTargetSpec.for_boolean(), slice_interval=QueryIntervalRecord.from_utc(a, b), query_interval=sl_iv, canonical_order=order) for a, b in raw_slices]
        coals = coalesce_adjacent_slices(elems)
        if not oracle_brute_temporal_ref(elems, coals):
            div4 += 1
    results["oracles"]["oracle_brute_temporal_ref"] = {
        "seed": 20261010,
        "trials": 200,
        "interval_range": "1..10 temporal evidences/undercuts per DAG query",
        "divergences": div4,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "status": "PASS" if div4 == 0 else "FAIL",
    }

    results["total_oracle_trials"] = 5000 + 3000 + 500 + 200
    results["total_divergences"] = div1 + div2 + div3 + div4
    results["overall_status"] = "PASS" if results["total_divergences"] == 0 else "FAIL"
    return results


def _generate_intervals_for_scaling(rng: random.Random, count: int, bit_len: int) -> tuple[list[ClaimInterval], RationalIntervalExact]:
    """Generate `count` intervals with denominator/numerator bit-length ~ `bit_len`."""
    # Use prime-ish odd denominators of target bit-length so Fraction reduction preserves bit_len!
    base_den = (1 << max(bit_len - 1, 1)) | 1
    out: list[ClaimInterval] = []
    for i in range(count):
        # Mix intervals inside, left-straddling, right-straddling, and disjoint
        kind = i % 4
        den = base_den + (2 * (i % 97))
        if kind == 0:
            lo_num = rng.randint(1, den // 2) * 10
            hi_num = lo_num + rng.randint(1, den // 2) * 30
        elif kind == 1:
            lo_num = rng.randint(1, den // 2) * 20
            hi_num = lo_num + rng.randint(1, den) * 15
        elif kind == 2:
            lo_num = rng.randint(1, den // 4) * 5
            hi_num = lo_num + rng.randint(1, den) * 25
        else:
            lo_num = rng.randint(1, den) * 5
            hi_num = lo_num + rng.randint(1, den) * 10
        lo = Fraction(lo_num, den)
        hi = Fraction(hi_num, den)
        out.append(ClaimInterval(f"c{i:06d}", RationalIntervalExact(lo, True, hi, True, "u")))
    k_den = base_den + 199
    k_iv = RationalIntervalExact(Fraction(10 * k_den, k_den), True, Fraction(25 * k_den, k_den), True, "u")
    return out, k_iv


def run_cpu_profiling(oracle_summary: dict[str, Any]) -> dict[str, Any]:
    """Collect all 8 Mission 05 §7 CPU profiling metrics honestly and deterministically."""
    eng = ThothCognitiveEngine()
    metrics: dict[str, Any] = {
        "engine_version": __version__,
        "contract_version": CONTRACT_VERSION,
        "scope_note": "Pure symbolic M2-B CPU profiling only (zero PyTorch, zero GPU, zero Colab credits). Strictly separated from future M5 neural-cognitive evaluation.",
        "environment": {
            "platform": platform.platform(),
            "python_version": sys.version.split()[0],
            "processor": platform.processor(),
            "cpu_count": os.cpu_count(),
            "torch_loaded": "torch" in sys.modules,
            "rss_start_mib": round((_get_rss_bytes() or 0) / (1024 * 1024), 3),
        },
        "metric_1_and_2_inference_latency_and_ram": {},
        "metric_3_and_4_scaling_by_intervals_n_m": [],
        "metric_5_scaling_by_rational_bit_length_B": [],
        "metric_6_sqlite_retrieval_vs_in_memory_and_selective_subgraph": [],
        "metric_7_diamond_memoization_on_vs_off": [],
        "metric_8_brute_force_oracle_concordance": {
            "total_trials": oracle_summary["total_oracle_trials"],
            "total_divergences": oracle_summary["total_divergences"],
            "per_oracle": {k: {"trials": v["trials"], "divergences": v["divergences"], "elapsed_ms": v["elapsed_ms"]} for k, v in oracle_summary["oracles"].items()},
        },
    }

    # --- Metrics 1 & 2: Inference wall time (p50, p95, mean) & peak tracemalloc RAM across 4 workloads ---
    workloads: dict[str, Any] = {}

    # Workload A: Single BOOLEAN slot evaluation (200 iterations)
    p_s = _make_prop("Prof", "single")
    sn_s = CognitiveGraphSnapshot.build(head=SnapshotHead(1, "0" * 64, 1, T0), sources=[_make_src("s1")], propositions=[p_s], claims=[_make_claim("c1", p_s)], evidences=[_make_ev("e1", claim_id="c1")], justifications=[])
    workloads["single_boolean_slot"] = lambda: eng.evaluate_query(snapshot=sn_s, proposition_key=p_s.proposition_key, query_start_utc=T0, query_end_utc=T_END, query_target=QueryTargetSpec.for_boolean())

    # Workload B: Depth-5 positive provenance chain (200 iterations)
    ch_p = [_make_prop("Ch", f"p{i}") for i in range(6)]
    ch_c = [_make_claim(f"c{i}", ch_p[i]) for i in range(6)]
    ch_j = [_make_just(f"j{i}", ch_c[i], [PremiseSpec(ch_p[i - 1].proposition_key, {}, ClaimPolarity.AFFIRM)]) for i in range(1, 6)]
    sn_ch = CognitiveGraphSnapshot.build(head=SnapshotHead(1, "0" * 64, 1, T0), sources=[_make_src("s1")], propositions=ch_p, claims=ch_c, evidences=[_make_ev("e0", claim_id="c0")], justifications=ch_j)
    workloads["depth5_chain_dag"] = lambda: eng.evaluate_query(snapshot=sn_ch, proposition_key=ch_p[-1].proposition_key, query_start_utc=T0, query_end_utc=T_END, query_target=QueryTargetSpec.for_boolean())

    # Workload C: Multi-slice temporal query (12 temporal boundaries + undercutters)
    p_t = _make_prop("Tmp", "sensor")
    c_t = _make_claim("ct", p_t)
    t_evs = [_make_ev("et0", claim_id="ct")] + [
        _make_ev(f"ut{i}", "s2", stance=EvidenceStance.UNDERCUTS, target_ev="et0", scope=ScopeRecord.from_raw(domain="ops", qualifiers={}, valid_from=format_utc_rfc3339(BASE_DT + timedelta(minutes=i * 10)), valid_to=format_utc_rfc3339(BASE_DT + timedelta(minutes=i * 10 + 5))))
        for i in range(10)
    ]
    sn_t = CognitiveGraphSnapshot.build(head=SnapshotHead(1, "0" * 64, 1, T0), sources=[_make_src("s1"), _make_src("s2")], propositions=[p_t], claims=[c_t], evidences=t_evs, justifications=[])
    workloads["temporal_20_slices_undercuts"] = lambda: eng.evaluate_query(snapshot=sn_t, proposition_key=p_t.proposition_key, query_start_utc=T0, query_end_utc=T_END, query_target=QueryTargetSpec.for_boolean())

    # Workload D: Finite identifiability (Model 1, 81 hypotheses)
    hyps = [{"x": x, "y": y} for x in range(1, 10) for y in range(1, 10)]
    m_id = FiniteObservationModel("sum-grid-v1", "1.0.0", "grid_1_9", "lexicographic_tuple_asc", "2*(x+y)", hyps, lambda h: {"sum": h["x"] + h["y"]}, lambda h: 2 * (h["x"] + h["y"]))
    workloads["finite_identifiability_81_hyps"] = lambda: eng.evaluate_identifiability(model=m_id, observed_output={"sum": 10}, max_hypotheses=100)

    for name, fn in workloads.items():
        # Warm-up
        fn()
        times_ms: list[float] = []
        tracemalloc.start()
        for _ in range(100):
            ts = time.perf_counter()
            fn()
            times_ms.append((time.perf_counter() - ts) * 1000.0)
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        metrics["metric_1_and_2_inference_latency_and_ram"][name] = {
            "iterations": 100,
            "mean_ms": round(statistics.mean(times_ms), 4),
            "p50_ms": round(_percentile(times_ms, 50), 4),
            "p95_ms": round(_percentile(times_ms, 95), 4),
            "max_ms": round(max(times_ms), 4),
            "peak_tracemalloc_kib": round(peak_bytes / 1024.0, 2),
        }

    # --- Metrics 3 & 4: Scaling with number of intervals n, m in {10, 100, 1000, 5000, 10000} (B=16 bits) ---
    print("[PROFILE] Metrics 3 & 4 scaling n,m in {10,100,1000,5000,10000}...", flush=True)
    rng_sc = random.Random(20261111)
    for size in (10, 100, 1000, 5000, 10000):
        a_set, k_iv = _generate_intervals_for_scaling(rng_sc, size, bit_len=16)
        n_set, _ = _generate_intervals_for_scaling(rng_sc, size, bit_len=16)

        tel_pos = OperationTelemetry()
        tracemalloc.start()
        t0 = time.perf_counter()
        canonical_pos_witness_nlogn(a_set, k_iv, telemetry=tel_pos)
        pos_ms = (time.perf_counter() - t0) * 1000.0
        _, pos_peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        tel_neg = OperationTelemetry()
        tracemalloc.start()
        t0 = time.perf_counter()
        greedy_neg_cover_mlogm(n_set, k_iv, telemetry=tel_neg)
        neg_ms = (time.perf_counter() - t0) * 1000.0
        _, neg_peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        nlogn = max(size * math.log2(max(size, 2)), 1.0)
        metrics["metric_3_and_4_scaling_by_intervals_n_m"].append({
            "n_equals_m": size,
            "bit_length_B": 16,
            "pos_witness_ms": round(pos_ms, 3),
            "pos_peak_kib": round(pos_peak / 1024.0, 2),
            "pos_telemetry": tel_pos.to_dict(),
            "pos_ops_per_nlog2n": round((tel_pos.rational_comparisons + tel_pos.heap_operations + tel_pos.cell_evaluations) / nlogn, 3),
            "neg_cover_ms": round(neg_ms, 3),
            "neg_peak_kib": round(neg_peak / 1024.0, 2),
            "neg_telemetry": tel_neg.to_dict(),
            "neg_ops_per_mlog2m": round((tel_neg.rational_comparisons + tel_neg.greedy_cover_steps) / nlogn, 3),
        })

    # --- Metric 5: Scaling with rational bit-length B in {16, 64, 256, 1024} at fixed n = m = 500 ---
    print("[PROFILE] Metric 5 scaling rational bit-length B in {16,64,256,1024}...", flush=True)
    rng_b = random.Random(20261212)
    for b_bits in (16, 64, 256, 1024):
        a_set, k_iv = _generate_intervals_for_scaling(rng_b, 500, bit_len=b_bits)
        n_set, _ = _generate_intervals_for_scaling(rng_b, 500, bit_len=b_bits)
        tel_p, tel_n = OperationTelemetry(), OperationTelemetry()

        t0 = time.perf_counter()
        canonical_pos_witness_nlogn(a_set, k_iv, telemetry=tel_p)
        p_ms = (time.perf_counter() - t0) * 1000.0

        t0 = time.perf_counter()
        greedy_neg_cover_mlogm(n_set, k_iv, telemetry=tel_n)
        n_ms = (time.perf_counter() - t0) * 1000.0

        metrics["metric_5_scaling_by_rational_bit_length_B"].append({
            "n_equals_m": 500,
            "target_bit_length_B": b_bits,
            "observed_max_rational_bit_length": max(tel_p.max_rational_bit_length, tel_n.max_rational_bit_length),
            "pos_witness_ms": round(p_ms, 3),
            "neg_cover_ms": round(n_ms, 3),
            "pos_rational_comparisons": tel_p.rational_comparisons,
            "neg_rational_comparisons": tel_n.rational_comparisons,
        })

    # --- Metric 6: SQLite Snapshot Retrieval Cost vs In-Memory Evaluation & Selective Subgraph ---
    with tempfile.TemporaryDirectory(prefix="thoth_m2b_prof_") as td:
        for kb_props in (25, 100, 250):
            print(f"[PROFILE] Metric 6 seeding SQLite KB with {kb_props} propositions...", flush=True)
            db_p = Path(td) / f"kb_{kb_props}.sqlite"
            hk = HmacKeyRecord("hk", b"P" * 32, NOW - timedelta(days=1), NOW + timedelta(days=30))
            priv, _ = generate_ephemeral_ed25519_keypair()
            prof_bundle = {
                "bundle_version": "prof-v0.1.0",
                "fragment": "POSITIVE_ACYCLIC_SLOT_DAG_V01",
                "forbid_out_premises": True,
                "acyclic_slot_dag_required": True,
                "forbid_reflexive_slot_edges": True,
                "rules": [
                    {"rule_id": "r01", "rule_version": "1.0.0", "target_predicate_slot": "ok1", "in_premises": [{"predicate_slot": "ok0", "required_polarity": "AFFIRM"}]},
                    {"rule_id": "r12", "rule_version": "1.0.0", "target_predicate_slot": "ok2", "in_premises": [{"predicate_slot": "ok1", "required_polarity": "AFFIRM"}]},
                ],
            }
            mem = MemoryWritePolicyEngine(db_p, hmac_keyring=HmacKeyring([hk]), owner_keyring=OwnerPublicKeyring([OwnerPublicKeyRecord("ok", priv.public_key(), NOW - timedelta(days=1), NOW + timedelta(days=30))]), positive_rules_bundle=prof_bundle, clock_fn=lambda: NOW)

            def _w(idx: int, op: str, pl: dict[str, Any]) -> None:
                hd = mem.get_head()
                dg = compute_canonical_write_digest(contract_version="0.7.0-draft", target_layer="SEMANTIC", operation=op, payload=pl)
                at = sign_decision_attestation(key=hk, validation_decision_id=f"vd-{idx}", request_id=f"r-{idx}", idempotency_key=f"i-{idx}", nonce=f"n-{kb_props}-{idx:06d}", target_layer="SEMANTIC", semantic_write_permitted=True, observed_head_event_seq=hd["head_event_seq"], observed_head_event_sha256=hd["head_event_sha256"], canonical_payload_sha256=dg, issued_at_utc=NOW, ttl_seconds=30)
                mem.execute_semantic_write(request_id=f"r-{idx}", idempotency_key=f"i-{idx}", target_layer="SEMANTIC", operation=op, payload=pl, decision_attestation=at, contract_version="0.7.0-draft", now_utc=NOW)

            seq_i = 1
            _w(seq_i, "REGISTER_SOURCE", {"source_id": "s1", "source_type": "primary", "name": "S1", "author_or_org": "THOTH", "uri_or_location": "local://s1", "acquired_at_utc": T0, "license_spdx": "PROPRIETARY", "content_sha256": "a" * 64, "independence_group_id": "ig-1", "reliability_tier": "TIER_1_VERIFIED_PRIMARY", "status": "ACTIVE"}); seq_i += 1
            # Build a 3-node target chain + (kb_props - 3) unrelated background propositions
            target_pks = []
            for j in range(kb_props):
                pred_name = f"ok{j}" if j < 3 else "ok"
                pk = make_propkey_v1(domain_type="BOOLEAN", subject_id=f"KB-{j:04d}", predicate_id=pred_name, domain="ops", qualifiers={})
                if j < 3:
                    target_pks.append(pk)
                _w(seq_i, "APPEND_CLAIM", {"claim_id": f"c_{j:04d}", "proposition_key": pk, "subject_id": f"KB-{j:04d}", "predicate_id": pred_name, "value_domain_type": "BOOLEAN", "domain_config": {}, "polarity": "AFFIRM", "object_value": True, "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T_END}, "origin_source_id": "s1", "origin_type": "sensor", "quarantine_state": "NONE", "lifecycle_status": "ACTIVE"}); seq_i += 1
                if j == 0 or j >= 3:
                    _w(seq_i, "APPEND_EVIDENCE", {"evidence_id": f"e_{j:04d}", "source_id": "s1", "stance": "SUPPORTS", "claim_id": f"c_{j:04d}", "target_evidence_id": None, "target_justification_id": None, "evidence_kind": "telemetry", "strength_class": "HIGH", "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T_END}, "method": "direct", "excerpt_or_payload_hash": "b" * 64, "rationale": "ok", "quarantine_state": "NONE", "intrinsic_status": "ASSERTED_ACTIVE", "created_at_utc": T0}); seq_i += 1
            _w(seq_i, "APPEND_JUSTIFICATION", {"justification_id": "j_0_1", "target_claim_id": "c_0001", "target_proposition_key": target_pks[1], "inference_id": "i01", "rule_id": "r01", "rule_version": "1.0.0", "in_premises": [{"proposition_key": target_pks[0], "required_polarity": "AFFIRM", "target_query_spec": {}}], "evidence_ids": [], "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T_END}, "intrinsic_status": "ASSERTED_ACTIVE"}); seq_i += 1
            _w(seq_i, "APPEND_JUSTIFICATION", {"justification_id": "j_1_2", "target_claim_id": "c_0002", "target_proposition_key": target_pks[2], "inference_id": "i12", "rule_id": "r12", "rule_version": "1.0.0", "in_premises": [{"proposition_key": target_pks[1], "required_polarity": "AFFIRM", "target_query_spec": {}}], "evidence_ids": [], "scope": {"domain": "ops", "qualifiers": {}, "valid_from": T0, "valid_to": T_END}, "intrinsic_status": "ASSERTED_ACTIVE"}); seq_i += 1

            snap_times = []
            snap_obj = None
            for _ in range(10):
                t0 = time.perf_counter()
                snap_obj = eng.load_snapshot(db_p)
                snap_times.append((time.perf_counter() - t0) * 1000.0)
            assert snap_obj is not None

            eval_times = []
            tel_eval = OperationTelemetry()
            for _ in range(25):
                t0 = time.perf_counter()
                eng.evaluate_query(snapshot=snap_obj, proposition_key=target_pks[2], query_start_utc=T0, query_end_utc=T_END, query_target=QueryTargetSpec.for_boolean(), telemetry=tel_eval)
                eval_times.append((time.perf_counter() - t0) * 1000.0)

            metrics["metric_6_sqlite_retrieval_vs_in_memory_and_selective_subgraph"].append({
                "total_kb_propositions": kb_props,
                "relevant_ancestor_slots_visited_per_query": tel_eval.dag_slot_visits // 25,
                "sqlite_file_size_kib": round(db_p.stat().st_size / 1024.0, 2),
                "sqlite_snapshot_load_mean_ms": round(statistics.mean(snap_times), 3),
                "sqlite_snapshot_load_p95_ms": round(_percentile(snap_times, 95), 3),
                "in_memory_query_eval_mean_ms": round(statistics.mean(eval_times), 4),
                "in_memory_query_eval_p95_ms": round(_percentile(eval_times, 95), 4),
            })

    # --- Metric 7: Diamond / Shared-Ancestor DAG WITH vs WITHOUT Memoization (+ bit-for-bit JCS parity!) ---
    print("[PROFILE] Metric 7 diamond memoization ON vs OFF...", flush=True)
    u_cfg = {"u_pred": {"low_exact": "0/1", "low_closed": True, "high_exact": "1000/1", "high_closed": True, "unit_si": "K"}}
    for fanout in (4, 12, 24):
        # Shared numeric ancestor slot p_root queried identically by `fanout` justifications across a diamond DAG!
        p_root = _make_prop(f"Mem{fanout}", "root_num", ValueDomainType.NUMERIC_INTERVAL, u_cfg)
        root_claims = [
            _make_claim(f"rc_{i:03d}", p_root, val={"low_exact": f"{10 + (i % 5)}/1", "low_closed": True, "high_exact": f"{500 - (i % 5)}/1", "high_closed": True, "unit_si": "K"})
            for i in range(40)
        ]
        root_evs = [_make_ev(f"re_{i:03d}", claim_id=c.claim_id) for i, c in enumerate(root_claims)]
        mid_props = [_make_prop(f"Mem{fanout}", f"mid_{k:02d}") for k in range(fanout)]
        mid_claims = [_make_claim(f"mc_{k:02d}", mp) for k, mp in enumerate(mid_props)]
        p_sink = _make_prop(f"Mem{fanout}", "sink")
        c_sink = _make_claim("csink", p_sink)

        same_num_prem = PremiseSpec(p_root.proposition_key, {"interval": {"low_exact": "0/1", "low_closed": True, "high_exact": "600/1", "high_closed": True, "unit_si": "K"}}, ClaimPolarity.AFFIRM)
        justs = [_make_just(f"jm_{k:02d}", mid_claims[k], [same_num_prem]) for k in range(fanout)]
        justs.append(_make_just("jsink", c_sink, [PremiseSpec(mp.proposition_key, {}, ClaimPolarity.AFFIRM) for mp in mid_props]))

        snap_m = CognitiveGraphSnapshot.build(
            head=SnapshotHead(1, "0" * 64, 1, T0), sources=[_make_src("s1")],
            propositions=[p_root, *mid_props, p_sink], claims=[*root_claims, *mid_claims, c_sink],
            evidences=root_evs, justifications=justs, conflicts=[],
        )
        tel_on, tel_off = OperationTelemetry(), OperationTelemetry()
        t_on_list, t_off_list = [], []
        h_on = h_off = ""
        for _ in range(30):
            t0 = time.perf_counter()
            qd_on = eng.evaluate_query(snapshot=snap_m, proposition_key=p_sink.proposition_key, query_start_utc=T0, query_end_utc=T_END, query_target=QueryTargetSpec.for_boolean(), use_memoization=True, telemetry=tel_on)
            t_on_list.append((time.perf_counter() - t0) * 1000.0)
            h_on = sha256_jcs(qd_on.model_dump(mode="json"))

            t0 = time.perf_counter()
            qd_off = eng.evaluate_query(snapshot=snap_m, proposition_key=p_sink.proposition_key, query_start_utc=T0, query_end_utc=T_END, query_target=QueryTargetSpec.for_boolean(), use_memoization=False, telemetry=tel_off)
            t_off_list.append((time.perf_counter() - t0) * 1000.0)
            h_off = sha256_jcs(qd_off.model_dump(mode="json"))
            assert h_on == h_off

        mean_on = statistics.mean(t_on_list)
        mean_off = statistics.mean(t_off_list)
        metrics["metric_7_diamond_memoization_on_vs_off"].append({
            "shared_root_fanout": fanout,
            "root_numeric_claims": 40,
            "jcs_sha256_bit_exact_parity": (h_on == h_off),
            "jcs_sha256": h_on,
            "with_memo_mean_ms": round(mean_on, 4),
            "without_memo_mean_ms": round(mean_off, 4),
            "speedup_ratio_off_over_on": round(mean_off / max(mean_on, 1e-9), 3),
            "with_memo_hits_per_query": tel_on.memo_hits // 30,
            "with_memo_misses_per_query": tel_on.memo_misses // 30,
            "without_memo_misses_per_query": tel_off.memo_misses // 30,
        })

    metrics["environment"]["rss_end_mib"] = round((_get_rss_bytes() or 0) / (1024 * 1024), 3)
    return metrics


def main() -> int:
    parser = argparse.ArgumentParser(description="Run THOTH.ai M2-B pure-CPU oracles and profiling.")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for JSON evidence files.")
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    oracle_res = run_brute_force_oracles()
    oracle_path = args.out_dir / "oracle_results_m2b.json"
    oracle_path.write_text(json.dumps(oracle_res, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    prof_res = run_cpu_profiling(oracle_res)
    prof_path = args.out_dir / "cpu_profiling_metrics_m2b.json"
    prof_path.write_text(json.dumps(prof_res, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(f"[M2-B ORACLES] total_trials={oracle_res['total_oracle_trials']} divergences={oracle_res['total_divergences']} status={oracle_res['overall_status']}")
    print(f"[M2-B PROFILE] saved {oracle_path} and {prof_path}")
    return 0 if oracle_res["total_divergences"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
