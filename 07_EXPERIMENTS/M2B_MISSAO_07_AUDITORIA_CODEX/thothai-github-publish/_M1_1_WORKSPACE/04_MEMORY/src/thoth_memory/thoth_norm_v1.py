"""THOTH Input Pre-Normalization (`thoth-norm-v1`), `propkey-v1`, `canonical_conflict_id`,
Strict RFC 3339 UTC Parsing, and Canonical Wire Rationals (M1-C & M1-F).

Private & Proprietary (D-019).
Explicitly separated from RFC 8785 JCS (`rfc8785_jcs.py`).
"""

from __future__ import annotations

import math
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from typing import Any, Iterable, Literal

from thoth_memory.rfc8785_jcs import sha256_jcs
from thoth_runtime.errors import ThothError, ThothErrorCode

# Strict RFC 3339 timestamp with explicit timezone ('Z' or '+HH:MM' / '-HH:MM'), no naive strings.
_RFC3339_STRICT_RE = re.compile(
    r"^(?P<year>\d{4})-(?P<month>\d{2})-(?P<day>\d{2})"
    r"T(?P<hour>\d{2}):(?P<minute>\d{2}):(?P<second>\d{2})"
    r"(?:\.(?P<frac>\d{1,9}))?"
    r"(?P<tz>Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)$"
)

# Canonical wire rational regex:
# - Zero MUST be exactly "0/1"
# - Non-zero: optional '-' followed by non-zero leading digit, '/', positive integer without leading zeros.
_CANONICAL_RATIONAL_RE = re.compile(r"^(?:0/1|-?[1-9]\d*/[1-9]\d*)$")

_WHITESPACE_RUN_RE = re.compile(r"\s+")

VALID_DOMAIN_TYPES = frozenset({"BOOLEAN", "EXCLUSIVE_ENUM", "NUMERIC_INTERVAL", "FREE_TEXT"})
VALID_CONFLICT_TYPES = frozenset(
    {
        "DIRECT_POLARITY",
        "EXCLUSIVE_VALUE_MISMATCH",
        "EXCLUSIVE_DOMAIN_EXHAUSTED",
        "DISJOINT_NUMERIC_INTERVAL",
        "INTERVAL_NEGATION_CONTRADICTION",
    }
)


def _assert_valid_utf8_str(value: str, field_name: str = "string") -> str:
    if not isinstance(value, str):
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "INVALID_STRING_TYPE",
            f"Expected string for {field_name}, got {type(value).__name__}.",
        )
    try:
        value.encode("utf-8", errors="strict")
    except UnicodeEncodeError as exc:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "INVALID_UNICODE_SURROGATE",
            f"Field {field_name} contains invalid Unicode / lone surrogate.",
        ) from exc
    return value


def normalize_str_nfc(value: str, field_name: str = "string") -> str:
    """Apply strict UTF-8 check, Unicode NFC normalization, and edge whitespace stripping."""
    _assert_valid_utf8_str(value, field_name)
    return unicodedata.normalize("NFC", value).strip()


def normalize_identifier_lower(value: str, field_name: str = "identifier") -> str:
    """Normalize domain / predicate_id / qualifier keys: strip + NFC + casefold (non-empty)."""
    norm = normalize_str_nfc(value, field_name).casefold()
    if not norm:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "EMPTY_NORMALIZED_IDENTIFIER",
            f"Field {field_name} is empty after thoth-norm-v1.",
        )
    return norm


def normalize_subject_id(value: str) -> str:
    """Normalize subject_id: strip + NFC while PRESERVING case (per COGNITIVE v0.7 §2.3)."""
    norm = normalize_str_nfc(value, "subject_id")
    if not norm:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "EMPTY_SUBJECT_ID",
            "subject_id cannot be empty after thoth-norm-v1.",
        )
    return norm


def normalize_free_text(value: str) -> str:
    """Normalize FREE_TEXT: NFC + strip + casefold + collapse consecutive whitespace to single ASCII space."""
    norm = normalize_str_nfc(value, "canonical_text").casefold()
    norm = _WHITESPACE_RUN_RE.sub(" ", norm).strip()
    if not norm:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "EMPTY_FREE_TEXT",
            "FREE_TEXT canonical_text cannot be empty after thoth-norm-v1.",
        )
    return norm


