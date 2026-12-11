"""Run a measured synthetic DEV9 training pass on L4 or a short CPU smoke."""

import argparse
from contextlib import nullcontext
import hashlib
import json
from pathlib import Path
from statistics import median
import sys
import tempfile
from time import perf_counter
from zipfile import ZipFile

import torch

from stage_colab_dev9 import EXPECTED_SHA256


def measure(archive, *, cpu_smoke):
    with archive.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
        if digest != EXPECTED_SHA256:
            raise ValueError("DEV9 ZIP SHA-256 mismatch")
        source.seek(0)
        with tempfile.TemporaryDirectory(prefix="thoth-l4-") as directory:
            root = Path(directory)
            with ZipFile(source) as bundle:
                bundle.extractall(root)
            sys.path.insert(0, str(root / "02_NEURAL_MODEL/src"))
            return run(root, digest, cpu_smoke)


def run(root, digest, cpu_smoke):
    from thoth_neural.config import a_nano_byte_config
    from thoth_neural.model import ThothGPTModern

    if not Path(sys.modules[ThothGPTModern.__module__].__file__).is_relative_to(root):
        raise RuntimeError("model was not imported from the canonical ZIP")
    device = torch.device("cpu" if cpu_smoke else "cuda")
    if not cpu_smoke and (not torch.cuda.is_available() or "L4" not in torch.cuda.get_device_name(0)):
        raise RuntimeError("requires a connected NVIDIA L4")
    torch.set_num_threads(2)
    torch.manual_seed(42)
    model = ThothGPTModern(a_nano_byte_config(seed=42)).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-4)
    scaler = torch.amp.GradScaler(device.type, enabled=not cpu_smoke)
    backend = "math" if cpu_smoke else "efficient"
    batch, width, warmup, count = (2, 8, 1, 3) if cpu_smoke else (4, 128, 5, 100)
    tokens = torch.randint(4, 260, (16, batch, width + 1), generator=torch.Generator().manual_seed(42))
    if not cpu_smoke:
        tokens = tokens.pin_memory()
        torch.cuda.reset_peak_memory_stats()
    elapsed, losses = [], []
    scale_drops = 0
    for step in range(count + warmup):
        started = perf_counter()
        sample = tokens[step % len(tokens)].to(device, non_blocking=not cpu_smoke)
        optimizer.zero_grad(set_to_none=True)
        precision = nullcontext() if cpu_smoke else torch.autocast("cuda", dtype=torch.float16)
        with precision:
            logits, _ = model(sample[:, :-1].contiguous(), sdpa_backend=backend)
            loss = torch.nn.functional.cross_entropy(logits.reshape(-1, 260), sample[:, 1:].reshape(-1))
        scale = scaler.get_scale()
        scaler.scale(loss).backward()
        scaler.step(optimizer)
        scaler.update()
        if not cpu_smoke:
            torch.cuda.synchronize()
        duration = perf_counter() - started
        if not torch.isfinite(loss):
            raise RuntimeError(f"nonfinite loss at step {step}")
        if step >= warmup:
            elapsed.append(duration)
            losses.append(loss.item())
            scale_drops += int(scaler.get_scale() < scale)
    if any(not torch.isfinite(parameter).all().item() for parameter in model.parameters()):
        raise RuntimeError("nonfinite model parameters")
    return {
        "status": "PASS", "archive_sha256": digest, "torch_version": str(torch.__version__),
        "hardware": "CPU smoke" if cpu_smoke else torch.cuda.get_device_name(0),
        "backend": backend, "batch": batch, "context": width, "measured_steps": count,
        "median_step_ms": 1000 * median(elapsed), "tokens_per_second": count * batch * width / sum(elapsed),
        "first_loss": losses[0], "last_loss": losses[-1], "scale_drops": scale_drops,
        "peak_vram_bytes": None if cpu_smoke else torch.cuda.max_memory_allocated(),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--cpu-smoke", action="store_true")
    args = parser.parse_args()
    print(json.dumps(measure(args.archive, cpu_smoke=args.cpu_smoke), indent=2))
