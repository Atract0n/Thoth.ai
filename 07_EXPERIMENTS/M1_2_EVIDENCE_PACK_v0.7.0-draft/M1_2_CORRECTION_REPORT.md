# THOTH.ai — Relatório Técnico do Patch Final de Integridade `M1.2` (`0.7.0-draft`)

**Projeto:** THOTH.ai (Privado e Proprietário — `D-019`, nenhuma licença pública concedida)  
**Missão:** PATCH FINAL DE INTEGRIDADE `M1.2` (pós-Reauditoria Independente `M1.1` / Parecer de Aceite v1.0 do ChatGPT)  
**Base Exclusiva:** `thoth_ai_m1_1_v0.7.0-draft.zip` (`108.357 bytes`, SHA-256 `D097BD36BC21AEF2190E32A1C8BCFD7B1F860CA7E8075FB8B382902B2C25715D`)  
**Versão do Pacote Corrigido:** `thoth-ai-m1` `0.7.0.dev3` (rótulo contratual mantido em **`0.7.0-draft`**, NÃO congelado automaticamente)  
**Data:** `07/12/2026`  
**Status Candidato:** **Candidato à Reauditoria Focalizada de Aceite de `M1` pelo ChatGPT**

---

## 1. Escopo Estrito de `M1.2`

O patch `M1.2` limita-se exclusivamente ao fechamento dos **dois requisitos comprovadamente pendentes** apontados na Reauditoria `M1.1` do ChatGPT (`M1.1-B04-R` e `M1.1-B02-R`), sem reabrir tópicos já fechados, sem criar `REV8`, sem redesenhar a arquitetura, sem alterar decisões de `M0`, sem congelar automaticamente `0.7.0-draft` e sem iniciar `M2-A`, `M2-B`, `M3` ou treinamento.

Todos os **98 testes anteriores de `M1.1`** foram preservados **100% intocados** (zero linhas alteradas em testes pré-existentes), acrescidos de **6 regressões dedicadas de `M1.2`** em `04_MEMORY/tests/test_m1_2_regressions.py`, totalizando **`104` testes**.

---

## 2. Fechamento dos Dois Requisitos

### 2.1 `M1.1-B04-R` — Integridade das Projeções Materializadas vs `ActivePath(head)`

- **Causa raiz auditada:** em `M1.1`, `_verify_event_log_integrity()` auditava apenas `event_log` e `head_pointer`, permitindo divergência silenciosa nas 6 tabelas materializadas de domínio (`sources`, `propositions`, `claims`, `evidences`, `justifications`, `conflicts`) — demonstrada pelo contraexemplo de alterar `sources.status` de `ACTIVE` para `REVOKED` diretamente em SQLite.
- **Solução implementada (`04_MEMORY/src/thoth_memory/write_policy.py`):**
  - Definida a especificação determinística `PROJECTION_TABLE_SPECS` cobrindo todas as 6 tabelas materializadas (`sources`, `propositions`, `claims`, `evidences`, `justifications`, `conflicts`) com ordenação por chave primária e colunas explícitas.
  - Implementado `_verify_materialized_projections_integrity(conn, head_seq)` e `_verify_full_storage_integrity(conn)`:
    1. Lê `ActivePath(head_seq)` em `conn` em modo estritamente somente leitura (**zero escrita** no banco vivo; preserva `event_log`, `head_pointer`, `idempotency_ledger`, `used_attestation_nonces`, `used_owner_nonces` e até o estado divergente sem recuperação silenciosa).
    2. Instancia um banco SQLite isolado em memória (`sqlite3.connect(":memory:")`), aplica `schema.sql` com `PRAGMA foreign_keys = ON`, copia apenas os registros de `event_log` pertencentes a `ActivePath(head_seq)`, executa o replay determinístico dos eventos de domínio e revalida a aciclicidade do DAG de slots.
    3. Compara todas as 6 tabelas linha a linha com **tipo exato de cada célula SQLite/Python** e **hash canônico RFC 8785 JCS** por tabela.
    4. Qualquer divergência (alteração de campo, exclusão indevida, inserção não autorizada, divergência de tipo ou falha de replay) aciona fail-closed `self.emergency_read_only = True` e lança `THOTH-ERR-INTEGRITY-500:MATERIALIZED_PROJECTION_INTEGRITY_CORRUPTION` (sem recuperação silenciosa).
  - Invocado em **quatro pontos obrigatórios**: inicialização (`_init_db`), auditoria explícita (`verify_integrity()`, executada sob snapshot `BEGIN DEFERRED` + `ROLLBACK` somente leitura), escritas (`execute_semantic_write()`, sob `BEGIN IMMEDIATE`) e rollback (`execute_owner_rollback()`, sob `BEGIN IMMEDIATE`, garantindo falha segura em vez de sobrescrita silenciosa de projeções adulteradas).
