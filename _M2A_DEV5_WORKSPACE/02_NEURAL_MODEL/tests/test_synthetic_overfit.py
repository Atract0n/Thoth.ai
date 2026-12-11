"""Etapa B: Synthetic micro-batch overfit (EXP-N2 Part B) and atomic safetensors checkpoint tests."""

from __future__ import annotations

from pathlib import Path

import pytest
import torch

from checkpoint_io import (
    LATEST_COMMIT_FILENAME,
    MANIFEST_FILENAME,
    META_FILENAME,
    WEIGHTS_FILENAME,
    CheckpointIntegrityError,
    load_latest_checkpoint,
    save_checkpoint_generation,
)
from thoth_neural.batches import SyntheticBatchGenerator
from thoth_neural.config import a_nano_byte_config
from thoth_neural.model import ThothGPTModern
from train import run_exp_n2_overfit

pytestmark = pytest.mark.m2a_overfit


def test_exp_n2_synthetic_overfit_cpu_byte_meets_all_preregistered_criteria() -> None:
    """Validate full EXP-N2 Part B pre-registered thresholds on A-Nano-Byte in CPU FP32."""
    report = run_exp_n2_overfit(
        variant="A-Nano-Byte",
        device="cpu",
        use_fp16_amp=False,
        seed=42,
        data_seed=20260712,
        max_steps=300,
        early_stop_consecutive=5,
        learning_rate=1e-3,
        sdpa_backend="math",
    )
    assert report["passed"] is True, f"EXP-N2 overfit failed: {report}"
    assert report["prefix_conflict_count"] == 0
    assert report["metrics"]["final_loss"] <= 0.10
    assert report["metrics"]["loss_reduction_ratio"] >= 0.95
    assert report["metrics"]["final_next_token_accuracy"] >= 0.99
    assert report["checks"]["grad_health_step0_nonzero_finite"] is True
    assert report["checks"]["grad_health_step10_nonzero_finite"] is True
    assert report["checks"]["zero_nan_inf"] is True


def test_atomic_generation_checkpoint_roundtrip_crash_preservation_and_1byte_tamper(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Validate Adjustment #2: safetensors deduplication, atomic commit, crash recovery, tamper."""
    import checkpoint_io as ckpt_mod
    import os

    ckpt_root = tmp_path / "staging_ckpts"
    model_v1 = ThothGPTModern(a_nano_byte_config(seed=42))
    model_v1.eval()

    gen = SyntheticBatchGenerator(vocab_size=260, data_seed=20260712)
    probe_batch = gen.uniform_non_special(batch_size=2, seq_len=32)
    with torch.no_grad():
        logits_v1_before, _ = model_v1(probe_batch.input_ids, sdpa_backend="math")

    # 1. Save Generation 1 (step=10)
    r1 = save_checkpoint_generation(model_v1, ckpt_root, step=10, data_seed=20260712)
    assert r1.generation_dir.is_dir()
    assert (r1.generation_dir / WEIGHTS_FILENAME).is_file()
    assert r1.commit_path.is_file()

    # Reload Generation 1 and verify bit-for-bit FP32 logits + tied storage sharing
    restored_v1, meta_v1 = load_latest_checkpoint(ckpt_root, device="cpu")
    assert meta_v1["step"] == 10
    assert meta_v1["tied_weights"] == {"lm_head.weight": "tok_emb.weight"}
    assert "lm_head.weight" not in meta_v1["tensor_keys"]
    assert restored_v1.lm_head.weight is restored_v1.tok_emb.weight
    assert restored_v1.lm_head.weight.data_ptr() == restored_v1.tok_emb.weight.data_ptr()
    restored_v1.eval()
    with torch.no_grad():
        logits_v1_after, _ = restored_v1(probe_batch.input_ids, sdpa_backend="math")
    assert torch.equal(logits_v1_before, logits_v1_after)

    # 2. Simulate real crash right at atomic commit pointer swap for Gen 2 -> Gen 1 MUST remain intact!
    model_v2 = ThothGPTModern(a_nano_byte_config(seed=1337))
    real_replace = os.replace

    def _crash_on_commit(src: Path | str, dst: Path | str) -> None:
        if Path(dst).name == LATEST_COMMIT_FILENAME:
            raise OSError("Simulated power loss during atomic LATEST_COMMIT.json swap")
        real_replace(src, dst)

    with monkeypatch.context() as mp:
        mp.setattr(ckpt_mod.os, "replace", _crash_on_commit)
        with pytest.raises(OSError, match="Simulated power loss"):
            save_checkpoint_generation(model_v2, ckpt_root, step=25, data_seed=20260712)

    # Latest committed checkpoint must still be Generation 1 (step=10), bit-for-bit intact!
    still_v1, meta_still_v1 = load_latest_checkpoint(ckpt_root, device="cpu")
    assert meta_still_v1["step"] == 10
    assert meta_still_v1["generation_id"] == r1.generation_id
    still_v1.eval()
    with torch.no_grad():
        logits_still_v1, _ = still_v1(probe_batch.input_ids, sdpa_backend="math")
    assert torch.equal(logits_v1_before, logits_still_v1)

    # 3. Complete Generation 2 (step=25) -> atomic pointer advances to step=25
    r2 = save_checkpoint_generation(model_v2, ckpt_root, step=25, data_seed=20260712)
    restored_v2, meta_v2 = load_latest_checkpoint(ckpt_root, device="cpu")
    assert meta_v2["step"] == 25
    assert meta_v2["generation_id"] == r2.generation_id

    # 4. 1-byte corruption detection on EVERY artifact (weights, meta, manifest, commit pointer)
    for rel_target in (
        r2.generation_dir / WEIGHTS_FILENAME,
        r2.generation_dir / META_FILENAME,
        r2.generation_dir / MANIFEST_FILENAME,
        ckpt_root / LATEST_COMMIT_FILENAME,
    ):
        original_bytes = rel_target.read_bytes()
        try:
            corrupted = bytearray(original_bytes)
            mid = len(corrupted) // 2
            corrupted[mid] ^= 0x01
            rel_target.write_bytes(bytes(corrupted))
            with pytest.raises(CheckpointIntegrityError):
                _ = load_latest_checkpoint(ckpt_root, device="cpu")
        finally:
            rel_target.write_bytes(original_bytes)

    # Restored bytes reload cleanly again
    _, meta_ok = load_latest_checkpoint(ckpt_root, device="cpu")
    assert meta_ok["generation_id"] == r2.generation_id


def test_exp_n2_synthetic_overfit_cpu_subword_meets_all_preregistered_criteria() -> None:
    """F-07: Automated synthetic overfit coverage for A-Nano-Subword under identical criteria."""
    report = run_exp_n2_overfit(
        variant="A-Nano-Subword",
        device="cpu",
        use_fp16_amp=False,
        seed=42,
        data_seed=20260712,
        max_steps=300,
        early_stop_consecutive=5,
        learning_rate=1e-3,
        sdpa_backend="math",
    )
    assert report["passed"] is True, f"EXP-N2 Subword overfit failed: {report}"
    assert report["prefix_conflict_count"] == 0
    assert report["metrics"]["steps_executed"] <= 300
    assert report["metrics"]["final_loss"] <= 0.10
    assert report["metrics"]["loss_reduction_ratio"] >= 0.95
    assert report["metrics"]["final_next_token_accuracy"] >= 0.99
    assert report["checks"]["grad_health_step0_nonzero_finite"] is True
    assert report["checks"]["grad_health_step10_nonzero_finite"] is True
    assert report["checks"]["zero_nan_inf"] is True
