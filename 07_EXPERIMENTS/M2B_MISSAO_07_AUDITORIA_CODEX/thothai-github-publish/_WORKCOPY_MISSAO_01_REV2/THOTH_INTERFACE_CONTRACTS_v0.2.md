# THOTH_INTERFACE_CONTRACTS_v0.2 — Contratos Versionados Revisados (0.2.0-draft)

**Projeto:** THOTH.ai  
**Versão dos Contratos:** `0.2.0-draft` (Proposta revisada pós-Parecer Independente v0.1 — **não aprovada; sem código implementado**)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV2/THOTH_INTERFACE_CONTRACTS_v0.2.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/THOTH_INTERFACE_CONTRACTS_v0.1.md` `(FATO DA PASTA)`

---

## 1. Registro de Alterações (`v0.1` → `v0.2`)

| Item do Parecer | Mudança Realizada em `v0.2` | Justificativa |
|---|---|---|
| **§8.1** | Substituídos todos os hashes reais de conteúdo vazio (`e3b0c442...`) e `"test"` (`9f86d081...`) por placeholders explicitamente inválidos (`<CHECKPOINT_SHA256_PLACEHOLDER>`, etc.). | Impedir que exemplos normativos pareçam artefatos reais existentes. |
| **§8.2 & §4.2** | Adicionados `target_evidence_id` e `target_justification_id` no esquema normativo de `Evidence` e incluído exemplo concreto de `UNDERCUTS` (`ev-E5` atacando `ev-E2`). | Tornar o derrotador `UNDERCUTS` representável, validável e auditável. |
| **§8.3** | Resolvida a contradição entre compatibilidade `MINOR` e `additionalProperties: false` via **negociação explícita de schema por `contract_version`** + bloco opcional `"extensions"` versionado (com teste obrigatório entre produtor/consumidor de versões distintas). | Schema com `additionalProperties: false` rejeita campos novos no nível raiz; compatibilidade minor precisa de mecanismo explícito e testável. |
| **§8.4** | Introduzida **autenticação e verificação independente** na `MemoryWritePolicy`: proibido confiar apenas em strings `actor` ou `validation_decision_id` enviadas pelo chamador; exigida `decision_attestation` emitida pelo `THOTH COGNITIVE` e verificada independentemente. | Validação de forma (Pydantic/JSON Schema) não garante identidade nem autorização. |
| **§8.5** | **Adaptador Estruturado desacoplado em componente e contrato próprios (`thoth.adapter@0.2.0`).** Removidos `adapter_config` e `claim_candidates` de `NeuralRequest`/`NeuralProposal`. | Impedir que extração determinística pareça capacidade intrínseca do `THOTH NEURAL`. |
| **§4.1, §4.3 & §7** | Atualizados `ValidationDecision`, `OrchestratorResponse` e `MemoryRollback` para refletir `raw_fde_value` separado de `quarantine_state`/`decision_status`, `Conflict.status = OPEN` separado de abstenção de consulta, e `annulled_seq_range`/`epoch_id` no rollback. | Alinhamento estrito com `THOTH_COGNITIVE_DESIGN_v0.2.md`. |

---

## 2. Fluxo de Interação Atualizado (Com Adaptador Separado e Autenticação de Escrita) `(PROPOSTA)`

```mermaid
sequenceDiagram
    autonumber
    actor User as Operador / Cliente
    participant Orch as Orchestrator (0.2.0)
    participant Neu as THOTH NEURAL (Puro)
    participant Adp as THOTH ADAPTER (Separado)
    participant Cog as THOTH COGNITIVE (Positivo v0.1)
    participant Pol as MemoryWritePolicy (Autenticada)
    participant Mem as MEMORY (SQLite Local)

    User->>Orch: Query (request_id, idempotency_key)
    Orch->>Mem: Read-only contexto verificado + grava Memória de Trabalho (TTL)
    Orch->>Neu: NeuralRequest (somente prompt/params de geração)
    Neu-->>Orch: NeuralProposal (raw_text, logprobs, quarantine_state=UNVERIFIED_PROPOSAL)
    Orch->>Adp: AdapterRequest (proposal_id, raw_text, allowed_predicates)
    Adp-->>Orch: AdapterExtractionResult (claim_candidates[], adapter_version, adapter_code_sha256)
    Orch->>Cog: CognitiveEvalRequest (proposal_ref + adapter_result + external_evidences[])
    Cog-->>Orch: ValidationDecision (raw_fde_value, quarantine_state, decision_status, decision_attestation)
    alt semantic_write_permitted == true
        Orch->>Pol: MemoryWriteRequest (validation_decision_id + decision_attestation)
        Pol->>Pol: Autentica chamador + verifica HMAC/store interno do Cognitive + política P-MEM-01
        Pol->>Mem: Commit append-only no event_log (SQLite local)
        Mem-->>Pol: MemoryWriteReceipt (event_seq, epoch_id, hashes)
        Pol-->>Orch: WRITE_COMMITTED
    else semantic_write_permitted == false
        Note over Orch,Mem: Escrita na Memória Semântica bloqueada; resposta rotula quarentena/abstenção
    end
    Orch-->>User: OrchestratorResponse (validados / quarentena / conflitos OPEN / abstenções)
