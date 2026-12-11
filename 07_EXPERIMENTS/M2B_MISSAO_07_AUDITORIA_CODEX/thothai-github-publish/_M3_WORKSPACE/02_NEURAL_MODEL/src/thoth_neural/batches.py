"""Deterministic synthetic batch generation and next-token alignment for THOTH.ai M2-A.

Private and proprietary (D-019). Zero real corpus and zero external datasets.
Implements Audit Operational Adjustments #1, #5, and #6:
- Fully specified deterministic `structured_markov_stream` with exact transition table,
  probabilities, step seed schedule, generation order, and canonical SHA-256 batch hashes.
- `prefix_unique_overfit` guaranteeing prefix_conflict_count == 0 (Bayes floor == 0.0 nats).
- `validate_next_token_alignment` verifying shift against original `raw_seq` (NC-3) while
  allowing legitimate token repetitions within a sequence.
"""

from __future__ import annotations

import hashlib
import struct
import sys
from dataclasses import asdict, dataclass
from typing import Any

import torch

from thoth_neural.tokenizer import BYTE_OFFSET


class BatchAlignmentError(ValueError):
    """Raised when (input_ids, targets) violate single-step next-token alignment."""


def tensor_int64_sha256(tensor: torch.Tensor) -> str:
    """Compute canonical uppercase SHA-256 over little-endian int64 raw tensor bytes."""
    t = tensor.detach().cpu().to(torch.int64).contiguous().clone()
    nbytes = t.numel() * 8
    if sys.byteorder == "little":
        raw = bytes(t.untyped_storage())[:nbytes]
    else:
        flat = t.reshape(-1).tolist()
        raw = struct.pack(f"<{len(flat)}q", *flat)
    return hashlib.sha256(raw).hexdigest().upper()


@dataclass(frozen=True)
class AlignedBatch:
    """Next-token causal training/eval batch paired with its raw source sequence and hashes."""

    raw_seq: torch.Tensor  # shape (B, T + 1), int64
    input_ids: torch.Tensor  # shape (B, T), int64 == raw_seq[:, :-1]
    targets: torch.Tensor  # shape (B, T), int64 == raw_seq[:, 1:]
    raw_seq_sha256: str
    input_ids_sha256: str
    targets_sha256: str
    mode: str
    vocab_size: int
    data_seed: int
    step_idx: int | None = None
    prefix_conflict_count: int | None = None

    def to_device(self, device: torch.device | str) -> "AlignedBatch":
        return AlignedBatch(
            raw_seq=self.raw_seq.to(device),
            input_ids=self.input_ids.to(device),
            targets=self.targets.to(device),
            raw_seq_sha256=self.raw_seq_sha256,
            input_ids_sha256=self.input_ids_sha256,
            targets_sha256=self.targets_sha256,
            mode=self.mode,
            vocab_size=self.vocab_size,
            data_seed=self.data_seed,
            step_idx=self.step_idx,
            prefix_conflict_count=self.prefix_conflict_count,
        )


def validate_next_token_alignment(
    raw_seq: torch.Tensor,
    input_ids: torch.Tensor,
    targets: torch.Tensor,
) -> None:
    """Validate single-step causal shift against original raw_seq (Adjustment #6 / NC-3).

    Legitimate repeated adjacent tokens inside raw_seq (e.g. raw_seq = [5, 5, 6] where
    input_ids[0] == targets[0] == 5) are accepted because input_ids == raw_seq[:, :-1]
    and targets == raw_seq[:, 1:]. Unshifted or mis-sliced targets are rejected fail-closed.
    """
    if raw_seq.ndim != 2 or raw_seq.shape[1] < 2:
        raise BatchAlignmentError(
            f"raw_seq must have shape (B, T+1) with T >= 1, got {tuple(raw_seq.shape)}."
        )
    expected_shape = (raw_seq.shape[0], raw_seq.shape[1] - 1)
    if input_ids.shape != expected_shape:
        raise BatchAlignmentError(
            f"input_ids shape {tuple(input_ids.shape)} != expected {expected_shape}."
        )
    if targets.shape != expected_shape:
        raise BatchAlignmentError(
            f"targets shape {tuple(targets.shape)} != expected {expected_shape}."
        )
    if not torch.equal(input_ids, raw_seq[:, :-1]):
        raise BatchAlignmentError(
            "input_ids does not match raw_seq[:, :-1] (broken causal prefix slice)."
        )
    if not torch.equal(targets, raw_seq[:, 1:]):
        raise BatchAlignmentError(
            "targets does not match raw_seq[:, 1:] (target leakage or missing +1 shift)."
        )


