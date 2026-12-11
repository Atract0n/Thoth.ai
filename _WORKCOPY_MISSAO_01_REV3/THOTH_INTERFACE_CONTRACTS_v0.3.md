# THOTH_INTERFACE_CONTRACTS_v0.3 — Especificação Textual Revisada de Contratos (`0.3.0-draft`)

**Projeto:** THOTH.ai  
**Versão dos Contratos:** `0.3.0-draft` *(**especificação textual revisada — NÃO é contrato executável nem está congelada**; schemas JSON Schema, modelos Pydantic v2 e testes produtor/consumidor só serão criados e congelados no Marco `M1` após auditoria e aprovação — atendendo `M6`)*  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV3/THOTH_INTERFACE_CONTRACTS_v0.3.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/THOTH_INTERFACE_CONTRACTS_v0.1.md` e `_WORKCOPY_MISSAO_01_REV2/THOTH_INTERFACE_CONTRACTS_v0.2.md` `(FATO DA PASTA)`

---

## 1. Registro de Alterações (`v0.2` → `v0.3` / REV3)

| Item da Auditoria REV2 | Mudança Realizada em `v0.3` | Justificativa |
|---|---|---|
| **B1 (`Proposition` vs. `Claim`)** | `ValidationDecision` separa `proposition_evaluation` (dona de `raw_fde_value`) de `claim_evaluations[]` (suporte individual por polaridade `AFFIRM`/`NEGATE`). | Eliminar ambiguidade entre valor FDE da proposição e suporte do `Claim`. |
| **B2 (3 Abstenções)** | Substituído uso genérico de `ABSTAINED_UNIDENTIFIABLE` por `ABSTAINED_UNRESOLVED_CONFLICT` (para `B`), `ABSTAINED_INSUFFICIENT_EVIDENCE` (para `N`) e `ABSTAINED_UNIDENTIFIABLE` (somente com `observation_model_ref` formal). | Alinhar contrato à distinção formal entre conflito, ausência e não-identificabilidade. |
| **B3 (`UNDERCUTS` reativável)** | `Evidence` passa a distinguir `intrinsic_status` de `effective_status` projetado; adicionada regra normativa rejeitando `UNDERCUTS` sobre `UNDERCUTS` no v0.1 (`THOTH-ERR-SCHEMA-400` / `NESTED_UNDERCUT_UNSUPPORTED_IN_V01`). | Permitir reativação auditável ao retirar undercutters e bloquear cadeias não suportadas em v0.1. |
| **B4 (Tipo de dado e escopo)** | Incluídos `normalized_value_json` (com `unit_si` em `NUMERIC_INTERVAL`) e `overlap_interval` em `Conflict`. | Tornar incompatibilidade por tipo/unidade/escopo temporal determinística no contrato. |
| **B5 (Rollback DAG)** | Substituído `annulled_seq_range` por `parent_event_seq`, `head_event_seq`, `epoch_id` e `active_path_rule = "FOLLOW_PARENT_POINTERS_TO_ROOT"`. | Eliminar bugs de união de intervalos em múltiplos rollbacks e rollbacks aninhados. |
| **M6 (Status não congelado)** | Declarado explicitamente que `0.3.0-draft` é especificação textual; congelamento só ocorre no `M1` após JSON Schemas executáveis e testes produtor/consumidor passarem. | Honestidade sobre ausência de artefatos executáveis nesta etapa documental. |

---

## 2. Fluxo de Interação (5 Componentes Independentes) `(PROPOSTA)`

```mermaid
sequenceDiagram
    autonumber
    actor User as Operador / Cliente
    participant Orch as Orchestrator
    participant Neu as THOTH NEURAL (Puro)
    participant Adp as THOTH ADAPTER (Separado)
    participant Cog as THOTH COGNITIVE (M2-B Positivo)
    participant Pol as MemoryWritePolicy (Autenticada)
    participant Mem as MEMORY (SQLite Local DAG)

    User->>Orch: Query (request_id, idempotency_key)
    Orch->>Neu: NeuralRequest (texto/params puros)
    Neu-->>Orch: NeuralProposal (raw_text, logprobs, quarantine_state=UNVERIFIED_PROPOSAL)
    Orch->>Adp: AdapterRequest (raw_text, allowed_predicates)
    Adp-->>Orch: AdapterExtractionResult (claim_candidates[], adapter_version, adapter_code_sha256)
    Orch->>Cog: CognitiveEvalRequest (proposal_ref + adapter_result + external_evidences[])
    Cog-->>Orch: ValidationDecision (Proposition.raw_fde_value, 3 abstenções, decision_attestation)
    alt semantic_write_permitted == true
        Orch->>Pol: MemoryWriteRequest (validation_decision_id + decision_attestation)
        Pol->>Pol: Autentica chamador + verifica attestation + política P-MEM-01
        Pol->>Mem: Commit no event_log (parent_event_seq < event_seq)
        Mem-->>Pol: MemoryWriteReceipt (event_seq, parent_event_seq, epoch_id)
        Pol-->>Orch: WRITE_COMMITTED
    else semantic_write_permitted == false
        Note over Orch,Mem: Escrita na Memória Semântica bloqueada; resposta separa quarentena/conflito/abstenção
    end
    Orch-->>User: OrchestratorResponse
