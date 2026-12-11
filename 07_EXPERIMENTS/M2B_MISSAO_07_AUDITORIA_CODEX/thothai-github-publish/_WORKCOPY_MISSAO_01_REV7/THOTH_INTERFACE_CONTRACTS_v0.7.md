# THOTH_INTERFACE_CONTRACTS_v0.7 — Contratos (`0.7.0-draft`), `decision_attestation`, Ed25519 Owner Auth e `P-MEM-01`

**Projeto:** THOTH.ai  
**Versão dos Contratos:** `0.7.0-draft` *(**especificação textual revisada — NÃO é contrato executável nem está congelada**; schemas JSON Schema executáveis, modelos Pydantic v2, testes de vetores oficiais RFC 8785 e testes produtor/consumidor só serão criados e congelados no Marco `M1` após auditoria independente e decisão expressa em `M0`)*  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV7/THOTH_INTERFACE_CONTRACTS_v0.7.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/` (v0.1), `_WORKCOPY_MISSAO_01_REV2/` (v0.2), `_WORKCOPY_MISSAO_01_REV3/` (v0.3), `_WORKCOPY_MISSAO_01_REV4/` (v0.4), `_WORKCOPY_MISSAO_01_REV5/` (v0.5) e `_WORKCOPY_MISSAO_01_REV6/` (v0.6) `(FATO DA PASTA)`

---

## 1. Registro de Alterações REV7 (`v0.6` → `v0.7` / `0.7.0-draft`)

| Achado da Auditoria REV6 | Correção Contratual Aplicada em `0.7.0-draft` (REV7) |
|---|---|
| **ACH-02 (`BLOQUEADOR` — `APPEND_UNDERCUT` simplificado)** | `APPEND_UNDERCUT` exige `claim_id == null`, `Evidence.quarantine_state == NONE`, `Source` `ACTIVE` fora de `TIER_0_PROPOSAL_QUARANTINE`, alvo válido não-undercut e **sobreposição temporal não vazia com o alvo** (removida a menção imprópria a "cobrindo a fatia" na regra de escrita em `P-MEM-01`). |
| **ACH-03 (`SIGNIFICATIVO` — `semantic_write_permitted`, `target_layer` & head)** | Adicionadas na validação pré-transação (§2.2) a igualdade `target_layer == request.target_layer` (`401`) e a autorização `semantic_write_permitted == true` (`403`, bloqueando antes da consulta ao ledger/nonce); alinhada a pré-condição (6) de `P-MEM-01` para restringir a comparação de `observed_head` exclusivamente a operações novas. |
| **ACH-04 (`SIGNIFICATIVO` — `ProvenanceTuple` & exemplos JSON)** | Definido `overall_provenance_status in {"PROVENANCE_UNIFORM", "PROVENANCE_SEGMENTED"}`; definido `evidence_state` como mapa `{evidence_id: effective_status}` restrito ao enum de `effective_status`; incluído `fde_witnesses` no `ProvenanceTuple`; corrigido integralmente o exemplo JSON §4.1 (sem contradição `UNASSIGNED` vs. IDs ativos e sem `"ACTIVE"`) e adicionado exemplo §4.1b ilustrando decisão uniforme + `PROVENANCE_SEGMENTED`. |
| **ACH-05 & ACH-10 (`SIGNIFICATIVO` / `MENOR` — Rollback Ed25519)** | Restaurados em §2.3 o schema SQLite completo de `used_owner_nonces` e a especificação `(RFC 8785 JCS pós-thoth-norm-v1, excluindo signature_hex)`; estendida a igualdade obrigatória externo vs. assinado (`401 UNSIGNED_FIELD_MISMATCH`) para **todos** os campos espelhados (`operation`, `target_event_seq`, `allow_cross_branch_restore`); definido erro `THOTH-ERR-POLICY-403 / CROSS_BRANCH_RESTORE_FORBIDDEN`; exigido `0 <= target_event_seq < head_event_seq` (`INVALID_ROLLBACK_TARGET`, eliminando rollback *no-op*). |
| **ACH-07 & ACH-12 (`SIGNIFICATIVO` / `MENOR` — Identificabilidade §4.2)** | Atualizado §4.2 com `enumeration_order_spec`, contadores observados (`evaluated_hypothesis_count`, `observed_consistent_count`, `observed_distinct_answer_count`), totais globais nuláveis (`total_* == null` quando `enumeration_complete == false`) e código `UNBOUNDED_HYPOTHESIS_DOMAIN_UNSUPPORTED_IN_V01` em §5. |
| **ACH-08 & ACH-11 (`SIGNIFICATIVO` / `MENOR` — `qualifiers`, racionais & UTC)** | Explicitados `QUALIFIER_KEY_COLLISION_AFTER_NORM`, `NON_CANONICAL_RATIONAL` (rejeição wire de `"2/4"`, `"-0/1"`, `"01/2"`, float/decimal) e parsing **RFC 3339 UTC estrito** (rejeitando timestamps *naive* sem `Z`/offset) em §2.1–§2.3 e §5. |
| **REC-03 (`ADOTADA` — Retenção de nonces e metadado de replay)** | Documentada limpeza segura de `used_attestation_nonces` apenas após `expires_at_utc + 5 s` (preservando sempre `idempotency_ledger`) e explicitado metadado externo `idempotent_replay: true` nas respostas de replay. |

---

## 2. Protocolo Operacional `decision_attestation` e Autenticação Ed25519 de Rollback (`S1-R4`–`S3-R4`, `S1-R5`–`S3-R5`, `ACH-03`, `ACH-05`, `ACH-08`, `ACH-10`, `ACH-11`, `REC-03`) `(PROPOSTA)`

### 2.1 Pipeline de Canonicalização para Hash, Assinatura e Racionais
1. **Etapa 1 — Normalização de Entrada (`thoth-norm-v1`):** normalização Unicode `NFC` explícita (e `strip`/`casefold` conforme regras de `propkey-v1`) aplicada às strings antes da serialização — nunca atribuída ao RFC 8785. Colisões entre chaves distintas de `qualifiers` após `strip + NFC + casefold` são rejeitadas com **`THOTH-ERR-SCHEMA-400` (`QUALIFIER_KEY_COLLISION_AFTER_NORM`)** (`ACH-08`).
2. **Etapa 2 — Canonicalização RFC 8785 (JCS):** biblioteca/implementação estritamente conforme ao RFC 8785 (ordenação de chaves por unidades de código **UTF-16** e formatação numérica **ECMAScript**, incluindo `-0 -> 0`). **Proibido substituir por `json.dumps(sort_keys=True)`.** Somente habilitada após aprovação nos vetores oficiais RFC 8785 Apêndice B em `M1` (`EXP-C8a`).
3. **Racionais wire/hash (`B3-R5`, `ACH-11`):** racionais finitos trafegam exclusivamente como strings ASCII reduzidas `numerator/denominator` com `denominator > 0`, `gcd(abs(numerator), denominator) == 1`, sem zeros à esquerda, sem `+` em numerador positivo e zero exclusivamente `"0/1"`; infinitos exclusivamente `"-inf"` ou `"+inf"`. Na camada wire/hash canônica, entradas não reduzidas ou não canônicas (`"2/4"`, `"-0/1"`, `"01/2"`, denominador `0`, floats ou decimais arredondados) são **rejeitadas com `THOTH-ERR-SCHEMA-400` (`NON_CANONICAL_RATIONAL`)**.
4. **Timestamps (`ACH-11`):** todo timestamp (`issued_at_utc`, `expires_at_utc`, `valid_from`, `valid_to`, `timestamp_utc`) exige formato **RFC 3339 UTC estrito** com sufixo `Z` ou offset explícito normalizado para UTC; timestamps *naive* (sem timezone) são rejeitados com `THOTH-ERR-SCHEMA-400` (`INVALID_UTC_TIMESTAMP`).

### 2.2 Regras Estritas de `decision_attestation` (`HMAC-SHA256`, `ACH-03`, `REC-03`)
- **Estrutura assinada obrigatória (RFC 8785 JCS pós-`thoth-norm-v1`, excluindo `attestation_mac`):**
  `{alg, key_id, issuer, audience, validation_decision_id, request_id, idempotency_key, nonce, issued_at_utc, expires_at_utc, target_layer, semantic_write_permitted, observed_head_event_seq, observed_head_event_sha256, canonical_payload_sha256}`.
- **Fase A — Autenticação e autorização ANTES da transação (`ACH-03`):**
  1. Validar MAC `HMAC-SHA256`, `alg == "HMAC-SHA256"`, `key_id` válida dentro de `[not_before_utc, not_after_utc]` e não revogada, `issuer == "thoth.cognitive"`, `audience == "thoth.memory.write_policy"`, igualdade exata de `request_id`, `idempotency_key`, **`target_layer == request.target_layer`** e `canonical_payload_sha256`, além de validade temporal estrita RFC 3339 UTC: `0 < (expires_at_utc - issued_at_utc) <= 60 s`, `issued_at_utc <= now_utc + 5 s` e `now_utc <= expires_at_utc`. Qualquer falha -> **`THOTH-ERR-AUTH-401`**.
  2. **Checagem obrigatória de permissão semântica antes do ledger (`ACH-03`):** para qualquer requisição com `target_layer == "SEMANTIC"`, exigir **`semantic_write_permitted == true`** antes de consultar `used_attestation_nonces` ou `idempotency_ledger`. Se `semantic_write_permitted == false`, rejeitar imediatamente com **`THOTH-ERR-POLICY-403`** sem registrar nonce e sem devolver recibo prévio.
- **Fase B — Ordem normativa dentro da transação atômica (`BEGIN IMMEDIATE`):**
  1. **Consulta a `used_attestation_nonces`:** se `nonce` já existe e `(idempotency_key, payload_sha256)` coincidem exatamente com o registro consumido e com o `idempotency_ledger` concluído, retornar o `receipt_json` armazenado com metadado de envelope **`idempotent_replay = true`** sem nova escrita, sem novo evento e **sem comparar `observed_head`**. Se qualquer vínculo divergir -> **`THOTH-ERR-AUTH-401` (`ATTESTATION_REPLAY_DETECTED`)**.
  2. **Consulta a `idempotency_ledger`:** se `idempotency_key` já existe e `payload_sha256` diverge -> **`THOTH-ERR-IDEMPOTENCY-409`**. Se `payload_sha256` coincide e a `nonce` é nova (ex.: retry pós-expiração da attestation anterior com nova attestation válida autorizada), registrar a nova `nonce` em `used_attestation_nonces` vinculada ao mesmo ledger, retornar o `receipt_json` original com **`idempotent_replay = true`**, sem comparar `observed_head` e sem criar novo evento.
  3. **Verificação de `observed_head` (SOMENTE para operação nova — `nonce` e `idempotency_key` inéditas):** exigir `head_pointer.head_event_seq == observed_head_event_seq` **E** `event_log[head].event_sha256 == observed_head_event_sha256`. Divergência -> abortar transação e retornar **`THOTH-ERR-CONFLICT-409` (`STALE_OBSERVED_HEAD`)**.
  4. **Escrita atômica e commit:** validar pré-condições de domínio de `P-MEM-01`, gravar evento em `event_log` e inserir `idempotency_ledger` + `used_attestation_nonces` na mesma transação `BEGIN IMMEDIATE`.
- **Esquema SQLite e política de retenção (`REC-03`):**
  - `idempotency_ledger(idempotency_key TEXT PRIMARY KEY, payload_sha256 TEXT NOT NULL, receipt_json TEXT NOT NULL, created_at_utc TEXT NOT NULL)` *(preservado enquanto a política de retenção de idempotência estiver ativa; nunca apagado pela limpeza de nonces)*.
  - `used_attestation_nonces(nonce TEXT PRIMARY KEY, idempotency_key TEXT NOT NULL REFERENCES idempotency_ledger(idempotency_key), payload_sha256 TEXT NOT NULL, expires_at_utc TEXT NOT NULL)`.
  - **Limpeza segura de nonces (`REC-03`):** linhas de `used_attestation_nonces` podem ser removidas por rotina offline/manutenção **somente** quando `now_utc > expires_at_utc + 5 s` (pois qualquer attestation expirada além do skew já é rejeitada na Fase A antes da consulta à tabela), preservando intacto o `idempotency_ledger`.

### 2.3 Mecanismo Concreto de Autenticação `human.owner` para Rollback (`ACH-05`, `ACH-10`, `S2-R5`, `S3-R5`)
- Toda operação `ROLLBACK_CHECKPOINT_SWITCH` exige `owner_rollback_authorization` assinado offline com **Ed25519** e verificado contra a chave pública somente leitura em `04_MEMORY/procedural/owner_public_keys.json`.
- **Estrutura integral assinada (`RFC 8785 JCS` pós-`thoth-norm-v1`, excluindo `signature_hex` — `ACH-05`):**
  `{alg: "Ed25519", owner_key_id, operation: "ROLLBACK_CHECKPOINT_SWITCH", target_event_seq, allow_cross_branch_restore, observed_head_event_seq, observed_head_event_sha256, nonce, issued_at_utc, expires_at_utc, reason}`.
- **Igualdade obrigatória de TODOS os campos externos espelhados (`ACH-05`):** a política opera exclusivamente sobre os valores assinados dentro de `owner_rollback_authorization`. Se `rollback_request` espelhar fora do objeto assinado qualquer um dos campos **`operation`**, **`target_event_seq`** ou **`allow_cross_branch_restore`**, cada cópia externa deve coincidir exatamente com o respectivo campo assinado; qualquer divergência é rejeitada imediatamente com **`THOTH-ERR-AUTH-401` (`UNSIGNED_FIELD_MISMATCH`)**.
- **Validade de identidade e temporal (`S2-R5`, `ACH-11`):** exigir `alg == "Ed25519"`, `owner_key_id` presente em `owner_public_keys.json`, dentro de `[not_before_utc, not_after_utc]` e não revogada, `operation == "ROLLBACK_CHECKPOINT_SWITCH"`, `reason` não vazio, assinatura Ed25519 válida sobre RFC 8785 JCS, e timestamps RFC 3339 UTC estritos satisfazendo `0 < (expires_at_utc - issued_at_utc) <= 300 s`, `issued_at_utc <= now_utc + 5 s` e `now_utc <= expires_at_utc` (falha -> `THOTH-ERR-AUTH-401`).
- **Fronteira de alvo anti-*no-op* (`ACH-10`) e escopo cross-branch (`ACH-05`):**
  - Exigir que `target_event_seq` exista no `event_log` e satisfaça **`0 <= target_event_seq < head_event_seq`** (se `target_event_seq >= head_event_seq` — inclusive `target_event_seq == head_event_seq` — ou `head_event_seq == 0`, rejeitar com **`THOTH-ERR-SCHEMA-400` (`INVALID_ROLLBACK_TARGET`)**, eliminando rollbacks *no-op*).
  - Se `allow_cross_branch_restore == false`, exigir `target_event_seq in ActivePath(current_head)`; em caso contrário, rejeitar com **`THOTH-ERR-POLICY-403` (`CROSS_BRANCH_RESTORE_FORBIDDEN`)**. Se `allow_cross_branch_restore == true`, a restauração cross-branch é autorizada pela assinatura explícita do responsável, sujeita a todas as checagens de integridade da cadeia global.
- **Anti-replay, esquema SQLite restaurado (`ACH-05`) e concorrência:**
  - Esquema normativo SQLite: **`used_owner_nonces(nonce TEXT PRIMARY KEY, owner_key_id TEXT NOT NULL, target_event_seq INTEGER NOT NULL, payload_sha256 TEXT NOT NULL, expires_at_utc TEXT NOT NULL, used_at_utc TEXT NOT NULL)`**.
  - Dentro de `BEGIN IMMEDIATE`, `nonce` é estritamente single-use (reuso -> `THOTH-ERR-AUTH-401` / `OWNER_NONCE_REPLAY_DETECTED`) e `observed_head_event_seq`/`observed_head_event_sha256` devem coincidir com o head atual (divergência -> `THOTH-ERR-CONFLICT-409` / `STALE_OBSERVED_HEAD`). Nenhum componente de runtime possui a chave privada Ed25519 do responsável.

---

## 3. Política Operacional Completa `P-MEM-01` (`04_MEMORY/procedural/write_policy_v0.1.yaml`) `(PROPOSTA)`

| Camada (`target_layer`) | Autenticação Exigida | Operações Permitidas | Pré-Condições Obrigatórias | Erros de Bloqueio |
|---|---|---|---|---|
| **`WORKING`** | Runtime interno (`thoth.orchestrator`) | Contexto volátil em RAM (`ttl_seconds <= 3600`). | `session_id` e `request_id` presentes. | Nunca promove dados para `SEMANTIC`. |
| **`EPISODIC`** | Runtime interno (`thoth.orchestrator`, `thoth.memory`) | Logs técnicos append-only de auditoria, erros `THOTH-ERR-*` e hashes sem PII. | Política LGPD `P-EPI-01` obrigatória antes de persistir conversas reais (`episodic_user_content_enabled == false` por padrão). | `THOTH-ERR-POLICY-403` se tentar gravar conversa real sem `P-EPI-01`. |
| **`SEMANTIC`** *(Escrita normal)* | `decision_attestation` HMAC-SHA256 válida com `target_layer == "SEMANTIC"` e `semantic_write_permitted == true` (§2.2) | `APPEND_EVIDENCE`, `APPEND_CLAIM`, `APPEND_JUSTIFICATION`, `APPEND_CONFLICT`, `APPEND_UNDERCUT`, `APPEND_RETRACTION`, `UPDATE_SOURCE_STATUS`. | (1) `semantic_write_permitted == true` (checado antes do ledger); (2) para `APPEND_CLAIM`/`APPEND_EVIDENCE(SUPPORTS/CONTESTS)`: `Claim.quarantine_state == NONE`, `Claim.lifecycle_status == ACTIVE`, `Evidence.quarantine_state == NONE` e `Evidence.claim_id != null`; (3) `Source.status == ACTIVE` e `Source.reliability_tier != TIER_0_PROPOSAL_QUARANTINE` com `license_spdx` e `content_sha256`; (4) `Scope` com `valid_from < valid_to` e `qualifiers` sem colisão pós-NFC/casefold; (5) **para `APPEND_UNDERCUT` (`ACH-02`):** `claim_id == null`, `Evidence.quarantine_state == NONE`, `Source` elegível (`ACTIVE`, fora de `TIER_0`), alvo único existente no `ActivePath` (não-self, não-`UNDERCUTS`), domínio/qualifiers idênticos ao alvo e **sobreposição temporal não vazia com o escopo do alvo**; (6) **somente para operação nova (`ACH-03`):** `observed_head_event_seq` e hash idênticos ao head atual *(replays idempotentes autenticados retornam recibo do ledger antes da checagem de head)*; (7) `write_autonomy_enabled == false`. | `401` (auth/TTL/nonce/key/target_layer), `403` (semantic_write_permitted=false, quarentena, autonomia), `400` (schema/intervalo/racional/colisão/undercut), `409` (head obsoleto em operação nova ou idempotência divergente). |
| **`SEMANTIC`** *(Rollback)* | **`owner_rollback_authorization` Ed25519 válida** (§2.3) | `ROLLBACK_CHECKPOINT_SWITCH` (**`0 <= target_event_seq < head_event_seq`**) | Assinatura Ed25519 válida sobre RFC 8785 JCS, igualdade de todos os campos externos espelhados (`operation`, `target_event_seq`, `allow_cross_branch_restore`), `nonce` inédito em `used_owner_nonces`, `reason` não vazio, validade temporal UTC estrita (`0 < exp - iat <= 300s`, `iat <= now+5s`, `now <= exp`), `ActivePath` quando `allow_cross_branch_restore == false`, `observed_head` exato e `BEGIN IMMEDIATE`. | `401` / `403` / `400` / `409`. |
| **`PROCEDURAL`** | **Nenhuma em runtime no v0.1 (`READ_ONLY`)** | Somente leitura verificada por SHA-256 no boot. | Alterações apenas offline com aprovação humana e novo hash. | `THOTH-ERR-POLICY-403` para qualquer mutação em runtime. |

---

## 4. Exemplos JSON Normativos (`0.7.0-draft` — Placeholders Explícitos) `(PROPOSTA)`

### 4.1 `ValidationDecision` — Segmentação Decisória com Proveniência Uniforme (`ACH-04` Corrigido)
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

### 4.1b `QueryDecision` — Decisão Uniforme (`SUSTAINED`) com Proveniência Segmentada (`PROVENANCE_SEGMENTED`, `ACH-04`)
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
        "fde_witnesses": {
          "positive_witness_claim_ids": ["claim-b"],
          "negative_witness_claim_ids": []
        }
      }
    }
  ]
}
```
*(Os exemplos §4.1 e §4.1b demonstram de forma coerente os dois valores fechados de `overall_provenance_status` — `PROVENANCE_UNIFORM` e `PROVENANCE_SEGMENTED` — bem como o uso estrito do enum de `effective_status` em `evidence_state` e a preservação de `fde_witnesses`.)*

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
*(No exemplo acima, a parada antecipada ocorre após avaliar 17 hipóteses em ordem lexicográfica `(1,1)..(2,8)` encontrando as duas primeiras testemunhas divergentes `(1,9)` e `(2,8)`: `enumeration_complete == false`, os contadores observados registram `17 / 2 / 2`, e os totais globais permanecem explicitamente `null`. Quando `enumeration_complete == true`, os campos `total_*` trazem os totais exatos, ex.: `9` e `9`.)*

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

