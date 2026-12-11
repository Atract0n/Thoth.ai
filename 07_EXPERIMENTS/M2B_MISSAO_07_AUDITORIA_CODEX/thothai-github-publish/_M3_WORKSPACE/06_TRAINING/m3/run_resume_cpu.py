"""Run EXP-N4's 100-step resume control on the full Thoth model in CPU."""

from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import tempfile

import torch
from torch.nn.functional import cross_entropy

from cpu_checkpoint import read_checkpoint, save_checkpoint
from thoth_neural.config import a_nano_byte_config
from thoth_neural.model import ThothGPTModern
from thoth_neural.tokenizer import ByteTokenizer
from token_shard import Cursor, TokenShard, write_shard

STEPS = 100
CUT = 50
WIDTH = 8


def setup():
    model = ThothGPTModern(a_nano_byte_config(seed=42))
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-4, foreach=False)
    return {
        "model": model,
        "optimizer": optimizer,
        "scheduler": torch.optim.lr_scheduler.StepLR(optimizer, step_size=20, gamma=0.9),
        "scaler": torch.amp.GradScaler("cpu", init_scale=32, growth_interval=32),
    }


def run(parts, reader, progress, stop):
    trace = []
    model, optimizer = parts["model"], parts["optimizer"]
    scheduler, scaler = parts["scheduler"], parts["scaler"]
    next_step, epoch = progress["next_step"], progress["epoch"]
    cursor = Cursor(**progress["window"])
    for step in range(next_step, stop):
        if cursor.next_window == len(reader):
            epoch += 1
            cursor = reader.cursor()
        window, after = next(reader.iter_from(cursor))
        features = torch.from_numpy(window.inputs[None, :])
        labels = torch.from_numpy(window.labels)
        mask = torch.from_numpy(window.loss_mask)
        optimizer.zero_grad(set_to_none=True)
        logits, _ = model(features, sdpa_backend="math")
        loss = cross_entropy(logits[0, mask], labels[mask])
        if not torch.isfinite(loss):
            raise RuntimeError(f"nonfinite loss at step {step}")
        trace.append([step, epoch, cursor.next_window, loss.item(), scheduler.get_last_lr(), scaler.get_scale()])
        scaler.scale(loss).backward()
        scaler.step(optimizer)
        scaler.update()
        scheduler.step()
        cursor = after
    return trace, {"next_step": stop, "epoch": epoch, "window": asdict(cursor)}


def compare_state(expected, actual, path=""):
    if isinstance(expected, torch.Tensor):
        if not torch.equal(expected, actual):
            raise AssertionError(f"tensor mismatch: {path}")
    elif isinstance(expected, dict):
        if expected.keys() != actual.keys():
            raise AssertionError(f"keys differ: {path}")
        for key in expected:
            compare_state(expected[key], actual[key], f"{path}/{key}")
    elif isinstance(expected, (list, tuple)):
        if type(expected) is not type(actual) or len(expected) != len(actual):
            raise AssertionError(f"sequence mismatch: {path}")
        for index, (left, right) in enumerate(zip(expected, actual)):
            compare_state(left, right, f"{path}/{index}")
    elif expected != actual:
        raise AssertionError(f"value mismatch: {path}")


def main():
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    tokenizer = ByteTokenizer()
    documents = [f"Amostra sintética {i:02d}: ação e café." for i in range(8)]
    with tempfile.TemporaryDirectory(prefix="thoth-m3-exp-n4-") as temp:
        root = Path(temp)
        shard = root / "shard"
        digest = write_shard(shard, [tokenizer.encode(text) for text in documents],
                             vocabulary_size=tokenizer.vocab_size)
        with TokenShard(shard, digest, width=WIDTH, policy="document") as reader:
            initial = {"next_step": 0, "epoch": 0, "window": asdict(reader.cursor())}
            torch.manual_seed(42)
            original = setup()
            first, at_cut = run(original, reader, initial, CUT)
            checkpoint = root / "checkpoints"
            save_checkpoint(checkpoint, **original, cursor=at_cut)
            print("Checkpoint publicado após os primeiros 50 passos.", flush=True)
            continuous, final = run(original, reader, at_cut, STEPS)
            rng_cpu = torch.get_rng_state()
            resumed = setup()
            restored = read_checkpoint(checkpoint)
            compare_state(at_cut, restored["cursor"], "checkpoint_cursor")
            for name, component in resumed.items():
                component.load_state_dict(restored[name])
            torch.set_rng_state(restored["rng_cpu"])
            del restored
            replayed, replayed_final = run(resumed, reader, at_cut, STEPS)
            compare_state(continuous, replayed, "trace")
            compare_state(final, replayed_final, "final_cursor")
            compare_state(rng_cpu, torch.get_rng_state(), "rng_cpu")
            for name in original:
                compare_state(original[name].state_dict(), resumed[name].state_dict(), name)
            compare_state(True, resumed["model"].tok_emb.weight is resumed["model"].lm_head.weight, "weight_tying")
            trace = json.dumps(first + continuous, separators=(",", ":")).encode()
            print(json.dumps({
                "status": "PASS", "device": "cpu", "steps": STEPS, "checkpoint_after": CUT,
                "variant": "A-Nano-Byte", "torch": str(torch.__version__),
                "weights_optimizer_scheduler_scaler_rng": "exact",
                "shard_sha256": digest, "trace_sha256": hashlib.sha256(trace).hexdigest(),
                "final_cursor": final,
            }, indent=2), flush=True)


if __name__ == "__main__":
    main()
