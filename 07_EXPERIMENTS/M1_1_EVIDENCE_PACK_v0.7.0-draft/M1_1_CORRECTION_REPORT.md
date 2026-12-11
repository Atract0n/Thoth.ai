# THOTH.ai — Relatório Técnico de Correção `M1.1` (`0.7.0-draft`)

**Projeto:** THOTH.ai (Privado e Proprietário — `D-019`, nenhuma licença pública concedida)  
**Missão:** MISSÃO 02 — PATCH CORRETIVO `M1.1` (pós-Auditoria Independente `M1` / Parecer v1.0 do ChatGPT)  
**Base Utilizada:** `thoth_ai_m1_v0.7.0-draft.zip` (`83.951 bytes`, SHA-256 `8D9BAA9B8B64C45555EB4464EE0805DDB9D73C5D9347139A7D0E4B006840D5E4`)  
**Versão do Pacote Corrigido:** `thoth-ai-m1` `0.7.0.dev2` (rótulo contratual mantido em **`0.7.0-draft`**, NÃO congelado automaticamente)  
**Data:** `07/12/2026`  
**Status Candidato:** **Candidato à Reauditoria Independente pelo ChatGPT** (não substitui aceite formal do responsável do projeto)

---

## 1. Resumo Executivo e Limites de Escopo

O patch corretivo `M1.1` corrige integralmente os **seis bloqueadores técnicos (`M1-B01` a `M1-B06`)** e os **três achados de empacotamento, reprodutibilidade e hardening (`M1-R01` a `M1-R03`)** identificados na auditoria independente da entrega `M1`.

### Garantias de Fronteira Preservadas
- **Histórico intocado:** `M0`, `00_FOUNDATION/`, `01_RESEARCH/` (incluindo `THOTH_REV7.1_FORMAL_INFERENCE_ADDENDUM.md`, SHA-256 `1BC0317D952CC6FF2778096A0F6D537136D0EA2C6FBFCAD848A5C586E55BF8BD`), `REV1`–`REV7.1`, `_M1_WORKSPACE/` e `07_EXPERIMENTS/M1_EVIDENCE_PACK_v0.7.0-draft/` permaneceram 100% preservados byte a byte.
- **Não foi criada `REV8`** nem redesenhada a arquitetura neural ou cognitiva.
- **Nenhuma implementação fora de `M1`:** `M2-A`, `M2-B`, ingestão de corpus real (`M3`), treinamento neural e `M5` não foram iniciados; zero pesos pré-treinados e zero APIs externas de IA foram utilizados.
- **Contratos não congelados:** o rótulo permanece `0.7.0-draft` até validação independente e decisão expressa do responsável do projeto.

---

## 2. Correções Implementadas por Achado

### 2.1 Bloqueadores (`M1-B01` a `M1-B06`)

