# THIRD_PARTY_LICENSES — Inventário Verificado de Dependências de Terceiros (`M1.1`)

**Projeto:** THOTH.ai (Privado e Proprietário — `D-019`)  
**Marco:** `M1.1` — Patch Corretivo sobre `M1` (`0.7.0-draft`)  
**Ambientes Verificados:**
- **Windows:** Python `3.15.1` (`win_amd64`, lock `requirements-windows-py315.lock`)
- **Linux x86_64:** Python `3.12.13` (`WSL2 Alpine Linux 3.20`, kernel `6.18.58.1-microsoft-standard-WSL2`, lock `requirements-linux-py312.lock`)
- **Data da Auditoria de Metadados:** `07/12/2026`

> **Política de Compatibilidade `D-019`:** Todas as dependências diretas e transitivas adotadas em `M1.1` possuem licenças estritamente permissivas (`MIT`, `MIT-0`, `BSD-2-Clause`, `BSD-3-Clause`, `Apache-2.0` ou `PSF-2.0`). **Nenhuma** dependência sob licença copyleft (`GPL`, `AGPL`, `LGPL`) foi instalada ou adotada. Nenhum modelo pré-treinado, peso externo, dataset real ou SDK de API externa de IA foi instalado.

---

## 1. Dependências Diretas de `M1.1` (`6` Pacotes)

| Pacote | Versão Fixada (`requirements.lock`) | Licença Verificada (SPDX) | Origem / Documentação | Finalidade em `M1.1` | Compatível com `D-019`? |
|---|---|---|---|---|---|
| `pydantic` | `2.14.4` | `MIT` | https://github.com/pydantic/pydantic | Modelos de contrato Pydantic v2 e payloads discriminados (`M1-B`, `M1-B01`) | Sim |
| `jsonschema` | `4.26.0` | `MIT` | https://github.com/python-jsonschema/jsonschema | Validação JSON Schema Draft 2020-12 (`M1-B`, `M1-B01`) | Sim |
| `PyYAML` | `6.0.4` | `MIT` | https://pyyaml.org/ | Leitura segura (`yaml.safe_load`) das políticas procedurais READ_ONLY (`M1-E`/`M1-F`) | Sim |
| `cryptography` | `51.0.1` | `Apache-2.0 OR BSD-3-Clause` | https://cryptography.io/ | Assinatura e verificação Ed25519 em `owner_auth_ed25519.py` (`M1-D`) | Sim |
| `rfc8785` | `0.1.4` | `Apache-2.0` | https://trailofbits.github.io/rfc8785.py/ | Canonicalização JSON estrita RFC 8785 (JCS) em `rfc8785_jcs.py` (`M1-C`, `M1-B06`) | Sim |
| `pytest` | `9.2.0` | `MIT` | https://docs.pytest.org/ | Execução automatizada da suíte de testes e regressões de `M1.1` (dev/teste) | Sim |

---

## 2. Dependências Transitivas Verificadas (`14` Linux / `15` Windows)

| Pacote | Versão Fixada | Licença Verificada (SPDX) | Requerido Por | Plataforma | Compatível com `D-019`? |
|---|---|---|---|---|---|
| `annotated-types` | `0.8.0` | `MIT` | `pydantic` | Linux + Windows | Sim |
| `attrs` | `26.1.0` | `MIT` | `jsonschema`, `referencing` | Linux + Windows | Sim |
| `cffi` | `2.1.1` | `MIT-0` | `cryptography` | Linux + Windows | Sim |
| `colorama` | `0.4.6` | `BSD-3-Clause` | `pytest` | Somente Windows (`sys_platform == 'win32'`) | Sim |
| `iniconfig` | `2.3.1` | `MIT` | `pytest` | Linux + Windows | Sim |
| `jsonschema-specifications` | `2025.9.1` | `MIT` | `jsonschema` | Linux + Windows | Sim |
| `packaging` | `26.4` | `Apache-2.0 OR BSD-2-Clause` | `pytest` | Linux + Windows | Sim |
| `pluggy` | `1.7.0` | `MIT` | `pytest` | Linux + Windows | Sim |
| `pycparser` | `3.12` | `BSD-3-Clause` | `cffi` | Linux + Windows | Sim |
| `pydantic_core` | `2.50.5` | `MIT` | `pydantic` | Linux + Windows | Sim |
| `Pygments` | `2.21.0` | `BSD-2-Clause` | `pytest` | Linux + Windows | Sim |
| `referencing` | `0.37.0` | `MIT` | `jsonschema` | Linux + Windows | Sim |
| `rpds-py` | `2026.9.1` | `MIT` | `jsonschema`, `referencing` | Linux + Windows | Sim |
| `typing-inspection` | `0.4.5` | `MIT` | `pydantic` | Linux + Windows | Sim |
| `typing_extensions` | `4.16.0` | `PSF-2.0` | `pydantic`, `typing-inspection` | Linux + Windows | Sim |

*(Ferramentas de build usadas apenas para empacotamento wheel: `pip==26.3` `MIT`, `setuptools==84.2.1` `MIT`, `wheel==0.48.0` `MIT`. Biblioteca padrão Python: `sqlite3`, `hmac`, `hashlib`, `json`, `fractions`, `unicodedata`, `datetime`, `threading`, `importlib.resources` — `PSF-2.0`.)*

---

## 3. Wheel Pura Redistribuída para Auditoria Offline (`offline_wheelhouse_pure/`)

No pacote de evidências `M1_1_EVIDENCE_PACK_v0.7.0-draft/offline_wheelhouse_pure/`, é incluída exclusivamente a wheel pura multiplataforma `rfc8785-0.1.4-py3-none-any.whl` (`9.240 bytes`, SHA-256 `520D690B448ECF0703691C76E1A34A24DDCD4FC5BC41D589CB7C58EC651BCD48`, licença `Apache-2.0`, Trail of Bits), acompanhada de sua cópia integral da licença em `LICENSE_rfc8785_Apache2.txt`, para permitir auditoria independente offline em ambientes Linux sem acesso externo ao PyPI.

---

## 4. Obrigações de Atribuição

- As licenças `MIT`, `BSD-2-Clause`, `BSD-3-Clause` e `Apache-2.0` exigem preservação dos respectivos avisos de copyright e texto de licença em redistribuições contendo esses componentes.
- Nenhuma dessas licenças impõe copyleft ou abertura de código sobre o núcleo proprietário do **THOTH.ai**.
