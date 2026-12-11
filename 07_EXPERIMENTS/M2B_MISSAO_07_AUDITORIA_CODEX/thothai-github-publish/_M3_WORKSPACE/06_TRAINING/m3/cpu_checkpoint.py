"""Local, pickle-free publication of synthetic M3 training checkpoints."""

import hashlib
import json
import os
from pathlib import Path
import tempfile
import uuid

import torch
from safetensors.torch import load_file, save_file

FORMAT = "thoth.m3.cpu-checkpoint.v1"
CUDA_FORMAT = "thoth.m3.cuda-checkpoint.v1"
LEGACY_CUDA_FORMAT = "thoth.m3.cuda-checkpoint.v1-legacy"
POINTER = "LATEST.json"
METADATA = "state.json"
TENSORS = "state.safetensors"
MANIFEST = "manifest.json"


def _hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _write_json(path, value):
    with path.open("w", encoding="utf-8") as stream:
        json.dump(value, stream, sort_keys=True, allow_nan=False, separators=(",", ":"))
        stream.flush()
        os.fsync(stream.fileno())


def _pack(value, tensors):
    if isinstance(value, torch.Tensor):
        key = str(len(tensors))
        tensors[key] = value.detach().to(device="cpu", copy=True).contiguous()
        return {"tensor": key}
    if isinstance(value, dict):
        if any(type(key) not in {str, int} for key in value):
            raise TypeError("unsupported checkpoint dictionary key")
        return {"mapping": [[key, _pack(item, tensors)] for key, item in value.items()]}
    if isinstance(value, (tuple, list)):
        return {type(value).__name__: [_pack(item, tensors) for item in value]}
    if value is None or type(value) in {bool, int, float, str}:
        return value
    raise TypeError(f"unsupported checkpoint value: {type(value).__name__}")


def _unpack(value, tensors):
    if not isinstance(value, dict):
        return value
    kind, payload = next(iter(value.items()))
    if kind == "tensor":
        return tensors[payload]
    if kind == "mapping":
        return {key: _unpack(item, tensors) for key, item in payload}
    if kind == "list":
        return [_unpack(item, tensors) for item in payload]
    if kind == "tuple":
        return tuple(_unpack(item, tensors) for item in payload)
    raise ValueError("unknown checkpoint state encoding")


def save_checkpoint(root, *, model, optimizer, scheduler, scaler, cursor):
    """Commit one immutable generation under a local, single-writer root."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    generation = f"generation-{uuid.uuid4().hex}"
    state = {
        "model": model.state_dict(), "optimizer": optimizer.state_dict(),
        "scheduler": scheduler.state_dict(), "scaler": scaler.state_dict(),
        "rng_cpu": torch.get_rng_state(), "cursor": cursor,
    }
    uses_cuda = any(t.device.type == "cuda" for t in model.state_dict().values())
    if uses_cuda:
        # Synchronize pending kernels before defining a durable model/RNG boundary.
        torch.cuda.synchronize()
        state["rng_cuda"] = [[device_state] for device_state in torch.cuda.get_rng_state_all()]
        state["cuda_device_count"] = torch.cuda.device_count()
        state["cuda_devices"] = list(range(torch.cuda.device_count()))
    tensors = {}
    packed = _pack(state, tensors)
    with tempfile.TemporaryDirectory(dir=root) as temp:
        staging = Path(temp) / "generation"
        staging.mkdir()
        _write_json(staging / METADATA, packed)
        save_file(tensors, staging / TENSORS)
        with (staging / TENSORS).open("r+b") as stream:
            os.fsync(stream.fileno())
        _write_json(staging / MANIFEST, {
            "format": CUDA_FORMAT if uses_cuda else FORMAT,
            "files": {name: _hash(staging / name) for name in (METADATA, TENSORS)},
        })
        manifest_hash = _hash(staging / MANIFEST)
        staging.rename(root / generation)
        pending = Path(temp) / POINTER
        _write_json(pending, {"generation": generation, "manifest_sha256": manifest_hash})
        os.replace(pending, root / POINTER)
    return generation


def read_checkpoint(root):
    """Validate the committed files and return state before mutating live objects."""
    root = Path(root).resolve()
    pointer = json.loads((root / POINTER).read_text(encoding="utf-8"))
    generation = (root / pointer["generation"]).resolve()
    if generation.parent != root or not generation.name.startswith("generation-"):
        raise ValueError("checkpoint generation outside root")
    if _hash(generation / MANIFEST) != pointer["manifest_sha256"]:
        raise ValueError("checkpoint manifest hash mismatch")
    manifest = json.loads((generation / MANIFEST).read_text(encoding="utf-8"))
    if manifest["format"] not in {FORMAT, CUDA_FORMAT, LEGACY_CUDA_FORMAT} or set(manifest["files"]) != {METADATA, TENSORS}:
        raise ValueError("invalid checkpoint manifest")
    for name, digest in manifest["files"].items():
        if _hash(generation / name) != digest:
            raise ValueError(f"checkpoint hash mismatch: {name}")
    packed = json.loads((generation / METADATA).read_text(encoding="utf-8"))
    state = _unpack(packed, load_file(generation / TENSORS, device="cpu"))
    required = {"model", "optimizer", "scheduler", "scaler", "rng_cpu", "cursor"}
    if manifest["format"] in {CUDA_FORMAT, LEGACY_CUDA_FORMAT}:
        required |= {"rng_cuda", "cuda_device_count"}
    if manifest["format"] == CUDA_FORMAT:
        required.add("cuda_devices")
    if set(state) != required:
        raise ValueError("incomplete checkpoint state")
    if manifest["format"] in {CUDA_FORMAT, LEGACY_CUDA_FORMAT}:
        count = state["cuda_device_count"]
        rng = state["rng_cuda"]
        devices = state.get("cuda_devices", list(range(count)))
        if (type(count) is not int or count < 1 or devices != list(range(count))
                or not isinstance(rng, list) or len(rng) != count
                or any((isinstance(device_rng, list) and len(device_rng) == 1
                        and isinstance(device_rng[0], torch.Tensor) and device_rng[0].dtype == torch.uint8
                        and device_rng[0].ndim == 1 and device_rng[0].numel()) is False
                       for device_rng in rng)):
            raise ValueError("invalid CUDA RNG state")
    return state


def restore_checkpoint(root, *, model, optimizer, scheduler, scaler):
    """Restore a verified generation to constructed objects and return the data cursor.

    Requires the original CUDA device topology for CUDA checkpoints. Objects must be
    freshly constructed with the same architecture and optimizer configuration.
    """
    state = read_checkpoint(root)
    uses_cuda = any(t.device.type == "cuda" for t in model.state_dict().values())
    if uses_cuda != ("rng_cuda" in state):
        raise ValueError("checkpoint and model device types differ")
    device_ids = state.get("cuda_devices", list(range(state.get("cuda_device_count", 0))))
    if uses_cuda and (torch.cuda.device_count() != state["cuda_device_count"]
                      or device_ids != list(range(torch.cuda.device_count()))):
        raise ValueError("CUDA device topology differs")
    model.load_state_dict(state["model"])
    optimizer.load_state_dict(state["optimizer"])
    scheduler.load_state_dict(state["scheduler"])
    scaler.load_state_dict(state["scaler"])
    torch.set_rng_state(state["rng_cpu"])
    if uses_cuda:
        states = [device_rng[0] if isinstance(device_rng, list) else device_rng
                  for device_rng in state["rng_cuda"]]
        torch.cuda.set_rng_state_all(states)
    return state["cursor"]
