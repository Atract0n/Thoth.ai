"""Regression test suite for M2-A 0.7.0.dev5 corrective patch (findings F-01 through F-08)."""

from __future__ import annotations

import ast
import hashlib
import json
import zipfile
from pathlib import Path
from typing import Any

import pytest

from metrics import StepThroughputCounters
from profile_t4 import (
    evaluate_exp_n7_t4_gate,
    is_nvidia_t4_device_name,
    validate_t4_sm75_requirement,
)
from train import evaluate_exp_n6a_records

pytestmark = pytest.mark.m2a_dev5_regression

REPO_ROOT = Path(__file__).resolve().parents[2]
NOTEBOOK_PATH = REPO_ROOT / "06_TRAINING" / "notebooks" / "THOTH_M2A_COLAB_T4_v0.1.ipynb"
README_PATH = REPO_ROOT / "README.md"


def _load_notebook_code_cells() -> list[str]:
    nb = json.loads(NOTEBOOK_PATH.read_text(encoding="utf-8"))
    return ["".join(c["source"]) for c in nb["cells"] if c.get("cell_type") == "code"]


def _extract_notebook_function(func_name: str) -> Any:
    """Compile only imports, uppercase/private constants, and def blocks from the matching cell."""
    for src in _load_notebook_code_cells():
        tree = ast.parse(src)
        if any(
            isinstance(node, ast.FunctionDef) and node.name == func_name
            for node in tree.body
        ):
            safe_body: list[ast.stmt] = []
            for node in tree.body:
                if isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef)):
                    safe_body.append(node)
                elif isinstance(node, ast.Assign):
                    if all(
                        isinstance(t, ast.Name) and (t.id.isupper() or t.id.startswith("_"))
                        for t in node.targets
                    ):
                        safe_body.append(node)
                elif isinstance(node, ast.AnnAssign):
                    if isinstance(node.target, ast.Name) and (
                        node.target.id.isupper() or node.target.id.startswith("_")
                    ):
                        safe_body.append(node)
            mod = ast.Module(body=safe_body, type_ignores=[])
            ast.fix_missing_locations(mod)
            ns: dict[str, Any] = {}
            exec(compile(mod, str(NOTEBOOK_PATH), "exec"), ns)
            return ns[func_name]
    raise AssertionError(f"Function '{func_name}' not found in {NOTEBOOK_PATH.name}")


# ---------------------------------------------------------------------------
# F-01: Absolute divergence check in EXP-N6a (rejects BOTH +0.51 and -0.51)
# ---------------------------------------------------------------------------


def _make_n6a_records(
    *,
    num_steps: int = 200,
    inject_step: int | None = None,
    inject_signed_delta: float = 0.0,
) -> tuple[list[dict[str, Any]], StepThroughputCounters]:
    records: list[dict[str, Any]] = []
    counters = StepThroughputCounters()
    for step in range(num_steps):
        loss32 = 5.0 - 0.01 * step  # drops from 5.0 to 3.01 (drop ~ 1.90 >= 0.10)
        delta = inject_signed_delta if step == inject_step else 0.002
        loss16 = loss32 + delta
        records.append(
            {
                "step": step,
                "loss_fp32": loss32,
                "loss_fp16": loss16,
                "signed_loss_diff": loss16 - loss32,
                "abs_loss_diff": abs(loss16 - loss32),
                "grad_scale_after": 65536.0,
            }
        )
        counters.record_step(tokens_in_step=1024, optimizer_updated=True, step_wall_seconds=0.01)
    return records, counters


