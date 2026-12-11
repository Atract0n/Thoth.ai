"""Reproducible Pure-CPU Profiling, Full-Path W+ Benchmark & Independent Oracle Runner (M2-B 0.7.0.dev8).

Private & Proprietary (D-019).
Executes 100% on local CPU (ZERO PyTorch, ZERO GPU, ZERO Colab credits).
Closes DEV7-B04 (WPLUS-FAST / WPLUS-PAIR / WPLUS-NONE / WPLUS-BOUNDARY full-path telemetry),
C-03 (completely independent raw-Fraction interval oracle alongside the 4 existing oracles),
C-04 (honest Windows ctypes / Linux /proc RSS separation, never faking 0.0), and
C-05 (honest qualification separating asymptotic proof from finite profiling evidence).

Emits:
  - oracle_results_m2b_dev8.json
  - cpu_profiling_metrics_m2b_dev8.json
  - wplus_full_path_benchmark_dev8.json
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
)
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
from oracles.independent_interval_ref import (
    independent_brute_neg_cover,
    independent_brute_pos_and_neg_aff,
)


NOW = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
T0 = "2026-01-01T18:00:00.000Z"
T_END = "2026-01-01T20:00:00.000Z"
BASE_DT = datetime(2026, 1, 1, 18, 0, 0, tzinfo=timezone.utc)


def _get_rss_metrics() -> dict[str, Any]:
    """Measure process RSS & OS peak RSS honestly without external deps (C-04).

    Never returns 0.0 as a substitute for unavailable RSS: if measurement fails, returns
    `working_set_bytes=None`, `peak_working_set_bytes=None`, and explicit `unavailable_reason`.
    """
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

            kernel32 = ctypes.windll.kernel32
            psapi = ctypes.windll.psapi
            # C-04 FIX: Explicit 64-bit pointer restype/argtypes (default c_int truncated HANDLE on 64-bit Windows!)
            kernel32.GetCurrentProcess.restype = ctypes.c_void_p
            kernel32.GetCurrentProcess.argtypes = []
            psapi.GetProcessMemoryInfo.restype = ctypes.c_int
            psapi.GetProcessMemoryInfo.argtypes = [
                ctypes.c_void_p,
                ctypes.POINTER(PROCESS_MEMORY_COUNTERS),
                ctypes.c_ulong,
            ]

            counters = PROCESS_MEMORY_COUNTERS()
            counters.cb = ctypes.sizeof(counters)
            handle = kernel32.GetCurrentProcess()
            ok = psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb)
            if ok and int(counters.WorkingSetSize) > 0:
                peak_ws = int(counters.PeakWorkingSetSize) if int(counters.PeakWorkingSetSize) > 0 else None
                return {
                    "working_set_bytes": int(counters.WorkingSetSize),
                    "peak_working_set_bytes": peak_ws,
                    "method": "win32.psapi.GetProcessMemoryInfo",
                    "unavailable_reason": None,
                }
            return {
                "working_set_bytes": None,
                "peak_working_set_bytes": None,
                "method": "win32.psapi.GetProcessMemoryInfo",
                "unavailable_reason": f"GetProcessMemoryInfo returned ok={ok}, WorkingSetSize={counters.WorkingSetSize}",
            }
        except Exception as exc:
            return {
                "working_set_bytes": None,
                "peak_working_set_bytes": None,
                "method": "win32.psapi.GetProcessMemoryInfo",
                "unavailable_reason": f"{type(exc).__name__}: {exc}",
            }

    # Linux / POSIX /proc
    try:
        ws_bytes: int | None = None
        peak_bytes: int | None = None
        with open("/proc/self/statm", "r", encoding="utf-8") as fh:
            rss_pages = int(fh.read().split()[1])
            page_sz = os.sysconf("SC_PAGE_SIZE")
            if rss_pages > 0:
                ws_bytes = rss_pages * page_sz
        try:
            with open("/proc/self/status", "r", encoding="utf-8") as fh:
                for line in fh:
                    if line.startswith("VmHWM:"):
                        kb = int(line.split()[1])
                        if kb > 0:
                            peak_bytes = kb * 1024
                        break
        except Exception:
            peak_bytes = None
        if ws_bytes is not None:
            return {
                "working_set_bytes": ws_bytes,
                "peak_working_set_bytes": peak_bytes,
                "method": "linux./proc/self/statm+VmHWM",
                "unavailable_reason": None,
            }
        return {
            "working_set_bytes": None,
            "peak_working_set_bytes": None,
            "method": "linux./proc/self/statm+VmHWM",
            "unavailable_reason": "rss_pages <= 0 in /proc/self/statm",
        }
    except Exception as exc:
        return {
            "working_set_bytes": None,
            "peak_working_set_bytes": None,
            "method": "posix./proc",
            "unavailable_reason": f"{type(exc).__name__}: {exc}",
        }


def _get_rss_bytes() -> int | None:
    """Return real positive process RSS in bytes, or None if unavailable (never fake 0)."""
    return _get_rss_metrics()["working_set_bytes"]


def _bytes_to_mib_or_none(val: int | None) -> float | None:
    if val is None:
        return None
    return round(val / (1024.0 * 1024.0), 3)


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
        lo: Fraction | None = None
        lc = False
    else:
        lo = rng.choice(vals)
        lc = rng.choice([True, False])
    if allow_inf and rng.random() < 0.08:
        hi: Fraction | None = None
        hc = False
    else:
        hi = rng.choice([v for v in vals if lo is None or v >= lo])
        lc, hc = (True, True) if (lo is not None and hi == lo) else (lc, rng.choice([True, False]))
    return RationalIntervalExact(lo, lc, hi, hc, "u")


def _to_raw_iv(iv: RationalIntervalExact) -> tuple[Fraction | None, bool, Fraction | None, bool]:
    return (iv.low, iv.low_closed, iv.high, iv.high_closed)


def run_brute_force_oracles() -> dict[str, Any]:
    """Run all 4 preserved algorithmic brute-force oracles PLUS the C-03 completely independent
    raw-Fraction interval oracle (zero shared primitives with `thoth_cognitive`).
    """
    results: dict[str, Any] = {
        "engine_version": __version__,
        "contract_version": CONTRACT_VERSION,
        "torch_imported": "torch" in sys.modules,
        "independence_classification": {
            "algorithmic_independence_only": [
                "oracle_brute_subsets_1d (shares RationalIntervalExact.intersect/subset_of)",
                "oracle_brute_neg_cover_1d (shares RationalIntervalExact.subtract)",
                "oracle_brute_fixed_point_dag (shares domain_fde_bridge, undercut_projection, justification_projection)",
                "oracle_brute_temporal_ref (shares AggregatedSlice canonical keys)",
            ],
            "full_implementation_independence": [
                "independent_interval_ref_pos_and_neg_aff (zero imports from thoth_cognitive; pure fractions.Fraction 4-tuples)",
                "independent_interval_ref_neg_cover (zero imports from thoth_cognitive; pure fractions.Fraction 4-tuples)",
            ],
        },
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
        "independence_level": "algorithmic",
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
        "independence_level": "algorithmic",
        "seed": 20260708,
        "trials": 3000,
        "cardinality_range": "m in 0..6",
        "divergences": div2,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "status": "PASS" if div2 == 0 else "FAIL",
    }

    # 3. oracle_brute_fixed_point_dag: 500 random multi-domain DAGs (FULL-DAG check across ALL slots p0..p4!)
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
        # C-02: Verify FULL DAG active justification set across all ancestor slots (not only p4!)
        rel_slots = collect_structural_ancestor_subgraph(snapshot=snap, target_slot=p4.proposition_key)[0]
        slot_qts = {
            p0.proposition_key: QueryTargetSpec.for_boolean(),
            p1.proposition_key: QueryTargetSpec.for_enum_value("a"),
            p2.proposition_key: QueryTargetSpec.for_numeric_interval_wire({"low_exact": "0/1", "low_closed": True, "high_exact": "25/1", "high_closed": True, "unit_si": "K"}),
            p3.proposition_key: QueryTargetSpec.for_boolean(),
            p4.proposition_key: QueryTargetSpec.for_boolean(),
        }
        all_prod_j: set[str] = set()
        for sk in rel_slots:
            agg_k = evaluate_slice_on_dag(snapshot=snap, target_slot=sk, target_query=slot_qts[sk], slice_interval=sl_iv, query_interval=sl_iv)
            all_prod_j.update(agg_k.model.provenance_tuple.active_justification_ids)
        if frozenset(all_prod_j) != fps[0]:
            div3 += 1
    results["oracles"]["oracle_brute_fixed_point_dag"] = {
        "independence_level": "algorithmic",
        "seed": 20260909,
        "trials": 500,
        "cardinality_range": "card(J) in 1..7 (multi-domain + AFFIRM/NEGATE + UNDERCUTS, full-DAG comparison)",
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
        "independence_level": "algorithmic",
        "seed": 20261010,
        "trials": 200,
        "interval_range": "1..10 temporal evidences/undercuts per DAG query",
        "divergences": div4,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "status": "PASS" if div4 == 0 else "FAIL",
    }

    # 5. C-03 Completely Independent Raw-Fraction Oracle (W+ / W-_aff): 1,500 trials (ZERO shared thoth_cognitive code!)
    t0 = time.perf_counter()
    rng5 = random.Random(20261301)
    div5 = 0
    for _ in range(1500):
        n = rng5.randint(0, 7)
        a_set = [ClaimInterval(f"c{i}", _rand_iv(rng5, allow_inf=True)) for i in range(n)]
        a_raw = [(ci.claim_id, _to_raw_iv(ci.interval)) for ci in a_set]
        k_iv = _rand_iv(rng5, allow_inf=False)
        k_raw = _to_raw_iv(k_iv)
        a_perm = list(a_set)
        rng5.shuffle(a_perm)
        e_pos, w_pos = canonical_pos_witness_nlogn(a_perm, k_iv)
        w_neg_aff = canonical_neg_aff_witness(a_perm, k_iv)
        ind_pos, ind_neg_aff, ind_w_pos = independent_brute_pos_and_neg_aff(a_raw, k_raw)
        if (e_pos != ind_pos) or (w_pos != ind_w_pos) or (bool(w_neg_aff) != ind_neg_aff):
            div5 += 1
    results["oracles"]["independent_interval_ref_pos_and_neg_aff"] = {
        "independence_level": "full_implementation_zero_shared_primitives",
        "seed": 20261301,
        "trials": 1500,
        "cardinality_range": "n in 0..7 (permuted, open/closed/degenerate/inf)",
        "divergences": div5,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "status": "PASS" if div5 == 0 else "FAIL",
    }

    # 6. C-03 Completely Independent Raw-Fraction Oracle (W-_cov): 1,000 trials (ZERO shared thoth_cognitive code!)
    t0 = time.perf_counter()
    rng6 = random.Random(20261302)
    div6 = 0
    for _ in range(1000):
        m = rng6.randint(0, 6)
        n_set = [ClaimInterval(f"n{i}", _rand_iv(rng6, allow_inf=True)) for i in range(m)]
        n_raw = [(ci.claim_id, _to_raw_iv(ci.interval)) for ci in n_set]
        k_iv = _rand_iv(rng6, allow_inf=False)
        k_raw = _to_raw_iv(k_iv)
        n_perm = list(n_set)
        rng6.shuffle(n_perm)
        cov, w_neg = greedy_neg_cover_mlogm(n_perm, k_iv)
        ind_cov, ind_card = independent_brute_neg_cover(n_raw, k_raw)
        if cov != ind_cov or (ind_cov and len(w_neg) != ind_card) or (not ind_cov and w_neg != ()):
            div6 += 1
    results["oracles"]["independent_interval_ref_neg_cover"] = {
        "independence_level": "full_implementation_zero_shared_primitives",
        "seed": 20261302,
        "trials": 1000,
        "cardinality_range": "m in 0..6 (permuted, open/closed/degenerate/inf)",
        "divergences": div6,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "status": "PASS" if div6 == 0 else "FAIL",
    }

    results["prior_oracles_trials"] = 5000 + 3000 + 500 + 200
    results["new_independent_oracles_trials"] = 1500 + 1000
    results["total_oracle_trials"] = results["prior_oracles_trials"] + results["new_independent_oracles_trials"]
    results["total_divergences"] = div1 + div2 + div3 + div4 + div5 + div6
    results["overall_status"] = "PASS" if results["total_divergences"] == 0 else "FAIL"
    return results


# ---------------------------------------------------------------------------
# DEV7-B04 Deterministic Generators for WPLUS-FAST / WPLUS-PAIR / WPLUS-NONE / WPLUS-BOUNDARY
# ---------------------------------------------------------------------------


def _coprime_odd_den(bit_len: int, offset: int) -> int:
    """Return an odd denominator with exact `bit_length() == bit_len` (ensures Fraction preserves bit_len)."""
    base = (1 << max(bit_len - 1, 2)) | 1
    # Ensure addition does not overflow into bit_len + 1 for small bit_len
    mask = (1 << max(bit_len - 2, 1)) - 1
    return base + 2 * (offset & mask)


def _make_exact_fraction_in_range(
    base_int_num: int,
    scale_int: int,
    den: int,
) -> Fraction:
    """Construct exact `Fraction((base_int_num * den + perturb), den)` with odd coprime perturbation
    so reduced denominator preserves `bit_len` accurately.
    """
    num = base_int_num * den + (scale_int | 1)
    # Guarantee gcd(num, den) == 1 by nudging by 2 if needed (den is odd)
    while math.gcd(num, den) != 1:
        num += 2
    return Fraction(num, den)


def _gen_wplus_fast(rng: random.Random, count: int, bit_len: int) -> tuple[list[ClaimInterval], RationalIntervalExact]:
    """Historical fast-path generator (DEV7 baseline): contains unitary witnesses inside K."""
    base_den = _coprime_odd_den(bit_len, 0)
    out: list[ClaimInterval] = []
    for i in range(count):
        den = _coprime_odd_den(bit_len, i + 1)
        kind = i % 4
        if kind == 0:
            lo = _make_exact_fraction_in_range(12, rng.randint(1, 50), den)
            hi = _make_exact_fraction_in_range(22, rng.randint(1, 50), den)
        elif kind == 1:
            lo = _make_exact_fraction_in_range(15, rng.randint(1, 50), den)
            hi = _make_exact_fraction_in_range(35, rng.randint(1, 50), den)
        elif kind == 2:
            lo = _make_exact_fraction_in_range(2, rng.randint(1, 50), den)
            hi = _make_exact_fraction_in_range(18, rng.randint(1, 50), den)
        else:
            lo = _make_exact_fraction_in_range(30, rng.randint(1, 50), den)
            hi = _make_exact_fraction_in_range(40, rng.randint(1, 50), den)
        out.append(ClaimInterval(f"c{i:06d}", RationalIntervalExact(lo, True, hi, True, "u")))
    k_den = _coprime_odd_den(bit_len, 199)
    k_lo = _make_exact_fraction_in_range(10, 1, k_den)
    k_hi = _make_exact_fraction_in_range(25, 3, k_den)
    return out, RationalIntervalExact(k_lo, True, k_hi, True, "u")


def _gen_wplus_pair(rng: random.Random, count: int, bit_len: int) -> tuple[list[ClaimInterval], RationalIntervalExact]:
    """DEV7-B04 WPLUS-PAIR: ZERO unitary witnesses; overlapping S_L and S_R force full heap sweep & lex tie-breaking."""
    k_den = _coprime_odd_den(bit_len, 311)
    # K = [0 + eps, 100000 + eps]
    k_lo = _make_exact_fraction_in_range(0, 1, k_den)
    k_hi = _make_exact_fraction_in_range(100000, 3, k_den)
    k_iv = RationalIntervalExact(k_lo, True, k_hi, True, "u")

    half_l = max(1, count // 2)
    half_r = max(1, count - half_l)
    out: list[ClaimInterval] = []
    # Assign shuffled lexicographical claim IDs so the globally minimal pair is NOT simply index 0!
    l_ids = [f"L{idx:06d}" for idx in range(half_l)]
    r_ids = [f"R{idx:06d}" for idx in range(half_r)]
    rng.shuffle(l_ids)
    rng.shuffle(r_ids)

    for i in range(half_l):
        den = _coprime_odd_den(bit_len, i + 17)
        # S_L: low in [5000..55000] >= k_lo, high > k_hi (strictly NOT unitary!)
        lo_base = 5000 + ((i * 50000) // max(half_l, 1))
        hi_base = 105000 + (i % 5000)
        lo = _make_exact_fraction_in_range(lo_base, (i * 7) + 1, den)
        hi = _make_exact_fraction_in_range(hi_base, (i * 11) + 3, den)
        out.append(ClaimInterval(l_ids[i], RationalIntervalExact(lo, True, hi, True, "u")))

    for j in range(half_r):
        den = _coprime_odd_den(bit_len, half_l + j + 29)
        # S_R: low < k_lo, high in [45000..95000] <= k_hi (overlaps S_L in [45000..55000] & above!)
        lo_base = -5000 - (j % 5000)
        hi_base = 45000 + ((j * 50000) // max(half_r, 1))
        lo = _make_exact_fraction_in_range(lo_base, (j * 5) + 1, den)
        hi = _make_exact_fraction_in_range(hi_base, (j * 13) + 3, den)
        out.append(ClaimInterval(r_ids[j], RationalIntervalExact(lo, True, hi, True, "u")))

    rng.shuffle(out)
    return out, k_iv


def _gen_wplus_none(rng: random.Random, count: int, bit_len: int) -> tuple[list[ClaimInterval], RationalIntervalExact]:
    """DEV7-B04 WPLUS-NONE: ZERO unitary witnesses; BOTH S_L & S_R non-empty & strictly disjoint -> full sweep, E+ = False."""
    k_den = _coprime_odd_den(bit_len, 419)
    k_lo = _make_exact_fraction_in_range(0, 1, k_den)
    k_hi = _make_exact_fraction_in_range(100000, 3, k_den)
    k_iv = RationalIntervalExact(k_lo, True, k_hi, True, "u")

    half_l = max(1, count // 2)
    half_r = max(1, count - half_l)
    out: list[ClaimInterval] = []

    for i in range(half_l):
        den = _coprime_odd_den(bit_len, i + 41)
        # S_L strictly in [60000..95000] to [105000+...]
        lo_base = 60000 + ((i * 35000) // max(half_l, 1))
        hi_base = 105000 + (i % 5000)
        lo = _make_exact_fraction_in_range(lo_base, (i * 3) + 1, den)
        hi = _make_exact_fraction_in_range(hi_base, (i * 9) + 5, den)
        out.append(ClaimInterval(f"LN{i:06d}", RationalIntervalExact(lo, True, hi, True, "u")))

    for j in range(half_r):
        den = _coprime_odd_den(bit_len, half_l + j + 67)
        # S_R strictly in [-5000-...] to [5000..40000] (strictly left of 60000 -> zero overlap!)
        lo_base = -5000 - (j % 5000)
        hi_base = 5000 + ((j * 35000) // max(half_r, 1))
        lo = _make_exact_fraction_in_range(lo_base, (j * 7) + 1, den)
        hi = _make_exact_fraction_in_range(hi_base, (j * 11) + 3, den)
        out.append(ClaimInterval(f"RN{j:06d}", RationalIntervalExact(lo, True, hi, True, "u")))

    rng.shuffle(out)
    return out, k_iv


def _gen_wplus_boundary_scaled(rng: random.Random, count: int, bit_len: int) -> tuple[list[ClaimInterval], RationalIntervalExact]:
    """DEV7-B04 WPLUS-BOUNDARY (scaled): mixes open/closed endpoints, point-touch [c, c], +-inf, exact rationals & lex ties."""
    k_den = _coprime_odd_den(bit_len, 521)
    k_lo = _make_exact_fraction_in_range(0, 1, k_den)
    k_hi = _make_exact_fraction_in_range(100000, 3, k_den)
    k_iv = RationalIntervalExact(k_lo, False, k_hi, True, "u")

    half_l = max(1, count // 2)
    half_r = max(1, count - half_l)
    out: list[ClaimInterval] = []
    # Shared exact rational touch point p_mid = 50000 + 1/k_den
    p_mid = _make_exact_fraction_in_range(50000, 1, k_den)

    for i in range(half_l):
        den = _coprime_odd_den(bit_len, i + 73)
        if i == 0:
            # Closed start at exact p_mid extending to +inf (touches R0 closed end at p_mid -> degenerate point [p_mid, p_mid]!)
            iv = RationalIntervalExact(p_mid, True, None, False, "u")
        elif i % 5 == 1:
            # Open start at p_mid extending to +inf (does NOT touch R0 closed end!)
            iv = RationalIntervalExact(p_mid, False, None, False, "u")
        else:
            lo = _make_exact_fraction_in_range(50001 + (i % 40000), (i * 5) + 1, den)
            hi = None if (i % 7 == 0) else _make_exact_fraction_in_range(105000 + (i % 4000), 3, den)
            iv = RationalIntervalExact(lo, (i % 2 == 0), hi, False if hi is None else (i % 3 == 0), "u")
        out.append(ClaimInterval(f"BL{i:06d}", iv))

    for j in range(half_r):
        den = _coprime_odd_den(bit_len, half_l + j + 89)
        if j == 0:
            # Unbounded left (-inf, p_mid] -> forms degenerate closed point witness {p_mid} with BL000000!
            iv = RationalIntervalExact(None, False, p_mid, True, "u")
        elif j % 5 == 1:
            # Unbounded left (-inf, p_mid) -> open end at p_mid (misses BL000000!)
            iv = RationalIntervalExact(None, False, p_mid, False, "u")
        else:
            lo = None if (j % 7 == 0) else _make_exact_fraction_in_range(-5000 - (j % 4000), 1, den)
            hi = _make_exact_fraction_in_range(10000 + (j % 39999), (j * 7) + 1, den)
            iv = RationalIntervalExact(lo, False if lo is None else (j % 2 == 0), hi, (j % 3 == 0), "u")
        out.append(ClaimInterval(f"BR{j:06d}", iv))

    rng.shuffle(out)
    return out, k_iv


def _measure_wplus_single(
    suite_name: str,
    a_set: list[ClaimInterval],
    k_iv: RationalIntervalExact,
    *,
    target_bit_length_B: int,
) -> dict[str, Any]:
    """Run canonical_pos_witness_nlogn once and capture ALL 11 mandatory Mission 05.1 §6 telemetry fields."""
    n = len(a_set)
    tel = OperationTelemetry()
    tracemalloc.start()
    t0 = time.perf_counter()
    e_pos, w_pos = canonical_pos_witness_nlogn(a_set, k_iv, telemetry=tel)
    wall_ms = (time.perf_counter() - t0) * 1000.0
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    nlog2n = max(n * math.log2(max(n, 2)), 1.0)
    total_ops = tel.rational_comparisons + tel.heap_operations + tel.cell_evaluations
    return {
        "suite": suite_name,
        "n": n,
        "target_bit_length_B": target_bit_length_B,
        "observed_effective_bit_length": tel.max_rational_bit_length,
        "rational_comparisons": tel.rational_comparisons,
        "heap_operations": tel.heap_operations,
        "cell_evaluations": tel.cell_evaluations,
        "distinct_coordinates": tel.distinct_coordinates,
        "s_l_count": tel.s_l_count,
        "s_r_count": tel.s_r_count,
        "has_unitary_witness": tel.has_unitary_witness,
        "e_pos": e_pos,
        "witness_claim_ids": list(w_pos),
        "wall_time_ms": round(wall_ms, 4),
        "peak_tracemalloc_kib": round(peak_bytes / 1024.0, 2),
        "ops_per_nlog2n": round(total_ops / nlog2n, 4),
    }


def run_wplus_full_path_benchmarks() -> dict[str, Any]:
    """Execute DEV7-B04 complete W+ benchmark suites (WPLUS-FAST, WPLUS-PAIR, WPLUS-NONE, WPLUS-BOUNDARY)."""
    rss_start = _get_rss_metrics()
    out: dict[str, Any] = {
        "engine_version": __version__,
        "contract_version": CONTRACT_VERSION,
        "torch_loaded": "torch" in sys.modules,
        "scientific_framing_note": (
            "Finite experimental profiling over n in {10, 100, 1000, 5000, 10000} and B in {16, 64, 256, 1024}. "
            "Empirical benchmarks verify real full-path execution of heaps H_L/H_R and cell sweep telemetry; "
            "they do NOT substitute for asymptotic mathematical upper-bound proofs."
        ),
        "seeds": {
            "cardinality_sweep": 20261401,
            "bit_length_sweep": 20261402,
            "small_scale_oracle_parity": 20261403,
        },
        "rss_start": rss_start,
        "canonical_boundary_cases": [],
        "small_scale_oracle_and_permutation_parity": {},
        "cardinality_scaling_by_suite": {
            "WPLUS-FAST": [],
            "WPLUS-PAIR": [],
            "WPLUS-NONE": [],
            "WPLUS-BOUNDARY": [],
        },
        "bit_length_scaling_by_suite": {
            "WPLUS-FAST": [],
            "WPLUS-PAIR": [],
            "WPLUS-NONE": [],
            "WPLUS-BOUNDARY": [],
        },
    }

    # 1. Deterministic WPLUS-BOUNDARY canonical cases (including Mission 05.1 §6 elementary example)
    canonical_cases: list[tuple[str, list[ClaimInterval], RationalIntervalExact, bool, tuple[str, ...]]] = [
        (
            "MISSION_05_1_ELEMENTARY_PAIR",
            [
                ClaimInterval("A", RationalIntervalExact(Fraction(2), True, Fraction(12), True, "u")),
                ClaimInterval("B", RationalIntervalExact(Fraction(-2), True, Fraction(8), True, "u")),
            ],
            RationalIntervalExact(Fraction(0), True, Fraction(10), True, "u"),
            True,
            ("A", "B"),
        ),
        (
            "DEGENERATE_CLOSED_POINT_TOUCH",
            [
                ClaimInterval("c_hi", RationalIntervalExact(Fraction(1, 2), True, Fraction(9, 10), True, "u")),
                ClaimInterval("c_lo", RationalIntervalExact(Fraction(1, 10), True, Fraction(1, 2), True, "u")),
            ],
            RationalIntervalExact(Fraction(1, 3), True, Fraction(2, 3), True, "u"),
            True,
            ("c_hi", "c_lo"),
        ),
        (
            "OPEN_CLOSED_MISS_AT_BOUNDARY",
            [
                ClaimInterval("c_hi", RationalIntervalExact(Fraction(1, 2), False, Fraction(9, 10), True, "u")),
                ClaimInterval("c_lo", RationalIntervalExact(Fraction(1, 10), True, Fraction(1, 2), True, "u")),
            ],
            RationalIntervalExact(Fraction(1, 3), True, Fraction(2, 3), True, "u"),
            False,
            (),
        ),
        (
            "UNBOUNDED_INF_CLOSED_POINT_WITNESS",
            [
                ClaimInterval("u_right", RationalIntervalExact(Fraction(355, 113), True, None, False, "u")),
                ClaimInterval("u_left", RationalIntervalExact(None, False, Fraction(355, 113), True, "u")),
            ],
            RationalIntervalExact(Fraction(3, 1), True, Fraction(4, 1), True, "u"),
            True,
            ("u_left", "u_right"),
        ),
        (
            "LEXICOGRAPHICAL_GLOBAL_TIE_BREAKER",
            [
                ClaimInterval("z_l", RationalIntervalExact(Fraction(2, 7), True, Fraction(9, 7), True, "u")),
                ClaimInterval("a_l", RationalIntervalExact(Fraction(4, 7), True, Fraction(9, 7), True, "u")),
                ClaimInterval("b_r", RationalIntervalExact(Fraction(-1, 7), True, Fraction(5, 7), True, "u")),
                ClaimInterval("m_r", RationalIntervalExact(Fraction(-1, 7), True, Fraction(6, 7), True, "u")),
            ],
            RationalIntervalExact(Fraction(1, 7), True, Fraction(8, 7), True, "u"),
            True,
            ("a_l", "b_r"),
        ),
        (
            "DEGENERATE_QUERY_K_POINT_WITNESS",
            [
                ClaimInterval("p_r", RationalIntervalExact(Fraction(0), True, Fraction(5, 3), True, "u")),
                ClaimInterval("p_l", RationalIntervalExact(Fraction(5, 3), True, Fraction(10, 3), True, "u")),
            ],
            RationalIntervalExact(Fraction(5, 3), True, Fraction(5, 3), True, "u"),
            True,
            ("p_l", "p_r"),
        ),
    ]
    rng_perm = random.Random(20261403)
    boundary_divs = 0
    for cname, ci_list, qk, exp_ep, exp_wp in canonical_cases:
        rec = _measure_wplus_single(f"WPLUS-BOUNDARY:{cname}", ci_list, qk, target_bit_length_B=16)
        bf_ep, _, bf_wp = oracle_brute_subsets_1d(ci_list, qk)
        ind_ep, _, ind_wp = independent_brute_pos_and_neg_aff([(x.claim_id, _to_raw_iv(x.interval)) for x in ci_list], _to_raw_iv(qk))
        perm_ok = True
        for _ in range(5):
            shuf = list(ci_list)
            rng_perm.shuffle(shuf)
            pe, pw = canonical_pos_witness_nlogn(shuf, qk)
            if (pe, pw) != (exp_ep, exp_wp):
                perm_ok = False
        ok_all = (
            rec["e_pos"] == exp_ep == bf_ep == ind_ep
            and tuple(rec["witness_claim_ids"]) == exp_wp == bf_wp == ind_wp
            and perm_ok
            and rec["heap_operations"] > 0
            and rec["cell_evaluations"] > 0
        )
        if not ok_all:
            boundary_divs += 1
        rec["oracle_and_permutation_parity"] = ok_all
        out["canonical_boundary_cases"].append(rec)

    # 2. Small-scale brute-force + independent-oracle + 5x permutation check across all 4 generators (n=6)
    generators = {
        "WPLUS-FAST": _gen_wplus_fast,
        "WPLUS-PAIR": _gen_wplus_pair,
        "WPLUS-NONE": _gen_wplus_none,
        "WPLUS-BOUNDARY": _gen_wplus_boundary_scaled,
    }
    small_parity: dict[str, Any] = {}
    total_small_divs = boundary_divs
    for sname, gen_fn in generators.items():
        s_divs = 0
        for trial in range(10):
            a_small, k_small = gen_fn(rng_perm, 6, 16)
            ep, wp = canonical_pos_witness_nlogn(a_small, k_small)
            bf_ep, _, bf_wp = oracle_brute_subsets_1d(a_small, k_small)
            ind_ep, _, ind_wp = independent_brute_pos_and_neg_aff(
                [(x.claim_id, _to_raw_iv(x.interval)) for x in a_small], _to_raw_iv(k_small)
            )
            if (ep, wp) != (bf_ep, bf_wp) or (ep, wp) != (ind_ep, ind_wp):
                s_divs += 1
            for _ in range(5):
                shuf = list(a_small)
                rng_perm.shuffle(shuf)
                pe, pw = canonical_pos_witness_nlogn(shuf, k_small)
                if (pe, pw) != (ep, wp):
                    s_divs += 1
        total_small_divs += s_divs
        small_parity[sname] = {"trials": 10, "permutations_per_trial": 5, "divergences": s_divs, "status": "PASS" if s_divs == 0 else "FAIL"}
    out["small_scale_oracle_and_permutation_parity"] = {
        "per_suite": small_parity,
        "canonical_boundary_divergences": boundary_divs,
        "total_divergences": total_small_divs,
        "status": "PASS" if total_small_divs == 0 else "FAIL",
    }

    # 3. Cardinality scaling: n in {10, 100, 1000, 5000, 10000} at B=16 across ALL 4 suites
    rng_card = random.Random(20261401)
    for sname, gen_fn in generators.items():
        print(f"[WPLUS] Cardinality scaling {sname} n in {{10,100,1000,5000,10000}}...", flush=True)
        for n_val in (10, 100, 1000, 5000, 10000):
            a_set, k_iv = gen_fn(rng_card, n_val, 16)
            rec = _measure_wplus_single(sname, a_set, k_iv, target_bit_length_B=16)
            if sname in ("WPLUS-PAIR", "WPLUS-NONE", "WPLUS-BOUNDARY"):
                assert rec["heap_operations"] > 0 and rec["cell_evaluations"] > 0, (
                    f"{sname} n={n_val} failed full-path execution invariant: {rec}"
                )
                assert rec["has_unitary_witness"] is False
            if sname == "WPLUS-PAIR":
                assert rec["e_pos"] is True and len(rec["witness_claim_ids"]) == 2
            elif sname == "WPLUS-NONE":
                assert rec["e_pos"] is False and rec["witness_claim_ids"] == []
            elif sname == "WPLUS-FAST":
                assert rec["has_unitary_witness"] is True and rec["e_pos"] is True and len(rec["witness_claim_ids"]) == 1
            out["cardinality_scaling_by_suite"][sname].append(rec)

    # 4. Rational bit-length scaling: B in {16, 64, 256, 1024} at fixed n=500 across ALL 4 suites
    rng_bits = random.Random(20261402)
    for sname, gen_fn in generators.items():
        print(f"[WPLUS] Bit-length scaling {sname} B in {{16,64,256,1024}} at n=500...", flush=True)
        for b_val in (16, 64, 256, 1024):
            a_set, k_iv = gen_fn(rng_bits, 500, b_val)
            rec = _measure_wplus_single(sname, a_set, k_iv, target_bit_length_B=b_val)
            assert rec["observed_effective_bit_length"] >= b_val, (
                f"{sname} B={b_val}: observed_effective_bit_length={rec['observed_effective_bit_length']} < {b_val}"
            )
            if sname in ("WPLUS-PAIR", "WPLUS-NONE", "WPLUS-BOUNDARY"):
                assert rec["heap_operations"] > 0 and rec["cell_evaluations"] > 0
            out["bit_length_scaling_by_suite"][sname].append(rec)

    out["rss_end"] = _get_rss_metrics()
    return out


def run_cpu_profiling(oracle_summary: dict[str, Any], wplus_summary: dict[str, Any]) -> dict[str, Any]:
    """Collect all CPU profiling metrics with honest RSS (C-04), full-path W+ (DEV7-B04), and honest framing (C-05)."""
    eng = ThothCognitiveEngine()
    rss_start = _get_rss_metrics()
    rss_start_mib = _bytes_to_mib_or_none(rss_start["working_set_bytes"])

    metrics: dict[str, Any] = {
        "engine_version": __version__,
        "contract_version": CONTRACT_VERSION,
        "scope_note": (
            "Pure symbolic M2-B CPU profiling only (zero PyTorch, zero GPU, zero Colab credits). "
            "Strictly separated from future M5 neural-cognitive evaluation. "
            "Finite benchmarks verify empirical timing and real telemetry; they do not replace mathematical asymptotic proofs."
        ),
        "environment": {
            "platform": platform.platform(),
            "python_version": sys.version.split()[0],
            "processor": platform.processor(),
            "cpu_count": os.cpu_count(),
            "torch_loaded": "torch" in sys.modules,
            "rss_measurement_method": rss_start["method"],
            "rss_unavailable_reason": rss_start["unavailable_reason"],
            "process_rss_start_mib": rss_start_mib,
            "process_rss_end_mib": None,
            "process_rss_delta_mib": None,
            "process_peak_rss_mib": _bytes_to_mib_or_none(rss_start["peak_working_set_bytes"]),
        },
        "metric_1_and_2_inference_latency_and_ram": {},
        "metric_3_and_4_scaling_by_intervals_n_m_historical_fast_and_full_wplus": {
            "wplus_fast_historical": wplus_summary["cardinality_scaling_by_suite"]["WPLUS-FAST"],
            "wplus_pair_full_path": wplus_summary["cardinality_scaling_by_suite"]["WPLUS-PAIR"],
            "wplus_none_full_path": wplus_summary["cardinality_scaling_by_suite"]["WPLUS-NONE"],
            "wplus_boundary_full_path": wplus_summary["cardinality_scaling_by_suite"]["WPLUS-BOUNDARY"],
            "wneg_greedy_cover": [],
        },
        "metric_5_scaling_by_rational_bit_length_B": {
            "wplus_pair_full_path": wplus_summary["bit_length_scaling_by_suite"]["WPLUS-PAIR"],
            "wplus_none_full_path": wplus_summary["bit_length_scaling_by_suite"]["WPLUS-NONE"],
            "wplus_fast_historical": wplus_summary["bit_length_scaling_by_suite"]["WPLUS-FAST"],
            "wneg_greedy_cover": [],
        },
        "metric_6_sqlite_retrieval_vs_in_memory_and_selective_subgraph": {
            "qualification_note": (
                "Measures ancestor-subgraph selectivity on a fixed 3-node causal chain embedded inside KBs of "
                "25, 100, and 250 propositions (unrelated background slots excluded by backward BFS). "
                "Visiting 3 fixed ancestor slots demonstrates selective pruning on this topology and does NOT "
                "prove global O(1) complexity for arbitrary DAGs (whose worst-case ancestor traversal is O(|V| + |E|))."
            ),
            "measurements": [],
        },
        "metric_7_diamond_memoization_on_vs_off": [],
        "metric_8_brute_force_oracle_concordance": {
            "prior_oracles_trials": oracle_summary["prior_oracles_trials"],
            "new_independent_oracles_trials": oracle_summary["new_independent_oracles_trials"],
            "total_trials": oracle_summary["total_oracle_trials"],
            "total_divergences": oracle_summary["total_divergences"],
            "per_oracle": {
                k: {
                    "independence_level": v["independence_level"],
                    "trials": v["trials"],
                    "divergences": v["divergences"],
                    "elapsed_ms": v["elapsed_ms"],
                }
                for k, v in oracle_summary["oracles"].items()
            },
        },
    }

    # --- Metrics 1 & 2: Inference wall time (p50, p95, mean) & peak tracemalloc Python heap across 4 workloads ---
    workloads: dict[str, Any] = {}
    p_s = _make_prop("Prof", "single")
    sn_s = CognitiveGraphSnapshot.build(head=SnapshotHead(1, "0" * 64, 1, T0), sources=[_make_src("s1")], propositions=[p_s], claims=[_make_claim("c1", p_s)], evidences=[_make_ev("e1", claim_id="c1")], justifications=[])
    workloads["single_boolean_slot"] = lambda: eng.evaluate_query(snapshot=sn_s, proposition_key=p_s.proposition_key, query_start_utc=T0, query_end_utc=T_END, query_target=QueryTargetSpec.for_boolean())

    ch_p = [_make_prop("Ch", f"p{i}") for i in range(6)]
    ch_c = [_make_claim(f"c{i}", ch_p[i]) for i in range(6)]
    ch_j = [_make_just(f"j{i}", ch_c[i], [PremiseSpec(ch_p[i - 1].proposition_key, {}, ClaimPolarity.AFFIRM)]) for i in range(1, 6)]
    sn_ch = CognitiveGraphSnapshot.build(head=SnapshotHead(1, "0" * 64, 1, T0), sources=[_make_src("s1")], propositions=ch_p, claims=ch_c, evidences=[_make_ev("e0", claim_id="c0")], justifications=ch_j)
    workloads["depth5_chain_dag"] = lambda: eng.evaluate_query(snapshot=sn_ch, proposition_key=ch_p[-1].proposition_key, query_start_utc=T0, query_end_utc=T_END, query_target=QueryTargetSpec.for_boolean())

    p_t = _make_prop("Tmp", "sensor")
    c_t = _make_claim("ct", p_t)
    t_evs = [_make_ev("et0", claim_id="ct")] + [
        _make_ev(f"ut{i}", "s2", stance=EvidenceStance.UNDERCUTS, target_ev="et0", scope=ScopeRecord.from_raw(domain="ops", qualifiers={}, valid_from=format_utc_rfc3339(BASE_DT + timedelta(minutes=i * 10)), valid_to=format_utc_rfc3339(BASE_DT + timedelta(minutes=i * 10 + 5))))
        for i in range(10)
    ]
    sn_t = CognitiveGraphSnapshot.build(head=SnapshotHead(1, "0" * 64, 1, T0), sources=[_make_src("s1"), _make_src("s2")], propositions=[p_t], claims=[c_t], evidences=t_evs, justifications=[])
    workloads["temporal_20_slices_undercuts"] = lambda: eng.evaluate_query(snapshot=sn_t, proposition_key=p_t.proposition_key, query_start_utc=T0, query_end_utc=T_END, query_target=QueryTargetSpec.for_boolean())

    hyps = [{"x": x, "y": y} for x in range(1, 10) for y in range(1, 10)]
    m_id = FiniteObservationModel("sum-grid-v1", "1.0.0", "grid_1_9", "lexicographic_tuple_asc", "2*(x+y)", hyps, lambda h: {"sum": h["x"] + h["y"]}, lambda h: 2 * (h["x"] + h["y"]))
    workloads["finite_identifiability_81_hyps"] = lambda: eng.evaluate_identifiability(model=m_id, observed_output={"sum": 10}, max_hypotheses=100)

    for name, fn in workloads.items():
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

    # --- W- Greedy Cover Scaling (m in {10, 100, 1000, 5000, 10000} and B in {16, 64, 256, 1024}) ---
    rng_sc = random.Random(20261111)
    for size in (10, 100, 1000, 5000, 10000):
        n_set, k_iv = _gen_wplus_fast(rng_sc, size, bit_len=16)
        tel_neg = OperationTelemetry()
        tracemalloc.start()
        t0 = time.perf_counter()
        cov, w_cov = greedy_neg_cover_mlogm(n_set, k_iv, telemetry=tel_neg)
        neg_ms = (time.perf_counter() - t0) * 1000.0
        _, neg_peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        mlog2m = max(size * math.log2(max(size, 2)), 1.0)
        metrics["metric_3_and_4_scaling_by_intervals_n_m_historical_fast_and_full_wplus"]["wneg_greedy_cover"].append({
            "m": size,
            "target_bit_length_B": 16,
            "observed_effective_bit_length": tel_neg.max_rational_bit_length,
            "covered": cov,
            "cover_witness_count": len(w_cov),
            "wall_time_ms": round(neg_ms, 4),
            "peak_tracemalloc_kib": round(neg_peak / 1024.0, 2),
            "rational_comparisons": tel_neg.rational_comparisons,
            "greedy_cover_steps": tel_neg.greedy_cover_steps,
            "ops_per_mlog2m": round((tel_neg.rational_comparisons + tel_neg.greedy_cover_steps) / mlog2m, 4),
        })

    rng_nb = random.Random(20261212)
    for b_bits in (16, 64, 256, 1024):
        n_set, k_iv = _gen_wplus_fast(rng_nb, 500, bit_len=b_bits)
        tel_n = OperationTelemetry()
        t0 = time.perf_counter()
        greedy_neg_cover_mlogm(n_set, k_iv, telemetry=tel_n)
        n_ms = (time.perf_counter() - t0) * 1000.0
        metrics["metric_5_scaling_by_rational_bit_length_B"]["wneg_greedy_cover"].append({
            "m": 500,
            "target_bit_length_B": b_bits,
            "observed_effective_bit_length": tel_n.max_rational_bit_length,
            "wall_time_ms": round(n_ms, 4),
            "rational_comparisons": tel_n.rational_comparisons,
            "greedy_cover_steps": tel_n.greedy_cover_steps,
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

            metrics["metric_6_sqlite_retrieval_vs_in_memory_and_selective_subgraph"]["measurements"].append({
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

    rss_end = _get_rss_metrics()
    rss_end_mib = _bytes_to_mib_or_none(rss_end["working_set_bytes"])
    metrics["environment"]["process_rss_end_mib"] = rss_end_mib
    metrics["environment"]["process_rss_delta_mib"] = (
        round(rss_end_mib - rss_start_mib, 3) if (rss_start_mib is not None and rss_end_mib is not None) else None
    )
    metrics["environment"]["process_peak_rss_mib"] = _bytes_to_mib_or_none(rss_end["peak_working_set_bytes"])
    return metrics


def main() -> int:
    parser = argparse.ArgumentParser(description="Run THOTH.ai M2-B DEV8 pure-CPU oracles, W+ full-path benchmarks, and profiling.")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for JSON evidence files.")
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    oracle_res = run_brute_force_oracles()
    oracle_path = args.out_dir / "oracle_results_m2b_dev8.json"
    oracle_path.write_text(json.dumps(oracle_res, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    wplus_res = run_wplus_full_path_benchmarks()
    wplus_path = args.out_dir / "wplus_full_path_benchmark_dev8.json"
    wplus_path.write_text(json.dumps(wplus_res, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    prof_res = run_cpu_profiling(oracle_res, wplus_res)
    prof_path = args.out_dir / "cpu_profiling_metrics_m2b_dev8.json"
    prof_path.write_text(json.dumps(prof_res, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(
        f"[M2-B DEV8 ORACLES] total_trials={oracle_res['total_oracle_trials']} "
        f"divergences={oracle_res['total_divergences']} status={oracle_res['overall_status']}"
    )
    print(
        f"[M2-B DEV8 WPLUS] small_parity={wplus_res['small_scale_oracle_and_permutation_parity']['status']} "
        f"rss_end_mib={prof_res['environment']['process_rss_end_mib']} "
        f"peak_rss_mib={prof_res['environment']['process_peak_rss_mib']}"
    )
    print(f"[M2-B DEV8 PROFILE] saved {oracle_path}, {wplus_path}, and {prof_path}")
    ok = (
        oracle_res["total_divergences"] == 0
        and wplus_res["small_scale_oracle_and_permutation_parity"]["total_divergences"] == 0
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
