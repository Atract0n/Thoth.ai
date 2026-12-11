"""Hardware probe, forced SDPA check, and EXP-N7 profiler (CPU smoke + real NVIDIA T4 sm_75).

Private and proprietary (D-019). Strictly synthetic data only (zero real corpus).
Implements B04, REV7.1 (M3-R4, M1-R5, REC-01) and Audit Operational Adjustments #1, #3, #4, #5.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import psutil
import safetensors
import torch
from torch.nn.attention import SDPBackend, sdpa_kernel

from thoth_neural import __contract_version__, __version__
from thoth_neural.batches import DEFAULT_MARKOV_SPEC, SyntheticBatchGenerator
from thoth_neural.config import ALLOWED_M2A_VARIANTS, config_for_variant
from thoth_neural.layers import SDPABackendName, SDPABackendUnavailableError
from thoth_neural.model import ThothGPTModern

from metrics import (
    BYTES_PER_GIB,
    MEMORY_UNIT_LABEL,
    PEAK_TFLOPS_T4_FP16,
    PEAK_TFLOPS_T4_FP32,
    RamMonitor,
    StepThroughputCounters,
    compute_flops_and_mfu,
    now_perf,
    percentile_summary,
)
from train import cosine_lr_with_warmup


def _run_nvidia_smi() -> str | None:
    try:
        proc = subprocess.run(
            ["nvidia-smi"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        if proc.returncode == 0:
            return proc.stdout.strip()
        return f"nvidia-smi exited with code {proc.returncode}: {proc.stderr.strip()}"
    except FileNotFoundError:
        return None
    except Exception as exc:
        return f"nvidia-smi error: {exc}"


_NON_T4_GPU_MARKERS: tuple[str, ...] = (
    "RTX",
    "GTX",
    "QUADRO",
    "T400",
    "T4G",
    "L4",
    "L40",
    "V100",
    "A100",
    "A10",
    "H100",
    "P100",
    "P4",
    "K80",
)


def is_nvidia_t4_device_name(name: str | None) -> bool:
    """Return True strictly for genuine NVIDIA Tesla T4 / NVIDIA T4 device identifiers (F-08)."""
    if not name or not isinstance(name, str):
        return False
    u = name.strip().upper()
    if any(re.search(rf"(?:^|[\s_-]){marker}(?:$|[\s_-])", u) for marker in _NON_T4_GPU_MARKERS):
        return False
    has_vendor_or_family = ("TESLA" in u) or ("NVIDIA" in u)
    has_t4_token = bool(re.search(r"(?:^|[\s_-])T4(?:$|[\s_-])", u))
    return has_vendor_or_family and has_t4_token


def validate_t4_sm75_requirement(gpu_info: dict[str, Any]) -> None:
    """Enforce simultaneous CUDA availability, NVIDIA T4 identity, and sm_75 capability (F-08)."""
    cuda_available = bool(gpu_info.get("cuda_available", False))
    dev_name = gpu_info.get("device_name")
    raw_cap = gpu_info.get("device_capability")
    cap_tuple = tuple(raw_cap) if isinstance(raw_cap, (list, tuple)) else ()

    if not cuda_available:
        raise RuntimeError(
            "T4_VALIDATION_FAILED: CUDA is unavailable "
            f"(device_name={dev_name!r}, device_capability={raw_cap!r}, reason=CUDA_UNAVAILABLE)."
        )
    if not is_nvidia_t4_device_name(dev_name):
        raise RuntimeError(
            "T4_VALIDATION_FAILED: Detected GPU is not an NVIDIA T4 "
            f"(device_name={dev_name!r}, device_capability={raw_cap!r}, reason=DEVICE_NOT_NVIDIA_T4)."
        )
    if cap_tuple != (7, 5):
        raise RuntimeError(
            "T4_VALIDATION_FAILED: NVIDIA T4 requires Compute Capability (7, 5) [sm_75] "
            f"(device_name={dev_name!r}, device_capability={raw_cap!r}, expected=[7, 5], "
            "reason=COMPUTE_CAPABILITY_NOT_SM75)."
        )


def probe_environment(*, require_t4_sm75: bool = False) -> dict[str, Any]:
    """Capture real runtime hardware/software fingerprint without assumptions."""
    vm = psutil.virtual_memory()
    cuda_available = bool(torch.cuda.is_available())
    gpu_info: dict[str, Any] = {
        "cuda_available": cuda_available,
        "torch_cuda_version": torch.version.cuda,
        "cudnn_version": (
            torch.backends.cudnn.version() if torch.backends.cudnn.is_available() else None
        ),
        "device_count": torch.cuda.device_count() if cuda_available else 0,
        "device_name": None,
        "device_capability": None,
        "is_sm75": False,
        "is_t4_name": False,
        "vram_total_gb": None,
        "bf16_native_supported": False,
        "flash_attention_forced_available": False,
    }

    if cuda_available:
        props = torch.cuda.get_device_properties(0)
        cap = torch.cuda.get_device_capability(0)
        gpu_info["device_name"] = props.name
        gpu_info["device_capability"] = list(cap)
        gpu_info["is_sm75"] = cap == (7, 5)
        gpu_info["is_t4_name"] = is_nvidia_t4_device_name(props.name)
        gpu_info["vram_total_gb"] = props.total_memory / BYTES_PER_GIB
        try:
            gpu_info["bf16_native_supported"] = bool(
                torch.cuda.is_bf16_supported(including_emulation=False)
            )
        except TypeError:
            # Older PyTorch without including_emulation kwarg: sm_75 never has native bf16
            gpu_info["bf16_native_supported"] = bool(cap >= (8, 0))

        # Explicitly probe FlashAttention-2 (expected False on sm_75)
        q = torch.randn(1, 6, 16, 64, device="cuda", dtype=torch.float16)
        try:
            with sdpa_kernel([SDPBackend.FLASH_ATTENTION]):
                _ = torch.nn.functional.scaled_dot_product_attention(q, q, q, is_causal=True)
            gpu_info["flash_attention_forced_available"] = True
        except RuntimeError:
            gpu_info["flash_attention_forced_available"] = False

    report: dict[str, Any] = {
        "package_version": __version__,
        "contract_version": __contract_version__,
        "python_version": sys.version,
        "platform": platform.platform(),
        "cpu_count_logical": os.cpu_count(),
        "torch_version": torch.__version__,
        "psutil_version": psutil.__version__,
        "safetensors_version": safetensors.__version__,
        "memory_unit": MEMORY_UNIT_LABEL,
        "ram_total_gb": vm.total / BYTES_PER_GIB,
        "ram_available_gb": vm.available / BYTES_PER_GIB,
        "gpu": gpu_info,
        "nvidia_smi": _run_nvidia_smi(),
    }

    if require_t4_sm75:
        validate_t4_sm75_requirement(gpu_info)
    return report


def probe_forced_sdpa_parity(
    *,
    variant: str,
    device: str,
    seed: int = 42,
    data_seed: int = 20260712,
    seq_len: int = 64,
) -> dict[str, Any]:
    """Explicitly test forced single-backend EFFICIENT_ATTENTION vs MATH without silent fallback."""
    dev = torch.device(device)
    cfg = config_for_variant(variant, seed=seed, dropout=0.0)
    model = ThothGPTModern(cfg).to(dev)
    model.eval()

    gen = SyntheticBatchGenerator(vocab_size=cfg.vocab_size, data_seed=data_seed)
    batch = gen.uniform_non_special(batch_size=2, seq_len=seq_len).to_device(dev)

    results: dict[str, Any] = {
        "variant": variant,
        "device": str(dev),
        "batch_raw_seq_sha256": batch.raw_seq_sha256,
        "fp32": {},
        "fp16_amp": None,
    }

    # --- FP32 probe ---
    with torch.no_grad():
        math_logits_32, math_loss_32 = model(
            batch.input_ids, batch.targets, sdpa_backend="math"
        )
    assert math_loss_32 is not None
    eff_32_avail = False
    eff_32_err: str | None = None
    eff_logits_32: torch.Tensor | None = None
    eff_loss_32: torch.Tensor | None = None
    try:
        with torch.no_grad():
            eff_logits_32, eff_loss_32 = model(
                batch.input_ids, batch.targets, sdpa_backend="efficient"
            )
        eff_32_avail = True
    except SDPABackendUnavailableError as exc:
        eff_32_err = str(exc)

    fp32_info: dict[str, Any] = {
        "math_available": True,
        "efficient_available": eff_32_avail,
        "efficient_unavailable_reason": eff_32_err,
    }
    if eff_32_avail and eff_logits_32 is not None and eff_loss_32 is not None:
        max_logit_diff = float((eff_logits_32 - math_logits_32).abs().max().item())
        max_loss_diff = abs(float(eff_loss_32.item()) - float(math_loss_32.item()))
        fp32_info["max_abs_logits_diff"] = max_logit_diff
        fp32_info["max_abs_loss_diff"] = max_loss_diff
        fp32_info["within_tolerance"] = (max_logit_diff <= 1e-4) and (max_loss_diff <= 1e-5)
    results["fp32"] = fp32_info

    # --- FP16 AMP probe (CUDA only) ---
    if dev.type == "cuda":
        with torch.no_grad(), torch.amp.autocast("cuda", dtype=torch.float16, enabled=True):
            math_logits_16, math_loss_16 = model(
                batch.input_ids, batch.targets, sdpa_backend="math"
            )
        assert math_loss_16 is not None
        eff_16_avail = False
        eff_16_err: str | None = None
        eff_logits_16: torch.Tensor | None = None
        eff_loss_16: torch.Tensor | None = None
        try:
            with torch.no_grad(), torch.amp.autocast("cuda", dtype=torch.float16, enabled=True):
                eff_logits_16, eff_loss_16 = model(
                    batch.input_ids, batch.targets, sdpa_backend="efficient"
                )
            eff_16_avail = True
        except SDPABackendUnavailableError as exc:
            eff_16_err = str(exc)

        fp16_info: dict[str, Any] = {
            "math_available": True,
            "efficient_available": eff_16_avail,
            "efficient_unavailable_reason": eff_16_err,
        }
        if eff_16_avail and eff_logits_16 is not None and eff_loss_16 is not None:
            max_logit_diff_16 = float((eff_logits_16 - math_logits_16).abs().max().item())
            max_loss_diff_16 = abs(float(eff_loss_16.item()) - float(math_loss_16.item()))
            fp16_info["max_abs_logits_diff"] = max_logit_diff_16
            fp16_info["max_abs_loss_diff"] = max_loss_diff_16
            fp16_info["within_tolerance"] = (max_logit_diff_16 <= 2e-2) and (
                max_loss_diff_16 <= 5e-3
            )
        results["fp16_amp"] = fp16_info

    return results


def _run_timed_window(
    *,
    variant: str,
    device: torch.device,
    use_fp16_amp: bool,
    sdpa_backend: SDPABackendName,
    batch_micro: int,
    grad_accumulation: int,
    seq_len: int,
    warmup_steps: int,
    measure_steps: int,
    seed: int,
    data_seed: int,
    step_offset: int = 0,
    peak_tflops_ref: float | None = None,
    allow_constrained_dev_host_smoke: bool = False,
) -> dict[str, Any]:
    """Run one warmup + measured window with 4 Hz RAM monitor and exact CUDA synchronization."""
    monitor = RamMonitor(interval_seconds=0.25)
    precheck_status = "PASSED"
    precheck_note: str | None = None
    try:
        monitor.precheck()
    except Exception as exc:
        if allow_constrained_dev_host_smoke and device.type == "cpu":
            precheck_status = "CONSTRAINED_DEV_HOST_WOULD_ABORT_RUNTIME_INSUFFICIENT_FREE_RAM"
            precheck_note = str(exc)
        else:
            raise

    cfg = config_for_variant(variant, seed=seed, dropout=0.0)
    model = ThothGPTModern(cfg).to(device)
    audit = model.parameter_audit()
    optimizer = torch.optim.AdamW(
        model.build_adamw_param_groups(weight_decay=0.1),
        lr=3e-4,
        betas=(0.9, 0.95),
        eps=1e-8,
    )
    scaler = torch.amp.GradScaler("cuda", enabled=use_fp16_amp)
    gen = SyntheticBatchGenerator(
        vocab_size=cfg.vocab_size, data_seed=data_seed, markov_spec=DEFAULT_MARKOV_SPEC
    )

    b_eff = batch_micro * grad_accumulation
    tokens_per_step = b_eff * seq_len
    total_steps = warmup_steps + measure_steps
    counters = StepThroughputCounters()
    step_wall_ms: list[float] = []
    step_cuda_ms: list[float] = []
    batch_hash_chain = hashlib.sha256()

    monitor.sample_now()
    monitor.start_background()
    vram_alloc_peak_gb: float | None = None
    vram_res_peak_gb: float | None = None
    oom_events = 0

    try:
        model.train()
        for local_step in range(total_steps):
            lr_now = cosine_lr_with_warmup(
                local_step,
                peak_lr=3e-4,
                min_lr=3e-5,
                warmup_steps=min(20, total_steps),
                total_steps=total_steps,
            )
            for pg in optimizer.param_groups:
                pg["lr"] = lr_now

            is_measured = local_step >= warmup_steps
            if local_step == warmup_steps and device.type == "cuda":
                torch.cuda.synchronize(device)
                torch.cuda.reset_peak_memory_stats(device)

            if device.type == "cuda":
                torch.cuda.synchronize(device)
                ev_start = torch.cuda.Event(enable_timing=True)
                ev_end = torch.cuda.Event(enable_timing=True)
                ev_start.record()

            t0 = now_perf()
            optimizer.zero_grad(set_to_none=True)

            for micro_idx in range(grad_accumulation):
                stream_idx = step_offset + local_step * grad_accumulation + micro_idx
                b_cpu = gen.structured_markov_stream(
                    step_idx=stream_idx, batch_size=batch_micro, seq_len=seq_len
                )
                if is_measured:
                    batch_hash_chain.update(b_cpu.raw_seq_sha256.encode("ascii"))
                b_dev = b_cpu.to_device(device)

                with torch.amp.autocast(
                    device_type=device.type if device.type in ("cuda", "cpu") else "cpu",
                    dtype=torch.float16,
                    enabled=use_fp16_amp,
                ):
                    _, loss = model(
                        b_dev.input_ids, b_dev.targets, sdpa_backend=sdpa_backend
                    )
                assert loss is not None
                scaled_loss = loss / float(grad_accumulation)
                scaler.scale(scaled_loss).backward()

            if use_fp16_amp:
                scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            scale_before = float(scaler.get_scale()) if use_fp16_amp else 1.0
            scaler.step(optimizer)
            scaler.update()
            scale_after = float(scaler.get_scale()) if use_fp16_amp else 1.0
            updated = (not use_fp16_amp) or (scale_after >= scale_before)

            if device.type == "cuda":
                ev_end.record()
                torch.cuda.synchronize(device)
                cuda_ms = float(ev_start.elapsed_time(ev_end))
            else:
                cuda_ms = None

            dt = now_perf() - t0
            monitor.sample_now()

            if is_measured:
                counters.record_step(
                    tokens_in_step=tokens_per_step,
                    optimizer_updated=updated,
                    step_wall_seconds=dt,
                )
                step_wall_ms.append(dt * 1000.0)
                if cuda_ms is not None:
                    step_cuda_ms.append(cuda_ms)

        if device.type == "cuda":
            torch.cuda.synchronize(device)
            vram_alloc_peak_gb = torch.cuda.max_memory_allocated(device) / BYTES_PER_GIB
            vram_res_peak_gb = torch.cuda.max_memory_reserved(device) / BYTES_PER_GIB
    except torch.OutOfMemoryError:
        oom_events += 1
        raise
    finally:
        monitor.stop_background()

    ram_eval = monitor.evaluate()
    wall_summary_ms = percentile_summary(step_wall_ms)
    median_step_s = wall_summary_ms["p50_median"] / 1000.0
    mean_step_s = wall_summary_ms["mean"] / 1000.0

    flops_mfu = compute_flops_and_mfu(
        n_total=audit.n_total,
        n_rmsnorm=audit.n_rmsnorm,
        n_other_non_matmul_trainable=audit.n_other_non_matmul_trainable,
        n_matmul_total=audit.n_matmul_total,
        b_eff=b_eff,
        seq_len=seq_len,
        n_layers=cfg.n_layers,
        n_heads=cfg.n_heads,
        d_head=cfg.d_head,
        sdpa_backend_executed=sdpa_backend,
        step_time_seconds=median_step_s,
        peak_tflops_ref=peak_tflops_ref,
    )

    return {
        "variant": variant,
        "device": str(device),
        "use_fp16_amp": use_fp16_amp,
        "sdpa_backend_forced": sdpa_backend,
        "batch_micro": batch_micro,
        "grad_accumulation": grad_accumulation,
        "b_eff": b_eff,
        "seq_len": seq_len,
        "warmup_steps": warmup_steps,
        "measure_steps": measure_steps,
        "measured_batches_chain_sha256": batch_hash_chain.hexdigest().upper(),
        "oom_events": oom_events,
        "wall_ms_per_step": wall_summary_ms,
        "cuda_event_ms_per_step": percentile_summary(step_cuda_ms) if step_cuda_ms else None,
        "median_compute_tokens_per_sec": tokens_per_step / median_step_s,
        "mean_compute_tokens_per_sec": tokens_per_step / mean_step_s,
        "throughput_counters": counters.to_dict(),
        "ram_precheck_status": precheck_status,
        "ram_precheck_note": precheck_note,
        "ram_safety": ram_eval.to_dict(),
        "vram": {
            "memory_unit": MEMORY_UNIT_LABEL,
            "vram_allocated_peak_gb": vram_alloc_peak_gb,
            "vram_reserved_peak_gb": vram_res_peak_gb,
        },
        "flops_and_mfu": flops_mfu.to_dict(),
        "pipeline_executed_ok": (oom_events == 0) and flops_mfu.parametric_reconciled,
        "passed": (oom_events == 0) and ram_eval.passed and flops_mfu.parametric_reconciled,
    }


def run_exp_n7_cpu_smoke(
    *,
    variant: str,
    seed: int = 42,
    data_seed: int = 20260712,
    allow_constrained_dev_host_smoke: bool = False,
) -> dict[str, Any]:
    """Execute EXP-N7 CPU baseline smoke (B_eff=2, T=128, warmup=2, measure=10, forced MATH)."""
    env = probe_environment(require_t4_sm75=False)
    sdpa_parity = probe_forced_sdpa_parity(variant=variant, device="cpu", seed=seed, data_seed=data_seed)
    window = _run_timed_window(
        variant=variant,
        device=torch.device("cpu"),
        use_fp16_amp=False,
        sdpa_backend="math",
        batch_micro=2,
        grad_accumulation=1,
        seq_len=128,
        warmup_steps=2,
        measure_steps=10,
        seed=seed,
        data_seed=data_seed,
        peak_tflops_ref=None,  # No GPU peak reference on CPU
        allow_constrained_dev_host_smoke=allow_constrained_dev_host_smoke,
    )
    return {
        "experiment_id": "EXP-N7-CPU-SMOKE",
        "execution_layer": "CPU_AUTOMATED",
        "note": "CPU smoke baseline only. Does NOT substitute real NVIDIA T4 (sm_75) GPU validation.",
        "variant": variant,
        "environment": env,
        "sdpa_probe": sdpa_parity,
        "window": window,
        "pipeline_executed_ok": bool(
            window["pipeline_executed_ok"] and sdpa_parity["fp32"]["math_available"]
        ),
        "passed": bool(window["passed"] and sdpa_parity["fp32"]["math_available"]),
    }


def evaluate_exp_n7_t4_gate(
    sdpa_parity: dict[str, Any],
    backends_results: dict[str, Any],
    fp32_ref: dict[str, Any],
) -> dict[str, Any]:
    """Fail-closed EXP-N7 T4 approval gate (F-02).

    Requires:
    - Real availability AND passing execution of BOTH MATH and EFFICIENT_ATTENTION;
    - FP32 SDPA parity approved (logits <= 1e-4, loss <= 1e-5);
    - FP16 AMP SDPA parity approved (logits <= 2e-2, loss <= 5e-3);
    - FP32 reference profiling window passed;
    - Explicit BLOCKED_BACKEND_UNAVAILABLE status with passed=False if either backend is unavailable.
    """
    math_res = backends_results.get("math") or {}
    eff_res = backends_results.get("efficient") or {}

    math_available = bool(math_res.get("available", False))
    efficient_available = bool(eff_res.get("available", False))
    math_executed_passed = math_available and bool(math_res.get("passed", False))
    efficient_executed_passed = efficient_available and bool(eff_res.get("passed", False))
    fp32_ref_passed = bool(fp32_ref.get("passed", False))

    fp32_p = sdpa_parity.get("fp32") or {}
    fp32_logits_diff = fp32_p.get("max_abs_logits_diff")
    fp32_loss_diff = fp32_p.get("max_abs_loss_diff")
    fp32_parity_passed = bool(
        fp32_p.get("math_available") is True
        and fp32_p.get("efficient_available") is True
        and fp32_logits_diff is not None
        and fp32_loss_diff is not None
        and float(fp32_logits_diff) <= 1e-4
        and float(fp32_loss_diff) <= 1e-5
        and fp32_p.get("within_tolerance") is True
    )

    fp16_p = sdpa_parity.get("fp16_amp") or {}
    fp16_logits_diff = fp16_p.get("max_abs_logits_diff")
    fp16_loss_diff = fp16_p.get("max_abs_loss_diff")
    fp16_parity_passed = bool(
        fp16_p.get("math_available") is True
        and fp16_p.get("efficient_available") is True
        and fp16_logits_diff is not None
        and fp16_loss_diff is not None
        and float(fp16_logits_diff) <= 2e-2
        and float(fp16_loss_diff) <= 5e-3
        and fp16_p.get("within_tolerance") is True
    )

    gate_checks = {
        "math_backend_available": math_available,
        "efficient_backend_available": efficient_available,
        "math_backend_executed_and_passed": math_executed_passed,
        "efficient_backend_executed_and_passed": efficient_executed_passed,
        "fp32_reference_window_passed": fp32_ref_passed,
        "fp32_sdpa_parity_passed": fp32_parity_passed,
        "fp16_sdpa_parity_passed": fp16_parity_passed,
    }

    if not (math_available and efficient_available):
        missing: list[str] = []
        if not efficient_available:
            missing.append(
                f"EFFICIENT_ATTENTION ({eff_res.get('unavailable_reason') or 'unavailable'})"
            )
        if not math_available:
            missing.append(f"MATH ({math_res.get('unavailable_reason') or 'unavailable'})")
        return {
            "status": "BLOCKED_BACKEND_UNAVAILABLE",
            "overall_passed": False,
            "passed": False,
            "blocking_reason": (
                "Required T4 SDPA backend(s) unavailable (fail-closed; no silent fallback): "
                + "; ".join(missing)
            ),
            "gate_checks": gate_checks,
        }

    overall_passed = all(gate_checks.values())
    if overall_passed:
        return {
            "status": "PASSED",
            "overall_passed": True,
            "passed": True,
            "blocking_reason": None,
            "gate_checks": gate_checks,
        }

    failed_keys = [k for k, v in gate_checks.items() if not v]
    return {
        "status": "FAILED",
        "overall_passed": False,
        "passed": False,
        "blocking_reason": f"EXP-N7 T4 gate failed checks: {', '.join(failed_keys)}",
        "gate_checks": gate_checks,
    }


def run_exp_n7_t4_real(
    *,
    variant: str,
    batch_micro: int = 8,
    grad_accumulation: int = 4,
    seq_len: int = 512,
    warmup_steps: int = 20,
    measure_steps_1: int = 100,
    measure_steps_2: int = 300,
    seed: int = 42,
    data_seed: int = 20260712,
    require_t4_sm75: bool = True,
) -> dict[str, Any]:
    """Execute full EXP-N7 profiling on real NVIDIA T4 (sm_75) GPU."""
    env = probe_environment(require_t4_sm75=require_t4_sm75)
    sdpa_parity = probe_forced_sdpa_parity(
        variant=variant, device="cuda", seed=seed, data_seed=data_seed
    )

    backends_results: dict[str, Any] = {}
    for backend_name in ("efficient", "math"):
        b_literal: SDPABackendName = backend_name  # type: ignore[assignment]
        try:
            run1 = _run_timed_window(
                variant=variant,
                device=torch.device("cuda"),
                use_fp16_amp=True,
                sdpa_backend=b_literal,
                batch_micro=batch_micro,
                grad_accumulation=grad_accumulation,
                seq_len=seq_len,
                warmup_steps=warmup_steps,
                measure_steps=measure_steps_1,
                seed=seed,
                data_seed=data_seed,
                step_offset=0,
                peak_tflops_ref=PEAK_TFLOPS_T4_FP16,
            )
            run2 = _run_timed_window(
                variant=variant,
                device=torch.device("cuda"),
                use_fp16_amp=True,
                sdpa_backend=b_literal,
                batch_micro=batch_micro,
                grad_accumulation=grad_accumulation,
                seq_len=seq_len,
                warmup_steps=warmup_steps,
                measure_steps=measure_steps_1,
                seed=seed,
                data_seed=data_seed,
                step_offset=10000,
                peak_tflops_ref=PEAK_TFLOPS_T4_FP16,
            )
            dur2 = _run_timed_window(
                variant=variant,
                device=torch.device("cuda"),
                use_fp16_amp=True,
                sdpa_backend=b_literal,
                batch_micro=batch_micro,
                grad_accumulation=grad_accumulation,
                seq_len=seq_len,
                warmup_steps=warmup_steps,
                measure_steps=measure_steps_2,
                seed=seed,
                data_seed=data_seed,
                step_offset=20000,
                peak_tflops_ref=PEAK_TFLOPS_T4_FP16,
            )
            m1 = run1["wall_ms_per_step"]["p50_median"]
            m2 = run2["wall_ms_per_step"]["p50_median"]
            md2 = dur2["wall_ms_per_step"]["p50_median"]
            repeat_rel_diff = abs(m2 - m1) / max(m1, 1e-9)
            dur_rel_diff = abs(md2 - m1) / max(m1, 1e-9)
            backends_results[backend_name] = {
                "available": True,
                "unavailable_reason": None,
                "run1_100": run1,
                "run2_100": run2,
                "dur2_300": dur2,
                "repeat_median_rel_diff": repeat_rel_diff,
                "duration_median_rel_diff": dur_rel_diff,
                "repeat_within_15pct": repeat_rel_diff <= 0.15,
                "duration_within_15pct": dur_rel_diff <= 0.15,
                "passed": bool(
                    run1["passed"]
                    and run2["passed"]
                    and dur2["passed"]
                    and repeat_rel_diff <= 0.15
                    and dur_rel_diff <= 0.15
                ),
            }
        except SDPABackendUnavailableError as exc:
            # NEVER mask unavailability or claim backend validated
            backends_results[backend_name] = {
                "available": False,
                "unavailable_reason": str(exc),
                "requires_owner_escalation": True,
                "passed": False,
            }

    # Also capture a short FP32 MATH reference check (Peak_TFLOPS_ref = 8.1)
    fp32_ref = _run_timed_window(
        variant=variant,
        device=torch.device("cuda"),
        use_fp16_amp=False,
        sdpa_backend="math",
        batch_micro=batch_micro,
        grad_accumulation=grad_accumulation,
        seq_len=seq_len,
        warmup_steps=min(5, warmup_steps),
        measure_steps=min(20, measure_steps_1),
        seed=seed,
        data_seed=data_seed,
        step_offset=50000,
        peak_tflops_ref=PEAK_TFLOPS_T4_FP32,
    )

    gate = evaluate_exp_n7_t4_gate(sdpa_parity, backends_results, fp32_ref)

    return {
        "experiment_id": "EXP-N7-T4-REAL",
        "execution_layer": "GPU_T4_REAL",
        "variant": variant,
        "status": gate["status"],
        "blocking_reason": gate["blocking_reason"],
        "environment": env,
        "sdpa_parity": sdpa_parity,
        "backends_fp16_amp": backends_results,
        "fp32_math_reference": fp32_ref,
        "gate_checks": gate["gate_checks"],
        "efficient_attention_unavailable_escalation_needed": not backends_results["efficient"]["available"],
        "overall_passed": gate["overall_passed"],
        "passed": gate["passed"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="THOTH.ai M2-A Hardware Probe and EXP-N7 Profiler")
    parser.add_argument("--mode", choices=["probe", "cpu_smoke", "t4_real"], required=True)
    parser.add_argument("--variant", choices=list(ALLOWED_M2A_VARIANTS), default="A-Nano-Subword")
    parser.add_argument("--batch-micro", type=int, default=8)
    parser.add_argument("--grad-acc", type=int, default=4)
    parser.add_argument("--allow-constrained-dev-host-smoke", action="store_true")
    parser.add_argument("--out-json", type=str, default=None)
    args = parser.parse_args()

    if args.mode == "probe":
        result = probe_environment(require_t4_sm75=False)
        passed = True
    elif args.mode == "cpu_smoke":
        result = run_exp_n7_cpu_smoke(
            variant=args.variant,
            allow_constrained_dev_host_smoke=args.allow_constrained_dev_host_smoke,
        )
        passed = bool(
            result["pipeline_executed_ok"]
            if args.allow_constrained_dev_host_smoke
            else result["passed"]
        )
    else:
        result = run_exp_n7_t4_real(
            variant=args.variant,
            batch_micro=args.batch_micro,
            grad_accumulation=args.grad_acc,
        )
        passed = bool(result["passed"])

    payload = json.dumps(result, indent=2, sort_keys=True)
    if args.out_json:
        p = Path(args.out_json)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(payload + "\n", encoding="utf-8")
    print(payload)
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