```

---

## 3. Envelope Comum, Versionamento e Compatibilidade (`§8.3`) `(PROPOSTA)`

### 3.1 Regras de Compatibilidade SemVer Sem Contradição
- **Nível raiz de cada versão (`additionalProperties: false`):** cada versão de contrato (`0.2.0`, `0.2.1`, `0.3.0`) corresponde a um JSON Schema registrado explicitamente no repositório de contratos (`schemas/v0.2.0/`, `schemas/v0.2.1/`).
- **Negociação explícita de versão:** produtor e consumidor declaram `supported_contract_versions` (ou selecionam o schema exato indicado em `envelope.contract_version`).
- **Extensões compatíveis em `MINOR`:** campos opcionais introduzidos em atualizações `MINOR` dentro da mesma `MAJOR` residem no objeto opcional **`"extensions": { "<namespace>": { ... } }`** (validado como objeto de chaves versionadas, ignorável por consumidores mais antigos da mesma `MAJOR` que não entendam o namespace) — **e** toda alegação de compatibilidade `MINOR` exige teste automatizado produtor(`0.2.1`) → consumidor(`0.2.0`) na suíte de contratos (`EXP-I3`).

```json
{
  "envelope": {
    "contract_version": "0.2.0",
    "request_id": "req-550e8400-e29b-41d4-a716-446655440000",
    "idempotency_key": "idem-req-550e8400",
    "trace_parent_id": "trace-0001",
    "source_component": "thoth.orchestrator@0.2.0",
    "target_component": "thoth.neural@0.2.0",
    "timestamp_utc": "2026-12-07T18:00:00.000Z",
    "timeout_ms": 10000
  },
  "extensions": {}
}
```

---

## 4. Contratos Concretos Revisados (Placeholders Explícitos — Zero Hashes Falsos) `(PROPOSTA)`

### 4.1 Contrato 1 — `Orchestrator → THOTH NEURAL` (Geração Estatística Pura — Sem Adaptador!)

#### Entrada (`NeuralRequest`)
```json
{
  "envelope": {
    "contract_version": "0.2.0",
    "request_id": "req-2001",
    "idempotency_key": "idem-neu-2001",
    "source_component": "thoth.orchestrator@0.2.0",
    "target_component": "thoth.neural@0.2.0",
    "timestamp_utc": "2026-12-07T18:05:00.000Z",
    "timeout_ms": 10000
  },
  "payload": {
    "task_mode": "CAUSAL_TEXT_CONTINUATION",
    "prompt_text": "Contexto: Reator_1 opera a 420K. Continuacao:",
    "generation_config": {
      "max_new_tokens": 64,
      "temperature": 0.0,
      "top_k": 1,
      "seed": 42,
      "return_token_logprobs": true
    }
  },
  "extensions": {}
}
```

#### Saída (`NeuralProposal`)
```json
{
  "envelope": {
    "contract_version": "0.2.0",
    "request_id": "req-2001",
    "idempotency_key": "idem-neu-2001",
    "source_component": "thoth.neural@0.2.0",
    "target_component": "thoth.orchestrator@0.2.0",
    "timestamp_utc": "2026-12-07T18:05:00.412Z",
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
      "text": "temperatura_alta(Reator_1) = true",
      "tokens_generated": 12,
      "mean_token_logprob": -0.482,
      "min_token_logprob": -1.310
    },
    "calibration": {
      "calibration_status": "UNCALIBRATED",
      "calibrated_confidence": null,
      "calibration_dataset_id": null,
      "ece_measured": null,
      "note": "Logprobs brutos não constituem probabilidade calibrada de verdade factual."
    }
  },
  "extensions": {}
}
```

---

### 4.2 Contrato 2 — `Orchestrator → THOTH ADAPTER` (Componente Independente — §8.5)

#### Entrada (`AdapterRequest`)
```json
{
  "envelope": {
    "contract_version": "0.2.0",
    "request_id": "req-2001",
    "idempotency_key": "idem-adp-2001",
    "source_component": "thoth.orchestrator@0.2.0",
    "target_component": "thoth.adapter@0.2.0",
    "timestamp_utc": "2026-12-07T18:05:00.420Z",
    "timeout_ms": 2000
  },
  "payload": {
    "source_proposal_id": "prop-77a1c0",
    "raw_text": "temperatura_alta(Reator_1) = true",
    "allowed_predicates": ["temperatura_alta", "ativar_resfriamento"],
    "default_scope": {
      "domain": "planta_piloto",
      "valid_from": "2026-12-07T18:00:00Z",
      "valid_to": null,
      "qualifiers": {}
    }
  },
  "extensions": {}
}
```

#### Saída (`AdapterExtractionResult`)
```json
{
  "envelope": {
    "contract_version": "0.2.0",
    "request_id": "req-2001",
    "idempotency_key": "idem-adp-2001",
    "source_component": "thoth.adapter@0.2.0",
    "target_component": "thoth.orchestrator@0.2.0",
    "timestamp_utc": "2026-12-07T18:05:00.425Z",
    "timeout_ms": 2000
  },
  "status": "OK",
  "payload": {
    "adapter_provenance": {
      "adapter_id": "deterministic_triple_parser",
      "adapter_version": "0.2.0",
      "adapter_code_sha256": "<ADAPTER_CODE_SHA256_PLACEHOLDER>",
      "extraction_method": "DETERMINISTIC_PARSER"
    },
    "source_proposal_id": "prop-77a1c0",
    "quarantine_state": "UNVERIFIED_PROPOSAL",
    "extraction_status": "PARSED_CANDIDATE",
    "extraction_warnings": [],
    "claim_candidates": [
      {
        "candidate_id": "cand-01",
        "subject_id": "Reator_1",
        "predicate_id": "temperatura_alta",
        "object_value": "true",
        "value_domain_type": "BOOLEAN",
        "polarity": "AFFIRM",
        "scope": {
          "domain": "planta_piloto",
          "valid_from": "2026-12-07T18:00:00Z",
          "valid_to": null,
          "qualifiers": {}
        }
      }
    ]
  },
  "extensions": {}
}
```

---

### 4.3 Contrato 3 — `Evidence` com Alvo de `UNDERCUTS` (§4.2 & §8.2) e `ValidationDecision` (§4.1, §4.3, §8.4)

#### Exemplo Normativo de `Evidence` (`stance = "UNDERCUTS"`, atacando `ev-E2`)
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
    "valid_to": null,
    "qualifiers": {}
  },
  "method": "calibration_log_audit",
  "excerpt_or_payload_hash": "<EVIDENCE_PAYLOAD_SHA256_PLACEHOLDER>",
  "rationale": "Log de diagnóstico primário comprovou falha de calibração no Sensor_B no instante da leitura ev-E2.",
  "status": "ACTIVE",
  "created_at_utc": "2026-12-07T18:05:30.000Z"
}
```

