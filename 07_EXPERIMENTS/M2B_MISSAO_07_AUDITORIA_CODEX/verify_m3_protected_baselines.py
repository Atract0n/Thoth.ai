"""Verify the historical protected-file counts in the M3-F0 roadmap."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

EXPERIMENTS = Path(__file__).resolve().parent.parent
ARCHIVES = {
    "m12": ("M1_2_EVIDENCE_PACK_v0.7.0-draft/thoth_ai_m1_2_v0.7.0-draft.zip",
            "d686280da3414ec3b6eb5dbf52363cc4947e7325cb0880c291412da02e4ddec1"),
    "dev6": ("M2A_EVIDENCE_PACK_v0.7.0.dev6/thoth_ai_m2a_v0.7.0.dev6.zip",
             "da04fb05dc3f3741ee648d6e60842e1c72182477e538c4fc9832a884a491ac50"),
    "dev9": ("M2B_EVIDENCE_PACK_v0.7.0.dev9/thoth_ai_m2b_v0.7.0.dev9.zip",
             "4256759cc6dd3c14cab0db1bfbd6fb4462bec5ec71e5f5bbdfcc14c6d10486f3"),
}
M12_RELEASE_FILES = {
    "02_NEURAL_MODEL/src/thoth_neural/__init__.py",
    "03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/__init__.py",
    "README.md", "pyproject.toml",
}
DEV6_PROTECTED_DIRS = ("02_NEURAL_MODEL/", "04_MEMORY/", "06_TRAINING/", "09_INTEGRATION_RUNTIME/")

def read_archive(key):
    relative_path, digest = ARCHIVES[key]
    archive_path = EXPERIMENTS / relative_path
    with archive_path.open("rb") as source:
        assert hashlib.file_digest(source, "sha256").hexdigest() == digest, key
        source.seek(0)
        with ZipFile(source) as archive:
            assert archive.testzip() is None, key
            members = [item.filename for item in archive.infolist() if not item.is_dir()]
            assert len(members) == len(set(members)), key
            return {name: archive.read(name) for name in members}

def compare(source, target, protected, expected):
    assert len(protected) == expected
    assert protected <= source.keys() and protected <= target.keys()
    for name in protected:
        assert source[name] == target[name], name
    return [{"path": name, "sha256": hashlib.sha256(source[name]).hexdigest()}
            for name in sorted(protected)]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", type=Path, help="Also verify protected files in a checkout.")
    args = parser.parse_args()
    m12, dev6, dev9 = (read_archive(key) for key in ("m12", "dev6", "dev9"))
    assert M12_RELEASE_FILES <= m12.keys()
    report = {
        "archive_sha256": {key: value[1] for key, value in ARCHIVES.items()},
        "m12_scope": "All 53 members minus four explicitly identified release files",
        "m12_excluded": sorted(M12_RELEASE_FILES),
        "m12_protected": compare(m12, dev9, m12.keys() - M12_RELEASE_FILES, 49),
        "dev6_scope": list(DEV6_PROTECTED_DIRS),
        "dev6_protected": compare(dev6, dev9, {n for n in dev6 if n.startswith(DEV6_PROTECTED_DIRS)}, 60),
    }
    if args.checkout is not None:
        checkout = args.checkout.resolve(strict=True)
        verified = {}
        for group in ("m12_protected", "dev6_protected"):
            for entry in report[group]:
                path = (checkout / entry["path"]).resolve(strict=True)
                if not path.is_relative_to(checkout):
                    raise ValueError(f"Protected path escapes checkout: {entry['path']}")
                actual = hashlib.sha256(path.read_bytes()).hexdigest()
                if actual != entry["sha256"]:
                    raise ValueError(f"Protected file hash mismatch: {entry['path']}")
            verified[group] = len(report[group])
        report["checkout"] = {"path": str(checkout), "verified": verified}
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()

