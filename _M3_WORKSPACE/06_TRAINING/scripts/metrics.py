"""Hardware instrumentation, conservative dynamic RAM guardrails (F-09), and MFU_approx (M2-A).

Private and proprietary (D-019).
Implements REV7.1 (M3-R4, M1-R5, REC-01), Audit Operational Adjustments #3 and #4,
and F-09 (active mid-profiling cooperative RAM guardrail abort):
- All memory quantities strictly in GiB (1024^3 bytes).
- Strict separation between global environment RAM (`psutil.virtual_memory()`) and
  process RSS (`psutil.Process().memory_info().rss`).
- Background 250 ms (4 Hz) RAM peak sampler during timed windows with thread-safe,
  persistent first-violation tracking and cooperative abort signaling to the main thread
  (never relying on raising exceptions inside a secondary thread).
- Cooperative interruption at safe checkpoints (pre-build, before step, before micro-batch,
  before optimizer update, after step), without claiming instantaneous preemption of an
  already-running CUDA kernel.
- Official FLOPs_step_total formula (6x useful causal FLOPs) + explicit approximation note
  documenting FP32 LM Head and excluded non-matmul ops.
- Separate tracking of attempted steps, effective optimizer steps, skipped steps,
  tokens processed (attempted vs effective), and wall-clock time.
"""

from __future__ import annotations

import os
import threading
import time
from dataclasses import asdict, dataclass
from typing import Any

import psutil

BYTES_PER_GIB: float = float(1024 ** 3)
MEMORY_UNIT_LABEL: str = "GiB (1024^3 bytes)"
PEAK_TFLOPS_T4_FP16: float = 65.0
PEAK_TFLOPS_T4_FP32: float = 8.1

EXCLUDED_NON_MATMUL_OPS: tuple[str, ...] = (
    "RMSNorm",
    "RoPE",
    "SwiGLU_SiLU_mul",
    "softmax",
    "cross_entropy_logsumexp",
    "AdamW",
    "memory_copies",
)

MFU_APPROXIMATION_NOTE: str = (
    "MFU_approx is an explicit approximation anchored on the 6x useful causal FLOPs "
    "convention (excluding RMSNorm, RoPE, SwiGLU elementwise SiLU(x)*y, softmax, "
    "cross-entropy logsumexp, AdamW, and memory copies). In particular, the tied LM Head "
    "executes in FP32 while backbone matmuls run in FP16 under AMP on T4 (sm_75), so "
    "Peak_TFLOPS_ref=65.0 is a reference upper bound rather than an exact mixed-precision peak."
)


class RuntimeInsufficientFreeRamError(RuntimeError):
    """Raised before training when free host RAM <= conservative reserve_gb."""

    code: str = "RUNTIME_INSUFFICIENT_FREE_RAM"


@dataclass(frozen=True)
class RamViolationEvent:
    """Immutable record of the first normative host RAM limit violation detected in a window (F-09)."""

    code: str
    source: str
    step_index: int | None
    micro_index: int | None
    detected_monotonic_s: float
    memory_unit: str
    ram_total_gb: float
    ram_available_start_gb: float
    ram_used_start_gb: float
    reserve_gb: float
    ram_used_observed_gb: float
    ram_delta_observed_gb: float
    max_allowed_used_gb: float
    max_allowed_delta_gb: float
    used_exceeded: bool
    delta_exceeded: bool
    proc_rss_observed_gb: float
    sample_count_at_violation: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class RamGuardrailViolationError(RuntimeError):
    """Raised on the main thread at a cooperative safe point when a RAM limit is violated (F-09)."""

    code: str = "ABORTED_RAM_GUARDRAIL"

    def __init__(self, violation: RamViolationEvent, *, checkpoint: str | None = None) -> None:
        self.violation = violation
        self.checkpoint = checkpoint or violation.source
        reasons: list[str] = []
        if violation.used_exceeded:
            reasons.append(
                f"ram_used={violation.ram_used_observed_gb:.4f} GiB > "
                f"max_allowed_used={violation.max_allowed_used_gb:.4f} GiB"
            )
        if violation.delta_exceeded:
            reasons.append(
                f"ram_delta={violation.ram_delta_observed_gb:.4f} GiB > "
                f"max_allowed_delta={violation.max_allowed_delta_gb:.4f} GiB"
            )
        reason_str = "; ".join(reasons) or "normative host RAM limit exceeded"
        super().__init__(
            f"ABORTED_RAM_GUARDRAIL at checkpoint={self.checkpoint!r} "
            f"(first_detected_by={violation.source!r}, step={violation.step_index}, "
            f"micro={violation.micro_index}): {reason_str}."
        )


