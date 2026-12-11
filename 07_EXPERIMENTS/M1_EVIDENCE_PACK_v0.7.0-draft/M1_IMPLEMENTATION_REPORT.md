# M1_IMPLEMENTATION_REPORT — Relatório Técnico de Implementação da Base de Código `M1` (`0.7.0-draft`)

**Projeto:** THOTH.ai *(Privado e Proprietário — `D-019`)*  
**Marco:** **`M1` — Fundação de Código, Contratos Executáveis, Canonicalização RFC 8785, Segurança e Persistência Transacional**  
**Versão Contratual:** **`0.7.0-draft`** *(NÃO congelada automaticamente — aguarda auditoria independente pelo ChatGPT)*  
**Data:** `07/12/2026`  
**Veredito Candidato:** **`CANDIDATO A ACEITE`** *(sujeito à validação independente pelo ChatGPT antes do congelamento de `0.7.0` e antes de qualquer início de `M2-A` ou `M2-B`)*

---

## 1. Autorização, Governança e Limites Cumpridos

- **Fontes autorizadas vinculantes:**
  - `THOTH.ai — Ata de Aprovação M0 e Autorização de M1 v1.0` (Drive ID `14mzh5WRzjCgFnStAQhf4ROVZ_cukdFgpkiMGBN7Z7Ec`)
  - `THOTH.ai — Missão 02 | M1 — Implementação da Base de Código v1.0` (Drive ID `1Zc-o6VWtJH3bnq8_UfUrZZB7OLwimSoeVIh0qe7QrOk`)
  - `_WORKCOPY_MISSAO_01_REV7.1/` (11 arquivos, Drive ID `17-tG_HRF3fLl_RrIBkkfRTM80i9Psvdn`)
  - `01_RESEARCH/THOTH_REV7.1_FORMAL_INFERENCE_ADDENDUM.md` (Drive ID `1xs_I2Vbli10jHF8b1UjUSgrTLVpMDg8L`, SHA-256 `1BC0317D952CC6FF2778096A0F6D537136D0EA2C6FBFCAD848A5C586E55BF8BD`)
- **Regras restritivas respeitadas 100%:**
  - **Privado e proprietário (`D-019`):** `NOTICE_PROPRIETARY.md` incluído; nenhuma licença pública concedida; nenhum repositório remoto público criado; zero publicação externa.
  - **Zero modelos/pesos externos ou APIs de IA:** nenhuma biblioteca de inferência externa, nenhum peso pré-treinado, nenhum dataset real e nenhuma conversa real utilizados.
  - **Escopo estrito de `M1`:** `M2-A` (neural), `M2-B` (motor cognitivo FDE completo), `M3` (corpus real — **BLOQUEADO**), `M4` e `M5` (`thoth_adapter`) **não foram iniciados** (apenas stubs vazios de reserva de namespace no mapa de módulos do `ROADMAP v0.7`).
  - **Zero chaves reais ou bancos reais no pacote:** `04_MEMORY/procedural/owner_public_keys.json` possui lista vazia (`keys: []`, fail-closed); todos os testes utilizam chaves efêmeras geradas em memória e bancos SQLite temporários efêmeros em `tmp_path`.

---

## 2. Ambiente, Dependências Verificadas e Controle de Versão Local

| Parâmetro | Valor Real Verificado |
|---|---|
| **Sistema Operacional** | Windows (`win32`, `amd64`) — código 100% compatível com Linux/CPU e Colab/T4 (Python `>= 3.11`) |
| **Python / pip** | `Python 3.15.1` / `pip 26.3` (ambiente virtual isolado fora do workspace) |
| **Git local** | `git version 2.56.0.windows.2` (somente local em `_M1_WORKSPACE/.git`, zero remoto configurado) |
| **Dependências diretas (`6`)** | `pydantic==2.14.4` (`MIT`), `jsonschema==4.26.0` (`MIT`), `PyYAML==6.0.4` (`MIT`), `cryptography==51.0.1` (`Apache-2.0 OR BSD-3-Clause`), `rfc8785==0.1.4` (`Apache-2.0`), `pytest==9.2.0` (`MIT`) |
| **Dependências transitivas (`15`)** | 100% permissivas (`MIT`, `MIT-0`, `BSD-2-Clause`, `BSD-3-Clause`, `Apache-2.0`, `PSF-2.0`); **zero copyleft (`GPL`/`AGPL`/`LGPL`)** — inventário completo em `THIRD_PARTY_LICENSES.md` e `requirements.lock` |