- **Regressões criadas (`04_MEMORY/tests/test_m1_2_regressions.py`):**
  - `test_m1_1_b04_r_chatgpt_counterexample_sources_status_tamper`: reproduz literalmente o contraexemplo do ChatGPT (`sources.status = 'REVOKED'`), validando falha segura em `verify_integrity()`, escrita posterior, rollback e novo boot, com preservação integral de `event_log`, `head_pointer`, `idempotency_ledger`, `used_attestation_nonces` e `used_owner_nonces`, e zero recuperação silenciosa.
  - `test_m1_1_b04_r_alter_delete_insert_across_all_six_materialized_tables`: testa **18 vetores distintos** (`UPDATE`, `DELETE` e `INSERT` indevidos em cada uma das 6 tabelas: `sources`, `propositions`, `claims`, `evidences`, `justifications`, `conflicts`), confirmando `THOTH-ERR-INTEGRITY-500:MATERIALIZED_PROJECTION_INTEGRITY_CORRUPTION` com identificação exata da tabela divergente e preservação byte a byte das tabelas de controle.
  - `test_m1_1_b04_r_projection_integrity_holds_across_rollback_and_cross_branch_restore`: confirma que rollbacks legítimos e restaurações cross-branch mantêm `projections_verified == True`.

---

### 2.2 `M1.1-B02-R` — Imutabilidade da Solicitação Autenticada (Escrita e Rollback)

- **Causa raiz auditada:** em `M1.1`, `execute_semantic_write()` calculava o digest e validava `payload` antes de `BEGIN IMMEDIATE`, mas reutilizava a mesma referência mutável `dict` pertencente ao chamador para `canonicalize_jcs`, `event_sha` e `_validate_and_apply_operation` após adquirir o lock — demonstrado pelo contraexemplo de mutar `payload["name"]` em thread concorrente na 2ª chamada de `clock_fn`, persistindo o valor alterado enquanto `idempotency_ledger` guardava o digest original.
- **Solução implementada (`write_policy.py`, `attestation.py`, `owner_auth_ed25519.py`):**
  - Criado `_snapshot_json_bytes_and_value(value, field_name)` que congela um snapshot profundo, privado e puro-JSON via serialização canônica imutável `bytes = canonicalize_jcs(value)` + desserialização `loads_strict_json(bytes)` (cortando 100% das referências a dicts/listas mutáveis do chamador em qualquer profundidade e convertendo `RuntimeError` de mutação concorrente de contêiner em `THOTH-ERR-CONFLICT-409:CONCURRENT_MUTATION_OF_REQUEST`).
  - Aplicado na primeira linha de **todas as fronteiras públicas**:
    - `execute_semantic_write()`: congela `payload_jcs_bytes` + `snap_payload`, `snap_att`, `snap_env` e cópias imutáveis dos escalares antes da Fase A; o mesmo snapshot privado alimenta `compute_canonical_write_digest`, `verify_decision_attestation`, `validate_write_operation_payload`, `event_log.payload_jcs_json`, `event_sha256`, `_validate_and_apply_operation` (via cópia limpa de `payload_jcs_bytes`), `idempotency_ledger` e `receipt`, com verificação defensiva de invariante de digest antes do `COMMIT`.
    - `execute_memory_write_request()`: congela snapshot privado da solicitação completa antes da validação e delegação.
    - `execute_owner_rollback()` e `verify_owner_rollback_request()`: congelam snapshot privado profundo de `rollback_request` (incluindo `owner_rollback_authorization`) antes de ler qualquer campo, e operam exclusivamente sobre `VerifiedRollbackAuthorization` (`@dataclass(frozen=True)`).
    - `verify_decision_attestation()` e `MemoryWritePolicyEngine.__init__()` (`positive_rules_bundle`): também congelam snapshots privados.