def normalize_qualifiers(
    qualifiers: dict[str, str] | Iterable[tuple[str, str]],
) -> dict[str, str]:
    """Normalize qualifiers map and REJECT key collisions after strip + NFC + casefold (ACH-08).

    Raises:
        ThothError(THOTH-ERR-SCHEMA-400, QUALIFIER_KEY_COLLISION_AFTER_NORM)
    """
    items: Iterable[tuple[str, str]]
    if isinstance(qualifiers, dict):
        items = qualifiers.items()
    else:
        items = qualifiers

    normalized: dict[str, str] = {}
    original_key_for_norm: dict[str, str] = {}
    for raw_k, raw_v in items:
        _assert_valid_utf8_str(raw_k, "qualifier_key")
        _assert_valid_utf8_str(raw_v, "qualifier_value")
        k_norm = normalize_str_nfc(raw_k, "qualifier_key").casefold()
        if not k_norm:
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "EMPTY_QUALIFIER_KEY",
                "Qualifier key cannot be empty after normalization.",
            )
        if k_norm in normalized:
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "QUALIFIER_KEY_COLLISION_AFTER_NORM",
                f"Qualifier keys {original_key_for_norm[k_norm]!r} and {raw_k!r} collide as {k_norm!r}.",
                {"normalized_key": k_norm, "first_raw": original_key_for_norm[k_norm], "second_raw": raw_k},
            )
        v_norm = normalize_str_nfc(raw_v, "qualifier_value")
        normalized[k_norm] = v_norm
        original_key_for_norm[k_norm] = raw_k

    # Return deterministically ordered by key
    return dict(sorted(normalized.items(), key=lambda kv: kv[0]))


def parse_strict_utc_rfc3339(ts: str, field_name: str = "timestamp_utc") -> datetime:
    """Parse a strict RFC 3339 timestamp with explicit timezone and convert to UTC.

    Rejects naive timestamps (missing Z or explicit offset) with THOTH-ERR-SCHEMA-400:INVALID_UTC_TIMESTAMP.
    """
    _assert_valid_utf8_str(ts, field_name)
    m = _RFC3339_STRICT_RE.match(ts)
    if not m:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "INVALID_UTC_TIMESTAMP",
            f"Field {field_name} must be strict RFC 3339 with explicit UTC 'Z' or offset: {ts!r}",
            {"field": field_name, "value": ts},
        )
    frac = m.group("frac") or ""
    # Truncate/pad fractional seconds to microseconds (Python datetime precision)
    micro = int((frac + "000000")[:6])
    tz_raw = m.group("tz")
    if tz_raw == "Z":
        tz = timezone.utc
    else:
        sign = 1 if tz_raw[0] == "+" else -1
        off_h = int(tz_raw[1:3])
        off_m = int(tz_raw[4:6])
        tz = timezone(timedelta(minutes=sign * (off_h * 60 + off_m)))
    try:
        dt = datetime(
            int(m.group("year")),
            int(m.group("month")),
            int(m.group("day")),
            int(m.group("hour")),
            int(m.group("minute")),
            int(m.group("second")),
            micro,
            tzinfo=tz,
        )
    except ValueError as exc:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "INVALID_UTC_TIMESTAMP",
            f"Invalid calendar date/time in {field_name}: {ts!r} ({exc})",
            {"field": field_name, "value": ts},
        ) from exc
    return dt.astimezone(timezone.utc)


