"""Verified, read-only token shards for M3's synthetic CPU pipeline."""

from dataclasses import dataclass
import hashlib
from itertools import islice
import json
import mmap
from pathlib import Path
import tempfile

import numpy as np

FORMAT = "thoth.m3.token-shard.v1"
TOKENS = "tokens.bin"
OFFSETS = "offsets.npy"
MANIFEST = "manifest.json"
PAD = 0
EOS = 2
TOKEN_DTYPE = np.dtype("<u2")
OFFSET_DTYPE = np.dtype("<u8")


def _file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_shard(destination, documents, *, vocabulary_size):
    """Write a new shard, append EOS to each document, and return its manifest digest."""
    if not EOS < vocabulary_size <= 65536:
        raise ValueError("vocabulary size must fit uint16 and include EOS")
    destination = Path(destination)
    if destination.exists():
        raise FileExistsError(destination)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        stage = Path(temp) / "shard"
        stage.mkdir()
        offsets = [0]
        with (stage / TOKENS).open("wb") as output:
            for document in documents:
                tokens = np.asarray(document)
                if tokens.ndim != 1 or not tokens.size or tokens.dtype.kind not in "iu":
                    raise ValueError("documents must be nonempty one-dimensional integer arrays")
                if np.any(tokens < 0) or np.any(tokens >= vocabulary_size):
                    raise ValueError("token outside vocabulary")
                if np.any(tokens == PAD) or np.any(tokens == EOS):
                    raise ValueError("document contains reserved PAD or EOS")
                tokens.astype(TOKEN_DTYPE).tofile(output)
                np.asarray([EOS], dtype=TOKEN_DTYPE).tofile(output)
                offsets.append(offsets[-1] + tokens.size + 1)
        if len(offsets) < 2:
            raise ValueError("at least one document is required")
        np.save(stage / OFFSETS, np.asarray(offsets, dtype=OFFSET_DTYPE), allow_pickle=False)
        manifest = {
            "format": FORMAT, "vocabulary_size": vocabulary_size, "tokens": offsets[-1],
            "files": {name: _file_hash(stage / name) for name in (TOKENS, OFFSETS)},
        }
        (stage / MANIFEST).write_text(json.dumps(manifest, sort_keys=True), encoding="utf-8")
        digest = _file_hash(stage / MANIFEST)
        stage.rename(destination)
    return digest


@dataclass(frozen=True)
class Cursor:
    manifest_sha256: str
    policy: str
    width: int
    next_window: int


@dataclass(frozen=True)
class Window:
    inputs: np.ndarray
    labels: np.ndarray
    loss_mask: np.ndarray


class TokenShard:
    """Map a verified shard once and emit next-token windows in a stable order."""

    def __init__(self, directory, manifest_sha256, *, width, policy="packed"):
        if type(width) is not int or width < 1:
            raise ValueError("width must be a positive integer")
        if policy not in {"packed", "document"}:
            raise ValueError("unknown window policy")
        self.directory = Path(directory)
        self.manifest_sha256 = manifest_sha256
        self.width = width
        self.policy = policy
        self._mapping = None

    def __enter__(self):
        if self._mapping is not None:
            raise RuntimeError("shard is already open")
        manifest_bytes = (self.directory / MANIFEST).read_bytes()
        if hashlib.sha256(manifest_bytes).hexdigest() != self.manifest_sha256:
            raise ValueError("manifest hash mismatch")
        manifest = json.loads(manifest_bytes)
        if manifest["format"] != FORMAT:
            raise ValueError("invalid shard format")
        vocabulary_size, count = manifest["vocabulary_size"], manifest["tokens"]
        if type(vocabulary_size) is not int or not EOS < vocabulary_size <= 65536:
            raise ValueError("invalid vocabulary size")
        if type(count) is not int or count < 2:
            raise ValueError("invalid token count")
        offsets_path = self.directory / OFFSETS
        if _file_hash(offsets_path) != manifest["files"][OFFSETS]:
            raise ValueError(f"shard hash mismatch: {OFFSETS}")
        offsets = np.load(offsets_path, allow_pickle=False)
        if (offsets.ndim != 1 or len(offsets) < 2 or offsets.dtype != OFFSET_DTYPE
                or offsets[0] != 0 or offsets[-1] != count
                or np.any(offsets[1:] <= offsets[:-1])):
            raise ValueError("invalid document offsets")

        stream = (self.directory / TOKENS).open("rb")
        try:
            if hashlib.file_digest(stream, "sha256").hexdigest() != manifest["files"][TOKENS]:
                raise ValueError(f"shard hash mismatch: {TOKENS}")
            if stream.tell() != count * TOKEN_DTYPE.itemsize:
                raise ValueError("invalid shard size")
            mapping = mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ)
            tokens = np.frombuffer(mapping, dtype=TOKEN_DTYPE)
            try:
                if np.any(tokens >= vocabulary_size) or np.any(tokens == PAD):
                    raise ValueError("invalid token in shard")
                eos = np.flatnonzero(tokens == EOS)
                if not np.array_equal(eos, offsets[1:] - 1):
                    raise ValueError("EOS positions and document offsets disagree")
            except BaseException:
                del tokens
                mapping.close()
                raise
        finally:
            stream.close()
        boundaries = offsets.tolist() if self.policy == "document" else [0, count]
        self._spans = [(start, min(start + self.width + 1, end))
                       for first, end in zip(boundaries, boundaries[1:])
                       for start in range(first, end - 1, self.width)]
        self._mapping, self._tokens = mapping, tokens
        return self

    def __exit__(self, *_):
        del self._tokens
        self._mapping.close()
        self._mapping = None

    def _require_open(self):
        if self._mapping is None:
            raise RuntimeError("shard is closed")

    def __len__(self):
        self._require_open()
        return len(self._spans)

    def cursor(self, index=0):
        if type(index) is not int or not 0 <= index <= len(self):
            raise ValueError("cursor outside shard")
        return Cursor(self.manifest_sha256, self.policy, self.width, index)

    def iter_from(self, cursor):
        if cursor != self.cursor(cursor.next_window):
            raise ValueError("cursor belongs to another shard or window policy")
        for index in range(cursor.next_window, len(self)):
            self._require_open()
            start, stop = self._spans[index]
            data = self._tokens[start:stop].astype(np.int64)
            valid = len(data) - 1
            inputs = np.full(self.width, PAD, dtype=np.int64)
            labels = np.full(self.width, PAD, dtype=np.int64)
            inputs[:valid], labels[:valid] = data[:-1], data[1:]
            mask = np.arange(self.width) < valid
            yield Window(inputs, labels, mask), self.cursor(index + 1)


    def batches_from(self, cursor, *, batch_size, drop_last=False):
        """Yield stacked windows and a cursor after every batch."""
        if type(batch_size) is not int or batch_size < 1:
            raise ValueError("batch_size must be a positive integer")
        windows = self.iter_from(cursor)
        while group := tuple(islice(windows, batch_size)):
            if drop_last and len(group) < batch_size:
                break
            batch, cursors = zip(*group)
            yield Window(
                np.stack([window.inputs for window in batch]),
                np.stack([window.labels for window in batch]),
                np.stack([window.loss_mask for window in batch]),
            ), cursors[-1]