def test_f01_exp_n6a_rejects_both_positive_and_negative_post_warmup_divergence() -> None:
    # Baseline clean run passes
    recs_ok, cnt_ok = _make_n6a_records()
    m_ok, c_ok, p_ok = evaluate_exp_n6a_records(
        recs_ok,
        warmup_steps=20,
        counters_fp16=cnt_ok,
        batch_parity_ok=True,
        zero_nan_inf_weights=True,
        zero_nan_inf_loss=True,
        zero_nan_inf_valid_grad=True,
    )
    assert p_ok is True
    assert c_ok["post_warmup_max_abs_diff_le_0_50"] is True
    assert m_ok["post_warmup_max_abs_diff"] == pytest.approx(0.002)

    # Positive divergence > 0.50 at step=50 (>= warmup=20) MUST fail
    recs_pos, cnt_pos = _make_n6a_records(inject_step=50, inject_signed_delta=+0.51)
    m_pos, c_pos, p_pos = evaluate_exp_n6a_records(
        recs_pos,
        warmup_steps=20,
        counters_fp16=cnt_pos,
        batch_parity_ok=True,
        zero_nan_inf_weights=True,
        zero_nan_inf_loss=True,
        zero_nan_inf_valid_grad=True,
    )
    assert m_pos["post_warmup_max_abs_diff"] == pytest.approx(0.51)
    assert c_pos["post_warmup_max_abs_diff_le_0_50"] is False
    assert p_pos is False

    # Negative divergence < -0.50 at step=50 (>= warmup=20) MUST ALSO fail equally!
    recs_neg, cnt_neg = _make_n6a_records(inject_step=50, inject_signed_delta=-0.51)
    m_neg, c_neg, p_neg = evaluate_exp_n6a_records(
        recs_neg,
        warmup_steps=20,
        counters_fp16=cnt_neg,
        batch_parity_ok=True,
        zero_nan_inf_weights=True,
        zero_nan_inf_loss=True,
        zero_nan_inf_valid_grad=True,
    )
    assert m_neg["post_warmup_max_abs_diff"] == pytest.approx(0.51)
    assert c_neg["post_warmup_max_abs_diff_le_0_50"] is False
    assert p_neg is False

    # Boundary exactly -0.50 at step=20 (inclusive of warmup_steps) passes
    recs_edge, cnt_edge = _make_n6a_records(inject_step=20, inject_signed_delta=-0.50)
    m_edge, c_edge, p_edge = evaluate_exp_n6a_records(
        recs_edge,
        warmup_steps=20,
        counters_fp16=cnt_edge,
        batch_parity_ok=True,
        zero_nan_inf_weights=True,
        zero_nan_inf_loss=True,
        zero_nan_inf_valid_grad=True,
    )
    assert m_edge["post_warmup_max_abs_diff"] == pytest.approx(0.50)
    assert c_edge["post_warmup_max_abs_diff_le_0_50"] is True
    assert p_edge is True


# ---------------------------------------------------------------------------
# F-02: Fail-closed EXP-N7 T4 gate (both backends + FP32/FP16 parity required)
# ---------------------------------------------------------------------------


def _make_passing_n7_inputs() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    sdpa_parity = {
        "fp32": {
            "math_available": True,
            "efficient_available": True,
            "max_abs_logits_diff": 5e-5,
            "max_abs_loss_diff": 2e-6,
            "within_tolerance": True,
        },
        "fp16_amp": {
            "math_available": True,
            "efficient_available": True,
            "max_abs_logits_diff": 1e-2,
            "max_abs_loss_diff": 1e-3,
            "within_tolerance": True,
        },
    }
    backends = {
        "efficient": {"available": True, "passed": True, "unavailable_reason": None},
        "math": {"available": True, "passed": True, "unavailable_reason": None},
    }
    fp32_ref = {"passed": True}
    return sdpa_parity, backends, fp32_ref