### Histórico de Commits Locais (`_M1_WORKSPACE/.git`)
- `9d9da4b` — `M1-A: initialize isolated workspace, 13-folder module map, lockfile, and D-019 notices`
- `6d09855` — `M1-B/M1-C: add Draft 2020-12 JSON Schemas, Pydantic v2 models, thoth_norm_v1, and RFC 8785 JCS`
- `b7ce6cf` — `M1-D: add HMAC-SHA256 attestation, Ed25519 owner auth, and declarative procedural configs`
- `bfbccc2` — `M1-E/M1-F: add SQLite schema, transactional P-MEM-01 write policy, and slot DAG validator`
- `e188f7a` — `M1-Tests: add automated suites for contracts, RFC 8785 JCS, HMAC/Ed25519, SQLite P-MEM-01, and M1-F slot DAG`
- `ec779e5` — `M1-Tests: align IEEE 754 0x3eb0c6f7a0b5ed8c expected output (9.999999999999997e-7)`

---

## 3. Baseline Preservada e Diferenças na Raiz `Thoth.ai/`

- **Baseline 100% preservada byte-a-byte (zero arquivos modificados):**
  - `00_FOUNDATION/` (3 `.docx` fundadores: `EFB8D108...`, `AAA9B6AE...`, `C66C6E88...`).
  - `01_RESEARCH/` (`THOTH_INDEPENDENT_AUDIT_REV6.md` `9171659B...` e `THOTH_REV7.1_FORMAL_INFERENCE_ADDENDUM.md` `1BC0317D...`).
  - Cópias históricas `_WORKCOPY_MISSAO_01/` até `_WORKCOPY_MISSAO_01_REV7/` (53 `.md` locais; `REV6` preservada no Drive) e todos os **11 arquivos de `_WORKCOPY_MISSAO_01_REV7.1/`**.
  - Pastas oficiais `02_NEURAL_MODEL/`, `03_COGNITIVE_ARCHITECTURE/`, `04_MEMORY/`, `05_DATASETS/`, `06_TRAINING/`, `08_EVALUATION/`, `09_INTEGRATION_RUNTIME/`, `10_CHECKPOINTS_RELEASES/`, `11_DOCUMENTATION/`, `12_BACKUPS/` na raiz oficial mantidas intactas e vazias.
- **Diferenças exclusivas introduzidas nesta missão:**
  1. Workspace local isolado `_M1_WORKSPACE/` (contendo a árvore completa de 13 pastas do `ROADMAP v0.7` + código/testes `M1` + Git local privado).
  2. Pacote de evidências identificável em `07_EXPERIMENTS/M1_EVIDENCE_PACK_v0.7.0-draft/` (sincronizado exclusivamente para `07_EXPERIMENTS/` no Google Drive).

---

## 4. Arquitetura Implementada (`M1-A` a `M1-F`) e Árvore de Arquivos do Pacote ZIP (`45` Arquivos)