@dataclass(frozen=True)
class RamSafetyEvaluation:
    memory_unit: str
    ram_total_gb: float
    ram_available_start_gb: float
    ram_used_start_gb: float
    reserve_gb: float
    ram_used_peak_gb: float
    ram_delta_peak_gb: float
    max_allowed_delta_gb: float
    max_allowed_used_gb: float
    delta_within_limit: bool
    used_within_limit: bool
    passed: bool
    proc_rss_start_gb: float
    proc_rss_peak_gb: float
    proc_rss_delta_peak_gb: float
    sample_count: int
    violation_detected: bool = False
    first_violation: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def compute_reserve_gb(ram_total_gb: float) -> float:
    """Normative conservative host RAM reserve (REV7.1 M3-R4)."""
    return max(1.5, 0.15 * float(ram_total_gb))


def compute_normative_ram_limits(
    *, ram_total_gb: float, ram_available_start_gb: float
) -> tuple[float, float, float]:
    """Return (reserve_gb, max_allowed_delta_gb, max_allowed_used_gb) without relaxation."""
    reserve_gb = compute_reserve_gb(ram_total_gb)
    max_allowed_delta_gb = max(0.0, float(ram_available_start_gb) - reserve_gb)
    max_allowed_used_gb = min(0.80 * float(ram_total_gb), float(ram_total_gb) - reserve_gb)
    return reserve_gb, max_allowed_delta_gb, max_allowed_used_gb


def check_initial_ram_precheck(
    *, ram_total_gb: float, ram_available_start_gb: float
) -> float:
    """Validate pre-run free RAM > reserve_gb, raising RUNTIME_INSUFFICIENT_FREE_RAM."""
    reserve_gb = compute_reserve_gb(ram_total_gb)
    if ram_available_start_gb <= reserve_gb:
        raise RuntimeInsufficientFreeRamError(
            f"RUNTIME_INSUFFICIENT_FREE_RAM: ram_available_start_gb={ram_available_start_gb:.4f} GiB "
            f"<= reserve_gb={reserve_gb:.4f} GiB (ram_total_gb={ram_total_gb:.4f} GiB)."
        )
    return reserve_gb


def evaluate_ram_safety(
    *,
    ram_total_gb: float,
    ram_available_start_gb: float,
    ram_used_start_gb: float,
    ram_used_peak_gb: float,
    proc_rss_start_gb: float = 0.0,
    proc_rss_peak_gb: float = 0.0,
    sample_count: int = 1,
    first_violation: RamViolationEvent | None = None,
) -> RamSafetyEvaluation:
    """Evaluate both normative conservative host RAM inequalities (REV7.1 M3-R4, F-09)."""
    reserve_gb, max_allowed_delta_gb, max_allowed_used_gb = compute_normative_ram_limits(
        ram_total_gb=ram_total_gb,
        ram_available_start_gb=ram_available_start_gb,
    )
    ram_delta_peak_gb = max(0.0, ram_used_peak_gb - ram_used_start_gb)
    delta_ok = ram_delta_peak_gb <= max_allowed_delta_gb
    used_ok = ram_used_peak_gb <= max_allowed_used_gb
    violation_detected = first_violation is not None
    return RamSafetyEvaluation(
        memory_unit=MEMORY_UNIT_LABEL,
        ram_total_gb=ram_total_gb,
        ram_available_start_gb=ram_available_start_gb,
        ram_used_start_gb=ram_used_start_gb,
        reserve_gb=reserve_gb,
        ram_used_peak_gb=ram_used_peak_gb,
        ram_delta_peak_gb=ram_delta_peak_gb,
        max_allowed_delta_gb=max_allowed_delta_gb,
        max_allowed_used_gb=max_allowed_used_gb,
        delta_within_limit=delta_ok,
        used_within_limit=used_ok,
        passed=(
            (ram_available_start_gb > reserve_gb)
            and delta_ok
            and used_ok
            and (not violation_detected)
        ),
        proc_rss_start_gb=proc_rss_start_gb,
        proc_rss_peak_gb=proc_rss_peak_gb,
        proc_rss_delta_peak_gb=max(0.0, proc_rss_peak_gb - proc_rss_start_gb),
        sample_count=sample_count,
        violation_detected=violation_detected,
        first_violation=first_violation.to_dict() if first_violation is not None else None,
    )