def align_next_token_batch(
    raw_seq: torch.Tensor,
    *,
    mode: str,
    vocab_size: int,
    data_seed: int,
    step_idx: int | None = None,
    prefix_conflict_count: int | None = None,
) -> AlignedBatch:
    """Slice raw_seq (B, T+1) into validated (input_ids, targets) with SHA-256 digests."""
    raw_i64 = raw_seq.to(dtype=torch.int64)
    input_ids = raw_i64[:, :-1].contiguous()
    targets = raw_i64[:, 1:].contiguous()
    validate_next_token_alignment(raw_i64, input_ids, targets)
    return AlignedBatch(
        raw_seq=raw_i64,
        input_ids=input_ids,
        targets=targets,
        raw_seq_sha256=tensor_int64_sha256(raw_i64),
        input_ids_sha256=tensor_int64_sha256(input_ids),
        targets_sha256=tensor_int64_sha256(targets),
        mode=mode,
        vocab_size=vocab_size,
        data_seed=data_seed,
        step_idx=step_idx,
        prefix_conflict_count=prefix_conflict_count,
    )


@dataclass(frozen=True)
class MarkovStreamSpec:
    """Exact fixed specification of `structured_markov_stream` (Audit Adjustment #1)."""

    active_offset: int = BYTE_OFFSET  # 4 (skip <PAD>, <BOS>, <EOS>, <UNK>)
    core_size: int = 256  # core states 4..259
    primary_mul: int = 17
    primary_add: int = 13
    secondary_mul: int = 31
    secondary_add: int = 29
    p_primary: float = 0.60
    p_secondary: float = 0.25
    p_jump: float = 0.15
    step_seed_stride: int = 1000003
    step_seed_mask: int = 0x7FFFFFFF
    generation_order: str = "cpu_generator_col0_then_pos_1_to_T_row_vectorized"

    def __post_init__(self) -> None:
        prob_sum = self.p_primary + self.p_secondary + self.p_jump
        if abs(prob_sum - 1.0) > 1e-9:
            raise ValueError(f"Transition probabilities must sum to 1.0, got {prob_sum}.")

    def step_seed(self, data_seed: int, step_idx: int) -> int:
        if step_idx < 0:
            raise ValueError(f"step_idx must be >= 0, got {step_idx}.")
        return (data_seed + step_idx * self.step_seed_stride) & self.step_seed_mask

    def build_transition_tables(self, vocab_size: int) -> tuple[torch.Tensor, torch.Tensor]:
        """Build deterministic primary and secondary successor tables over active core."""
        eff_core = min(self.core_size, vocab_size - self.active_offset)
        if eff_core < 4:
            raise ValueError(f"vocab_size={vocab_size} too small for Markov core.")
        succ1 = torch.empty(eff_core, dtype=torch.int64)
        succ2 = torch.empty(eff_core, dtype=torch.int64)
        for s in range(eff_core):
            t1 = (s * self.primary_mul + self.primary_add) % eff_core
            t2 = (s * self.secondary_mul + self.secondary_add) % eff_core
            if t2 == t1:
                t2 = (t2 + 1) % eff_core
            succ1[s] = self.active_offset + t1
            succ2[s] = self.active_offset + t2
        return succ1, succ2

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


DEFAULT_MARKOV_SPEC = MarkovStreamSpec()