| Achado | Defeito Auditado em `M1` | Correção Implementada em `M1.1` | Arquivos Modificados |
|---|---|---|---|
| **`M1-B01`** | Fronteira de validação desconectada: `MemoryWriteRequest` aceitava `payload: object` genérico e `decision_attestation: null` para `SEMANTIC`; `write_policy.py` validava campos manualmente sem chamar JSON Schema nem Pydantic; `schema.sql` não tinha `CHECK` em `sources`/`propositions`/`conflicts`. | **Fronteira unificada em 3 camadas:** (1) `write_requests.schema.json` recebeu definições discriminadas com `additionalProperties: false` para todas as 9 operações, `allOf` com `if/then` por operação e obrigatoriedade de `DecisionAttestation` não nulo quando `target_layer == "SEMANTIC"`; (2) `models_pydantic.py` ganhou modelos estritos por operação, `MemoryWriteRequestModel`, `validate_write_operation_payload()` e `validate_memory_write_request()`; (3) `execute_semantic_write()` e `_validate_and_apply_operation()` invocam a validação unificada (Pydantic v2 + JSON Schema Draft 2020-12) antes de qualquer mutação, e `execute_memory_write_request()` valida envelope completo; (4) `schema.sql` ganhou `CHECK` estritos em `sources` (`reliability_tier`, `status`, `content_sha256` 64-hex), `propositions` (`pk1:` 68 chars, `value_domain_type`), `evidences` (64-hex), `conflicts` (`cf1:` 68 chars, `conflict_type`) e `event_log`/`head_pointer`. | `09_INTEGRATION_RUNTIME/schemas/v0.7.0/write_requests.schema.json`, `09_INTEGRATION_RUNTIME/src/thoth_runtime/models_pydantic.py`, `04_MEMORY/src/thoth_memory/schema.sql`, `04_MEMORY/src/thoth_memory/write_policy.py` |
| **`M1-B02`** | `operation` não entrava no `canonical_payload_sha256` autenticado pelo MAC nem na tabela `idempotency_ledger` / `used_attestation_nonces`, permitindo troca de operação sobre payload compatível ou reaproveitamento ambíguo de `idempotency_key`. | Criado `compute_canonical_write_digest(contract_version, target_layer, operation, payload)` em `attestation.py` sobre `{v: 1, contract_version, target_layer, operation, payload}` via RFC 8785 JCS (excluindo campos voláteis de retentativa como `request_id`, `nonce` e timestamps para preservar retentativas legítimas). Adicionada coluna `operation TEXT NOT NULL` em `idempotency_ledger` e `used_attestation_nonces`; tanto a verificação HMAC quanto os passos B.1/B.2 exigem igualdade estrita de `operation` e `write_digest`. | `04_MEMORY/src/thoth_memory/attestation.py`, `04_MEMORY/src/thoth_memory/schema.sql`, `04_MEMORY/src/thoth_memory/write_policy.py`, `09_INTEGRATION_RUNTIME/schemas/v0.7.0/write_requests.schema.json` |
| **`M1-B03`** | (a) `APPEND_CLAIM` não validava imutabilidade de `domain_config` por slot nem exigia `u_pred`/`unit_si` em `NUMERIC_INTERVAL`; (b) `APPEND_JUSTIFICATION` não verificava existência das premissas em `propositions`, existência de `evidence_ids`, escopo/sobreposição com o claim alvo nem autorização de `(rule_id, rule_version)` contra `positive_rules_v0.1.yaml`. | (a) `_canonicalize_and_validate_domain_config()` impõe `{}` em `BOOLEAN`/`FREE_TEXT`, `allowed_values` não vazio/único/ordenado em `EXCLUSIVE_ENUM`, e `u_pred` obrigatório com `unit_si` não vazio + igualdade `object_value.unit_si == u_pred.unit_si` + contenção em `u_pred` em `NUMERIC_INTERVAL`; qualquer claim subsequente no mesmo `proposition_key` exige igualdade exata de `domain_config_json` (`THOTH-ERR-SCHEMA-400:SLOT_DOMAIN_CONFIG_MISMATCH`). (b) `APPEND_JUSTIFICATION` valida existência de toda premissa em `propositions` (`UNKNOWN_PREMISE_PROPOSITION`), existência/elegibilidade de todo `evidence_id` em `evidences` (proibindo undercutters e quarentena), compatibilidade de `domain`/`qualifiers` e sobreposição temporal com o claim alvo (`JUSTIFICATION_TARGET_SCOPE_MISMATCH` / `JUSTIFICATION_OUT_OF_TARGET_SCOPE`), aciclicidade incremental (`422`), e autorização estrita de `(rule_id, rule_version)` + predicados/polaridades contra o bundle READ_ONLY validado no boot (`THOTH-ERR-POLICY-403:UNAUTHORIZED_RULE_OR_VERSION`, fail-closed por padrão pois o bundle embarcado tem `rules: []`). | `04_MEMORY/src/thoth_memory/write_policy.py` |
| **`M1-B04`** | Cadeia criptográfica de `event_log` era gravada, mas nunca verificada em boot, escrita ou rollback, e não havia modo de emergência somente leitura (`THOTH-ERR-INTEGRITY-500`). | Implementado `_verify_event_log_integrity(conn)` e método público `verify_integrity()`, verificando sequência contígua `0..N`, âncoras do gênesis 0, JSON estrito + forma canônica RFC 8785 exata em `payload_jcs_json`, encadeamento `prev_global_event_sha256`, `parent_state_event_sha256` contra `event_log[parent_event_seq]`, recálculo de `event_sha256` e consistência de `head_pointer`. Executado no boot (`_init_db`) e sob `BEGIN IMMEDIATE` antes de escritas e rollbacks. Qualquer divergência aciona `self.emergency_read_only = True`, faz `ROLLBACK` e lança `THOTH-ERR-INTEGRITY-500:EVENT_LOG_INTEGRITY_CORRUPTION`; escritas/rollbacks posteriores falham imediatamente com `THOTH-ERR-INTEGRITY-500:EMERGENCY_READ_ONLY_ACTIVE`. | `04_MEMORY/src/thoth_memory/write_policy.py` |
| **`M1-B05`** | Operação `APPEND_CONFLICT` estava declarada em `write_policy_v0.1.yaml` e na tabela `conflicts`, mas retornava `UNSUPPORTED_WRITE_OPERATION`. | Implementada `APPEND_CONFLICT` completa em `write_requests.schema.json`, `models_pydantic.py` (`AppendConflictPayloadModel`), `schema.sql` e `write_policy.py`: valida `status == "OPEN"` inicial, `resolved_at_event_seq is None`, existência de `proposition_key`, intervalo UTC positivo, igualdade exata com `compute_canonical_conflict_id(...)` (`CONFLICT_ID_NOT_CANONICAL`), existência/mesmo slot/não-quarentena/sobreposição temporal de cada claim em `conflicting_claim_ids`, persistência ordenada em `conflicts` e replay integral em `_rebuild_projections_for_active_path()`. | `04_MEMORY/src/thoth_memory/write_policy.py`, `09_INTEGRATION_RUNTIME/schemas/v0.7.0/write_requests.schema.json`, `09_INTEGRATION_RUNTIME/src/thoth_runtime/models_pydantic.py`, `04_MEMORY/src/thoth_memory/schema.sql` |
| **`M1-B06`** | Suíte de vetores RFC 8785 omitia padrões da Tabela 1 do Apêndice B (`8000000000000001`, `4340000000000000`, `c340000000000000`, `4430000000000000`, série `44b52d02c7e14af5..af7`, `444b1ae4d6e2ef4e..4f`, série `41b3de4355555553..57`, `becbf647612f3696`, `43143ff3c1cb0959`) e não diferenciava explicitamente `float` binary64 de `int` Python fora da faixa segura I-JSON. | Conferido diretamente contra o texto primário oficial da RFC 8785 (Apêndice B, Tabela 1, linhas 592–642). Adicionados **todos os 26 padrões oficiais da Tabela 1** (24 finitos + `7fffffffffffffff` NaN + `7ff0000000000000` +Inf, além de `fff0000000000000` -Inf) preservando os 22 vetores anteriores, mais teste explícito diferenciando `float` IEEE 754 binary64 (ex.: `float(2**53)` -> `9007199254740992`) da rejeição de `int` Python fora da faixa I-JSON RFC 7493 (`2**53`, `-2**53`, `2**68` -> `THOTH-ERR-SCHEMA-400:INTEGER_OUT_OF_IJSON_RANGE`). | `04_MEMORY/tests/test_jcs_rfc8785_vectors.py`, `04_MEMORY/tests/test_m1_1_regressions.py` |

