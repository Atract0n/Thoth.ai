"""Deterministic F-09 regression suite for active mid-profiling cooperative RAM guardrail (0.7.0.dev6).

All tests use synthetic `psutil.virtual_memory()` samples without creating dangerous real RAM pressure.
Covers all 10 mandatory scenarios:
1. Initial insufficient free RAM (<= reserve) aborts before model/optimizer build.
2. Initial used RAM above normative limit before step 0 aborts before model/optimizer build.
3. Used RAM violation during profiling aborts cooperatively with ABORTED_RAM_GUARDRAIL & passed=False.
4. Delta RAM violation during profiling aborts cooperatively with ABORTED_RAM_GUARDRAIL & passed=False.
5. 250 ms background sampler detects violation without crashing secondary thread.
6. Background thread violation propagates cooperatively to main thread and aborts profiling.
7. Subsequent drop in RAM usage never erases the first recorded violation.
8. Zero new steps or optimizer updates occur after violation is detected at a safe checkpoint.
9. Cleanup stops monitoring thread, releases resources, and blocks T4 gate / progression / checkpoints.
10. Normal execution without violations passes; diagnostic CPU constrained mode never counts as normative EXP-N7 approval.
"""

from __future__ import annotations

import threading
import time
from types import SimpleNamespace
from unittest.mock import patch

import pytest
import torch

import metrics as metrics_mod
import profile_t4 as profile_mod
from metrics import (
    BYTES_PER_GIB,
    RamGuardrailViolationError,
    RamMonitor,
    RuntimeInsufficientFreeRamError,
    compute_normative_ram_limits,
)
from profile_t4 import (
    _run_timed_window,
    evaluate_exp_n7_t4_gate,
    run_exp_n7_cpu_smoke,
    run_exp_n7_t4_real,
)

pytestmark = pytest.mark.m2a_dev6_f09


def _vm(total_gib: float, available_gib: float) -> SimpleNamespace:
    return SimpleNamespace(
        total=int(round(total_gib * BYTES_PER_GIB)),
        available=int(round(available_gib * BYTES_PER_GIB)),
    )


def _active_ram_monitor_threads() -> list[threading.Thread]:
    return [t for t in threading.enumerate() if t.name == "thoth_ram_monitor" and t.is_alive()]


# 1. RAM inicial insuficiente
def test_f09_01_initial_insufficient_free_ram_aborts_before_model_and_optimizer_build() -> None:
    # Total=12.0 GiB -> reserve=max(1.5, 0.15*12)=1.8 GiB; avail=1.5 GiB <= 1.8 GiB -> abort before build
    with (
        patch.object(metrics_mod.psutil, "virtual_memory", return_value=_vm(12.0, 1.5)),
        patch.object(profile_mod, "ThothGPTModern") as mock_model,
        patch.object(torch.optim, "AdamW") as mock_opt,
    ):
        with pytest.raises(RuntimeInsufficientFreeRamError, match="RUNTIME_INSUFFICIENT_FREE_RAM"):
            _run_timed_window(
                variant="A-Nano-Byte",
                device=torch.device("cpu"),
                use_fp16_amp=False,
                sdpa_backend="math",
                batch_micro=1,
                grad_accumulation=1,
                seq_len=16,
                warmup_steps=1,
                measure_steps=2,
                seed=42,
                data_seed=20260712,
            )
        mock_model.assert_not_called()
        mock_opt.assert_not_called()
    assert _active_ram_monitor_threads() == []


# 2. RAM utilizada acima do limite antes do primeiro passo
def test_f09_02_initial_used_ram_above_limit_aborts_before_first_step() -> None:
    # Total=16.0 GiB -> reserve=2.4 GiB, max_allowed_used=min(12.8, 13.6)=12.8 GiB.
    # Avail=3.0 GiB (> reserve=2.4 GiB, so free RAM precheck passes), YET used=13.0 GiB > 12.8 GiB!
    reserve, _, max_used = compute_normative_ram_limits(ram_total_gb=16.0, ram_available_start_gb=3.0)
    assert reserve == pytest.approx(2.4)
    assert max_used == pytest.approx(12.8)

    with (
        patch.object(metrics_mod.psutil, "virtual_memory", return_value=_vm(16.0, 3.0)),
        patch.object(profile_mod, "ThothGPTModern") as mock_model,
        patch.object(torch.optim, "AdamW") as mock_opt,
    ):
        res = _run_timed_window(
            variant="A-Nano-Byte",
            device=torch.device("cpu"),
            use_fp16_amp=False,
            sdpa_backend="math",
            batch_micro=1,
            grad_accumulation=1,
            seq_len=16,
            warmup_steps=1,
            measure_steps=2,
            seed=42,
            data_seed=20260712,
        )
        mock_model.assert_not_called()
        mock_opt.assert_not_called()

    assert res["status"] == "ABORTED_RAM_GUARDRAIL"
    assert res["aborted_ram_guardrail"] is True
    assert res["passed"] is False
    assert res["model_built"] is False
    assert res["steps_completed_before_abort"] == 0
    assert res["optimizer_updates_before_abort"] == 0
    assert res["ram_violation"]["used_exceeded"] is True
    assert res["ram_safety"]["passed"] is False
    assert res["monitor_thread_stopped"] is True
    assert _active_ram_monitor_threads() == []


