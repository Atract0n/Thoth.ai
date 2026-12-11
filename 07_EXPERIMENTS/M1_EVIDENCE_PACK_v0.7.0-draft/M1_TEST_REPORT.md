# M1_TEST_REPORT — Resultados Reais de Testes, Matriz de Rastreabilidade e Mapeamento `EXP-I1` / `EXP-C` / `INF-T`

**Projeto:** THOTH.ai *(Privado e Proprietário — `D-019`)*  
**Marco:** `M1` (`0.7.0-draft` — não congelado)  
**Data da Execução:** `07/12/2026`  
**Log Verbatim de Reprodução Limpa:** `M1_PYTEST_LOG.txt` (`SHA-256: 1BBE692328FF5D2E2246CA0933BD9D8EB0EBE5E2F5982EA2533576FAD284810B`)

---

## 1. Resumo Real da Execução (`pytest`)

| Métrica | Execução em `_M1_WORKSPACE/` | Execução em Cópia Limpa Extraída do ZIP (`thoth_ai_m1_v0.7.0-draft.zip`) |
|---|---|---|
| **Comando exato** | `python.exe -m pytest -vv --tb=short` | `python.exe -m pytest -vv --tb=short` |
| **Ambiente** | `win32`, `Python 3.15.1`, `pytest 9.2.0`, `pluggy 1.7.0` | `win32`, `Python 3.15.1`, `pytest 9.2.0`, `pluggy 1.7.0` |
| **Total coletado e executado** | **58** | **58** |
| **Aprovados (`PASSED`)** | **58** | **58** |
| **Falhos (`FAILED`)** | **0** | **0** |
| **Ignorados (`SKIPPED`)** | **0** | **0** |
| **Duração** | `2,34 s` | `2,64 s` |
| **Exit code** | **`0`** | **`0`** |

> **Registro Transparente de Falha Intermediária Corrigida (Não Ocultada):** na primeira execução exploratória da suíte (`54 passed, 1 failed`), o teste parametrizado em `test_jcs_rfc8785_vectors.py` falhou devido a um erro na expectativa manuscrita do caso `0.00000099999999999999995` (que em IEEE 754 binary64 arredonda para `0x3eb0c6f7a0b5ed8d = 1e-6 -> "0.000001"` segundo RFC 8785) e em seguida no dígito final de `0x3eb0c6f7a0b5ed8c` (`9.999999999999997e-7`). O caso foi corrigido com `struct.unpack("!d", ...)` exato no commit `ec779e5`, sem alterar o código de produção `rfc8785_jcs.py`, atingindo `58/58 passed` (`exit code 0`).

---

## 2. Matriz de Rastreabilidade (`Requisito M1 -> Arquivo -> Teste -> Resultado`)