class RamMonitor:
    """Tracks global host RAM (psutil.virtual_memory) and process RSS at 4 Hz + cooperative abort (F-09).

    Thread-safety & cooperative interruption guarantees:
    - The 250 ms background sampler NEVER relies on raising exceptions in the daemon thread.
    - When ANY sample (background or main thread) exceeds either normative inequality, the
      first violation is latched persistently under `_lock` and `_abort_event` is set.
    - Even if RAM subsequently decreases, `_first_violation` and `_abort_event` remain set.
    - The main thread checks `check_cooperative_abort(...)` at every safe point (before build,
      before each step, before each micro-batch, before optimizer update, after each step)
      and raises `RamGuardrailViolationError` cooperatively on the main thread.
    """

    def __init__(
        self,
        *,
        interval_seconds: float = 0.25,
        enforcement_enabled: bool = True,
    ) -> None:
        self._interval = float(interval_seconds)
        self._enforcement_enabled = bool(enforcement_enabled)
        self._proc = psutil.Process(os.getpid())
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._abort_event = threading.Event()
        self._thread: threading.Thread | None = None

        vm = psutil.virtual_memory()
        self.ram_total_gb = vm.total / BYTES_PER_GIB
        self.ram_available_start_gb = vm.available / BYTES_PER_GIB
        self.ram_used_start_gb = (vm.total - vm.available) / BYTES_PER_GIB
        self.proc_rss_start_gb = self._proc.memory_info().rss / BYTES_PER_GIB

        (
            self.reserve_gb,
            self.max_allowed_delta_gb,
            self.max_allowed_used_gb,
        ) = compute_normative_ram_limits(
            ram_total_gb=self.ram_total_gb,
            ram_available_start_gb=self.ram_available_start_gb,
        )

        self._ram_used_peak_gb = self.ram_used_start_gb
        self._proc_rss_peak_gb = self.proc_rss_start_gb
        self._sample_count = 1
        self._first_violation: RamViolationEvent | None = None

    @property
    def violation_detected(self) -> bool:
        return self._abort_event.is_set()

    @property
    def first_violation(self) -> RamViolationEvent | None:
        with self._lock:
            return self._first_violation

    @property
    def is_background_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def _record_sample_locked(
        self,
        *,
        used_gb: float,
        rss_gb: float,
        source: str,
        step_index: int | None,
        micro_index: int | None,
        increment_count: bool = True,
    ) -> RamViolationEvent | None:
        if used_gb > self._ram_used_peak_gb:
            self._ram_used_peak_gb = used_gb
        if rss_gb > self._proc_rss_peak_gb:
            self._proc_rss_peak_gb = rss_gb
        if increment_count:
            self._sample_count += 1

        delta_gb = max(0.0, used_gb - self.ram_used_start_gb)
        used_exceeded = used_gb > self.max_allowed_used_gb
        delta_exceeded = delta_gb > self.max_allowed_delta_gb
        if (used_exceeded or delta_exceeded) and self._first_violation is None:
            self._first_violation = RamViolationEvent(
                code="ABORTED_RAM_GUARDRAIL",
                source=source,
                step_index=step_index,
                micro_index=micro_index,
                detected_monotonic_s=time.monotonic(),
                memory_unit=MEMORY_UNIT_LABEL,
                ram_total_gb=self.ram_total_gb,
                ram_available_start_gb=self.ram_available_start_gb,
                ram_used_start_gb=self.ram_used_start_gb,
                reserve_gb=self.reserve_gb,
                ram_used_observed_gb=used_gb,
                ram_delta_observed_gb=delta_gb,
                max_allowed_used_gb=self.max_allowed_used_gb,
                max_allowed_delta_gb=self.max_allowed_delta_gb,
                used_exceeded=used_exceeded,
                delta_exceeded=delta_exceeded,
                proc_rss_observed_gb=rss_gb,
                sample_count_at_violation=self._sample_count,
            )
            self._abort_event.set()
        return self._first_violation

    def precheck(self) -> float:
        """Validate both initial free RAM and initial used RAM ceiling BEFORE model/optimizer build."""
        reserve_gb = check_initial_ram_precheck(
            ram_total_gb=self.ram_total_gb,
            ram_available_start_gb=self.ram_available_start_gb,
        )
        # Also validate initial RAM_used <= min(0.80 * RAM_total, RAM_total - reserve) before step 0!
        with self._lock:
            violation = self._record_sample_locked(
                used_gb=self.ram_used_start_gb,
                rss_gb=self.proc_rss_start_gb,
                source="precheck_initial_used_limit",
                step_index=None,
                micro_index=None,
                increment_count=False,
            )
        if violation is not None and self._enforcement_enabled:
            raise RamGuardrailViolationError(violation, checkpoint="precheck_initial_used_limit")
        return reserve_gb

    def sample_now(
        self,
        *,
        source: str = "manual",
        step_index: int | None = None,
        micro_index: int | None = None,
    ) -> RamViolationEvent | None:
        """Take one host RAM + process RSS sample, latching any violation thread-safely (no raise)."""
        vm = psutil.virtual_memory()
        used_gb = (vm.total - vm.available) / BYTES_PER_GIB
        rss_gb = self._proc.memory_info().rss / BYTES_PER_GIB
        with self._lock:
            return self._record_sample_locked(
                used_gb=used_gb,
                rss_gb=rss_gb,
                source=source,
                step_index=step_index,
                micro_index=micro_index,
                increment_count=True,
            )

    def check_cooperative_abort(
        self,
        *,
        checkpoint: str,
        step_index: int | None = None,
        micro_index: int | None = None,
        sample: bool = True,
    ) -> None:
        """Main-thread cooperative safe-point check (F-09).

        Takes a fresh sample (optional) and raises `RamGuardrailViolationError` on the main
        thread if EITHER the 250 ms background sampler OR this checkpoint observed a violation.
        """
        if sample:
            self.sample_now(source=checkpoint, step_index=step_index, micro_index=micro_index)
        if self._abort_event.is_set() and self._enforcement_enabled:
            with self._lock:
                violation = self._first_violation
            if violation is not None:
                raise RamGuardrailViolationError(violation, checkpoint=checkpoint)

    def _poll_loop(self) -> None:
        while not self._stop_event.wait(self._interval):
            # Never raise inside background thread; cooperatively latch violation & signal main thread.
            self.sample_now(source="background_250ms_sampler")

    def start_background(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._poll_loop, name="thoth_ram_monitor", daemon=True
        )
        self._thread.start()

    def stop_background(self) -> None:
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
            self._thread = None
        self.sample_now(source="stop_background")

    def evaluate(self) -> RamSafetyEvaluation:
        with self._lock:
            used_peak = self._ram_used_peak_gb
            rss_peak = self._proc_rss_peak_gb
            cnt = self._sample_count
            first_v = self._first_violation
        return evaluate_ram_safety(
            ram_total_gb=self.ram_total_gb,
            ram_available_start_gb=self.ram_available_start_gb,
            ram_used_start_gb=self.ram_used_start_gb,
            ram_used_peak_gb=used_peak,
            proc_rss_start_gb=self.proc_rss_start_gb,
            proc_rss_peak_gb=rss_peak,
            sample_count=cnt,
            first_violation=first_v,
        )


