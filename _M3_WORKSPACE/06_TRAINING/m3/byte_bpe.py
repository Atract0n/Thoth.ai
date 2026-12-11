"""Deterministic byte-level BPE for synthetic M3 experiments."""

from collections import Counter
from dataclasses import dataclass
import hashlib
import json
import re
import unicodedata

BYTE_OFFSET = 4
BASE_SIZE = BYTE_OFFSET + 256
FORMAT = "thoth.m3.byte-bpe.v1"
PATTERN = re.compile(r"[^\W\d_]+|\d{1,3}|\s+|[^\w\s]|_")


def _pieces(text):
    if unicodedata.normalize("NFC", text) != text:
        raise ValueError("input must be NFC")
    parts = PATTERN.findall(text)
    if "".join(parts) != text:
        raise ValueError("pre-tokenization lost input")
    return [tuple(byte + BYTE_OFFSET for byte in part.encode("utf-8")) for part in parts]


def _merge(tokens, pair, replacement):
    output = []
    index = 0
    while index < len(tokens):
        if tokens[index:index + 2] == pair:
            output.append(replacement)
            index += 2
        else:
            output.append(tokens[index])
            index += 1
    return tuple(output)


@dataclass(frozen=True)
class ByteBPE:
    merges: tuple
    train_sha256: str

    @property
    def vocabulary_size(self):
        return BASE_SIZE + len(self.merges)

    def encode(self, text):
        output = []
        ranks = {pair: token for token, pair in enumerate(self.merges, BASE_SIZE)}
        for part in _pieces(text):
            while len(part) > 1:
                eligible = (pair for pair in zip(part, part[1:]) if pair in ranks)
                pair = min(eligible, key=ranks.__getitem__, default=None)
                if pair is None:
                    break
                part = _merge(part, pair, ranks[pair])
            output.extend(part)
        return output

    def decode(self, ids):
        vocab = [bytes([byte]) for byte in range(256)]
        for left, right in self.merges:
            vocab.append(vocab[left - BYTE_OFFSET] + vocab[right - BYTE_OFFSET])
        output = bytearray()
        for token in ids:
            if not BYTE_OFFSET <= token < self.vocabulary_size:
                raise ValueError("token is outside byte BPE vocabulary")
            output.extend(vocab[token - BYTE_OFFSET])
        return output.decode("utf-8", errors="strict")

    def dump(self):
        return json.dumps({"format": FORMAT, "merges": self.merges, "train_sha256": self.train_sha256},
                          sort_keys=True, separators=(",", ":")).encode("utf-8")

    @classmethod
    def load(cls, payload, *, sha256, train_sha256):
        if hashlib.sha256(payload).hexdigest() != sha256:
            raise ValueError("tokenizer hash mismatch")
        data = json.loads(payload)
        if data["format"] != FORMAT or data["train_sha256"] != train_sha256:
            raise ValueError("tokenizer format or train identity mismatch")
        merges = []
        seen = set()
        for index, pair in enumerate(data["merges"], BASE_SIZE):
            if (len(pair) != 2 or any(type(part) is not int or not BYTE_OFFSET <= part < index for part in pair)
                    or tuple(pair) in seen or index >= 65536):
                raise ValueError("invalid BPE merge")
            merges.append(tuple(pair))
            seen.add(tuple(pair))
        return cls(tuple(merges), train_sha256)


def fit_train(train_payload, *, vocabulary_size=8192):
    """Accept only the training split bytes, represented as a JSON array of NFC strings."""
    if type(vocabulary_size) is not int or not BASE_SIZE <= vocabulary_size <= 65536:
        raise ValueError("invalid vocabulary budget")
    docs = json.loads(train_payload.decode("utf-8"))
    if not isinstance(docs, list) or not docs or any(not isinstance(doc, str) for doc in docs):
        raise ValueError("expected a nonempty training document array")
    sequences = Counter(part for doc in docs for part in _pieces(doc))
    if not sequences:
        raise ValueError("training documents contain no bytes")
    merges = []
    for token in range(BASE_SIZE, vocabulary_size):
        counts = Counter()
        for seq, frequency in sequences.items():
            for pair in zip(seq, seq[1:]):
                counts[pair] += frequency
        if not counts:
            break
        pair = min(counts, key=lambda candidate: (-counts[candidate], candidate))
        merges.append(pair)
        updated = Counter()
        for seq, frequency in sequences.items():
            updated[_merge(seq, pair, token)] += frequency
        sequences = updated
    return ByteBPE(tuple(merges), hashlib.sha256(train_payload).hexdigest())

