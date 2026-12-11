"""Exact reference for testing GATE-LEAK-01 with synthetic documents only."""
import hashlib
import itertools
import unicodedata
import unittest
from dataclasses import dataclass

@dataclass(frozen=True)
class Document:
    identifier: str
    split: str
    raw: bytes

def normalize(raw):
    decoded = unicodedata.normalize("NFC", raw.decode("utf-8", errors="strict"))
    visible = "".join(
        char for char in decoded
        if unicodedata.category(char) != "Cc" or char in "\t\n\r"
    )
    return " ".join(visible.split())

def shingles(text, width):
    words = text.split()
    return set(zip(*(words[offset:] for offset in range(width))))

def cross_split_leaks(documents):
    identities = set()
    prepared = []
    for document in documents:
        if document.identifier in identities:
            raise ValueError("repeated document identity")
        if document.split not in {"train", "val", "test"}:
            raise ValueError("invalid split")
        identities.add(document.identifier)
        normalized = normalize(document.raw)
        if not normalized:
            raise ValueError("empty normalized document")
        prepared.append((document, hashlib.sha256(normalized.encode()).digest(), shingles(normalized, 5)))
    leaks = []
    for (left, left_hash, left_shingles), (right, right_hash, right_shingles) in itertools.combinations(prepared, 2):
        if left.split == right.split:
            continue
        if left_hash == right_hash:
            leaks.append((left.identifier, right.identifier, "exact"))
            continue
        union_size = len(left_shingles | right_shingles)
        intersection_size = len(left_shingles & right_shingles)
        if union_size and 5 * intersection_size >= 4 * union_size:
            leaks.append((left.identifier, right.identifier, "near"))
    return leaks

class LeakOracleTests(unittest.TestCase):
    def test_nfc_whitespace_and_controls_preserve_exact_identity(self):
        documents = [
            Document("a", "train", "Café doce\nfeito hoje".encode()),
            Document("b", "test", "Cafe\u0301\t doce\x00 feito   hoje".encode()),
        ]
        self.assertEqual(cross_split_leaks(documents), [("a", "b", "exact")])

    def test_threshold_includes_exactly_eighty_percent(self):
        words = "um dois três quatro cinco seis sete oito"
        documents = [
            Document("a", "val", words.encode()),
            Document("b", "test", (words + " nove").encode()),
            Document("c", "train", (words + " nove dez").encode()),
        ]
        self.assertEqual(cross_split_leaks(documents), [
            ("a", "b", "near"),
            ("b", "c", "near"),
        ])

    def test_distinct_docs_and_same_split_pairs(self):
        one = b"um dois tres quatro cinco seis sete oito"
        another = b"rotina amostra texto livre folha caneta livro novo"
        self.assertEqual(cross_split_leaks([
            Document("a", "train", one),
            Document("b", "train", one),
            Document("c", "val", another),
        ]), [])
        self.assertEqual(cross_split_leaks([
            Document("a", "train", b"um"),
            Document("b", "val", b"dois"),
        ]), [])

    def test_blocks_bad_utf8_invalid_split_empty_and_repeated_doc_id(self):
        with self.assertRaises(UnicodeDecodeError):
            cross_split_leaks([Document("a", "train", b"\xff")])
        for invalid in [
            [Document("a", "invalid", b"text")],
            [Document("a", "train", b"  \t")],
            [Document("a", "train", b"um"), Document("a", "val", b"dois")],
        ]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                cross_split_leaks(invalid)

if __name__ == "__main__":
    unittest.main(verbosity=2)