def test_f02_exp_n7_t4_gate_blocks_unavailable_backend_and_parity_failures() -> None:
    # 1. All checks green -> PASSED
    sp, bk, ref = _make_passing_n7_inputs()
    g_ok = evaluate_exp_n7_t4_gate(sp, bk, ref)
    assert g_ok["status"] == "PASSED"
    assert g_ok["overall_passed"] is True
    assert g_ok["passed"] is True
    assert g_ok["blocking_reason"] is None

    # 2. EFFICIENT_ATTENTION unavailable -> BLOCKED_BACKEND_UNAVAILABLE + passed=False
    sp, bk, ref = _make_passing_n7_inputs()
    bk["efficient"] = {
        "available": False,
        "passed": False,
        "unavailable_reason": "No available kernel for sm_75",
    }
    g_no_eff = evaluate_exp_n7_t4_gate(sp, bk, ref)
    assert g_no_eff["status"] == "BLOCKED_BACKEND_UNAVAILABLE"
    assert g_no_eff["overall_passed"] is False
    assert g_no_eff["passed"] is False
    assert "EFFICIENT_ATTENTION" in g_no_eff["blocking_reason"]

    # 3. MATH unavailable -> BLOCKED_BACKEND_UNAVAILABLE + passed=False
    sp, bk, ref = _make_passing_n7_inputs()
    bk["math"] = {"available": False, "passed": False, "unavailable_reason": "MATH error"}
    g_no_math = evaluate_exp_n7_t4_gate(sp, bk, ref)
    assert g_no_math["status"] == "BLOCKED_BACKEND_UNAVAILABLE"
    assert g_no_math["passed"] is False

    # 4. FP32 parity logits > 1e-4 -> FAILED + passed=False
    sp, bk, ref = _make_passing_n7_inputs()
    sp["fp32"]["max_abs_logits_diff"] = 2e-4
    sp["fp32"]["within_tolerance"] = False
    g_fp32_l = evaluate_exp_n7_t4_gate(sp, bk, ref)
    assert g_fp32_l["status"] == "FAILED"
    assert g_fp32_l["passed"] is False
    assert g_fp32_l["gate_checks"]["fp32_sdpa_parity_passed"] is False

    # 5. FP32 parity loss > 1e-5 (even if within_tolerance flag mistakenly True) -> FAILED
    sp, bk, ref = _make_passing_n7_inputs()
    sp["fp32"]["max_abs_loss_diff"] = 2e-5
    g_fp32_loss = evaluate_exp_n7_t4_gate(sp, bk, ref)
    assert g_fp32_loss["passed"] is False

    # 6. FP16 parity logits > 2e-2 -> FAILED
    sp, bk, ref = _make_passing_n7_inputs()
    sp["fp16_amp"]["max_abs_logits_diff"] = 3e-2
    sp["fp16_amp"]["within_tolerance"] = False
    g_fp16_l = evaluate_exp_n7_t4_gate(sp, bk, ref)
    assert g_fp16_l["passed"] is False

    # 7. FP16 parity loss > 5e-3 -> FAILED
    sp, bk, ref = _make_passing_n7_inputs()
    sp["fp16_amp"]["max_abs_loss_diff"] = 6e-3
    g_fp16_loss = evaluate_exp_n7_t4_gate(sp, bk, ref)
    assert g_fp16_loss["passed"] is False


# ---------------------------------------------------------------------------
# F-03: Notebook EXP-N7 fail-closed halt + aggregated two-variant gate
# ---------------------------------------------------------------------------


