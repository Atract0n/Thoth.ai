from dataclasses import asdict
from pathlib import Path
import json
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from token_shard import Cursor, TokenShard, write_shard


@pytest.fixture
def shard(tmp_path):
    directory = tmp_path / "tokens"
    digest = write_shard(directory, [[10, 11, 12, 13], [8191], [20, 21]], vocabulary_size=8192)
    return directory, digest


def rows(reader, cursor):
    return [(window.inputs.tolist(), window.labels.tolist(), window.loss_mask.tolist(), next_cursor)
            for window, next_cursor in reader.iter_from(cursor)]


def test_document_mode_and_persistent_resume(shard):
    with TokenShard(*shard, width=3, policy="document") as reader:
        full = rows(reader, reader.cursor())
        assert [row[:3] for row in full] == [
            ([10, 11, 12], [11, 12, 13], [True, True, True]),
            ([13, 0, 0], [2, 0, 0], [True, False, False]),
            ([8191, 0, 0], [2, 0, 0], [True, False, False]),
            ([20, 21, 0], [21, 2, 0], [True, True, False]),
        ]
        serialized = json.dumps(asdict(full[1][-1]))
    with TokenShard(*shard, width=3, policy="document") as reader:
        assert rows(reader, Cursor(**json.loads(serialized))) == full[2:]
        assert rows(reader, reader.cursor(len(reader))) == []


def test_packed_mode_keeps_eos_boundary(shard):
    with TokenShard(*shard, width=3) as reader:
        full = rows(reader, reader.cursor())
        assert full[1][:3] == ([13, 2, 8191], [2, 8191, 2], [True, True, True])
        with pytest.raises(ValueError, match="window policy"):
            rows(reader, Cursor(shard[1], "document", 3, 0))


@pytest.mark.parametrize("name", ["tokens.bin", "offsets.npy", "manifest.json"])
def test_fails_closed_on_tampering(shard, name):
    path = shard[0] / name
    data = path.read_bytes()
    path.write_bytes(bytes([data[0] ^ 1]) + data[1:])
    with pytest.raises(ValueError, match="hash mismatch"):
        with TokenShard(*shard, width=3):
            pytest.fail("tampered shard opened")


@pytest.mark.parametrize("documents", [[], [[]], [[-1]], [[8192]], [[0]], [[2]], [[1.5]]])
def test_invalid_documents_publish_nothing(tmp_path, documents):
    target = tmp_path / "invalid"
    with pytest.raises(ValueError):
        write_shard(target, documents, vocabulary_size=8192)
    assert not target.exists()


def test_shard_feeds_real_thoth_model_and_masks_padding(tmp_path):
    import numpy as np
    import torch
    from torch.nn.functional import cross_entropy

    from thoth_neural.config import a_nano_byte_config
    from thoth_neural.model import ThothGPTModern
    from thoth_neural.tokenizer import ByteTokenizer

    tokenizer = ByteTokenizer()
    directory = tmp_path / "byte"
    digest = write_shard(directory, [tokenizer.encode("Ação"), tokenizer.encode("Café")],
                         vocabulary_size=tokenizer.vocab_size)
    with TokenShard(directory, digest, width=8, policy="document") as reader:
        batch = [window for window, _ in reader.iter_from(reader.cursor())]
    inputs = torch.from_numpy(np.stack([window.inputs for window in batch]))
    labels = torch.from_numpy(np.stack([window.labels for window in batch]))
    mask = torch.from_numpy(np.stack([window.loss_mask for window in batch]))

    model = ThothGPTModern(a_nano_byte_config())
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-4)
    before = model.tok_emb.weight.detach().clone()
    logits, _ = model(inputs, sdpa_backend="math")
    assert mask.any() and not mask.all()
    loss = cross_entropy(logits[mask], labels[mask])
    assert torch.isfinite(loss)
    loss.backward()
    assert model.tok_emb.weight.grad is not None
    assert torch.isfinite(model.tok_emb.weight.grad).all()
    optimizer.step()
    assert not torch.equal(before, model.tok_emb.weight)


def test_batched_resume_and_tail_policy(shard):
    import numpy as np

    with TokenShard(*shard, width=3, policy="document") as reader:
        batches = reader.batches_from(reader.cursor(), batch_size=3)
        first, cursor = next(batches)
        tail, done = next(batches)
        assert first.inputs.shape == (3, 3)
        assert tail.inputs.shape == (1, 3)
        resumed, resumed_done = next(reader.batches_from(cursor, batch_size=3))
        for key in ("inputs", "labels", "loss_mask"):
            assert np.array_equal(getattr(tail, key), getattr(resumed, key))
        assert done == resumed_done == reader.cursor(len(reader))
        assert list(reader.batches_from(cursor, batch_size=3, drop_last=True)) == []
        with pytest.raises(ValueError, match="batch_size"):
            next(reader.batches_from(cursor, batch_size=0))