## 5. Taxonomia de Erros (`ThothError` — Atualizada REV7)

| Código | Significado | Ação Fail-Closed |
|---|---|---|
| `THOTH-ERR-SCHEMA-400` | Schema inválido, `INVALID_TEMPORAL_INTERVAL` (`valid_from >= valid_to`), `INVALID_UTC_TIMESTAMP`, `OUT_OF_PHYSICAL_DOMAIN`, `NON_CANONICAL_RATIONAL`, `QUALIFIER_KEY_COLLISION_AFTER_NORM`, `UNBOUNDED_HYPOTHESIS_DOMAIN_UNSUPPORTED_IN_V01`, `INVALID_ROLLBACK_TARGET` (`target_event_seq >= head_event_seq`), `CONTESTS+NEGATE` em domínio multivalorado, `UNDERCUTS` com `claim_id != null`, sem alvo válido, fora da janela temporal do alvo (`UNDERCUT_OUT_OF_TARGET_SCOPE`) ou `NESTED_UNDERCUT_UNSUPPORTED_IN_V01` | Rejeita sem mutação. |
| `THOTH-ERR-VERSION-400` | `contract_version` incompatível ou não negociada | Aborta chamada. |
| `THOTH-ERR-AUTH-401` | `key_id`/`owner_key_id` inválida ou revogada, assinatura HMAC/Ed25519 inválida, `TTL <= 0` ou `TTL > max`, expiração ou emissão futura além do clock skew (`5 s`), `audience`/`request_id`/`target_layer`/`payload_sha256` divergentes, `UNSIGNED_FIELD_MISMATCH` (divergência entre campo espelhado e campo assinado em rollback), `ATTESTATION_REPLAY_DETECTED` ou `OWNER_NONCE_REPLAY_DETECTED` | Bloqueia escrita; registra alerta de segurança. |
| `THOTH-ERR-POLICY-403` | Violação de `P-MEM-01`: `semantic_write_permitted == false`, quarentena (`Claim` ou `Evidence` ou `Source TIER_0`), autonomia neural, `CROSS_BRANCH_RESTORE_FORBIDDEN` (`allow_cross_branch_restore == false` com alvo fora de `ActivePath`), escrita em `PROCEDURAL` ou conversa real em `EPISODIC` sem `P-EPI-01` | Bloqueia escrita; registra `SECURITY_BLOCK`. |
| `THOTH-ERR-TIMEOUT-408` | Estouro de `timeout_ms` | Fail-closed: nunca presume aprovação cognitiva. |
| `THOTH-ERR-IDEMPOTENCY-409` | Mesmo `idempotency_key` com `payload_sha256` divergente | Rejeita sem mutação. |
| `THOTH-ERR-CONFLICT-409` | `STALE_OBSERVED_HEAD` (`observed_head_event_seq` ou hash diverge do `head_pointer` atual em **operação nova** ou rollback) | Aborta `BEGIN IMMEDIATE`; exige reavaliação sobre o head atual. |
| `THOTH-ERR-CYCLE-422` | Ciclo positivo de justificativa sem folha base | Rejeita derivação (`BLOCKED_CYCLE`). |
| `THOTH-ERR-INTEGRITY-500` | Quebra da cadeia global `prev_global_event_sha256` ou falha na restauração SQLite WAL | Comuta Memória para `read-only` de emergência. |
| `THOTH-ERR-NEURAL-UNAVAILABLE-503` | `THOTH NEURAL` indisponível ou OOM | Degrada para Cognitive-Only ou erro explícito. |
