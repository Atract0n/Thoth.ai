# THOTH.ai — Relatório de Testes e Rastreabilidade `M1.1` (`0.7.0-draft`)

**Projeto:** THOTH.ai (Privado e Proprietário — `D-019`)  
**Pacote Testado:** `thoth-ai-m1` `0.7.0.dev2` (`thoth_ai_m1_1_v0.7.0-draft.zip` e `thoth_ai_m1-0.7.0.dev2-py3-none-any.whl`)  
**Data de Execução Real:** `07/12/2026`

---

## 1. Resumo das Execuções Reais Capturadas

| Ambiente de Execução | Modo | Resultado Real | Tempo | Log Verbatim no Pacote |
|---|---|---|---|---|
| **Windows `win_amd64` — Python `3.15.1`** (`pytest 9.2.0`) | Checkout limpo `_M1_1_WORKSPACE` | **`98 passed, 0 failed, 0 skipped`** | `13.86 s` | `M1_1_PYTEST_WINDOWS_PY315.log` |
| **Linux x86_64 — Python `3.12.13`** (WSL2 Alpine 3.20, kernel `6.18.58.1-microsoft-standard-WSL2`, `pytest 9.2.0`) | Checkout limpo `/tmp/thoth_m1_1_src` | **`98 passed, 0 failed, 0 skipped`** | `21.03 s` | `M1_1_PYTEST_LINUX_PY312.log` |
| **Linux x86_64 — Python `3.12.13`** (virtualenv limpo, `/tmp/thoth_m1_1_src` **deletado antes da execução**) | Wheel instalado `thoth_ai_m1-0.7.0.dev2-py3-none-any.whl` **fora do checkout** | Smoke `OK` + **`97 passed, 0 failed, 1 skipped`** *(skip = lockfiles da raiz do repo)* | `17.56 s` | `M1_1_WHEEL_SMOKE_LOG.txt` |
| **Windows `win_amd64` — Python `3.15.1`** (virtualenv externo limpo fora do checkout) | Reinstalação do **mesmo wheel exato** (`SHA-256 602E07D6...`) | Smoke **`CROSS_VERIFY_SHIPPED_WHEEL_ON_WINDOWS_OK`** | `< 2 s` | `M1_1_WHEEL_SMOKE_LOG.txt` |

### Composição da Suíte (`98` Casos Totais)
- **58 testes originais de `M1`:** 100% preservados (zero testes removidos, zero asserções enfraquecidas).
- **28 novos testes `M1-B06`** em `test_jcs_rfc8785_vectors.py`: 24 padrões finitos oficiais da Tabela 1 do Apêndice B da RFC 8785 + 3 padrões não-finitos (`NaN`, `+Inf`, `-Inf`) + 1 teste explícito de distinção entre `float` binary64 e `int` Python fora da faixa I-JSON.
- **12 novos testes dedicados de regressão `M1.1`** em `04_MEMORY/tests/test_m1_1_regressions.py` (`@pytest.mark.m1_1_regression`), cobrindo todos os achados `M1-B01` a `M1-B06` e `M1-R01` a `M1-R03`.

---

## 2. Preservação dos 58 Testes Anteriores e Justificativa Transparente de Ajustes

Todos os **58 testes originais de `M1`** continuam sendo executados e passando integralmente em Windows e Linux. Foram realizados **apenas 3 ajustes cirúrgicos** de adaptação de harness/portabilidade nos testes existentes, todos estritamente exigidos pelas correções aprovadas:

