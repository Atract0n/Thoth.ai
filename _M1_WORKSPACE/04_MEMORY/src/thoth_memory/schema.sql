-- THOTH.ai Semantic Memory Local SQLite Schema (M1-E / M1-F, 0.7.0-draft)
-- Private & Proprietary (D-019).
-- Requires: PRAGMA foreign_keys = ON; PRAGMA synchronous = FULL; BEGIN IMMEDIATE.

CREATE TABLE IF NOT EXISTS event_log (
    event_seq INTEGER PRIMARY KEY CHECK (event_seq >= 0),
    parent_event_seq INTEGER REFERENCES event_log(event_seq),
    epoch_id INTEGER NOT NULL CHECK (epoch_id >= 0),
    operation TEXT NOT NULL,
    payload_jcs_json TEXT NOT NULL,
    prev_global_event_sha256 TEXT NOT NULL,
    parent_state_event_sha256 TEXT NOT NULL,
    event_sha256 TEXT NOT NULL UNIQUE,
    created_at_utc TEXT NOT NULL,
    CHECK (
        (event_seq = 0 AND parent_event_seq IS NULL AND prev_global_event_sha256 = 'GENESIS_ZERO_ANCHOR' AND parent_state_event_sha256 = 'GENESIS_ZERO_ANCHOR')
        OR
        (event_seq > 0 AND parent_event_seq IS NOT NULL AND parent_event_seq < event_seq)
    )
);

CREATE TABLE IF NOT EXISTS head_pointer (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    head_event_seq INTEGER NOT NULL REFERENCES event_log(event_seq),
    head_event_sha256 TEXT NOT NULL,
    epoch_id INTEGER NOT NULL CHECK (epoch_id >= 0),
    updated_at_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS idempotency_ledger (
    idempotency_key TEXT PRIMARY KEY,
    payload_sha256 TEXT NOT NULL,
    receipt_json TEXT NOT NULL,
    created_at_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS used_attestation_nonces (
    nonce TEXT PRIMARY KEY,
    idempotency_key TEXT NOT NULL REFERENCES idempotency_ledger(idempotency_key),
    payload_sha256 TEXT NOT NULL,
    expires_at_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS used_owner_nonces (
    nonce TEXT PRIMARY KEY,
    owner_key_id TEXT NOT NULL,
    target_event_seq INTEGER NOT NULL,
    payload_sha256 TEXT NOT NULL,
    expires_at_utc TEXT NOT NULL,
    used_at_utc TEXT NOT NULL
);

-- Materialized ActivePath projections (rebuilt atomically on ROLLBACK_CHECKPOINT_SWITCH;
-- event_log is strictly append-only and NEVER deletes history).

CREATE TABLE IF NOT EXISTS sources (
    source_id TEXT PRIMARY KEY,
    source_type TEXT NOT NULL,
    name TEXT NOT NULL,
    author_or_org TEXT NOT NULL,
    uri_or_location TEXT NOT NULL,
    acquired_at_utc TEXT NOT NULL,
    license_spdx TEXT NOT NULL,
    content_sha256 TEXT NOT NULL,
    independence_group_id TEXT NOT NULL,
    reliability_tier TEXT NOT NULL,
    status TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS propositions (
    proposition_key TEXT PRIMARY KEY,
    subject_id TEXT NOT NULL,
    predicate_id TEXT NOT NULL,
    value_domain_type TEXT NOT NULL,
    domain TEXT NOT NULL,
    qualifiers_json TEXT NOT NULL,
    domain_config_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS claims (
    claim_id TEXT PRIMARY KEY,
    proposition_key TEXT NOT NULL REFERENCES propositions(proposition_key),
    polarity TEXT NOT NULL CHECK (polarity IN ('AFFIRM', 'NEGATE')),
    object_value_json TEXT NOT NULL,
    domain TEXT NOT NULL,
    qualifiers_json TEXT NOT NULL,
    valid_from TEXT NOT NULL,
    valid_to TEXT,
    origin_source_id TEXT NOT NULL REFERENCES sources(source_id),
    origin_type TEXT NOT NULL,
    quarantine_state TEXT NOT NULL CHECK (quarantine_state IN ('NONE', 'UNVERIFIED_PROPOSAL')),
    lifecycle_status TEXT NOT NULL CHECK (lifecycle_status IN ('ACTIVE', 'SUPERSEDED', 'RETRACTED')),
    event_seq_created INTEGER NOT NULL REFERENCES event_log(event_seq)
);

CREATE TABLE IF NOT EXISTS evidences (
    evidence_id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES sources(source_id),
    stance TEXT NOT NULL CHECK (stance IN ('SUPPORTS', 'CONTESTS', 'UNDERCUTS')),
    claim_id TEXT REFERENCES claims(claim_id),
    target_evidence_id TEXT REFERENCES evidences(evidence_id),
    target_justification_id TEXT,
    evidence_kind TEXT NOT NULL,
    strength_class TEXT NOT NULL,
    domain TEXT NOT NULL,
    qualifiers_json TEXT NOT NULL,
    valid_from TEXT NOT NULL,
    valid_to TEXT,
    method TEXT NOT NULL,
    excerpt_or_payload_hash TEXT NOT NULL,
    rationale TEXT NOT NULL,
    quarantine_state TEXT NOT NULL CHECK (quarantine_state IN ('NONE', 'UNVERIFIED_PROPOSAL')),
    intrinsic_status TEXT NOT NULL CHECK (intrinsic_status IN ('ASSERTED_ACTIVE', 'RETRACTED_BY_SOURCE')),
    created_at_utc TEXT NOT NULL,
    event_seq_created INTEGER NOT NULL REFERENCES event_log(event_seq),
    CHECK (
        (stance = 'UNDERCUTS' AND claim_id IS NULL AND ((target_evidence_id IS NOT NULL) != (target_justification_id IS NOT NULL)))
        OR
        (stance IN ('SUPPORTS', 'CONTESTS') AND claim_id IS NOT NULL AND target_evidence_id IS NULL AND target_justification_id IS NULL)
    )
);

CREATE TABLE IF NOT EXISTS justifications (
    justification_id TEXT PRIMARY KEY,
    target_claim_id TEXT NOT NULL REFERENCES claims(claim_id),
    target_proposition_key TEXT NOT NULL REFERENCES propositions(proposition_key),
    inference_id TEXT NOT NULL,
    in_premises_json TEXT NOT NULL,
    domain TEXT NOT NULL,
    qualifiers_json TEXT NOT NULL,
    valid_from TEXT NOT NULL,
    valid_to TEXT,
    evidence_ids_json TEXT NOT NULL,
    rule_id TEXT NOT NULL,
    rule_version TEXT NOT NULL,
    intrinsic_status TEXT NOT NULL CHECK (intrinsic_status IN ('ASSERTED_ACTIVE', 'RETRACTED_BY_RULE_REVOCATION')),
    event_seq_created INTEGER NOT NULL REFERENCES event_log(event_seq)
);

CREATE TABLE IF NOT EXISTS conflicts (
    conflict_id TEXT PRIMARY KEY,
    proposition_key TEXT NOT NULL REFERENCES propositions(proposition_key),
    conflicting_claim_ids_json TEXT NOT NULL,
    conflict_type TEXT NOT NULL,
    overlap_start_utc TEXT NOT NULL,
    overlap_end_utc TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('OPEN', 'RESOLVED_BY_INVALIDATION')),
    opened_at_event_seq INTEGER NOT NULL REFERENCES event_log(event_seq),
    resolved_at_event_seq INTEGER REFERENCES event_log(event_seq)
);
