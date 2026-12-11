"""Offline synthetic integration check for document-aware uint16 mmap shards."""
import hashlib
import json
import mmap
import tempfile
import unittest
from pathlib import Path

import numpy as np

PAD, EOS = 0, 2
VOCAB = 8192

def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def make_fixture(root, documents):
    shard, offsets = root / "train.bin", root / "train.idx.npy"
    tokens = []
    boundaries = [0]
    for document in documents:
        tokens.extend((*document, EOS))
        boundaries.append(len(tokens))
    np.asarray(tokens, dtype="<u2").tofile(shard)
    np.save(offsets, np.asarray(boundaries, dtype="<u8"), allow_pickle=False)
    manifest = {"files": {path.name: sha(path) for path in (shard, offsets)}, "tokens": len(tokens)}
    (root / "manifest.json").write_text(json.dumps(manifest, sort_keys=True), encoding="utf-8")
    return sha(root / "manifest.json")

def inspect(root, expected_manifest):
    manifest_path = root / "manifest.json"
    if sha(manifest_path) != expected_manifest:
        raise ValueError("manifest hash mismatch")
    meta = json.loads(manifest_path.read_text(encoding="utf-8"))
    shard, offsets = root / "train.bin", root / "train.idx.npy"
    for path in (shard, offsets):
        if sha(path) != meta["files"][path.name]:
            raise ValueError(f"artifact hash mismatch: {path.name}")
    if shard.stat().st_size != 2 * meta["tokens"]:
        raise ValueError("unexpected shard size")
    boundaries = np.load(offsets, allow_pickle=False)
    if (boundaries.ndim != 1 or boundaries.dtype != np.dtype("<u8") or len(boundaries) < 2
            or boundaries[0] != 0 or boundaries[-1] != meta["tokens"]
            or np.any(boundaries[1:] <= boundaries[:-1])):
        raise ValueError("invalid document offsets")
    return shard, boundaries.tolist()

def window_plan(boundaries, width):
    return [(start, min(start + width + 1, end))
            for first, end in zip(boundaries, boundaries[1:])
            for start in range(first, end - 1, width)]

def read_window(tokens, span, width):
    start, stop = span
    fragment = tokens[start:stop].astype(np.int64)
    if np.any(fragment >= VOCAB):
        raise ValueError("token outside vocabulary")
    inputs = np.full(width, PAD, dtype=np.int64)
    labels = np.full(width, PAD, dtype=np.int64)
    valid = len(fragment) - 1
    inputs[:valid], labels[:valid] = fragment[:-1], fragment[1:]
    return inputs.tolist(), labels.tolist(), ([True] * valid + [False] * (width - valid))

def collect(root, checkpoint, stop, width=3):
    digest = checkpoint["manifest"]
    shard, boundaries = inspect(root, digest)
    plan = window_plan(boundaries, width)
    start = checkpoint["next_window"]
    if not 0 <= start <= stop <= len(plan):
        raise ValueError("invalid cursor")
    with shard.open("rb") as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as mapping:
        tokens = np.frombuffer(mapping, dtype="<u2")
        try:
            output = [read_window(tokens, span, width) for span in plan[start:stop]]
        finally:
            del tokens
    return output, {"next_window": stop, "manifest": digest}

class ShardTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        digest = make_fixture(self.root, [[10, 11, 12, 13], [8191], [20, 21]])
        self.initial = {"next_window": 0, "manifest": digest}

    def test_document_bounds_and_padding_mask(self):
        rows, _ = collect(self.root, self.initial, 4)
        self.assertEqual(rows, [
            ([10, 11, 12], [11, 12, 13], [True, True, True]),
            ([13, 0, 0], [2, 0, 0], [True, False, False]),
            ([8191, 0, 0], [2, 0, 0], [True, False, False]),
            ([20, 21, 0], [21, 2, 0], [True, True, False]),
        ])

    def test_resume_in_next_document(self):
        continuous, final = collect(self.root, self.initial, 4)
        prefix, cursor = collect(self.root, self.initial, 2)
        resumed, resumed_final = collect(self.root, json.loads(json.dumps(cursor)), 4)
        self.assertEqual(prefix + resumed, continuous)
        self.assertEqual(resumed_final, final)

    def test_artifact_tamper_and_invalid_cursor(self):
        with self.assertRaisesRegex(ValueError, "invalid cursor"):
            collect(self.root, dict(self.initial, next_window=-1), 4)
        for name in ("train.bin", "train.idx.npy", "manifest.json"):
            path = self.root / name
            data = path.read_bytes()
            path.write_bytes(data + b"!")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                collect(self.root, self.initial, 4)
            path.write_bytes(data)

if __name__ == "__main__":
    unittest.main(verbosity=2)

