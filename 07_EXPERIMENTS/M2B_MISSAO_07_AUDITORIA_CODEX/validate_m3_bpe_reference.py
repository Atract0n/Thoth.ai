"""Small byte-level BPE reference for synthetic protocol checks."""
import hashlib
import json
import re
import unicodedata
import unittest
from collections import Counter
from dataclasses import dataclass

from validate_m3_protocol import authorize_read

OFFSET = 4
CHUNKS = re.compile(r"[^\W\d_]+|\d{1,3}|\s+|[^\w\s]|_", re.UNICODE)

def chunks(text):
    parts = CHUNKS.findall(text)
    if "".join(parts) != text:
        raise ValueError("pre-tokenizer dropped characters")
    return [[byte + OFFSET for byte in part.encode("utf-8", errors="strict")] for part in parts]

def merge(ids, pair, token):
    merged = []
    index = 0
    while index < len(ids):
        if tuple(ids[index:index + 2]) == pair:
            merged.append(token)
            index += 2
        else:
            merged.append(ids[index])
            index += 1
    return merged

@dataclass(frozen=True)
class Tokenizer:
    pairs: tuple
    train_sha256: str

    def manifest(self):
        return json.dumps({"version": 1, "train_sha256": self.train_sha256, "merges": self.pairs},
                          separators=(",", ":"), sort_keys=True).encode()

    def encode(self, text):
        encoded = []
        for ids in chunks(text):
            for index, pair in enumerate(self.pairs, OFFSET + 256):
                ids = merge(ids, pair, index)
            encoded.extend(ids)
        return encoded

    def decode(self, ids):
        vocab = {byte + OFFSET: bytes([byte]) for byte in range(256)}
        for index, (left, right) in enumerate(self.pairs, OFFSET + 256):
            vocab[index] = vocab[left] + vocab[right]
        return b"".join(vocab[token] for token in ids).decode("utf-8", errors="strict")

def fit(read_split, max_merges):
    authorize_read("fit", "train")
    raw = read_split("train")
    texts = json.loads(raw.decode("utf-8", errors="strict"))
    if any(unicodedata.normalize("NFC", text) != text for text in texts):
        raise ValueError("training documents must already be NFC")
    sequences = [part for text in texts for part in chunks(text)]
    pairs = []
    for token in range(OFFSET + 256, OFFSET + 256 + max_merges):
        counts = Counter(pair for seq in sequences for pair in zip(seq, seq[1:]))
        if not counts:
            break
        pair = min(counts, key=lambda candidate: (-counts[candidate], candidate))
        pairs.append(pair)
        sequences = [merge(seq, pair, token) for seq in sequences]
    return Tokenizer(tuple(pairs), hashlib.sha256(raw).hexdigest())

class TokenizerTests(unittest.TestCase):
    def test_train_only_and_manifest_binding(self):
        raw = json.dumps(["Ação e café.", "Ação 123456.", "Texto com pontuação."]).encode()
        reads = []

        def reader(split):
            reads.append(split)
            if split != "train":
                raise AssertionError("fit read outside train")
            return raw

        model = fit(reader, 32)
        self.assertEqual(reads, ["train"])
        self.assertEqual(model.train_sha256, hashlib.sha256(raw).hexdigest())
        self.assertEqual(model.manifest(), fit(reader, 32).manifest())
        self.assertNotEqual(model.manifest(), fit(lambda _: raw + b" ", 32).manifest())

    def test_lexicographic_tie_break(self):
        model = fit(lambda _: b'["ab","ac"]', 1)
        self.assertEqual(model.pairs, ((ord("a") + OFFSET, ord("b") + OFFSET),))

    def test_roundtrip_and_no_unknown_on_fresh_samples(self):
        model = fit(lambda _: json.dumps(["ação ação!", "órgão e razão"]).encode(), 24)
        samples = ["Ação 🧪", "Não\n  repetir! 123456", "nº 42 — § 2º", "", "© ∑ 中文"]
        for sample in samples:
            with self.subTest(sample=sample):
                encoded = model.encode(sample)
                self.assertNotIn(3, encoded)
                self.assertEqual(model.decode(encoded).encode(), sample.encode())

    def test_whitespace_punctuation_and_digit_boundaries(self):
        text = "Art.\n 123456/78!"
        self.assertEqual(CHUNKS.findall(text), ["Art", ".", "\n ", "123", "456", "/", "78", "!"])

if __name__ == "__main__":
    unittest.main(verbosity=2)
