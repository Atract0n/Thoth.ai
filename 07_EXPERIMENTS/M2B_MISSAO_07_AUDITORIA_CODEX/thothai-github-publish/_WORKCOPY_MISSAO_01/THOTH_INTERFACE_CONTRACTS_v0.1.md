# THOTH_INTERFACE_CONTRACTS_v0.1 — Contratos Versionados entre Neural, Cognitive, Memory e Orchestrator

**Projeto:** THOTH.ai  
**Versão dos Contratos:** `0.1.0` (Proposta normativa — pendente de revisão e aprovação)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01/THOTH_INTERFACE_CONTRACTS_v0.1.md`  
**Destino sugerido pós-aprovação:** `09_INTEGRATION_RUNTIME/contracts/THOTH_INTERFACE_CONTRACTS_v0.1.md` `(PROPOSTA)`

> **Regra de ouro arquitetural `(FATO DA PASTA: Carta §4.3; Spec §5, §6; Prompt §9)`:**  
> 1. `THOTH NEURAL` produz exclusivamente **propostas** (`NeuralProposal`), **nunca** fatos confirmados.  
> 2. `THOTH COGNITIVE` valida, classifica, detecta conflitos/ciclos e decide suporte ou abstenção (`ValidationDecision`).  
> 3. `MEMORY` (camada Semântica) **só aceita escrita** mediante autorização explícita da `MemoryWritePolicy`, com proveniência completa, trilha auditável e reversibilidade (`rollback`).  
> 4. `ORCHESTRATOR` medeia todas as chamadas, valida esquemas, aplica timeouts/idempotência e falha de forma segura (**fail-closed** → erro tipado ou abstenção, nunca promoção silenciosa).

---

## 1. Fluxo de Interação e Fronteiras de Responsabilidade `(PROPOSTA)`

```mermaid
sequenceDiagram
    autonumber
    actor User as Operador / Cliente
    participant Orch as Orchestrator (v0.1.0)
    participant MemW as Memory (Trabalho/Episódica)
    participant Neu as THOTH NEURAL + Adaptador
    participant Cog as THOTH COGNITIVE (FDE-JTMS-BR)
    participant Pol as MemoryWritePolicy
    participant MemS as Memory (Semântica / SQLite)

    User->>Orch: Query / Input (request_id, idempotency_key)
    Orch->>MemW: Registra contexto na Memória de Trabalho (TTL)
    Orch->>MemS: Consulta Claims/Sources relevantes (read-only)
    MemS-->>Orch: Contexto verificado + hashes
    Orch->>Neu: NeuralRequest (contract_version=0.1.0, timeout_ms)
    Neu-->>Orch: NeuralProposal (status=NAO_VERIFICADA, model_version, checkpoint_sha256)
    Orch->>MemW: Loga proposta bruta na Memória Episódica (append-only)
    Orch->>Cog: CognitiveEvalRequest (proposal + contexto + evidências externas se houver)
    Cog-->>Orch: ValidationDecision (classificação FDE, justificativas, conflitos, semantic_write_permitted)
    alt semantic_write_permitted == true E evidência independente válida
        Orch->>Pol: MemoryWriteRequest (validation_decision_id, provenance)
        Pol->>Pol: Valida política P-MEM-01 + idempotência + SHA-256
        Pol->>MemS: Commit append-only no event_log + projeção
        MemS-->>Pol: MemoryWriteReceipt (event_seq, event_sha256)
        Pol-->>Orch: WRITE_COMMITTED
    else semantic_write_permitted == false (ex.: apenas proposta neural sem evidência)
        Orch->>Pol: (Opcional) Teste de barreira -> Política rejeita (THOTH-ERR-POLICY-403)
        Note over Orch,MemS: Nenhuma escrita na Memória Semântica; apenas log episódico
    end
    Orch->>MemW: Grava decisão final na Memória Episódica
    Orch-->>User: OrchestratorResponse (validados vs. hipóteses vs. conflitos vs. abstenções)
