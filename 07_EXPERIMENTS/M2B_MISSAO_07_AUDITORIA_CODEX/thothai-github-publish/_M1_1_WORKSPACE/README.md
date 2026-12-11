# THOTH.ai — Base de Código `M1.1` (`0.7.0-draft`, Privado e Proprietário)

> **Aviso `D-019`:** Projeto estritamente privado e proprietário (ver `NOTICE_PROPRIETARY.md`). Nenhuma licença pública concedida.  
> **Escopo Exclusivo:** Patch corretivo **`M1.1`** sobre o marco **`M1`** (Fundação de Código, Contratos Executáveis `0.7.0-draft`, Canonicalização RFC 8785, Segurança HMAC/Ed25519, Persistência Transacional SQLite / `P-MEM-01` §3.1, Verificação de Cadeia do `event_log`, `APPEND_CONFLICT` e Validação Estrutural do Adendo Formal).  
> **NÃO implementado em `M1.1`:** `M2-A` (modelo neural `Thoth-GPT-Modern`), `M2-B` (motor cognitivo FDE temporal completo), `M3` (corpus real — **BLOQUEADO**), `M4` e `M5` (`thoth_adapter` e orquestrador integrado).

---

## 1. Mapa de Módulos (Preservando as 13 Pastas Oficiais do `ROADMAP v0.7`)

- `02_NEURAL_MODEL/src/thoth_neural/` — stub reservado para `M2-A` (não implementado).
- `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/` — stub reservado para `M2-B` (não implementado).
- `04_MEMORY/procedural/` — pacote empacotado (`thoth_memory.procedural`) contendo `write_policy_v0.1.yaml`, `owner_public_keys.json` (sem chaves reais), `episodic_privacy_policy.yaml` (`P-EPI-01`), `positive_rules_v0.1.yaml` e manifesto de integridade SHA-256 `procedural_integrity.json`.
- `04_MEMORY/src/thoth_memory/` — `thoth_norm_v1.py`, `rfc8785_jcs.py`, `attestation.py`, `owner_auth_ed25519.py`, `schema.sql` (empacotado via `importlib.resources`), `slot_dependency_validator.py`, `write_policy.py`.
- `04_MEMORY/tests/` — suítes `M1-C`, `M1-D`, `M1-E`, `M1-F` e regressões dedicadas `test_m1_1_regressions.py`.
- `09_INTEGRATION_RUNTIME/schemas/v0.7.0/` — pacote empacotado (`thoth_runtime.schemas_v070`) com os 5 JSON Schemas Draft 2020-12 executáveis (`0.7.0-draft`, congelamento apenas após aceite independente).
- `09_INTEGRATION_RUNTIME/src/thoth_runtime/` — `errors.py`, `models_pydantic.py`, `schema_registry.py`.
- `09_INTEGRATION_RUNTIME/src/thoth_adapter/` — stub reservado para `M5` (não implementado).
- `09_INTEGRATION_RUNTIME/tests/` — suíte `M1-B` de contratos e compatibilidade `0.7.1 -> 0.7.0`.

---

## 2. Reprodução a Partir de Ambiente Limpo (CPU)

Todos os arquivos de dependências (`requirements.lock`, `requirements-linux-py312.lock`, `requirements-windows-py315.lock`, `requirements-colab-compat.txt`) são **UTF-8 estrito sem BOM com quebras LF**.

### Linux x86_64 (Python `3.12`)
```bash
python3 -m venv .venv_thoth_m1_1
source .venv_thoth_m1_1/bin/activate
pip install --upgrade pip
pip install -r requirements-linux-py312.lock
pytest
```

### Google Colab / Linux CPU (Python `>= 3.11`)
```bash
pip install -r requirements-colab-compat.txt
pytest
```

### Auditoria Offline em Linux (usando `offline_wheelhouse_pure/` do Pacote de Evidências)
Caso o ambiente Linux já possua `pydantic`, `jsonschema`, `PyYAML`, `cryptography` e `pytest`, mas não possua acesso externo ao PyPI para `rfc8785`:
```bash
pip install --no-index --find-links offline_wheelhouse_pure rfc8785==0.1.4
pip install --no-deps thoth_ai_m1-0.7.0.dev2-py3-none-any.whl
pytest
```

### Instalação do Wheel Fora do Checkout (`M1-R01`)
```bash
pip wheel --no-deps --no-build-isolation . -w dist/
# Em um virtualenv limpo e diretório de trabalho externo ao repositório:
pip install dist/thoth_ai_m1-0.7.0.dev2-py3-none-any.whl
cd /tmp
python3 -c "from thoth_runtime.schema_registry import ThothSchemaRegistry; from thoth_memory.write_policy import read_schema_sql_text, verify_procedural_integrity_manifest; assert len(ThothSchemaRegistry().loaded_files)==5; assert 'conflicts' in read_schema_sql_text(); assert len(verify_procedural_integrity_manifest())==4; print('WHEEL_OUTSIDE_CHECKOUT_OK')"
```

### Windows (PowerShell, Python `3.11+`)
```powershell
python -m venv .venv_thoth_m1_1
.\.venv_thoth_m1_1\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-windows-py315.lock
pytest
```

### Execução Seletiva por Submarco
```bash
pytest -m m1_contracts
pytest -m m1_jcs
pytest -m m1_security
pytest -m m1_sqlite
pytest -m m1_addendum
pytest -m m1_1_regression
```

---

## 3. Segurança Operacional

- **Zero chaves reais no repositório:** `04_MEMORY/procedural/owner_public_keys.json` contém lista vazia de chaves ativas (`fail-closed`); todos os testes geram chaves HMAC e Ed25519 efêmeras em memória.
- **Integridade de boot:** `MemoryWritePolicyEngine` verifica no boot os hashes SHA-256 dos 4 arquivos procedurais contra `procedural_integrity.json` e a cadeia criptográfica completa do `event_log` (entrando em `emergency_read_only` com `THOTH-ERR-INTEGRITY-500` em caso de divergência).
- **Zero ganchos de teste em produção:** nenhum parâmetro `_test_*` existe na API pública de escrita ou rollback.
- **Contratos não congelados:** o rótulo permanece `0.7.0-draft` até auditoria independente e aceite formal pelo responsável do projeto.
