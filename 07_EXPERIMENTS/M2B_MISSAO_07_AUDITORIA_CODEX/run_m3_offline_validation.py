"""Reproduce the offline M3 preparation checks from the canonical DEV9 ZIP."""
import hashlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ZIP = HERE.parent / "M2B_EVIDENCE_PACK_v0.7.0.dev9" / "thoth_ai_m2b_v0.7.0.dev9.zip"
ZIP_SHA256 = "4256759cc6dd3c14cab0db1bfbd6fb4462bec5ec71e5f5bbdfcc14c6d10486f3"
CHECKS = (
    "verify_distribution.py",
    "validate_m3_protocol.py",
    "validate_m3_dev9_integration.py",
    "validate_m3_resume_cpu.py",
    "validate_m3_atomic_cpu.py",
    "validate_m3_leak_oracle.py",
    "validate_m3_leak_index.py",
    "validate_m3_bpe_reference.py",
    "validate_m3_mmap.py",
    "validate_m3_offline_pipeline.py",
)

def main():
    with ZIP.open("rb") as archive_stream:
        if hashlib.file_digest(archive_stream, "sha256").hexdigest() != ZIP_SHA256:
            raise SystemExit("The canonical DEV9 ZIP did not match its expected SHA-256.")
        archive_stream.seek(0)
        with tempfile.TemporaryDirectory(prefix="thoth-m3-verify-") as temp:
            root = Path(temp)
            with ZipFile(archive_stream) as archive:
                archive.extractall(root)
            env = dict(os.environ, PYTHONPATH=os.pathsep.join([
                str(root / "02_NEURAL_MODEL/src"), str(root / "06_TRAINING/scripts"),
            ]), OMP_NUM_THREADS="2", MKL_NUM_THREADS="2", PYTHONIOENCODING="utf-8")
            print(f"Python={sys.version.split()[0]} ZIP_SHA256={ZIP_SHA256}", flush=True)
            for check in CHECKS:
                print(f"\n{check}", flush=True)
                subprocess.run([sys.executable, "-B", str(HERE / check)], cwd=ROOT,
                               env=env, stderr=subprocess.STDOUT, check=True)
    print(f"PASS: {len(CHECKS)} verificações executadas em ambiente offline.", flush=True)

if __name__ == "__main__":
    main()