### Resumo por Submarco
- **`M1-A` (Fundação):** `pyproject.toml` (mapeando `package-dir` sem alterar as 13 pastas oficiais), `requirements.lock`, `README.md`, `NOTICE_PROPRIETARY.md`, `THIRD_PARTY_LICENSES.md`, `.gitignore`, stubs isolados de reserva (`thoth_neural`, `thoth_cognitive`, `thoth_adapter`).
- **`M1-B` (Contratos Executáveis `0.7.0-draft`):** 5 JSON Schemas Draft 2020-12 em `09_INTEGRATION_RUNTIME/schemas/v0.7.0/` (`common_defs`, `entities`, `query_decision`, `write_requests`, `slot_dependency_rule`), validador offline `schema_registry.py` com negociação explícita `0.7.1 -> 0.7.0` via `extensions` (rejeitando `0.6.x`/`0.8.x`/`1.0.x` com `THOTH-ERR-VERSION-400`), `errors.py` (10 códigos `ThothError`) e `models_pydantic.py` com invariantes semânticos cruzados (UNDERCUTS `claim_id=null` + XOR alvos, separação estrita de `active_undercutter_ids`/`undercutter_records`, tabela total §4.4, racionais reduzidos canônicos, pontos fechados degenerados `[c, c]`, contadores de identificabilidade `total_* == null` quando incompleta, igualdade de campos espelhados de rollback, rejeição de autoaresta em `Justification`).
- **`M1-C` (Canonicalização):** `thoth_norm_v1.py` (NFC, strip, casefold preservando caixa em `subject_id`, anti-colisão `QUALIFIER_KEY_COLLISION_AFTER_NORM`, `propkey-v1`, **`compute_canonical_conflict_id` `cf1:<sha256>` invariante à ordem e fuso**, UTC RFC 3339 estrito, racionais wire canônicos vs. `serialize_fraction`) separado de `rfc8785_jcs.py` (sobre `rfc8785==0.1.4`, nunca `json.dumps(sort_keys=True)`, com `loads_strict_json` rejeitando chaves duplicadas, `NaN`/`Infinity`, surrogates isolados e UTF-8 inválido).
- **`M1-D` (Segurança):** `attestation.py` (HMAC-SHA256 sobre JCS, `hmac.compare_digest`, rotação/revogação de chaves, janela de validade, TTL `0 < ttl <= 60 s`, clock skew `<= 5 s`, `target_layer`, `semantic_write_permitted == true` e `write_autonomy_enabled == false` **antes do ledger**) e `owner_auth_ed25519.py` (Ed25519 sobre JCS dos 11 campos, `owner_public_keys.json` fail-closed sem chaves reais, TTL `0 < ttl <= 300 s`, igualdade dos 3 campos espelhados `UNSIGNED_FIELD_MISMATCH`, fronteira `0 <= target < observed_head`).
- **`M1-E` (Persistência Transacional SQLite & `P-MEM-01`):** `schema.sql` (gênese `0`, `parent_event_seq` FK + `CHECK (parent_event_seq < event_seq)`, `prev_global_event_sha256` separado de `parent_state_event_sha256`, `idempotency_ledger`, `used_attestation_nonces`, `used_owner_nonces` e projeções com FK), `write_policy.py` (`BEGIN IMMEDIATE`, `PRAGMA foreign_keys = ON`, `PRAGMA synchronous = FULL`, `PRAGMA busy_timeout = 5000`, verificação de hash SHA-256 no boot de `write_policy_v0.1.yaml`, ordem estrita Fase A -> nonce/ledger antes do head -> `observed_head` apenas em operação nova -> validação individual §3.1 para `APPEND_CLAIM`/`APPEND_EVIDENCE`/`APPEND_UNDERCUT`/`APPEND_JUSTIFICATION`/`APPEND_RETRACTION`/`UPDATE_SOURCE_STATUS`/`REGISTER_SOURCE` -> commit atômico sem efeitos parciais; rollback Ed25519 append-only com `CROSS_BRANCH_RESTORE_FORBIDDEN` e limpeza `REC-03`).
- **`M1-F` (Integração Estrutural do Adendo):** `slot_dependency_validator.py` (validação incremental `O(card(V) + card(E))` em `APPEND_JUSTIFICATION` e Kahn *min-heap* `O(card(V) log card(V) + card(E))` rejeitando autoarestas e ciclos com `THOTH-ERR-CYCLE-422` sem mutar o ledger; validação estática de `positive_rules_v0.1.yaml` rejeitando `out_premises` e esquemas cíclicos; **revalidação de aciclicidade em rollback/reativação**; **`collect_ancestor_temporal_boundaries` propagando fronteiras temporais dos ancestrais** sem acoplar subgrafos ortogonais).