| Submarco / Requisito | Arquivo(s) de Implementação | Arquivo(s) e Caso(s) de Teste Executados | Resultado Real |
|---|---|---|---|
| **M1-A:** Fundação, mapa 13 pastas, lock, licenças `D-019` | `pyproject.toml`, `requirements.lock`, `NOTICE_PROPRIETARY.md`, `THIRD_PARTY_LICENSES.md`, `README.md` | Reprodução limpa pós-extração do ZIP (`M1_PYTEST_LOG.txt`) + auditoria `importlib.metadata` (21 pacotes 100% permissivos) | **PASS** |
| **M1-B:** 5 JSON Schemas Draft 2020-12 (`0.7.0-draft`), Pydantic v2, invariantes semânticos cruzados | `09_INTEGRATION_RUNTIME/schemas/v0.7.0/*.schema.json`, `schema_registry.py`, `models_pydantic.py`, `errors.py` | `test_contracts_v070.py` (`11` testes: exemplos §4.1, §4.1b, §4.1c, §4.2, §4.3; `UNDERCUTS` `claim_id=null`; racionais reduzidos; tabela §4.4; autoaresta `Justification`) | **11/11 PASS** |
| **M1-B / EXP-I3 (escopo M1):** Compatibilidade produtor `0.7.1 -> 0.7.0` via `extensions` + rejeição incompatível | `schema_registry.py`, `models_pydantic.py` | `test_contracts_v070.py::test_producer_071_to_consumer_070_compatibility_and_incompatible_rejection` | **PASS** |
| **M1-C:** RFC 8785 (JCS) Apêndice B (números IEEE 754), §3.2.3 UTF-16, §3.2.2.2 escapes, duplicidade de chaves, `NaN`/`Infinity`, Unicode inválido | `04_MEMORY/src/thoth_memory/rfc8785_jcs.py` | `test_jcs_rfc8785_vectors.py` (`25` testes: 22 vetores numéricos IEEE 754 + UTF-16 vs. `json.dumps` + escapes + JSON estrito negativo) | **25/25 PASS** |
| **M1-C / M1-F:** `thoth-norm-v1` (NFC, colisão `qualifiers`), `propkey-v1`, racionais canônicos, UTC estrito, `canonical_conflict_id` | `04_MEMORY/src/thoth_memory/thoth_norm_v1.py` | `test_jcs_rfc8785_vectors.py` (`3` testes: `test_thoth_norm_v1_...`, `test_canonical_rationals_and_strict_utc`, `test_canonical_conflict_id_...`) | **3/3 PASS** |
| **M1-D:** `attestation.py` (HMAC-SHA256, tempo constante, rotação, revogação, TTL `<= 60s`, skew `<= 5s`, `semantic_write_permitted` pré-ledger) | `04_MEMORY/src/thoth_memory/attestation.py` | `test_attestation_security.py` (`3` testes cobrindo fluxos válidos + negativos de revogação, adulteração, TTL, skew, naive UTC, política) | **3/3 PASS** |
| **M1-D:** `owner_auth_ed25519.py` + `owner_public_keys.json` fail-closed sem chaves reais | `04_MEMORY/src/thoth_memory/owner_auth_ed25519.py`, `04_MEMORY/procedural/owner_public_keys.json` | `test_owner_ed25519.py` (`3` testes: fail-closed vazio, rotação/revogação, adulteração dos 3 campos espelhados, TTL `<= 300s`, skew, naive UTC, no-op) | **3/3 PASS** |
| **M1-E:** SQLite local (`schema.sql`, gênese `0`, `BEGIN IMMEDIATE`), `write_policy_v0.1.yaml`, `P-MEM-01` §3.1, replay antes do head, rollback cross-branch, limpeza `REC-03`, concorrência 8 threads, backup WAL | `schema.sql`, `write_policy.py`, `write_policy_v0.1.yaml`, `episodic_privacy_policy.yaml` | `test_write_policy_sqlite.py` (`6` testes: gênese/política/guardas, `EXP-I1` replay/idempotência/limpeza, `APPEND_CLAIM`/`EVIDENCE`/`UNDERCUT`, rollback cross-branch, concorrência 8 threads, backup WAL) | **6/6 PASS** |
| **M1-F:** Integração do adendo: rejeição de autoarestas/ciclos (`THOTH-ERR-CYCLE-422`), revalidação em rollback/reativação, propagação de fronteiras temporais dos ancestrais, bundle estático | `slot_dependency_validator.py`, `write_policy.py`, `positive_rules_v0.1.yaml`, `slot_dependency_rule.schema.json` | `test_addendum_slot_dag.py` (`7` testes cobrindo escopo estrutural `INF-T01`–`INF-T10` + revalidação em rollback/reativação) | **7/7 PASS** |

---

## 3. Mapeamento Explícito dos 23 Cenários `EXP-I1` (M1 Executado vs. M5 Planejado)

> **Honestidade Epistêmica:** cenários abaixo marcados como **Executado em M1 (unidade/SQLite)** testam diretamente `attestation.py`, `owner_auth_ed25519.py` e `write_policy.py` com fixtures sintéticas; sua revalidação integrada fim-a-fim através de `thoth_adapter + Orchestrator + thoth_cognitive` permanece **planejada para `M5`** e **NÃO** é declarada concluída em `M1`.

