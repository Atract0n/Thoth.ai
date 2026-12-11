"""Measure CPU shard verification and batch materialization on synthetic data."""
import json
from pathlib import Path
import tempfile
from time import perf_counter_ns

import numpy as np
import psutil

from token_shard import TokenShard, write_shard

DOCUMENTS = 5_000
DOCUMENT_TOKENS = 999
WIDTH = 512
BATCH = 32
WARMUP = 5
MEASURED = 100


def measure(path, digest, policy):
    rss_start = psutil.Process().memory_info().rss
    start = perf_counter_ns()
    with TokenShard(path, digest, width=WIDTH, policy=policy) as reader:
        open_ms = (perf_counter_ns() - start) / 1e6
        iterator = reader.batches_from(reader.cursor(), batch_size=BATCH, drop_last=True)
        for _ in range(WARMUP):
            next(iterator)
        samples = []
        for _ in range(MEASURED):
            start = perf_counter_ns()
            window, cursor = next(iterator)
            inputs, labels, mask = window.inputs, window.labels, window.loss_mask
            samples.append((perf_counter_ns() - start) / 1e6)
            assert inputs.shape == labels.shape == mask.shape == (BATCH, WIDTH)
            assert mask.any() and (labels[~mask] == 0).all()
        expected, expected_cursor = next(iterator)
        resumed, resumed_cursor = next(reader.batches_from(cursor, batch_size=BATCH, drop_last=True))
        assert resumed_cursor == expected_cursor
        assert all(np.array_equal(a, b) for a, b in zip((expected.inputs, expected.labels, expected.loss_mask),
                                                        (resumed.inputs, resumed.labels, resumed.loss_mask)))
        return {
            "policy": policy, "open_verify_ms": open_ms, "windows": len(reader),
            "median_batch_ms": float(np.median(samples)), "p95_batch_ms": float(np.percentile(samples, 95)),
            "rss_delta_at_end_bytes": psutil.Process().memory_info().rss - rss_start,
            "samples_ms": samples, "resume_exact": True,
        }


def main():
    rng = np.random.default_rng(42)
    with tempfile.TemporaryDirectory(prefix="thoth-m3-shard-bench-") as temp:
        path = Path(temp) / "shard"
        digest = write_shard(path, (rng.integers(4, 260, size=DOCUMENT_TOKENS, dtype=np.uint16)
                                   for _ in range(DOCUMENTS)), vocabulary_size=260)
        output = {
            "device": "cpu", "synthetic_documents": DOCUMENTS,
            "stored_tokens": DOCUMENTS * (DOCUMENT_TOKENS + 1),
            "batch_size": BATCH, "context": WIDTH, "warmup_batches": WARMUP,
            "measured_batches": MEASURED, "manifest_sha256": digest,
            "results": [measure(path, digest, policy) for policy in ("packed", "document")],
        }
        print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()

