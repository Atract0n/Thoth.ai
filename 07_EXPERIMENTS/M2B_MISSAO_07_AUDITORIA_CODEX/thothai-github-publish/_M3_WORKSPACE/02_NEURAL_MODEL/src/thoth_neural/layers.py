"""Core neural building blocks for Thoth-GPT-Modern (M2-A).

Private and proprietary (D-019). Pure statistical Transformer Decoder-Only layers:
- RMSNorm (strict FP32 internal computation)
- RotaryEmbedding / RoPE (strict FP32 internal computation, non-trainable buffers)
- CausalSelfAttention (bias-free, explicit SDPA backend selection without silent fallback)
- SwiGLUFFN (3 bias-free linear projections)
- TransformerBlock (Pre-Norm residual block)
"""

from __future__ import annotations

from typing import Literal

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.nn.attention import SDPBackend, sdpa_kernel

from thoth_neural.config import ThothModelConfig

SDPABackendName = Literal["auto", "math", "efficient"]


class SDPABackendUnavailableError(RuntimeError):
    """Raised when an explicitly forced PyTorch SDPA backend cannot execute."""


class RMSNorm(nn.Module):
    """Root Mean Square Layer Normalization computed strictly in FP32."""

    def __init__(self, dim: int, eps: float = 1e-5) -> None:
        super().__init__()
        self.dim = dim
        self.eps = eps
        self.weight = nn.Parameter(torch.ones(dim, dtype=torch.float32))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        orig_dtype = x.dtype
        x_f32 = x.float()
        inv_rms = torch.rsqrt(x_f32.pow(2).mean(dim=-1, keepdim=True) + self.eps)
        out = x_f32 * inv_rms * self.weight.float()
        return out.to(orig_dtype)