| Cenário `EXP-I1` | Descrição | Status em `M1` | Evidência em `M1` / Dependência Futura |
|---:|---|---|---|
| **1** | Bypass direto sem `decision_attestation` (`401`) | **Executado em M1 (PASS)** *(retestar integrado em M5)* | `test_write_policy_sqlite.py::test_exp_i1_security_idempotency_replay_before_head_and_nonce_cleanup` |
| **2** | Chave HMAC rotacionada aceita | **Executado em M1 (PASS)** | `test_attestation_security.py` + `test_write_policy_sqlite.py` |
| **3** | Chave HMAC revogada (`401`) | **Executado em M1 (PASS)** | `test_attestation_security.py::test_hmac_rejects_revoked_...` |
| **4** | `audience` errada (`401`) | **Executado em M1 (PASS)** | `test_attestation_security.py::test_hmac_rejects_revoked_...` |
| **5** | HMAC `TTL <= 0` (`401`) | **Executado em M1 (PASS)** | `test_attestation_security.py::test_hmac_ttl_clock_skew_...` |
| **6** | HMAC `TTL > 60 s` (`401`) | **Executado em M1 (PASS)** | `test_attestation_security.py::test_hmac_ttl_clock_skew_...` |
| **7** | HMAC expirada (`401`) | **Executado em M1 (PASS)** | `test_attestation_security.py::test_hmac_ttl_clock_skew_...` |
| **8** | Nonce reutilizada com payload/idempotency divergentes (`401`) | **Executado em M1 (PASS)** | `test_write_policy_sqlite.py::test_exp_i1_security_...` |
| **9** | Head obsoleto em operação nova (`409 STALE_OBSERVED_HEAD`) | **Executado em M1 (PASS)** | `test_write_policy_sqlite.py` (sequencial + 8 threads concorrentes) |
| **10** | Rollback sem Ed25519 válida, chave revogada ou `reason` vazio (`401`) | **Executado em M1 (PASS)** | `test_owner_ed25519.py` |
| **11** | Escrita em `PROCEDURAL` (`403`) | **Executado em M1 (PASS)** | `test_write_policy_sqlite.py::test_genesis_zero_...` |
| **12** | Conversa real em `EPISODIC` sem `P-EPI-01` (`403`) | **Executado em M1 (PASS)** | `test_write_policy_sqlite.py::test_genesis_zero_...` |
| **13** | Retry idêntico após avanço do head -> recibo original (`idempotent_replay=true`), 0 novo evento | **Executado em M1 (PASS)** | `test_write_policy_sqlite.py::test_exp_i1_security_...` |
| **14** | Mesma `idempotency_key`/payload com nova attestation autorizada e nova nonce após avanço do head | **Executado em M1 (PASS)** | `test_write_policy_sqlite.py::test_exp_i1_security_...` |
| **15** | Mesma `idempotency_key` com payload divergente (`409`) | **Executado em M1 (PASS)** | `test_write_policy_sqlite.py::test_exp_i1_security_...` |
| **16** | Ed25519 expirada, futura `> 5 s`, `TTL <= 0`, `TTL > 300 s`, timestamp *naive* (`401`/`400`) | **Executado em M1 (PASS)** | `test_owner_ed25519.py::test_ed25519_ttl_skew_...` |
| **17** | Adulterar `allow_cross_branch_restore` espelhado (`401 UNSIGNED_FIELD_MISMATCH`) | **Executado em M1 (PASS)** | `test_owner_ed25519.py::test_ed25519_sign_verify_...` |
| **18** | `semantic_write_permitted=false` ou `target_layer` errado sobre `idempotency_key` concluído (`403`/`401` pré-ledger) | **Executado em M1 (PASS)** | `test_write_policy_sqlite.py::test_exp_i1_security_...` |
| **19** | `allow_cross_branch_restore=false` fora de `ActivePath` (`403 CROSS_BRANCH_RESTORE_FORBIDDEN`) | **Executado em M1 (PASS)** | `test_write_policy_sqlite.py::test_owner_rollback_cross_branch_...` |
| **20** | Adulterar `operation` ou `target_event_seq` espelhados (`401 UNSIGNED_FIELD_MISMATCH`) | **Executado em M1 (PASS)** | `test_owner_ed25519.py::test_ed25519_sign_verify_...` |
| **21** | Rollback *no-op* `target_event_seq == head_event_seq` (`400 INVALID_ROLLBACK_TARGET`) | **Executado em M1 (PASS)** | `test_owner_ed25519.py` + `test_contracts_v070.py` |
| **22** | `APPEND_EVIDENCE`/`APPEND_UNDERCUT` com `intrinsic_status == RETRACTED_BY_SOURCE` (`400`, 0 mutação) | **Executado em M1 (PASS)** | `test_write_policy_sqlite.py::test_p_mem_01_per_operation_...` |
| **23** | `APPEND_CLAIM`/`EVIDENCE`/`UNDERCUT` com falha referencial/quarentena (`400`/`403`, 0 mutação) | **Executado em M1 (PASS)** | `test_write_policy_sqlite.py::test_p_mem_01_per_operation_...` |
| **Fluxo integrado 30 turnos** | `THOTH NEURAL -> thoth_adapter -> thoth_cognitive -> Orchestrator -> P-MEM-01` | **NÃO EXECUTADO (Planejado para `M5`)** | Depende de `M2-A`, `M2-B`, `M4` e `thoth_adapter`. |

