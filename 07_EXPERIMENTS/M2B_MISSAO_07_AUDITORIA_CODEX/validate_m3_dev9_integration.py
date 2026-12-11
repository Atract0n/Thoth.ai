import json
import tempfile
import unicodedata
from pathlib import Path

import torch
from checkpoint_io import MANIFEST_FILENAME, META_FILENAME, WEIGHTS_FILENAME, save_checkpoint_generation, load_latest_checkpoint
from thoth_neural.config import a_nano_byte_config
from thoth_neural.model import ThothGPTModern
from thoth_neural.tokenizer import ByteTokenizer

tokenizer = ByteTokenizer()
samples = ["Ação, açúcar e café.", "Não há órgão sem acento.", "cafe\u0301", "Olá 👋\n", ""]
for sample in samples:
    normalized = unicodedata.normalize("NFC", sample)
    encoded = tokenizer.encode(normalized, add_bos=True, add_eos=True)
    assert len(encoded) == len(normalized.encode("utf-8")) + 2
    assert tokenizer.unk_id not in encoded
    assert tokenizer.decode(encoded, errors="strict") == normalized
print(f"PASS: {len(samples)} round-trips NFC com ByteTokenizer DEV9.")

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    model = ThothGPTModern(a_nano_byte_config(seed=42))
    cursor = {"epoch": 0, "next_step": 50, "next_offset": 819200}
    receipt = save_checkpoint_generation(
        model, root, step=50, data_seed=42, extra_metadata={"cursor": cursor},
    )
    manifest = json.loads((receipt.generation_dir / MANIFEST_FILENAME).read_text())
    assert set(manifest["files"]) == {WEIGHTS_FILENAME, META_FILENAME}
    restored, meta = load_latest_checkpoint(root)
    assert meta["step"] == 50 and meta["extra"]["cursor"] == cursor
    originals = model.state_dict()
    for name, tensor in restored.state_dict().items():
        assert torch.equal(tensor, originals[name]), name
    for state in ("optimizer", "scheduler", "scaler", "rng"):
        assert state not in meta and state not in meta["extra"]
    print("PASS: pesos e cursor JSON recuperados pelo checkpoint DEV9.")
    print("LACUNA EXP-N4: estado de otimizador, scheduler, scaler e RNG não faz parte do checkpoint de referência.")