#### Saída `ValidationDecision` (Caso A: Proposta neural em quarentena — `raw_fde_value` separado de `quarantine_state` e `decision_status`)
```json
{
  "envelope": {
    "contract_version": "0.2.0",
    "request_id": "req-2001",
    "idempotency_key": "idem-cog-2001",
    "source_component": "thoth.cognitive@0.2.0",
    "target_component": "thoth.orchestrator@0.2.0",
    "timestamp_utc": "2026-12-07T18:05:00.460Z",
    "timeout_ms": 5000
  },
  "status": "OK",
  "payload": {
    "validation_decision_id": "val-9012a",
    "engine_version": "thoth-cognitive-positive-fde-0.2.0",
    "rule_bundle_version": "positive-rules-v0.1.0",
    "decision_attestation": {
      "issuer_component": "thoth.cognitive@0.2.0",
      "issued_at_utc": "2026-12-07T18:05:00.460Z",
      "expires_at_utc": "2026-12-07T18:06:00.460Z",
      "canonical_payload_sha256": "<VALIDATION_PAYLOAD_SHA256_PLACEHOLDER>",
      "attestation_mac": "<INTERNAL_HMAC_CAPABILITY_PLACEHOLDER>"
    },
    "evaluations": [
      {
        "candidate_id": "cand-01",
        "proposition_key": "Reator_1::temperatura_alta::<SCOPE_HASH_PLACEHOLDER>",
        "raw_fde_value": "N",
        "evidence_state": "NO_EVIDENCE",
        "quarantine_state": "UNVERIFIED_PROPOSAL",
        "preferred_hypothesis": null,
        "decision_status": "QUARANTINED_PROPOSAL",
        "semantic_write_permitted": false,
        "open_conflict_ids": [],
        "justifications": [],
        "missing_discriminating_evidence": [
          "Requer ao menos uma Evidence ACTIVE de fonte independente (reliability_tier != TIER_0_PROPOSAL_QUARANTINE)."
        ]
      }
    ]
  },
  "extensions": {}
}
```