### 2.2 Reprodutibilidade, Empacotamento e Hardening (`M1-R01` a `M1-R03`)

| Achado | Defeito Auditado em `M1` | Correção Implementada em `M1.1` | Arquivos Modificados |
|---|---|---|---|
| **`M1-R01`** | `pyproject.toml` não empacotava `schema.sql`, arquivos YAML/JSON procedurais nem os 5 JSON Schemas; carregamento dependia de `Path(__file__).parents[2]`, quebrando instalações wheel fora do checkout. | Mapeados `thoth_memory.procedural = "04_MEMORY/procedural"` e `thoth_runtime.schemas_v070 = "09_INTEGRATION_RUNTIME/schemas/v0.7.0"` em `pyproject.toml` com `[tool.setuptools.package-data]` (`*.sql`, `*.yaml`, `*.json`), preservando integralmente o mapa de 13 pastas sem duplicar arquivos. Atualizados `write_policy.py`, `schema_registry.py` e `owner_auth_ed25519.py` para carregar recursos padrão via `importlib.resources` (com fallback apenas para execução direta em checkout não instalado). Wheel `thoth_ai_m1-0.7.0.dev2-py3-none-any.whl` (`68.546 bytes`, 32 membros) testado **fora do checkout** tanto em Windows quanto em Linux (com diretório de checkout deletado antes da execução!). | `pyproject.toml`, `04_MEMORY/procedural/__init__.py`, `09_INTEGRATION_RUNTIME/schemas/v0.7.0/__init__.py`, `04_MEMORY/src/thoth_memory/write_policy.py`, `04_MEMORY/src/thoth_memory/owner_auth_ed25519.py`, `09_INTEGRATION_RUNTIME/src/thoth_runtime/schema_registry.py` |
| **`M1-R02`** | `requirements.lock` estava codificado em UTF-16 LE com BOM (gerado por redirecionamento PowerShell) e incluía `colorama==0.4.6` sem marcador Windows; nenhuma validação real em Linux ou Python 3.12 havia sido executada. | Gerados 4 arquivos estritamente em **UTF-8 sem BOM com LF** (`requirements.lock` com `colorama==0.4.6; sys_platform == 'win32'`, `requirements-windows-py315.lock`, `requirements-linux-py312.lock` e `requirements-colab-compat.txt`). Ambiente real **Linux x86_64 Python 3.12.13** provisionado em WSL2 Alpine Linux 3.20, com execução completa dos 98 testes no checkout + instalação do wheel em virtualenv limpo fora do checkout. Incluída wheel pura `rfc8785-0.1.4-py3-none-any.whl` (`Apache-2.0`) + texto integral da licença em `offline_wheelhouse_pure/` para auditoria offline. | `requirements.lock`, `requirements-windows-py315.lock`, `requirements-linux-py312.lock`, `requirements-colab-compat.txt`, `README.md`, `THIRD_PARTY_LICENSES.md` |
| **`M1-R03`** | (a) Ausência de revalidação de revogação/expiração após `BEGIN IMMEDIATE` (janela TOCTOU); (b) verificação SHA-256 de boot opcional e limitada a `write_policy_v0.1.yaml`; (c) parâmetro `_test_inject_reactivated_justifications` exposto na API de produção `execute_owner_rollback()`; (d) necessidade de provar preservação independente das tabelas de controle em rollback. | (a) Implementados `revalidate_attestation_under_lock()` (`attestation.py`), `revalidate_owner_auth_under_lock()` (`owner_auth_ed25519.py`), `revoke_key()` em ambos os keyrings e `clock_fn` injetável; revalidação executada obrigatoriamente **após `BEGIN IMMEDIATE`** em escritas e rollbacks, validada com testes de relógio E contenção real multi-thread SQLite; (b) criado `04_MEMORY/procedural/procedural_integrity.json` com SHA-256 exato dos 4 arquivos procedurais (`write_policy_v0.1.yaml`, `episodic_privacy_policy.yaml`, `positive_rules_v0.1.yaml`, `owner_public_keys.json`), verificado fail-closed em todo boot (`PROCEDURAL_INTEGRITY_HASH_MISMATCH`); (c) **removido completamente** `_test_inject_reactivated_justifications` e implementada operação legítima `REACTIVATE_JUSTIFICATION` com revalidação de DAG acíclico (`422`) e autorização de regra (`403`); (d) provado em teste dedicado que rollback nunca limpa `idempotency_ledger`, `used_attestation_nonces` ou `used_owner_nonces`. | `04_MEMORY/procedural/procedural_integrity.json`, `04_MEMORY/procedural/write_policy_v0.1.yaml`, `04_MEMORY/src/thoth_memory/attestation.py`, `04_MEMORY/src/thoth_memory/owner_auth_ed25519.py`, `04_MEMORY/src/thoth_memory/write_policy.py` |

