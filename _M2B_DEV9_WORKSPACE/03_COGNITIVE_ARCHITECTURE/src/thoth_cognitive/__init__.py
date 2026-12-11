"""THOTH.ai Proprietary Paraconsistent Cognitive Engine (M2-B, v0.7.0.dev9 / 0.7.0-draft).

Private & Proprietary (D-019). Pure CPU — zero PyTorch or GPU dependencies.
"""

from thoth_cognitive.decision_status_table import (
    ALLOWED_FDE_BY_DOMAIN_AND_STATUS,
    ALLOWED_SLOT_STATES_BY_DOMAIN,
    CONFLICTING_SLOT_STATES,
    compute_decision_status,
    validate_slice_structural_invariants,
)
from thoth_cognitive.engine import (
    CONTRACT_VERSION,
    ENGINE_VERSION,
    AuthorizationEvaluation,
    ThothCognitiveEngine,
    evaluate_operation_write_authorization,
)
from thoth_cognitive.entities import (
    CognitiveGraphSnapshot,
    OperationTelemetry,
    QueryTargetSpec,
    SnapshotHead,
)
from thoth_cognitive.identifiability import FiniteObservationModel, evaluate_identifiability
from thoth_cognitive.memory_snapshot import (
    load_snapshot_from_readonly_connection,
    load_transactional_snapshot,
)
from thoth_cognitive.propkey_v1 import (
    compute_canonical_conflict_id,
    compute_propkey_v1,
    make_propkey_v1,
)
from thoth_cognitive.rational_intervals import RationalIntervalExact
from thoth_cognitive.scope import QueryIntervalRecord, ScopeRecord

__version__ = ENGINE_VERSION

__all__ = [
    "__version__",
    "ENGINE_VERSION",
    "CONTRACT_VERSION",
    "ThothCognitiveEngine",
    "AuthorizationEvaluation",
    "evaluate_operation_write_authorization",
    "FiniteObservationModel",
    "evaluate_identifiability",
    "load_transactional_snapshot",
    "load_snapshot_from_readonly_connection",
    "CognitiveGraphSnapshot",
    "SnapshotHead",
    "QueryTargetSpec",
    "OperationTelemetry",
    "ScopeRecord",
    "QueryIntervalRecord",
    "RationalIntervalExact",
    "compute_propkey_v1",
    "make_propkey_v1",
    "compute_canonical_conflict_id",
    "compute_decision_status",
    "validate_slice_structural_invariants",
    "ALLOWED_FDE_BY_DOMAIN_AND_STATUS",
    "ALLOWED_SLOT_STATES_BY_DOMAIN",
    "CONFLICTING_SLOT_STATES",
]
