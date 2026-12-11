"""Etapa B: Forced SDPA backend control and no-silent-fallback tests (B04 / EXP-N7)."""

from __future__ import annotations

import pytest
import torch

from thoth_neural.config import config_for_variant
from thoth_neural.layers import SDPABackendUnavailableError
from thoth_neural.model import ThothGPTModern
from profile_t4 import probe_forced_sdpa_parity

pytestmark = pytest.mark.m2a_sdpa


@pytest.mark.parametrize("variant", ["A-Nano-Subword", "A-Nano-Byte"])
def test_forced_math_backend_succeeds_on_cpu(variant: str) -> None:
    model = ThothGPTModern(config_for_variant(variant, seed=42))
    model.eval()
    x = torch.randint(4, model.config.vocab_size, (2, 16), dtype=torch.int64)
    with torch.no_grad():
        logits, _ = model(x, sdpa_backend="math")
    assert logits.shape == (2, 16, model.config.vocab_size)
    assert logits.dtype == torch.float32
    assert torch.isfinite(logits).all()


def test_forced_efficient_backend_on_cpu_never_silently_falls_back() -> None:
    """On CPU, forcing EFFICIENT_ATTENTION must fail explicitly rather than falling back to MATH."""
    model = ThothGPTModern(config_for_variant("A-Nano-Byte", seed=42))
    model.eval()
    x = torch.randint(4, 260, (2, 16), dtype=torch.int64)
    with pytest.raises(SDPABackendUnavailableError, match="EFFICIENT_ATTENTION"):
        with torch.no_grad():
            _ = model(x, sdpa_backend="efficient")


def test_invalid_sdpa_backend_name_rejected() -> None:
    model = ThothGPTModern(config_for_variant("A-Nano-Byte", seed=42))
    x = torch.randint(4, 260, (1, 8), dtype=torch.int64)
    with pytest.raises(ValueError, match="Invalid sdpa_backend"):
        _ = model(x, sdpa_backend="nonexistent_backend")  # type: ignore[arg-type]


def test_sdpa_parity_probe_reports_unavailability_explicitly_on_cpu() -> None:
    report = probe_forced_sdpa_parity(variant="A-Nano-Byte", device="cpu", seed=42)
    assert report["fp32"]["math_available"] is True
    assert report["fp32"]["efficient_available"] is False
    assert isinstance(report["fp32"]["efficient_unavailable_reason"], str)
    assert "EFFICIENT_ATTENTION" in report["fp32"]["efficient_unavailable_reason"]
    assert report["fp16_amp"] is None
