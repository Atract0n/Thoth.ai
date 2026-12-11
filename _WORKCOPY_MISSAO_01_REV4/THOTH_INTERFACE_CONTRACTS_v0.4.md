# THOTH_INTERFACE_CONTRACTS_v0.4 — Contratos (`0.4.0-draft`), Protocolo `decision_attestation` e Política `P-MEM-01`

**Projeto:** THOTH.ai  
**Versão dos Contratos:** `0.4.0-draft` *(**especificação textual revisada — NÃO é contrato executável nem está congelada**; schemas JSON Schema executáveis, modelos Pydantic v2 e testes produtor/consumidor só serão criados e congelados no Marco `M1` após auditoria e aprovação em `M0`)*  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV4/THOTH_INTERFACE_CONTRACTS_v0.4.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/` (v0.1), `_WORKCOPY_MISSAO_01_REV2/` (v0.2) e `_WORKCOPY_MISSAO_01_REV3/` (v0.3) `(FATO DA PASTA)`

---

## 1. Registro de Alterações (`v0.3` → `v0.4` / REV4)

| Item da Auditoria REV3 | Mudança Realizada em `v0.4` | Justificativa |
|---|---|---|
| **S1 (`decision_attestation` operacional)** | Especificado protocolo completo de autenticação: algoritmo `HMAC-SHA256`, canonicalização **RFC 8785 (JCS)**, `key_id` com janela de rotação e lista de revogação, `audience = "thoth.memory.write_policy"`, vínculo criptográfico a `request_id` e `idempotency_key`, `nonce` single-use anti-replay, TTL 60 s, identidade do chamador e comportamento fail-closed. | Garantir segurança operacional completa antes de congelar contratos em `M1`. |
| **S1 (`P-MEM-01` completa)** | Incluída na Seção 3 a especificação operacional completa da política **`P-MEM-01`** cobrindo todas as 4 camadas de memória, tipos de dado, papéis de chamador, requisitos de evidência, veto de quarentena, revisão/rollback e imutabilidade procedural em v0.1. | Eliminar referência opaca a `P-MEM-01` nos códigos de erro. |
| **B1-R3, B4-R3, B4-R3a** | Atualizados exemplos JSON para usar **`PropositionSlice`** (`slices[]` temporais), **`Scope`** unificado (`domain`, `qualifiers`, `valid_from`, `valid_to`), `target_query_spec`, `slot_consistency_status` e `feasible_region_json`. | Alinhamento 1-para-1 com `THOTH_COGNITIVE_DESIGN_v0.4.md`. |
| **B2-R3** | Atualizado exemplo `ABSTAINED_UNIDENTIFIABLE` exigindo `query_target`, `admissibility_basis`, `observation_model_version`, `observation_set_sha256`, `divergent_witness_hypotheses` e `divergent_query_values`. | Vincular não-identificabilidade especificamente à resposta consultada. |
| **B3/B4-R3** | Removido `effective_status` escalar do contrato de `Evidence` (mantido apenas `intrinsic_status`; projeção efetiva vive nas fatias temporais `PropositionSlice`). | Refletir undercut segmentado temporalmente. |
| **B5-R3** | Separados explicitamente `parent_event_seq` (linhagem), `prev_global_event_sha256` (cadeia global `event_seq - 1`), `parent_state_event_sha256` e guarda otimista `expected_head_event_seq` (`THOTH-ERR-CONFLICT-409`). | Eliminar ambiguidade de hashes e serializar concorrência. |

---

## 2. Protocolo Operacional `decision_attestation` (`S1`) `(PROPOSTA)`

1. **Algoritmo e Fronteira de Confiança:** `alg = "HMAC-SHA256"` com segredo simétrico isolado exclusivamente dentro da fronteira de confiança `THOTH COGNITIVE` (assinante) e `MemoryWritePolicy` (verificadora). `THOTH NEURAL`, `thoth.adapter` e clientes externos **nunca** têm acesso à chave.
2. **Gestão, Rotação e Revogação de Chaves:**
   - Chaves identificadas por `key_id` (ex.: `"cog-mem-hmac-k01"`), gerenciadas em chaveiro de runtime (`active_signing_key_id`, `accepted_verification_keys[]` com `not_before_utc`/`not_after_utc` permitindo sobreposição controlada durante rotação sem parada, e `revoked_key_ids[]`).
   - Qualquer `decision_attestation` assinada com `key_id` desconhecida, fora da janela de validade ou presente em `revoked_key_ids[]` é **rejeitada imediatamente com `THOTH-ERR-AUTH-401`**.
3. **Campos Cobertos pela Assinatura (Canonicalizados via RFC 8785 / JCS UTF-8):**
   `attestation_signed_struct = {alg, key_id, issuer, audience, validation_decision_id, request_id, idempotency_key, nonce, issued_at_utc, expires_at_utc, target_layer, semantic_write_permitted, canonical_payload_sha256}`.
   - `attestation_mac = hex(HMAC-SHA256(key[key_id], JCS_UTF8(attestation_signed_struct)))`.
4. **Regras Estritas de Verificação (Fail-Closed):**
   - `issuer == "thoth.cognitive"` e `audience == "thoth.memory.write_policy"`.
   - `request_id` e `idempotency_key` do envelope devem coincidir exatamente com os assinados.
   - `canonical_payload_sha256` deve coincidir exatamente com `sha256(JCS_UTF8(write_request.payload.entities_and_event))`.
   - **Validade (TTL):** `issued_at_utc <= now_utc + 5s` e `now_utc <= expires_at_utc` (TTL padrão: `60 s`).
   - **Anti-Replay (`nonce`):** `nonce` (UUIDv4) é gravado em `used_attestation_nonces(nonce PRIMARY KEY, idempotency_key, expires_at_utc)` dentro da mesma transação `BEGIN IMMEDIATE`:
     - Se `nonce` já foi usado com o **mesmo** `idempotency_key` e mesmo `payload_sha256`: retorna recibo idempotente em cache (`idempotent_replay = true`).
     - Se `nonce` já foi usado com `idempotency_key` diferente: **rejeita com `THOTH-ERR-AUTH-401` (`ATTESTATION_REPLAY_DETECTED`)**.
   - **Identidade do chamador:** a interface de `MemoryWritePolicy` recebe `caller_principal` autenticado pelo runtime interno (`thoth.orchestrator` ou `human.owner`), jamais confiando em string não autenticada do payload. Qualquer falha ou exceção inesperada resulta em **NEGAÇÃO (`DENY`)**.

---

## 3. Especificação Operacional Completa da Política `P-MEM-01` (`S1`) `(PROPOSTA)`

A política **`P-MEM-01`** (a ser materializada em `04_MEMORY/procedural/write_policy_v0.1.yaml` no Marco `M2-B`, somente leitura em runtime) define todas as permissões de escrita por camada, papel, tipo de dado, quarentena e revisão:

| Camada (`target_layer`) | Papéis Permitidos (`caller_principal`) | Tipos de Dado / Operações Permitidas | Pré-Condições Obrigatórias | Regras de Bloqueio / Erro |
|---|---|---|---|---|
| **`WORKING`** | `thoth.orchestrator` | Contexto volátil de sessão, propostas temporárias e rascunhos em RAM (`ttl_seconds <= 3600`). | `session_id` e `request_id` presentes. | Nunca promove dados diretamente para `SEMANTIC`. |
| **`EPISODIC`** | `thoth.orchestrator`, `thoth.memory` | Logs técnicos append-only de auditoria, erros `THOTH-ERR-*`, metadados e hashes de interação (sem PII). | Política `P-EPI-01` (LGPD: minimização, redaction, retenção, acesso, exportação, exclusão) **obrigatória antes de persistir texto livre de conversas reais de usuários**. | Bloqueia persistência de texto livre de usuário enquanto `episodic_user_content_enabled == false` (`THOTH-ERR-POLICY-403`). |
| **`SEMANTIC`** *(Escrita normal)* | `thoth.orchestrator` *(somente portando `decision_attestation` válida de `thoth.cognitive`)* | `APPEND_EVIDENCE`, `APPEND_CLAIM`, `APPEND_JUSTIFICATION`, `APPEND_CONFLICT`, `APPEND_UNDERCUT`, `APPEND_RETRACTION`, `UPDATE_SOURCE_STATUS`. | (1) `decision_attestation` válida (Seção 2); (2) `semantic_write_permitted == true`; (3) **`quarantine_state == NONE`** em todas as entidades promovidas; (4) `Source.reliability_tier != TIER_0_PROPOSAL_QUARANTINE` com `license_spdx` e `content_sha256` registrados; (5) se `UNDERCUTS`, alvo existente, mesmo `timeless_scope`, sem auto-undercut e **sem aninhamento (`allow_nested_undercuts_v01 == false`)**; (6) `write_autonomy_enabled == false` (proibida escrita autônoma por `thoth.neural` ou `thoth.adapter`). | `THOTH-ERR-AUTH-401` (attestation/chamador inválido); `THOTH-ERR-POLICY-403` (quarentena ou autonomia negada); `THOTH-ERR-SCHEMA-400` (`UNDERCUTS` inválido ou unidade SI incompatível); `THOTH-ERR-CONFLICT-409` (`expected_head_event_seq` desatualizado). |
| **`SEMANTIC`** *(Rollback)* | **Exclusivamente `human.owner`** *(autenticado)* | `ROLLBACK_CHECKPOINT_SWITCH` (`target_event_seq` com `0 <= k < new_seq`). | Token autenticado do responsável + `reason` não vazio + transação `BEGIN IMMEDIATE` gravando `parent_event_seq = k` e `prev_global_event_sha256` de `event_seq - 1`. | Qualquer tentativa por `thoth.neural`, `thoth.adapter` ou `thoth.orchestrator` sem autorização `human.owner` retorna `THOTH-ERR-AUTH-401` / `THOTH-ERR-POLICY-403`. |
| **`PROCEDURAL`** | **Nenhum em runtime no v0.1 (`READ_ONLY`)** | Leitura de `positive_rules_v0.1.yaml`, `write_policy_v0.1.yaml` e `episodic_privacy_policy.yaml` com verificação de SHA-256 no boot. | Alterações exigem revisão humana offline, incremento de versão semântica e novo hash registrado. | Toda tentativa de mutação em runtime retorna `THOTH-ERR-POLICY-403`. |

---

## 4. Contratos Textuais Concretos (`0.4.0-draft` — Placeholders Explícitos) `(PROPOSTA)`

### 4.1 `Evidence` (`Scope` Canônico, `intrinsic_status` sem `effective_status` Escalar — `B3/B4-R3`, `B4-R3a`)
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
    "qualifiers": {},
    "valid_from": "2026-12-07T18:30:00.000Z",
    "valid_to": "2026-12-07T19:00:00.000Z"
  },
  "excerpt_or_payload_hash": "<EVIDENCE_PAYLOAD_SHA256_PLACEHOLDER>",
  "rationale": "Falha de calibração confirmada somente entre 18:30 e 19:00; não invalida ev-E2 fora dessa janela.",
  "intrinsic_status": "ASSERTED_ACTIVE",
  "created_at_utc": "2026-12-07T18:35:00.000Z"
}
```