| Arquivo de Teste Original | Ajuste Cirúrgico Realizado | Achado Motivador | Impacto nas Asserções Originais |
|---|---|---|---|
| `04_MEMORY/tests/test_write_policy_sqlite.py` | No helper `_signed_write()`, `canonical_payload_sha256` passou de `sha256_jcs(payload)` para `compute_canonical_write_digest(contract_version="0.7.0-draft", target_layer="SEMANTIC", operation=op, payload=payload)`. | **`M1-B02`** (operação agora vinculada ao MAC e à idempotência). | **Zero asserções removidas ou enfraquecidas.** Todas as 5 funções de teste e todas as verificações EXP-I1/concorrência/backup permanecem idênticas. |
| `04_MEMORY/tests/test_addendum_slot_dag.py` | (1) Helper `send()` atualizado para `compute_canonical_write_digest(...)`; (2) `_setup_engine_with_claims()` passou a injetar bundle sintético `positive_rules_bundle` válido autorizando as regras de teste (`rule-j12`, `rule-j23`, `rule-j34`, `rule-jab`); (3) `test_rollback_and_reactivation_acyclicity_revalidation()` substituiu o parâmetro removido `_test_inject_reactivated_justifications` pelo fluxo real `APPEND_JUSTIFICATION(a->b)` -> `APPEND_RETRACTION(jab)` -> `APPEND_JUSTIFICATION(b->a)` -> `REACTIVATE_JUSTIFICATION(jab)` abortando com `THOTH-ERR-CYCLE-422:CYCLIC_SLOT_DEPENDENCY_FORBIDDEN` sem mutar ledger. | **`M1-B02`**, **`M1-B03`** (autorização obrigatória de regra no bundle) e **`M1-R03`** (remoção de ganchos `_test_*` em produção). | **Mais rigoroso que em `M1`:** continua validando `THOTH-ERR-CYCLE-422`, zero mutação no ledger e rollback seguro sem histórico apagado, agora usando exclusivamente código real de produção. |
| `04_MEMORY/tests/test_owner_ed25519.py` | Em `test_shipped_owner_public_keys_json_has_zero_real_keys_and_fails_closed()`, `OwnerPublicKeyring.from_json_file(PROCEDURAL_KEYS_PATH)` (caminho relativo a `__file__`) foi trocado por `OwnerPublicKeyring.from_packaged_default()`. | **`M1-R01`** (execução do wheel fora do checkout com diretório de repositório deletado). | **Mesma semântica fail-closed** (`UNKNOWN_OWNER_KEY_ID` sobre o `owner_public_keys.json` embarcado), agora portátil fora do checkout. |

Os arquivos `09_INTEGRATION_RUNTIME/tests/test_contracts_v070.py` (`11` testes) e `04_MEMORY/tests/test_attestation_security.py` (`3` testes) não exigiram nenhuma alteração.

---

## 3. Matriz de Rastreabilidade Completa (`Achado -> Arquivo -> Teste -> Resultado`)