@dataclass(frozen=True)
class FlopsAndMfuReport:
    n_total: int
    n_rmsnorm: int
    n_other_non_matmul_trainable: int
    n_matmul_total: int
    parametric_reconciled: bool
    b_eff: int
    seq_len: int
    n_layers: int
    n_heads: int
    d_head: int
    flops_linear_useful: int
    flops_attention_causal_6x: int
    flops_step_total_useful: int
    step_time_seconds: float | None
    peak_tflops_ref: float | None
    mfu_approx: float | None
    sdpa_backend_executed: str
    backend_attention_work_note: str
    excluded_non_matmul_ops: tuple[str, ...]
    mfu_approximation_note: str

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["excluded_non_matmul_ops"] = list(self.excluded_non_matmul_ops)
        return data


def compute_flops_and_mfu(
    *,
    n_total: int,
    n_rmsnorm: int,
    n_other_non_matmul_trainable: int,
    n_matmul_total: int,
    b_eff: int,
    seq_len: int,
    n_layers: int,
    n_heads: int,
    d_head: int,
    sdpa_backend_executed: str,
    step_time_seconds: float | None = None,
    peak_tflops_ref: float | None = None,
) -> FlopsAndMfuReport:
    """Compute normative FLOPs_step_total (6x causal useful convention) and MFU_approx."""
    reconciled = n_total == (n_matmul_total + n_rmsnorm + n_other_non_matmul_trainable)
    if not reconciled:
        raise ValueError(
            f"Parametric reconciliation failed: n_total={n_total} != "
            f"n_matmul_total({n_matmul_total}) + n_rmsnorm({n_rmsnorm}) + "
            f"n_other({n_other_non_matmul_trainable})."
        )

    flops_linear = 6 * n_matmul_total * b_eff * seq_len
    flops_attn = 6 * n_layers * n_heads * d_head * (seq_len ** 2) * b_eff
    flops_total = flops_linear + flops_attn

    mfu: float | None = None
    if step_time_seconds is not None and peak_tflops_ref is not None:
        if step_time_seconds <= 0.0 or peak_tflops_ref <= 0.0:
            raise ValueError("step_time_seconds and peak_tflops_ref must be > 0.")
        mfu = (flops_total / step_time_seconds) / (peak_tflops_ref * 1e12)

    backend_lower = sdpa_backend_executed.lower()
    if "efficient" in backend_lower:
        work_note = "~7x attention work with backward recomputation (MFU uses 6x useful causal convention)"
    elif "math" in backend_lower:
        work_note = "12x dense upper+lower triangle attention work (MFU uses 6x useful causal convention)"
    else:
        work_note = f"backend={sdpa_backend_executed} (MFU uses 6x useful causal convention)"

    return FlopsAndMfuReport(
        n_total=n_total,
        n_rmsnorm=n_rmsnorm,
        n_other_non_matmul_trainable=n_other_non_matmul_trainable,
        n_matmul_total=n_matmul_total,
        parametric_reconciled=reconciled,
        b_eff=b_eff,
        seq_len=seq_len,
        n_layers=n_layers,
        n_heads=n_heads,
        d_head=d_head,
        flops_linear_useful=flops_linear,
        flops_attention_causal_6x=flops_attn,
        flops_step_total_useful=flops_total,
        step_time_seconds=step_time_seconds,
        peak_tflops_ref=peak_tflops_ref,
        mfu_approx=mfu,
        sdpa_backend_executed=sdpa_backend_executed,
        backend_attention_work_note=work_note,
        excluded_non_matmul_ops=EXCLUDED_NON_MATMUL_OPS,
        mfu_approximation_note=MFU_APPROXIMATION_NOTE,
    )


