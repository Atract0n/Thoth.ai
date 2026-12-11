# THOTH_INTERFACE_CONTRACTS_v0.5 — Contratos (`0.5.0-draft`), `decision_attestation` Fechada, Ed25519 Owner Auth e `P-MEM-01`

**Projeto:** THOTH.ai  
**Versão dos Contratos:** `0.5.0-draft` *(**especificação textual revisada — NÃO é contrato executável nem está congelada**; schemas JSON Schema executáveis, modelos Pydantic v2, testes de vetores oficiais RFC 8785 e testes produtor/consumidor só serão criados e congelados no Marco `M1` após nova auditoria e decisão em `M0`)*  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV5/THOTH_INTERFACE_CONTRACTS_v0.5.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/` (v0.1), `_WORKCOPY_MISSAO_01_REV2/` (v0.2), `_WORKCOPY_MISSAO_01_REV3/` (v0.3) e `_WORKCOPY_MISSAO_01_REV4/` (v0.4) `(FATO DA PASTA)`

---

## 1. Registro de Alterações (`v0.4` → `v0.5` / REV5)

| Item da Auditoria REV4 | Mudança Realizada em `v0.5` |
|---|---|
| **S1-R4 (RFC 8785 real + NFC separado)** | Separadas explicitamente a pré-normalização `thoth-norm-v1` (Unicode NFC) da canonicalização **RFC 8785 (JCS)** conforme (UTF-16 + números ECMAScript; proibido `json.dumps(sort_keys=True)` isolado), exigindo aprovação em vetores RFC 8785 Apêndice B em `M1` antes de declarar pronta para hash ou assinatura. |
| **S2-R4 (TTL obrigatório + esquema de nonce/payload)** | Exigido estritamente `0 < (expires_at_utc - issued_at_utc) <= 60 s` (rejeitando `expires <= issued` e `TTL > 60 s`); especificado o esquema SQLite acoplado `idempotency_ledger` + `used_attestation_nonces` contendo `payload_sha256` e `receipt_json` na mesma transação `BEGIN IMMEDIATE`. |
| **S3-R4 (`observed_head` obrigatório + `human.owner` Ed25519)** | Incluídos **`observed_head_event_seq`** e **`observed_head_event_sha256`** como campos **obrigatórios e assinados** dentro de `decision_attestation` (falha obrigatória com `THOTH-ERR-CONFLICT-409` se o head divergir no commit); definido mecanismo concreto de autenticação de rollback para `human.owner` via assinatura **Ed25519 offline** verificada contra `owner_public_keys.json` somente leitura. |
| **B1-R4, B2-R4, B7-R4** | Exigido `valid_from < valid_to` (`INVALID_TEMPORAL_INTERVAL`); corrigido exemplo `ABSTAINED_UNIDENTIFIABLE` para `(x, y)` sem `z` não restringido; atualizados intervalos numéricos para representação racional exata com `low_closed`/`high_closed`. |

---

## 2. Protocolo Operacional `decision_attestation` e Autenticação Ed25519 de Rollback (`S1-R4`, `S2-R4`, `S3-R4`) `(PROPOSTA)`

### 2.1 Pipeline de Canonicalização para Hash e Assinatura (`S1-R4`)
1. **Etapa 1 — Normalização de Entrada (`thoth-norm-v1`):** normalização Unicode `NFC` explícita aplicada às strings antes da serialização (declarada separadamente, nunca atribuída ao RFC 8785).
2. **Etapa 2 — Canonicalização RFC 8785 (JCS):** biblioteca/implementação estritamente conforme ao RFC 8785 (ordenação de chaves por unidades de código **UTF-16** e formatação numérica **ECMAScript**, incluindo `-0 -> 0`). **Proibido substituir por `json.dumps(sort_keys=True)`.** Somente habilitada após aprovação nos vetores oficiais RFC 8785 Apêndice B em `M1` (`EXP-C8a`).

### 2.2 Regras Estritas de `decision_attestation` (`HMAC-SHA256`, `S2-R4`, `S3-R4`)
- **Estrutura assinada (todos os campos obrigatórios):**
  `attestation_signed_struct = {alg, key_id, issuer, audience, validation_decision_id, request_id, idempotency_key, nonce, issued_at_utc, expires_at_utc, target_layer, semantic_write_permitted, observed_head_event_seq, observed_head_event_sha256, canonical_payload_sha256}`.
- **Validações obrigatórias (Fail-Closed — qualquer falha -> `THOTH-ERR-AUTH-401` ou `409`):**
  1. `alg == "HMAC-SHA256"`, `key_id` presente em `accepted_verification_keys` dentro de `[not_before_utc, not_after_utc]` e ausente de `revoked_key_ids`.
  2. `issuer == "thoth.cognitive"` e `audience == "thoth.memory.write_policy"`.
  3. **Limites estritos de TTL (`S2-R4`):** `expires_at_utc > issued_at_utc` **E** `0 < (expires_at_utc - issued_at_utc) <= 60 s` **E** `issued_at_utc <= now_utc + 5 s` **E** `now_utc <= expires_at_utc`.
  4. `request_id`, `idempotency_key` e `canonical_payload_sha256` coincidem exatamente com a requisição recebida.
  5. **Vínculo obrigatório ao head observado (`S3-R4`):** dentro da transação `BEGIN IMMEDIATE`, `head_pointer.head_event_seq == observed_head_event_seq` **E** `event_log[head].event_sha256 == observed_head_event_sha256`. Em caso de divergência, aborta transação e retorna **`THOTH-ERR-CONFLICT-409` (`STALE_OBSERVED_HEAD`)**!
  6. **Esquema normativo SQLite para idempotência e anti-replay (`S2-R4`):**
     - `idempotency_ledger(idempotency_key TEXT PRIMARY KEY, payload_sha256 TEXT NOT NULL, receipt_json TEXT NOT NULL, created_at_utc TEXT NOT NULL)`
     - `used_attestation_nonces(nonce TEXT PRIMARY KEY, idempotency_key TEXT NOT NULL REFERENCES idempotency_ledger(idempotency_key), payload_sha256 TEXT NOT NULL, expires_at_utc TEXT NOT NULL)`
     - Se `nonce` já existe em `used_attestation_nonces`: retorna `receipt_json` (`idempotent_replay = true`) **somente** se `idempotency_key` **e** `payload_sha256` forem idênticos; caso contrário rejeita com **`THOTH-ERR-AUTH-401` (`ATTESTATION_REPLAY_DETECTED`)**!
     - Se `nonce` é novo mas `idempotency_key` já existe em `idempotency_ledger` com `payload_sha256` diferente: rejeita com **`THOTH-ERR-IDEMPOTENCY-409`**.

### 2.3 Mecanismo Concreto de Autenticação `human.owner` para Rollback (`S3-R4`)
- Em vez de confiar em rótulo `caller_principal`, toda operação `ROLLBACK_CHECKPOINT_SWITCH` exige o objeto **`owner_rollback_authorization`**:
  - Assinatura assimétrica **Ed25519** gerada offline pela chave privada exclusiva do responsável, verificada pela `MemoryWritePolicy` contra a chave pública somente leitura registrada em `04_MEMORY/procedural/owner_public_keys.json` (com `owner_key_id` e lista de revogação).
  - Estrutura assinada (RFC 8785 JCS): `{alg: "Ed25519", owner_key_id, operation: "ROLLBACK_CHECKPOINT_SWITCH", target_event_seq, observed_head_event_seq, observed_head_event_sha256, nonce, issued_at_utc, expires_at_utc, reason}`.
  - Validações: `0 < (expires_at_utc - issued_at_utc) <= 300 s`, `nonce` estritamente single-use registrado em `used_owner_nonces(nonce TEXT PRIMARY KEY, owner_key_id TEXT NOT NULL, target_event_seq INTEGER NOT NULL, payload_sha256 TEXT NOT NULL, expires_at_utc TEXT NOT NULL, used_at_utc TEXT NOT NULL)` dentro da transação `BEGIN IMMEDIATE` (qualquer reuso de `nonce` rejeitado com `THOTH-ERR-AUTH-401` / `OWNER_NONCE_REPLAY_DETECTED`), e `observed_head_event_seq` idêntico ao head atual (`409` se obsoleto). Nem `THOTH NEURAL`, nem `thoth.adapter`, nem `THOTH COGNITIVE`, nem `Orchestrator` possuem a chave privada Ed25519!

---

## 3. Política Operacional Completa `P-MEM-01` (`04_MEMORY/procedural/write_policy_v0.1.yaml`) `(PROPOSTA)`

| Camada (`target_layer`) | Autenticação Exigida | Operações Permitidas | Pré-Condições Obrigatórias | Erros de Bloqueio |
|---|---|---|---|---|
| **`WORKING`** | Runtime interno (`thoth.orchestrator`) | Contexto volátil em RAM (`ttl_seconds <= 3600`). | `session_id` e `request_id` presentes. | Nunca promove dados para `SEMANTIC`. |
| **`EPISODIC`** | Runtime interno (`thoth.orchestrator`, `thoth.memory`) | Logs técnicos append-only de auditoria, erros `THOTH-ERR-*` e hashes sem PII. | Política LGPD `P-EPI-01` obrigatória antes de persistir conversas reais (`episodic_user_content_enabled == false` por padrão). | `THOTH-ERR-POLICY-403` se tentar gravar conversa real sem `P-EPI-01`. |
| **`SEMANTIC`** *(Escrita normal)* | `decision_attestation` HMAC-SHA256 válida (Seção 2.2) | `APPEND_EVIDENCE`, `APPEND_CLAIM`, `APPEND_JUSTIFICATION`, `APPEND_CONFLICT`, `APPEND_UNDERCUT`, `APPEND_RETRACTION`, `UPDATE_SOURCE_STATUS`. | (1) `semantic_write_permitted == true`; (2) `Claim.quarantine_state == NONE` e `lifecycle_status == ACTIVE`; (3) `Source.reliability_tier != TIER_0_PROPOSAL_QUARANTINE` com `license_spdx` e `content_sha256`; (4) `Scope` com `valid_from < valid_to`; (5) `UNDERCUTS` com alvo válido sem aninhamento; (6) `observed_head_event_seq` idêntico ao head atual; (7) `write_autonomy_enabled == false`. | `401` (auth/TTL/nonce/key), `403` (quarentena/autonomia), `400` (schema/intervalo/undercut), `409` (head obsoleto ou idempotência divergente). |
| **`SEMANTIC`** *(Rollback)* | **`owner_rollback_authorization` Ed25519 válida** (Seção 2.3) | `ROLLBACK_CHECKPOINT_SWITCH` (`0 <= target_event_seq < new_seq`). | Assinatura Ed25519 válida, `nonce` inédito, `reason` não vazio, `observed_head` exato e transação `BEGIN IMMEDIATE`. | `401` / `403` / `409`. |
| **`PROCEDURAL`** | **Nenhuma em runtime no v0.1 (`READ_ONLY`)** | Somente leitura verificada por SHA-256 no boot. | Alterações apenas offline com aprovação humana e novo hash. | `THOTH-ERR-POLICY-403` para qualquer mutação em runtime. |

---

## 4. Exemplos JSON Normativos (`0.5.0-draft` — Placeholders Explícitos) `(PROPOSTA)`

### 4.1 `ValidationDecision` Temporal com `observed_head` Assinado e Intervalos Exatos (`B1-R4`, `B7-R4`, `S2-R4`, `S3-R4`)
```json
{
  "envelope": {
    "contract_version": "0.5.0-draft",
    "request_id": "req-5001",
    "idempotency_key": "idem-cog-5001",
    "source_component": "thoth.cognitive@0.5.0-draft",
    "target_component": "thoth.orchestrator@0.5.0-draft",
    "timestamp_utc": "2026-12-07T18:45:00.000Z",
    "timeout_ms": 5000
  },
  "status": "OK",
  "payload": {
    "validation_decision_id": "val-5001",
    "engine_version": "thoth-cognitive-positive-temporal-0.5.0-draft",
    "rule_bundle_version": "positive-rules-v0.1.0-draft",
    "decision_attestation": {
      "alg": "HMAC-SHA256",
      "key_id": "cog-mem-hmac-k01",
      "issuer": "thoth.cognitive",
      "audience": "thoth.memory.write_policy",
      "validation_decision_id": "val-5001",
      "request_id": "req-5001",
      "idempotency_key": "idem-cog-5001",
      "nonce": "<UUIDV4_NONCE_PLACEHOLDER>",
      "issued_at_utc": "2026-12-07T18:45:00.000Z",
      "expires_at_utc": "2026-12-07T18:46:00.000Z",
      "target_layer": "SEMANTIC",
      "semantic_write_permitted": true,
      "observed_head_event_seq": 7,
      "observed_head_event_sha256": "<EVENT_SEQ_7_SHA256_PLACEHOLDER>",
      "canonical_payload_sha256": "<RFC8785_JCS_PAYLOAD_SHA256_PLACEHOLDER>",
      "attestation_mac": "<HMAC_SHA256_HEX_PLACEHOLDER>"
    },
    "query_decision": {
      "proposition_key": "pk1:<PROPKEY_V1_SHA256_PLACEHOLDER>",
      "query_interval": {
        "start_utc": "2026-12-07T18:00:00.000Z",
        "end_utc": "2026-12-07T19:00:00.000Z"
      },
      "overall_decision_status": "TEMPORALLY_SEGMENTED",
      "slices": [
        {
          "segment_start_utc": "2026-12-07T18:00:00.000Z",
          "segment_end_utc": "2026-12-07T18:30:00.000Z",
          "raw_fde_value": "N",
          "quarantine_state": "NONE",
          "slot_consistency_status": "UNASSIGNED",
          "feasible_region_exact": [
            {"low_exact": "0", "low_closed": true, "high_exact": "+inf", "high_closed": false, "unit_si": "K"}
          ],
          "decision_status": "ABSTAINED_INSUFFICIENT_EVIDENCE",
          "open_conflict_ids": []
        },
        {
          "segment_start_utc": "2026-12-07T18:30:00.000Z",
          "segment_end_utc": "2026-12-07T19:00:00.000Z",
          "raw_fde_value": "N",
          "quarantine_state": "UNVERIFIED_PROPOSAL",
          "slot_consistency_status": "UNASSIGNED",
          "feasible_region_exact": [
            {"low_exact": "0", "low_closed": true, "high_exact": "+inf", "high_closed": false, "unit_si": "K"}
          ],
          "decision_status": "QUARANTINED_PROPOSAL",
          "open_conflict_ids": []
        }
      ]
    }
  },
  "extensions": {}
}
```
*(Exemplo acima ilustra explicitamente `B6-R4`: mesmo com `raw_fde_value == "N"` constante nas duas fatias, a variação de `quarantine_state` e `decision_status` aciona `TEMPORALLY_SEGMENTED`!)*

### 4.2 `ABSTAINED_UNIDENTIFIABLE` Fechado sobre `H_cons` Completo (`B2-R4`)
```json
{
  "query_target": "x",
  "decision_status": "ABSTAINED_UNIDENTIFIABLE",
  "observation_model_ref": {
    "model_id": "obs-model-positive-int-sum",
    "model_version": "0.2.0",
    "admissibility_basis": "H_admissible = Z+ x Z+ (pares inteiros positivos (x, y))",
    "observation_set_sha256": "<OBSERVATION_SET_SHA256_PLACEHOLDER>",
    "observed_output": {"x_plus_y": 10},
    "consistent_hypothesis_count": 9,
    "distinct_query_answer_count": 9,
    "divergent_witness_hypotheses": [
      {"x": 4, "y": 6},
      {"x": 5, "y": 5}
    ],
    "divergent_query_values": [4, 5],
    "missing_discriminating_observation": "Necessária observação adicional independente que reduza distinct_query_answer_count para 1."
  }
}
```

### 4.3 `Rollback` com Assinatura Ed25519 Offline do Responsável (`S3-R4`)
```json
{
  "rollback_request": {
    "operation": "ROLLBACK_CHECKPOINT_SWITCH",
    "target_event_seq": 4,
    "allow_cross_branch_restore": true,
    "owner_rollback_authorization": {
      "alg": "Ed25519",
      "owner_key_id": "owner-ed25519-k01",
      "operation": "ROLLBACK_CHECKPOINT_SWITCH",
      "target_event_seq": 4,
      "observed_head_event_seq": 7,
      "observed_head_event_sha256": "<EVENT_SEQ_7_SHA256_PLACEHOLDER>",
      "nonce": "<UUIDV4_OWNER_NONCE_PLACEHOLDER>",
      "issued_at_utc": "2026-12-07T18:45:00.000Z",
      "expires_at_utc": "2026-12-07T18:50:00.000Z",
      "reason": "Reverter rollback 5 restaurando estado do ramo de event_seq=4.",
      "signature_hex": "<ED25519_OWNER_SIGNATURE_HEX_PLACEHOLDER>"
    }
  },
  "rollback_receipt": {
    "status": "OK",
    "transaction_mode": "BEGIN_IMMEDIATE_ATOMIC",
    "normalization_pre_step": "thoth-norm-v1-unicode-nfc",
    "canonicalization": "RFC8785_JCS_STRICT",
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

---

## 5. Taxonomia de Erros (`ThothError`)

| Código | Significado | Ação Fail-Closed |
|---|---|---|
| `THOTH-ERR-SCHEMA-400` | Schema inválido, `INVALID_TEMPORAL_INTERVAL` (`valid_from >= valid_to`), `OUT_OF_PHYSICAL_DOMAIN`, `CONTESTS+NEGATE` em domínio multivalorado, `UNDERCUTS` sem alvo válido ou `NESTED_UNDERCUT_UNSUPPORTED_IN_V01` | Rejeita sem mutação. |
| `THOTH-ERR-VERSION-400` | `contract_version` incompatível ou não negociada | Aborta chamada. |
| `THOTH-ERR-AUTH-401` | `key_id`/`owner_key_id` inválida ou revogada, assinatura HMAC/Ed25519 inválida, `TTL <= 0` ou `TTL > max`, expiração, `audience`/`request_id`/`payload_sha256` divergentes, `ATTESTATION_REPLAY_DETECTED` ou `OWNER_NONCE_REPLAY_DETECTED` | Bloqueia escrita; registra alerta de segurança. |
| `THOTH-ERR-POLICY-403` | Violação de `P-MEM-01` (quarentena, autonomia neural, escrita em `PROCEDURAL` ou conversa real sem `P-EPI-01`) | Bloqueia escrita; registra `SECURITY_BLOCK`. |
| `THOTH-ERR-TIMEOUT-408` | Estouro de `timeout_ms` | Fail-closed: nunca presume aprovação cognitiva. |
| `THOTH-ERR-IDEMPOTENCY-409` | Mesmo `idempotency_key` com `payload_sha256` divergente | Rejeita sem mutação. |
| `THOTH-ERR-CONFLICT-409` | `STALE_OBSERVED_HEAD` (`observed_head_event_seq` ou hash diverge do `head_pointer` atual) | Aborta `BEGIN IMMEDIATE`; exige reavaliação cognitiva sobre o head atual. |
| `THOTH-ERR-CYCLE-422` | Ciclo positivo de justificativa sem folha base | Rejeita derivação (`BLOCKED_CYCLE`). |
| `THOTH-ERR-INTEGRITY-500` | Quebra da cadeia global `prev_global_event_sha256` ou falha na restauração SQLite WAL | Comuta Memória para `read-only` de emergência. |
| `THOTH-ERR-NEURAL-UNAVAILABLE-503` | `THOTH NEURAL` indisponível ou OOM | Degrada para Cognitive-Only ou erro explícito. |