def format_utc_rfc3339(dt: datetime) -> str:
    """Format a timezone-aware datetime as canonical UTC RFC 3339 with millisecond/microsecond precision."""
    if dt.tzinfo is None:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "INVALID_UTC_TIMESTAMP",
            "Cannot format naive datetime as UTC RFC 3339.",
        )
    utc = dt.astimezone(timezone.utc)
    if utc.microsecond % 1000 == 0:
        ms = utc.microsecond // 1000
        return utc.strftime(f"%Y-%m-%dT%H:%M:%S.{ms:03d}Z")
    return utc.strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def validate_positive_temporal_interval(
    valid_from: str,
    valid_to: str | None,
    min_duration_ms: int = 1,
) -> tuple[datetime, datetime | None]:
    """Validate Scope / query_interval invariant: valid_from < valid_to and duration >= 1 ms (when bounded)."""
    start_dt = parse_strict_utc_rfc3339(valid_from, "valid_from")
    if valid_to is None:
        return start_dt, None
    end_dt = parse_strict_utc_rfc3339(valid_to, "valid_to")
    if start_dt >= end_dt:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "INVALID_TEMPORAL_INTERVAL",
            f"Temporal interval must satisfy valid_from < valid_to (got {valid_from} >= {valid_to}).",
        )
    if (end_dt - start_dt) < timedelta(milliseconds=min_duration_ms):
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "INVALID_TEMPORAL_INTERVAL",
            f"Temporal interval duration must be >= {min_duration_ms} ms.",
        )
    return start_dt, end_dt


def scopes_temporally_overlap(
    start_a: datetime,
    end_a: datetime | None,
    start_b: datetime,
    end_b: datetime | None,
) -> bool:
    """Check non-empty overlap of half-open intervals [start_a, end_a) and [start_b, end_b)."""
    max_start = max(start_a, start_b)
    if end_a is None and end_b is None:
        return True
    if end_a is None:
        return max_start < end_b  # type: ignore[operator]
    if end_b is None:
        return max_start < end_a
    return max_start < min(end_a, end_b)


def serialize_fraction(value: Fraction) -> str:
    """Canonical internal serialization: Fraction(2, 4) -> '1/2', Fraction(0, 5) -> '0/1' (ACH-11)."""
    if not isinstance(value, Fraction):
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "NON_CANONICAL_RATIONAL",
            f"serialize_fraction requires fractions.Fraction, got {type(value).__name__}.",
        )
    if value.numerator == 0:
        return "0/1"
    return f"{value.numerator}/{value.denominator}"


def parse_canonical_rational_wire(raw: Any) -> Fraction | Literal["-inf", "+inf"]:
    """Strictly parse a wire/hash canonical rational string (ACH-11).

    Allowed:
      - "-inf", "+inf"
      - "0/1"
      - "numerator/denominator" with denominator > 0, gcd(|num|, den) == 1, no leading zeros, no '+'.
    Rejected with THOTH-ERR-SCHEMA-400:NON_CANONICAL_RATIONAL:
      - floats, ints, decimals, "2/4", "-0/1", "01/2", "+1/2", "1/0", "1/-2", whitespace.
    """
    if not isinstance(raw, str):
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "NON_CANONICAL_RATIONAL",
            f"Canonical wire rational must be a string, got {type(raw).__name__}.",
        )
    if raw in ("-inf", "+inf"):
        return raw  # type: ignore[return-value]
    if not _CANONICAL_RATIONAL_RE.match(raw):
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "NON_CANONICAL_RATIONAL",
            f"Wire rational is not in canonical reduced numerator/denominator form: {raw!r}",
        )
    num_s, den_s = raw.split("/", 1)
    num = int(num_s)
    den = int(den_s)
    if den <= 0 or math.gcd(abs(num), den) != 1:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "NON_CANONICAL_RATIONAL",
            f"Wire rational is not reduced (gcd != 1) or has non-positive denominator: {raw!r}",
        )
    return Fraction(num, den)


def validate_rational_interval_wire(
    low_exact: Any,
    low_closed: bool,
    high_exact: Any,
    high_closed: bool,
) -> tuple[Fraction | Literal["-inf", "+inf"], bool, Fraction | Literal["-inf", "+inf"], bool]:
    """Validate canonical wire rational interval (including degenerate closed point [c, c])."""
    lo = parse_canonical_rational_wire(low_exact)
    hi = parse_canonical_rational_wire(high_exact)
    if lo == "+inf" or hi == "-inf":
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "EMPTY_NUMERIC_INTERVAL",
            f"Invalid unbounded interval bounds: low={low_exact!r}, high={high_exact!r}.",
        )
    if lo == "-inf" and low_closed:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "INVALID_INFINITE_BOUND_CLOSURE",
            "Lower bound '-inf' MUST have low_closed == false.",
        )
    if hi == "+inf" and high_closed:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "INVALID_INFINITE_BOUND_CLOSURE",
            "Upper bound '+inf' MUST have high_closed == false.",
        )
    if isinstance(lo, Fraction) and isinstance(hi, Fraction):
        if lo > hi or (lo == hi and not (low_closed and high_closed)):
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "EMPTY_NUMERIC_INTERVAL",
                f"Numeric interval is empty: ({low_exact}, {low_closed}, {high_exact}, {high_closed}).",
            )
    return lo, bool(low_closed), hi, bool(high_closed)


