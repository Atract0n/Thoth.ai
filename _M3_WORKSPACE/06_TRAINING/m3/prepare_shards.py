"""Prepare local token shards after the M3 corpus manifest is validated."""

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import tempfile

from byte_bpe import ByteBPE, fit_train
from corpus_manifest import validate_manifest
from thoth_neural.tokenizer import ByteTokenizer
from token_shard import TokenShard, write_shard

BOS = 1
PREPARED_FORMAT = "thoth.m3.prepared-shards.v1"


def prepare_shards(destination, items, approvals, raw_by_id, cleaned_by_id, *, vocabulary_size=8192):
    """Verify the document inventory, fit on train, and write train and val shards only."""
    destination = Path(destination)
    if destination.exists():
        raise FileExistsError(destination)
    corpus_manifest = validate_manifest(items, approvals, raw_by_id, cleaned_by_id)
    inventory = json.loads(corpus_manifest)
    text_by_split = {
        split: [cleaned_by_id[item["item_id"]].decode("utf-8", errors="strict")
                for item in inventory["items"] if item["split"] == split]
        for split in ("train", "val")
    }
    train = json.dumps(text_by_split["train"], ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    model = fit_train(train, vocabulary_size=vocabulary_size)
    artifact = model.dump()
    tokenizer_sha256 = hashlib.sha256(artifact).hexdigest()
    frozen = ByteBPE.load(artifact, sha256=tokenizer_sha256, train_sha256=model.train_sha256)
    byte_model = ByteTokenizer()

    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        stage = Path(temporary) / "dataset"
        stage.mkdir()
        (stage / "corpus.json").write_bytes(corpus_manifest)
        (stage / "tokenizer.json").write_bytes(artifact)
        shards = {}
        for split, documents in text_by_split.items():
            for variant, tokenizer, vocab in (("byte", byte_model, byte_model.vocab_size),
                                              ("bpe", frozen, vocabulary_size)):
                name = f"{split}_{variant}"
                shards[name] = write_shard(stage / name, ([BOS, *tokenizer.encode(text)] for text in documents),
                                           vocabulary_size=vocab)
        manifest = {
            "format": PREPARED_FORMAT,
            "corpus_sha256": hashlib.sha256(corpus_manifest).hexdigest(),
            "tokenizer_sha256": tokenizer_sha256,
            "train_payload_sha256": model.train_sha256,
            "requested_bpe_vocab": vocabulary_size,
            "actual_bpe_vocab": model.vocabulary_size,
            "shards": shards,
        }
        payload = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")
        (stage / "prepared.json").write_bytes(payload)
        stage.rename(destination)
    return hashlib.sha256(payload).hexdigest()



@dataclass(frozen=True)
class PreparedShards:
    directory: Path
    manifest_sha256: str
    tokenizer: ByteBPE
    shard_hashes: tuple

    @classmethod
    def load(cls, directory, expected_sha256):
        directory = Path(directory).resolve()
        payload = (directory / "prepared.json").read_bytes()
        if hashlib.sha256(payload).hexdigest() != expected_sha256:
            raise ValueError("prepared manifest hash mismatch")
        manifest = json.loads(payload)
        names = {"train_byte", "val_byte", "train_bpe", "val_bpe"}
        if manifest["format"] != PREPARED_FORMAT or manifest["shards"].keys() != names:
            raise ValueError("invalid prepared shard inventory")
        corpus = (directory / "corpus.json").read_bytes()
        if hashlib.sha256(corpus).hexdigest() != manifest["corpus_sha256"]:
            raise ValueError("corpus manifest hash mismatch")
        tokenizer = ByteBPE.load(
            (directory / "tokenizer.json").read_bytes(), sha256=manifest["tokenizer_sha256"],
            train_sha256=manifest["train_payload_sha256"],
        )
        if tokenizer.vocabulary_size != manifest["actual_bpe_vocab"]:
            raise ValueError("BPE vocabulary size mismatch")
        return cls(directory, expected_sha256, tokenizer, tuple(sorted(manifest["shards"].items())))

    def open_split(self, split, variant, *, width, policy="packed"):
        if split not in {"train", "val"} or variant not in {"byte", "bpe"}:
            raise ValueError("only train/val byte/BPE shards may be opened")
        name = f"{split}_{variant}"
        return TokenShard(self.directory / name, dict(self.shard_hashes)[name], width=width, policy=policy)