| Achado | Arquivos Corrigidos | Teste(s) de Regressão / Validação | Resultado Windows (`Py 3.15.1`) | Resultado Linux (`Py 3.12.13`) |
|---|---|---|---|---|
| **`M1-B01`** | `09_INTEGRATION_RUNTIME/schemas/v0.7.0/write_requests.schema.json`, `09_INTEGRATION_RUNTIME/src/thoth_runtime/models_pydantic.py`, `04_MEMORY/src/thoth_memory/schema.sql`, `04_MEMORY/src/thoth_memory/write_policy.py` | `test_m1_1_regressions.py::test_m1_b01_unified_validation_boundary_schema_pydantic_and_sqlite_checks` | **PASSED** | **PASSED** |
| **`M1-B02`** | `04_MEMORY/src/thoth_memory/attestation.py`, `04_MEMORY/src/thoth_memory/schema.sql`, `04_MEMORY/src/thoth_memory/write_policy.py`, `09_INTEGRATION_RUNTIME/schemas/v0.7.0/write_requests.schema.json` | `test_m1_1_regressions.py::test_m1_b02_operation_swap_rejected_before_and_after_commit_while_retry_works` + `test_write_policy_sqlite.py::test_exp_i1_security_idempotency_replay_before_head_and_nonce_cleanup` | **PASSED** | **PASSED** |
| **`M1-B03` (Domínio)** | `04_MEMORY/src/thoth_memory/write_policy.py` | `test_m1_1_regressions.py::test_m1_b03_immutable_domain_config_and_numeric_interval_unit_si` | **PASSED** | **PASSED** |
| **`M1-B03` (Justificativa)** | `04_MEMORY/src/thoth_memory/write_policy.py` | `test_m1_1_regressions.py::test_m1_b03_justification_premises_evidences_scope_and_rule_bundle_authorization` | **PASSED** | **PASSED** |
| **`M1-B04`** | `04_MEMORY/src/thoth_memory/write_policy.py` | `test_m1_1_regressions.py::test_m1_b04_event_log_tamper_triggers_integrity_500_and_emergency_read_only` | **PASSED** | **PASSED** |
| **`M1-B05`** | `04_MEMORY/src/thoth_memory/write_policy.py`, `09_INTEGRATION_RUNTIME/schemas/v0.7.0/write_requests.schema.json`, `09_INTEGRATION_RUNTIME/src/thoth_runtime/models_pydantic.py`, `04_MEMORY/src/thoth_memory/schema.sql` | `test_m1_1_regressions.py::test_m1_b05_append_conflict_persistence_validation_and_rollback_replay` | **PASSED** | **PASSED** |
| **`M1-B06`** | `04_MEMORY/tests/test_jcs_rfc8785_vectors.py`, `04_MEMORY/tests/test_m1_1_regressions.py` | `test_jcs_rfc8785_vectors.py::test_rfc8785_appendix_b_table1_complete_official_binary64` (24 casos) + `test_rfc8785_appendix_b_table1_non_finite_rejected` (3 casos) + `test_rfc8785_ijson_python_int_safe_range_vs_binary64_float` + `test_m1_1_regressions.py::test_m1_b06_complete_rfc8785_table1_coverage_count` | **PASSED** (28/28) | **PASSED** (28/28) |
| **`M1-R01`** | `pyproject.toml`, `04_MEMORY/procedural/__init__.py`, `09_INTEGRATION_RUNTIME/schemas/v0.7.0/__init__.py`, `04_MEMORY/src/thoth_memory/write_policy.py`, `04_MEMORY/src/thoth_memory/owner_auth_ed25519.py`, `09_INTEGRATION_RUNTIME/src/thoth_runtime/schema_registry.py` | `test_m1_1_regressions.py::test_m1_r01_packaged_resources_load_without_cwd_dependency` + validação wheel fora do checkout (`M1_1_WHEEL_SMOKE_LOG.txt`: `97 passed, 1 skipped` com checkout deletado) | **PASSED** | **PASSED** |
| **`M1-R02`** | `requirements.lock`, `requirements-windows-py315.lock`, `requirements-linux-py312.lock`, `requirements-colab-compat.txt`, `README.md`, `THIRD_PARTY_LICENSES.md` | `test_m1_1_regressions.py::test_m1_r02_lockfiles_are_strict_utf8_without_bom` *(verificou falha real no `requirements.lock` UTF-16 de `M1` antes da correção e passou após regeneração)* + execução real Linux `Python 3.12.13` | **PASSED** | **PASSED** |
| **`M1-R03` (TOCTOU)** | `04_MEMORY/src/thoth_memory/attestation.py`, `04_MEMORY/src/thoth_memory/owner_auth_ed25519.py`, `04_MEMORY/src/thoth_memory/write_policy.py` | `test_m1_1_regressions.py::test_m1_r03_post_lock_toctou_expiration_and_live_multithreaded_revocation` | **PASSED** | **PASSED** |
| **`M1-R03` (Boot & Sem `_test_*`)** | `04_MEMORY/procedural/procedural_integrity.json`, `04_MEMORY/procedural/write_policy_v0.1.yaml`, `04_MEMORY/src/thoth_memory/write_policy.py` | `test_m1_1_regressions.py::test_m1_r03_boot_procedural_manifest_tamper_and_zero_test_hooks` + `test_addendum_slot_dag.py::test_rollback_and_reactivation_acyclicity_revalidation` | **PASSED** | **PASSED** |
| **`M1-R03` (Tabelas de Controle)** | `04_MEMORY/src/thoth_memory/write_policy.py`, `04_MEMORY/src/thoth_memory/schema.sql` | `test_m1_1_regressions.py::test_m1_r03_rollback_preserves_control_tables_independently_of_active_path` | **PASSED** | **PASSED** |
