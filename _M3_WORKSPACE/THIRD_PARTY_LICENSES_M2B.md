# THOTH.ai — Auditoria de Dependências e Licenças de Terceiros (`M2-B` `0.7.0.dev7` — CPU Pura, Sem PyTorch)

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`, sem licença pública nesta fase)  
**Escopo:** Auditoria integral de dependências diretas e transitivas nos ambientes CPU puros de `M2-B` (Windows x86_64 `Python 3.15.1` e Linux x86_64 Alpine `Python 3.12`), preservando integralmente `THIRD_PARTY_LICENSES.md` (`M1.2`) e `THIRD_PARTY_LICENSES_M2A.md` (`M2-A`).  
**Resultado de dependências de runtime de `M2-B`:** **`0` novas dependências de runtime adicionadas em `M2-B`** — o motor cognitivo `thoth_cognitive` utiliza exclusivamente a biblioteca padrão Python (`fractions.Fraction`, `heapq`, `sqlite3`, `dataclasses`, `time`, `tracemalloc`) + as 5 dependências base imutáveis de `M1.2` (`pydantic`, `jsonschema`, `PyYAML`, `cryptography`, `rfc8785`).  
**Resultado de auditoria copyleft:** **`0` pacotes GPL / AGPL / LGPL em ambos os ambientes.** `hypothesis` (`MPL-2.0`, licença permissiva por arquivo, sem efeito viral em código proprietário separado) está restrito exclusivamente ao extra opcional de desenvolvimento `[dev-cognitive]` e **NÃO** é dependência de runtime nem empacotado no wheel. **ZERO PyTorch / CUDA / GPU.**

## 1. Ambiente Windows x86_64 Sem PyTorch (`Python 3.15.1`, `[dev-cognitive]` — 26 pacotes)

| Pacote | Versão Instalada | Escopo | Licença Declarada (`importlib.metadata`) |
| :--- | :--- | :--- | :--- |
| `annotated-types` | `0.8.0` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `attrs` | `26.1.0` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `cffi` | `2.1.1` | Transitiva runtime (M1.2 herdada) | `MIT-0` |
| `colorama` | `0.4.6` | Ferramenta / [dev] (fora do runtime) | `License :: OSI Approved :: BSD License` |
| `cryptography` | `51.0.1` | Direta runtime (M1.2 herdada; M2-B adiciona 0 deps) | `Apache-2.0 OR BSD-3-Clause` |
| `hypothesis` | `6.170.34` | Opcional [dev-cognitive] (somente testes; fora do wheel) | `MPL-2.0` |
| `iniconfig` | `2.3.1` | Ferramenta / [dev] (fora do runtime) | `MIT` |
| `jsonschema` | `4.26.0` | Direta runtime (M1.2 herdada; M2-B adiciona 0 deps) | `MIT` |
| `jsonschema-specifications` | `2025.9.1` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `packaging` | `26.4` | Ferramenta / [dev] (fora do runtime) | `Apache-2.0 OR BSD-2-Clause` |
| `pip` | `26.3` | Ferramenta / [dev] (fora do runtime) | `MIT` |
| `pluggy` | `1.7.0` | Ferramenta / [dev] (fora do runtime) | `MIT` |
| `pycparser` | `3.12` | Transitiva runtime (M1.2 herdada) | `BSD-3-Clause` |
| `pydantic` | `2.14.4` | Direta runtime (M1.2 herdada; M2-B adiciona 0 deps) | `MIT` |
| `pydantic_core` | `2.50.5` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `Pygments` | `2.21.0` | Ferramenta / [dev] (fora do runtime) | `BSD-2-Clause` |
| `pytest` | `9.2.0` | Ferramenta / [dev] (fora do runtime) | `MIT` |
| `PyYAML` | `6.0.4` | Direta runtime (M1.2 herdada; M2-B adiciona 0 deps) | `MIT` |
| `referencing` | `0.37.0` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `rfc8785` | `0.1.4` | Direta runtime (M1.2 herdada; M2-B adiciona 0 deps) | `License :: OSI Approved :: Apache Software License` |
| `rpds-py` | `2026.9.1` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `setuptools` | `84.2.1` | Ferramenta / [dev] (fora do runtime) | `MIT` |
| `sortedcontainers` | `2.4.0` | Transitiva [dev-cognitive] via hypothesis (fora do wheel) | `Apache 2.0` |
| `typing-inspection` | `0.4.5` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `typing_extensions` | `4.16.0` | Transitiva runtime (M1.2 herdada) | `PSF-2.0` |
| `wheel` | `0.48.0` | Ferramenta / [dev] (fora do runtime) | `MIT` |

## 2. Ambiente Linux x86_64 Sem PyTorch (`Alpine Linux`, `Python 3.12`, runtime mínimo + `pytest` — 23 pacotes)

| Pacote | Versão Instalada | Escopo | Licença Declarada (`importlib.metadata`) |
| :--- | :--- | :--- | :--- |
| `annotated-types` | `0.8.0` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `attrs` | `26.1.0` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `cffi` | `2.1.1` | Transitiva runtime (M1.2 herdada) | `MIT-0` |
| `cryptography` | `51.0.1` | Direta runtime (M1.2 herdada; M2-B adiciona 0 deps) | `Apache-2.0 OR BSD-3-Clause` |
| `iniconfig` | `2.3.1` | Ferramenta / [dev] (fora do runtime) | `MIT` |
| `jsonschema` | `4.26.0` | Direta runtime (M1.2 herdada; M2-B adiciona 0 deps) | `MIT` |
| `jsonschema-specifications` | `2025.9.1` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `packaging` | `26.4` | Ferramenta / [dev] (fora do runtime) | `Apache-2.0 OR BSD-2-Clause` |
| `pip` | `26.3` | Ferramenta / [dev] (fora do runtime) | `MIT` |
| `pluggy` | `1.7.0` | Ferramenta / [dev] (fora do runtime) | `MIT` |
| `pycparser` | `3.12` | Transitiva runtime (M1.2 herdada) | `BSD-3-Clause` |
| `pydantic` | `2.14.4` | Direta runtime (M1.2 herdada; M2-B adiciona 0 deps) | `MIT` |
| `pydantic_core` | `2.50.5` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `Pygments` | `2.21.0` | Ferramenta / [dev] (fora do runtime) | `BSD-2-Clause` |
| `pytest` | `9.2.0` | Ferramenta / [dev] (fora do runtime) | `MIT` |
| `PyYAML` | `6.0.4` | Direta runtime (M1.2 herdada; M2-B adiciona 0 deps) | `MIT` |
| `referencing` | `0.37.0` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `rfc8785` | `0.1.4` | Direta runtime (M1.2 herdada; M2-B adiciona 0 deps) | `License :: OSI Approved :: Apache Software License` |
| `rpds-py` | `2026.9.1` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `setuptools` | `84.2.1` | Ferramenta / [dev] (fora do runtime) | `MIT` |
| `typing-inspection` | `0.4.5` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `typing_extensions` | `4.16.0` | Transitiva runtime (M1.2 herdada) | `PSF-2.0` |
| `wheel` | `0.48.0` | Ferramenta / [dev] (fora do runtime) | `MIT` |
