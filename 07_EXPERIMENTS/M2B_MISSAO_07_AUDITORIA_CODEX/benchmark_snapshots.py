"""Synthetic snapshot benchmark for an extracted, verified DEV9 ZIP."""
import argparse
import gc
import hashlib
import json
import platform
import sqlite3
import sys
import tempfile
import tomllib
import tracemalloc
from contextlib import closing
from pathlib import Path
from statistics import median
from time import perf_counter_ns
from zipfile import ZipFile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("archive", type=Path)
parser.add_argument("--cpu", required=True)
args = parser.parse_args()

archive_bytes = args.archive.read_bytes()
digest = hashlib.sha256(archive_bytes).hexdigest()
if digest != "4256759cc6dd3c14cab0db1bfbd6fb4462bec5ec71e5f5bbdfcc14c6d10486f3":
    raise SystemExit("Expected the canonical DEV9 ZIP.")

def measure(action, expected):
    samples = []
    for _ in range(7):
        gc.collect()
        start = perf_counter_ns()
        snapshot = action()
        samples.append((perf_counter_ns() - start) / 1e6)
        assert snapshot == expected
        del snapshot
    gc.collect()
    tracemalloc.start()
    try:
        snapshot = action()
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert snapshot == expected
    return {"samples_ms": samples, "median_ms": median(samples), "peak_kib": peak / 1024}

with tempfile.TemporaryDirectory(prefix="thoth-bench-") as temp:
    root = Path(temp)
    with ZipFile(args.archive) as archive:
        archive.extractall(root)
    config = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    for folder in config["tool"]["pytest"]["ini_options"]["pythonpath"]:
        sys.path.insert(0, str(root / folder))

    from thoth_cognitive.entities import CognitiveGraphSnapshot
    from thoth_cognitive.memory_snapshot import load_snapshot_from_readonly_connection
    from thoth_cognitive.propkey_v1 import make_propkey_v1
    from thoth_runtime.models_pydantic import ValueDomainType

    schema = (root / "04_MEMORY/src/thoth_memory/schema.sql").read_text(encoding="utf-8")
    now = "2026-01-01T18:00:00.000Z"
    anchor = "GENESIS_ZERO_ANCHOR"
    output = {
        "archive_sha256": digest, "cpu": args.cpu, "platform": platform.platform(),
        "python": platform.python_version(), "sqlite": sqlite3.sqlite_version,
        "method": "One warm-up per mode, then seven untraced latency samples and one separate tracemalloc run; warm read-only connection, synthetic projections, fixture setup excluded.",
        "cases": [],
    }
    for count in (25, 100, 250, 10_000):
        db = root / f"snapshot-{count}.sqlite3"
        with closing(sqlite3.connect(db)) as conn, conn:
            conn.execute("PRAGMA foreign_keys = ON")
            conn.executescript(schema)
            conn.execute("INSERT INTO event_log VALUES (0,NULL,0,'GENESIS','{}',?,?,?,?)",
                         (anchor, anchor, "0" * 64, now))
            conn.execute("INSERT INTO head_pointer VALUES (1,0,?,0,?)", ("0" * 64, now))
            conn.execute("INSERT INTO sources VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                         ("s1", "primary", "s1", "THOTH", "local://s1", now, "PROPRIETARY",
                          "a" * 64, "ig-s1", "TIER_1_VERIFIED_PRIMARY", "ACTIVE"))
            for index in range(count):
                subject = f"sensor-{index}"
                claim = f"c-{index}"
                key = make_propkey_v1(domain_type=ValueDomainType.BOOLEAN, subject_id=subject,
                                      predicate_id="ready", domain="ops", qualifiers={})
                conn.execute("INSERT INTO propositions VALUES (?,?,'ready','BOOLEAN','ops','{}','{}')",
                             (key, subject))
                conn.execute("INSERT INTO claims VALUES (?,?,'AFFIRM','true','ops','{}',?,NULL,'s1','sensor','NONE','ACTIVE',0)",
                             (claim, key, now))
                conn.execute("INSERT INTO evidences VALUES (?,'s1','SUPPORTS',?,NULL,NULL,'telemetry','HIGH','ops','{}',?,NULL,'direct',?,'synthetic','NONE','ASSERTED_ACTIVE',?,0)",
                             (f"e-{index}", claim, now, "b" * 64, now))
            assert not conn.execute("PRAGMA foreign_key_check").fetchall()
        with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as ro:
            def load_snapshot():
                return load_snapshot_from_readonly_connection(ro)

            expected = load_snapshot()
            assert len(expected.propositions) == len(expected.claims) == len(expected.evidences) == count
            inputs = {
                attr: tuple(getattr(expected, attr).values())
                for attr in ("sources", "propositions", "claims", "evidences", "justifications", "conflicts")
            }

            def build_snapshot():
                return CognitiveGraphSnapshot.build(head=expected.head, **inputs)

            assert build_snapshot() == expected
            output["cases"].append({
                "propositions_claims_evidences_each": count,
                "build": measure(build_snapshot, expected),
                "sqlite_readonly_load": measure(load_snapshot, expected),
            })
    print(json.dumps(output, indent=2))
