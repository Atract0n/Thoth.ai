"""Etapa B: Random init audit, seed divergence, INV-01/INV-02 static import audit, and inference (EXP-N1)."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest
import torch

from thoth_neural.config import a_nano_byte_config
from thoth_neural.inference import generate_tokens
from thoth_neural.model import ThothGPTModern
from train import run_exp_n1

pytestmark = pytest.mark.m2a_init

FORBIDDEN_IMPORTS: frozenset[str] = frozenset(
    {
        # INV-01: External pretrained weight loaders and AI APIs
        "transformers",
        "diffusers",
        "accelerate",
        "huggingface_hub",
        "timm",
        "tiktoken",
        "sentencepiece",
        "openai",
        "anthropic",
        "google",
        "cohere",
        "mistralai",
        # INV-02: Zero coupling from neural core to cognitive/memory/SQLite
        "thoth_memory",
        "thoth_cognitive",
        "thoth_adapter",
        "sqlite3",
        # Security: Zero pickle usage in M2-A neural/training modules
        "pickle",
        "_pickle",
        "cloudpickle",
        "dill",
    }
)


@pytest.mark.parametrize("variant", ["A-Nano-Subword", "A-Nano-Byte"])
def test_exp_n1_random_init_l0_and_seed_divergence(variant: str) -> None:
    report = run_exp_n1(variant=variant, device="cpu", seed_primary=42, seed_alt=1337)
    assert report["passed"] is True, f"EXP-N1 failed for {variant}: {report['checks']}"
    assert report["checks"]["param_counts_exact"] is True
    assert report["checks"]["rmsnorm_exact_ones"] is True
    assert report["checks"]["emb_std_in_range"] is True
    assert report["checks"]["resid_std_in_range"] is True
    assert report["checks"]["same_seed_l2_zero"] is True
    assert report["checks"]["diff_seed_l2_gt_1"] is True
    assert report["checks"]["l0_within_0_50_of_ln_v"] is True
    assert report["checks"]["logits_non_degenerate"] is True
    assert report["checks"]["zero_nan_inf"] is True


def test_inv01_and_inv02_static_ast_import_audit() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    target_dirs = [
        repo_root / "02_NEURAL_MODEL" / "src" / "thoth_neural",
        repo_root / "06_TRAINING" / "scripts",
    ]
    py_files = [p for d in target_dirs if d.is_dir() for p in sorted(d.rglob("*.py"))]
    assert len(py_files) >= 10, f"Expected >= 10 M2-A python modules, found {len(py_files)}"

    violations: list[str] = []
    for path in py_files:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    if top in FORBIDDEN_IMPORTS:
                        violations.append(f"{path.name}: import {alias.name}")
            elif isinstance(node, ast.ImportFrom) and node.module:
                top = node.module.split(".")[0]
                if top in FORBIDDEN_IMPORTS:
                    violations.append(f"{path.name}: from {node.module} import ...")

    assert violations == [], f"Forbidden imports detected (INV-01/INV-02/pickle): {violations}"


def test_pure_statistical_inference_greedy_and_seeded_sampling() -> None:
    model = ThothGPTModern(a_nano_byte_config(seed=42))
    prompt = torch.tensor([[1, 72, 105, 37]], dtype=torch.int64)

    out_g1 = generate_tokens(model, prompt, max_new_tokens=6, temperature=0.0, sdpa_backend="math")
    out_g2 = generate_tokens(model, prompt, max_new_tokens=6, temperature=0.0, sdpa_backend="math")
    assert out_g1.shape == (1, 10)
    assert torch.equal(out_g1, out_g2)
    assert torch.equal(out_g1[:, :4], prompt)

    out_s1 = generate_tokens(
        model, prompt, max_new_tokens=6, temperature=0.8, top_k=16, seed=99, sdpa_backend="math"
    )
    out_s2 = generate_tokens(
        model, prompt, max_new_tokens=6, temperature=0.8, top_k=16, seed=99, sdpa_backend="math"
    )
    assert out_s1.shape == (1, 10)
    assert torch.equal(out_s1, out_s2)
    assert int(out_s1.min().item()) >= 0
    assert int(out_s1.max().item()) < 260