```

### 1.1 Matriz de Limites de Responsabilidade

| Operação | `Orchestrator` | `THOTH NEURAL` | `THOTH COGNITIVE` | `MEMORY` |
|---|---|---|---|---|
| Validar contrato JSON/Pydantic | **Obrigatório (entrada/saída)** | Valida entrada | Valida entrada | Valida entrada |
| Gerar texto/logprobs estatísticos | Não | **Exclusivo** | Não | Não |
| Classificar afirmação (`SUSTENTADA`..`NAO_VERIFICADA`) | Não | **Proibido** | **Exclusivo** | Não |
| Abrir/resolver `Conflict` ou disparar `RevisionEvent` | Não | **Proibido** | **Exclusivo** | Persiste após política |
| Escrever na Memória Semântica | Solicita via `MemoryWriteRequest` | **Estritamente proibido** | Autoriza via `ValidationDecision` | **Executa somente após `MemoryWritePolicy`** |
| Executar `Rollback` | Encaminha comando autorizado | **Proibido** | Reprojeta/valida estado alvo | **Executa e grava evento compensatório** |

---

## 2. Envelope Comum e Regras de Versionamento `(PROPOSTA)`

Todas as mensagens entre módulos usam um envelope padrão validado por **Pydantic v2 / JSON Schema Draft 2020-12** com `additionalProperties: false` (campos desconhecidos são rejeitados em v0.1 para evitar acoplamento silencioso).

```json
{
  "envelope": {
    "contract_version": "0.1.0",
    "request_id": "req-550e8400-e29b-41d4-a716-446655440000",
    "idempotency_key": "idem-9f86d081884c7d659a2feaa0c55ad015",
    "trace_parent_id": "trace-0001",
    "source_component": "thoth.orchestrator@0.1.0",
    "target_component": "thoth.neural@0.1.0",
    "timestamp_utc": "2026-12-07T18:00:00.000Z",
    "timeout_ms": 15000
  }
}
```

### 2.1 Política de Versionamento e Compatibilidade Futura (SemVer)
- Formato `MAJOR.MINOR.PATCH` (ex.: `0.1.0`):
  - **PATCH (`0.1.x`):** correções de documentação ou validações de erro que não alteram campos nem tipos.
  - **MINOR (`0.x.0`):** adição exclusivamente de campos **opcionais com valor padrão explícito**; clientes/consumidores da mesma versão `MAJOR` devem continuar operando.
  - **MAJOR (`x.0.0`):** remoção/renomeação de campos, alteração de enums semânticos ou mudança de invariantes; exige período de depreciação ou migração explícita de adaptadores.
- Em qualquer chamada, se `contract_version` do emissor tiver `MAJOR` incompatível com o receptor, o receptor rejeita imediatamente com `THOTH-ERR-VERSION-400`.

---

## 3. Contratos Concretos (Exemplos JSON Normativos) `(PROPOSTA)`

### 3.1 Contrato 1 — `Orchestrator → THOTH NEURAL` (`NeuralRequest` & `NeuralProposal`)

#### Entrada (`NeuralRequest`)
```json
{
  "envelope": {
    "contract_version": "0.1.0",
    "request_id": "req-1001",
    "idempotency_key": "idem-neu-1001",
    "source_component": "thoth.orchestrator@0.1.0",
    "target_component": "thoth.neural@0.1.0",
    "timestamp_utc": "2026-12-07T18:05:00.000Z",
    "timeout_ms": 10000
  },
  "payload": {
    "task_mode": "CONTINUATION_WITH_CONTROLLED_ADAPTER",
    "prompt_text": "Contexto verificado: [S1] Reator_1 opera a 420K. Pergunta: Qual o estado termico?",
    "generation_config": {
      "max_new_tokens": 64,
      "temperature": 0.0,
      "top_k": 1,
      "seed": 42,
      "return_token_logprobs": true
    },
    "adapter_config": {
      "adapter_id": "deterministic_triple_extractor_v0.1",
      "allowed_predicates": ["temperatura_alta", "ativar_resfriamento", "estado_operacao"]
    }
  }
}
```

#### Saída (`NeuralProposal`)
```json
{
  "envelope": {
    "contract_version": "0.1.0",
    "request_id": "req-1001",
    "idempotency_key": "idem-neu-1001",
    "source_component": "thoth.neural@0.1.0",
    "target_component": "thoth.orchestrator@0.1.0",
    "timestamp_utc": "2026-12-07T18:05:00.412Z",
    "timeout_ms": 10000
  },
  "status": "OK",
  "payload": {
    "proposal_id": "prop-77a1c0",
    "epistemic_warning": "PROPOSAL_ONLY_NOT_VALIDATED_FACT",
    "initial_epistemic_status": "NAO_VERIFICADA",
    "provenance": {
      "model_name": "thoth-gpt-modern-small",
      "model_version": "0.1.0-rc1",
      "checkpoint_id": "ckpt_step_009800",
      "checkpoint_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
      "tokenizer_version": "sp-ptbr-16k-v0.1",
      "tokenizer_sha256": "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08",
      "device_executed": "NVIDIA Tesla T4 (sm_75)",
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
      "note": "Logprobs brutos não são probabilidades calibradas de verdade factual."
    },
    "adapter_provenance": {
      "adapter_id": "deterministic_triple_extractor_v0.1",
      "extraction_status": "PARSED_CANDIDATE"
    },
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
        },
        "claimed_references": []
      }
    ]
  }
}
```
> **Nota crítica (`D-017`):** o campo `calibration.calibrated_confidence` é **explicitamente `null`** enquanto `calibration_status == "UNCALIBRATED"`. O contrato impede fabricar percentuais fictícios de confiança.

---

### 3.2 Contrato 2 — `Orchestrator → THOTH COGNITIVE` (`CognitiveEvalRequest` & `ValidationDecision`)

#### Entrada (`CognitiveEvalRequest`)
```json
{
  "envelope": {
    "contract_version": "0.1.0",
    "request_id": "req-1001",
    "idempotency_key": "idem-cog-1001",
    "source_component": "thoth.orchestrator@0.1.0",
    "target_component": "thoth.cognitive@0.1.0",
    "timestamp_utc": "2026-12-07T18:05:00.450Z",
    "timeout_ms": 5000
  },
  "payload": {
    "operation": "VALIDATE_NEURAL_PROPOSAL",
    "proposal_id": "prop-77a1c0",
    "proposal_source": {
      "source_id": "src-neural-thoth-gpt-small-0.1.0",
      "source_type": "NEURAL_PROPOSAL",
      "reliability_tier": "TIER_0_PROPOSAL_QUARANTINE",
      "checkpoint_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    },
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
    ],
    "attached_external_evidences": []
  }
}
```

#### Saída (`ValidationDecision` — caso 1: proposta neural sem evidência externa, bloqueada para escrita semântica)
```json
{
  "envelope": {
    "contract_version": "0.1.0",
    "request_id": "req-1001",
    "idempotency_key": "idem-cog-1001",
    "source_component": "thoth.cognitive@0.1.0",
    "target_component": "thoth.orchestrator@0.1.0",
    "timestamp_utc": "2026-12-07T18:05:00.478Z",
    "timeout_ms": 5000
  },
  "status": "OK",
  "payload": {
    "validation_decision_id": "val-9012a",
    "engine_version": "thoth-cognitive-fde-jtms-0.1.0",
    "rule_bundle_version": "rules-v0.1.0",
    "revision_policy_id": "P-REV-01@0.1.0",
    "evaluations": [
      {
        "candidate_id": "cand-01",
        "matched_existing_claim_ids": [],
        "fde_value": "N_Q",
        "epistemic_status": "NAO_VERIFICADA",
        "semantic_write_permitted": false,
        "episodic_log_permitted": true,
        "abstention_required": true,
        "abstention_reason": "NO_INDEPENDENT_EVIDENCE_FOR_NEURAL_PROPOSAL",
        "justifications": [],
        "conflicts_detected": [],
        "cycles_blocked": [],
        "required_discriminating_evidence": "Requer ao menos uma Evidence ativa de fonte independente (TIER_1 ou TIER_2) para promover de NAO_VERIFICADA."
      }
    ]
  }
}
```

---

### 3.3 Contrato 3 — `Orchestrator → MEMORY` (`MemoryWriteRequest`, `MemoryWriteReceipt` e `Rollback`)

#### Requisição de Escrita (`MemoryWriteRequest`)
```json
{
  "envelope": {
    "contract_version": "0.1.0",
    "request_id": "req-1002",
    "idempotency_key": "idem-mem-1002",
    "source_component": "thoth.orchestrator@0.1.0",
    "target_component": "thoth.memory@0.1.0",
    "timestamp_utc": "2026-12-07T18:06:00.000Z",
    "timeout_ms": 3000
  },
  "payload": {
    "target_layer": "SEMANTIC",
    "write_policy_id": "P-MEM-01@0.1.0",
    "validation_decision_id": "val-9013b",
    "actor": "thoth.cognitive@0.1.0",
    "operation": "APPEND_REVISION_EVENT",
    "entities_to_append": {
      "sources": [],
      "claims": ["claim-C1"],
      "evidences": ["ev-E4", "ev-E5"],
      "justifications": ["just-J1"],
      "conflicts": ["conf-K1"],
      "inferences": ["inf-I1"]
    },
    "revision_event": {
      "event_type": "CONFLICT_RESOLVED",
      "trigger_evidence_id": "ev-E4",
      "affected_claim_ids": ["claim-C1", "claim-C2", "claim-C_der"],
      "rationale": "Evidência primária E4 (HIGH_PRIMARY) apoia C1 e E5 (UNDERCUTS) invalida E2."
    }
  }
}
```

#### Recibo de Escrita (`MemoryWriteReceipt`)
```json
{
  "envelope": {
    "contract_version": "0.1.0",
    "request_id": "req-1002",
    "idempotency_key": "idem-mem-1002",
    "source_component": "thoth.memory@0.1.0",
    "target_component": "thoth.orchestrator@0.1.0",
    "timestamp_utc": "2026-12-07T18:06:00.014Z",
    "timeout_ms": 3000
  },
  "status": "OK",
  "payload": {
    "write_policy_verdict": "APPROVED",
    "committed": true,
    "idempotent_replay": false,
    "event_seq": 4,
    "prev_event_sha256": "a4d2...019f",
    "event_sha256": "7b81...44ce",
    "state_projection_sha256": "2c90...88aa",
    "rollback_supported": true
  }
}
```

#### Contrato de Rollback (`MemoryRollbackRequest` → `MemoryRollbackReceipt`)
```json
{
  "request": {
    "operation": "ROLLBACK_TO_EVENT_SEQ",
    "target_event_seq": 2,
    "authorized_actor": "human.owner",
    "reason": "Auditoria identificou invalidade no certificado da fonte S4."
  },
  "receipt": {
    "status": "OK",
    "compensating_event_seq": 5,
    "restored_to_event_seq": 2,
    "history_deleted": false,
    "restored_state_sha256_matches_original_seq_2": true
  }
}
```

---

### 3.4 Contrato 4 — Resposta Externa do Orquestrador (`OrchestratorResponse`)
A resposta final **separa fisicamente em arrays distintos** o que está sustentado, o que é mera hipótese neural não verificada, o que está em conflito aberto e o que exigiu abstenção — impedindo que a UI ou o usuário confunda geração neural com fato validado `(PROPOSTA)`:

```json
{
  "contract_version": "0.1.0",
  "request_id": "req-1001",
  "overall_outcome": "ABSTAINED_WITH_UNVERIFIED_HYPOTHESIS",
  "validated_conclusions": [],
  "unverified_hypotheses": [
    {
      "proposal_id": "prop-77a1c0",
      "text": "temperatura_alta(Reator_1) = true",
      "epistemic_status": "NAO_VERIFICADA",
      "source_model": "thoth-gpt-modern-small@0.1.0-rc1",
      "calibration_status": "UNCALIBRATED",
      "warning": "Proposta gerada por modelo neural sem validação evidencial independente; NÃO gravada na Memória Semântica."
    }
  ],
  "open_conflicts": [],
  "abstentions": [
    {
      "proposition_key": "Reator_1::temperatura_alta::planta_piloto",
      "reason_code": "NO_INDEPENDENT_EVIDENCE_FOR_NEURAL_PROPOSAL",
      "explanation": "Nenhuma fonte independente corrobora a proposta neural."
    }
  ],
  "provenance_summary": {
    "episodic_event_seq": 17,
    "semantic_event_seq": 4,
    "semantic_memory_mutated": false
  }
}
```

---

### 3.5 Contrato 5 — Estrutura Padronizada de Erro (`ThothError`)

```json
{
  "envelope": {
    "contract_version": "0.1.0",
    "request_id": "req-1009",
    "idempotency_key": "idem-mem-1009",
    "source_component": "thoth.memory@0.1.0",
    "target_component": "thoth.orchestrator@0.1.0",
    "timestamp_utc": "2026-12-07T18:10:00.005Z"
  },
  "status": "ERROR",
  "error": {
    "code": "THOTH-ERR-POLICY-403",
    "category": "POLICY_VIOLATION",
    "retryable": false,
    "message": "Escrita na Memória Semântica negada: proposta neural com status NAO_VERIFICADA não pode ser persistida como fato.",
    "details": {
      "policy_id": "P-MEM-01@0.1.0",
      "proposal_id": "prop-77a1c0",
      "semantic_write_permitted": false
    }
  }
}
```

| Código de Erro | Significado | Retentável? | Comportamento Obrigatório do Orquestrador |
|---|---|---|---|
| `THOTH-ERR-SCHEMA-400` | Violação de JSON Schema / Pydantic / campo extra ou faltante | Não | Rejeita imediatamente, loga na Memória Episódica, retorna erro explícito. |
| `THOTH-ERR-VERSION-400` | Incompatibilidade de `MAJOR` em `contract_version` | Não | Aborta chamada sem mutação de estado. |
| `THOTH-ERR-POLICY-403` | Tentativa de escrita semântica sem validação ou com proposta neural em quarentena | Não | **Bloqueia escrita**, registra evento de auditoria de segurança (`SECURITY_BLOCK`). |
| `THOTH-ERR-TIMEOUT-408` | Estouro de `timeout_ms` no Neural, Cognitive ou Memory | Sim (com mesmo `idempotency_key`, máx. 1 retry em leitura) | **Fail-closed:** nunca presume aprovação em caso de timeout do Cognitive ou Memory; retorna abstenção/erro. |
| `THOTH-ERR-IDEMPOTENCY-409` | Mesmo `idempotency_key` reutilizado com payload de hash diferente | Não | Rejeita para impedir corrupção silenciosa. |
| `THOTH-ERR-CYCLE-422` | Tentativa de inserir justificativa que gera dependência circular sem base | Não | Rejeita a inferência (`BLOCKED_CYCLE`) mantendo base intacta. |
| `THOTH-ERR-INTEGRITY-500` | Falha na verificação da cadeia SHA-256 do `event_log` ou checkpoint | Não | Coloca Memória em modo **read-only de emergência** e alerta operador. |
| `THOTH-ERR-NEURAL-UNAVAILABLE-503` | GPU/modelo neural indisponível ou OOM | Sim (backoff) | Degrada para modo **Cognitive-Only** (se consulta puder ser respondida só por Memória Semântica) ou retorna erro/abstenção explícita. |

---

## 4. Idempotência, Timeouts e Logging Estruturado `(PROPOSTA)`

1. **Idempotência rigorosa:** a camada `MEMORY` mantém tabela `idempotency_ledger(idempotency_key PRIMARY KEY, payload_sha256, receipt_json, created_at_utc)`. Se chegar nova chamada com o mesmo `idempotency_key` e mesmo `payload_sha256`, retorna o mesmo `MemoryWriteReceipt` com `idempotent_replay: true` sem duplicar `event_seq`. Se o `payload_sha256` diferir, retorna `THOTH-ERR-IDEMPOTENCY-409`.
2. **Timeouts padrão v0.1:** `THOTH NEURAL` = `10.000 ms` (ajustável para lotes), `THOTH COGNITIVE` = `5.000 ms`, `MEMORY` = `3.000 ms`.
3. **Logging estruturado e replay:** toda troca de mensagem é gravada em `09_INTEGRATION_RUNTIME/logs/runtime_YYYYMMDD.jsonl` (espelhada na Memória Episódica) contendo `request_id`, `contract_version`, componentes, versões, hashes de entrada/saída, latência, status e códigos de erro — permitindo o experimento de replay exato `EXP-I5`.
