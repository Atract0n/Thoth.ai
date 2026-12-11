"""Etapa B: Direct forward/backward causality tests and negative controls NC-1, NC-2, NC-3 (B03)."""

from __future__ import annotations

import pytest
import torch
import torch.nn.functional as F

from thoth_neural.batches import (
    BatchAlignmentError,
    align_next_token_batch,
    validate_next_token_alignment,
)
from thoth_neural.config import a_nano_byte_config
from thoth_neural.model import ThothGPTModern
from train import run_exp_n2_causal

pytestmark = pytest.mark.m2a_causal


@pytest.mark.parametrize("variant", ["A-Nano-Subword", "A-Nano-Byte"])
def test_exp_n2_direct_forward_and_backward_causality_fp32(variant: str) -> None:
    torch.use_deterministic_algorithms(True)
    try:
        report = run_exp_n2_causal(
            variant=variant,
            device="cpu",
            seed=42,
            data_seed=20260712,
            cut_positions=(0, 1, 32, 62),
            sdpa_backend="math",
        )
    finally:
        torch.use_deterministic_algorithms(False)

    assert report["passed"] is True, f"Causality test failed for {variant}: {report}"
    assert len(report["cuts"]) == 4
    for cut in report["cuts"]:
        assert cut["fwd_prefix_max_abs_diff"] == 0.0
        assert cut["fwd_future_max_abs_diff"] > 0.0
        assert cut["bwd_future_emb_act_max_abs_grad"] == 0.0
        assert cut["bwd_present_emb_act_max_abs_grad"] > 0.0


def test_backward_causality_uses_per_position_embedding_activations_not_w_emb_grad() -> None:
    """Prove per-position h_emb.retain_grad() distinguishes repeated tokens across t."""
    model = ThothGPTModern(a_nano_byte_config(seed=42))
    model.eval()
    # Intentionally repeat token ID 42 in both past (pos 1) and future (pos 10)
    raw = torch.full((1, 17), 42, dtype=torch.int64)
    raw[0, 3] = 55
    batch = align_next_token_batch(raw, mode="repeated_token_test", vocab_size=260, data_seed=1)

    t = 4
    captured: dict[str, torch.Tensor] = {}

    def _hook(_m: torch.nn.Module, _i: tuple[torch.Tensor, ...], out: torch.Tensor) -> None:
        out.retain_grad()
        captured["h_emb"] = out

    h = model.tok_emb.register_forward_hook(_hook)
    try:
        model.zero_grad(set_to_none=True)
        logits, _ = model(batch.input_ids, sdpa_backend="math")
        loss_t = logits[:, t, :].sum()
        loss_t.backward()
    finally:
        h.remove()

    # Aggregated W_emb.grad[42] is NON-ZERO because token 42 appears at positions <= t!
    assert model.tok_emb.weight.grad is not None
    assert float(model.tok_emb.weight.grad[42].abs().max().item()) > 0.0

    # Per-position embedding activations h_emb.grad at future positions t+1..T-1 MUST be exact 0.0!
    h_emb_grad = captured["h_emb"].grad
    assert h_emb_grad is not None
    assert float(h_emb_grad[:, t + 1 :, :].abs().max().item()) == 0.0
    assert float(h_emb_grad[:, t, :].abs().max().item()) > 0.0


def test_negative_controls_nc1_and_nc2_detect_non_causal_attention(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """NC-1 (forward) and NC-2 (backward): deliberately non-causal SDPA MUST fail both checks."""
    orig_sdpa = F.scaled_dot_product_attention

    def _sabotaged_non_causal_sdpa(
        query: torch.Tensor,
        key: torch.Tensor,
        value: torch.Tensor,
        attn_mask: torch.Tensor | None = None,
        dropout_p: float = 0.0,
        is_causal: bool = False,
        **kwargs: object,
    ) -> torch.Tensor:
        return orig_sdpa(
            query, key, value, attn_mask=None, dropout_p=dropout_p, is_causal=False, **kwargs
        )

    monkeypatch.setattr(F, "scaled_dot_product_attention", _sabotaged_non_causal_sdpa)
    report = run_exp_n2_causal(
        variant="A-Nano-Byte",
        device="cpu",
        seed=42,
        data_seed=20260712,
        cut_positions=(0, 32),
        sdpa_backend="math",
    )
    assert report["passed"] is False
    # Both NC-1 (forward) and NC-2 (backward) MUST catch the non-causal leak!
    for cut in report["cuts"]:
        assert cut["fwd_prefix_max_abs_diff"] > 0.0, "NC-1 failed to detect forward leak!"
        assert cut["bwd_future_emb_act_max_abs_grad"] > 0.0, "NC-2 failed to detect backward leak!"


def test_negative_control_nc3_alignment_rejects_unshifted_and_allows_legitimate_repeats() -> None:
    """NC-3 (Audit Adjustment #6): validate shift against original raw_seq without banning repeats."""
    # Case 1: Legitimate repeated tokens inside raw_seq -> MUST PASS!
    raw_with_repeats = torch.tensor([[5, 5, 5, 12, 12, 19, 20]], dtype=torch.int64)
    aligned = align_next_token_batch(
        raw_with_repeats, mode="nc3_repeat_ok", vocab_size=260, data_seed=1
    )
    # Note: input_ids[0, 0] == targets[0, 0] == 5 is a legitimate repeat, NOT target leakage
    assert int(aligned.input_ids[0, 0].item()) == int(aligned.targets[0, 0].item()) == 5
    validate_next_token_alignment(raw_with_repeats, aligned.input_ids, aligned.targets)

    # Case 2: Unshifted targets (targets == raw_seq[:, :-1]) -> MUST FAIL!
    unshifted_targets = raw_with_repeats[:, :-1].clone()
    with pytest.raises(BatchAlignmentError, match="targets does not match"):
        validate_next_token_alignment(raw_with_repeats, aligned.input_ids, unshifted_targets)

    # Case 3: Corrupted input_ids (input_ids == raw_seq[:, 1:]) -> MUST FAIL!
    shifted_inputs = raw_with_repeats[:, 1:].clone()
    with pytest.raises(BatchAlignmentError, match="input_ids does not match"):
        validate_next_token_alignment(raw_with_repeats, shifted_inputs, aligned.targets)
