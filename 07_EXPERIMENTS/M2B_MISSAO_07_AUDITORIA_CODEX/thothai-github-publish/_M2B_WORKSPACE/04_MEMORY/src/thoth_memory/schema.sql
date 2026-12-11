-- THOTH.ai Semantic Memory Local SQLite Schema (M1.1 Hardened, 0.7.0-draft)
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
    event_sha256 TEXT NOT NULL UNIQUE CHECK (length(event_sha256) = 64 AND event_sha256 NOT GLOB '*[^0-9a-fA-F]*'),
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
    head_event_sha256 TEXT NOT NULL CHECK (length(head_event_sha256) = 64 AND head_event_sha256 NOT GLOB '*[^0-9a-fA-F]*'),
    epoch_id INTEGER NOT NULL CHECK (epoch_id >= 0),
    updated_at_utc TEXT NOT NULL
);

-- M1-B02: Ledger and nonces bind BOTH operation AND canonical operation-bound write digest.
-- M1-R03: Control tables (idempotency_ledger, used_attestation_nonces, used_owner_nonces) are
-- strictly independent of ActivePath state rollbacks and are NEVER cleared on rollback.

CREATE TABLE IF NOT EXISTS idempotency_ledger (
    idempotency_key TEXT PRIMARY KEY,
    operation TEXT NOT NULL,
    payload_sha256 TEXT NOT NULL CHECK (length(payload_sha256) = 64 AND payload_sha256 NOT GLOB '*[^0-9a-fA-F]*'),
    receipt_json TEXT NOT NULL,
    created_at_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS used_attestation_nonces (
    nonce TEXT PRIMARY KEY,
    idempotency_key TEXT NOT NULL REFERENCES idempotency_ledger(idempotency_key),
    operation TEXT NOT NULL,
    payload_sha256 TEXT NOT NULL CHECK (length(payload_sha256) = 64 AND payload_sha256 NOT GLOB '*[^0-9a-fA-F]*'),
    expires_at_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS used_owner_nonces (
    nonce TEXT PRIMARY KEY,
    owner_key_id TEXT NOT NULL,
    target_event_seq INTEGER NOT NULL CHECK (target_event_seq >= 0),
    payload_sha256 TEXT NOT NULL CHECK (length(payload_sha256) = 64 AND payload_sha256 NOT GLOB '*[^0-9a-fA-F]*'),
    expires_at_utc TEXT NOT NULL,
    used_at_utc TEXT NOT NULL
);

-- Materialized ActivePath projections with strict SQLite CHECK constraints (M1-B01 / M1-B03 / M1-B05).

CREATE TABLE IF NOT EXISTS sources (
    source_id TEXT PRIMARY KEY CHECK (length(source_id) >= 1),
    source_type TEXT NOT NULL CHECK (length(source_type) >= 1),
    name TEXT NOT NULL CHECK (length(name) >= 1),
    author_or_org TEXT NOT NULL CHECK (length(author_or_org) >= 1),
    uri_or_location TEXT NOT NULL CHECK (length(uri_or_location) >= 1),
    acquired_at_utc TEXT NOT NULL CHECK (length(acquired_at_utc) >= 1),
    license_spdx TEXT NOT NULL CHECK (length(license_spdx) >= 1),
    content_sha256 TEXT NOT NULL CHECK (length(content_sha256) = 64 AND content_sha256 NOT GLOB '*[^0-9a-fA-F]*'),
    independence_group_id TEXT NOT NULL CHECK (length(independence_group_id) >= 1),
    reliability_tier TEXT NOT NULL CHECK (
        reliability_tier IN (
            'TIER_1_VERIFIED_PRIMARY',
            'TIER_2_CORROBORATED',
            'TIER_3_UNVERIFIED_EXTERNAL',
            'TIER_0_PROPOSAL_QUARANTINE'
        )
    ),
    status TEXT NOT NULL CHECK (status IN ('ACTIVE', 'COMPROMISED', 'REVOKED'))
);

CREATE TABLE IF NOT EXISTS propositions (
    proposition_key TEXT PRIMARY KEY CHECK (proposition_key GLOB 'pk1:*' AND length(proposition_key) = 68),
    subject_id TEXT NOT NULL CHECK (length(subject_id) >= 1),
    predicate_id TEXT NOT NULL CHECK (length(predicate_id) >= 1),
    value_domain_type TEXT NOT NULL CHECK (
        value_domain_type IN ('BOOLEAN', 'EXCLUSIVE_ENUM', 'NUMERIC_INTERVAL', 'FREE_TEXT')
    ),
    domain TEXT NOT NULL CHECK (length(domain) >= 1),
    qualifiers_json TEXT NOT NULL,
    domain_config_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS claims (
    claim_id TEXT PRIMARY KEY CHECK (length(claim_id) >= 1),
    proposition_key TEXT NOT NULL REFERENCES propositions(proposition_key),
    polarity TEXT NOT NULL CHECK (polarity IN ('AFFIRM', 'NEGATE')),
    object_value_json TEXT NOT NULL,
    domain TEXT NOT NULL CHECK (length(domain) >= 1),
    qualifiers_json TEXT NOT NULL,
    valid_from TEXT NOT NULL,
    valid_to TEXT,
    origin_source_id TEXT NOT NULL REFERENCES sources(source_id),
    origin_type TEXT NOT NULL CHECK (length(origin_type) >= 1),
    quarantine_state TEXT NOT NULL CHECK (quarantine_state IN ('NONE', 'UNVERIFIED_PROPOSAL')),
    lifecycle_status TEXT NOT NULL CHECK (lifecycle_status IN ('ACTIVE', 'SUPERSEDED', 'RETRACTED')),
    event_seq_created INTEGER NOT NULL REFERENCES event_log(event_seq)
);

CREATE TABLE IF NOT EXISTS evidences (
    evidence_id TEXT PRIMARY KEY CHECK (length(evidence_id) >= 1),
    source_id TEXT NOT NULL REFERENCES sources(source_id),
    stance TEXT NOT NULL CHECK (stance IN ('SUPPORTS', 'CONTESTS', 'UNDERCUTS')),
    claim_id TEXT REFERENCES claims(claim_id),
    target_evidence_id TEXT REFERENCES evidences(evidence_id),
    target_justification_id TEXT,
    evidence_kind TEXT NOT NULL CHECK (length(evidence_kind) >= 1),
    strength_class TEXT NOT NULL CHECK (length(strength_class) >= 1),
    domain TEXT NOT NULL CHECK (length(domain) >= 1),
    qualifiers_json TEXT NOT NULL,
    valid_from TEXT NOT NULL,
    valid_to TEXT,
    method TEXT NOT NULL CHECK (length(method) >= 1),
    excerpt_or_payload_hash TEXT NOT NULL CHECK (length(excerpt_or_payload_hash) = 64 AND excerpt_or_payload_hash NOT GLOB '*[^0-9a-fA-F]*'),
    rationale TEXT NOT NULL CHECK (length(rationale) >= 1),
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
    justification_id TEXT PRIMARY KEY CHECK (length(justification_id) >= 1),
    target_claim_id TEXT NOT NULL REFERENCES claims(claim_id),
    target_proposition_key TEXT NOT NULL REFERENCES propositions(proposition_key),
    inference_id TEXT NOT NULL CHECK (length(inference_id) >= 1),
    in_premises_json TEXT NOT NULL,
    domain TEXT NOT NULL CHECK (length(domain) >= 1),
    qualifiers_json TEXT NOT NULL,
    valid_from TEXT NOT NULL,
    valid_to TEXT,
    evidence_ids_json TEXT NOT NULL,
    rule_id TEXT NOT NULL CHECK (length(rule_id) >= 1),
    rule_version TEXT NOT NULL CHECK (length(rule_version) >= 1),
    intrinsic_status TEXT NOT NULL CHECK (intrinsic_status IN ('ASSERTED_ACTIVE', 'RETRACTED_BY_RULE_REVOCATION')),
    event_seq_created INTEGER NOT NULL REFERENCES event_log(event_seq)
);

CREATE TABLE IF NOT EXISTS conflicts (
    conflict_id TEXT PRIMARY KEY CHECK (conflict_id GLOB 'cf1:*' AND length(conflict_id) = 68),
    proposition_key TEXT NOT NULL REFERENCES propositions(proposition_key),
    conflicting_claim_ids_json TEXT NOT NULL,
    conflict_type TEXT NOT NULL CHECK (
        conflict_type IN (
            'DIRECT_POLARITY',
            'EXCLUSIVE_VALUE_MISMATCH',
            'EXCLUSIVE_DOMAIN_EXHAUSTED',
            'DISJOINT_NUMERIC_INTERVAL',
            'INTERVAL_NEGATION_CONTRADICTION'
        )
    ),
    overlap_start_utc TEXT NOT NULL,
    overlap_end_utc TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('OPEN', 'RESOLVED_BY_INVALIDATION')),
    opened_at_event_seq INTEGER NOT NULL REFERENCES event_log(event_seq),
    resolved_at_event_seq INTEGER REFERENCES event_log(event_seq)
);