---

## 3. Evidência de Empacotamento Wheel e Execução Linux/Colab

- **Wheel construído e verificado:** `thoth_ai_m1-0.7.0.dev2-py3-none-any.whl` (`68.546 bytes`, SHA-256 `602E07D602F4B222E8ECA113007472BBA1117A19C257CF13D9132A5558F71EDC`, 32 membros).
- **Recursos confirmados dentro do wheel:**
  - `thoth_memory/schema.sql`
  - `thoth_memory/procedural/write_policy_v0.1.yaml`
  - `thoth_memory/procedural/episodic_privacy_policy.yaml`
  - `thoth_memory/procedural/positive_rules_v0.1.yaml`
  - `thoth_memory/procedural/owner_public_keys.json`
  - `thoth_memory/procedural/procedural_integrity.json`
  - `thoth_runtime/schemas_v070/common_defs.schema.json`
  - `thoth_runtime/schemas_v070/entities.schema.json`
  - `thoth_runtime/schemas_v070/query_decision.schema.json`
  - `thoth_runtime/schemas_v070/write_requests.schema.json`
  - `thoth_runtime/schemas_v070/slot_dependency_rule.schema.json`
- **Validação Linux real (WSL2 Alpine Linux 3.20, kernel `6.18.58.1-microsoft-standard-WSL2 x86_64`, Python `3.12.13`):**
  - Execução no checkout limpo: **`98 passed in 21.03s`** (`M1_1_PYTEST_LINUX_PY312.log`).
  - Execução em virtualenv limpo **com o diretório de checkout deletado** (`/tmp/thoth_m1_1_src` removido antes da execução): smoke test `LINUX_WHEEL_OUTSIDE_CHECKOUT_SMOKE_OK` + **`97 passed, 1 skipped in 17.56s`** (`M1_1_WHEEL_SMOKE_LOG.txt`; o único skip é a checagem de lockfiles da raiz do repositório que não pertence a `site-packages`).
