"""Exercise atomic publication of the synthetic M3 checkpoint on a local filesystem."""
import json
import os
import tempfile
import uuid
from pathlib import Path
from unittest.mock import patch

import torch

from validate_m3_resume_cpu import digest, restore, run, save, setup

POINTER = "LATEST.json"

def publish(root, parts, next_step):
    stage = Path(tempfile.mkdtemp(prefix=".stage-", dir=root))
    generation = root / f"generation-{uuid.uuid4().hex}"
    save(stage, parts, next_step)
    for name in ("manifest.json", "meta.json", "state.safetensors"):
        with (stage / name).open("r+b") as stream:
            os.fsync(stream.fileno())
    os.replace(stage, generation)
    pending = root / f".pointer-{uuid.uuid4().hex}.json"
    with pending.open("w", encoding="utf-8") as stream:
        json.dump({"generation": generation.name, "manifest": digest(generation / "manifest.json")}, stream)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(pending, root / POINTER)
    return generation

def load_committed(root):
    pointer = json.loads((root / POINTER).read_text(encoding="utf-8"))
    generation = root / pointer["generation"]
    if generation.resolve().parent != root.resolve():
        raise ValueError("generation outside checkpoint root")
    if digest(generation / "manifest.json") != pointer["manifest"]:
        raise ValueError("committed manifest hash mismatch")
    return restore(generation)

def expect_manifest_rejection(root, generation):
    manifest = generation / "manifest.json"
    before = manifest.read_bytes()
    manifest.write_bytes(before + b" ")
    try:
        load_committed(root)
    except ValueError as error:
        assert str(error) == "committed manifest hash mismatch"
    else:
        raise AssertionError("altered manifest accepted")
    manifest.write_bytes(before)

def main():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(42)
    parts = setup()
    run(parts, 0, 50)
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        first_generation = publish(root, parts, 50)
        previous_pointer = (root / POINTER).read_bytes()
        continuation, step = load_committed(root)
        assert step == 50
        expected_trace = run(continuation, 50, 63)
        replace = os.replace

        def fail_before_pointer(source, target):
            if Path(target).name == POINTER:
                raise OSError("simulated failure before pointer replacement")
            replace(source, target)

        with patch("os.replace", side_effect=fail_before_pointer):
            try:
                publish(root, continuation, 63)
            except OSError as error:
                assert str(error) == "simulated failure before pointer replacement"
            else:
                raise AssertionError("injected failure did not occur")
        assert (root / POINTER).read_bytes() == previous_pointer
        assert len(list(root.glob("generation-*"))) == 2
        still_committed, step = load_committed(root)
        assert step == 50
        assert run(still_committed, 50, 63) == expected_trace
        print("PASS: interrupção simulada preservou passo 50 e trajetória até o passo 62.")

        second_generation = publish(root, still_committed, 63)
        newest, step = load_committed(root)
        assert step == 63 and first_generation.is_dir()
        for name, tensor in still_committed[0].state_dict().items():
            assert torch.equal(tensor, newest[0].state_dict()[name])
        print("PASS: nova geração no passo 63 recuperada após publicação.")

        expect_manifest_rejection(root, second_generation)
        assert load_committed(root)[1] == 63
        print("PASS: alteração no manifesto detectada pelo hash do ponteiro.")

if __name__ == "__main__":
    main()