---

## 4. Mapeamento Explícito de `EXP-C` e `INF-T01`–`INF-T10` (Escopo M1 vs. M2-B / M5)

| Protocolo | O que Foi Executado em `M1` | O que Permanece NÃO Executado (Planejado) |
|---|---|---|
| **`EXP-C1a`, `C1b`, `C1c`, `C2`, `C3`, `C4b`, `C5`, `C6a`, `C6b`, `C6c`, `C7b`, `C9`** | Apenas validação contratual de payloads/enums/schemas (`M1-B`) e fronteiras temporais de ancestrais (`M1-F`). | **Execução cognitiva integral (FDE, `witness_fde_1d`, `U_ev`/`U_just`, identificabilidade, `Hypothesis`) — Planejada exclusivamente para `M2-B`.** |
| **`EXP-C4a`** | Validação de escrita `APPEND_CLAIM`, `APPEND_EVIDENCE`, `APPEND_UNDERCUT` em `test_write_policy_sqlite.py` (**PASS**). | Integração com projeção de consulta `M2-B`. |
| **`EXP-C8a`** | Vetores RFC 8785 Apêndice B, `Fraction` canônico, colisão `qualifiers`, DAG rollback e concorrência SQLite 8 threads (**PASS**). | Replay integrado de projeções cognitivas (`M2-B` / `EXP-I5a`). |
| **`EXP-C8b`** | Backup online SQLite WAL (`Connection.backup()`) + `PRAGMA integrity_check == ok` em sessão limpa (**PASS**). | Testes sob carga concorrente cognitiva completa (`M2-B`). |
| **`INF-T01`–`INF-T04`, `INF-T10`** | Gates estruturais de escrita (`APPEND_JUSTIFICATION` rejeitando autoarestas/ciclos com `THOTH-ERR-CYCLE-422` e 0 mutação), guarda defensiva Kahn e validação de `positive_rules_v0.1.yaml` (**PASS**). | Execução fim-a-fim no motor cognitivo (`M2-B`). |
| **`INF-T05`–`INF-T09`** | Fixtures estruturais de DAG/diamante, invariância de ordem topológica e `canonical_conflict_id`, e propagação de fronteiras temporais dos ancestrais (`INF-T09`, **PASS**). | **Avaliação semântica FDE completa de conflitos derivados e colapso temporal — Planejada exclusivamente para `M2-B` / `M5`.** |
| **`EXP-N1`–`N8`, `EXP-I2`, `EXP-I4`, `EXP-I5a`, `EXP-I5b`** | Não aplicáveis a `M1` (exceto idempotência de escrita `EXP-I4` coberta em unidade SQLite). | **Planejados para `M2-A`, `M3`, `M4` e `M5`.** |
