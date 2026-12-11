"""Canonical Proposition Key (`propkey-v1`) and Conflict ID Facade (M2-B Phase B1 / M2B-B01).

Private & Proprietary (D-019).
Strictly delegates to immutable M1.2 `thoth_memory.thoth_norm_v1` without duplicating
normalization, structured object `K` construction (`v=1`, `domain_type`, case-preserving
`subject_id`, mandatory `canonical_text` for `FREE_TEXT`), or RFC 8785 JCS hashing.
"""

from __future__ import annotations

from typing import Iterable

from thoth_memory.thoth_norm_v1 import (
    compute_canonical_conflict_id,
    compute_propkey_v1,
    normalize_free_text,
    normalize_identifier_lower,
    normalize_qualifiers,
    normalize_str_nfc,
    normalize_subject_id,
)

__all__ = [
    "compute_propkey_v1",
    "compute_canonical_conflict_id",
    "normalize_subject_id",
    "normalize_identifier_lower",
    "normalize_free_text",
    "normalize_qualifiers",
    "normalize_str_nfc",
    "make_propkey_v1",
]


def make_propkey_v1(
    *,
    domain_type: str,
    subject_id: str,
    predicate_id: str,
    domain: str,
    qualifiers: dict[str, str] | Iterable[tuple[str, str]],
    canonical_text: str | None = None,
) -> str:
    """Keyword-explicit wrapper delegating directly to M1.2 `compute_propkey_v1`."""
    return compute_propkey_v1(
        domain_type=domain_type,
        subject_id=subject_id,
        predicate_id=predicate_id,
        domain=domain,
        qualifiers=qualifiers,
        canonical_text=canonical_text,
    )
