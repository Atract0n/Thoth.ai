# THIRD_PARTY_LICENSES — Inventário Verificado de Dependências de Terceiros (`M1`)

**Projeto:** THOTH.ai (Privado e Proprietário — `D-019`)  
**Marco:** `M1` — Fundação de Código, Contratos Executáveis e Segurança (`0.7.0-draft`)  
**Ambiente Verificado:** Python `3.15.1` (Windows `win_amd64`, compatível com Linux/CPU e Colab/T4 para Python `>= 3.11`)  
**Data da Auditoria de Metadados (`importlib.metadata`):** `07/12/2026`

> **Política de Compatibilidade `D-019`:** Todas as dependências diretas e transitivas adotadas em `M1` possuem licenças estritamente permissivas (`MIT`, `MIT-0`, `BSD-2-Clause`, `BSD-3-Clause`, `Apache-2.0` ou `PSF-2.0`). **Nenhuma** dependência sob licença copyleft (`GPL`, `AGPL`, `LGPL`) foi instalada ou adotada. Nenhum modelo pré-treinado, peso externo, dataset real ou SDK de API externa de IA foi instalado.

---

## 1. Dependências Diretas de `M1` (`6` Pacotes)

| Pacote | Versão Fixada (`requirements.lock`) | Licença Verificada (SPDX) | Origem / Documentação | Finalidade em `M1` | Compatível com `D-019`? |
|---|---|---|---|---|---|
| `pydantic` | `2.14.4` | `MIT` | https://github.com/pydantic/pydantic | Modelos de contrato Pydantic v2 (`M1-B`) | Sim |
| `jsonschema` | `4.26.0` | `MIT` | https://github.com/python-jsonschema/jsonschema | Validação JSON Schema Draft 2020-12 (`M1-B`) | Sim |
| `PyYAML` | `6.0.4` | `MIT` | https://pyyaml.org/ | Leitura segura (`yaml.safe_load`) de `write_policy_v0.1.yaml` e `positive_rules_v0.1.yaml` (`M1-E`/`M1-F`) | Sim |
| `cryptography` | `51.0.1` | `Apache-2.0 OR BSD-3-Clause` | https://cryptography.io/ | Assinatura e verificação Ed25519 em `owner_auth_ed25519.py` (`M1-D`) | Sim |
| `rfc8785` | `0.1.4` | `Apache-2.0` | https://trailofbits.github.io/rfc8785.py/ | Canonicalização JSON estrita RFC 8785 (JCS) em `rfc8785_jcs.py` (`M1-C`) | Sim |
| `pytest` | `9.2.0` | `MIT` | https://docs.pytest.org/ | Execução automatizada da suíte de testes de `M1` (somente dev/teste) | Sim |

---

## 2. Dependências Transitivas Verificadas (`15` Pacotes)

| Pacote | Versão Fixada | Licença Verificada (SPDX) | Requerido Por | Compatível com `D-019`? |
|---|---|---|---|---|
| `annotated-types` | `0.8.0` | `MIT` | `pydantic` | Sim |
| `attrs` | `26.1.0` | `MIT` | `jsonschema`, `referencing` | Sim |
| `cffi` | `2.1.1` | `MIT-0` | `cryptography` | Sim |
| `colorama` | `0.4.6` | `BSD-3-Clause` | `pytest` (Windows) | Sim |
| `iniconfig` | `2.3.1` | `MIT` | `pytest` | Sim |
| `jsonschema-specifications` | `2025.9.1` | `MIT` | `jsonschema` | Sim |
| `packaging` | `26.4` | `Apache-2.0 OR BSD-2-Clause` | `pytest` | Sim |
| `pluggy` | `1.7.0` | `MIT` | `pytest` | Sim |
| `pycparser` | `3.12` | `BSD-3-Clause` | `cffi` | Sim |
| `pydantic_core` | `2.50.5` | `MIT` | `pydantic` | Sim |
| `Pygments` | `2.21.0` | `BSD-2-Clause` | `pytest` | Sim |
| `referencing` | `0.37.0` | `MIT` | `jsonschema` | Sim |
| `rpds-py` | `2026.9.1` | `MIT` | `jsonschema`, `referencing` | Sim |
| `typing-inspection` | `0.4.5` | `MIT` | `pydantic` | Sim |
| `typing_extensions` | `4.16.0` | `PSF-2.0` | `pydantic`, `typing-inspection` | Sim |

*(Ferramenta de empacotamento do ambiente virtual: `pip==26.3`, licença `MIT`. Biblioteca padrão Python utilizada: `sqlite3`, `hmac`, `hashlib`, `json`, `fractions`, `unicodedata`, `datetime`, `threading`, `uuid` — `PSF-2.0`.)*

---

## 3. Obrigações de Atribuição

- As licenças `MIT`, `BSD-2-Clause`, `BSD-3-Clause` e `Apache-2.0` exigem preservação dos respectivos avisos de copyright e texto de licença em eventual redistribuição futura de binários/pacotes contendo esses componentes.
- Nenhuma dessas licenças impõe copyleft ou abertura de código sobre o núcleo proprietário do **THOTH.ai**.
