"""Tokenizers for THOTH.ai M2-A (Byte UTF-8 V=260 and Synthetic Subword V=8192).

Private and proprietary (D-019). Zero external pretrained tokenizers and zero real corpus.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal

PAD_ID: int = 0
BOS_ID: int = 1
EOS_ID: int = 2
UNK_ID: int = 3
BYTE_OFFSET: int = 4

SPECIAL_TOKEN_ID_TO_STR: dict[int, str] = {
    PAD_ID: "<PAD>",
    BOS_ID: "<BOS>",
    EOS_ID: "<EOS>",
    UNK_ID: "<UNK>",
}

SPECIAL_TOKEN_STR_TO_ID: dict[str, int] = {
    sym: tid for tid, sym in SPECIAL_TOKEN_ID_TO_STR.items()
}


class ByteTokenizer:
    """Deterministic UTF-8 byte-level tokenizer (V = 260 = 4 special + 256 raw bytes).

    Token layout:
        0: <PAD>
        1: <BOS>
        2: <EOS>
        3: <UNK>
        4..259: raw UTF-8 bytes 0x00..0xFF via token_id = byte_value + 4.
    """

    vocab_size: int = 260
    pad_id: int = PAD_ID
    bos_id: int = BOS_ID
    eos_id: int = EOS_ID
    unk_id: int = UNK_ID

    def encode(
        self,
        text: str,
        *,
        add_bos: bool = False,
        add_eos: bool = False,
    ) -> list[int]:
        if not isinstance(text, str):
            raise TypeError(f"text must be str, got {type(text).__name__}.")
        raw_bytes = text.encode("utf-8", errors="strict")
        ids: list[int] = []
        if add_bos:
            ids.append(BOS_ID)
        ids.extend(b + BYTE_OFFSET for b in raw_bytes)
        if add_eos:
            ids.append(EOS_ID)
        return ids

    def decode(
        self,
        ids: Sequence[int],
        *,
        skip_special_tokens: bool = True,
        errors: Literal["strict", "replace"] = "replace",
    ) -> str:
        if errors not in ("strict", "replace"):
            raise ValueError(f"errors must be 'strict' or 'replace', got '{errors}'.")

        parts: list[str] = []
        byte_buf = bytearray()

        def _flush_bytes() -> None:
            if byte_buf:
                parts.append(bytes(byte_buf).decode("utf-8", errors=errors))
                byte_buf.clear()

        for raw_tid in ids:
            if isinstance(raw_tid, bool) or not isinstance(raw_tid, int):
                raise TypeError(f"Token ID must be int, got {type(raw_tid).__name__}.")
            if raw_tid < 0 or raw_tid >= self.vocab_size:
                raise ValueError(
                    f"ByteTokenizer token ID out of range [0, {self.vocab_size - 1}]: {raw_tid}."
                )
            if raw_tid < BYTE_OFFSET:
                if not skip_special_tokens:
                    _flush_bytes()
                    parts.append(SPECIAL_TOKEN_ID_TO_STR[raw_tid])
            else:
                byte_buf.append(raw_tid - BYTE_OFFSET)

        _flush_bytes()
        return "".join(parts)


class SyntheticSubwordTokenizer:
    """Deterministic closed synthetic subword vocabulary (V = 8192) for M2-A only.

    Zero pretrained tokenizer files and zero corpus training (reserved for M3).
    Token layout:
        0..3: <PAD>, <BOS>, <EOS>, <UNK>
        4..8191: deterministic symbolic tokens 'TOK_0004' .. 'TOK_8191'.
    """

    vocab_size: int = 8192
    pad_id: int = PAD_ID
    bos_id: int = BOS_ID
    eos_id: int = EOS_ID
    unk_id: int = UNK_ID

    def __init__(self, vocab_size: int = 8192) -> None:
        if vocab_size != 8192:
            raise ValueError(f"SyntheticSubwordTokenizer requires vocab_size=8192, got {vocab_size}.")
        self.vocab_size = vocab_size
        self._id_to_tok: dict[int, str] = dict(SPECIAL_TOKEN_ID_TO_STR)
        for tid in range(BYTE_OFFSET, vocab_size):
            self._id_to_tok[tid] = f"TOK_{tid:04d}"
        self._tok_to_id: dict[str, int] = {tok: tid for tid, tok in self._id_to_tok.items()}

    def id_to_token(self, token_id: int) -> str:
        if isinstance(token_id, bool) or not isinstance(token_id, int):
            raise TypeError(f"token_id must be int, got {type(token_id).__name__}.")
        if token_id < 0 or token_id >= self.vocab_size:
            raise ValueError(
                f"SyntheticSubwordTokenizer token ID out of range [0, {self.vocab_size - 1}]: {token_id}."
            )
        return self._id_to_tok[token_id]

    def token_to_id(self, token: str, *, allow_unk: bool = False) -> int:
        if token in self._tok_to_id:
            return self._tok_to_id[token]
        if allow_unk:
            return UNK_ID
        raise ValueError(f"Unknown synthetic subword token: '{token}'.")

    def encode(
        self,
        text: str,
        *,
        add_bos: bool = False,
        add_eos: bool = False,
        allow_unk: bool = False,
    ) -> list[int]:
        if not isinstance(text, str):
            raise TypeError(f"text must be str, got {type(text).__name__}.")
        ids: list[int] = []
        if add_bos:
            ids.append(BOS_ID)
        for piece in text.split():
            ids.append(self.token_to_id(piece, allow_unk=allow_unk))
        if add_eos:
            ids.append(EOS_ID)
        return ids

    def decode(
        self,
        ids: Sequence[int],
        *,
        skip_special_tokens: bool = True,
    ) -> str:
        tokens: list[str] = []
        for raw_tid in ids:
            if isinstance(raw_tid, bool) or not isinstance(raw_tid, int):
                raise TypeError(f"Token ID must be int, got {type(raw_tid).__name__}.")
            if raw_tid < 0 or raw_tid >= self.vocab_size:
                raise ValueError(
                    f"SyntheticSubwordTokenizer token ID out of range [0, {self.vocab_size - 1}]: {raw_tid}."
                )
            if skip_special_tokens and raw_tid < BYTE_OFFSET:
                continue
            tokens.append(self._id_to_tok[raw_tid])
        return " ".join(tokens)