class RotaryEmbedding(nn.Module):
    """Rotary Position Embedding (RoPE) computed strictly in FP32 with zero trainable params."""

    def __init__(self, d_head: int, max_seq_len: int, theta: float = 10000.0) -> None:
        super().__init__()
        if d_head % 2 != 0:
            raise ValueError(f"d_head must be even for RoPE, got {d_head}.")
        self.d_head = d_head
        self.max_seq_len = max_seq_len
        self.theta = theta

        inv_freq = 1.0 / (
            theta ** (torch.arange(0, d_head, 2, dtype=torch.float32) / float(d_head))
        )
        positions = torch.arange(max_seq_len, dtype=torch.float32)
        freqs = torch.outer(positions, inv_freq)  # (max_seq_len, d_head // 2)
        self.register_buffer("cos_cached", torch.cos(freqs), persistent=False)
        self.register_buffer("sin_cached", torch.sin(freqs), persistent=False)

    def apply(
        self, q: torch.Tensor, k: torch.Tensor
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """Apply RoPE in FP32 to query/key tensors of shape (B, H, T, d_head)."""
        seq_len = q.shape[2]
        if seq_len > self.max_seq_len:
            raise ValueError(
                f"Sequence length {seq_len} exceeds max_seq_len {self.max_seq_len}."
            )
        orig_dtype = q.dtype
        q_f32 = q.float()
        k_f32 = k.float()

        cos = self.cos_cached[:seq_len].to(device=q.device, dtype=torch.float32)
        sin = self.sin_cached[:seq_len].to(device=q.device, dtype=torch.float32)
        cos = cos.unsqueeze(0).unsqueeze(0)  # (1, 1, T, d_head // 2)
        sin = sin.unsqueeze(0).unsqueeze(0)

        half = self.d_head // 2
        q1, q2 = q_f32[..., :half], q_f32[..., half:]
        k1, k2 = k_f32[..., :half], k_f32[..., half:]

        q_rot = torch.cat((q1 * cos - q2 * sin, q1 * sin + q2 * cos), dim=-1)
        k_rot = torch.cat((k1 * cos - k2 * sin, k1 * sin + k2 * cos), dim=-1)
        return q_rot.to(orig_dtype), k_rot.to(orig_dtype)


def run_causal_sdpa(
    q: torch.Tensor,
    k: torch.Tensor,
    v: torch.Tensor,
    *,
    dropout_p: float = 0.0,
    sdpa_backend: SDPABackendName = "auto",
) -> torch.Tensor:
    """Execute causal scaled dot-product attention with optional forced single-backend check.

    When sdpa_backend is 'efficient' or 'math', PyTorch is constrained to a single-element
    backend allowlist so no silent fallback can occur.
    """
    if sdpa_backend == "auto":
        return F.scaled_dot_product_attention(
            q, k, v, attn_mask=None, dropout_p=dropout_p, is_causal=True
        )
    if sdpa_backend == "math":
        with sdpa_kernel([SDPBackend.MATH]):
            return F.scaled_dot_product_attention(
                q, k, v, attn_mask=None, dropout_p=dropout_p, is_causal=True
            )
    if sdpa_backend == "efficient":
        try:
            with sdpa_kernel([SDPBackend.EFFICIENT_ATTENTION]):
                return F.scaled_dot_product_attention(
                    q, k, v, attn_mask=None, dropout_p=dropout_p, is_causal=True
                )
        except RuntimeError as exc:
            raise SDPABackendUnavailableError(
                f"Forced SDPA backend 'EFFICIENT_ATTENTION' is unavailable on "
                f"device={q.device}, dtype={q.dtype}, shape={tuple(q.shape)}: {exc}"
            ) from exc
    raise ValueError(
        f"Invalid sdpa_backend='{sdpa_backend}'. Allowed: 'auto', 'math', 'efficient'."
    )


class CausalSelfAttention(nn.Module):
    """Bias-free causal Multi-Head Attention with FP32 RoPE and explicit SDPA control."""

    def __init__(self, config: ThothModelConfig) -> None:
        super().__init__()
        self.d_model = config.d_model
        self.n_heads = config.n_heads
        self.n_kv_heads = config.n_kv_heads
        self.d_head = config.d_head
        self.dropout_p = config.dropout

        self.q_proj = nn.Linear(self.d_model, self.n_heads * self.d_head, bias=False)
        self.k_proj = nn.Linear(self.d_model, self.n_kv_heads * self.d_head, bias=False)
        self.v_proj = nn.Linear(self.d_model, self.n_kv_heads * self.d_head, bias=False)
        self.o_proj = nn.Linear(self.n_heads * self.d_head, self.d_model, bias=False)

    def forward(
        self,
        x: torch.Tensor,
        rope: RotaryEmbedding,
        *,
        sdpa_backend: SDPABackendName = "auto",
    ) -> torch.Tensor:
        bsz, seq_len, _ = x.shape

        q = self.q_proj(x).view(bsz, seq_len, self.n_heads, self.d_head).transpose(1, 2)
        k = self.k_proj(x).view(bsz, seq_len, self.n_kv_heads, self.d_head).transpose(1, 2)
        v = self.v_proj(x).view(bsz, seq_len, self.n_kv_heads, self.d_head).transpose(1, 2)

        q, k = rope.apply(q, k)

        if self.n_kv_heads != self.n_heads:
            repeat_factor = self.n_heads // self.n_kv_heads
            k = k.repeat_interleave(repeat_factor, dim=1)
            v = v.repeat_interleave(repeat_factor, dim=1)

        eff_dropout = self.dropout_p if self.training else 0.0
        attn_out = run_causal_sdpa(
            q, k, v, dropout_p=eff_dropout, sdpa_backend=sdpa_backend
        )
        attn_out = attn_out.transpose(1, 2).contiguous().view(bsz, seq_len, self.d_model)
        return self.o_proj(attn_out)


class SwiGLUFFN(nn.Module):
    """Bias-free SwiGLU Feed-Forward Network: W_down(SiLU(W_gate(x)) * W_up(x))."""

    def __init__(self, config: ThothModelConfig) -> None:
        super().__init__()
        self.w_gate = nn.Linear(config.d_model, config.d_ff, bias=False)
        self.w_up = nn.Linear(config.d_model, config.d_ff, bias=False)
        self.w_down = nn.Linear(config.d_ff, config.d_model, bias=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.w_down(F.silu(self.w_gate(x)) * self.w_up(x))


class TransformerBlock(nn.Module):
    """Pre-Norm Transformer Decoder Block."""

    def __init__(self, config: ThothModelConfig) -> None:
        super().__init__()
        self.norm_attn = RMSNorm(config.d_model, eps=config.norm_eps)
        self.attn = CausalSelfAttention(config)
        self.norm_ffn = RMSNorm(config.d_model, eps=config.norm_eps)
        self.ffn = SwiGLUFFN(config)
        self.resid_dropout = nn.Dropout(config.dropout)

    def forward(
        self,
        x: torch.Tensor,
        rope: RotaryEmbedding,
        *,
        sdpa_backend: SDPABackendName = "auto",
    ) -> torch.Tensor:
        h = self.attn(self.norm_attn(x), rope, sdpa_backend=sdpa_backend)
        x = x + self.resid_dropout(h)
        h_ffn = self.ffn(self.norm_ffn(x))
        x = x + self.resid_dropout(h_ffn)
        return x
