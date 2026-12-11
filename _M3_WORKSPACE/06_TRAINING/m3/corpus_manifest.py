"""Validate a proposed M3 split manifest against explicit per-item approvals."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import re
import unicodedata

HASH = re.compile(r"[0-9a-f]{64}")
SPLITS = ("train", "val", "test")


@dataclass(frozen=True)
class ItemApproval:
    source_collection: str
    canonical_url_or_doi: str
    declared_license_spdx: str
    license_evidence_field: str


@dataclass(frozen=True)
class CorpusItem:
    item_id: str
    source_collection: str
    canonical_url_or_doi: str
    acquired_at_utc: str
    declared_license_spdx: str
    license_evidence_field: str
    raw_sha256: str
    cleaned_sha256: str
    pii_audit_status: str
    split: str


def _validate_split_isolation(records, cleaned_by_id):
    postings = defaultdict(list)
    normalized_seen = set()
    lengths = {}
    for item in records:
        identifier, split = item["item_id"], item["split"]
        text = cleaned_by_id[identifier].decode("utf-8", errors="strict")
        if unicodedata.normalize("NFC", text) != text:
            raise ValueError(f"{identifier}: cleaned document is not NFC")
        words = text.split()
        if not words:
            raise ValueError(f"{identifier}: empty normalized document")
        fingerprint = hashlib.sha256(" ".join(words).encode("utf-8")).digest()
        if fingerprint in normalized_seen:
            raise ValueError(f"{identifier}: duplicate normalized document")
        normalized_seen.add(fingerprint)
        grams = set(zip(*(words[offset:] for offset in range(5))))
        counts = Counter(
            earlier for gram in grams for earlier, earlier_split in postings[gram]
            if earlier_split != split
        )
        for earlier, shared in counts.items():
            union = lengths[earlier] + len(grams) - shared
            if 5 * shared >= 4 * union:
                raise ValueError(f"{identifier}: near duplicate across splits with {earlier}")
        for gram in grams:
            postings[gram].append((identifier, split))
        lengths[identifier] = len(grams)


def validate_manifest(items, approvals, raw_by_id, cleaned_by_id):
    """Return a deterministic manifest only after matching approvals and document bytes."""
    seen_ids, seen_hashes = set(), set()
    split_counts = dict.fromkeys(SPLITS, 0)
    records = []
    for item in sorted(items, key=lambda record: record.item_id):
        identifier = item.item_id
        if not identifier or identifier in seen_ids:
            raise ValueError("empty or repeated item identity")
        seen_ids.add(identifier)
        if item.split not in split_counts:
            raise ValueError(f"{identifier}: invalid split")
        evidence = ItemApproval(item.source_collection, item.canonical_url_or_doi,
                                item.declared_license_spdx, item.license_evidence_field)
        if any(not field.strip() for field in vars(evidence).values()) or approvals.get(identifier) != evidence:
            raise ValueError(f"{identifier}: missing or mismatched per-item approval")
        if datetime.fromisoformat(item.acquired_at_utc).utcoffset() != timezone.utc.utcoffset(None):
            raise ValueError(f"{identifier}: acquisition timestamp must be UTC")
        if item.pii_audit_status != "CLEARED":
            raise ValueError(f"{identifier}: missing PII clearance")
        for expected, sources in ((item.raw_sha256, raw_by_id), (item.cleaned_sha256, cleaned_by_id)):
            payload = sources.get(identifier)
            if (not HASH.fullmatch(expected) or not payload
                    or hashlib.sha256(payload).hexdigest() != expected):
                raise ValueError(f"{identifier}: missing bytes or SHA-256 mismatch")
        if item.cleaned_sha256 in seen_hashes:
            raise ValueError(f"{identifier}: duplicate cleaned document")
        seen_hashes.add(item.cleaned_sha256)
        split_counts[item.split] += 1
        records.append(vars(item))
    if not all(split_counts.values()):
        raise ValueError("all splits must contain at least one whole document")
    if set(raw_by_id) != seen_ids or set(cleaned_by_id) != seen_ids:
        raise ValueError("document bytes exist without matching manifest records")
    _validate_split_isolation(records, cleaned_by_id)
    manifest = {"format": "thoth.m3.corpus-manifest.v1", "items": records, "split_counts": split_counts}
    return json.dumps(manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")

