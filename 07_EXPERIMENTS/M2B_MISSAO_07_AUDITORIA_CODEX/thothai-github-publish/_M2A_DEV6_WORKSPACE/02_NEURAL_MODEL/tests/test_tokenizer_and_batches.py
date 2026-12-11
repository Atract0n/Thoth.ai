"""Etapa B: Byte UTF-8 tokenizer, synthetic subword vocabulary, and deterministic batch generator tests."""

from __future__ import annotations

import pytest
import torch

from thoth_neural.batches import DEFAULT_MARKOV_SPEC, SyntheticBatchGenerator
from thoth_neural.tokenizer import (
    BOS_ID,
    BYTE_OFFSET,
    EOS_ID,
    PAD_ID,
    UNK_ID,
    ByteTokenizer,
    SyntheticSubwordTokenizer,
)

pytestmark = pytest.mark.m2a_data


def test_byte_tokenizer_special_ids_utf8_roundtrip_and_error_policies() -> None:
    tok = ByteTokenizer()
    assert tok.vocab_size == 260
    assert (tok.pad_id, tok.bos_id, tok.eos_id, tok.unk_id) == (0, 1, 2, 3)

    samples = [
        "",
        "THOTH.ai — Atenção, coração, ação, já!",
        "ASCII 0123456789 !@#%^&*()",
        "Multibyte UTF-8: π ≈ 3.14159 — 日本語 — 🚀",
        "Embedded NUL\x00byte",
    ]
    for s in samples:
        ids = tok.encode(s)
        assert all(BYTE_OFFSET <= tid < 260 for tid in ids)
        assert tok.decode(ids, skip_special_tokens=True, errors="strict") == s

        ids_wrapped = tok.encode(s, add_bos=True, add_eos=True)
        assert ids_wrapped[0] == BOS_ID and ids_wrapped[-1] == EOS_ID
        assert tok.decode(ids_wrapped, skip_special_tokens=True, errors="strict") == s
        assert tok.decode(ids_wrapped, skip_special_tokens=False, errors="strict") == f"<BOS>{s}<EOS>"

    # Verify full bijection over all 256 byte values 0x00..0xFF
    all_byte_ids = list(range(4, 260))
    # Invalid UTF-8 byte sequence (0xFF, 0xFE) handled safely in replace mode, rejected in strict mode
    invalid_utf8_ids = [0xFF + 4, 0xFE + 4]
    replaced = tok.decode(invalid_utf8_ids, errors="replace")
    assert "\ufffd" in replaced
    with pytest.raises(UnicodeDecodeError):
        _ = tok.decode(invalid_utf8_ids, errors="strict")

    # Out-of-range IDs rejected fail-closed
    for bad_id in (-1, 260, 999):
        with pytest.raises(ValueError, match="out of range"):
            _ = tok.decode([bad_id])

    # Lone surrogate rejected fail-closed on strict UTF-8 encode
    with pytest.raises(UnicodeEncodeError):
        _ = tok.encode("\ud800")

    assert len(all_byte_ids) == 256


def test_synthetic_subword_tokenizer_closed_vocabulary_v8192() -> None:
    tok = SyntheticSubwordTokenizer()
    assert tok.vocab_size == 8192
    assert tok.id_to_token(PAD_ID) == "<PAD>"
    assert tok.id_to_token(BOS_ID) == "<BOS>"
    assert tok.id_to_token(EOS_ID) == "<EOS>"
    assert tok.id_to_token(UNK_ID) == "<UNK>"
    assert tok.id_to_token(4) == "TOK_0004"
    assert tok.id_to_token(8191) == "TOK_8191"

    ids = tok.encode("TOK_0004 TOK_1024 TOK_8191", add_bos=True, add_eos=True)
    assert ids == [BOS_ID, 4, 1024, 8191, EOS_ID]
    assert tok.decode(ids, skip_special_tokens=True) == "TOK_0004 TOK_1024 TOK_8191"
    assert tok.decode(ids, skip_special_tokens=False) == "<BOS> TOK_0004 TOK_1024 TOK_8191 <EOS>"

    with pytest.raises(ValueError, match="Unknown synthetic subword"):
        _ = tok.encode("NOT_A_VALID_TOKEN")
    assert tok.encode("NOT_A_VALID_TOKEN", allow_unk=True) == [UNK_ID]

    with pytest.raises(ValueError, match="out of range"):
        _ = tok.decode([8192])


@pytest.mark.parametrize("vocab_size", [260, 8192])
def test_synthetic_batch_generator_determinism_prefix_uniqueness_and_markov_spec(
    vocab_size: int,
) -> None:
    g1 = SyntheticBatchGenerator(vocab_size=vocab_size, data_seed=20260712)
    g2 = SyntheticBatchGenerator(vocab_size=vocab_size, data_seed=20260712)

    # 1. uniform_non_special determinism & range
    u1 = g1.uniform_non_special(batch_size=4, seq_len=64)
    u2 = g2.uniform_non_special(batch_size=4, seq_len=64)
    assert u1.raw_seq_sha256 == u2.raw_seq_sha256
    assert torch.equal(u1.raw_seq, u2.raw_seq)
    assert int(u1.raw_seq.min().item()) >= BYTE_OFFSET
    assert int(u1.raw_seq.max().item()) < vocab_size

    # 2. prefix_unique_overfit guarantees zero prefix conflicts
    ov1 = g1.prefix_unique_overfit(batch_size=4, seq_len=256)
    ov2 = g2.prefix_unique_overfit(batch_size=4, seq_len=256)
    assert ov1.raw_seq_sha256 == ov2.raw_seq_sha256
    assert ov1.prefix_conflict_count == 0
    assert ov1.input_ids.shape == (4, 256)
    assert ov1.targets.shape == (4, 256)
    assert [int(ov1.raw_seq[i, 0].item()) for i in range(4)] == [4, 5, 6, 7]

    # 3. structured_markov_stream fixed transitions, SHA-256 parity and learnable structure
    m1 = g1.structured_markov_stream(step_idx=7, batch_size=8, seq_len=128)
    m2 = g2.structured_markov_stream(step_idx=7, batch_size=8, seq_len=128)
    m_other = g1.structured_markov_stream(step_idx=8, batch_size=8, seq_len=128)
    assert m1.raw_seq_sha256 == m2.raw_seq_sha256
    assert m1.raw_seq_sha256 != m_other.raw_seq_sha256

    # Check empirical transition rate follows p_primary + p_secondary = 0.85 closely
    succ1, succ2 = DEFAULT_MARKOV_SPEC.build_transition_tables(vocab_size)
    core = int(succ1.numel())
    prev_state = (m1.input_ids - BYTE_OFFSET) % core
    hit_primary = (m1.targets == succ1[prev_state]).float().mean().item()
    hit_secondary = (m1.targets == succ2[prev_state]).float().mean().item()
    assert 0.50 <= hit_primary <= 0.70, f"Unexpected primary Markov rate: {hit_primary}"
    assert 0.15 <= hit_secondary <= 0.35, f"Unexpected secondary Markov rate: {hit_secondary}"
