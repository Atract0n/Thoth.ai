"""M1-C Tests: Official RFC 8785 (JCS) Appendix B Vectors, UTF-16 Sorting,
Strict JSON Wire Parsing, thoth-norm-v1, propkey-v1, Canonical Rationals & Conflict IDs.
"""

from __future__ import annotations

import itertools
import json
import struct
from fractions import Fraction
import pytest

from thoth_memory.rfc8785_jcs import (
    canonicalize_jcs,
    canonicalize_raw_json,
    loads_strict_json,
    sha256_jcs,
)
from thoth_memory.thoth_norm_v1 import (
    compute_canonical_conflict_id,
    compute_propkey_v1,
    normalize_free_text,
    normalize_qualifiers,
    parse_canonical_rational_wire,
    parse_strict_utc_rfc3339,
    serialize_fraction,
    validate_positive_temporal_interval,
)
from thoth_runtime.errors import ThothError, ThothErrorCode

pytestmark = pytest.mark.m1_jcs


def _ieee754(hex64: str) -> float:
    return struct.unpack("!d", bytes.fromhex(hex64))[0]


# Official RFC 8785 Appendix B & §3.2.2.3 (IEEE 754 binary64 ES6 number serialization vectors)
RFC8785_APPENDIX_B_NUMBER_VECTORS = [
    (_ieee754("0000000000000000"), b"0"),
    (_ieee754("8000000000000000"), b"0"),
    (_ieee754("0000000000000001"), b"5e-324"),
    (_ieee754("000fffffffffffff"), b"2.225073858507201e-308"),
    (_ieee754("0010000000000000"), b"2.2250738585072014e-308"),
    (_ieee754("3eb0c6f7a0b5ed8c"), b"9.999999999999997e-7"),
    (_ieee754("3eb0c6f7a0b5ed8d"), b"0.000001"),
    (1e-7, b"1e-7"),
    (1e-6, b"0.000001"),
    (0.00000099999999999999995, b"0.000001"),  # rounds in IEEE 754 binary64 to 0x3eb0c6f7a0b5ed8d
    (_ieee754("4415af1d78b58c40"), b"100000000000000000000"),
    (_ieee754("444b1ae4d6e2ef50"), b"1e+21"),
    (1e23, b"1e+23"),
    (333333333.33333329, b"333333333.3333333"),
    (1e30, b"1e+30"),
    (4.50, b"4.5"),
    (2e-3, b"0.002"),
    (0.000000000000000000000000001, b"1e-27"),
    (_ieee754("7fefffffffffffff"), b"1.7976931348623157e+308"),
    (_ieee754("ffefffffffffffff"), b"-1.7976931348623157e+308"),
    (9007199254740991, b"9007199254740991"),
    (-9007199254740991, b"-9007199254740991"),
]


@pytest.mark.parametrize("num,expected_bytes", RFC8785_APPENDIX_B_NUMBER_VECTORS)
def test_rfc8785_appendix_b_number_vectors(num: int | float, expected_bytes: bytes) -> None:
    assert canonicalize_jcs(num) == expected_bytes