class SyntheticBatchGenerator:
    """Deterministic CPU-side synthetic batch generator for M2-A protocols."""

    def __init__(
        self,
        *,
        vocab_size: int,
        data_seed: int = 20260712,
        markov_spec: MarkovStreamSpec = DEFAULT_MARKOV_SPEC,
    ) -> None:
        if vocab_size <= BYTE_OFFSET + 4:
            raise ValueError(f"vocab_size must exceed {BYTE_OFFSET + 4}, got {vocab_size}.")
        self.vocab_size = vocab_size
        self.data_seed = data_seed
        self.markov_spec = markov_spec
        self._succ1, self._succ2 = markov_spec.build_transition_tables(vocab_size)
        self._eff_core = int(self._succ1.numel())

    def uniform_non_special(
        self,
        *,
        batch_size: int,
        seq_len: int,
        seed_offset: int = 0,
    ) -> AlignedBatch:
        """Generate uniform tokens in [4, vocab_size - 1] (EXP-N1 & EXP-N2 causal)."""
        eff_seed = (self.data_seed + seed_offset) & 0x7FFFFFFF
        gen = torch.Generator(device="cpu")
        gen.manual_seed(eff_seed)
        raw_seq = torch.randint(
            low=BYTE_OFFSET,
            high=self.vocab_size,
            size=(batch_size, seq_len + 1),
            generator=gen,
            dtype=torch.int64,
        )
        return align_next_token_batch(
            raw_seq,
            mode="uniform_non_special",
            vocab_size=self.vocab_size,
            data_seed=eff_seed,
        )

    def prefix_unique_overfit(
        self,
        *,
        batch_size: int = 4,
        seq_len: int = 256,
    ) -> AlignedBatch:
        """Generate fixed micro-batch with strictly distinct starting tokens (EXP-N2).

        Assigns raw_seq[i, 0] = 4 + i for i = 0..batch_size-1, guaranteeing
        prefix_conflict_count == 0 across all prefix lengths 1..seq_len and exact
        Bayes-optimal cross-entropy floor == 0.0 nats.
        """
        if batch_size > self.vocab_size - BYTE_OFFSET:
            raise ValueError(
                f"batch_size={batch_size} exceeds non-special vocabulary size "
                f"{self.vocab_size - BYTE_OFFSET}."
            )
        gen = torch.Generator(device="cpu")
        gen.manual_seed(self.data_seed)
        raw_seq = torch.empty((batch_size, seq_len + 1), dtype=torch.int64)
        for i in range(batch_size):
            raw_seq[i, 0] = BYTE_OFFSET + i
        raw_seq[:, 1:] = torch.randint(
            low=BYTE_OFFSET,
            high=self.vocab_size,
            size=(batch_size, seq_len),
            generator=gen,
            dtype=torch.int64,
        )

        # Verify strictly zero prefix conflicts at t=0 (implies 0 at all t >= 0)
        starts = [int(raw_seq[i, 0].item()) for i in range(batch_size)]
        conflict_count = batch_size - len(set(starts))
        if conflict_count != 0:
            raise RuntimeError(
                f"Invariant failure: prefix_conflict_count={conflict_count} != 0."
            )

        return align_next_token_batch(
            raw_seq,
            mode="prefix_unique_overfit",
            vocab_size=self.vocab_size,
            data_seed=self.data_seed,
            prefix_conflict_count=conflict_count,
        )

    def structured_markov_stream(
        self,
        *,
        step_idx: int,
        batch_size: int,
        seq_len: int,
    ) -> AlignedBatch:
        """Generate deterministic structured Markov batch for step_idx (EXP-N6a & EXP-N7)."""
        spec = self.markov_spec
        step_seed = spec.step_seed(self.data_seed, step_idx)
        gen = torch.Generator(device="cpu")
        gen.manual_seed(step_seed)

        raw_seq = torch.empty((batch_size, seq_len + 1), dtype=torch.int64)
        # Step 1: initial column drawn uniformly from core [active_offset, active_offset + eff_core)
        raw_seq[:, 0] = torch.randint(
            low=spec.active_offset,
            high=spec.active_offset + self._eff_core,
            size=(batch_size,),
            generator=gen,
            dtype=torch.int64,
        )

        # Step 2: positions 1..seq_len strictly in ascending order, row-vectorized
        p_cut_1 = spec.p_primary
        p_cut_2 = spec.p_primary + spec.p_secondary
        for pos in range(1, seq_len + 1):
            prev = raw_seq[:, pos - 1]
            state_idx = (prev - spec.active_offset) % self._eff_core
            u = torch.rand((batch_size,), generator=gen, dtype=torch.float32)
            jumps = torch.randint(
                low=spec.active_offset,
                high=self.vocab_size,
                size=(batch_size,),
                generator=gen,
                dtype=torch.int64,
            )
            primary_next = self._succ1[state_idx]
            secondary_next = self._succ2[state_idx]
            chosen = torch.where(
                u < p_cut_1,
                primary_next,
                torch.where(u < p_cut_2, secondary_next, jumps),
            )
            raw_seq[:, pos] = chosen

        return align_next_token_batch(
            raw_seq,
            mode="structured_markov_stream",
            vocab_size=self.vocab_size,
            data_seed=self.data_seed,
            step_idx=step_idx,
        )