- **Regressões criadas (`04_MEMORY/tests/test_m1_2_regressions.py`):**
  - `test_m1_1_b02_r_chatgpt_concurrent_payload_mutation_after_auth_before_write`: reproduz literalmente o contraexemplo concorrente determinístico do ChatGPT (2 threads sincronizadas na 2ª chamada de `clock_fn` após `BEGIN IMMEDIATE`), mutando `payload["name"]`, `decision_attestation` e `envelope`; prova que **somente** o conteúdo originalmente autenticado é persistido em `event_log` e `sources`, que `ledger.payload_sha256 == compute_canonical_write_digest(persisted_event_payload)`, que `verify_integrity()` passa, que replay com payload original retorna `idempotent_replay=True` e que replay com payload alterado falha com `409 IDEMPOTENCY_PAYLOAD_DIVERGENCE`.
  - `test_m1_1_b02_r_nested_dict_list_concurrent_mutation_and_pre_auth_tamper`: testa mutação concorrente profunda em dicts/listas aninhados (`scope.qualifiers`, `domain_config.allowed_values`, `extensions`) via `execute_memory_write_request` e mutação pré-autenticação (`401 PAYLOAD_SHA256_MISMATCH` com zero mutação no banco).
  - `test_m1_1_b02_r_rollback_boundary_concurrent_mutation_immunity`: testa mutação concorrente determinística em `rollback_request` e `owner_rollback_authorization` após verificação Ed25519 e antes da escrita SQLite, provando que somente o alvo (`seq=1`), `allow_cross_branch_restore=False` e o `reason` autenticados são persistidos.

---

## 3. Resultados Reais das Execuções (`Windows` + `Linux` + `Wheel Fora do Checkout`)

| Ambiente | Modo | Resultado Real | Tempo | Log Verbatim |
|---|---|---|---|---|
| **Windows `win_amd64` — Python `3.15.1`** (`pytest 9.2.0`) | Checkout limpo `_M1_2_WORKSPACE` | **`104 passed, 0 failed, 0 skipped`** | `16.19 s` | `M1_2_PYTEST_WINDOWS_PY315.log` |
| **Linux x86_64 — Python `3.12.13`** (WSL2 Alpine 3.20, kernel `6.18.58.1-microsoft-standard-WSL2`, `pytest 9.2.0`) | Checkout limpo `/tmp/thoth_m1_2_src` | **`104 passed, 0 failed, 0 skipped`** | `19.73 s` | `M1_2_PYTEST_LINUX_PY312.log` |
| **Linux x86_64 — Python `3.12.13`** (virtualenv limpo, checkout `/tmp/thoth_m1_2_src` **deletado antes da execução**) | Wheel `thoth_ai_m1-0.7.0.dev3-py3-none-any.whl` fora do checkout | Smoke `LINUX_M1_2_WHEEL_OUTSIDE_CHECKOUT_SMOKE_OK` + **`103 passed, 0 failed, 1 skipped`** | `19.60 s` | `M1_2_WHEEL_SMOKE_LOG.txt` |
| **Windows `win_amd64` — Python `3.15.1`** (virtualenv externo limpo fora do checkout) | Reinstalação do **mesmo wheel exato** (`SHA-256 EDBB4CC2...`) | **`CROSS_VERIFY_SHIPPED_M1_2_WHEEL_ON_WINDOWS_OK`** | `< 2 s` | `M1_2_WHEEL_SMOKE_LOG.txt` |

### Matriz Sintética de Rastreabilidade `M1.2`

