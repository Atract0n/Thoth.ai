"""Strict RFC 8785 (JSON Canonicalization Scheme — JCS) wrapper for THOTH.ai (M1-C).

Private & Proprietary (D-019).

Design invariants:
- Uses `rfc8785` (Apache-2.0, Trail of Bits) for strict RFC 8785 serialization:
  IEEE 754 ECMAScript numbers (-0.0 -> 0), UTF-16 code unit key sorting,
  minimal escaping, rejection of NaN/Infinity and lone UTF-16 surrogates.
- NEVER substitutes `json.dumps(sort_keys=True)`.
- Separates THOTH input normalization (`thoth_norm_v1.py`) from RFC 8785 JCS.
- Provides strict raw JSON parsing (`loads_strict_json`) that rejects duplicate
  object keys at any depth, NaN/Infinity/-Infinity literals, and invalid UTF-8.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

import rfc8785

from thoth_runtime.errors import ThothError, ThothErrorCode


def _reject_duplicate_keys_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for key, value in pairs:
        if key in obj:
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "DUPLICATE_JSON_KEY",
                f"Duplicate object key detected in JSON payload: {key!r}",
                {"key": key},
            )
        obj[key] = value
    return obj


def _reject_non_finite_constant(token: str) -> Any:
    raise ThothError(
        ThothErrorCode.SCHEMA_400,
        "NON_FINITE_JSON_NUMBER",
        f"Non-finite JSON constant is forbidden by RFC 8785 / I-JSON: {token!r}",
        {"token": token},
    )


def _check_unicode_and_types(value: Any) -> None:
    """Recursively reject lone surrogates and non-JSON types before JCS."""
    if isinstance(value, str):
        try:
            value.encode("utf-8", errors="strict")
        except UnicodeEncodeError as exc:
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_UNICODE_SURROGATE",
                "String contains invalid UTF-8 / lone UTF-16 surrogate codepoint.",
            ) from exc
    elif isinstance(value, dict):
        for k, v in value.items():
            if not isinstance(k, str):
                raise ThothError(
                    ThothErrorCode.SCHEMA_400,
                    "NON_STRING_JSON_KEY",
                    f"JSON object keys must be strings, got {type(k).__name__}.",
                )
            _check_unicode_and_types(k)
            _check_unicode_and_types(v)
    elif isinstance(value, list):
        for item in value:
            _check_unicode_and_types(item)
    elif value is None or isinstance(value, (bool, int, float)):
        return
    else:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "UNSUPPORTED_JSON_TYPE",
            f"Unsupported type for RFC 8785 JCS: {type(value).__name__}",
        )


def loads_strict_json(raw: str | bytes) -> Any:
    """Parse raw JSON strictly: valid UTF-8, no duplicate keys, no NaN/Infinity, no lone surrogates."""
    if isinstance(raw, bytes):
        try:
            text = raw.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "INVALID_UTF8_BYTES",
                "Input bytes are not valid UTF-8.",
            ) from exc
    elif isinstance(raw, str):
        text = raw
    else:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "INVALID_JSON_INPUT_TYPE",
            f"Expected str or bytes, got {type(raw).__name__}.",
        )

    try:
        parsed = json.loads(
            text,
            object_pairs_hook=_reject_duplicate_keys_hook,
            parse_constant=_reject_non_finite_constant,
        )
    except ThothError:
        raise
    except json.JSONDecodeError as exc:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "INVALID_JSON_SYNTAX",
            f"Malformed JSON: {exc}",
        ) from exc

    _check_unicode_and_types(parsed)
    return parsed


def canonicalize_jcs(obj: Any) -> bytes:
    """Serialize an already-normalized JSON-compatible Python object per RFC 8785 (JCS) into UTF-8 bytes."""
    _check_unicode_and_types(obj)
    try:
        return rfc8785.dumps(obj)
    except rfc8785.FloatDomainError as exc:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "NON_FINITE_JSON_NUMBER",
            f"RFC 8785 rejected non-finite float: {exc}",
        ) from exc
    except rfc8785.IntegerDomainError as exc:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "INTEGER_OUT_OF_IJSON_RANGE",
            f"RFC 8785 rejected integer outside safe I-JSON range: {exc}",
        ) from exc
    except rfc8785.CanonicalizationError as exc:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "JCS_CANONICALIZATION_ERROR",
            f"RFC 8785 canonicalization failed: {exc}",
        ) from exc


def canonicalize_raw_json(raw: str | bytes) -> bytes:
    """Strictly parse raw JSON (rejecting duplicate keys / NaN / bad Unicode) and canonicalize via RFC 8785."""
    return canonicalize_jcs(loads_strict_json(raw))


def sha256_jcs(obj: Any) -> str:
    """Return lowercase 64-hex SHA-256 of the RFC 8785 JCS UTF-8 bytes of `obj`."""
    return hashlib.sha256(canonicalize_jcs(obj)).hexdigest()