### 4.2 `ValidationDecision` Temporal Segmentada (`PropositionSlice` + `decision_attestation` — `B1-R3`, `B4-R3`, `S1`)
```json
{
  "envelope": {
    "contract_version": "0.4.0-draft",
    "request_id": "req-4001",
    "idempotency_key": "idem-cog-4001",
    "source_component": "thoth.cognitive@0.4.0-draft",
    "target_component": "thoth.orchestrator@0.4.0-draft",
    "timestamp_utc": "2026-12-07T18:40:00.000Z",
    "timeout_ms": 5000
  },
  "status": "OK",
  "payload": {
    "validation_decision_id": "val-4001",
    "engine_version": "thoth-cognitive-positive-temporal-0.4.0-draft",
    "rule_bundle_version": "positive-rules-v0.1.0-draft",
    "decision_attestation": {
      "alg": "HMAC-SHA256",
      "key_id": "cog-mem-hmac-k01",
      "issuer": "thoth.cognitive",
      "audience": "thoth.memory.write_policy",
      "validation_decision_id": "val-4001",
      "request_id": "req-4001",
      "idempotency_key": "idem-cog-4001",
      "nonce": "<UUIDV4_NONCE_PLACEHOLDER>",
      "issued_at_utc": "2026-12-07T18:40:00.000Z",
      "expires_at_utc": "2026-12-07T18:41:00.000Z",
      "target_layer": "SEMANTIC",
      "semantic_write_permitted": false,
      "canonical_payload_sha256": "<JCS_PAYLOAD_SHA256_PLACEHOLDER>",
      "attestation_mac": "<HMAC_SHA256_HEX_PLACEHOLDER>"
    },
    "query_decision": {
      "proposition_key": "<PROPOSITION_KEY_NO_TIME_PLACEHOLDER>",
      "target_query_spec": {
        "value_domain_type": "NUMERIC_INTERVAL",
        "predicate": "value_in",
        "target_interval_si": {"min_si": 415.0, "max_si": 425.0, "unit_si": "K"}
      },
      "query_interval": {
        "start_utc": "2026-12-07T18:00:00.000Z",
        "end_utc": "2026-12-07T20:00:00.000Z"
      },
      "overall_decision_status": "TEMPORALLY_SEGMENTED",
      "slices": [
        {
          "segment_start_utc": "2026-12-07T18:00:00.000Z",
          "segment_end_utc": "2026-12-07T18:30:00.000Z",
          "raw_fde_value": "B",
          "evidence_state": "BOTH_ACTIVE",
          "quarantine_state": "NONE",
          "slot_consistency_status": "CONFLICTING_INTERVALS",
          "feasible_region_json": [],
          "decision_status": "ABSTAINED_UNRESOLVED_CONFLICT",
          "open_conflict_ids": ["conf-K1"]
        },
        {
          "segment_start_utc": "2026-12-07T18:30:00.000Z",
          "segment_end_utc": "2026-12-07T19:00:00.000Z",
          "raw_fde_value": "T",
          "evidence_state": "SUPPORTED_ONLY",
          "quarantine_state": "NONE",
          "slot_consistency_status": "CONSISTENT_FEASIBLE_REGION",
          "feasible_region_json": [{"min_si": 415.0, "max_si": 425.0, "unit_si": "K"}],
          "decision_status": "SUSTAINED",
          "open_conflict_ids": []
        },
        {
          "segment_start_utc": "2026-12-07T19:00:00.000Z",
          "segment_end_utc": "2026-12-07T20:00:00.000Z",
          "raw_fde_value": "B",
          "evidence_state": "BOTH_ACTIVE",
          "quarantine_state": "NONE",
          "slot_consistency_status": "CONFLICTING_INTERVALS",
          "feasible_region_json": [],
          "decision_status": "ABSTAINED_UNRESOLVED_CONFLICT",
          "open_conflict_ids": ["conf-K1"]
        }
      ]
    }
  },
  "extensions": {}
}
```

