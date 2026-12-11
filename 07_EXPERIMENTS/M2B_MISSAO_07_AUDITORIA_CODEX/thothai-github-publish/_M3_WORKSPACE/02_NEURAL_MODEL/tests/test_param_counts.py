"""Etapa B: Real parameter counts, tied embeddings, and AdamW decay partition tests (EXP-N1)."""

from __future__ import annotations

import pytest
import torch

from thoth_neural.config import (
    ThothModelConfig,
    a_nano_byte_config,
    a_nano_subword_config,
    config_for_variant,
)
from thoth_neural.model import ThothGPTModern

pytestmark = pytest.mark.m2a_params


@pytest.mark.parametrize(
    ("variant", "exp_total", "exp_emb", "exp_matmul"),
    [
        ("A-Nano-Subword", 13_767_552, 3_145_728, 13_762_560),
        ("A-Nano-Byte", 10_721_664, 99_840, 10_716_672),
    ],
)
def test_exact_real_parameter_counts_and_block_breakdown(
    variant: str, exp_total: int, exp_emb: int, exp_matmul: int
) -> None:
    cfg = config_for_variant(variant, seed=42)
    model = ThothGPTModern(cfg)
    audit = model.parameter_audit()

    # Cross-check against PyTorch's native unique model.parameters() sum
    direct_torch_total = sum(p.numel() for p in model.parameters())
    assert direct_torch_total == exp_total
    assert audit.n_total == exp_total
    assert audit.n_emb == exp_emb
    assert audit.n_non_emb == 10_621_824
    assert audit.n_non_emb_matmul == 10_616_832
    assert audit.n_rmsnorm == 4_992
    assert audit.n_other_non_matmul_trainable == 0
    assert audit.n_matmul_total == exp_matmul

    # Explicit B01 block separation
    assert audit.p_bloco_mha_matmul == 589_824
    assert audit.p_bloco_ffn_matmul == 1_179_648
    assert audit.p_bloco_matmul == 1_769_472
    assert audit.p_bloco_rmsnorm == 768
    assert audit.p_bloco_total == 1_770_240
    assert len(audit.per_block_counts) == 6
    for blk in audit.per_block_counts:
        assert blk["block_matmul"] == 1_769_472
        assert blk["block_rmsnorm"] == 768
        assert blk["block_total"] == 1_770_240

    assert audit.tied_embeddings_verified is True
    assert audit.bias_param_count == 0
    assert audit.non_trainable_param_count == 0
    assert audit.reconciled is True


def test_tied_embeddings_share_exact_underlying_storage() -> None:
    model = ThothGPTModern(a_nano_byte_config(seed=42))
    assert model.lm_head.weight is model.tok_emb.weight
    assert model.lm_head.weight.data_ptr() == model.tok_emb.weight.data_ptr()
    with torch.no_grad():
        orig = float(model.lm_head.weight[5, 0].item())
        model.tok_emb.weight[5, 0] = orig + 0.12345
        assert float(model.lm_head.weight[5, 0].item()) == pytest.approx(orig + 0.12345, abs=1e-6)


def test_config_rejects_untied_embeddings_bias_and_a_small() -> None:
    with pytest.raises(ValueError, match="tie_embeddings=True"):
        ThothModelConfig(variant="A-Nano-Byte", vocab_size=260, tie_embeddings=False)
    with pytest.raises(ValueError, match="bias=False"):
        ThothModelConfig(variant="A-Nano-Byte", vocab_size=260, bias=True)
    with pytest.raises(ValueError, match="Unsupported variant 'A-Small'"):
        ThothModelConfig(
            variant="A-Small",
            vocab_size=16384,
            d_model=512,
            n_layers=8,
            n_heads=8,
            n_kv_heads=4,
            d_ff=1408,
        )


def test_adamw_param_groups_exclude_1d_rmsnorm_and_embeddings_from_weight_decay() -> None:
    model = ThothGPTModern(a_nano_subword_config(seed=42))
    groups = model.build_adamw_param_groups(weight_decay=0.1)
    assert len(groups) == 2
    decay_group, no_decay_group = groups
    assert decay_group["weight_decay"] == 0.1
    assert no_decay_group["weight_decay"] == 0.0

    decay_numel = sum(p.numel() for p in decay_group["params"])
    no_decay_numel = sum(p.numel() for p in no_decay_group["params"])
    assert decay_numel == 10_616_832
    assert no_decay_numel == 3_145_728 + 4_992
    assert decay_numel + no_decay_numel == 13_767_552

    no_decay_ids = {id(p) for p in no_decay_group["params"]}
    assert id(model.tok_emb.weight) in no_decay_ids
    assert id(model.norm_f.weight) in no_decay_ids