#### Saída `ValidationDecision` (Caso B: Conflito Aberto Não Identificável — `Conflict.status = OPEN` separado de `QueryDecision = ABSTAINED_UNIDENTIFIABLE`)
```json
{
  "validation_decision_id": "val-9015c",
  "evaluations": [
    {
      "proposition_key": "Doc_X::autor_documento::<SCOPE_HASH_PLACEHOLDER>",
      "raw_fde_value": "B",
      "evidence_state": "BOTH_ACTIVE",
      "quarantine_state": "NONE",
      "preferred_hypothesis": null,
      "decision_status": "ABSTAINED_UNIDENTIFIABLE",
      "semantic_write_permitted": false,
      "open_conflicts": [
        {
          "conflict_id": "conf-K2",
          "status": "OPEN",
          "conflicting_claim_ids": ["claim-A", "claim-B"]
        }
      ],
      "missing_discriminating_evidence": [
        "Necessária evidência primária ou invalidação formal (UNDERCUTS / RETRACTION_NOTICE) de uma das evidências ativas."
      ]
    }
  ]
}
```

---

### 4.4 Contrato 4 — `Orchestrator → MEMORY` (Escrita Autenticada §8.4 e Rollback Formal §7)

#### Regras de Autenticação e Autorização na `MemoryWritePolicy` (§8.4)
A `MemoryWritePolicy` **nunca** confia isoladamente em strings `actor` ou `validation_decision_id` no JSON do chamador. Antes de gravar na Memória Semântica, executa obrigatoriamente 4 verificações independentes:
1. **Identidade autenticada do chamador:** validação de credencial/capability interna da fronteira de processo (rejeita com `THOTH-ERR-AUTH-401` se ausente ou inválida).
2. **Verificação criptográfica/direta da decisão cognitiva:** valida `decision_attestation.attestation_mac` (HMAC-SHA256 com segredo compartilhado exclusivamente entre `THOTH COGNITIVE` e `MemoryWritePolicy`, ou consulta direta ao registro imutável emitido pelo Cognitive) e confirma que `canonical_payload_sha256` corresponde exatamente às entidades solicitadas e não expirou (`expires_at_utc`).
3. **Verificação da política `P-MEM-01`:** confirma `semantic_write_permitted == true`, presença de `Source` não-quarentenada (`reliability_tier != TIER_0_PROPOSAL_QUARANTINE`) e que nenhum `Claim` promovido a fato possui `quarantine_state == UNVERIFIED_PROPOSAL`.
4. **Idempotência:** consulta `idempotency_ledger` usando `idempotency_key` + hash estritamente do `payload` (excluindo `timestamp_utc` do envelope).

#### Requisição e Recibo de Escrita (`MemoryWriteRequest` / `MemoryWriteReceipt`)
```json
{
  "request": {
    "envelope": {
      "contract_version": "0.2.0",
      "request_id": "req-2002",
      "idempotency_key": "idem-mem-2002",
      "source_component": "thoth.orchestrator@0.2.0",
      "target_component": "thoth.memory@0.2.0",
      "timestamp_utc": "2026-12-07T18:06:00.000Z",
      "timeout_ms": 3000
    },
    "payload": {
      "target_layer": "SEMANTIC",
      "write_policy_id": "P-MEM-01@0.2.0",
      "validation_decision_id": "val-9013b",
      "decision_attestation": {
        "issuer_component": "thoth.cognitive@0.2.0",
        "issued_at_utc": "2026-12-07T18:05:59.900Z",
        "expires_at_utc": "2026-12-07T18:06:59.900Z",
        "canonical_payload_sha256": "<VALIDATION_PAYLOAD_SHA256_PLACEHOLDER>",
        "attestation_mac": "<INTERNAL_HMAC_CAPABILITY_PLACEHOLDER>"
      },
      "operation": "APPEND_REVISION_EVENT",
      "revision_event": {
        "event_type": "EVIDENCE_UNDERCUT",
        "trigger_evidence_id": "ev-E5",
        "affected_claim_ids": ["claim-C1", "claim-C2", "claim-C_der"],
        "rationale": "ev-E5 (UNDERCUTS target_evidence_id=ev-E2) invalidou evidência contrária; raw_fde_value transitou de B para T."
      }
    },
    "extensions": {}
  },
  "receipt": {
    "status": "OK",
    "write_policy_verdict": "APPROVED",
    "attestation_verified": true,
    "committed": true,
    "idempotent_replay": false,
    "event_seq": 4,
    "epoch_id": 1,
    "prev_event_sha256": "<PREV_EVENT_SHA256_PLACEHOLDER>",
    "event_sha256": "<EVENT_SHA256_PLACEHOLDER>",
    "state_projection_sha256": "<STATE_PROJECTION_SHA256_PLACEHOLDER>"
  }
}
```