def compute_propkey_v1(
    domain_type: str,
    subject_id: str,
    predicate_id: str,
    domain: str,
    qualifiers: dict[str, str] | Iterable[tuple[str, str]],
    canonical_text: str | None = None,
) -> str:
    """Compute canonical `propkey-v1` = 'pk1:' + sha256(RFC8785_JCS_UTF8(K)) (COGNITIVE v0.7 §2.3)."""
    if domain_type not in VALID_DOMAIN_TYPES:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "INVALID_VALUE_DOMAIN_TYPE",
            f"Unsupported value_domain_type: {domain_type!r}",
        )
    subj_n = normalize_subject_id(subject_id)
    pred_n = normalize_identifier_lower(predicate_id, "predicate_id")
    dom_n = normalize_identifier_lower(domain, "domain")
    qual_n = normalize_qualifiers(qualifiers)

    if domain_type == "FREE_TEXT":
        if canonical_text is None:
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "MISSING_CANONICAL_TEXT",
                "FREE_TEXT propkey-v1 requires canonical_text.",
            )
        k_obj: dict[str, Any] = {
            "v": 1,
            "domain_type": "FREE_TEXT",
            "subject_id": subj_n,
            "predicate_id": pred_n,
            "canonical_text": normalize_free_text(canonical_text),
            "domain": dom_n,
            "qualifiers": qual_n,
        }
    else:
        if canonical_text is not None:
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "UNEXPECTED_CANONICAL_TEXT",
                f"canonical_text is only allowed for FREE_TEXT, not {domain_type}.",
            )
        k_obj = {
            "v": 1,
            "domain_type": domain_type,
            "subject_id": subj_n,
            "predicate_id": pred_n,
            "domain": dom_n,
            "qualifiers": qual_n,
        }

    return "pk1:" + sha256_jcs(k_obj)


def compute_canonical_conflict_id(
    proposition_key: str,
    conflict_type: str,
    conflicting_claim_ids: Iterable[str],
    overlap_start_utc: str,
    overlap_end_utc: str,
) -> str:
    """Compute deterministic, permutation-invariant canonical Conflict ID (`cf1:<sha256>`).

    Fulfils ATA_M0 §5 & M1-F requirement for canonicalization of Conflict IDs so
    `open_conflict_ids[]` in `DecisionMaterialTuple` is invariant to input ordering.
    """
    prop_n = normalize_str_nfc(proposition_key, "proposition_key")
    if not prop_n.startswith("pk1:"):
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "INVALID_PROPOSITION_KEY",
            f"proposition_key must start with 'pk1:', got {proposition_key!r}.",
        )
    if conflict_type not in VALID_CONFLICT_TYPES:
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "INVALID_CONFLICT_TYPE",
            f"Unsupported conflict_type: {conflict_type!r}.",
        )
    cids = sorted({normalize_str_nfc(cid, "claim_id") for cid in conflicting_claim_ids})
    if not cids or any(not cid for cid in cids):
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "INVALID_CONFLICTING_CLAIMS",
            "conflicting_claim_ids must contain at least one non-empty claim_id.",
        )
    start_dt, end_dt = validate_positive_temporal_interval(overlap_start_utc, overlap_end_utc)
    assert end_dt is not None
    payload = {
        "v": 1,
        "proposition_key": prop_n,
        "conflict_type": conflict_type,
        "conflicting_claim_ids": cids,
        "overlap_interval": {
            "start_utc": format_utc_rfc3339(start_dt),
            "end_utc": format_utc_rfc3339(end_dt),
        },
    }
    return "cf1:" + sha256_jcs(payload)
