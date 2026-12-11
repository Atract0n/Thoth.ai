"""Atomic generation-level checkpoint persistence using safetensors (M2-A, D-021).

Private and proprietary (D-019).
Implements Audit Operational Adjustment #2:
- Weights saved strictly in `.safetensors` (zero pickle execution surface).
- Explicit deduplication of tied embeddings (`tok_emb.weight` stored once; `lm_head.weight`
  omitted from safetensors and declared in safe JSON metadata `tied_weights`).
- Atomic generation commit protocol:
  1. Write `model.safetensors`, `checkpoint_meta.json`, and `generation_manifest.json`
     inside an isolated staging directory (`staging/.tmp_<gen_id>_<pid>/`), fsyncing files.
  2. Publish the complete generation directory into `generations/<gen_id>/`.
  3. Atomically commit `LATEST_COMMIT.json` via temporary file + fsync + `os.replace()`.
- An interruption before step 3 never exposes an incomplete generation and preserves the
  previous committed checkpoint intact.
- Fail-closed SHA-256 verification on load rejects 1-byte corruption in any file.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import torch
from safetensors.torch import load_file as safetensors_load_file
from safetensors.torch import save_file as safetensors_save_file

from thoth_neural import __contract_version__, __version__
from thoth_neural.config import ThothModelConfig
from thoth_neural.model import ThothGPTModern

LATEST_COMMIT_FILENAME = "LATEST_COMMIT.json"
WEIGHTS_FILENAME = "model.safetensors"
META_FILENAME = "checkpoint_meta.json"
MANIFEST_FILENAME = "generation_manifest.json"


class CheckpointIntegrityError(RuntimeError):
    """Raised fail-closed on missing, tampered, or inconsistent checkpoint generations."""


@dataclass(frozen=True)
class CheckpointSaveReceipt:
    generation_id: str
    generation_dir: Path
    commit_path: Path
    weights_sha256: str
    meta_sha256: str
    manifest_sha256: str
    step: int


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest().upper()


def _fsync_file(path: Path) -> None:
    with path.open("r+b") as f:
        os.fsync(f.fileno())


def _fsync_dir(path: Path) -> None:
    if os.name == "posix":
        fd = os.open(str(path), os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def _canonical_json_bytes(obj: dict[str, Any]) -> bytes:
    text = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return (text + "\n").encode("utf-8")


def _write_bytes_fsync(path: Path, data: bytes) -> None:
    with path.open("wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


def _deduplicated_state_dict(model: ThothGPTModern) -> tuple[dict[str, torch.Tensor], dict[str, str]]:
    """Return CPU contiguous tensors with tied aliases deduplicated for safetensors."""
    if not (
        model.lm_head.weight is model.tok_emb.weight
        and model.lm_head.weight.data_ptr() == model.tok_emb.weight.data_ptr()
    ):
        raise CheckpointIntegrityError(
            "Model violates mandatory tie_embeddings invariant before save."
        )

    tensors: dict[str, torch.Tensor] = {}
    tied_weights: dict[str, str] = {"lm_head.weight": "tok_emb.weight"}
    seen_ptrs: dict[int, str] = {}

    for key, tensor in model.state_dict().items():
        if key == "lm_head.weight":
            continue
        t_cpu = tensor.detach().cpu().contiguous()
        if not torch.isfinite(t_cpu).all():
            raise CheckpointIntegrityError(
                f"Refusing to save non-finite tensor '{key}' (contains NaN/Inf)."
            )
        ptr = tensor.data_ptr()
        if ptr in seen_ptrs:
            tied_weights[key] = seen_ptrs[ptr]
            continue
        seen_ptrs[ptr] = key
        tensors[key] = t_cpu.clone()

    if "tok_emb.weight" not in tensors:
        raise CheckpointIntegrityError("Missing canonical 'tok_emb.weight' in state_dict.")
    return tensors, tied_weights


def save_checkpoint_generation(
    model: ThothGPTModern,
    checkpoint_root: Path | str,
    *,
    step: int,
    data_seed: int,
    extra_metadata: dict[str, Any] | None = None,
) -> CheckpointSaveReceipt:
    """Atomically stage and commit a full checkpoint generation under checkpoint_root."""
    root = Path(checkpoint_root)
    staging_parent = root / "staging"
    generations_parent = root / "generations"
    staging_parent.mkdir(parents=True, exist_ok=True)
    generations_parent.mkdir(parents=True, exist_ok=True)

    gen_nonce = uuid.uuid4().hex[:12]
    generation_id = f"gen_{step:08d}_{gen_nonce}"
    stage_dir = staging_parent / f".tmp_{generation_id}_{os.getpid()}"
    final_gen_dir = generations_parent / generation_id

    if stage_dir.exists():
        shutil.rmtree(stage_dir)
    stage_dir.mkdir(parents=True, exist_ok=False)

    # 1. Stage deduplicated safetensors weights
    tensors, tied_weights = _deduplicated_state_dict(model)
    weights_path = stage_dir / WEIGHTS_FILENAME
    safetensors_save_file(tensors, str(weights_path))
    _fsync_file(weights_path)
    weights_sha256 = _sha256_file(weights_path)

    # 2. Stage safe JSON metadata (zero pickle)
    audit = model.parameter_audit()
    meta_obj: dict[str, Any] = {
        "schema": "thoth_m2a_checkpoint_meta_v1",
        "generation_id": generation_id,
        "package_version": __version__,
        "contract_version": __contract_version__,
        "step": int(step),
        "seed": int(model.config.seed),
        "data_seed": int(data_seed),
        "model_config": model.config.to_dict(),
        "parameter_audit": audit.to_dict(),
        "tied_weights": tied_weights,
        "tensor_keys": sorted(tensors.keys()),
        "weights_filename": WEIGHTS_FILENAME,
        "weights_sha256": weights_sha256,
        "created_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }
    if extra_metadata:
        meta_obj["extra"] = extra_metadata

    meta_bytes = _canonical_json_bytes(meta_obj)
    meta_path = stage_dir / META_FILENAME
    _write_bytes_fsync(meta_path, meta_bytes)
    meta_sha256 = _sha256_bytes(meta_bytes)

    # 3. Stage generation manifest binding both weights and metadata
    manifest_obj: dict[str, Any] = {
        "schema": "thoth_m2a_generation_manifest_v1",
        "generation_id": generation_id,
        "files": {
            WEIGHTS_FILENAME: {
                "size_bytes": weights_path.stat().st_size,
                "sha256": weights_sha256,
            },
            META_FILENAME: {
                "size_bytes": len(meta_bytes),
                "sha256": meta_sha256,
            },
        },
    }
    manifest_bytes = _canonical_json_bytes(manifest_obj)
    manifest_path = stage_dir / MANIFEST_FILENAME
    _write_bytes_fsync(manifest_path, manifest_bytes)
    manifest_sha256 = _sha256_bytes(manifest_bytes)
    _fsync_dir(stage_dir)

    # 4. Publish immutable generation directory
    os.replace(stage_dir, final_gen_dir)
    _fsync_dir(generations_parent)

    # 5. Atomically swap LATEST_COMMIT.json pointer
    commit_obj: dict[str, Any] = {
        "schema": "thoth_m2a_latest_commit_v1",
        "active_generation_id": generation_id,
        "generation_relpath": f"generations/{generation_id}",
        "manifest_filename": MANIFEST_FILENAME,
        "manifest_sha256": manifest_sha256,
        "weights_sha256": weights_sha256,
        "meta_sha256": meta_sha256,
        "step": int(step),
    }
    commit_bytes = _canonical_json_bytes(commit_obj)
    commit_tmp = root / f".{LATEST_COMMIT_FILENAME}.tmp.{os.getpid()}.{gen_nonce}"
    commit_final = root / LATEST_COMMIT_FILENAME
    _write_bytes_fsync(commit_tmp, commit_bytes)
    os.replace(commit_tmp, commit_final)
    _fsync_dir(root)

    return CheckpointSaveReceipt(
        generation_id=generation_id,
        generation_dir=final_gen_dir,
        commit_path=commit_final,
        weights_sha256=weights_sha256,
        meta_sha256=meta_sha256,
        manifest_sha256=manifest_sha256,
        step=int(step),
    )


def load_latest_checkpoint(
    checkpoint_root: Path | str,
    *,
    device: str | torch.device = "cpu",
) -> tuple[ThothGPTModern, dict[str, Any]]:
    """Verify full SHA-256 chain and load the latest committed checkpoint generation."""
    root = Path(checkpoint_root)
    commit_path = root / LATEST_COMMIT_FILENAME
    if not commit_path.is_file():
        raise CheckpointIntegrityError(
            f"Missing atomic commit pointer: {commit_path}."
        )

    try:
        commit_obj = json.loads(commit_path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise CheckpointIntegrityError(
            f"Corrupted commit pointer JSON '{commit_path}': {exc}"
        ) from exc

    gen_rel = commit_obj.get("generation_relpath")
    exp_manifest_sha = commit_obj.get("manifest_sha256")
    exp_gen_id = commit_obj.get("active_generation_id")
    if not isinstance(gen_rel, str) or not isinstance(exp_manifest_sha, str):
        raise CheckpointIntegrityError("Malformed LATEST_COMMIT.json schema.")

    gen_dir = (root / gen_rel).resolve()
    try:
        gen_dir.relative_to(root.resolve())
    except ValueError as exc:
        raise CheckpointIntegrityError("Commit pointer escapes checkpoint_root.") from exc
    if not gen_dir.is_dir():
        raise CheckpointIntegrityError(f"Committed generation directory missing: {gen_dir}.")

    manifest_path = gen_dir / MANIFEST_FILENAME
    if not manifest_path.is_file():
        raise CheckpointIntegrityError(f"Missing generation manifest: {manifest_path}.")
    actual_manifest_sha = _sha256_file(manifest_path)
    if actual_manifest_sha != exp_manifest_sha:
        raise CheckpointIntegrityError(
            f"Manifest SHA-256 mismatch: expected {exp_manifest_sha}, got {actual_manifest_sha}."
        )

    try:
        manifest_obj = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise CheckpointIntegrityError(f"Corrupted manifest JSON: {exc}") from exc

    if manifest_obj.get("generation_id") != exp_gen_id:
        raise CheckpointIntegrityError("Generation ID mismatch between commit pointer and manifest.")

    files_entry = manifest_obj.get("files", {})
    for fname in (WEIGHTS_FILENAME, META_FILENAME):
        if fname not in files_entry:
            raise CheckpointIntegrityError(f"Manifest missing entry '{fname}'.")
        fpath = gen_dir / fname
        if not fpath.is_file():
            raise CheckpointIntegrityError(f"Missing generation file: {fpath}.")
        exp_sha = files_entry[fname]["sha256"]
        exp_sz = files_entry[fname]["size_bytes"]
        actual_sz = fpath.stat().st_size
        actual_sha = _sha256_file(fpath)
        if actual_sz != exp_sz or actual_sha != exp_sha:
            raise CheckpointIntegrityError(
                f"Integrity failure on '{fname}': expected ({exp_sz} B, {exp_sha}), "
                f"got ({actual_sz} B, {actual_sha})."
            )

    meta_obj = json.loads((gen_dir / META_FILENAME).read_text(encoding="utf-8"))
    if meta_obj.get("weights_sha256") != files_entry[WEIGHTS_FILENAME]["sha256"]:
        raise CheckpointIntegrityError("Metadata weights_sha256 disagrees with manifest.")

    config = ThothModelConfig.from_dict(meta_obj["model_config"])
    model = ThothGPTModern(config)

    loaded_tensors = safetensors_load_file(str(gen_dir / WEIGHTS_FILENAME), device="cpu")
    expected_keys = sorted(meta_obj["tensor_keys"])
    if sorted(loaded_tensors.keys()) != expected_keys:
        raise CheckpointIntegrityError(
            f"Tensor key mismatch: expected {expected_keys}, got {sorted(loaded_tensors.keys())}."
        )

    for key, t in loaded_tensors.items():
        if not torch.isfinite(t).all():
            raise CheckpointIntegrityError(f"Loaded tensor '{key}' contains NaN/Inf.")

    # Reconstruct full state_dict re-binding tied aliases
    full_sd = dict(loaded_tensors)
    tied_map: dict[str, str] = meta_obj.get("tied_weights", {})
    for alias_key, src_key in tied_map.items():
        if src_key not in full_sd:
            raise CheckpointIntegrityError(
                f"Tied weight source '{src_key}' missing for alias '{alias_key}'."
            )
        full_sd[alias_key] = full_sd[src_key]

    incompatible = model.load_state_dict(full_sd, strict=True)
    if incompatible.missing_keys or incompatible.unexpected_keys:
        raise CheckpointIntegrityError(f"Incompatible keys on restore: {incompatible}")

    # Enforce mandatory tie_embeddings storage sharing after load
    model.lm_head.weight = model.tok_emb.weight
    if model.lm_head.weight.data_ptr() != model.tok_emb.weight.data_ptr():
        raise CheckpointIntegrityError("Failed to restore tied embeddings storage sharing.")

    model.to(device)
    return model, meta_obj
