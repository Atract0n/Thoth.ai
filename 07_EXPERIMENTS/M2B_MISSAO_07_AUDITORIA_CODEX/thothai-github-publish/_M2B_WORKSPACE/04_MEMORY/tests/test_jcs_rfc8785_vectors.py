"""M1-C Tests: Complete Official RFC 8785 (JCS) Appendix B Table 1 Vectors (M1-B06),
UTF-16 Sorting, Strict JSON Wire Parsing, thoth-norm-v1, propkey-v1, Canonical Rationals & Conflict IDs.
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


# Original M1-C 22 vectors preserved integrally (zero removal)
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

# M1-B06: Complete Official RFC 8785 Appendix B Table 1 (ALL 24 finite binary64 bit patterns verbatim)
RFC8785_APPENDIX_B_TABLE1_FINITE = [
    ("0000000000000000", b"0"),                        # Zero
    ("8000000000000000", b"0"),                        # Minus zero
    ("0000000000000001", b"5e-324"),                   # Min pos number
    ("8000000000000001", b"-5e-324"),                  # Min neg number
    ("7fefffffffffffff", b"1.7976931348623157e+308"),  # Max pos number
    ("ffefffffffffffff", b"-1.7976931348623157e+308"), # Max neg number
    ("4340000000000000", b"9007199254740992"),         # Max pos int (1) as binary64 float
    ("c340000000000000", b"-9007199254740992"),        # Max neg int (1) as binary64 float
    ("4430000000000000", b"295147905179352830000"),    # ~2**68 (2)
    ("44b52d02c7e14af5", b"9.999999999999997e+22"),
    ("44b52d02c7e14af6", b"1e+23"),
    ("44b52d02c7e14af7", b"1.0000000000000001e+23"),
    ("444b1ae4d6e2ef4e", b"999999999999999700000"),
    ("444b1ae4d6e2ef4f", b"999999999999999900000"),
    ("444b1ae4d6e2ef50", b"1e+21"),
    ("3eb0c6f7a0b5ed8c", b"9.999999999999997e-7"),
    ("3eb0c6f7a0b5ed8d", b"0.000001"),
    ("41b3de4355555553", b"333333333.3333332"),
    ("41b3de4355555554", b"333333333.33333325"),
    ("41b3de4355555555", b"333333333.3333333"),
    ("41b3de4355555556", b"333333333.3333334"),
    ("41b3de4355555557", b"333333333.33333343"),
    ("becbf647612f3696", b"-0.0000033333333333333333"),
    ("43143ff3c1cb0959", b"1424953923781206.2"),       # Round to even (4)
]

# Official Table 1 non-serializable entries (3): NaN, +Infinity, plus -Infinity
RFC8785_APPENDIX_B_TABLE1_NON_FINITE = [
    "7fffffffffffffff",  # NaN (3)
    "7ff0000000000000",  # +Infinity (3)
    "fff0000000000000",  # -Infinity
]


@pytest.mark.parametrize("num,expected_bytes", RFC8785_APPENDIX_B_NUMBER_VECTORS)
def test_rfc8785_appendix_b_number_vectors(num: int | float, expected_bytes: bytes) -> None:
    assert canonicalize_jcs(num) == expected_bytes


@pytest.mark.parametrize("hex64,expected_bytes", RFC8785_APPENDIX_B_TABLE1_FINITE)
def test_rfc8785_appendix_b_table1_complete_official_binary64(hex64: str, expected_bytes: bytes) -> None:
    """M1-B06: All 24 finite IEEE 754 binary64 patterns from RFC 8785 Appendix B Table 1."""
    assert canonicalize_jcs(_ieee754(hex64)) == expected_bytes


@pytest.mark.parametrize("hex64", RFC8785_APPENDIX_B_TABLE1_NON_FINITE)
def test_rfc8785_appendix_b_table1_non_finite_rejected(hex64: str) -> None:
    """M1-B06: Table 1 Note (3) NaN / +Inf / -Inf bit patterns rejected fail-closed."""
    with pytest.raises(ThothError) as exc:
        canonicalize_jcs(_ieee754(hex64))
    assert exc.value.code == ThothErrorCode.SCHEMA_400
    assert exc.value.reason == "NON_FINITE_JSON_NUMBER"


def test_rfc8785_ijson_python_int_safe_range_vs_binary64_float() -> None:
    """M1-B06: Distinguish IEEE 754 binary64 float serialization from I-JSON Python `int` safe range."""
    # Safe I-JSON Python ints accepted: [-(2**53 - 1), +(2**53 - 1)]
    assert canonicalize_jcs(2**53 - 1) == b"9007199254740991"
    assert canonicalize_jcs(-(2**53 - 1)) == b"-9007199254740991"

    # Python ints outside I-JSON safe range rejected with INTEGER_OUT_OF_IJSON_RANGE (RFC 7493 / RFC 8785 Note 1)
    for unsafe_int in (2**53, -(2**53), 2**68, -(2**68)):
        with pytest.raises(ThothError) as exc:
            canonicalize_jcs(unsafe_int)
        assert exc.value.code == ThothErrorCode.SCHEMA_400
        assert exc.value.reason == "INTEGER_OUT_OF_IJSON_RANGE"

    # While IEEE 754 binary64 floats for 2**53, -2**53, 2**68 serialize per Table 1!
    assert canonicalize_jcs(float(2**53)) == b"9007199254740992"
    assert canonicalize_jcs(float(-(2**53))) == b"-9007199254740992"
    assert canonicalize_jcs(float(2**68)) == b"295147905179352830000"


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
