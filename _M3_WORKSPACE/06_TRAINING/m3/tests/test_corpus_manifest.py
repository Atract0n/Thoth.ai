from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from corpus_manifest import CorpusItem, ItemApproval, validate_manifest


@pytest.fixture
def inputs():
    items, approvals, raw, clean = [], {}, {}, {}
    for split in ("train", "val", "test"):
        key = f"synthetic-{split}"
        approval = ItemApproval("synthetic", f"urn:synthetic:{split}", "LicenseRef-Synthetic",
                                f"fixture-approval:{split}")
        approvals[key] = approval
        raw[key] = f"texto bruto {split}".encode()
        clean[key] = f"texto sintético {split}".encode()
        items.append(CorpusItem(
            item_id=key, source_collection=approval.source_collection,
            canonical_url_or_doi=approval.canonical_url_or_doi, acquired_at_utc="2026-12-10T12:00:00Z",
            declared_license_spdx=approval.declared_license_spdx,
            license_evidence_field=approval.license_evidence_field,
            raw_sha256=hashlib.sha256(raw[key]).hexdigest(),
            cleaned_sha256=hashlib.sha256(clean[key]).hexdigest(),
            pii_audit_status="CLEARED", split=split,
        ))
    return items, approvals, raw, clean


def test_manifest_is_deterministic_and_covers_all_splits(inputs):
    items, approvals, raw, clean = inputs
    manifest = validate_manifest(items, approvals, raw, clean)
    assert validate_manifest(reversed(items), approvals, raw, clean) == manifest
    assert json.loads(manifest)["split_counts"] == {"train": 1, "val": 1, "test": 1}


@pytest.mark.parametrize(("field", "value", "message"), [
    ("license_evidence_field", "different", "per-item approval"),
    ("declared_license_spdx", "", "per-item approval"),
    ("pii_audit_status", "PENDING", "PII clearance"),
    ("raw_sha256", "0" * 64, "SHA-256 mismatch"),
    ("acquired_at_utc", "2026-12-10T12:00:00", "must be UTC"),
    ("split", "unknown", "invalid split"),
])
def test_rejects_unapproved_or_invalid_item(inputs, field, value, message):
    items, approvals, raw, clean = inputs
    items[0] = replace(items[0], **{field: value})
    with pytest.raises(ValueError, match=message):
        validate_manifest(items, approvals, raw, clean)


def test_rejects_cross_split_duplicate_cleaned_bytes(inputs):
    items, approvals, raw, clean = inputs
    first, second = items[:2]
    clean[second.item_id] = clean[first.item_id]
    items[1] = replace(second, cleaned_sha256=first.cleaned_sha256)
    with pytest.raises(ValueError, match="duplicate cleaned document"):
        validate_manifest(items, approvals, raw, clean)


def test_rejects_unlisted_bytes(inputs):
    items, approvals, raw, clean = inputs
    clean["unexpected"] = b"fixture"
    with pytest.raises(ValueError, match="without matching manifest"):
        validate_manifest(items, approvals, raw, clean)



@pytest.mark.parametrize(("extension", "rejected"), [(" nove", True), (" nove dez", False)])
def test_cross_split_jaccard_cutoff(inputs, extension, rejected):
    items, approvals, raw, clean = inputs
    common = "um dois três quatro cinco seis sete oito"
    for index, text in enumerate((common, common + extension)):
        item = items[index]
        clean[item.item_id] = text.encode()
        items[index] = replace(item, cleaned_sha256=hashlib.sha256(clean[item.item_id]).hexdigest())
    if rejected:
        with pytest.raises(ValueError, match="near duplicate across splits"):
            validate_manifest(items, approvals, raw, clean)
    else:
        assert validate_manifest(items, approvals, raw, clean)


def test_rejects_whitespace_normalized_duplicate_across_splits(inputs):
    items, approvals, raw, clean = inputs
    for index, text in enumerate(("prova exata", "prova\n  exata")):
        item = items[index]
        clean[item.item_id] = text.encode()
        items[index] = replace(item, cleaned_sha256=hashlib.sha256(clean[item.item_id]).hexdigest())
    with pytest.raises(ValueError, match="duplicate normalized document"):
        validate_manifest(items, approvals, raw, clean)


def test_prepare_shards_seals_test_without_tokenizing_it(inputs, tmp_path):
    from prepare_shards import PreparedShards, prepare_shards

    items, approvals, raw, cleaned = inputs
    destination = tmp_path / "prepared"
    digest = prepare_shards(destination, items, approvals, raw, cleaned, vocabulary_size=272)
    assert digest == hashlib.sha256((destination / "prepared.json").read_bytes()).hexdigest()
    prepared = json.loads((destination / "prepared.json").read_bytes())
    assert set(prepared["shards"]) == {"train_byte", "train_bpe", "val_byte", "val_bpe"}
    assert not (destination / "test_byte").exists()
    assert not (destination / "test_bpe").exists()
    corpus = json.loads((destination / "corpus.json").read_bytes())
    test_item = next(item for item in corpus["items"] if item["split"] == "test")
    assert test_item["cleaned_sha256"] == hashlib.sha256(cleaned[test_item["item_id"]]).hexdigest()
    ready = PreparedShards.load(destination, digest)
    for name in prepared["shards"]:
        split, variant = name.split("_")
        with ready.open_split(split, variant, width=8) as opened:
            assert len(opened) > 0

    with pytest.raises(ValueError, match="only train/val"):
        ready.open_split("test", "bpe", width=8)

    second = tmp_path / "deterministic"
    assert prepare_shards(second, reversed(items), approvals, raw, cleaned, vocabulary_size=272) == digest


def test_prepare_shards_rejects_invalid_input_before_publishing(inputs, tmp_path):
    from prepare_shards import prepare_shards

    items, approvals, raw, cleaned = inputs
    approvals.pop(items[0].item_id)
    destination = tmp_path / "invalid"
    with pytest.raises(ValueError, match="per-item approval"):
        prepare_shards(destination, items, approvals, raw, cleaned)
    assert not destination.exists()



@pytest.mark.parametrize(("name", "message"), [
    ("prepared.json", "prepared manifest hash mismatch"),
    ("corpus.json", "corpus manifest hash mismatch"),
    ("tokenizer.json", "tokenizer hash mismatch"),
])
def test_prepared_reader_rejects_tampering(inputs, tmp_path, name, message):
    from prepare_shards import PreparedShards, prepare_shards

    destination = tmp_path / "prepared"
    digest = prepare_shards(destination, *inputs, vocabulary_size=272)
    path = destination / name
    artifact = path.read_bytes()
    path.write_bytes(bytes([artifact[0] ^ 1]) + artifact[1:])
    with pytest.raises(ValueError, match=message):
        PreparedShards.load(destination, digest)