- **Validação Windows (`Python 3.15.1`, `win_amd64`):**
  - Execução no checkout limpo: **`98 passed in 13.86s`** (`M1_1_PYTEST_WINDOWS_PY315.log`).
  - Reinstalação do **mesmo wheel exato** (`SHA-256 602E07D6...`) em virtualenv externo limpo fora do checkout: `CROSS_VERIFY_SHIPPED_WHEEL_ON_WINDOWS_OK` (`M1_1_WHEEL_SMOKE_LOG.txt`).

### Instruções de Reprodução Independente (Linux / Colab / Offline)
```bash
# Opção A — Linux x86_64 Python 3.12 (online):
unzip thoth_ai_m1_1_v0.7.0-draft.zip -d thoth_m1_1
cd thoth_m1_1
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-linux-py312.lock
pytest -vv

# Opção B — Google Colab / Linux Python >= 3.11:
pip install -r requirements-colab-compat.txt
pytest -vv

# Opção C — Auditoria Linux offline (quando dependências padrão já existem, faltando apenas rfc8785):
pip install --no-index --find-links offline_wheelhouse_pure rfc8785==0.1.4
pip install --no-deps thoth_ai_m1-0.7.0.dev2-py3-none-any.whl
pytest -vv
```

---

## 4. Limitações Conhecidas e Riscos Remanescentes

1. **Modelo de ameaça da verificação de cadeia `event_log` (`M1-B04`):** a verificação criptográfica interna detecta corrupção acidental, truncamento, lacunas de sequência, adulteração de `payload_jcs_json`, hashes inconsistentes e divergência de `head_pointer`. Contudo, sem ancoragem externa de checkpoints assinados (ex.: assinatura offline ou log externo imutável), ela não impede que um adversário com acesso privilegiado de escrita ao sistema de arquivos reescreva integralmente toda a tabela `event_log` e recalcule todos os hashes de forma coordenada. Ancoragem externa de checkpoints e verificação incremental por janela ficam registradas como evolução para marcos operacionais futuros (`M5`+).
2. **Custo linear da verificação completa do `event_log` em `M1.1`:** `_verify_event_log_integrity()` percorre `0..N` a cada escrita/rollback, o que é instantâneo na escala de `M1` (dezenas a poucos milhares de eventos), mas exigirá verificação ancorada em checkpoints/snapshots em bancos longos de produção futuros.
3. **Evolução de `positive_rules_v0.1.yaml` em replay histórico (`M1-B03`):** durante `_rebuild_projections_for_active_path(is_replay=True)`, eventos históricos `APPEND_JUSTIFICATION` já gravados e validados criptograficamente no `event_log` não exigem que a versão antiga da regra ainda conste no bundle atual (permitindo rollback entre épocas de regras), enquanto **toda nova escrita** (`APPEND_JUSTIFICATION`) e **toda reativação** (`REACTIVATE_JUSTIFICATION`) exigem autorização estrita no bundle READ_ONLY atual, e o rebuild sempre revalida schema, integridade referencial e aciclicidade completa do DAG.
4. **Cobertura de plataforma Linux (`musllinux` vs `manylinux`/Colab):** a validação Linux local ocorreu em Alpine Linux 3.20 (`musllinux_x86_64`, Python 3.12.13). Como todo o código do `thoth-ai-m1` é Python puro (`py3-none-any`) e todas as dependências diretas possuem wheels oficiais `manylinux_x86_64` no PyPI para Python 3.11/3.12 (além do `requirements-colab-compat.txt`), a compatibilidade com Ubuntu/Debian/Colab é esperada, porém a execução literal dentro de uma instância viva do Google Colab permanece recomendada como checagem operacional antes de `M2-A`.
5. **Escopo `M1` não excedido:** nenhum motor neural (`M2-A`), nenhum motor cognitivo FDE temporal completo (`M2-B`) e nenhum corpus real (`M3`) foram implementados nesta entrega.

---

## 5. Parecer Técnico do Executor

Os seis bloqueadores (`M1-B01` a `M1-B06`) e os três achados de reprodutibilidade/empacotamento/hardening (`M1-R01` a `M1-R03`) foram integralmente corrigidos, cobertos por testes de regressão dedicados e validados em ambiente real **Windows (`Python 3.15.1`)** e **Linux x86_64 (`Python 3.12.13`)**, inclusive via instalação wheel fora do checkout.

Este pacote (`M1_1_EVIDENCE_PACK_v0.7.0-draft/`) é entregue como **candidato à reauditoria independente pelo ChatGPT**. O congelamento contratual de `0.7.0-draft` e qualquer abertura de `M2-A`/`M2-B` permanecem estritamente condicionados ao parecer independente e à aprovação formal do responsável pelo projeto.