# 3. Violação de RAM utilizada durante a execução
def test_f09_03_used_ram_violation_during_profiling_aborts_cooperatively() -> None:
    # Total=16.0 GiB, avail_start=12.0 GiB -> reserve=2.4, max_delta=9.6, max_used=12.8.
    # Start used=4.0 GiB; mid-run spike to avail=3.0 GiB -> used=13.0 > 12.8 (delta=9.0 <= 9.6!).
    state = {"avail": 12.0}

    def fake_vm() -> SimpleNamespace:
        return _vm(16.0, state["avail"])

    orig_zero_grad = torch.optim.AdamW.zero_grad
    step_calls = {"n": 0}

    def spy_zero_grad(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        step_calls["n"] += 1
        if step_calls["n"] == 2:
            # Trigger pure RAM_used breach (13.0 > 12.8) while delta (9.0 <= 9.6) is still within limit
            state["avail"] = 3.0
        return orig_zero_grad(self, *args, **kwargs)

    with (
        patch.object(metrics_mod.psutil, "virtual_memory", side_effect=fake_vm),
        patch.object(torch.optim.AdamW, "zero_grad", spy_zero_grad),
    ):
        res = _run_timed_window(
            variant="A-Nano-Byte",
            device=torch.device("cpu"),
            use_fp16_amp=False,
            sdpa_backend="math",
            batch_micro=1,
            grad_accumulation=1,
            seq_len=16,
            warmup_steps=1,
            measure_steps=5,
            seed=42,
            data_seed=20260712,
        )

    assert res["status"] == "ABORTED_RAM_GUARDRAIL"
    assert res["aborted_ram_guardrail"] is True
    assert res["passed"] is False
    assert res["steps_completed_before_abort"] == 1
    assert res["ram_violation"]["used_exceeded"] is True
    assert res["ram_violation"]["delta_exceeded"] is False
    assert res["ram_safety"]["used_within_limit"] is False
    assert res["ram_safety"]["passed"] is False
    assert res["monitor_thread_stopped"] is True
    assert _active_ram_monitor_threads() == []


# 4. Violação do delta de RAM durante a execução
def test_f09_04_delta_ram_violation_during_profiling_aborts_cooperatively() -> None:
    # Total=6.0 GiB -> reserve=1.5 GiB, max_used=min(4.8, 4.5)=4.5 GiB.
    # Avail_start=3.5 GiB -> used_start=2.5 GiB, max_delta=3.5-1.5=2.0 GiB.
    # Mid-run spike to avail=1.3 GiB -> used=4.7 GiB, delta=2.2 GiB > 2.0 GiB (delta_exceeded=True!).
    state = {"avail": 3.5}

    def fake_vm() -> SimpleNamespace:
        return _vm(6.0, state["avail"])

    orig_zero_grad = torch.optim.AdamW.zero_grad
    step_calls = {"n": 0}

    def spy_zero_grad(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        step_calls["n"] += 1
        if step_calls["n"] == 2:
            state["avail"] = 1.3
        return orig_zero_grad(self, *args, **kwargs)

    with (
        patch.object(metrics_mod.psutil, "virtual_memory", side_effect=fake_vm),
        patch.object(torch.optim.AdamW, "zero_grad", spy_zero_grad),
    ):
        res = _run_timed_window(
            variant="A-Nano-Byte",
            device=torch.device("cpu"),
            use_fp16_amp=False,
            sdpa_backend="math",
            batch_micro=1,
            grad_accumulation=1,
            seq_len=16,
            warmup_steps=1,
            measure_steps=5,
            seed=42,
            data_seed=20260712,
        )

    assert res["status"] == "ABORTED_RAM_GUARDRAIL"
    assert res["aborted_ram_guardrail"] is True
    assert res["passed"] is False
    assert res["steps_completed_before_abort"] == 1
    assert res["ram_violation"]["delta_exceeded"] is True
    assert res["ram_safety"]["delta_within_limit"] is False
    assert res["ram_safety"]["passed"] is False
    assert res["monitor_thread_stopped"] is True
    assert _active_ram_monitor_threads() == []


# 5. Detecção pelo sampler de 250 ms (sem depender de exceção na thread secundária)
def test_f09_05_background_250ms_sampler_detects_violation_without_thread_crash() -> None:
    state = {"avail": 10.0}
    bg_exceptions: list[threading.ExceptHookArgs] = []
    orig_excepthook = threading.excepthook

    def capture_excepthook(args: threading.ExceptHookArgs) -> None:
        bg_exceptions.append(args)

    with patch.object(metrics_mod.psutil, "virtual_memory", side_effect=lambda: _vm(12.0, state["avail"])):
        threading.excepthook = capture_excepthook
        try:
            mon = RamMonitor(interval_seconds=0.25)
            mon.precheck()
            mon.start_background()
            assert mon.is_background_running is True
            assert mon.violation_detected is False

            # Trigger spike while background 250 ms thread is polling
            state["avail"] = 1.0  # used=11.0 > max_used=9.6
            deadline = time.monotonic() + 2.0
            while not mon.violation_detected and time.monotonic() < deadline:
                time.sleep(0.05)

            assert mon.violation_detected is True
            assert mon.first_violation is not None
            assert mon.first_violation.source == "background_250ms_sampler"
            assert mon.first_violation.code == "ABORTED_RAM_GUARDRAIL"
            assert mon.is_background_running is True  # thread stayed alive cleanly, no unhandled crash!
            assert bg_exceptions == []
        finally:
            mon.stop_background()
            threading.excepthook = orig_excepthook

    assert mon.is_background_running is False
    assert _active_ram_monitor_threads() == []


# 6. Propagação da violação da thread de monitoramento ao fluxo principal
def test_f09_06_background_violation_propagates_to_main_thread_and_aborts() -> None:
    state = {"avail": 10.0}
    with patch.object(metrics_mod.psutil, "virtual_memory", side_effect=lambda: _vm(12.0, state["avail"])):
        mon = RamMonitor(interval_seconds=0.05)
        mon.precheck()
        mon.start_background()
        try:
            state["avail"] = 1.0
            deadline = time.monotonic() + 2.0
            while not mon.violation_detected and time.monotonic() < deadline:
                time.sleep(0.02)
            assert mon.violation_detected is True
            # Now restore RAM to healthy level BEFORE main thread checks!
            # Propagation MUST still raise on the main thread from the latched background event!
            state["avail"] = 10.0
            with pytest.raises(RamGuardrailViolationError) as exc_info:
                mon.check_cooperative_abort(checkpoint="before_step", step_index=3, sample=False)
            assert exc_info.value.code == "ABORTED_RAM_GUARDRAIL"
            assert exc_info.value.violation.source == "background_250ms_sampler"
            assert exc_info.value.checkpoint == "before_step"
        finally:
            mon.stop_background()

    # Also verify end-to-end inside _run_timed_window when background sampler catches a transient spike
    state2 = {"avail": 10.0}
    orig_fwd = profile_mod.ThothGPTModern.forward
    fwd_count = {"n": 0}

    def slow_fwd_with_bg_spike(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        fwd_count["n"] += 1
        if fwd_count["n"] == 2:
            state2["avail"] = 1.0  # spike during forward pass
            time.sleep(0.15)       # let background sampler observe it
            state2["avail"] = 10.0 # drop BEFORE main thread reaches safe point!
        return orig_fwd(self, *args, **kwargs)

    with (
        patch.object(metrics_mod.psutil, "virtual_memory", side_effect=lambda: _vm(12.0, state2["avail"])),
        patch.object(profile_mod.ThothGPTModern, "forward", slow_fwd_with_bg_spike),
    ):
        res = _run_timed_window(
            variant="A-Nano-Byte",
            device=torch.device("cpu"),
            use_fp16_amp=False,
            sdpa_backend="math",
            batch_micro=1,
            grad_accumulation=1,
            seq_len=16,
            warmup_steps=1,
            measure_steps=5,
            seed=42,
            data_seed=20260712,
            ram_sample_interval_seconds=0.03,
        )

    assert res["status"] == "ABORTED_RAM_GUARDRAIL"
    assert res["passed"] is False
    assert res["ram_violation"]["source"] == "background_250ms_sampler"
    assert res["abort_checkpoint"] == "before_optimizer_step"
    assert res["optimizer_updates_before_abort"] == 1
    assert res["monitor_thread_stopped"] is True


# 7. Queda posterior do consumo sem apagar a violação registrada
def test_f09_07_ram_drop_after_spike_never_erases_recorded_violation() -> None:
    state = {"avail": 10.0}
    with patch.object(metrics_mod.psutil, "virtual_memory", side_effect=lambda: _vm(12.0, state["avail"])):
        mon = RamMonitor(interval_seconds=0.25)
        mon.precheck()

        # First spike violates limit
        state["avail"] = 1.5  # used=10.5 > max_used=9.6
        v1 = mon.sample_now(source="before_step", step_index=1)
        assert v1 is not None
        assert mon.violation_detected is True

        # RAM drops way back down (very healthy: 11.0 GiB free, 1.0 GiB used)
        state["avail"] = 11.0
        for step in range(2, 7):
            v_after = mon.sample_now(source="after_step", step_index=step)
            assert v_after == v1  # first violation strictly preserved!

        ev = mon.evaluate()
        assert ev.violation_detected is True
        assert ev.passed is False
        assert ev.first_violation is not None
        assert ev.first_violation["source"] == "before_step"
        assert ev.first_violation["step_index"] == 1
        assert ev.ram_used_peak_gb == pytest.approx(10.5)

        # Cooperative abort STILL fires on main thread even though current RAM is low
        with pytest.raises(RamGuardrailViolationError, match="ABORTED_RAM_GUARDRAIL"):
            mon.check_cooperative_abort(checkpoint="before_step", step_index=7, sample=True)


# 8. Ausência de novos passos ou atualizações após a detecção no ponto de controle
def test_f09_08_zero_new_steps_or_optimizer_updates_after_violation_at_safe_point() -> None:
    # grad_accumulation=2: trigger spike during step 1, micro_idx=0 ->
    # MUST abort at safe point before micro_idx=1 and NEVER run micro_idx=1, optimizer.step(), or step 2+!
    state = {"avail": 10.0}
    fwd_calls = {"n": 0}
    opt_step_calls = {"n": 0}
    orig_fwd = profile_mod.ThothGPTModern.forward
    orig_opt_step = torch.optim.AdamW.step

    def spy_fwd(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        fwd_calls["n"] += 1
        # Step 0 uses 2 microbatches (calls 1, 2). Step 1 micro 0 is call 3 -> inject breach right here!
        if fwd_calls["n"] == 3:
            state["avail"] = 1.0
        return orig_fwd(self, *args, **kwargs)

    def spy_opt_step(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        opt_step_calls["n"] += 1
        return orig_opt_step(self, *args, **kwargs)

    with (
        patch.object(metrics_mod.psutil, "virtual_memory", side_effect=lambda: _vm(12.0, state["avail"])),
        patch.object(profile_mod.ThothGPTModern, "forward", spy_fwd),
        patch.object(torch.optim.AdamW, "step", spy_opt_step),
    ):
        res = _run_timed_window(
            variant="A-Nano-Byte",
            device=torch.device("cpu"),
            use_fp16_amp=False,
            sdpa_backend="math",
            batch_micro=1,
            grad_accumulation=2,
            seq_len=16,
            warmup_steps=1,
            measure_steps=5,
            seed=42,
            data_seed=20260712,
        )

    assert res["status"] == "ABORTED_RAM_GUARDRAIL"
    assert res["passed"] is False
    # Exactly step 0 (2 forwards + 1 opt step) + step 1 micro 0 (1 forward = 3 total) ran;
    # micro 1 of step 1, opt step of step 1, and steps 2..5 NEVER executed!
    assert fwd_calls["n"] == 3
    assert opt_step_calls["n"] == 1
    assert res["steps_completed_before_abort"] == 1
    assert res["optimizer_updates_before_abort"] == 1
    assert res["abort_checkpoint"] == "before_microbatch"
    assert res["ram_violation"]["source"] in ("before_microbatch", "background_250ms_sampler")
    if res["ram_violation"]["source"] == "before_microbatch":
        assert res["ram_violation"]["step_index"] == 1
        assert res["ram_violation"]["micro_index"] == 1


# 9. Limpeza dos recursos após aborto e bloqueio de aprovação / avanço em EXP-N7 T4
def test_f09_09_cleanup_after_abort_and_exp_n7_t4_gate_blocks_progression() -> None:
    # A. Direct evaluate_exp_n7_t4_gate check when any window aborted by RAM guardrail
    sdpa_ok = {
        "fp32": {
            "math_available": True,
            "efficient_available": True,
            "max_abs_logits_diff": 1e-5,
            "max_abs_loss_diff": 1e-6,
            "within_tolerance": True,
        },
        "fp16_amp": {
            "math_available": True,
            "efficient_available": True,
            "max_abs_logits_diff": 1e-3,
            "max_abs_loss_diff": 1e-4,
            "within_tolerance": True,
        },
    }
    backends_aborted = {
        "efficient": {
            "available": True,
            "status": "ABORTED_RAM_GUARDRAIL",
            "aborted_ram_guardrail": True,
            "abort_reason": "synthetic breach at step 4",
            "passed": False,
        },
        "math": {"available": True, "passed": True},
    }
    gate = evaluate_exp_n7_t4_gate(sdpa_ok, backends_aborted, {"passed": True})
    assert gate["status"] == "ABORTED_RAM_GUARDRAIL"
    assert gate["overall_passed"] is False
    assert gate["passed"] is False
    assert gate["gate_checks"]["ram_guardrail_not_aborted"] is False

    # B. End-to-end run_exp_n7_t4_real propagation: abort on first window MUST stop progression
    # (never launches run2, dur2, math backend, or fp32_math_reference)
    window_calls: list[tuple[str, int]] = []

    def fake_window(**kwargs):  # type: ignore[no-untyped-def]
        window_calls.append((kwargs["sdpa_backend"], kwargs["step_offset"]))
        return {
            "status": "ABORTED_RAM_GUARDRAIL",
            "aborted_ram_guardrail": True,
            "abort_reason": "ABORTED_RAM_GUARDRAIL simulated at step 2",
            "passed": False,
            "monitor_thread_stopped": True,
        }

    with (
        patch.object(profile_mod, "probe_environment", return_value={"gpu": {"device_name": "Tesla T4"}}),
        patch.object(profile_mod, "probe_forced_sdpa_parity", return_value=sdpa_ok),
        patch.object(profile_mod, "_run_timed_window", side_effect=fake_window),
    ):
        t4_res = run_exp_n7_t4_real(variant="A-Nano-Byte", require_t4_sm75=False)

    assert len(window_calls) == 1  # Stopped immediately after run1 of efficient!
    assert t4_res["status"] == "ABORTED_RAM_GUARDRAIL"
    assert t4_res["overall_passed"] is False
    assert t4_res["passed"] is False
    assert t4_res["backends_fp16_amp"]["efficient"]["run2_100"] is None
    assert t4_res["backends_fp16_amp"]["efficient"]["dur2_300"] is None
    assert t4_res["backends_fp16_amp"]["math"]["status"] == "SKIPPED_AFTER_RAM_GUARDRAIL_ABORT"
    assert t4_res["fp32_math_reference"]["status"] == "SKIPPED_AFTER_RAM_GUARDRAIL_ABORT"
    assert _active_ram_monitor_threads() == []


# 10. Execução normal sem violações + modo diagnóstico CPU nunca conta como aprovação normativa de EXP-N7
def test_f09_10_normal_execution_passes_and_diagnostic_cpu_never_counts_as_normative_approval() -> None:
    # A. Clean normal execution under healthy synthetic RAM
    with patch.object(metrics_mod.psutil, "virtual_memory", return_value=_vm(16.0, 12.0)):
        res = _run_timed_window(
            variant="A-Nano-Byte",
            device=torch.device("cpu"),
            use_fp16_amp=False,
            sdpa_backend="math",
            batch_micro=1,
            grad_accumulation=1,
            seq_len=16,
            warmup_steps=1,
            measure_steps=3,
            seed=42,
            data_seed=20260712,
        )

    assert res["status"] == "PASSED"
    assert res["aborted_ram_guardrail"] is False
    assert res["ram_violation"] is None
    assert res["passed"] is True
    assert res["pipeline_executed_ok"] is True
    assert res["steps_completed_before_abort"] == 4
    assert res["optimizer_updates_before_abort"] == 4
    assert res["ram_safety"]["passed"] is True
    assert res["ram_safety"]["violation_detected"] is False
    assert res["monitor_thread_stopped"] is True
    assert _active_ram_monitor_threads() == []

    # B. Constrained diagnostic CPU smoke mode MUST NEVER report passed=True or normative approval!
    with patch.object(metrics_mod.psutil, "virtual_memory", return_value=_vm(12.0, 1.0)):
        diag = run_exp_n7_cpu_smoke(
            variant="A-Nano-Byte",
            seed=42,
            data_seed=20260712,
            allow_constrained_dev_host_smoke=True,
        )

    assert diag["diagnostic_constrained_host_mode"] is True
    assert diag["normative_exp_n7_approval"] is False
    assert diag["passed"] is False
    assert diag["window"]["passed"] is False
    assert diag["window"]["ram_safety"]["passed"] is False
    assert diag["pipeline_executed_ok"] is True
