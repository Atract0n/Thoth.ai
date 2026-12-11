# THOTH_INTERFACE_CONTRACTS_v0.7 — Contratos (`0.7.0-draft`), `decision_attestation`, Ed25519 Owner Auth e `P-MEM-01` (REV7.1)

**Projeto:** THOTH.ai  
**Versão dos Contratos:** `0.7.0-draft` *(revisão cirúrgica **REV7.1** sobre `_WORKCOPY_MISSAO_01_REV7/` — **especificação textual revisada; NÃO é contrato executável nem está congelada**; schemas JSON Schema executáveis, modelos Pydantic v2, vetores oficiais RFC 8785 e testes produtor/consumidor só serão criados e congelados em `M1` após auditoria e decisão em `M0`)*  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV7.1/THOTH_INTERFACE_CONTRACTS_v0.7.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/` até `_WORKCOPY_MISSAO_01_REV7/` (REV1–REV7 imutáveis) e todas as 13 pastas oficiais `(FATO DA PASTA)`

---

## 1. Registro de Alterações Cirúrgicas REV7.1 (`REV7` → `REV7.1`, mantendo `0.7.0-draft`)

| Achado REV7.1 | Correção Contratual Cirúrgica Aplicada em `0.7.0-draft` (REV7.1) |
|---|---|
| **REV7.1-N1 (Estados por domínio)** | Reconhecidos os estados completos de `slot_consistency_status` para `BOOLEAN`, `FREE_TEXT`, `EXCLUSIVE_ENUM` (incluindo `DOMAIN_EXHAUSTED_BY_NEGATIONS` / `EXCLUSIVE_DOMAIN_EXHAUSTED`) e `NUMERIC_INTERVAL` (`COGNITIVE v0.7` §4.2.1), alinhados à tabela total §4.4. |
| **REV7.1-N2 (Proveniência dos `UNDERCUTS`)** | Adicionados em `provenance_tuple` os campos **`active_undercutter_ids[]`** e **`undercutter_records[]`** (`undercutter_id`, `undercutter_status`, `target_evidence_id`, `target_justification_id`, `source_id`, `scope`, `quarantine_state`), mantendo separação estrita frente a evidências diretas (`active_evidence_ids`/`evidence_state`) e proibição de aninhamento. Atualizados os exemplos JSON §4.1, §4.1b e incluído exemplo normativo **§4.1c** ilustrando um undercutter ativo (`u-cal-1`) sobre `ev-1`. |
| **REV7.1-N3 (Alinhamento `P-MEM-01` por operação)** | Adicionada subseção **§3.1** separando individualmente **`APPEND_CLAIM`**, **`APPEND_EVIDENCE`** e **`APPEND_UNDERCUT`** nas 5 categorias (Autenticação, Autorização, Validade Temporal/Schema, Quarentena/Status Intrínseco e Integridade Referencial), exigindo explicitamente **`intrinsic_status == ASSERTED_ACTIVE`** em `APPEND_EVIDENCE` e `APPEND_UNDERCUT` e explicitando a ordem obrigatória de validação antes de qualquer mutação no ledger. |
| **REV7.1-N4 (Determinismo `fde_witnesses`)** | Alinhada a descrição de `fde_witnesses` à seleção canônica determinística sem `epsilon` em `O(n log n + m log m)` (`COGNITIVE v0.7` §4.2.2). |

---

## 2. Protocolo Operacional `decision_attestation` e Autenticação Ed25519 de Rollback `(PROPOSTA)`

### 2.1 Pipeline de Canonicalização para Hash, Assinatura e Racionais
1. **Etapa 1 — Normalização de Entrada (`thoth-norm-v1`):** normalização Unicode `NFC` explícita (`strip`/`casefold` conforme `propkey-v1`) antes da serialização — nunca atribuída ao RFC 8785. Colisões entre chaves distintas de `qualifiers` após `strip + NFC + casefold` são rejeitadas com **`THOTH-ERR-SCHEMA-400` (`QUALIFIER_KEY_COLLISION_AFTER_NORM`)**.
2. **Etapa 2 — Canonicalização RFC 8785 (JCS):** implementação estritamente conforme ao RFC 8785 (ordenação UTF-16 e números ECMAScript, incluindo `-0 -> 0`). **Proibido substituir por `json.dumps(sort_keys=True)`.** Somente habilitada após aprovação nos vetores oficiais RFC 8785 Apêndice B em `M1` (`EXP-C8a`).
3. **Racionais wire/hash:** racionais finitos trafegam exclusivamente como strings ASCII reduzidas `numerator/denominator` com `denominator > 0`, `gcd(abs(numerator), denominator) == 1`, sem zeros à esquerda, sem `+` e zero exclusivo `"0/1"`; infinitos exclusivamente `"-inf"` ou `"+inf"`. Na camada wire/hash canônica, entradas não reduzidas ou não canônicas (`"2/4"`, `"-0/1"`, `"01/2"`, denominador `0`, floats ou decimais) são rejeitadas com **`THOTH-ERR-SCHEMA-400` (`NON_CANONICAL_RATIONAL`)**.
4. **Timestamps:** formato **RFC 3339 UTC estrito** (`Z` ou offset explícito normalizado para UTC); timestamps *naive* são rejeitados com **`THOTH-ERR-SCHEMA-400` (`INVALID_UTC_TIMESTAMP`)**.

### 2.2 Regras Estritas de `decision_attestation` (`HMAC-SHA256`, `ACH-03`, `REC-03`, `REV7.1-N3`)
- **Estrutura assinada obrigatória (RFC 8785 JCS pós-`thoth-norm-v1`, excluindo `attestation_mac`):**
  `{alg, key_id, issuer, audience, validation_decision_id, request_id, idempotency_key, nonce, issued_at_utc, expires_at_utc, target_layer, semantic_write_permitted, observed_head_event_seq, observed_head_event_sha256, canonical_payload_sha256}`.
- **Fase A — Autenticação e autorização ANTES da transação (sem mutação de ledger):**
  1. **Autenticação:** validar MAC `HMAC-SHA256`, `alg == "HMAC-SHA256"`, `key_id` ativa dentro de `[not_before_utc, not_after_utc]` e não revogada, `issuer == "thoth.cognitive"`, `audience == "thoth.memory.write_policy"`, igualdade exata de `request_id`, `idempotency_key`, `target_layer == request.target_layer` e `canonical_payload_sha256`, e validade temporal RFC 3339 UTC estrita: `0 < (expires_at_utc - issued_at_utc) <= 60 s`, `issued_at_utc <= now_utc + 5 s`, `now_utc <= expires_at_utc`. Falha -> **`THOTH-ERR-AUTH-401`**.
  2. **Autorização semântica:** para `target_layer == "SEMANTIC"`, exigir **`semantic_write_permitted == true`** e `write_autonomy_enabled == false` antes de consultar `used_attestation_nonces` ou `idempotency_ledger`. Se `semantic_write_permitted == false` -> **`THOTH-ERR-POLICY-403`** sem registrar nonce e sem devolver recibo prévio.
- **Fase B — Ordem obrigatória dentro de `BEGIN IMMEDIATE` (ANTES de qualquer mutação do ledger/event_log):**
  1. **Consulta a `used_attestation_nonces`:** se `nonce` já existe e `(idempotency_key, payload_sha256)` coincidem exatamente com o registro consumido e o `idempotency_ledger` concluído, retornar `receipt_json` armazenado com metadado de envelope **`idempotent_replay = true`** sem nova escrita, sem novo evento e **sem comparar `observed_head`**. Divergência -> **`THOTH-ERR-AUTH-401` (`ATTESTATION_REPLAY_DETECTED`)**.
  2. **Consulta a `idempotency_ledger`:** se `idempotency_key` já existe e `payload_sha256` diverge -> **`THOTH-ERR-IDEMPOTENCY-409`**. Se `payload_sha256` coincide e `nonce` é nova, inserir a nova `nonce` em `used_attestation_nonces` vinculada ao mesmo ledger, retornar `receipt_json` original com **`idempotent_replay = true`**, sem comparar `observed_head` e sem criar novo evento.
  3. **Verificação de `observed_head` (SOMENTE para operação nova — `nonce` e `idempotency_key` inéditas):** exigir `head_pointer.head_event_seq == observed_head_event_seq` **E** `event_log[head].event_sha256 == observed_head_event_sha256`. Divergência -> abortar transação e retornar **`THOTH-ERR-CONFLICT-409` (`STALE_OBSERVED_HEAD`)**.
  4. **Validação integral de schema, validade temporal, quarentena, status intrínseco e integridade referencial (§3.1):** validar 100% das pré-condições da operação solicitada (`APPEND_CLAIM`, `APPEND_EVIDENCE`, `APPEND_UNDERCUT`, etc.). Qualquer violação aborta a transação sem gravar em `event_log`, `idempotency_ledger` ou `used_attestation_nonces`.
  5. **Commit atômico:** gravar evento em `event_log`, atualizar `head_pointer` e inserir `idempotency_ledger` + `used_attestation_nonces` na mesma transação `BEGIN IMMEDIATE`.
- **Esquema SQLite e limpeza segura (`REC-03`):**
  - `idempotency_ledger(idempotency_key TEXT PRIMARY KEY, payload_sha256 TEXT NOT NULL, receipt_json TEXT NOT NULL, created_at_utc TEXT NOT NULL)` *(nunca apagado pela limpeza de nonces)*.
  - `used_attestation_nonces(nonce TEXT PRIMARY KEY, idempotency_key TEXT NOT NULL REFERENCES idempotency_ledger(idempotency_key), payload_sha256 TEXT NOT NULL, expires_at_utc TEXT NOT NULL)`.
  - Linhas de `used_attestation_nonces` podem ser removidas por manutenção offline somente quando `now_utc > expires_at_utc + 5 s`.

### 2.3 Mecanismo Concreto de Autenticação `human.owner` para Rollback (`ACH-05`, `ACH-10`, `S2-R5`, `S3-R5`)
- Toda operação `ROLLBACK_CHECKPOINT_SWITCH` exige `owner_rollback_authorization` assinado offline com **Ed25519** sobre os bytes UTF-8 de **RFC 8785 (JCS)** pós-`thoth-norm-v1` da estrutura de 11 campos (excluindo `signature_hex`):
  `{alg: "Ed25519", owner_key_id, operation: "ROLLBACK_CHECKPOINT_SWITCH", target_event_seq, allow_cross_branch_restore, observed_head_event_seq, observed_head_event_sha256, nonce, issued_at_utc, expires_at_utc, reason}`.
- Verificada contra `04_MEMORY/procedural/owner_public_keys.json` somente leitura (`owner_key_id` válida dentro de `[not_before_utc, not_after_utc]` e não revogada).
- **Igualdade de todos os campos externos espelhados:** se `rollback_request` espelhar `operation`, `target_event_seq` ou `allow_cross_branch_restore` fora de `owner_rollback_authorization`, qualquer divergência é rejeitada com **`THOTH-ERR-AUTH-401` (`UNSIGNED_FIELD_MISMATCH`)**; a política usa apenas os valores assinados.
- **Validade temporal:** timestamps RFC 3339 UTC estritos satisfazendo `0 < (expires_at_utc - issued_at_utc) <= 300 s`, `issued_at_utc <= now_utc + 5 s` e `now_utc <= expires_at_utc` (`401`).
- **Fronteira de alvo e cross-branch:** `target_event_seq` deve existir em `event_log` e satisfazer **`0 <= target_event_seq < head_event_seq`** (`400 INVALID_ROLLBACK_TARGET` se `>= head_event_seq` ou `head_event_seq == 0`). Se `allow_cross_branch_restore == false`, exigir `target_event_seq in ActivePath(current_head)` (`403 CROSS_BRANCH_RESTORE_FORBIDDEN`).
- **Anti-replay e concorrência:** esquema SQLite **`used_owner_nonces(nonce TEXT PRIMARY KEY, owner_key_id TEXT NOT NULL, target_event_seq INTEGER NOT NULL, payload_sha256 TEXT NOT NULL, expires_at_utc TEXT NOT NULL, used_at_utc TEXT NOT NULL)`**; `nonce` single-use em `BEGIN IMMEDIATE` (`401 OWNER_NONCE_REPLAY_DETECTED`) e `observed_head` exato (`409 STALE_OBSERVED_HEAD`).

---

## 3. Política Operacional Completa `P-MEM-01` (`04_MEMORY/procedural/write_policy_v0.1.yaml`) (`REV7.1-N3`) `(PROPOSTA)`

| Camada (`target_layer`) | Autenticação Exigida | Operações Permitidas | Pré-Condições Gerais | Erros de Bloqueio |
|---|---|---|---|---|
| **`WORKING`** | Runtime interno (`thoth.orchestrator`) | Contexto volátil em RAM (`ttl_seconds <= 3600`). | `session_id` e `request_id` presentes. | Nunca promove dados para `SEMANTIC`. |
| **`EPISODIC`** | Runtime interno (`thoth.orchestrator`, `thoth.memory`) | Logs técnicos append-only de auditoria, erros `THOTH-ERR-*` e hashes sem PII. | `P-EPI-01` obrigatória antes de persistir conversas reais (`episodic_user_content_enabled == false` por padrão). | `THOTH-ERR-POLICY-403` sem `P-EPI-01`. |
| **`SEMANTIC`** *(Escrita normal)* | `decision_attestation` HMAC-SHA256 válida (§2.2 Fase A) | `APPEND_CLAIM`, `APPEND_EVIDENCE`, `APPEND_UNDERCUT`, `APPEND_JUSTIFICATION`, `APPEND_CONFLICT`, `APPEND_RETRACTION`, `UPDATE_SOURCE_STATUS`. | Fase A pré-transação (`target_layer == "SEMANTIC"`, `semantic_write_permitted == true`, `write_autonomy_enabled == false`) + Fase B (§2.2: ledger/nonce antes do head; `observed_head` exato somente em operação nova) + pré-condições individuais por operação (§3.1 abaixo) antes de qualquer mutação. | `401`, `403`, `400`, `409` conforme §3.1 e §5. |
| **`SEMANTIC`** *(Rollback)* | `owner_rollback_authorization` Ed25519 válida (§2.3) | `ROLLBACK_CHECKPOINT_SWITCH` (`0 <= target_event_seq < head_event_seq`) | Assinatura Ed25519 sobre RFC 8785 JCS, igualdade de todos os campos espelhados, `used_owner_nonces`, `reason` não vazio, validade UTC (`<= 300 s`), `ActivePath` se `allow_cross_branch_restore == false`, `observed_head` exato e `BEGIN IMMEDIATE`. | `401` / `403` / `400` / `409`. |
| **`PROCEDURAL`** | **Nenhuma em runtime no v0.1 (`READ_ONLY`)** | Somente leitura verificada por SHA-256 no boot. | Alterações apenas offline com aprovação humana e novo hash. | `THOTH-ERR-POLICY-403`. |

### 3.1 Matriz Individual de Pré-Condições por Operação de Escrita Semântica (`REV7.1-N3`)

Todas as verificações abaixo executam **na ordem estrita Autenticação → Autorização → Ledger/Nonce → `observed_head` (operação nova) → Schema/Temporal → Quarentena/Status Intrínseco → Integridade Referencial**, sempre **antes de qualquer mutação** no `event_log`, `idempotency_ledger` ou `used_attestation_nonces`:

| Operação | 1. Autenticação & 2. Autorização | 3. Validade Temporal & Schema | 4. Quarentena & Status Intrínseco | 5. Integridade Referencial & Regras de Domínio |
|---|---|---|---|---|
| **`APPEND_CLAIM`** | Fase A (§2.2): HMAC válido, `target_layer == "SEMANTIC"`, `semantic_write_permitted == true`, `write_autonomy_enabled == false`. | `Claim.scope.valid_from < Claim.scope.valid_to` (RFC 3339 UTC estrito); `qualifiers` sem colisão (`QUALIFIER_KEY_COLLISION_AFTER_NORM`); `proposition_key` compatível com `propkey-v1`; racionais canônicos (`NON_CANONICAL_RATIONAL`) e dentro de `U_pred` (`OUT_OF_PHYSICAL_DOMAIN`); em `BOOLEAN`, `object_value == true` (rejeitar `NEGATE(false)` -> `400`); em `EXCLUSIVE_ENUM`, valor pertence a `D_pred`. | **`Claim.quarantine_state == NONE`**; **`Claim.lifecycle_status == ACTIVE`**; `Source[origin_source_id].status == ACTIVE` e `reliability_tier != TIER_0_PROPOSAL_QUARANTINE` (violação -> `403`). | `origin_source_id` existe no `ActivePath` com `license_spdx` e `content_sha256`; `proposition_key` existe ou é criada atomicamente com `timeless_scope` idêntico ao de `Claim.scope`; `claim_id` inédito. |
| **`APPEND_EVIDENCE`** *(Evidência direta `SUPPORTS` / `CONTESTS`)* | Idem Fase A (§2.2). | `stance in {SUPPORTS, CONTESTS}` (`stance == UNDERCUTS` exige `APPEND_UNDERCUT` -> `400`); `Evidence.scope.valid_from < Evidence.scope.valid_to` (RFC 3339 UTC estrito); `qualifiers` sem colisão; `excerpt_or_payload_hash` válido. | **`Evidence.quarantine_state == NONE`**; **`Evidence.intrinsic_status == ASSERTED_ACTIVE`** *(não se grava evidência já retratada via `APPEND_EVIDENCE` -> `400 INVALID_INITIAL_INTRINSIC_STATUS`)*; `Source[source_id].status == ACTIVE` e `reliability_tier != TIER_0_PROPOSAL_QUARANTINE` (`403`). | **`claim_id != null`** e `target_evidence_id == null` e `target_justification_id == null`; `Claim[claim_id]` existe no `ActivePath` com `quarantine_state == NONE` e `lifecycle_status == ACTIVE`; `Source[source_id]` existe com `license_spdx`/`content_sha256`; domínio/qualifiers de `Evidence.scope` idênticos aos de `Claim.scope` com sobreposição temporal não vazia; proibido `CONTESTS + NEGATE` em `EXCLUSIVE_ENUM`/`NUMERIC_INTERVAL` (`400`). |
| **`APPEND_UNDERCUT`** *(Ataque à admissibilidade `UNDERCUTS`)* | Idem Fase A (§2.2). | `stance == UNDERCUTS`; `Evidence.scope.valid_from < Evidence.scope.valid_to` (RFC 3339 UTC estrito); `qualifiers` sem colisão; `excerpt_or_payload_hash` e `rationale` preenchidos. | **`Evidence.quarantine_state == NONE`**; **`Evidence.intrinsic_status == ASSERTED_ACTIVE`** (`400 INVALID_INITIAL_INTRINSIC_STATUS` se já retratada); `Source[source_id].status == ACTIVE` e `reliability_tier != TIER_0_PROPOSAL_QUARANTINE` (`403` — propostas neurais jamais gravam undercut). | **`claim_id == null`** (`400` se preenchido); exatamente um entre `target_evidence_id` e `target_justification_id` não nulo; alvo existe no `ActivePath`, não-self e alvo não é `UNDERCUTS` (`400 NESTED_UNDERCUT_UNSUPPORTED_IN_V01`); `Source[source_id]` existe com `license_spdx`/`content_sha256`; domínio/qualifiers idênticos ao alvo e **sobreposição temporal não vazia com `target.scope`** (`400 UNDERCUT_OUT_OF_TARGET_SCOPE`). |

*(Nota: retratações posteriores de evidências ou undercutters ativos ocorrem exclusivamente via operação dedicada `APPEND_RETRACTION`, nunca gravando `RETRACTED_BY_SOURCE` via `APPEND_EVIDENCE` ou `APPEND_UNDERCUT`.)*

---

## 4. Exemplos JSON Normativos (`0.7.0-draft` — Placeholders Explícitos) `(PROPOSTA)`

### 4.1 `ValidationDecision` — Segmentação Decisória com Proveniência Uniforme (`ACH-04`, `REV7.1-N2`)
```json
{
  "envelope": {
    "contract_version": "0.7.0-draft",
    "request_id": "req-7001",
    "idempotency_key": "idem-cog-7001",
    "source_component": "thoth.cognitive@0.7.0-draft",
    "target_component": "thoth.orchestrator@0.7.0-draft",
    "timestamp_utc": "2026-12-07T20:15:00.000Z",
    "timeout_ms": 5000
  },
  "status": "OK",
  "payload": {
    "validation_decision_id": "val-7001",
    "engine_version": "thoth-cognitive-positive-temporal-0.7.0-draft",
    "rule_bundle_version": "positive-rules-v0.1.0-draft",
    "decision_attestation": {
      "alg": "HMAC-SHA256",
      "key_id": "cog-mem-hmac-k01",
      "issuer": "thoth.cognitive",
      "audience": "thoth.memory.write_policy",
      "validation_decision_id": "val-7001",
      "request_id": "req-7001",
      "idempotency_key": "idem-cog-7001",
      "nonce": "<UUIDV4_NONCE_PLACEHOLDER>",
      "issued_at_utc": "2026-12-07T20:15:00.000Z",
      "expires_at_utc": "2026-12-07T20:16:00.000Z",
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
      "overall_provenance_status": "PROVENANCE_UNIFORM",
      "slices": [
        {
          "segment_start_utc": "2026-12-07T18:00:00.000Z",
          "segment_end_utc": "2026-12-07T18:30:00.000Z",
          "raw_fde_value": "N",
          "quarantine_state": "NONE",
          "slot_consistency_status": "UNASSIGNED",
          "feasible_region_exact": [
            {"low_exact": "0/1", "low_closed": true, "high_exact": "+inf", "high_closed": false, "unit_si": "K"}
          ],
          "decision_status": "ABSTAINED_INSUFFICIENT_EVIDENCE",
          "open_conflict_ids": [],
          "provenance_tuple": {
            "active_claim_ids": [],
            "active_evidence_ids": [],
            "active_justification_ids": [],
            "active_source_ids": [],
            "evidence_state": {},
            "active_undercutter_ids": [],
            "undercutter_records": [],
            "fde_witnesses": {
              "positive_witness_claim_ids": [],
              "negative_witness_claim_ids": []
            }
          }
        },
        {
          "segment_start_utc": "2026-12-07T18:30:00.000Z",
          "segment_end_utc": "2026-12-07T19:00:00.000Z",
          "raw_fde_value": "N",
          "quarantine_state": "UNVERIFIED_PROPOSAL",
          "slot_consistency_status": "UNASSIGNED",
          "feasible_region_exact": [
            {"low_exact": "0/1", "low_closed": true, "high_exact": "+inf", "high_closed": false, "unit_si": "K"}
          ],
          "decision_status": "QUARANTINED_PROPOSAL",
          "open_conflict_ids": [],
          "provenance_tuple": {
            "active_claim_ids": [],
            "active_evidence_ids": [],
            "active_justification_ids": [],
            "active_source_ids": [],
            "evidence_state": {},
            "active_undercutter_ids": [],
            "undercutter_records": [],
            "fde_witnesses": {
              "positive_witness_claim_ids": [],
              "negative_witness_claim_ids": []
            }
          }
        }
      ]
    }
  },
  "extensions": {}
}
```

### 4.1b `QueryDecision` — Decisão Uniforme (`SUSTAINED`) com Proveniência Segmentada (`PROVENANCE_SEGMENTED`)
```json
{
  "proposition_key": "pk1:<PROPKEY_V1_SHA256_PLACEHOLDER>",
  "query_interval": {
    "start_utc": "2026-12-07T18:00:00.000Z",
    "end_utc": "2026-12-07T19:00:00.000Z"
  },
  "overall_decision_status": "SUSTAINED",
  "overall_provenance_status": "PROVENANCE_SEGMENTED",
  "slices": [
    {
      "segment_start_utc": "2026-12-07T18:00:00.000Z",
      "segment_end_utc": "2026-12-07T18:30:00.000Z",
      "raw_fde_value": "T",
      "quarantine_state": "NONE",
      "slot_consistency_status": "CONSISTENT_FEASIBLE_REGION",
      "feasible_region_exact": [
        {"low_exact": "293/1", "low_closed": true, "high_exact": "295/1", "high_closed": true, "unit_si": "K"}
      ],
      "decision_status": "SUSTAINED",
      "open_conflict_ids": [],
      "provenance_tuple": {
        "active_claim_ids": ["claim-a"],
        "active_evidence_ids": ["ev-a"],
        "active_justification_ids": [],
        "active_source_ids": ["src-a"],
        "evidence_state": {
          "ev-a": "EFFECTIVE_ACTIVE",
          "ev-b": "NOT_IN_SCOPE"
        },
        "active_undercutter_ids": [],
        "undercutter_records": [],
        "fde_witnesses": {
          "positive_witness_claim_ids": ["claim-a"],
          "negative_witness_claim_ids": []
        }
      }
    },
    {
      "segment_start_utc": "2026-12-07T18:30:00.000Z",
      "segment_end_utc": "2026-12-07T19:00:00.000Z",
      "raw_fde_value": "T",
      "quarantine_state": "NONE",
      "slot_consistency_status": "CONSISTENT_FEASIBLE_REGION",
      "feasible_region_exact": [
        {"low_exact": "293/1", "low_closed": true, "high_exact": "295/1", "high_closed": true, "unit_si": "K"}
      ],
      "decision_status": "SUSTAINED",
      "open_conflict_ids": [],
      "provenance_tuple": {
        "active_claim_ids": ["claim-b"],
        "active_evidence_ids": ["ev-b"],
        "active_justification_ids": [],
        "active_source_ids": ["src-b"],
        "evidence_state": {
          "ev-a": "NOT_IN_SCOPE",
          "ev-b": "EFFECTIVE_ACTIVE"
        },
        "active_undercutter_ids": [],
        "undercutter_records": [],
        "fde_witnesses": {
          "positive_witness_claim_ids": ["claim-b"],
          "negative_witness_claim_ids": []
        }
      }
    }
  ]
}
```

### 4.1c `QueryDecision` — Rastreabilidade Completa de `UNDERCUTS` Parcial no Tempo (`REV7.1-N2`)
```json
{
  "proposition_key": "pk1:<PROPKEY_V1_SHA256_PLACEHOLDER>",
  "query_interval": {
    "start_utc": "2026-12-07T18:00:00.000Z",
    "end_utc": "2026-12-07T19:00:00.000Z"
  },
  "overall_decision_status": "TEMPORALLY_SEGMENTED",
  "overall_provenance_status": "PROVENANCE_SEGMENTED",
  "slices": [
    {
      "segment_start_utc": "2026-12-07T18:00:00.000Z",
      "segment_end_utc": "2026-12-07T18:30:00.000Z",
      "raw_fde_value": "T",
      "quarantine_state": "NONE",
      "slot_consistency_status": "CONSISTENT_UNIQUE",
      "feasible_region_exact": null,
      "decision_status": "SUSTAINED",
      "open_conflict_ids": [],
      "provenance_tuple": {
        "active_claim_ids": ["claim-bool-1"],
        "active_evidence_ids": ["ev-1"],
        "active_justification_ids": [],
        "active_source_ids": ["src-sensor-1"],
        "evidence_state": {
          "ev-1": "EFFECTIVE_ACTIVE"
        },
        "active_undercutter_ids": [],
        "undercutter_records": [
          {
            "undercutter_id": "u-cal-1",
            "undercutter_status": "NOT_IN_SCOPE",
            "target_evidence_id": "ev-1",
            "target_justification_id": null,
            "source_id": "src-audit-cal",
            "scope": {
              "domain": "planta_piloto",
              "qualifiers": {},
              "valid_from": "2026-12-07T18:30:00.000Z",
              "valid_to": "2026-12-07T19:00:00.000Z"
            },
            "quarantine_state": "NONE"
          }
        ],
        "fde_witnesses": {
          "positive_witness_claim_ids": ["claim-bool-1"],
          "negative_witness_claim_ids": []
        }
      }
    },
    {
      "segment_start_utc": "2026-12-07T18:30:00.000Z",
      "segment_end_utc": "2026-12-07T19:00:00.000Z",
      "raw_fde_value": "N",
      "quarantine_state": "NONE",
      "slot_consistency_status": "UNASSIGNED",
      "feasible_region_exact": null,
      "decision_status": "ABSTAINED_INSUFFICIENT_EVIDENCE",
      "open_conflict_ids": [],
      "provenance_tuple": {
        "active_claim_ids": [],
        "active_evidence_ids": [],
        "active_justification_ids": [],
        "active_source_ids": [],
        "evidence_state": {
          "ev-1": "EFFECTIVE_UNDERCUT"
        },
        "active_undercutter_ids": ["u-cal-1"],
        "undercutter_records": [
          {
            "undercutter_id": "u-cal-1",
            "undercutter_status": "EFFECTIVE_ACTIVE_UNDERCUT",
            "target_evidence_id": "ev-1",
            "target_justification_id": null,
            "source_id": "src-audit-cal",
            "scope": {
              "domain": "planta_piloto",
              "qualifiers": {},
              "valid_from": "2026-12-07T18:30:00.000Z",
              "valid_to": "2026-12-07T19:00:00.000Z"
            },
            "quarantine_state": "NONE"
          }
        ],
        "fde_witnesses": {
          "positive_witness_claim_ids": [],
          "negative_witness_claim_ids": []
        }
      }
    }
  ]
}
```
*(Exemplo §4.1c demonstra simultaneamente `REV7.1-N1` — domínio `BOOLEAN` usando `CONSISTENT_UNIQUE` e `UNASSIGNED` com `feasible_region_exact: null` — e `REV7.1-N2` — rastreabilidade completa do undercutter `u-cal-1` separado de `active_evidence_ids` e `evidence_state`.)*

### 4.2 `ABSTAINED_UNIDENTIFIABLE` com Contadores Observados vs. Totais Completos (`ACH-07`)
```json
{
  "query_target": "x",
  "decision_status": "ABSTAINED_UNIDENTIFIABLE",
  "observation_model_ref": {
    "model_id": "obs-model-positive-int-sum",
    "model_version": "0.3.0",
    "admissibility_basis": "H_admissible = {(x,y) in Z+ x Z+ : 1 <= x <= 9, 1 <= y <= 9}",
    "enumeration_order_spec": "lexicographic_tuple_asc(x, y)",
    "max_hypotheses": 81,
    "enumeration_complete": false,
    "evaluated_hypothesis_count": 17,
    "observed_consistent_count": 2,
    "observed_distinct_answer_count": 2,
    "total_consistent_hypothesis_count": null,
    "total_distinct_query_answer_count": null,
    "observation_set_sha256": "<OBSERVATION_SET_SHA256_PLACEHOLDER>",
    "observed_output": {"x_plus_y": 10},
    "divergent_witness_hypotheses": [
      {"x": 1, "y": 9},
      {"x": 2, "y": 8}
    ],
    "divergent_query_values": [1, 2],
    "missing_discriminating_observation": "Necessária observação adicional independente que reduza total_distinct_query_answer_count para 1 sob enumeração completa."
  }
}
```

### 4.3 `Rollback` com Assinatura Ed25519 Offline do Responsável (`ACH-05`, `ACH-10`)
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
      "allow_cross_branch_restore": true,
      "observed_head_event_seq": 7,
      "observed_head_event_sha256": "<EVENT_SEQ_7_SHA256_PLACEHOLDER>",
      "nonce": "<UUIDV4_OWNER_NONCE_PLACEHOLDER>",
      "issued_at_utc": "2026-12-07T20:15:00.000Z",
      "expires_at_utc": "2026-12-07T20:20:00.000Z",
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
| `THOTH-ERR-SCHEMA-400` | Schema inválido, `INVALID_TEMPORAL_INTERVAL` (`valid_from >= valid_to`), `INVALID_UTC_TIMESTAMP`, `OUT_OF_PHYSICAL_DOMAIN`, `NON_CANONICAL_RATIONAL`, `QUALIFIER_KEY_COLLISION_AFTER_NORM`, `UNBOUNDED_HYPOTHESIS_DOMAIN_UNSUPPORTED_IN_V01`, `INVALID_ROLLBACK_TARGET` (`target_event_seq >= head_event_seq`), `INVALID_INITIAL_INTRINSIC_STATUS` (`intrinsic_status != ASSERTED_ACTIVE` em `APPEND_EVIDENCE`/`APPEND_UNDERCUT`), `CONTESTS+NEGATE` em domínio multivalorado, `UNDERCUTS` com `claim_id != null`, sem alvo válido, fora da janela temporal do alvo (`UNDERCUT_OUT_OF_TARGET_SCOPE`) ou `NESTED_UNDERCUT_UNSUPPORTED_IN_V01` | Rejeita sem mutação. |
| `THOTH-ERR-VERSION-400` | `contract_version` incompatível ou não negociada | Aborta chamada. |
| `THOTH-ERR-AUTH-401` | `key_id`/`owner_key_id` inválida ou revogada, assinatura HMAC/Ed25519 inválida, `TTL <= 0` ou `TTL > max`, expiração ou emissão futura além do clock skew (`5 s`), `audience`/`request_id`/`target_layer`/`payload_sha256` divergentes, `UNSIGNED_FIELD_MISMATCH`, `ATTESTATION_REPLAY_DETECTED` ou `OWNER_NONCE_REPLAY_DETECTED` | Bloqueia escrita; registra alerta de segurança. |
| `THOTH-ERR-POLICY-403` | Violação de `P-MEM-01`: `semantic_write_permitted == false`, quarentena (`Claim`, `Evidence` ou `Source TIER_0`), autonomia neural, `CROSS_BRANCH_RESTORE_FORBIDDEN`, escrita em `PROCEDURAL` ou conversa real em `EPISODIC` sem `P-EPI-01` | Bloqueia escrita; registra `SECURITY_BLOCK`. |
| `THOTH-ERR-TIMEOUT-408` | Estouro de `timeout_ms` | Fail-closed: nunca presume aprovação cognitiva. |
| `THOTH-ERR-IDEMPOTENCY-409` | Mesmo `idempotency_key` com `payload_sha256` divergente | Rejeita sem mutação. |
| `THOTH-ERR-CONFLICT-409` | `STALE_OBSERVED_HEAD` (`observed_head_event_seq` ou hash diverge do `head_pointer` atual em **operação nova** ou rollback) | Aborta `BEGIN IMMEDIATE`; exige reavaliação sobre o head atual. |
| `THOTH-ERR-CYCLE-422` | Ciclo positivo de justificativa sem folha base | Rejeita derivação (`BLOCKED_CYCLE`). |
| `THOTH-ERR-INTEGRITY-500` | Quebra da cadeia global `prev_global_event_sha256` ou falha na restauração SQLite WAL | Comuta Memória para `read-only` de emergência. |
| `THOTH-ERR-NEURAL-UNAVAILABLE-503` | `THOTH NEURAL` indisponível ou OOM | Degrada para Cognitive-Only ou erro explícito. |
