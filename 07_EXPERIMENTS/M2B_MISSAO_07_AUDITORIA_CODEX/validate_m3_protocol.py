"""Synthetic checks of the proposed M3 execution protocol."""
import hashlib
import json
import math
import unittest

TOKENS_PER_STEP = 32 * 512

def batch_cursor(step, tokens):
    steps_per_epoch = math.ceil(tokens / TOKENS_PER_STEP)
    epoch, batch = divmod(step, steps_per_epoch)
    start = batch * TOKENS_PER_STEP
    return epoch, start, min(start + TOKENS_PER_STEP, tokens)

def authorize_read(stage, split):
    if split == "train" or (stage == "frozen" and split == "val"):
        return
    raise PermissionError(f"{stage}: {split}")

def evaluate_bpb(nll_nats, source_bytes):
    if source_bytes <= 0 or not math.isfinite(nll_nats) or nll_nats < 0:
        raise ValueError("invalid evaluation aggregate")
    return nll_nats / (math.log(2) * source_bytes)

def verify_seal(data, expected_sha256):
    if hashlib.sha256(data).hexdigest() != expected_sha256:
        raise ValueError("artifact hash mismatch")

class ProtocolTests(unittest.TestCase):
    def test_training_and_evaluation_boundaries(self):
        authorize_read("fit", "train")
        authorize_read("frozen", "train")
        authorize_read("frozen", "val")
        for stage, split in [("fit", "val"), ("fit", "test"), ("frozen", "test")]:
            with self.subTest(stage=stage, split=split), self.assertRaises(PermissionError):
                authorize_read(stage, split)

    def test_resume_preserves_all_100_batch_identities(self):
        tokens = 1_000_000
        continuous = [batch_cursor(step, tokens) for step in range(100)]
        state = json.loads(json.dumps({"next_step": 50, "cursor": continuous[50]}))
        self.assertEqual(tuple(state["cursor"]), batch_cursor(state["next_step"], tokens))
        resumed = [batch_cursor(step, tokens) for step in range(state["next_step"], 100)]
        self.assertEqual(continuous, continuous[:50] + resumed)
        self.assertEqual(continuous[61], (0, 999_424, 1_000_000))
        self.assertEqual(continuous[62], (1, 0, 16_384))

    def test_bpb_invariant_under_token_segmentation(self):
        self.assertAlmostEqual(evaluate_bpb(8 * math.log(2), 4), 2.0)
        self.assertAlmostEqual(evaluate_bpb(sum([2, 1, 5]) * math.log(2), 4), 2.0)
        for nll, count in [(1, 0), (float("inf"), 4), (-1, 4)]:
            with self.subTest(nll=nll, count=count), self.assertRaises(ValueError):
                evaluate_bpb(nll, count)

    def test_seal_detects_changed_bytes(self):
        data = "Amostra sintética.".encode()
        digest = hashlib.sha256(data).hexdigest()
        verify_seal(data, digest)
        with self.assertRaises(ValueError):
            verify_seal(data + b"!", digest)

if __name__ == "__main__":
    unittest.main(verbosity=2)
