import os
from pathlib import Path
import sys
from unittest.mock import patch

import pytest
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cpu_checkpoint import read_checkpoint, restore_checkpoint, save_checkpoint


def build():
    model = torch.nn.Sequential(torch.nn.Linear(2, 3), torch.nn.Dropout(0.25), torch.nn.Linear(3, 1))
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.01)
    scheduler = torch.optim.lr_scheduler.StepLR(optimizer, step_size=2)
    scaler = torch.amp.GradScaler("cpu", init_scale=32, growth_interval=2)
    return model, optimizer, scheduler, scaler


def step(parts):
    model, optimizer, scheduler, scaler = parts
    optimizer.zero_grad(set_to_none=True)
    loss = model(torch.randn(2, 2)).square().mean()
    scaler.scale(loss).backward()
    scaler.step(optimizer)
    scaler.update()
    scheduler.step()
    return loss.item()


def persist(root, parts, cursor):
    return save_checkpoint(root, **dict(zip(("model", "optimizer", "scheduler", "scaler"), parts)),
                           cursor={"next_step": cursor})


def test_resume_and_interrupted_publication(tmp_path):
    torch.manual_seed(42)
    original = build()
    for _ in range(50):
        step(original)
    persist(tmp_path, original, 50)
    expected = [step(original) for _ in range(50)]
    continued = build()
    state = read_checkpoint(tmp_path)
    assert state["cursor"] == {"next_step": 50}
    for part, key in zip(continued, ("model", "optimizer", "scheduler", "scaler")):
        part.load_state_dict(state[key])
    torch.set_rng_state(state["rng_cpu"])
    assert [step(continued) for _ in range(50)] == expected
    for key, tensor in original[0].state_dict().items():
        assert torch.equal(tensor, continued[0].state_dict()[key])

    previous = (tmp_path / "LATEST.json").read_bytes()
    with patch.object(os, "replace", side_effect=OSError("simulated pointer failure")):
        with pytest.raises(OSError, match="simulated pointer failure"):
            persist(tmp_path, continued, 100)
    assert (tmp_path / "LATEST.json").read_bytes() == previous
    assert read_checkpoint(tmp_path)["cursor"] == {"next_step": 50}
    persist(tmp_path, continued, 100)
    assert read_checkpoint(tmp_path)["cursor"] == {"next_step": 100}


@pytest.mark.parametrize("name", ["manifest.json", "state.json", "state.safetensors"])
def test_rejects_tampering(tmp_path, name):
    generation = persist(tmp_path, build(), 0)
    target = tmp_path / generation / name
    data = target.read_bytes()
    target.write_bytes(bytes([data[0] ^ 1]) + data[1:])
    with pytest.raises(ValueError, match="hash mismatch"):
        read_checkpoint(tmp_path)


def test_restore_api_restores_rng_and_optimizer_trajectory(tmp_path):
    torch.manual_seed(2026)
    original = build()
    for _ in range(3):
        step(original)
    persist(tmp_path, original, 3)
    expected = [step(original) for _ in range(4)]
    restored = build()
    cursor = restore_checkpoint(tmp_path, **dict(zip(
        ("model", "optimizer", "scheduler", "scaler"), restored)))
    assert cursor == {"next_step": 3}
    assert [step(restored) for _ in range(4)] == expected


def test_cuda_checkpoint_refuses_cpu_restore_before_mutation(tmp_path):
    # Fabricated CUDA metadata tests format validation only; real CUDA replay is separate.
    import cpu_checkpoint as checkpoint
    parts = build()
    persist(tmp_path, parts, 0)
    state = read_checkpoint(tmp_path)
    state.update(rng_cuda=[torch.zeros(16, dtype=torch.uint8)], cuda_device_count=1)
    before = {key: value.clone() for key, value in parts[0].state_dict().items()}
    with patch.object(checkpoint, "read_checkpoint", return_value=state):
        with pytest.raises(ValueError, match="device types differ"):
            restore_checkpoint(tmp_path, **dict(zip(("model", "optimizer", "scheduler", "scaler"), parts)))
    assert all(torch.equal(value, parts[0].state_dict()[key]) for key, value in before.items())

