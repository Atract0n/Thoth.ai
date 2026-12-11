"""Executable synthetic experiment runners for THOTH.ai M2-A (EXP-N1, EXP-N2, EXP-N6a).

Private and proprietary (D-019). Strictly synthetic data only (zero real corpus).
Implements pre-registered quantitative criteria from THOTH_M2A_PLANNING_SPEC_v0.2-draft.md
and Audit Operational Adjustments #1, #3, #5, #6, and #7.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import torch
import torch.nn.functional as F

from thoth_neural.batches import DEFAULT_MARKOV_SPEC, SyntheticBatchGenerator
from thoth_neural.config import ALLOWED_M2A_VARIANTS, config_for_variant
from thoth_neural.layers import RMSNorm, SDPABackendName
from thoth_neural.model import ThothGPTModern

from metrics import StepThroughputCounters, now_perf


def cosine_lr_with_warmup(
    step: int,
    *,
    peak_lr: float,
    min_lr: float,
    warmup_steps: int,
    total_steps: int,
) -> float:
    """Linear warmup followed by cosine decay down to min_lr."""
    if warmup_steps > 0 and step < warmup_steps:
        return peak_lr * float(step + 1) / float(warmup_steps)
    if total_steps <= warmup_steps:
        return peak_lr
    progress = min(1.0, max(0.0, float(step - warmup_steps) / float(total_steps - warmup_steps)))
    return min_lr + 0.5 * (peak_lr - min_lr) * (1.0 + math.cos(math.pi * progress))


def _model_stochastic_l2_distance(m1: ThothGPTModern, m2: ThothGPTModern) -> float:
    """Compute L2 distance across unique stochastic weights (excluding deterministic RMSNorm)."""
    sq_sum = 0.0
    seen: set[int] = set()
    for (n1, p1), (n2, p2) in zip(m1.named_parameters(), m2.named_parameters(), strict=True):
        assert n1 == n2
        if id(p1) in seen:
            continue
        seen.add(id(p1))
        if p1.ndim < 2:
            continue
        diff = p1.detach().float() - p2.detach().float()
        sq_sum += float(diff.pow(2).sum().item())
    return math.sqrt(sq_sum)


def _all_weights_finite(model: ThothGPTModern) -> bool:
    for p in model.parameters():
        if not torch.isfinite(p.detach()).all():
            return False
    return True


def _sync_if_cuda(device: torch.device) -> None:
    if device.type == "cuda":
        torch.cuda.synchronize(device)


def run_exp_n1(
    *,
    variant: str,
    device: str = "cpu",
    seed_primary: int = 42,
    seed_alt: int = 1337,
    data_seed: int = 20260712,
) -> dict[str, Any]:
    """Execute EXP-N1: real parameter count, init audit, L0 vs ln(V), seed divergence."""
    dev = torch.device(device)
    cfg_a = config_for_variant(variant, seed=seed_primary, dropout=0.0)
    cfg_a2 = config_for_variant(variant, seed=seed_primary, dropout=0.0)
    cfg_b = config_for_variant(variant, seed=seed_alt, dropout=0.0)

    model_a = ThothGPTModern(cfg_a).to(dev)
    model_a2 = ThothGPTModern(cfg_a2).to(dev)
    model_b = ThothGPTModern(cfg_b).to(dev)

    audit = model_a.parameter_audit()
    expected_total = 13_767_552 if variant == "A-Nano-Subword" else 10_721_664
    expected_matmul = 13_762_560 if variant == "A-Nano-Subword" else 10_716_672
    param_counts_exact = (
        audit.reconciled
        and audit.n_total == expected_total
        and audit.n_matmul_total == expected_matmul
        and audit.n_rmsnorm == 4_992
        and audit.n_other_non_matmul_trainable == 0
        and audit.n_non_emb == 10_621_824
        and audit.p_bloco_matmul == 1_769_472
        and audit.p_bloco_total == 1_770_240
        and audit.tied_embeddings_verified
    )

    # Check deterministic RMSNorm == 1.0 and stochastic stds
    rmsnorm_max_dev = 0.0
    for mod in model_a.modules():
        if isinstance(mod, RMSNorm):
            dev_val = float((mod.weight.detach().float() - 1.0).abs().max().item())
            rmsnorm_max_dev = max(rmsnorm_max_dev, dev_val)

    emb_std = float(model_a.tok_emb.weight.detach().float().std(unbiased=False).item())
    resid_stds: list[float] = []
    for blk in model_a.blocks:
        resid_stds.append(float(blk.attn.o_proj.weight.detach().float().std(unbiased=False).item()))
        resid_stds.append(float(blk.ffn.w_down.weight.detach().float().std(unbiased=False).item()))
    resid_std_min_obs = min(resid_stds)
    resid_std_max_obs = max(resid_stds)

    l2_same_seed = _model_stochastic_l2_distance(model_a, model_a2)
    l2_diff_seed = _model_stochastic_l2_distance(model_a, model_b)

    # Initial loss L0 in FP32 eval mode
    gen = SyntheticBatchGenerator(vocab_size=cfg_a.vocab_size, data_seed=data_seed)
    batch = gen.uniform_non_special(batch_size=4, seq_len=256)
    batch_dev = batch.to_device(dev)

    model_a.eval()
    with torch.no_grad():
        logits, loss = model_a(batch_dev.input_ids, batch_dev.targets, sdpa_backend="math")
    assert loss is not None
    l0 = float(loss.item())
    ln_v = math.log(cfg_a.vocab_size)
    l0_abs_diff = abs(l0 - ln_v)
    logits_max_abs = float(logits.detach().abs().max().item())
    all_finite = (
        _all_weights_finite(model_a)
        and bool(torch.isfinite(logits).all().item())
        and math.isfinite(l0)
    )

    checks = {
        "param_counts_exact": param_counts_exact,
        "rmsnorm_exact_ones": rmsnorm_max_dev == 0.0,
        "emb_std_in_range": 0.018 <= emb_std <= 0.022,
        "resid_std_in_range": (0.0045 <= resid_std_min_obs) and (resid_std_max_obs <= 0.0072),
        "same_seed_l2_zero": l2_same_seed == 0.0,
        "diff_seed_l2_gt_1": l2_diff_seed > 1.0,
        "l0_within_0_50_of_ln_v": l0_abs_diff <= 0.50,
        "logits_non_degenerate": logits_max_abs > 0.0,
        "zero_nan_inf": all_finite,
    }
    return {
        "experiment_id": "EXP-N1",
        "variant": variant,
        "device": str(dev),
        "seed_primary": seed_primary,
        "seed_alt": seed_alt,
        "data_seed": data_seed,
        "batch_raw_seq_sha256": batch.raw_seq_sha256,
        "parameter_audit": audit.to_dict(),
        "metrics": {
            "l0_nats": l0,
            "ln_v_nats": ln_v,
            "l0_abs_diff_from_ln_v": l0_abs_diff,
            "logits_max_abs": logits_max_abs,
            "emb_std": emb_std,
            "resid_std_min": resid_std_min_obs,
            "resid_std_max": resid_std_max_obs,
            "rmsnorm_max_abs_dev_from_one": rmsnorm_max_dev,
            "l2_same_seed": l2_same_seed,
            "l2_diff_seed": l2_diff_seed,
        },
        "checks": checks,
        "passed": all(checks.values()),
    }


def run_exp_n2_causal(
    *,
    variant: str,
    device: str = "cpu",
    seed: int = 42,
    data_seed: int = 20260712,
    cut_positions: tuple[int, ...] = (0, 1, 32, 62),
    sdpa_backend: SDPABackendName = "math",
) -> dict[str, Any]:
    """Execute EXP-N2 Part A: direct forward and backward (h_emb.retain_grad) causality."""
    dev = torch.device(device)
    cfg = config_for_variant(variant, seed=seed, dropout=0.0)
    model = ThothGPTModern(cfg).to(dev)
    model.eval()

    gen = SyntheticBatchGenerator(vocab_size=cfg.vocab_size, data_seed=data_seed)
    batch = gen.uniform_non_special(batch_size=2, seq_len=64)
    batch_dev = batch.to_device(dev)

    per_cut: list[dict[str, Any]] = []
    all_ok = True

    for t in cut_positions:
        # 1. Forward causality in pure FP32, dropout=0
        x_a = batch_dev.input_ids
        x_b = x_a.clone()
        # Mutate 100% of positions strictly after t within [4, V - 1]
        x_b[:, t + 1 :] = ((x_a[:, t + 1 :] - 4 + 17) % (cfg.vocab_size - 4)) + 4
        assert bool((x_b[:, t + 1 :] != x_a[:, t + 1 :]).all().item())
        assert bool(torch.equal(x_b[:, : t + 1], x_a[:, : t + 1]))

        with torch.no_grad():
            logits_a, _ = model(x_a, sdpa_backend=sdpa_backend)
            logits_b, _ = model(x_b, sdpa_backend=sdpa_backend)

        fwd_prefix_max_diff = float(
            (logits_a[:, : t + 1, :] - logits_b[:, : t + 1, :]).abs().max().item()
        )
        fwd_future_max_diff = float(
            (logits_a[:, t + 1 :, :] - logits_b[:, t + 1 :, :]).abs().max().item()
        )

        # 2. Backward causality on individual per-position embedding activations h_emb
        # (NEVER aggregated W_emb.grad!)
        captured: dict[str, torch.Tensor] = {}

        def _capture_emb_hook(
            _mod: torch.nn.Module, _inp: tuple[torch.Tensor, ...], out: torch.Tensor
        ) -> None:
            out.retain_grad()
            captured["h_emb"] = out

        handle = model.tok_emb.register_forward_hook(_capture_emb_hook)
        try:
            model.zero_grad(set_to_none=True)
            logits_bw, _ = model(x_a, sdpa_backend=sdpa_backend)
            target_t = batch_dev.targets[:, t]
            loss_t = F.cross_entropy(logits_bw[:, t, :], target_t)
            loss_t.backward()
        finally:
            handle.remove()

        h_emb = captured["h_emb"]
        assert h_emb.grad is not None, "h_emb.grad was not retained!"
        bwd_future_max_grad = float(h_emb.grad[:, t + 1 :, :].abs().max().item())
        bwd_present_max_grad = float(h_emb.grad[:, t, :].abs().max().item())

        cut_ok = (
            fwd_prefix_max_diff == 0.0
            and fwd_future_max_diff > 0.0
            and bwd_future_max_grad == 0.0
            and bwd_present_max_grad > 0.0
        )
        all_ok = all_ok and cut_ok
        per_cut.append(
            {
                "cut_t": t,
                "fwd_prefix_max_abs_diff": fwd_prefix_max_diff,
                "fwd_future_max_abs_diff": fwd_future_max_diff,
                "bwd_future_emb_act_max_abs_grad": bwd_future_max_grad,
                "bwd_present_emb_act_max_abs_grad": bwd_present_max_grad,
                "passed": cut_ok,
            }
        )

    return {
        "experiment_id": "EXP-N2-CAUSAL",
        "variant": variant,
        "device": str(dev),
        "sdpa_backend": sdpa_backend,
        "seed": seed,
        "data_seed": data_seed,
        "batch_raw_seq_sha256": batch.raw_seq_sha256,
        "cuts": per_cut,
        "passed": all_ok,
    }


def run_exp_n2_overfit(
    *,
    variant: str,
    device: str = "cpu",
    use_fp16_amp: bool = False,
    seed: int = 42,
    data_seed: int = 20260712,
    max_steps: int = 300,
    early_stop_consecutive: int = 5,
    learning_rate: float = 1e-3,
    sdpa_backend: SDPABackendName = "auto",
) -> dict[str, Any]:
    """Execute EXP-N2 Part B: synthetic micro-batch overfit (4 seqs, T=256, wd=0, dropout=0)."""
    dev = torch.device(device)
    if use_fp16_amp and dev.type != "cuda":
        raise ValueError("use_fp16_amp=True requires CUDA device.")

    cfg = config_for_variant(variant, seed=seed, dropout=0.0)
    model = ThothGPTModern(cfg).to(dev)
    gen = SyntheticBatchGenerator(vocab_size=cfg.vocab_size, data_seed=data_seed)
    batch = gen.prefix_unique_overfit(batch_size=4, seq_len=256)
    assert batch.prefix_conflict_count == 0
    batch_dev = batch.to_device(dev)

    optimizer = torch.optim.AdamW(
        model.build_adamw_param_groups(weight_decay=0.0),
        lr=learning_rate,
        betas=(0.9, 0.95),
        eps=1e-8,
    )
    scaler = torch.amp.GradScaler("cuda", enabled=use_fp16_amp)
    counters = StepThroughputCounters()

    tokens_per_step = int(batch_dev.input_ids.numel())
    loss_history: list[float] = []
    acc_history: list[float] = []
    grad_health_step0_ok = False
    grad_health_step10_ok = False
    zero_nan_inf = True
    consecutive_pass = 0
    l0 = 0.0

    model.train()
    for step in range(max_steps):
        _sync_if_cuda(dev)
        t0 = now_perf()
        optimizer.zero_grad(set_to_none=True)

        with torch.amp.autocast(
            device_type=dev.type if dev.type in ("cuda", "cpu") else "cpu",
            dtype=torch.float16,
            enabled=use_fp16_amp,
        ):
            logits, loss = model(
                batch_dev.input_ids, batch_dev.targets, sdpa_backend=sdpa_backend
            )
        assert loss is not None

        loss_val = float(loss.item())
        if step == 0:
            l0 = loss_val

        with torch.no_grad():
            preds = torch.argmax(logits.detach(), dim=-1)
            correct = int((preds == batch_dev.targets).sum().item())
            acc = correct / float(tokens_per_step)

        if not (math.isfinite(loss_val) and bool(torch.isfinite(logits.detach()).all().item())):
            zero_nan_inf = False

        scaler.scale(loss).backward()
        if use_fp16_amp:
            scaler.unscale_(optimizer)

        if step in (0, 10):
            all_groups_ok = True
            for p in model.parameters():
                if not p.requires_grad:
                    continue
                if p.grad is None or not torch.isfinite(p.grad).all():
                    all_groups_ok = False
                    break
                if float(p.grad.abs().max().item()) == 0.0:
                    all_groups_ok = False
                    break
            if step == 0:
                grad_health_step0_ok = all_groups_ok
            else:
                grad_health_step10_ok = all_groups_ok

        grad_norm = float(torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0).item())
        scale_before = float(scaler.get_scale()) if use_fp16_amp else 1.0
        scaler.step(optimizer)
        scaler.update()
        scale_after = float(scaler.get_scale()) if use_fp16_amp else 1.0
        optimizer_updated = (not use_fp16_amp) or (scale_after >= scale_before)
        if optimizer_updated and not math.isfinite(grad_norm):
            zero_nan_inf = False
        if not _all_weights_finite(model):
            zero_nan_inf = False

        _sync_if_cuda(dev)
        dt = now_perf() - t0
        counters.record_step(
            tokens_in_step=tokens_per_step,
            optimizer_updated=optimizer_updated,
            step_wall_seconds=dt,
        )
        loss_history.append(loss_val)
        acc_history.append(acc)

        if not zero_nan_inf:
            break

        reduction_now = (l0 - loss_val) / max(l0, 1e-12)
        if loss_val <= 0.10 and reduction_now >= 0.95 and acc >= 0.99:
            consecutive_pass += 1
            if consecutive_pass >= early_stop_consecutive and step >= 10:
                break
        else:
            consecutive_pass = 0

    final_loss = loss_history[-1]
    final_acc = acc_history[-1]
    reduction_ratio = (l0 - final_loss) / max(l0, 1e-12)

    checks = {
        "prefix_conflict_count_zero": batch.prefix_conflict_count == 0,
        "within_max_steps": counters.attempted_steps <= max_steps,
        "final_loss_le_0_10": final_loss <= 0.10,
        "loss_reduction_ge_95pct": reduction_ratio >= 0.95,
        "next_token_accuracy_ge_99pct": final_acc >= 0.99,
        "grad_health_step0_nonzero_finite": grad_health_step0_ok,
        "grad_health_step10_nonzero_finite": grad_health_step10_ok,
        "zero_nan_inf": zero_nan_inf,
    }
    return {
        "experiment_id": "EXP-N2-OVERFIT",
        "variant": variant,
        "device": str(dev),
        "use_fp16_amp": use_fp16_amp,
        "sdpa_backend": sdpa_backend,
        "seed": seed,
        "data_seed": data_seed,
        "batch_raw_seq_sha256": batch.raw_seq_sha256,
        "prefix_conflict_count": batch.prefix_conflict_count,
        "metrics": {
            "initial_loss_l0": l0,
            "final_loss": final_loss,
            "loss_reduction_ratio": reduction_ratio,
            "final_next_token_accuracy": final_acc,
            "final_correct_tokens": int(round(final_acc * tokens_per_step)),
            "total_tokens_in_microbatch": tokens_per_step,
            "steps_executed": counters.attempted_steps,
        },
        "throughput_counters": counters.to_dict(),
        "checks": checks,
        "passed": all(checks.values()),
    }


def evaluate_exp_n6a_records(
    step_records: list[dict[str, Any]],
    *,
    warmup_steps: int,
    counters_fp16: StepThroughputCounters,
    batch_parity_ok: bool,
    zero_nan_inf_weights: bool,
    zero_nan_inf_loss: bool,
    zero_nan_inf_valid_grad: bool,
) -> tuple[dict[str, Any], dict[str, bool], bool]:
    """Compute EXP-N6a summary metrics and pre-registered checks (F-01: absolute post-warmup diff)."""
    if not step_records:
        raise ValueError("step_records must be non-empty.")

    losses_fp32 = [float(r["loss_fp32"]) for r in step_records]
    losses_fp16 = [float(r["loss_fp16"]) for r in step_records]

    post_warmup_abs_diffs = [
        abs(float(r["loss_fp16"]) - float(r["loss_fp32"]))
        for r in step_records
        if int(r["step"]) >= warmup_steps
    ]
    post_warmup_max_abs_diff = max(post_warmup_abs_diffs) if post_warmup_abs_diffs else 0.0

    step0_abs_diff = abs(losses_fp16[0] - losses_fp32[0])
    last20_fp32 = sum(losses_fp32[-20:]) / len(losses_fp32[-20:])
    last20_fp16 = sum(losses_fp16[-20:]) / len(losses_fp16[-20:])
    last20_abs_diff = abs(last20_fp16 - last20_fp32)
    last20_rel_diff = last20_abs_diff / max(last20_fp32, 1e-6)
    drop_fp32 = losses_fp32[0] - last20_fp32
    drop_fp16 = losses_fp16[0] - last20_fp16

    metrics = {
        "step0_loss_fp32": losses_fp32[0],
        "step0_loss_fp16": losses_fp16[0],
        "step0_abs_diff": step0_abs_diff,
        "last20_mean_loss_fp32": last20_fp32,
        "last20_mean_loss_fp16": last20_fp16,
        "last20_abs_diff": last20_abs_diff,
        "last20_rel_diff": last20_rel_diff,
        "post_warmup_max_abs_diff": post_warmup_max_abs_diff,
        "net_loss_drop_fp32": drop_fp32,
        "net_loss_drop_fp16": drop_fp16,
        "final_grad_scale": float(step_records[-1]["grad_scale_after"]),
    }

    checks = {
        "batch_sha256_parity_100pct": batch_parity_ok,
        "zero_nan_inf_weights": zero_nan_inf_weights,
        "zero_nan_inf_loss": zero_nan_inf_loss,
        "zero_nan_inf_valid_grad": zero_nan_inf_valid_grad,
        "effective_optimizer_steps_ge_180": counters_fp16.effective_optimizer_steps >= 180,
        "skipped_steps_le_20": counters_fp16.skipped_steps <= 20,
        "max_consecutive_skipped_le_5": counters_fp16.max_consecutive_skipped_steps <= 5,
        "step0_abs_loss_diff_le_1e2": step0_abs_diff <= 1e-2,
        "last20_rel_diff_le_5pct": last20_rel_diff <= 0.05,
        "last20_abs_diff_le_0_15": last20_abs_diff <= 0.15,
        "post_warmup_max_abs_diff_le_0_50": post_warmup_max_abs_diff <= 0.50,
        "net_loss_drop_fp32_ge_0_10": drop_fp32 >= 0.10,
        "net_loss_drop_fp16_ge_0_10": drop_fp16 >= 0.10,
    }
    return metrics, checks, all(checks.values())


def run_exp_n6a(
    *,
    variant: str,
    device: str = "cuda",
    num_steps: int = 200,
    seed: int = 42,
    data_seed: int = 20260712,
    peak_lr: float = 3e-4,
    min_lr: float = 3e-5,
    warmup_steps: int = 20,
    weight_decay: float = 0.1,
    sdpa_backend: SDPABackendName = "auto",
    out_jsonl_path: Path | str | None = None,
) -> dict[str, Any]:
    """Execute EXP-N6a: 200-step FP16 AMP + GradScaler vs pure FP32 on identical batches.

    Strictly requires CUDA (refuses to emulate GPU FP16 AMP on CPU).
    """
    dev = torch.device(device)
    if dev.type != "cuda" or not torch.cuda.is_available():
        raise RuntimeError(
            "EXP-N6a requires a real CUDA GPU (NVIDIA T4 sm_75). Refusing CPU emulation."
        )

    cfg = config_for_variant(variant, seed=seed, dropout=0.0)
    model_fp32 = ThothGPTModern(cfg).to(dev)
    model_fp16 = ThothGPTModern(cfg).to(dev)
    init_l2_diff = _model_stochastic_l2_distance(model_fp32, model_fp16)
    if init_l2_diff != 0.0:
        raise RuntimeError(f"Initial weights diverged between FP32/FP16 branches: {init_l2_diff}")

    opt_fp32 = torch.optim.AdamW(
        model_fp32.build_adamw_param_groups(weight_decay=weight_decay),
        lr=peak_lr,
        betas=(0.9, 0.95),
        eps=1e-8,
    )
    opt_fp16 = torch.optim.AdamW(
        model_fp16.build_adamw_param_groups(weight_decay=weight_decay),
        lr=peak_lr,
        betas=(0.9, 0.95),
        eps=1e-8,
    )
    scaler = torch.amp.GradScaler(
        "cuda",
        init_scale=65536.0,
        growth_factor=2.0,
        backoff_factor=0.5,
        growth_interval=2000,
        enabled=True,
    )

    gen_fp32 = SyntheticBatchGenerator(
        vocab_size=cfg.vocab_size, data_seed=data_seed, markov_spec=DEFAULT_MARKOV_SPEC
    )
    gen_fp16 = SyntheticBatchGenerator(
        vocab_size=cfg.vocab_size, data_seed=data_seed, markov_spec=DEFAULT_MARKOV_SPEC
    )

    counters_fp32 = StepThroughputCounters()
    counters_fp16 = StepThroughputCounters()
    step_records: list[dict[str, Any]] = []

    zero_nan_inf_weights = True
    zero_nan_inf_loss = True
    zero_nan_inf_valid_grad = True
    batch_parity_ok = True

    model_fp32.train()
    model_fp16.train()

    for step in range(num_steps):
        lr_now = cosine_lr_with_warmup(
            step,
            peak_lr=peak_lr,
            min_lr=min_lr,
            warmup_steps=warmup_steps,
            total_steps=num_steps,
        )
        for pg in opt_fp32.param_groups:
            pg["lr"] = lr_now
        for pg in opt_fp16.param_groups:
            pg["lr"] = lr_now

        b32_cpu = gen_fp32.structured_markov_stream(step_idx=step, batch_size=4, seq_len=256)
        b16_cpu = gen_fp16.structured_markov_stream(step_idx=step, batch_size=4, seq_len=256)
        if b32_cpu.raw_seq_sha256 != b16_cpu.raw_seq_sha256:
            batch_parity_ok = False
            raise RuntimeError(f"Batch SHA-256 mismatch at step {step}!")

        b32 = b32_cpu.to_device(dev)
        b16 = b16_cpu.to_device(dev)
        tokens_in_step = int(b32.input_ids.numel())

        # --- FP32 reference step ---
        _sync_if_cuda(dev)
        t0 = now_perf()
        opt_fp32.zero_grad(set_to_none=True)
        _, loss32 = model_fp32(b32.input_ids, b32.targets, sdpa_backend=sdpa_backend)
        assert loss32 is not None
        loss32_val = float(loss32.item())
        loss32.backward()
        gn32 = float(torch.nn.utils.clip_grad_norm_(model_fp32.parameters(), max_norm=1.0).item())
        opt_fp32.step()
        _sync_if_cuda(dev)
        dt32 = now_perf() - t0
        counters_fp32.record_step(
            tokens_in_step=tokens_in_step, optimizer_updated=True, step_wall_seconds=dt32
        )

        # --- FP16 AMP + GradScaler step ---
        _sync_if_cuda(dev)
        t1 = now_perf()
        opt_fp16.zero_grad(set_to_none=True)
        with torch.amp.autocast(device_type="cuda", dtype=torch.float16, enabled=True):
            _, loss16 = model_fp16(b16.input_ids, b16.targets, sdpa_backend=sdpa_backend)
        assert loss16 is not None
        loss16_val = float(loss16.item())
        scaler.scale(loss16).backward()
        scaler.unscale_(opt_fp16)
        gn16 = float(torch.nn.utils.clip_grad_norm_(model_fp16.parameters(), max_norm=1.0).item())
        scale_before = float(scaler.get_scale())
        scaler.step(opt_fp16)
        scaler.update()
        scale_after = float(scaler.get_scale())
        skipped = scale_after < scale_before
        _sync_if_cuda(dev)
        dt16 = now_perf() - t1
        counters_fp16.record_step(
            tokens_in_step=tokens_in_step,
            optimizer_updated=not skipped,
            step_wall_seconds=dt16,
        )

        w32_fin = _all_weights_finite(model_fp32)
        w16_fin = _all_weights_finite(model_fp16)
        if not (w32_fin and w16_fin):
            zero_nan_inf_weights = False
        if not (math.isfinite(loss32_val) and math.isfinite(loss16_val)):
            zero_nan_inf_loss = False
        if not math.isfinite(gn32):
            zero_nan_inf_valid_grad = False
        if (not skipped) and (not math.isfinite(gn16)):
            zero_nan_inf_valid_grad = False

        signed_loss_diff = loss16_val - loss32_val
        abs_loss_diff = abs(signed_loss_diff)

        step_records.append(
            {
                "step": step,
                "batch_raw_seq_sha256": b32_cpu.raw_seq_sha256,
                "lr": lr_now,
                "loss_fp32": loss32_val,
                "loss_fp16": loss16_val,
                "signed_loss_diff": signed_loss_diff,
                "abs_loss_diff": abs_loss_diff,
                "grad_norm_fp32_pre_clip": gn32,
                "grad_norm_fp16_pre_clip": gn16,
                "grad_scale_before": scale_before,
                "grad_scale_after": scale_after,
                "skipped": skipped,
                "weights_finite_fp32": w32_fin,
                "weights_finite_fp16": w16_fin,
            }
        )

    if out_jsonl_path is not None:
        out_p = Path(out_jsonl_path)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        with out_p.open("w", encoding="utf-8") as f:
            for rec in step_records:
                f.write(json.dumps(rec, sort_keys=True) + "\n")

    metrics, checks, passed = evaluate_exp_n6a_records(
        step_records,
        warmup_steps=warmup_steps,
        counters_fp16=counters_fp16,
        batch_parity_ok=batch_parity_ok,
        zero_nan_inf_weights=zero_nan_inf_weights,
        zero_nan_inf_loss=zero_nan_inf_loss,
        zero_nan_inf_valid_grad=zero_nan_inf_valid_grad,
    )
    return {
        "experiment_id": "EXP-N6a",
        "variant": variant,
        "device": str(dev),
        "sdpa_backend": sdpa_backend,
        "seed": seed,
        "data_seed": data_seed,
        "markov_stream_spec": DEFAULT_MARKOV_SPEC.to_dict(),
        "metrics": metrics,
        "throughput_counters_fp32": counters_fp32.to_dict(),
        "throughput_counters_fp16": counters_fp16.to_dict(),
        "checks": checks,
        "passed": passed,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="THOTH.ai M2-A Synthetic Experiment Runner")
    parser.add_argument("--exp", choices=["EXP-N1", "EXP-N2", "EXP-N6a"], required=True)
    parser.add_argument("--variant", choices=list(ALLOWED_M2A_VARIANTS), default="A-Nano-Subword")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--fp16-amp", action="store_true")
    parser.add_argument("--out-json", type=str, default=None)
    parser.add_argument("--out-jsonl", type=str, default=None)
    args = parser.parse_args()

    if args.exp == "EXP-N1":
        result = run_exp_n1(variant=args.variant, device=args.device)
    elif args.exp == "EXP-N2":
        causal = run_exp_n2_causal(variant=args.variant, device=args.device)
        overfit = run_exp_n2_overfit(
            variant=args.variant, device=args.device, use_fp16_amp=args.fp16_amp
        )
        result = {
            "experiment_id": "EXP-N2",
            "variant": args.variant,
            "causal": causal,
            "overfit": overfit,
            "passed": bool(causal["passed"] and overfit["passed"]),
        }
    else:
        result = run_exp_n6a(
            variant=args.variant,
            device=args.device,
            out_jsonl_path=args.out_jsonl,
        )

    payload = json.dumps(result, indent=2, sort_keys=True)
    if args.out_json:
        p = Path(args.out_json)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(payload + "\n", encoding="utf-8")
    print(payload)
    if not result["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
