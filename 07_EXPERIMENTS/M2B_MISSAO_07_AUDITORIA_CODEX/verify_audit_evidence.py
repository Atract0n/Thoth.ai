"""Validate sizes and SHA-256 of the local THOTH.ai audit evidence package."""
import hashlib
import json
from pathlib import Path
import sys

def verify(manifest_path):
    base = manifest_path.resolve().parent
    manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    seen = set()
    for item in manifest["files"]:
        path = (base / item["path"]).resolve()
        if not path.is_relative_to(base) or path in seen:
            raise ValueError(f"Invalid or duplicate path: {item['path']}")
        seen.add(path)
        if path.stat().st_size != item["bytes"]:
            raise ValueError(f"Size mismatch: {item['path']}")
        with path.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        if actual != item["sha256"].lower():
            raise ValueError(f"SHA-256 mismatch: {item['path']}")
    return len(seen)

if __name__ == "__main__":
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("MANIFESTO_EVIDENCIAS_CODEX.json")
    print(f"PASS: {verify(source)} artifacts verified.")