def test_rfc8785_section_323_utf16_key_ordering_differs_from_json_dumps() -> None:
    """RFC 8785 §3.2.3 official sorting example: U+1F600 (D83D DE00) MUST precede U+E000 (E000)."""
    sample = {
        "\u20ac": "Euro Sign",
        "\r": "Carriage Return",
        "1": "One",
        "\u0080": "Control",
        "\ufb33": "Hebrew Letter Dalet With Dagesh",
        "\U0001f600": "Emoji: Grinning Face",
        "\u00f6": "Latin Small Letter O With Diaeresis",
        "\ue000": "Private Use Area",
    }
    jcs_bytes = canonicalize_jcs(sample)
    expected = (
        '{"\\r":"Carriage Return","1":"One","\u0080":"Control",'
        '"\u00f6":"Latin Small Letter O With Diaeresis","\u20ac":"Euro Sign",'
        '"\U0001f600":"Emoji: Grinning Face","\ue000":"Private Use Area",'
        '"\ufb33":"Hebrew Letter Dalet With Dagesh"}'
    ).encode("utf-8")
    assert jcs_bytes == expected

    # Prove standard Python json.dumps(sort_keys=True) violates RFC 8785 UTF-16 sorting!
    naive_bytes = json.dumps(sample, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    assert naive_bytes != jcs_bytes


def test_rfc8785_section_3222_string_escaping() -> None:
    obj = {"ctrl": "\x00\x08\x09\x0a\x0c\x0d\x1f", "slash": "a/b\\c\"d"}
    assert canonicalize_jcs(obj) == b'{"ctrl":"\\u0000\\b\\t\\n\\f\\r\\u001f","slash":"a/b\\\\c\\"d"}'


def test_strict_json_rejects_duplicate_keys_nan_infinity_and_bad_unicode() -> None:
    # Duplicate keys at root & nested
    for raw in ('{"a": 1, "a": 2}', '{"outer": {"k": 1, "k": 2}}'):
        with pytest.raises(ThothError) as exc:
            loads_strict_json(raw)
        assert exc.value.code == ThothErrorCode.SCHEMA_400
        assert exc.value.reason == "DUPLICATE_JSON_KEY"

    # Raw JSON NaN / Infinity / -Infinity
    for raw in ('{"x": NaN}', '{"x": Infinity}', '{"x": -Infinity}'):
        with pytest.raises(ThothError) as exc:
            canonicalize_raw_json(raw)
        assert exc.value.reason == "NON_FINITE_JSON_NUMBER"

    # Python float NaN / Inf / -Inf
    for bad_f in (float("nan"), float("inf"), float("-inf")):
        with pytest.raises(ThothError) as exc:
            canonicalize_jcs({"v": bad_f})
        assert exc.value.reason == "NON_FINITE_JSON_NUMBER"

    # Lone UTF-16 surrogates in Python strings & invalid UTF-8 bytes
    with pytest.raises(ThothError) as exc_sur:
        canonicalize_jcs({"bad": "\ud800"})
    assert exc_sur.value.reason == "INVALID_UNICODE_SURROGATE"

    with pytest.raises(ThothError) as exc_utf8:
        loads_strict_json(b"\xff\xfe")
    assert exc_utf8.value.reason == "INVALID_UTF8_BYTES"


def test_thoth_norm_v1_nfc_qualifiers_collision_and_propkey_v1() -> None:
    # Case-insensitive & NFC/NFD collision detection (ACH-08)
    with pytest.raises(ThothError) as exc1:
        normalize_qualifiers([("Temp", "1"), ("temp", "2")])
    assert exc1.value.code == ThothErrorCode.SCHEMA_400
    assert exc1.value.reason == "QUALIFIER_KEY_COLLISION_AFTER_NORM"

    with pytest.raises(ThothError) as exc2:
        normalize_qualifiers([("caf\u00e9", "a"), ("cafe\u0301", "b")])
    assert exc2.value.reason == "QUALIFIER_KEY_COLLISION_AFTER_NORM"

    # NFC vs NFD yields identical propkey-v1; subject_id preserves case while domain/predicate casefold
    pk_nfc = compute_propkey_v1("EXCLUSIVE_ENUM", "Reator-A", "Estado_Valvula", "Planta", {"Caf\u00e9": "1"})
    pk_nfd = compute_propkey_v1("EXCLUSIVE_ENUM", "Reator-A", "estado_valvula", "planta", {"cafe\u0301": "1"})
    assert pk_nfc == pk_nfd
    assert pk_nfc.startswith("pk1:") and len(pk_nfc) == 68

    pk_diff_subj_case = compute_propkey_v1("EXCLUSIVE_ENUM", "reator-a", "estado_valvula", "planta", {"caf\u00e9": "1"})
    assert pk_diff_subj_case != pk_nfc

    # FREE_TEXT collapses runs of whitespace and casefolds
    assert normalize_free_text("  Água\t\n  Destilada   ") == "água destilada"


def test_canonical_rationals_and_strict_utc() -> None:
    assert serialize_fraction(Fraction(2, 4)) == "1/2"
    assert serialize_fraction(Fraction(0, 7)) == "0/1"
    assert parse_canonical_rational_wire("0/1") == Fraction(0, 1)
    assert parse_canonical_rational_wire("-3/4") == Fraction(-3, 4)
    assert parse_canonical_rational_wire("-inf") == "-inf"
    assert parse_canonical_rational_wire("+inf") == "+inf"

    for bad in ("2/4", "-0/1", "01/2", "+1/2", "1/0", "1/-2", "0.5", " 1/2 ", 0.5, 1):
        with pytest.raises(ThothError) as exc:
            parse_canonical_rational_wire(bad)
        assert exc.value.code == ThothErrorCode.SCHEMA_400
        assert exc.value.reason == "NON_CANONICAL_RATIONAL"

    # Strict UTC rejects naive timestamps and valid_from >= valid_to
    with pytest.raises(ThothError) as exc_naive:
        parse_strict_utc_rfc3339("2026-12-07T18:00:00")
    assert exc_naive.value.reason == "INVALID_UTC_TIMESTAMP"

    with pytest.raises(ThothError) as exc_zero:
        validate_positive_temporal_interval("2026-12-07T18:00:00.000Z", "2026-12-07T18:00:00.000Z")
    assert exc_zero.value.reason == "INVALID_TEMPORAL_INTERVAL"


def test_canonical_conflict_id_permutation_and_timezone_invariance() -> None:
    pk = compute_propkey_v1("EXCLUSIVE_ENUM", "S1", "cor", "lab", {})
    ids = ["claim-c", "claim-a", "claim-b"]
    expected = compute_canonical_conflict_id(
        pk, "EXCLUSIVE_VALUE_MISMATCH", ids, "2026-12-07T18:00:00.000Z", "2026-12-07T19:00:00.000Z"
    )
    assert expected.startswith("cf1:") and len(expected) == 68
    for perm in itertools.permutations(ids):
        cid = compute_canonical_conflict_id(
            pk,
            "EXCLUSIVE_VALUE_MISMATCH",
            list(perm) + ["claim-a"],  # duplicate also normalized
            "2026-12-07T15:00:00-03:00",  # same UTC instant!
            "2026-12-07T19:00:00+00:00",
        )
        assert cid == expected

    # Distinct conflict_type or interval yields distinct conflict_id
    other_type = compute_canonical_conflict_id(
        pk, "EXCLUSIVE_DOMAIN_EXHAUSTED", ids, "2026-12-07T18:00:00.000Z", "2026-12-07T19:00:00.000Z"
    )
    assert other_type != expected
    assert sha256_jcs({"b": 1, "a": 2}) == sha256_jcs({"a": 2, "b": 1})
