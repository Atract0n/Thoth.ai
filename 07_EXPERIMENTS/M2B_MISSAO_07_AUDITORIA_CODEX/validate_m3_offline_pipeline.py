"""Run an offline synthetic fit -> frozen encoding -> mmap -> BPB experiment."""
import json
import math
import tempfile
from collections import Counter
from pathlib import Path

from thoth_neural.tokenizer import ByteTokenizer

from validate_m3_bpe_reference import fit
from validate_m3_mmap import EOS, collect, inspect, make_fixture, window_plan
from validate_m3_protocol import authorize_read, evaluate_bpb

BOS = 1
WIDTH = 7
TRAIN = ["Ação e reação.", "Café forte e pão.", "Ação de manhã.", "Café com açúcar."]
VAL = ["Café e pão pela manhã.", "Ação às três horas."]

def collect_targets(root, encoded):
    root.mkdir()
    manifest = make_fixture(root, [[BOS, *tokens] for tokens in encoded])
    _, boundaries = inspect(root, manifest)
    rows, cursor = collect(root, {"manifest": manifest, "next_window": 0},
                           len(window_plan(boundaries, WIDTH)), width=WIDTH)
    assert cursor["manifest"] == manifest
    targets = [target for _, labels, mask in rows
               for target, valid in zip(labels, mask) if valid and target != EOS]
    assert targets == [token for doc in encoded for token in doc]
    return targets, manifest

def measure(root, tokenizer, vocabulary, train_documents, val_documents):
    encoded_train = [tokenizer.encode(text) for text in train_documents]
    encoded_val = [tokenizer.encode(text) for text in val_documents]
    for text, ids in zip(val_documents, encoded_val):
        assert tokenizer.decode(ids) == text
    train, _ = collect_targets(root / "train", encoded_train)
    val, manifest = collect_targets(root / "val", encoded_val)
    counts = Counter(train)
    total = len(train) + vocabulary
    nll = math.fsum(-math.log((counts[token] + 1) / total) for token in val)
    source_bytes = sum(len(text.encode("utf-8")) for text in val_documents)
    return {"train_tokens": len(train), "val_tokens": len(val), "val_bytes": source_bytes,
            "val_bpb": evaluate_bpb(nll, source_bytes), "val_manifest": manifest}

def main():
    reads = []
    stage = "fit"
    raw_train = json.dumps(TRAIN, ensure_ascii=False).encode()

    def read(split):
        authorize_read(stage, split)
        reads.append((stage, split))
        return raw_train if split == "train" else json.dumps(VAL, ensure_ascii=False).encode()

    bpe = fit(read, max_merges=32)
    frozen = bpe.manifest()
    stage = "frozen"
    train_documents = json.loads(read("train"))
    val_documents = json.loads(read("val"))
    assert reads == [("fit", "train"), ("frozen", "train"), ("frozen", "val")]
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        for variant in ("byte", "bpe"):
            (root / variant).mkdir()
        byte = measure(root / "byte", ByteTokenizer(), 256, train_documents, val_documents)
        subword = measure(root / "bpe", bpe, 256 + len(bpe.pairs), train_documents, val_documents)
    assert bpe.manifest() == frozen
    assert byte["val_bytes"] == subword["val_bytes"] == byte["val_tokens"]
    assert subword["val_tokens"] < byte["val_tokens"]
    print("PASS: fit isolado, tokenizador congelado, BOS/EOS/padding excluídos dos targets de BPB.")
    print(json.dumps({"byte": byte, "bpe_reference": subword}, indent=2))

if __name__ == "__main__":
    main()