| Achado | Arquivos Alterados | Regressões (`test_m1_2_regressions.py`) | Windows (`Py 3.15.1`) | Linux (`Py 3.12.13`) |
|---|---|---|---|---|
| **`M1.1-B04-R`** | `04_MEMORY/src/thoth_memory/write_policy.py` | `test_m1_1_b04_r_chatgpt_counterexample_sources_status_tamper`, `test_m1_1_b04_r_alter_delete_insert_across_all_six_materialized_tables` (18 casos), `test_m1_1_b04_r_projection_integrity_holds_across_rollback_and_cross_branch_restore` | **PASSED** | **PASSED** |
| **`M1.1-B02-R`** | `04_MEMORY/src/thoth_memory/write_policy.py`, `04_MEMORY/src/thoth_memory/attestation.py`, `04_MEMORY/src/thoth_memory/owner_auth_ed25519.py` | `test_m1_1_b02_r_chatgpt_concurrent_payload_mutation_after_auth_before_write`, `test_m1_1_b02_r_nested_dict_list_concurrent_mutation_and_pre_auth_tamper`, `test_m1_1_b02_r_rollback_boundary_concurrent_mutation_immunity` | **PASSED** | **PASSED** |
| **Regressões anteriores (`98`)** | Nenhuma alteração nos testes de `M1`/`M1.1` | Todos os 98 testes de `test_contracts_v070.py`, `test_jcs_rfc8785_vectors.py`, `test_attestation_security.py`, `test_owner_ed25519.py`, `test_write_policy_sqlite.py`, `test_addendum_slot_dag.py` e `test_m1_1_regressions.py` | **98/98 PASSED** | **98/98 PASSED** |

---

## 4. Reprodução Independente (Inclusive Offline com `rfc8785`)

O pacote inclui novamente `offline_wheelhouse_pure/rfc8785-0.1.4-py3-none-any.whl` (`9.240 bytes`, `Apache-2.0`, SHA-256 `520D690B448ECF0703691C76E1A34A24DDCD4FC5BC41D589CB7C58EC651BCD48`) + `LICENSE_rfc8785_Apache2.txt`:

```bash
# Reprodução offline (Linux Python >= 3.11 com pydantic/jsonschema/PyYAML/cryptography/pytest já instalados):
unzip thoth_ai_m1_2_v0.7.0-draft.zip -d thoth_m1_2
pip install --no-index --find-links offline_wheelhouse_pure rfc8785==0.1.4
pip install --no-deps thoth_ai_m1-0.7.0.dev3-py3-none-any.whl
cd thoth_m1_2 && pytest -vv --tb=short
```

---

## 5. Limitações Explicitadas (Fora de Escopo de `M1.2`)

- **Escala da reconstrução isolada:** em `M1.2`, `_verify_materialized_projections_integrity()` reconstrói `ActivePath(head)` em banco SQLite `:memory:` a cada verificação/escrita (custo linear no comprimento do `ActivePath`). Conforme escopo explícito da missão, otimizações incrementais de escala e ancoragem criptográfica externa não foram implementadas em `M1.2` e permanecem para marcos operacionais futuros.
- **Adversário com acesso privilegiado total ao disco:** a verificação detecta qualquer divergência entre `event_log`, `head_pointer` e as 6 projeções materializadas; uma reescrita coordenada simultânea de toda a cadeia e das projeções por um adversário com controle privilegiado do host exigiria ancoragem externa fora do banco.
- **Execução viva em Colab:** validado localmente em Linux x86_64 (`Python 3.12.13`) e Windows (`Python 3.15.1`), não em sessão viva do Google Colab.

---

## 6. Conclusão

Os dois achados residuais da reauditoria `M1.1` (`M1.1-B04-R` e `M1.1-B02-R`) foram fechados com implementação enxuta, fail-closed e coberta por regressões determinísticas que reproduzem integralmente ambos os contraexemplos do parecer independente. O pacote `M1_2_EVIDENCE_PACK_v0.7.0-draft/` é entregue preservando `M1` e `M1.1` para auditoria focalizada de aceite de `M1`, mantendo `0.7.0-draft` não congelado até decisão formal do responsável pelo projeto.
