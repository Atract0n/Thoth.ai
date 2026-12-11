# THOTH.ai — Base de Código `M1` (`0.7.0-draft`, Privado e Proprietário)

> **Aviso `D-019`:** Projeto estritamente privado e proprietário (ver `NOTICE_PROPRIETARY.md`). Nenhuma licença pública concedida.  
> **Escopo Exclusivo:** Marco **`M1`** (Fundação de Código, Contratos Executáveis `0.7.0-draft`, Canonicalização RFC 8785, Segurança HMAC/Ed25519, Persistência Transacional SQLite / `P-MEM-01` §3.1 e Validação Estrutural do Adendo Formal).  
> **NÃO implementado em `M1`:** `M2-A` (modelo neural `Thoth-GPT-Modern`), `M2-B` (motor cognitivo FDE temporal completo), `M3` (corpus real — **BLOQUEADO**), `M4` e `M5` (`thoth_adapter` e orquestrador integrado).

---

## 1. Mapa de Módulos (Preservando as 13 Pastas Oficiais do `ROADMAP v0.7`)

- `02_NEURAL_MODEL/src/thoth_neural/` — stub reservado para `M2-A` (não implementado).
- `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/` — stub reservado para `M2-B` (não implementado).
- `04_MEMORY/procedural/` — `write_policy_v0.1.yaml`, `owner_public_keys.json` (sem chaves reais), `episodic_privacy_policy.yaml` (`P-EPI-01`), `positive_rules_v0.1.yaml`.
- `04_MEMORY/src/thoth_memory/` — `thoth_norm_v1.py`, `rfc8785_jcs.py`, `attestation.py`, `owner_auth_ed25519.py`, `schema.sql`, `slot_dependency_validator.py`, `write_policy.py`.
- `04_MEMORY/tests/` — suítes `M1-C`, `M1-D`, `M1-E` e `M1-F`.
- `09_INTEGRATION_RUNTIME/schemas/v0.7.0/` — 5 JSON Schemas Draft 2020-12 executáveis (`0.7.0-draft`, congelamento apenas após aceite independente de `M1`).
- `09_INTEGRATION_RUNTIME/src/thoth_runtime/` — `errors.py`, `models_pydantic.py`, `schema_registry.py`.
- `09_INTEGRATION_RUNTIME/src/thoth_adapter/` — stub reservado para `M5` (não implementado).
- `09_INTEGRATION_RUNTIME/tests/` — suíte `M1-B` de contratos e compatibilidade `0.7.1 -> 0.7.0`.

---

## 2. Reprodução a Partir de Ambiente Limpo (CPU)

### Linux / macOS / Colab (Python `>= 3.11`)
```bash
python3 -m venv .venv_thoth_m1
source .venv_thoth_m1/bin/activate
pip install --upgrade pip
pip install -r requirements.lock
pytest
```

### Windows (PowerShell, Python `>= 3.11`)
```powershell
python -m venv .venv_thoth_m1
.\.venv_thoth_m1\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.lock
pytest
```

### Execução Seletiva por Submarco
```bash
pytest -m m1_contracts
pytest -m m1_jcs
pytest -m m1_security
pytest -m m1_sqlite
pytest -m m1_addendum
```

---

## 3. Segurança Operacional

- **Zero chaves reais no repositório:** `04_MEMORY/procedural/owner_public_keys.json` contém lista vazia de chaves ativas (`fail-closed`); todos os testes geram chaves HMAC e Ed25519 efêmeras em memória durante a execução.
- **Zero banco real ou montagem Drive:** todos os testes SQLite usam bancos temporários locais efêmeros em `tmp_path` (`pytest`) sob `BEGIN IMMEDIATE` e `PRAGMA foreign_keys = ON`.
- **Contratos não congelados:** o rótulo permanece `0.7.0-draft` até validação independente pelo ChatGPT e aceite formal de `M1`.
