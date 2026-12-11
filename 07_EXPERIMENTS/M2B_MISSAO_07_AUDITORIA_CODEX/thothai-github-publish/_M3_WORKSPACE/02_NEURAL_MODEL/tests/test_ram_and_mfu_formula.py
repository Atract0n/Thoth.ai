"""Etapa B: Conservative dynamic RAM inequalities, FLOPs_step_total, MFU_approx and throughput counters."""

from __future__ import annotations

import pytest

from metrics import (
    MEMORY_UNIT_LABEL,
    PEAK_TFLOPS_T4_FP16,
    PEAK_TFLOPS_T4_FP32,
    RuntimeInsufficientFreeRamError,
    StepThroughputCounters,
    check_initial_ram_precheck,
    compute_flops_and_mfu,
    compute_reserve_gb,
    evaluate_ram_safety,
)
from profile_t4 import run_exp_n7_cpu_smoke
from train import run_exp_n6a

pytestmark = pytest.mark.m2a_metrics


def test_conservative_dynamic_ram_reserve_precheck_and_both_inequalities() -> None:
    assert compute_reserve_gb(12.7) == pytest.approx(1.905)
    assert compute_reserve_gb(8.0) == pytest.approx(1.5)

    # Pre-check aborts with RUNTIME_INSUFFICIENT_FREE_RAM when available <= reserve
    with pytest.raises(RuntimeInsufficientFreeRamError, match="RUNTIME_INSUFFICIENT_FREE_RAM"):
        check_initial_ram_precheck(ram_total_gb=12.7, ram_available_start_gb=1.90)

    # Passing case (Colab 12.7 GiB host)
    ok = evaluate_ram_safety(
        ram_total_gb=12.7,
        ram_available_start_gb=10.0,
        ram_used_start_gb=2.7,
        ram_used_peak_gb=5.5,
        proc_rss_start_gb=0.6,
        proc_rss_peak_gb=2.1,
        sample_count=40,
    )
    assert ok.memory_unit == MEMORY_UNIT_LABEL
    assert ok.passed is True
    assert ok.delta_within_limit is True
    assert ok.used_within_limit is True
    assert ok.ram_delta_peak_gb == pytest.approx(2.8)
    assert ok.proc_rss_delta_peak_gb == pytest.approx(1.5)

    # Exceeding 80% total ceiling fails used_within_limit
    bad_used = evaluate_ram_safety(
        ram_total_gb=12.7,
        ram_available_start_gb=10.5,
        ram_used_start_gb=2.2,
        ram_used_peak_gb=10.3,  # > 0.80 * 12.7 = 10.16
    )
    assert bad_used.used_within_limit is False
    assert bad_used.passed is False

    # Exceeding delta ceiling (available_start - reserve) fails delta_within_limit
    bad_delta = evaluate_ram_safety(
        ram_total_gb=12.7,
        ram_available_start_gb=5.0,
        ram_used_start_gb=7.7,
        ram_used_peak_gb=10.9,  # delta=3.2 > 5.0 - 1.905 = 3.095
    )
    assert bad_delta.delta_within_limit is False
    assert bad_delta.passed is False


def test_official_flops_step_total_and_mfu_approx_reconciliation() -> None:
    # A-Nano-Subword, B_eff=32, T=512
    rep_sub = compute_flops_and_mfu(
        n_total=13_767_552,
        n_rmsnorm=4_992,
        n_other_non_matmul_trainable=0,
        n_matmul_total=13_762_560,
        b_eff=32,
        seq_len=512,
        n_layers=6,
        n_heads=6,
        d_head=64,
        sdpa_backend_executed="efficient",
        step_time_seconds=0.1,
        peak_tflops_ref=PEAK_TFLOPS_T4_FP16,
    )
    assert rep_sub.parametric_reconciled is True
    assert rep_sub.flops_linear_useful == 1_352_914_698_240
    assert rep_sub.flops_attention_causal_6x == 115_964_116_992
    assert rep_sub.flops_step_total_useful == 1_468_878_815_232
    assert rep_sub.mfu_approx == pytest.approx(1_468_878_815_232 / (0.1 * 65.0e12))
    assert "FP32" in rep_sub.mfu_approximation_note
    assert "~7x" in rep_sub.backend_attention_work_note

    # A-Nano-Byte, B_eff=32, T=512
    rep_byte = compute_flops_and_mfu(
        n_total=10_721_664,
        n_rmsnorm=4_992,
        n_other_non_matmul_trainable=0,
        n_matmul_total=10_716_672,
        b_eff=32,
        seq_len=512,
        n_layers=6,
        n_heads=6,
        d_head=64,
        sdpa_backend_executed="math",
        step_time_seconds=0.5,
        peak_tflops_ref=PEAK_TFLOPS_T4_FP32,
    )
    assert rep_byte.flops_linear_useful == 1_053_491_724_288
    assert rep_byte.flops_step_total_useful == 1_169_455_841_280
    assert "12x" in rep_byte.backend_attention_work_note

    # Broken reconciliation MUST raise ValueError
    with pytest.raises(ValueError, match="Parametric reconciliation failed"):
        compute_flops_and_mfu(
            n_total=13_767_552,
            n_rmsnorm=4_992,
            n_other_non_matmul_trainable=0,
            n_matmul_total=13_767_552,  # incorrectly includes RMSNorm!
            b_eff=32,
            seq_len=512,
            n_layers=6,
            n_heads=6,
            d_head=64,
            sdpa_backend_executed="math",
        )


