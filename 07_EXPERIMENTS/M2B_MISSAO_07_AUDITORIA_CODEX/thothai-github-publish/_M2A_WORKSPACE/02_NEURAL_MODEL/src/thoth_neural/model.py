"""Thoth-GPT-Modern pure statistical causal language model (M2-A).

Private and proprietary (D-019).
- Zero external pretrained weights (INV-01).
- Zero coupling to thoth_memory, thoth_cognitive or thoth_adapter (INV-02).
- Mandatory tied embeddings (W_lm = W_emb^T), FP32 RMSNorm/RoPE/LM Head/Cross-Entropy.
- Real runtime parameter audit by traversing actual module parameters (not hardcoded constants).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import torch
import torch.nn as nn
import torch.nn.functional as F

from thoth_neural.config import ThothModelConfig
from thoth_neural.layers import (
    CausalSelfAttention,
    RMSNorm,
    RotaryEmbedding,
    SDPABackendName,
    SwiGLUFFN,
    TransformerBlock,
)


@dataclass(frozen=True)
class ParameterAuditReport:
    """Real parameter count audit computed dynamically from model tensors."""

    variant: str
    n_total: int
    n_emb: int
    n_non_emb: int
    n_non_emb_matmul: int
    n_rmsnorm: int
    n_other_non_matmul_trainable: int
    n_matmul_total: int
    p_bloco_mha_matmul: int
    p_bloco_ffn_matmul: int
    p_bloco_matmul: int
    p_bloco_rmsnorm: int
    p_bloco_total: int
    per_block_counts: tuple[dict[str, int], ...]
    tied_embeddings_verified: bool
    bias_param_count: int
    non_trainable_param_count: int
    reconciled: bool

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["per_block_counts"] = list(self.per_block_counts)
        return data


class ThothGPTModern(nn.Module):
    """Decoder-Only Transformer for causal next-token prediction (Thoth-GPT-Modern)."""

    def __init__(self, config: ThothModelConfig) -> None:
        super().__init__()
        self.config = config

        self.tok_emb = nn.Embedding(config.vocab_size, config.d_model)
        self.emb_dropout = nn.Dropout(config.dropout)
        self.rope = RotaryEmbedding(
            d_head=config.d_head,
            max_seq_len=config.max_seq_len,
            theta=config.rope_theta,
        )
        self.blocks = nn.ModuleList(
            [TransformerBlock(config) for _ in range(config.n_layers)]
        )
        self.norm_f = RMSNorm(config.d_model, eps=config.norm_eps)
        self.lm_head = nn.Linear(config.d_model, config.vocab_size, bias=False)

        # Mandatory tied embeddings invariant (W_lm = W_emb^T via shared Parameter storage)
        self.lm_head.weight = self.tok_emb.weight

        self._init_weights_from_scratch(seed=config.seed)

    def _init_weights_from_scratch(self, *, seed: int) -> None:
        """Initialize all weights from scratch under an isolated deterministic CPU generator.

        Distinction per B01:
        - Embedding and linear weights: random Normal(0, init_std), with residual output
          projections (attn.o_proj, ffn.w_down) scaled by 1 / sqrt(2 * n_layers).
        - RMSNorm scales: deterministic ones (1.0).
        """
        gen = torch.Generator(device="cpu")
        gen.manual_seed(seed)

        with torch.no_grad():
            # Embedding (shared with lm_head)
            self.tok_emb.weight.normal_(
                mean=0.0, std=self.config.init_std, generator=gen
            )

            std_base = self.config.init_std
            std_res = self.config.residual_init_std

            for block in self.blocks:
                assert isinstance(block, TransformerBlock)
                block.norm_attn.weight.fill_(1.0)
                block.attn.q_proj.weight.normal_(mean=0.0, std=std_base, generator=gen)
                block.attn.k_proj.weight.normal_(mean=0.0, std=std_base, generator=gen)
                block.attn.v_proj.weight.normal_(mean=0.0, std=std_base, generator=gen)
                block.attn.o_proj.weight.normal_(mean=0.0, std=std_res, generator=gen)

                block.norm_ffn.weight.fill_(1.0)
                block.ffn.w_gate.weight.normal_(mean=0.0, std=std_base, generator=gen)
                block.ffn.w_up.weight.normal_(mean=0.0, std=std_base, generator=gen)
                block.ffn.w_down.weight.normal_(mean=0.0, std=std_res, generator=gen)

            self.norm_f.weight.fill_(1.0)

    def forward(
        self,
        input_ids: torch.Tensor,
        targets: torch.Tensor | None = None,
        *,
        sdpa_backend: SDPABackendName = "auto",
    ) -> tuple[torch.Tensor, torch.Tensor | None]:
        """Forward pass returning FP32 logits (B, T, V) and optional FP32 CE loss.

        Alignment invariant (B03): targets must already be shifted by +1 outside the model
        (input_ids = seq[:, :-1], targets = seq[:, 1:], identical shapes (B, T)).
        """
        if input_ids.ndim != 2:
            raise ValueError(
                f"input_ids must have shape (B, T), got {tuple(input_ids.shape)}."
            )
        if input_ids.dtype not in (torch.int64, torch.int32, torch.long):
            raise TypeError(f"input_ids must be integer tensor, got {input_ids.dtype}.")
        bsz, seq_len = input_ids.shape
        if seq_len == 0 or seq_len > self.config.max_seq_len:
            raise ValueError(
                f"seq_len must be in [1, {self.config.max_seq_len}], got {seq_len}."
            )

        x = self.emb_dropout(self.tok_emb(input_ids))
        for block in self.blocks:
            x = block(x, self.rope, sdpa_backend=sdpa_backend)

        # Final RMSNorm, tied LM Head projection, and Cross-Entropy strictly in FP32
        device_type = x.device.type if x.device.type in ("cuda", "cpu") else "cpu"
        with torch.amp.autocast(device_type=device_type, enabled=False):
            x_f32 = self.norm_f(x.float())
            logits = F.linear(x_f32, self.lm_head.weight.float(), bias=None)
            loss: torch.Tensor | None = None
            if targets is not None:
                if targets.shape != (bsz, seq_len):
                    raise ValueError(
                        f"targets shape {tuple(targets.shape)} must match "
                        f"input_ids shape {(bsz, seq_len)} (single external shift)."
                    )
                loss = F.cross_entropy(
                    logits.reshape(-1, self.config.vocab_size),
                    targets.reshape(-1).long(),
                )
        return logits, loss

    def parameter_audit(self) -> ParameterAuditReport:
        """Count real parameters dynamically from unique model parameter tensors."""
        tied_verified = (
            self.lm_head.weight is self.tok_emb.weight
            and self.lm_head.weight.data_ptr() == self.tok_emb.weight.data_ptr()
        )

        # Deduplicate trainable parameters by object id and underlying storage pointer
        seen_ids: set[int] = set()
        seen_ptrs: set[int] = set()
        unique_trainable: list[tuple[str, nn.Parameter]] = []
        non_trainable_count = 0
        bias_count = 0

        for name, param in self.named_parameters(remove_duplicate=False):
            pid = id(param)
            ptr = param.data_ptr()
            if pid in seen_ids or ptr in seen_ptrs:
                continue
            seen_ids.add(pid)
            seen_ptrs.add(ptr)
            if not param.requires_grad:
                non_trainable_count += param.numel()
                continue
            if name.endswith(".bias"):
                bias_count += param.numel()
            unique_trainable.append((name, param))

        n_total = sum(p.numel() for _, p in unique_trainable)

        # Classify every unique trainable parameter by owning module type
        param_id_to_class: dict[int, str] = {}
        for _, module in self.named_modules():
            for pname, p in module.named_parameters(recurse=False):
                pid = id(p)
                if pid in param_id_to_class:
                    continue
                if isinstance(module, nn.Embedding):
                    param_id_to_class[pid] = "embedding"
                elif isinstance(module, RMSNorm):
                    param_id_to_class[pid] = "rmsnorm"
                elif isinstance(module, nn.Linear) and pname == "weight":
                    param_id_to_class[pid] = "linear_matmul"
                else:
                    param_id_to_class[pid] = "other_non_matmul"

        n_emb = 0
        n_rmsnorm = 0
        n_non_emb_matmul = 0
        n_other_non_matmul = 0

        for _, p in unique_trainable:
            cls_name = param_id_to_class.get(id(p), "other_non_matmul")
            if cls_name == "embedding":
                n_emb += p.numel()
            elif cls_name == "rmsnorm":
                n_rmsnorm += p.numel()
            elif cls_name == "linear_matmul":
                n_non_emb_matmul += p.numel()
            else:
                n_other_non_matmul += p.numel()

        # Per-block dynamic breakdown
        per_block: list[dict[str, int]] = []
        for idx, block in enumerate(self.blocks):
            assert isinstance(block, TransformerBlock)
            mha_matmul = sum(
                p.numel()
                for m in block.attn.modules()
                if isinstance(m, nn.Linear)
                for p in m.parameters(recurse=False)
                if p.requires_grad
            )
            ffn_matmul = sum(
                p.numel()
                for m in block.ffn.modules()
                if isinstance(m, nn.Linear)
                for p in m.parameters(recurse=False)
                if p.requires_grad
            )
            blk_rmsnorm = sum(
                p.numel()
                for m in block.modules()
                if isinstance(m, RMSNorm)
                for p in m.parameters(recurse=False)
                if p.requires_grad
            )
            blk_matmul = mha_matmul + ffn_matmul
            blk_total = blk_matmul + blk_rmsnorm
            per_block.append(
                {
                    "block_index": idx,
                    "mha_matmul": mha_matmul,
                    "ffn_matmul": ffn_matmul,
                    "block_matmul": blk_matmul,
                    "block_rmsnorm": blk_rmsnorm,
                    "block_total": blk_total,
                }
            )

        n_non_emb = n_total - n_emb
        n_matmul_total = n_total - n_rmsnorm - n_other_non_matmul
        reconciled = (
            tied_verified
            and bias_count == 0
            and non_trainable_count == 0
            and (n_total == n_matmul_total + n_rmsnorm + n_other_non_matmul)
            and (n_non_emb == n_non_emb_matmul + n_rmsnorm + n_other_non_matmul)
            and (n_matmul_total == n_emb + n_non_emb_matmul)
        )

        first_blk = per_block[0]
        return ParameterAuditReport(
            variant=self.config.variant,
            n_total=n_total,
            n_emb=n_emb,
            n_non_emb=n_non_emb,
            n_non_emb_matmul=n_non_emb_matmul,
            n_rmsnorm=n_rmsnorm,
            n_other_non_matmul_trainable=n_other_non_matmul,
            n_matmul_total=n_matmul_total,
            p_bloco_mha_matmul=first_blk["mha_matmul"],
            p_bloco_ffn_matmul=first_blk["ffn_matmul"],
            p_bloco_matmul=first_blk["block_matmul"],
            p_bloco_rmsnorm=first_blk["block_rmsnorm"],
            p_bloco_total=first_blk["block_total"],
            per_block_counts=tuple(per_block),
            tied_embeddings_verified=tied_verified,
            bias_param_count=bias_count,
            non_trainable_param_count=non_trainable_count,
            reconciled=reconciled,
        )

    def build_adamw_param_groups(self, *, weight_decay: float) -> list[dict[str, Any]]:
        """Partition trainable parameters for AdamW excluding 1D norms and embeddings from WD."""
        decay_params: list[nn.Parameter] = []
        no_decay_params: list[nn.Parameter] = []
        emb_id = id(self.tok_emb.weight)

        seen: set[int] = set()
        for _, param in self.named_parameters():
            if not param.requires_grad or id(param) in seen:
                continue
            seen.add(id(param))
            if param.ndim < 2 or id(param) == emb_id:
                no_decay_params.append(param)
            else:
                decay_params.append(param)

        return [
            {"params": decay_params, "weight_decay": weight_decay},
            {"params": no_decay_params, "weight_decay": 0.0},
        ]