### Árvore de Arquivos do Pacote `thoth_ai_m1_v0.7.0-draft.zip` (`45` Arquivos; Zero `.git`/Caches/Venv/Chaves/DBs)
```text
thoth_ai_m1_v0.7.0-draft/
├── .gitignore
├── NOTICE_PROPRIETARY.md
├── README.md
├── THIRD_PARTY_LICENSES.md
├── pyproject.toml
├── requirements.lock
├── 00_FOUNDATION/.gitkeep
├── 01_RESEARCH/.gitkeep
├── 02_NEURAL_MODEL/src/thoth_neural/__init__.py
├── 03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/__init__.py
├── 04_MEMORY/
│   ├── procedural/
│   │   ├── episodic_privacy_policy.yaml
│   │   ├── owner_public_keys.json
│   │   ├── positive_rules_v0.1.yaml
│   │   └── write_policy_v0.1.yaml
│   ├── src/thoth_memory/
│   │   ├── __init__.py
│   │   ├── attestation.py
│   │   ├── owner_auth_ed25519.py
│   │   ├── rfc8785_jcs.py
│   │   ├── schema.sql
│   │   ├── slot_dependency_validator.py
│   │   ├── thoth_norm_v1.py
│   │   └── write_policy.py
│   └── tests/
│       ├── test_addendum_slot_dag.py
│       ├── test_attestation_security.py
│       ├── test_jcs_rfc8785_vectors.py
│       ├── test_owner_ed25519.py
│       └── test_write_policy_sqlite.py
├── 05_DATASETS/.gitkeep
├── 06_TRAINING/.gitkeep
├── 07_EXPERIMENTS/.gitkeep
├── 08_EVALUATION/.gitkeep
├── 09_INTEGRATION_RUNTIME/
│   ├── schemas/v0.7.0/
│   │   ├── common_defs.schema.json
│   │   ├── entities.schema.json
│   │   ├── query_decision.schema.json
│   │   ├── slot_dependency_rule.schema.json
│   │   └── write_requests.schema.json
│   ├── src/thoth_adapter/__init__.py
│   ├── src/thoth_runtime/
│   │   ├── __init__.py
│   │   ├── errors.py
│   │   ├── models_pydantic.py
│   │   └── schema_registry.py
│   └── tests/
│       └── test_contracts_v070.py
├── 10_CHECKPOINTS_RELEASES/.gitkeep
├── 11_DOCUMENTATION/.gitkeep
└── 12_BACKUPS/.gitkeep
```

---

## 5. Instruções de Reprodução a Partir de Ambiente Limpo

```bash
unzip thoth_ai_m1_v0.7.0-draft.zip
cd thoth_ai_m1_v0.7.0-draft
python3 -m venv .venv_clean
source .venv_clean/bin/activate   # Windows: .\.venv_clean\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.lock
pytest -vv --tb=short
```
*(Validado integralmente em pasta limpa recém-descompactada: `58 passed, 0 failed, 0 skipped`, `exit code 0` — ver `M1_PYTEST_LOG.txt`.)*

---

## 6. Pendências Explícitas, Riscos e Veredito `M1`

### Itens Explicitamente Pendentes (Fora do Escopo de `M1`)
1. **Auditoria independente pelo ChatGPT** sobre este pacote antes do congelamento formal dos contratos de `0.7.0-draft` para `0.7.0`.
2. **`M2-A` (Modelo Neural Sintético `A-Nano` + Profiling T4):** aguardando aprovação formal de `M1`.
3. **`M2-B` (Motor Cognitivo Positivo Temporal + `witness_fde_1d` + `EXP-C1a`–`EXP-C9` + execução integral de inferência `INF-T01`–`INF-T10`):** aguardando aprovação formal de `M1`.
4. **`M3` (Corpus Real e Piloto):** **BLOQUEADO** operacionalmente até conclusão de `M2-A`, manifesto concreto por item, requisitos de privacidade LGPD e nova autorização expressa do responsável.
5. **`M5` (`thoth_adapter`, `Orchestrator`, cenários integrados de `EXP-I1`, `EXP-I2`, `EXP-I5a`/`I5b`):** aguardando `M2-B + M4`.

### Riscos Técnicos Conhecidos e Mitigações
- **Versão de Python no ambiente local (`3.15.1`) vs. Colab (`3.11`/`3.12`):** `pyproject.toml` declara `requires-python = ">=3.11"` com faixas compatíveis; `requirements.lock` fixa as versões exatas testadas no ambiente `3.15.1` (em Colab `3.11`/`3.12`, recomenda-se instalar a partir de `pyproject.toml` e regenerar lock de plataforma se alguma wheel for específica de `cp315`).
- **Gerenciamento de chaves em produção:** `owner_public_keys.json` está propositalmente vazio (`fail-closed`); o provisionamento offline de chaves Ed25519 reais do responsável permanece procedimento operacional futuro fora do repositório.
- **Reconstrução de projeções em rollback (`_rebuild_projections_for_active_path`):** adequado para `M1`/`M2-B` inicial com `event_log` moderado; em escala futura (`M5+`), snapshots periódicos verificados por hash podem otimizar rollbacks longos sem alterar a semântica.

### Veredito Final `M1`
**`CANDIDATO A ACEITE`** — todos os entregáveis `M1-A` a `M1-F` foram implementados, testados em ambiente limpo (`58/58 passed`, `0 failed`, `0 skipped`) e empacotados com integridade verificada. Os contratos permanecem em **`0.7.0-draft`** (não congelados) até validação independente pelo ChatGPT.