### 4.3 `ABSTAINED_UNIDENTIFIABLE` Vinculado a `query_target` e `g_query` (`B2-R3`)
```json
{
  "query_target": "x",
  "decision_status": "ABSTAINED_UNIDENTIFIABLE",
  "observation_model_ref": {
    "model_id": "obs-model-linear-sum",
    "model_version": "0.1.0",
    "admissibility_basis": "inteiros_positivos_com_soma_observada",
    "observation_set_sha256": "<OBSERVATION_SET_SHA256_PLACEHOLDER>",
    "observed_output": {"x_plus_y": 10},
    "divergent_witness_hypotheses": [
      {"x": 4, "y": 6, "z": 1},
      {"x": 5, "y": 5, "z": 1}
    ],
    "divergent_query_values": [4, 5],
    "missing_discriminating_observation": "Necessária observação adicional independente que separe x=4 de x=5."
  }
}
```

### 4.4 `MemoryWrite` / `Rollback` com Separação de Cadeia Global vs. Linhagem de Estado (`B5-R3`)
```json
{
  "rollback_request": {
    "operation": "ROLLBACK_CHECKPOINT_SWITCH",
    "target_event_seq": 4,
    "expected_head_event_seq": 7,
    "allow_cross_branch_restore": true,
    "reason": "Reverter rollback 5 restaurando estado do ramo de event_seq=4."
  },
  "rollback_receipt": {
    "status": "OK",
    "transaction_mode": "BEGIN_IMMEDIATE_ATOMIC",
    "canonicalization": "RFC8785_JCS_UTF8_NFC",
    "event_seq": 8,
    "parent_event_seq": 4,
    "head_event_seq": 8,
    "epoch_id": 3,
    "prev_global_event_sha256": "<EVENT_SEQ_7_GLOBAL_SHA256_PLACEHOLDER>",
    "parent_state_event_sha256": "<EVENT_SEQ_4_STATE_SHA256_PLACEHOLDER>",
    "event_sha256": "<EVENT_SEQ_8_SHA256_PLACEHOLDER>",
    "active_domain_event_seqs": [1, 2, 3, 4],
    "history_deleted": false
  }
}
```