@dataclass
class StepThroughputCounters:
    """Explicit separation of attempted compute steps vs effective optimizer updates (Adjustment #3)."""

    attempted_steps: int = 0
    effective_optimizer_steps: int = 0
    skipped_steps: int = 0
    max_consecutive_skipped_steps: int = 0
    _current_consecutive_skipped: int = 0
    tokens_processed_attempted: int = 0
    tokens_processed_effective: int = 0
    wall_time_seconds: float = 0.0

    def record_step(self, *, tokens_in_step: int, optimizer_updated: bool, step_wall_seconds: float) -> None:
        self.attempted_steps += 1
        self.tokens_processed_attempted += int(tokens_in_step)
        self.wall_time_seconds += float(step_wall_seconds)
        if optimizer_updated:
            self.effective_optimizer_steps += 1
            self.tokens_processed_effective += int(tokens_in_step)
            self._current_consecutive_skipped = 0
        else:
            self.skipped_steps += 1
            self._current_consecutive_skipped += 1
            if self._current_consecutive_skipped > self.max_consecutive_skipped_steps:
                self.max_consecutive_skipped_steps = self._current_consecutive_skipped

    def to_dict(self) -> dict[str, Any]:
        wall = self.wall_time_seconds
        return {
            "attempted_steps": self.attempted_steps,
            "effective_optimizer_steps": self.effective_optimizer_steps,
            "skipped_steps": self.skipped_steps,
            "max_consecutive_skipped_steps": self.max_consecutive_skipped_steps,
            "effective_update_ratio": (
                self.effective_optimizer_steps / self.attempted_steps
                if self.attempted_steps > 0
                else 0.0
            ),
            "tokens_processed_attempted": self.tokens_processed_attempted,
            "tokens_processed_effective": self.tokens_processed_effective,
            "wall_time_seconds": wall,
            "compute_tokens_per_sec": (
                self.tokens_processed_attempted / wall if wall > 0.0 else 0.0
            ),
            "effective_tokens_per_sec": (
                self.tokens_processed_effective / wall if wall > 0.0 else 0.0
            ),
        }


def percentile_summary(values: list[float]) -> dict[str, float]:
    """Compute deterministic summary stats (mean, min, p50, p90, p95, max)."""
    if not values:
        raise ValueError("Cannot summarize empty timing list.")
    s = sorted(values)
    n = len(s)

    def _pct(p: float) -> float:
        idx = (n - 1) * p
        lo = int(idx)
        hi = min(lo + 1, n - 1)
        frac = idx - lo
        return s[lo] * (1.0 - frac) + s[hi] * frac

    return {
        "count": float(n),
        "mean": sum(s) / n,
        "min": s[0],
        "p50_median": _pct(0.50),
        "p90": _pct(0.90),
        "p95": _pct(0.95),
        "max": s[-1],
    }


def now_perf() -> float:
    return time.perf_counter()