def test_throughput_counters_separate_compute_steps_from_effective_optimizer_updates() -> None:
    """Audit Adjustment #3: compute tokens/s must not be conflated with effective optimizer updates."""
    c = StepThroughputCounters()
    c.record_step(tokens_in_step=1024, optimizer_updated=True, step_wall_seconds=0.10)
    c.record_step(tokens_in_step=1024, optimizer_updated=False, step_wall_seconds=0.10)
    c.record_step(tokens_in_step=1024, optimizer_updated=False, step_wall_seconds=0.10)
    c.record_step(tokens_in_step=1024, optimizer_updated=True, step_wall_seconds=0.10)

    d = c.to_dict()
    assert d["attempted_steps"] == 4
    assert d["effective_optimizer_steps"] == 2
    assert d["skipped_steps"] == 2
    assert d["max_consecutive_skipped_steps"] == 2
    assert d["tokens_processed_attempted"] == 4096
    assert d["tokens_processed_effective"] == 2048
    assert d["effective_update_ratio"] == pytest.approx(0.5)
    assert d["compute_tokens_per_sec"] == pytest.approx(4096 / 0.40)
    assert d["effective_tokens_per_sec"] == pytest.approx(2048 / 0.40)


def test_exp_n6a_refuses_cpu_emulation_without_real_cuda() -> None:
    with pytest.raises(RuntimeError, match="requires a real CUDA GPU"):
        _ = run_exp_n6a(variant="A-Nano-Byte", device="cpu")


def test_exp_n7_cpu_smoke_enforces_ram_guardrail_and_runs_timing_pipeline() -> None:
    """Verify strict fail-closed RAM precheck on constrained hosts AND full CPU smoke telemetry."""
    import psutil
    from metrics import BYTES_PER_GIB

    vm = psutil.virtual_memory()
    avail_gb = vm.available / BYTES_PER_GIB
    reserve_gb = compute_reserve_gb(vm.total / BYTES_PER_GIB)

    if avail_gb <= reserve_gb:
        # On a genuinely RAM-constrained dev host, default strict mode MUST abort fail-closed!
        with pytest.raises(RuntimeInsufficientFreeRamError, match="RUNTIME_INSUFFICIENT_FREE_RAM"):
            _ = run_exp_n7_cpu_smoke(variant="A-Nano-Byte", seed=42, data_seed=20260712)
        # Diagnostic smoke mode still reports truthful unweakened ram_safety while validating pipeline
        rep = run_exp_n7_cpu_smoke(
            variant="A-Nano-Byte",
            seed=42,
            data_seed=20260712,
            allow_constrained_dev_host_smoke=True,
        )
        assert rep["window"]["ram_precheck_status"].startswith("CONSTRAINED_DEV_HOST")
        assert rep["pipeline_executed_ok"] is True
    else:
        rep = run_exp_n7_cpu_smoke(variant="A-Nano-Byte", seed=42, data_seed=20260712)
        assert rep["window"]["ram_precheck_status"] == "PASSED"
        assert rep["passed"] is True
        assert rep["window"]["ram_safety"]["passed"] is True

    assert rep["execution_layer"] == "CPU_AUTOMATED"
    assert rep["window"]["oom_events"] == 0
    assert rep["window"]["flops_and_mfu"]["parametric_reconciled"] is True
    assert rep["window"]["ram_safety"]["sample_count"] >= 12
    assert rep["window"]["throughput_counters"]["attempted_steps"] == 10
    assert rep["window"]["throughput_counters"]["effective_optimizer_steps"] == 10