```

---

## 3. Contratos Textuais Concretos (`0.3.0-draft` — Placeholders Explícitos) `(PROPOSTA)`

> **Compatibilidade SemVer (`§8.3`):** cada versão negociada vincula-se a um JSON Schema próprio (a criar em `M1`) com `additionalProperties: false` no nível raiz; extensões opcionais de revisões `MINOR` residem no bloco `"extensions": {}` e só são declaradas compatíveis após teste automatizado produtor/consumidor em `M1`/`EXP-I3`.

### 3.1 Contrato 1 — `THOTH NEURAL` (Puro — Sem Adaptador)
```json
{
  "envelope": {
    "contract_version": "0.3.0-draft",
    "request_id": "req-3001",
    "idempotency_key": "idem-neu-3001",
    "source_component": "thoth.neural@0.3.0-draft",
    "target_component": "thoth.orchestrator@0.3.0-draft",
    "timestamp_utc": "2026-12-07T18:15:00.412Z",
    "timeout_ms": 10000
  },
  "status": "OK",
  "payload": {
    "proposal_id": "prop-77a1c0",
    "epistemic_warning": "PROPOSAL_ONLY_NOT_VALIDATED_FACT",
    "quarantine_state": "UNVERIFIED_PROPOSAL",
    "provenance": {
      "model_name": "thoth-gpt-modern-nano",
      "model_version": "0.1.0-draft",
      "checkpoint_id": "<CHECKPOINT_ID_PLACEHOLDER>",
      "checkpoint_sha256": "<CHECKPOINT_SHA256_PLACEHOLDER>",
      "tokenizer_version": "<TOKENIZER_VERSION_PLACEHOLDER>",
      "tokenizer_sha256": "<TOKENIZER_SHA256_PLACEHOLDER>",
      "device_executed": "<GPU_OR_CPU_DEVICE_PLACEHOLDER>",
      "cuda_version": "<CUDA_VERSION_PLACEHOLDER>",
      "pytorch_version": "<PYTORCH_VERSION_PLACEHOLDER>",
      "sdpa_backend_used": "<SDPA_BACKEND_MEASURED_PLACEHOLDER>",
      "precision": "fp16_amp",
      "seed": 42,
      "latency_ms": 412
    },
    "raw_output": {
      "text": "temperatura(Reator_1) = 420 +/- 5 K",
      "tokens_generated": 14,
      "mean_token_logprob": -0.482,
      "min_token_logprob": -1.310
    },
    "calibration": {
      "calibration_status": "UNCALIBRATED",
      "calibrated_confidence": null,
      "calibration_dataset_id": null,
      "ece_measured": null
    }
  },
  "extensions": {}
}
```

### 3.2 Contrato 2 — `THOTH ADAPTER` (Componente Separado)
```json
{
  "envelope": {
    "contract_version": "0.3.0-draft",
    "request_id": "req-3001",
    "idempotency_key": "idem-adp-3001",
    "source_component": "thoth.adapter@0.3.0-draft",
    "target_component": "thoth.orchestrator@0.3.0-draft",
    "timestamp_utc": "2026-12-07T18:15:00.425Z",
    "timeout_ms": 2000
  },
  "status": "OK",
  "payload": {
    "adapter_provenance": {
      "adapter_id": "deterministic_triple_parser",
      "adapter_version": "0.3.0-draft",
      "adapter_code_sha256": "<ADAPTER_CODE_SHA256_PLACEHOLDER>",
      "extraction_method": "DETERMINISTIC_PARSER"
    },
    "source_proposal_id": "prop-77a1c0",
    "quarantine_state": "UNVERIFIED_PROPOSAL",
    "extraction_status": "PARSED_CANDIDATE",
    "claim_candidates": [
      {
        "candidate_id": "cand-01",
        "subject_id": "Reator_1",
        "predicate_id": "temperatura",
        "value_domain_type": "NUMERIC_INTERVAL",
        "object_value": "420 +/- 5 K",
        "normalized_value_json": {
          "min_si": 415.0,
          "max_si": 425.0,
          "unit_si": "K"
        },
        "polarity": "AFFIRM",
        "scope": {
          "domain": "planta_piloto",
          "valid_from": "2026-12-07T18:00:00Z",
          "valid_to": "2026-12-07T19:00:00Z",
          "qualifiers": {}
        }
      }
    ]
  },
  "extensions": {}
}
```

### 3.3 Contrato 3 — `Evidence` com `UNDERCUTS` Reativável (`B3`)
```json
{
  "evidence_id": "ev-E5",
  "source_id": "src-S4-calibracao-primaria",
  "stance": "UNDERCUTS",
  "claim_id": "claim-C2",
  "target_evidence_id": "ev-E2",
  "target_justification_id": null,
  "evidence_kind": "DIAGNOSTIC_INVALIDATION",
  "strength_class": "HIGH_PRIMARY",
  "scope": {
    "domain": "planta_piloto",
    "valid_from": "2026-12-07T18:00:00Z",
    "valid_to": "2026-12-07T19:00:00Z",
    "qualifiers": {}
  },
  "excerpt_or_payload_hash": "<EVIDENCE_PAYLOAD_SHA256_PLACEHOLDER>",
  "rationale": "Log primário comprovou falha de calibração no Sensor_B; se ev-E5 for futuramente retratada, ev-E2 volta a EFFECTIVE_ACTIVE.",
  "intrinsic_status": "ASSERTED_ACTIVE",
  "effective_status": "EFFECTIVE_ACTIVE",
  "nested_undercut_policy": "FORBIDDEN_IN_V01",
  "created_at_utc": "2026-12-07T18:15:30.000Z"
}
```

### 3.4 Contrato 4 — `ValidationDecision` Separando `Proposition` vs. `Claim` (`B1`) e os 3 Códigos de Abstenção (`B2`)
```json
{
  "envelope": {
    "contract_version": "0.3.0-draft",
    "request_id": "req-3005",
    "idempotency_key": "idem-cog-3005",
    "source_component": "thoth.cognitive@0.3.0-draft",
    "target_component": "thoth.orchestrator@0.3.0-draft",
    "timestamp_utc": "2026-12-07T18:16:00.000Z",
    "timeout_ms": 5000
  },
  "status": "OK",
  "payload": {
    "validation_decision_id": "val-9020d",
    "engine_version": "thoth-cognitive-positive-fde-0.3.0-draft",
    "rule_bundle_version": "positive-rules-v0.1.0-draft",
    "decision_attestation": {
      "issuer_component": "thoth.cognitive@0.3.0-draft",
      "issued_at_utc": "2026-12-07T18:16:00.000Z",
      "expires_at_utc": "2026-12-07T18:17:00.000Z",
      "canonical_payload_sha256": "<VALIDATION_PAYLOAD_SHA256_PLACEHOLDER>",
      "attestation_mac": "<INTERNAL_HMAC_CAPABILITY_PLACEHOLDER>"
    },
    "proposition_evaluations": [
      {
        "proposition_key": "<PROPOSITION_KEY_NO_POLARITY_PLACEHOLDER>",
        "raw_fde_value": "B",
        "evidence_state": "BOTH_ACTIVE",
        "quarantine_state": "NONE",
        "preferred_hypothesis": null,
        "decision_status": "ABSTAINED_UNRESOLVED_CONFLICT",
        "semantic_write_permitted": false,
        "claim_evaluations": [
          {
            "claim_id": "claim-C1",
            "polarity": "AFFIRM",
            "claim_support_status": "DIRECTLY_SUPPORTED",
            "effective_evidence_ids": ["ev-E1"]
          },
          {
            "claim_id": "claim-C2",
            "polarity": "NEGATE",
            "claim_support_status": "DIRECTLY_SUPPORTED",
            "effective_evidence_ids": ["ev-E2"]
          }
        ],
        "open_conflicts": [
          {
            "conflict_id": "conf-K1",
            "conflict_type": "DIRECT_POLARITY",
            "overlap_interval": {
              "start_utc": "2026-12-07T18:00:00Z",
              "end_utc": "2026-12-07T19:00:00Z"
            },
            "status": "OPEN",
            "conflicting_claim_ids": ["claim-C1", "claim-C2"]
          }
        ],
        "missing_discriminating_evidence": [
          "Necessária invalidação formal (UNDERCUTS) ou retratação (RETRACTION_NOTICE) de ev-E1 ou ev-E2."
        ]
      }
    ]
  },
  "extensions": {}
}
```

#### Exemplo Adicional (`B2` — `ABSTAINED_UNIDENTIFIABLE` estrito com modelo de observação `M: H -> O`)
```json
{
  "proposition_key": "<PROPOSITION_KEY_DIAGNOSTIC_PLACEHOLDER>",
  "raw_fde_value": "N",
  "quarantine_state": "NONE",
  "decision_status": "ABSTAINED_UNIDENTIFIABLE",
  "observation_model_ref": {
    "model_id": "obs-model-linear-sum-v0.1",
    "observed_output": {"x_plus_y": 10},
    "observationally_equivalent_hypotheses": [
      {"x": 4, "y": 6},
      {"x": 5, "y": 5}
    ],
    "missing_discriminating_observation": "Necessária observação adicional independente (ex.: valor de x - y ou medição direta de x)."
  }
}
```

### 3.5 Contrato 5 — `MEMORY` Autenticada e Rollback por DAG `parent_event_seq` (`B5`)
```json
{
  "rollback_request": {
    "operation": "ROLLBACK_CHECKPOINT_SWITCH",
    "target_event_seq": 4,
    "allow_cross_branch_restore": true,
    "authorized_principal_token": "<OWNER_AUTH_TOKEN_PLACEHOLDER>",
    "reason": "Reverter rollback 5 (rollback-de-rollback), restaurando o estado exato de event_seq=4."
  },
  "rollback_receipt": {
    "status": "OK",
    "event_seq": 8,
    "parent_event_seq": 4,
    "head_event_seq": 8,
    "epoch_id": 3,
    "active_path_rule": "FOLLOW_PARENT_POINTERS_TO_ROOT",
    "active_domain_event_seqs": [1, 2, 3, 4],
    "history_deleted": false,
    "prev_audit_sha256": "<PREV_AUDIT_SHA256_PLACEHOLDER>",
    "event_sha256": "<EVENT_SHA256_PLACEHOLDER>",
    "state_projection_sha256": "<STATE_PROJECTION_SHA256_PLACEHOLDER>",
    "wal_backup_requirement": "sqlite3.Connection.backup() ou PRAGMA wal_checkpoint(TRUNCATE) + close"
  }
}
```

---

## 4. Taxonomia de Erros (`ThothError`)

| Código | Significado | Ação Obrigatória |
|---|---|---|
| `THOTH-ERR-SCHEMA-400` | Violação de schema, dimensão física incompatível em `NUMERIC_INTERVAL`, `UNDERCUTS` sem alvo válido ou `NESTED_UNDERCUT_UNSUPPORTED_IN_V01` | Rejeita imediatamente sem mutação de estado. |
| `THOTH-ERR-VERSION-400` | `contract_version` incompatível ou não negociada | Aborta chamada sem fallback silencioso. |
| `THOTH-ERR-AUTH-401` | Falha na autenticação do chamador ou na `decision_attestation` emitida pelo Cognitive | Bloqueia escrita na `MemoryWritePolicy`, registra alerta de segurança. |
| `THOTH-ERR-POLICY-403` | Violação de `P-MEM-01` (ex.: tentativa de promover proposta em quarentena a fato) | Bloqueia escrita, registra `SECURITY_BLOCK`. |
| `THOTH-ERR-TIMEOUT-408` | Estouro de `timeout_ms` | Fail-closed: nunca presume aprovação cognitiva. |
| `THOTH-ERR-IDEMPOTENCY-409` | Mesmo `idempotency_key` com hash de `payload` divergente | Rejeita para impedir corrupção silenciosa. |
| `THOTH-ERR-CYCLE-422` | Ciclo positivo de justificativa sem evidência base | Rejeita derivação (`BLOCKED_CYCLE`). |
| `THOTH-ERR-INTEGRITY-500` | Quebra da cadeia SHA-256 ou falha de restauração SQLite WAL | Coloca Memória em `read-only` de emergência. |
| `THOTH-ERR-NEURAL-UNAVAILABLE-503` | `THOTH NEURAL` indisponível ou OOM | Degrada para Cognitive-Only ou erro explícito. |
