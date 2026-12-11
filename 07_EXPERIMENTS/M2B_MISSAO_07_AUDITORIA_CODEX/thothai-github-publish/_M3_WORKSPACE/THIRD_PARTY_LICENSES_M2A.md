# THOTH.ai — Auditoria de Licenças de Terceiros (`M2-A` `0.7.0.dev5` — Diretas e Transitivas)

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`, sem licença pública nesta fase)  
**Escopo:** Inventário completo de dependências diretas e transitivas nos dois ambientes CPU `[neural]` auditados (Windows x86_64 `Python 3.15.1` e Linux x86_64 `Ubuntu 24.04.5` / `Python 3.12.3`), preservando integralmente `THIRD_PARTY_LICENSES.md` de `M1.2`.  
**Resultado da auditoria copyleft:** **0 pacotes GPL / AGPL / LGPL encontrados em ambos os ambientes (100% licenças permissivas compatíveis com `D-019`).**

> **Nota para Google Colab Pro (Etapa C):** No runtime Linux CUDA do Colab, o notebook `THOTH_M2A_COLAB_T4_v0.1.ipynb` exporta adicionalmente `colab_env_freeze.txt` e `colab_licenses_audit.json` antes da execução de `EXP-N6a` e `EXP-N7`.

## 1. Ambiente Windows x86_64 (`Python 3.15.1`, `torch 2.15.0+cpu` — 35 pacotes)

| Pacote | Versão Instalada | Escopo | Licença Declarada (`importlib.metadata`) |
| :--- | :--- | :--- | :--- |
| `annotated-types` | `0.8.0` | Transitiva | `MIT` |
| `attrs` | `26.1.0` | Transitiva | `MIT` |
| `cffi` | `2.1.1` | Transitiva | `MIT-0` |
| `colorama` | `0.4.6` | Transitiva | `License :: OSI Approved :: BSD License` |
| `cryptography` | `51.0.1` | Direta base (M1.2) | `Apache-2.0 OR BSD-3-Clause` |
| `filelock` | `4.2.4` | Transitiva | `MIT` |
| `fsspec` | `2026.9.0` | Transitiva | `BSD-3-Clause` |
| `iniconfig` | `2.3.1` | Transitiva | `MIT` |
| `Jinja2` | `3.1.6` | Transitiva | `License :: OSI Approved :: BSD License` |
| `jsonschema` | `4.26.0` | Direta base (M1.2) | `MIT` |
| `jsonschema-specifications` | `2025.9.1` | Transitiva | `MIT` |
| `MarkupSafe` | `2.1.5` | Transitiva | `BSD-3-Clause` |
| `mpmath` | `1.3.0` | Transitiva | `BSD` |
| `networkx` | `3.7` | Transitiva | `BSD-3-Clause` |
| `numpy` | `2.5.5` | Direta `[neural]` (M2-A) | `BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0` |
| `packaging` | `26.4` | Transitiva | `Apache-2.0 OR BSD-2-Clause` |
| `pip` | `26.3` | Ferramenta / `[dev]` | `MIT` |
| `pluggy` | `1.7.0` | Transitiva | `MIT` |
| `psutil` | `7.2.2` | Direta `[neural]` (M2-A) | `BSD-3-Clause` |
| `pycparser` | `3.12` | Transitiva | `BSD-3-Clause` |
| `pydantic` | `2.14.4` | Direta base (M1.2) | `MIT` |
| `pydantic_core` | `2.50.5` | Transitiva | `MIT` |
| `Pygments` | `2.21.0` | Transitiva | `BSD-2-Clause` |
| `pytest` | `9.2.0` | Ferramenta / `[dev]` | `MIT` |
| `PyYAML` | `6.0.4` | Direta base (M1.2) | `MIT` |
| `referencing` | `0.37.0` | Transitiva | `MIT` |
| `rfc8785` | `0.1.4` | Direta base (M1.2) | `License :: OSI Approved :: Apache Software License` |
| `rpds-py` | `2026.9.1` | Transitiva | `MIT` |
| `safetensors` | `0.8.0` | Direta `[neural]` (M2-A) | `License :: OSI Approved :: Apache Software License` |
| `setuptools` | `84.2.1` | Ferramenta / `[dev]` | `MIT` |
| `sympy` | `1.14.0` | Transitiva | `BSD` |
| `torch` | `2.15.0+cpu` | Direta `[neural]` (M2-A) | `Apache-2.0 AND Apache-2.0 WITH LLVM-exception AND BSD-2-Clause AND BSD-3-Clause AND BSL-1.0 AND ISC AND MIT AND Zlib` |
| `typing-inspection` | `0.4.5` | Transitiva | `MIT` |
| `typing_extensions` | `4.16.0` | Transitiva | `PSF-2.0` |
| `wheel` | `0.48.0` | Ferramenta / `[dev]` | `MIT` |

## 2. Ambiente Linux x86_64 (`Ubuntu 24.04.5 LTS`, `glibc 2.39`, `Python 3.12.3`, `torch 2.15.0+cpu` — 34 pacotes)

| Pacote | Versão Instalada | Escopo | Licença Declarada (`importlib.metadata`) |
| :--- | :--- | :--- | :--- |
| `annotated-types` | `0.8.0` | Transitiva | `MIT` |
| `attrs` | `26.1.0` | Transitiva | `MIT` |
| `cffi` | `2.1.1` | Transitiva | `MIT-0` |
| `cryptography` | `51.0.1` | Direta base (M1.2) | `Apache-2.0 OR BSD-3-Clause` |
| `filelock` | `4.2.4` | Transitiva | `MIT` |
| `fsspec` | `2026.9.0` | Transitiva | `BSD-3-Clause` |
| `iniconfig` | `2.3.1` | Transitiva | `MIT` |
| `Jinja2` | `3.1.6` | Transitiva | `License :: OSI Approved :: BSD License` |
| `jsonschema` | `4.26.0` | Direta base (M1.2) | `MIT` |
| `jsonschema-specifications` | `2025.9.1` | Transitiva | `MIT` |
| `MarkupSafe` | `3.0.3` | Transitiva | `BSD-3-Clause` |
| `mpmath` | `1.3.0` | Transitiva | `BSD` |
| `networkx` | `3.7` | Transitiva | `BSD-3-Clause` |
| `numpy` | `2.5.5` | Direta `[neural]` (M2-A) | `BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0` |
| `packaging` | `26.4` | Transitiva | `Apache-2.0 OR BSD-2-Clause` |
| `pip` | `26.3` | Ferramenta / `[dev]` | `MIT` |
| `pluggy` | `1.7.0` | Transitiva | `MIT` |
| `psutil` | `7.2.2` | Direta `[neural]` (M2-A) | `BSD-3-Clause` |
| `pycparser` | `3.12` | Transitiva | `BSD-3-Clause` |
| `pydantic` | `2.14.4` | Direta base (M1.2) | `MIT` |
| `pydantic_core` | `2.50.5` | Transitiva | `MIT` |
| `Pygments` | `2.21.0` | Transitiva | `BSD-2-Clause` |
| `pytest` | `9.2.0` | Ferramenta / `[dev]` | `MIT` |
| `PyYAML` | `6.0.4` | Direta base (M1.2) | `MIT` |
| `referencing` | `0.37.0` | Transitiva | `MIT` |
| `rfc8785` | `0.1.4` | Direta base (M1.2) | `License :: OSI Approved :: Apache Software License` |
| `rpds-py` | `2026.9.1` | Transitiva | `MIT` |
| `safetensors` | `0.8.0` | Direta `[neural]` (M2-A) | `License :: OSI Approved :: Apache Software License` |
| `setuptools` | `84.2.1` | Ferramenta / `[dev]` | `MIT` |
| `sympy` | `1.14.0` | Transitiva | `BSD` |
| `torch` | `2.15.0+cpu` | Direta `[neural]` (M2-A) | `Apache-2.0 AND Apache-2.0 WITH LLVM-exception AND BSD-2-Clause AND BSD-3-Clause AND BSL-1.0 AND ISC AND MIT AND Zlib` |
| `typing-inspection` | `0.4.5` | Transitiva | `MIT` |
| `typing_extensions` | `4.16.0` | Transitiva | `PSF-2.0` |
| `wheel` | `0.48.0` | Ferramenta / `[dev]` | `MIT` |
