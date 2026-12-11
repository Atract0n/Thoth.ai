"""Pure statistical causal token generation for Thoth-GPT-Modern (M2-A).

Private and proprietary (D-019).
No cognitive coupling, no structured extraction, and zero memory writes (INV-02).
"""

from __future__ import annotations

import torch
import torch.nn.functional as F

from thoth_neural.layers import SDPABackendName
from thoth_neural.model import ThothGPTModern


@torch.no_grad()
def generate_tokens(
    model: ThothGPTModern,
    prompt_ids: torch.Tensor,
    *,
    max_new_tokens: int,
    temperature: float = 0.0,
    top_k: int | None = None,
    seed: int | None = None,
    sdpa_backend: SDPABackendName = "auto",
) -> torch.Tensor:
    """Autoregressively sample or greedily decode next tokens strictly from logits.

    Args:
        model: ThothGPTModern instance.
        prompt_ids: Integer tensor of shape (B, T_prompt), T_prompt >= 1.
        max_new_tokens: Number of new tokens to generate (>= 0).
        temperature: 0.0 for greedy argmax decoding; > 0.0 for categorical sampling.
        top_k: Optional top-k truncation when temperature > 0.0.
        seed: Optional seed for isolated sampling generator.
        sdpa_backend: Explicit SDPA backend ('auto', 'math', or 'efficient').

    Returns:
        Tensor of shape (B, T_prompt + max_new_tokens) with dtype int64.
    """
    if prompt_ids.ndim != 2 or prompt_ids.shape[1] < 1:
        raise ValueError(
            f"prompt_ids must have shape (B, T >= 1), got {tuple(prompt_ids.shape)}."
        )
    if max_new_tokens < 0:
        raise ValueError(f"max_new_tokens must be >= 0, got {max_new_tokens}.")
    if temperature < 0.0:
        raise ValueError(f"temperature must be >= 0.0, got {temperature}.")
    if top_k is not None and top_k < 1:
        raise ValueError(f"top_k must be >= 1 when set, got {top_k}.")

    was_training = model.training
    model.eval()

    device = next(model.parameters()).device
    seq = prompt_ids.to(device=device, dtype=torch.int64).clone()

    gen: torch.Generator | None = None
    if temperature > 0.0 and seed is not None:
        gen = torch.Generator(device=device if device.type == "cuda" else "cpu")
        gen.manual_seed(seed)

    try:
        for _ in range(max_new_tokens):
            ctx = seq[:, -model.config.max_seq_len :]
            logits, _ = model(ctx, sdpa_backend=sdpa_backend)
            next_logits = logits[:, -1, :]  # FP32 (B, V)

            if temperature == 0.0:
                next_tok = torch.argmax(next_logits, dim=-1, keepdim=True)
            else:
                scaled = next_logits / float(temperature)
                if top_k is not None and top_k < scaled.shape[-1]:
                    kth_vals, _ = torch.topk(scaled, k=top_k, dim=-1)
                    cutoff = kth_vals[:, -1:].expand_as(scaled)
                    scaled = scaled.masked_fill(scaled < cutoff, float("-inf"))
                probs = F.softmax(scaled, dim=-1)
                if gen is not None and device.type == "cpu":
                    next_tok = torch.multinomial(probs, num_samples=1, generator=gen)
                elif gen is not None and device.type == "cuda":
                    next_tok = torch.multinomial(probs, num_samples=1, generator=gen)
                else:
                    next_tok = torch.multinomial(probs, num_samples=1)

            seq = torch.cat((seq, next_tok.to(dtype=torch.int64)), dim=1)
    finally:
        if was_training:
            model.train()

    return seq