### 4.5 Taxonomia Atualizada de Erros (`ThothError`)

| Código | Significado | Comportamento Fail-Closed |
|---|---|---|
| `THOTH-ERR-SCHEMA-400` | Schema inválido, dimensão SI incompatível, `UNDERCUTS` sem alvo válido ou `NESTED_UNDERCUT_UNSUPPORTED_IN_V01` | Rejeita sem mutação. |
| `THOTH-ERR-VERSION-400` | `contract_version` incompatível ou não negociada | Aborta chamada. |
| `THOTH-ERR-AUTH-401` | Chamador não autenticado, `key_id` revogada/desconhecida, `audience`/`request_id`/`payload_sha256` divergentes, TTL expirado ou `ATTESTATION_REPLAY_DETECTED` | Bloqueia escrita; registra alerta de segurança. |
| `THOTH-ERR-POLICY-403` | Violação de `P-MEM-01` (quarentena, autonomia neural, escrita em `PROCEDURAL` ou conversa real sem `P-EPI-01`) | Bloqueia escrita; registra `SECURITY_BLOCK`. |
| `THOTH-ERR-TIMEOUT-408` | Estouro de `timeout_ms` | Fail-closed: nunca presume aprovação cognitiva. |
| `THOTH-ERR-IDEMPOTENCY-409` | Mesmo `idempotency_key` com hash de `payload` divergente | Rejeita sem mutação. |
| `THOTH-ERR-CONFLICT-409` | Guarda otimista `expected_head_event_seq != head_event_seq` sob concorrência | Aborta transação `BEGIN IMMEDIATE` para retry controlado. |
| `THOTH-ERR-CYCLE-422` | Ciclo positivo de justificativa sem folha base | Rejeita derivação (`BLOCKED_CYCLE`). |
| `THOTH-ERR-INTEGRITY-500` | Quebra da cadeia global `prev_global_event_sha256` ou falha de restauração SQLite WAL | Comuta Memória para `read-only` de emergência. |
| `THOTH-ERR-NEURAL-UNAVAILABLE-503` | `THOTH NEURAL` indisponível ou OOM | Degrada para Cognitive-Only ou erro explícito. |
