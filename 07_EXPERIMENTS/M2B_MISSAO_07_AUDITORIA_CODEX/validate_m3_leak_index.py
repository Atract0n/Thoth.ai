"""Compare a complete inverted-index candidate search with the all-pairs leak oracle."""
import hashlib
import itertools
import random
from collections import defaultdict
from time import perf_counter

from validate_m3_leak_oracle import Document, cross_split_leaks, normalize, shingles

SPLITS = ("train", "val", "test")

def indexed_leaks(documents):
    postings = defaultdict(list)
    exact_matches = defaultdict(list)
    results = []
    sizes = []
    hashes = []
    identities = set()
    for position, document in enumerate(documents):
        if document.identifier in identities:
            raise ValueError("repeated document identity")
        if document.split not in SPLITS:
            raise ValueError("invalid split")
        identities.add(document.identifier)
        text = normalize(document.raw)
        if not text:
            raise ValueError("empty normalized document")
        digest = hashlib.sha256(text.encode()).digest()
        grams = shingles(text, 5)
        hashes.append(digest)
        sizes.append(len(grams))
        for earlier in exact_matches[digest]:
            if documents[earlier].split != document.split:
                results.append((earlier, position, "exact"))
        exact_matches[digest].append(position)

        intersections = defaultdict(int)
        for gram in grams:
            for earlier in postings[gram]:
                if documents[earlier].split != document.split and hashes[earlier] != digest:
                    intersections[earlier] += 1
            postings[gram].append(position)
        for earlier, shared in intersections.items():
            union = sizes[earlier] + len(grams) - shared
            if 5 * shared >= 4 * union:
                results.append((earlier, position, "near"))
    return [(documents[a].identifier, documents[b].identifier, kind)
            for a, b, kind in sorted(results)]

def fixtures(seed, count):
    rng = random.Random(seed)
    documents = []
    for index in range(count):
        split = SPLITS[index % 3]
        mode = index % 10
        if index >= 2 and mode in (0, 1, 2):
            previous = rng.randrange(index)
            text = documents[previous].raw.decode()
            if mode == 1:
                text += " palavraextra"
            if mode == 2:
                text = text.replace(" ", "\n  ")
        else:
            length = rng.randint(2, 30)
            text = " ".join(f"w{rng.randrange(45)}" for _ in range(length))
        documents.append(Document(f"doc-{index}", split, text.encode()))
    return documents

def main():
    total = 0
    for seed in range(80):
        docs = fixtures(seed, 60)
        expected = cross_split_leaks(docs)
        assert indexed_leaks(docs) == expected, seed
        total += len(expected)
    assert total > 0
    assert indexed_leaks([Document("short-a", "train", b"um"),
                          Document("short-b", "test", b"um")]) == [
                              ("short-a", "short-b", "exact")]
    print(f"PASS: 80 corpora sintéticos, 4.800 documentos e {total} pares detectados com paridade integral.")
    boundary = [
        Document("train", "train", b"um dois tres quatro cinco seis sete oito"),
        Document("val", "val", b"um dois tres quatro cinco seis sete oito nove"),
        Document("test", "test", b"um dois tres quatro cinco seis sete oito nove dez"),
    ]
    assert indexed_leaks(boundary) == [("train", "val", "near"), ("val", "test", "near")]
    print("PASS: limiar inclusivo de 0,80 e duplicatas curtas sem 5-gramas.")
    dense = [
        Document(f"dense-{i}", SPLITS[i % 3],
                 f"texto repetido com muitas palavras em comum para todo documento sintético preparado {i}".encode())
        for i in range(120)
    ]
    expected_dense = cross_split_leaks(dense)
    assert len(expected_dense) == 4_800
    assert indexed_leaks(dense) == expected_dense
    print("PASS: 4.800 pares no cenário denso, sem perda de cobertura.")
    docs = fixtures(734, 800)
    start = perf_counter()
    expected = cross_split_leaks(docs)
    exact_ms = (perf_counter() - start) * 1e3
    start = perf_counter()
    actual = indexed_leaks(docs)
    index_ms = (perf_counter() - start) * 1e3
    assert actual == expected
    comparisons = sum(a.split != b.split for a, b in itertools.combinations(docs, 2))
    print(f"PASS: 800 documentos, {comparisons} pares potenciais, {len(actual)} ocorrências; "
          f"referência {exact_ms:.1f} ms, índice {index_ms:.1f} ms (uma medição local).")

if __name__ == "__main__":
    main()


