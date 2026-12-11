import hashlib
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from byte_bpe import ByteBPE, fit_train
from token_shard import TokenShard, write_shard


def test_deterministic_frozen_roundtrip_and_tie_break():
    train = json.dumps(["ab", "ac", "Café!", "Ação 123456"], ensure_ascii=False).encode()
    model = fit_train(train, vocabulary_size=261)
    assert fit_train(b'["ab","ac"]', vocabulary_size=261).merges == ((ord("a") + 4, ord("b") + 4),)
    payload = model.dump()
    assert fit_train(train, vocabulary_size=261).dump() == payload
    digest = hashlib.sha256(payload).hexdigest()
    frozen = ByteBPE.load(payload, sha256=digest, train_sha256=model.train_sha256)
    for text in ["Ação às três.\n\t123456", "§ 2º — café ☕", "中文", ""]:
        ids = frozen.encode(text)
        assert 3 not in ids
        assert frozen.decode(ids) == text
    with pytest.raises(ValueError, match="hash mismatch"):
        ByteBPE.load(payload + b" ", sha256=digest, train_sha256=model.train_sha256)
    with pytest.raises(ValueError, match="train identity"):
        ByteBPE.load(payload, sha256=digest, train_sha256="0" * 64)


def test_tokenizer_shard_integration(tmp_path):
    train = json.dumps(["banana brasileira", "banana com café"], ensure_ascii=False).encode()
    model = fit_train(train, vocabulary_size=280)
    documents = [model.encode("banana e café"), model.encode("Ação")]
    target = tmp_path / "synthetic"
    digest = write_shard(target, [[1, *ids] for ids in documents], vocabulary_size=model.vocabulary_size)
    with TokenShard(target, digest, width=3, policy="document") as shard:
        content = [int(label) for window, _ in shard.iter_from(shard.cursor())
                   for label in window.labels[window.loss_mask] if label != 2]
    assert content == [token for ids in documents for token in ids]


def test_rejects_non_nfc_training_material():
    payload = json.dumps(["cafe\u0301"]).encode()
    with pytest.raises(ValueError, match="NFC"):
        fit_train(payload)

