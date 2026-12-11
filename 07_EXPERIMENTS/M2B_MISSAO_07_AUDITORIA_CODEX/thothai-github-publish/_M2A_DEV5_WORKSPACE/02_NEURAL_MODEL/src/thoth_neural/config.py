"""Configuration models and architectural invariants for THOTH.ai Neural Core (M2-A).

Private and proprietary (D-019). Strictly causal language modeling (A-Nano family).
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any

ALLOWED_M2A_VARIANTS: tuple[str, ...] = ("A-Nano-Subword", "A-Nano-Byte")

_VARIANT_SPECS: dict[str, dict[str, int]] = {
    "A-Nano-Subword": {
        "vocab_size": 8192,
        "d_model": 384,
        "n_layers": 6,
        "n_heads": 6,
        "n_kv_heads": 6,
        "d_ff": 1024,
        "max_seq_len": 512,
    },
    "A-Nano-Byte": {
        "vocab_size": 260,
        "d_model": 384,
        "n_layers": 6,
        "n_heads": 6,
        "n_kv_heads": 6,
        "d_ff": 1024,
        "max_seq_len": 512,
    },
}


@dataclass(frozen=True)
class ThothModelConfig:
    """Validated immutable configuration for Thoth-GPT-Modern (M2-A)."""

    variant: str
    vocab_size: int
    d_model: int = 384
    n_layers: int = 6
    n_heads: int = 6
    n_kv_heads: int = 6
    d_ff: int = 1024
    max_seq_len: int = 512
    rope_theta: float = 10000.0
    norm_eps: float = 1e-5
    dropout: float = 0.0
    tie_embeddings: bool = True
    bias: bool = False
    init_std: float = 0.02
    seed: int = 42

    def __post_init__(self) -> None:
        if self.variant not in ALLOWED_M2A_VARIANTS:
            raise ValueError(
                f"Unsupported variant '{self.variant}' in M2-A. "
                f"Allowed variants: {ALLOWED_M2A_VARIANTS}. "
                "A-Small is explicitly prohibited in M2-A (reserved for M4 post-M3)."
            )
        if not self.tie_embeddings:
            raise ValueError(
                "tie_embeddings=True is a mandatory architectural invariant in Thoth-GPT-Modern."
            )
        if self.bias:
            raise ValueError(
                "bias=False is a mandatory architectural invariant in Thoth-GPT-Modern."
            )

        expected = _VARIANT_SPECS[self.variant]
        for field_name, exp_val in expected.items():
            actual = getattr(self, field_name)
            if actual != exp_val:
                raise ValueError(
                    f"Variant '{self.variant}' requires {field_name}={exp_val}, got {actual}."
                )

        if self.d_model % self.n_heads != 0:
            raise ValueError("d_model must be divisible by n_heads.")
        if self.n_heads % self.n_kv_heads != 0:
            raise ValueError("n_heads must be divisible by n_kv_heads.")
        if (self.d_model // self.n_heads) % 2 != 0:
            raise ValueError("d_head must be even for RoPE.")
        if not (0.0 <= self.dropout < 0.5):
            raise ValueError(f"dropout must be in [0.0, 0.5), got {self.dropout}.")
        if self.rope_theta <= 0.0:
            raise ValueError("rope_theta must be strictly positive.")
        if self.norm_eps <= 0.0:
            raise ValueError("norm_eps must be strictly positive.")
        if self.init_std <= 0.0:
            raise ValueError("init_std must be strictly positive.")
        if self.seed < 0:
            raise ValueError("seed must be non-negative.")

    @property
    def d_head(self) -> int:
        return self.d_model // self.n_heads

    @property
    def residual_scale(self) -> float:
        return 1.0 / math.sqrt(2.0 * self.n_layers)

    @property
    def residual_init_std(self) -> float:
        return self.init_std * self.residual_scale

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["d_head"] = self.d_head
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ThothModelConfig":
        allowed_keys = {
            "variant",
            "vocab_size",
            "d_model",
            "n_layers",
            "n_heads",
            "n_kv_heads",
            "d_ff",
            "max_seq_len",
            "rope_theta",
            "norm_eps",
            "dropout",
            "tie_embeddings",
            "bias",
            "init_std",
            "seed",
        }
        filtered = {k: v for k, v in data.items() if k in allowed_keys}
        return cls(**filtered)


def a_nano_subword_config(*, seed: int = 42, dropout: float = 0.0) -> ThothModelConfig:
    """Return the official A-Nano-Subword configuration (13,767,552 analytical params)."""
    return ThothModelConfig(
        variant="A-Nano-Subword",
        vocab_size=8192,
        d_model=384,
        n_layers=6,
        n_heads=6,
        n_kv_heads=6,
        d_ff=1024,
        max_seq_len=512,
        rope_theta=10000.0,
        norm_eps=1e-5,
        dropout=dropout,
        tie_embeddings=True,
        bias=False,
        init_std=0.02,
        seed=seed,
    )


def a_nano_byte_config(*, seed: int = 42, dropout: float = 0.0) -> ThothModelConfig:
    """Return the official A-Nano-Byte configuration (10,721,664 analytical params)."""
    return ThothModelConfig(
        variant="A-Nano-Byte",
        vocab_size=260,
        d_model=384,
        n_layers=6,
        n_heads=6,
        n_kv_heads=6,
        d_ff=1024,
        max_seq_len=512,
        rope_theta=10000.0,
        norm_eps=1e-5,
        dropout=dropout,
        tie_embeddings=True,
        bias=False,
        init_std=0.02,
        seed=seed,
    )


def config_for_variant(variant: str, *, seed: int = 42, dropout: float = 0.0) -> ThothModelConfig:
    """Build an approved M2-A configuration by variant name."""
    if variant == "A-Nano-Subword":
        return a_nano_subword_config(seed=seed, dropout=dropout)
    if variant == "A-Nano-Byte":
        return a_nano_byte_config(seed=seed, dropout=dropout)
    raise ValueError(
        f"Unsupported variant '{variant}' in M2-A. Allowed: {ALLOWED_M2A_VARIANTS}."
    )