def test_f03_notebook_exp_n7_writes_raw_json_then_halts_and_enforces_aggregated_gate(
    tmp_path: Path,
) -> None:
    enforce_fn = _extract_notebook_function("enforce_exp_n7_variant_gate")
    agg_fn = _extract_notebook_function("verify_all_t4_experiments_approved")

    failing_res = {
        "status": "BLOCKED_BACKEND_UNAVAILABLE",
        "blocking_reason": "EFFICIENT_ATTENTION unavailable",
        "passed": False,
    }
    with pytest.raises(RuntimeError, match="EXP-N7 BLOQUEADO"):
        enforce_fn("A-Nano-Subword", failing_res, tmp_path)

    # Raw JSON MUST have been persisted BEFORE raising!
    saved_raw = tmp_path / "exp_n7_t4_a_nano_subword.json"
    assert saved_raw.is_file()
    assert json.loads(saved_raw.read_text(encoding="utf-8"))["status"] == "BLOCKED_BACKEND_UNAVAILABLE"

    # Passing one variant MUST NOT mask failing the other in aggregated gate
    ok_both = {"A-Nano-Subword": {"passed": True}, "A-Nano-Byte": {"passed": True}}
    mixed = {"A-Nano-Subword": {"passed": True}, "A-Nano-Byte": {"passed": False, "status": "FAILED"}}
    with pytest.raises(RuntimeError, match="EXP-N7:A-Nano-Byte=FAILED"):
        agg_fn(exp_n1_map=ok_both, exp_n2_map=ok_both, exp_n6a_map=ok_both, exp_n7_map=mixed)

    # Missing variant MUST fail
    missing_byte = {"A-Nano-Subword": {"passed": True}}
    with pytest.raises(RuntimeError, match="EXP-N6a:A-Nano-Byte=NOT_EXECUTED"):
        agg_fn(exp_n1_map=ok_both, exp_n2_map=ok_both, exp_n6a_map=missing_byte, exp_n7_map=ok_both)

    # All 8/8 green -> succeeds
    summary = agg_fn(exp_n1_map=ok_both, exp_n2_map=ok_both, exp_n6a_map=ok_both, exp_n7_map=ok_both)
    assert len(summary) == 8 and all(summary.values())


# ---------------------------------------------------------------------------
# F-04: Explicit Google Drive write opt-in (default False)
# ---------------------------------------------------------------------------


def test_f04_notebook_drive_write_disabled_by_default_and_requires_dual_confirmation() -> None:
    cell1 = _load_notebook_code_cells()[0]
    assert "ALLOW_DRIVE_WRITE: bool = False" in cell1
    assert 'DRIVE_WRITE_CONFIRMATION_TOKEN: str = ""' in cell1

    should_write = _extract_notebook_function("should_write_to_drive")
    assert should_write(drive_mounted=True, allow_drive_write=False, confirmation_token="") is False
    assert (
        should_write(
            drive_mounted=True,
            allow_drive_write=False,
            confirmation_token="AUTORIZO_GRAVACAO_STAGING_DRIVE_M2A_DEV6",
        )
        is False
    )
    assert should_write(drive_mounted=True, allow_drive_write=True, confirmation_token="") is False
    assert (
        should_write(drive_mounted=True, allow_drive_write=True, confirmation_token="WRONG")
        is False
    )
    assert (
        should_write(
            drive_mounted=False,
            allow_drive_write=True,
            confirmation_token="AUTORIZO_GRAVACAO_STAGING_DRIVE_M2A_DEV6",
        )
        is False
    )
    assert (
        should_write(
            drive_mounted=True,
            allow_drive_write=True,
            confirmation_token="AUTORIZO_GRAVACAO_STAGING_DRIVE_M2A_DEV6",
        )
        is True
    )


# ---------------------------------------------------------------------------
# F-05: Hardened external SHA-256 verification of manifest, ZIP, and members
# ---------------------------------------------------------------------------


def _build_synthetic_pack(pack_dir: Path, members: dict[str, bytes]) -> tuple[str, str]:
    zip_path = pack_dir / "thoth_ai_m2a_v0.7.0.dev6.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in sorted(members.items()):
            zf.writestr(name, data)
    zip_bytes = zip_path.read_bytes()
    zip_sha = hashlib.sha256(zip_bytes).hexdigest().upper()

    lines = [
        "# Test Manifest",
        "## 1. Artefatos",
        "| Artefato | Tamanho | SHA-256 |",
        "| :--- | ---: | :--- |",
        f"| `thoth_ai_m2a_v0.7.0.dev6.zip` | `{len(zip_bytes)}` | `{zip_sha}` |",
        "## 2. Membros Internos",
        "| Caminho | Tamanho | SHA-256 |",
        "| :--- | ---: | :--- |",
    ]
    for name, data in sorted(members.items()):
        lines.append(f"| `{name}` | `{len(data)}` | `{hashlib.sha256(data).hexdigest().upper()}` |")
    manifest_bytes = ("\n".join(lines) + "\n").encode("utf-8")
    manifest_path = pack_dir / "M2A_SHA256_MANIFEST.md"
    manifest_path.write_bytes(manifest_bytes)
    manifest_sha = hashlib.sha256(manifest_bytes).hexdigest().upper()
    return manifest_sha, zip_sha


