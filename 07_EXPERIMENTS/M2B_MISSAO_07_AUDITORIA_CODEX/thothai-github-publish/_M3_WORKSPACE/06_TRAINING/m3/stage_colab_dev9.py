"""Stage the canonical DEV9 ZIP from an already mounted Google Drive."""

import argparse
import hashlib
from pathlib import Path
import shutil
import tempfile

FILENAME = "thoth_ai_m2b_v0.7.0.dev9.zip"
RELATIVE_PATH = Path("Thoth.ai/07_EXPERIMENTS/M2B_EVIDENCE_PACK_v0.7.0.dev9") / FILENAME
EXPECTED_SHA256 = "4256759cc6dd3c14cab0db1bfbd6fb4462bec5ec71e5f5bbdfcc14c6d10486f3"


def stage_dev9(drive_root, runtime_dir):
    source = Path(drive_root) / RELATIVE_PATH
    target = Path(runtime_dir) / FILENAME
    with tempfile.TemporaryDirectory(prefix="thoth-stage-", dir=target.parent) as folder:
        candidate = Path(folder) / FILENAME
        shutil.copyfile(source, candidate)
        with candidate.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != EXPECTED_SHA256:
                raise ValueError("DEV9 ZIP SHA-256 mismatch")
        candidate.replace(target)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--drive-root", type=Path, default=Path("/content/drive/MyDrive"))
    parser.add_argument("--runtime-dir", type=Path, default=Path("/content"))
    args = parser.parse_args()
    print(f"SHA-256 verified: {stage_dev9(args.drive_root, args.runtime_dir)}")
