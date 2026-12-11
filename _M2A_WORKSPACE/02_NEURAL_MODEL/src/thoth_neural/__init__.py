"""THOTH.ai Neural Core (M2-A — Pure Statistical Causal LM, Synthetic Validation).

Private and proprietary (D-019).
Zero pretrained weights (INV-01). Zero coupling to cognitive/memory layers (INV-02).
Base M1 components do NOT require PyTorch; torch-dependent symbols are loaded lazily.
"""

from __future__ import annotations

from typing import Any

from thoth_neural.config import (
    ALLOWED_M2A_VARIANTS,
    ThothModelConfig,
    a_nano_byte_config,
    a_nano_subword_config,
    config_for_variant,
)
from thoth_neural.tokenizer import (
    BOS_ID,
    BYTE_OFFSET,
    EOS_ID,
    PAD_ID,
    SPECIAL_TOKEN_ID_TO_STR,
    SPECIAL_TOKEN_STR_TO_ID,
    UNK_ID,
    ByteTokenizer,
    SyntheticSubwordTokenizer,
)

__version__ = "0.7.0.dev4"
__contract_version__ = "0.7.0-draft"
__status__ = "M2A_NEURAL_CORE_SYNTHETIC_ONLY"

__all__ = [
    "__version__",
    "__contract_version__",
    "__status__",
    "ALLOWED_M2A_VARIANTS",
    "ThothModelConfig",
    "a_nano_subword_config",
    "a_nano_byte_config",
    "config_for_variant",
    "PAD_ID",
    "BOS_ID",
    "EOS_ID",
    "UNK_ID",
    "BYTE_OFFSET",
    "SPECIAL_TOKEN_ID_TO_STR",
    "SPECIAL_TOKEN_STR_TO_ID",
    "ByteTokenizer",
    "SyntheticSubwordTokenizer",
    # Lazy torch-backed exports:
    "RMSNorm",
    "RotaryEmbedding",
    "CausalSelfAttention",
    "SwiGLUFFN",
    "TransformerBlock",
    "SDPABackendName",
    "SDPABackendUnavailableError",
    "run_causal_sdpa",
    "ParameterAuditReport",
    "ThothGPTModern",
    "AlignedBatch",
    "BatchAlignmentError",
    "DEFAULT_MARKOV_SPEC",
    "MarkovStreamSpec",
    "SyntheticBatchGenerator",
    "align_next_token_batch",
    "tensor_int64_sha256",
    "validate_next_token_alignment",
    "generate_tokens",
]

_TORCH_EXPORTS: dict[str, tuple[str, str]] = {
    "RMSNorm": ("thoth_neural.layers", "RMSNorm"),
    "RotaryEmbedding": ("thoth_neural.layers", "RotaryEmbedding"),
    "CausalSelfAttention": ("thoth_neural.layers", "CausalSelfAttention"),
    "SwiGLUFFN": ("thoth_neural.layers", "SwiGLUFFN"),
    "TransformerBlock": ("thoth_neural.layers", "TransformerBlock"),
    "SDPABackendName": ("thoth_neural.layers", "SDPABackendName"),
    "SDPABackendUnavailableError": ("thoth_neural.layers", "SDPABackendUnavailableError"),
    "run_causal_sdpa": ("thoth_neural.layers", "run_causal_sdpa"),
    "ParameterAuditReport": ("thoth_neural.model", "ParameterAuditReport"),
    "ThothGPTModern": ("thoth_neural.model", "ThothGPTModern"),
    "AlignedBatch": ("thoth_neural.batches", "AlignedBatch"),
    "BatchAlignmentError": ("thoth_neural.batches", "BatchAlignmentError"),
    "DEFAULT_MARKOV_SPEC": ("thoth_neural.batches", "DEFAULT_MARKOV_SPEC"),
    "MarkovStreamSpec": ("thoth_neural.batches", "MarkovStreamSpec"),
    "SyntheticBatchGenerator": ("thoth_neural.batches", "SyntheticBatchGenerator"),
    "align_next_token_batch": ("thoth_neural.batches", "align_next_token_batch"),
    "tensor_int64_sha256": ("thoth_neural.batches", "tensor_int64_sha256"),
    "validate_next_token_alignment": ("thoth_neural.batches", "validate_next_token_alignment"),
    "generate_tokens": ("thoth_neural.inference", "generate_tokens"),
}


def __getattr__(name: str) -> Any:
    if name in _TORCH_EXPORTS:
        mod_name, attr_name = _TORCH_EXPORTS[name]
        try:
            module = __import__(mod_name, fromlist=[attr_name])
        except ModuleNotFoundError as exc:
            if exc.name == "torch":
                raise ImportError(
                    f"'{name}' requires the optional '[neural]' dependencies "
                    "(torch, psutil, safetensors). Base M1 components do not require torch."
                ) from exc
            raise
        return getattr(module, attr_name)
    raise AttributeError(f"module 'thoth_neural' has no attribute '{name}'")