def test_f05_notebook_strict_sha256_rejects_empty_tampered_missing_and_extra_files(
    tmp_path: Path,
) -> None:
    verify_fn = _extract_notebook_function("verify_m2a_package_strict")
    pack_dir = tmp_path / "pack"
    pack_dir.mkdir()
    extract_dir = tmp_path / "extract"

    m_sha, z_sha = _build_synthetic_pack(pack_dir, {"a.txt": b"hello", "dir/b.txt": b"world"})

    # 1. Empty external hashes rejected fail-closed
    with pytest.raises(ValueError, match="EXPECTED_MANIFEST_SHA256"):
        verify_fn(pack_dir=pack_dir, extract_dir=extract_dir, expected_manifest_sha256="", expected_zip_sha256=z_sha)
    with pytest.raises(ValueError, match="EXPECTED_ZIP_SHA256"):
        verify_fn(pack_dir=pack_dir, extract_dir=extract_dir, expected_manifest_sha256=m_sha, expected_zip_sha256="")

    # 2. Valid external roots succeed
    ok = verify_fn(pack_dir=pack_dir, extract_dir=extract_dir, expected_manifest_sha256=m_sha, expected_zip_sha256=z_sha)
    assert ok["verified_internal_members"] == 2
    assert (extract_dir / "dir" / "b.txt").read_bytes() == b"world"

    # 3. Wrong external manifest SHA rejected BEFORE trusting manifest
    bad_sha = "0" * 64
    with pytest.raises(ValueError, match="SHA-256 do manifesto divergente"):
        verify_fn(pack_dir=pack_dir, extract_dir=extract_dir, expected_manifest_sha256=bad_sha, expected_zip_sha256=z_sha)

    # 4. Extra unauthorized file injected into ZIP (even if caller updated ZIP hash) rejected!
    extra_dir = tmp_path / "pack_extra"
    extra_dir.mkdir()
    m_sha_e, _ = _build_synthetic_pack(extra_dir, {"a.txt": b"hello"})
    z_extra = extra_dir / "thoth_ai_m2a_v0.7.0.dev6.zip"
    with zipfile.ZipFile(z_extra, "a") as zf:
        zf.writestr("evil_extra.py", b"print('sneaky')")
    # Update manifest §1 zip hash so only §2 catches the extra member
    new_z_bytes = z_extra.read_bytes()
    new_z_sha = hashlib.sha256(new_z_bytes).hexdigest().upper()
    m_path = extra_dir / "M2A_SHA256_MANIFEST.md"
    m_lines = m_path.read_text(encoding="utf-8").splitlines()
    m_lines[4] = f"| `thoth_ai_m2a_v0.7.0.dev6.zip` | `{len(new_z_bytes)}` | `{new_z_sha}` |"
    m_path.write_bytes(("\n".join(m_lines) + "\n").encode("utf-8"))
    new_m_sha = hashlib.sha256(m_path.read_bytes()).hexdigest().upper()
    with pytest.raises(ValueError, match="extras_nao_autorizados"):
        verify_fn(pack_dir=extra_dir, extract_dir=extract_dir, expected_manifest_sha256=new_m_sha, expected_zip_sha256=new_z_sha)

    # 5. Missing file from ZIP rejected!
    miss_dir = tmp_path / "pack_miss"
    miss_dir.mkdir()
    _build_synthetic_pack(miss_dir, {"a.txt": b"hello", "b.txt": b"world"})
    z_miss = miss_dir / "thoth_ai_m2a_v0.7.0.dev6.zip"
    with zipfile.ZipFile(z_miss, "w") as zf:
        zf.writestr("a.txt", b"hello")
    mz_bytes = z_miss.read_bytes()
    mz_sha = hashlib.sha256(mz_bytes).hexdigest().upper()
    mm_path = miss_dir / "M2A_SHA256_MANIFEST.md"
    mm_lines = mm_path.read_text(encoding="utf-8").splitlines()
    mm_lines[4] = f"| `thoth_ai_m2a_v0.7.0.dev6.zip` | `{len(mz_bytes)}` | `{mz_sha}` |"
    mm_path.write_bytes(("\n".join(mm_lines) + "\n").encode("utf-8"))
    mm_sha = hashlib.sha256(mm_path.read_bytes()).hexdigest().upper()
    with pytest.raises(ValueError, match="ausentes"):
        verify_fn(pack_dir=miss_dir, extract_dir=extract_dir, expected_manifest_sha256=mm_sha, expected_zip_sha256=mz_sha)


