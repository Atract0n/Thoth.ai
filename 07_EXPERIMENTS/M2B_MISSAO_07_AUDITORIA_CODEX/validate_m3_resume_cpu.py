"""CPU experiment for EXP-N4 state parity; uses synthetic tensors and a tiny model."""
import hashlib
import json
import tempfile
from pathlib import Path

import torch
from safetensors.torch import load, save_file

from validate_m3_protocol import batch_cursor

SEED = 42
TOKEN_COUNT = 1_000_000

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def setup():
    model = torch.nn.Sequential(torch.nn.Linear(4, 8), torch.nn.Dropout(0.2), torch.nn.Linear(8, 1))
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.003)
    scheduler = torch.optim.lr_scheduler.StepLR(optimizer, step_size=20, gamma=0.9)
    scaler = torch.amp.GradScaler("cpu", init_scale=32, growth_interval=16)
    return model, optimizer, scheduler, scaler

def run(parts, start, stop):
    model, optimizer, scheduler, scaler = parts
    trace = []
    for step in range(start, stop):
        cursor = batch_cursor(step, TOKEN_COUNT)
        generator = torch.Generator().manual_seed(cursor[0] * TOKEN_COUNT + cursor[1])
        features = torch.randn(8, 4, generator=generator)
        labels = torch.randn(8, 1, generator=generator)
        optimizer.zero_grad(set_to_none=True)
        loss = torch.nn.functional.mse_loss(model(features), labels)
        trace.append((cursor, loss.item(), scheduler.get_last_lr(), scaler.get_scale()))
        scaler.scale(loss).backward()
        scaler.step(optimizer)
        scaler.update()
        scheduler.step()
    return trace

def save(root, parts, next_step):
    model, optimizer, scheduler, scaler = parts
    opt = optimizer.state_dict()
    tensors = {f"model.{name}": value for name, value in model.state_dict().items()}
    for parameter, state in opt["state"].items():
        for name, value in state.items():
            tensors[f"adamw.{parameter}.{name}"] = value
    tensors["rng.cpu"] = torch.get_rng_state()
    save_file(tensors, root / "state.safetensors")
    metadata = {
        "next_step": next_step,
        "cursor": batch_cursor(next_step, TOKEN_COUNT),
        "param_groups": opt["param_groups"],
        "scheduler": scheduler.state_dict(),
        "scaler": scaler.state_dict(),
    }
    (root / "meta.json").write_text(json.dumps(metadata), encoding="utf-8")
    (root / "manifest.json").write_text(json.dumps({
        name: digest(root / name) for name in ("meta.json", "state.safetensors")
    }), encoding="utf-8")

def restore(root):
    expected = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    for name in ("meta.json", "state.safetensors"):
        if digest(root / name) != expected[name]:
            raise ValueError(f"hash mismatch: {name}")
    metadata = json.loads((root / "meta.json").read_text(encoding="utf-8"))
    tensors = load((root / "state.safetensors").read_bytes())
    parts = setup()
    model, optimizer, scheduler, scaler = parts
    model.load_state_dict({key: tensors[f"model.{key}"] for key in model.state_dict()})
    parameter_ids = [key for group in metadata["param_groups"] for key in group["params"]]
    for group in metadata["param_groups"]:
        group["betas"] = tuple(group["betas"])
    optimizer.load_state_dict({
        "param_groups": metadata["param_groups"],
        "state": {
            parameter: {
                name: tensors[f"adamw.{parameter}.{name}"]
                for name in ("step", "exp_avg", "exp_avg_sq")
            }
            for parameter in parameter_ids
        },
    })
    scheduler.load_state_dict(metadata["scheduler"])
    scaler.load_state_dict(metadata["scaler"])
    torch.set_rng_state(tensors["rng.cpu"])
    assert tuple(metadata["cursor"]) == batch_cursor(metadata["next_step"], TOKEN_COUNT)
    return parts, metadata["next_step"]

def run_experiment():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(SEED)
    control = setup()
    trace = run(control, 0, 100)
    expected_rng = torch.get_rng_state()
    torch.manual_seed(SEED)
    branch = setup()
    prefix = run(branch, 0, 50)
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        save(root, branch, 50)
        restored, next_step = restore(root)
        assert trace == prefix + run(restored, next_step, 100)
        assert torch.equal(expected_rng, torch.get_rng_state())
        for name, value in control[0].state_dict().items():
            assert torch.equal(value, restored[0].state_dict()[name])
        assert control[2].state_dict() == restored[2].state_dict()
        assert control[3].state_dict() == restored[3].state_dict()
        want, actual = control[1].state_dict(), restored[1].state_dict()
        assert want["param_groups"] == actual["param_groups"]
        for parameter, state in want["state"].items():
            for name, value in state.items():
                assert torch.equal(value, actual["state"][parameter][name])
        print("PASS: 100 passos; perdas, cursores, LR, escala, pesos, AdamW e RNG idênticos.")
        for name in ("meta.json", "state.safetensors"):
            path = root / name
            original = path.read_bytes()
            path.write_bytes(original + b"!")
            try:
                restore(root)
            except ValueError as error:
                assert str(error) == f"hash mismatch: {name}"
            else:
                raise AssertionError(f"adulteração aceita: {name}")
            path.write_bytes(original)
        print("PASS: adulteração de JSON e safetensors rejeitada antes da restauração.")

if __name__ == "__main__":
    run_experiment()