#### Contrato de Rollback Formal com Época e Intervalo Anulado (§7)
```json
{
  "request": {
    "operation": "ROLLBACK_TO_EVENT_SEQ",
    "target_event_seq": 2,
    "authorized_principal_token": "<OWNER_AUTH_TOKEN_PLACEHOLDER>",
    "reason": "Auditoria identificou erro no certificado de diagnóstico da fonte S4."
  },
  "receipt": {
    "status": "OK",
    "compensating_event_seq": 5,
    "annulled_seq_range": [3, 4],
    "new_epoch_id": 2,
    "restored_to_event_seq": 2,
    "history_deleted": false,
    "future_events_projection_rule": "REPLAY_NON_ANNULLED_ONLY",
    "restored_state_sha256_matches_original_seq_2": true,
    "backup_procedure_note": "Persistência no Drive exige sqlite3.Connection.backup() ou wal_checkpoint(TRUNCATE) + close."
  }
}
```

---

### 4.5 Taxonomia Atualizada de Erros (`ThothError`)

```json
{
  "envelope": {
    "contract_version": "0.2.0",
    "request_id": "req-2099",
    "idempotency_key": "idem-mem-2099",
    "source_component": "thoth.memory@0.2.0",
    "target_component": "thoth.orchestrator@0.2.0",
    "timestamp_utc": "2026-12-07T18:10:00.005Z",
    "timeout_ms": 3000
  },
  "status": "ERROR",
  "error": {
    "code": "THOTH-ERR-AUTH-401",
    "category": "AUTHENTICATION_FAILED",
    "retryable": false,
    "message": "Attestation da decisão cognitiva ausente, expirada ou com assinatura inválida; escrita bloqueada.",
    "details": {
      "policy_id": "P-MEM-01@0.2.0",
      "validation_decision_id": "val-forged-999"
    }
  },
  "extensions": {}
}
```

| Código | Significado | Ação Fail-Closed do Orquestrador |
|---|---|---|
| `THOTH-ERR-SCHEMA-400` | Violação de schema da versão negociada ou `UNDERCUTS` sem alvo válido | Rejeita imediatamente sem mutação de estado. |
| `THOTH-ERR-VERSION-400` | `contract_version` não suportada / incompatível | Aborta chamada sem fallback silencioso. |
| `THOTH-ERR-AUTH-401` | Falha na autenticação do chamador ou na `decision_attestation` do Cognitive | **Bloqueia escrita**, grava alerta de segurança. |
| `THOTH-ERR-POLICY-403` | Violação de `P-MEM-01` (ex.: tentativa de gravar proposta em quarentena como fato) | **Bloqueia escrita**, registra evento `SECURITY_BLOCK`. |
| `THOTH-ERR-TIMEOUT-408` | Estouro de `timeout_ms` | Fail-closed: nunca presume aprovação cognitiva; retorna erro/abstenção. |
| `THOTH-ERR-IDEMPOTENCY-409` | Mesmo `idempotency_key` com hash de payload distinto | Rejeita para impedir corrupção silenciosa. |
| `THOTH-ERR-CYCLE-422` | Ciclo de justificativa positiva detectado sem evidência base | Rejeita derivação (`BLOCKED_CYCLE`). |
| `THOTH-ERR-INTEGRITY-500` | Divergência na cadeia SHA-256 ou falha de restauração SQLite | Comuta Memória para `read-only` de emergência. |
| `THOTH-ERR-NEURAL-UNAVAILABLE-503` | `THOTH NEURAL` indisponível/OOM | Degrada para modo Cognitive-Only ou erro explícito. |