# ---------------------------------------------------------------------------
# F-06: README.md accurately documents M1.2 + M2-A 0.7.0.dev5 (no stale text)
# ---------------------------------------------------------------------------


def test_f06_readme_reflects_m2a_dev5_and_pending_t4_accurately() -> None:
    text = README_PATH.read_text(encoding="utf-8")
    assert "0.7.0.dev6" in text
    assert "0.7.0-draft" in text
    assert "A-Nano-Subword" in text and "13.767.552" in text
    assert "A-Nano-Byte" in text and "10.721.664" in text
    assert "[neural]" in text
    assert "THOTH_M2A_COLAB_T4_v0.1.ipynb" in text
    assert "PENDENTE" in text
    # Must NOT still claim M2-A is unimplemented!
    assert "stub reservado para `M2-A` (não implementado)" not in text


# ---------------------------------------------------------------------------
# F-08: Strict NVIDIA T4 + sm_75 hardware validation
# ---------------------------------------------------------------------------


def test_f08_t4_sm75_validation_accepts_only_genuine_nvidia_t4_with_7_5() -> None:
    # 1. Genuine NVIDIA Tesla T4 with sm_75 -> ACCEPTED
    for valid_name in ("Tesla T4", "NVIDIA Tesla T4", "NVIDIA T4"):
        assert is_nvidia_t4_device_name(valid_name) is True
        validate_t4_sm75_requirement(
            {"cuda_available": True, "device_name": valid_name, "device_capability": [7, 5]}
        )

    # 2. Different GPU with sm_75 -> REJECTED!
    for non_t4 in (
        "NVIDIA GeForce RTX 2080 Ti",
        "Quadro RTX 6000",
        "NVIDIA T400",
        "NVIDIA GeForce GTX 1660 Ti",
        "NVIDIA L4",
    ):
        assert is_nvidia_t4_device_name(non_t4) is False
        with pytest.raises(RuntimeError, match="DEVICE_NOT_NVIDIA_T4"):
            validate_t4_sm75_requirement(
                {"cuda_available": True, "device_name": non_t4, "device_capability": [7, 5]}
            )

    # 3. T4 name with divergent compute capability -> REJECTED!
    with pytest.raises(RuntimeError, match="COMPUTE_CAPABILITY_NOT_SM75"):
        validate_t4_sm75_requirement(
            {"cuda_available": True, "device_name": "Tesla T4", "device_capability": [8, 0]}
        )

    # 4. CUDA unavailable -> REJECTED!
    with pytest.raises(RuntimeError, match="CUDA_UNAVAILABLE"):
        validate_t4_sm75_requirement(
            {"cuda_available": False, "device_name": None, "device_capability": None}
        )
