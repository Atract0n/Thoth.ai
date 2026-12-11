"""Offline Draft 2020-12 JSON Schema Registry & Version Negotiation (M1-B / M1-R01).

Private & Proprietary (D-019).
Contract label remains `0.7.0-draft` until M1 independent audit acceptance.
Loads default schemas via `importlib.resources` so wheel installations work outside checkout.
"""

from __future__ import annotations

import json
import re
from importlib import resources
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

from thoth_runtime.errors import ThothError, ThothErrorCode

SCHEMAS_PACKAGE = "thoth_runtime.schemas_v070"
_CHECKOUT_SCHEMAS_DIR = Path(__file__).resolve().parents[2] / "schemas" / "v0.7.0"


def _resolve_default_schemas_dir() -> Path:
    try:
        traversable = resources.files(SCHEMAS_PACKAGE)
        candidate = Path(str(traversable))
        if candidate.is_dir():
            return candidate
    except ModuleNotFoundError:
        pass
    return _CHECKOUT_SCHEMAS_DIR


SCHEMAS_DIR = _resolve_default_schemas_dir()
_VERSION_RE = re.compile(
    r"^(?P<major>0|[1-9]\d*)\.(?P<minor>0|[1-9]\d*)\.(?P<patch>0|[1-9]\d*)(?:-(?P<pre>[a-zA-Z0-9.-]+))?$"
)

EXPECTED_SCHEMA_FILES = (
    "common_defs.schema.json",
    "entities.schema.json",
    "query_decision.schema.json",
    "write_requests.schema.json",
    "slot_dependency_rule.schema.json",
)


def _read_default_schema_text(fname: str) -> str:
    try:
        res = resources.files(SCHEMAS_PACKAGE).joinpath(fname)
        if res.is_file():
            return res.read_text(encoding="utf-8")
    except ModuleNotFoundError:
        pass
    fpath = _CHECKOUT_SCHEMAS_DIR / fname
    if not fpath.is_file():
        raise ThothError(
            ThothErrorCode.SCHEMA_400,
            "MISSING_SCHEMA_FILE",
            f"Required schema file missing from package and checkout: {fname}",
        )
    return fpath.read_text(encoding="utf-8")


def parse_semver(version: str) -> tuple[int, int, int, str | None]:
    if not isinstance(version, str):
        raise ThothError(
            ThothErrorCode.VERSION_400,
            "INVALID_CONTRACT_VERSION",
            f"contract_version must be a string, got {type(version).__name__}.",
        )
    m = _VERSION_RE.match(version)
    if not m:
        raise ThothError(
            ThothErrorCode.VERSION_400,
            "INVALID_CONTRACT_VERSION",
            f"Malformed contract_version: {version!r}",
        )
    return int(m.group("major")), int(m.group("minor")), int(m.group("patch")), m.group("pre")


def negotiate_contract_version(
    producer_version: str,
    consumer_version: str = "0.7.0-draft",
) -> dict[str, Any]:
    """Verify producer -> consumer contract version compatibility (EXP-I3).

    Rules for 0.7.x line (THOTH_INTERFACE_CONTRACTS_v0.7):
    - Major and minor MUST match (0.7.x <-> 0.7.y).
    - Additive patch evolution (e.g., producer 0.7.1 -> consumer 0.7.0) is compatible
      when new optional fields travel exclusively inside `extensions`.
    - Any different major or minor (e.g., 0.6.0, 0.8.0, 1.0.0) is REJECTED fail-closed
      with THOTH-ERR-VERSION-400:INCOMPATIBLE_CONTRACT_VERSION.
    """
    p_maj, p_min, p_pat, p_pre = parse_semver(producer_version)
    c_maj, c_min, c_pat, c_pre = parse_semver(consumer_version)
    if (p_maj, p_min) != (c_maj, c_min):
        raise ThothError(
            ThothErrorCode.VERSION_400,
            "INCOMPATIBLE_CONTRACT_VERSION",
            f"Producer version {producer_version!r} is incompatible with consumer {consumer_version!r}.",
            {"producer_version": producer_version, "consumer_version": consumer_version},
        )
    mode = (
        "EXACT"
        if p_pat == c_pat
        else ("FORWARD_COMPATIBLE_EXTENSIONS" if p_pat > c_pat else "BACKWARD_COMPATIBLE_MINOR")
    )
    return {
        "compatible": True,
        "mode": mode,
        "producer_version": producer_version,
        "consumer_version": consumer_version,
        "producer_is_draft": p_pre is not None,
        "consumer_is_draft": c_pre is not None,
    }


class ThothSchemaRegistry:
    """Offline Draft 2020-12 schema loader and validator for `schemas/v0.7.0/`."""

    def __init__(self, schemas_dir: Path | None = None) -> None:
        self.schemas_dir = schemas_dir if schemas_dir is not None else _resolve_default_schemas_dir()
        self._schemas: dict[str, dict[str, Any]] = {}
        resources_list: list[tuple[str, Resource[Any]]] = []

        for fname in EXPECTED_SCHEMA_FILES:
            if schemas_dir is not None:
                fpath = schemas_dir / fname
                if not fpath.is_file():
                    raise ThothError(
                        ThothErrorCode.SCHEMA_400,
                        "MISSING_SCHEMA_FILE",
                        f"Required schema file missing: {fpath}",
                    )
                raw_text = fpath.read_text(encoding="utf-8")
            else:
                raw_text = _read_default_schema_text(fname)

            schema_doc = json.loads(raw_text)
            Draft202012Validator.check_schema(schema_doc)
            schema_id = schema_doc["$id"]
            self._schemas[fname] = schema_doc
            resources_list.append((schema_id, Resource.from_contents(schema_doc)))

        self._registry: Registry[Any] = Registry().with_resources(resources_list)

    @property
    def loaded_files(self) -> tuple[str, ...]:
        return tuple(sorted(self._schemas.keys()))

    def get_validator(self, schema_file: str, def_name: str | None = None) -> Draft202012Validator:
        if schema_file not in self._schemas:
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "UNKNOWN_SCHEMA_FILE",
                f"Schema file not registered: {schema_file!r}",
            )
        base_doc = self._schemas[schema_file]
        if def_name is None:
            return Draft202012Validator(base_doc, registry=self._registry)
        ref_schema = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "$ref": f"{base_doc['$id']}#/$defs/{def_name}",
        }
        return Draft202012Validator(ref_schema, registry=self._registry)

    def validate(self, schema_file: str, payload: Any, def_name: str | None = None) -> None:
        validator = self.get_validator(schema_file, def_name=def_name)
        errors = sorted(validator.iter_errors(payload), key=lambda e: list(e.absolute_path))
        if errors:
            first = errors[0]
            path_str = ".".join(str(p) for p in first.absolute_path) or "<root>"
            raise ThothError(
                ThothErrorCode.SCHEMA_400,
                "JSON_SCHEMA_VALIDATION_FAILED",
                f"{schema_file}({def_name or 'root'}) failed at {path_str}: {first.message}",
                {"schema": schema_file, "def": def_name, "path": path_str, "error_count": len(errors)},
            )
