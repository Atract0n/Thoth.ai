# THOTH.ai — Auditoria de Dependências e Licenças de Terceiros (`M2-B` `0.7.0.dev8` — Requisito Complementar C-06)

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`, sem licença pública nesta fase)  
**Escopo:** Auditoria integral de dependências nos ambientes efetivamente utilizados na Missão 05.1 (`0.7.0.dev8`): Windows CPU sem PyTorch (`Python 3.15.1`), Linux Alpine CPU sem PyTorch (`Python 3.12.13`) e Linux Ubuntu 24.04.5 CPU acumulado `[neural]` (`Python 3.12.3`).  
**Resultado C-06:** **`0` novas dependências de runtime adicionadas em `0.7.0.dev8`**, `hypothesis` mantido estritamente restrito ao extra opcional de desenvolvimento `[dev-cognitive]` (verificado em `METADATA` do wheel e fora do checkout), **`0` modelos pré-treinados, `0` APIs externas de IA e `0` frameworks cognitivos de terceiros.**  
**Auditoria copyleft (`C-06`):** **`0` pacotes GPL / AGPL / LGPL** em runtime ou dev nos ambientes sem PyTorch (`hypothesis` sob `MPL-2.0` é apenas `[dev-cognitive]`). **ZERO uso de GPU ou créditos Colab Pro.**

## 1. Windows x86_64 Sem PyTorch (`Python 3.15.1`, `[dev-cognitive]` — 26 pacotes)

| Pacote | Versão Instalada | Escopo | Licença Declarada |
| :--- | :--- | :--- | :--- |
| `annotated-types` | `0.8.0` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `attrs` | `26.1.0` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `cffi` | `2.1.1` | Transitiva runtime (M1.2 herdada) | `MIT-0` |
| `colorama` | `0.4.6` | Ferramenta `[dev]` (fora do runtime) | `License :: OSI Approved :: BSD License` |
| `cryptography` | `51.0.1` | Direta runtime (M1.2 herdada; DEV8 adiciona 0 deps) | `Apache-2.0 OR BSD-3-Clause` |
| `hypothesis` | `6.170.34` | Opcional `[dev-cognitive]` (somente dev/testes; fora do wheel runtime) | `MPL-2.0` |
| `iniconfig` | `2.3.1` | Ferramenta `[dev]` (fora do runtime) | `MIT` |
| `jsonschema` | `4.26.0` | Direta runtime (M1.2 herdada; DEV8 adiciona 0 deps) | `MIT` |
| `jsonschema-specifications` | `2025.9.1` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `packaging` | `26.4` | Ferramenta `[dev]` (fora do runtime) | `Apache-2.0 OR BSD-2-Clause` |
| `pip` | `26.3` | Ferramenta `[dev]` (fora do runtime) | `MIT` |
| `pluggy` | `1.7.0` | Ferramenta `[dev]` (fora do runtime) | `MIT` |
| `pycparser` | `3.12` | Transitiva runtime (M1.2 herdada) | `BSD-3-Clause` |
| `pydantic` | `2.14.4` | Direta runtime (M1.2 herdada; DEV8 adiciona 0 deps) | `MIT` |
| `pydantic_core` | `2.50.5` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `Pygments` | `2.21.0` | Ferramenta `[dev]` (fora do runtime) | `BSD-2-Clause` |
| `pytest` | `9.2.0` | Ferramenta `[dev]` (fora do runtime) | `MIT` |
| `PyYAML` | `6.0.4` | Direta runtime (M1.2 herdada; DEV8 adiciona 0 deps) | `MIT` |
| `referencing` | `0.37.0` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `rfc8785` | `0.1.4` | Direta runtime (M1.2 herdada; DEV8 adiciona 0 deps) | `License :: OSI Approved :: Apache Software License` |
| `rpds-py` | `2026.9.1` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `setuptools` | `84.2.1` | Ferramenta `[dev]` (fora do runtime) | `MIT` |
| `sortedcontainers` | `2.4.0` | Transitiva `[dev-cognitive]` via `hypothesis` (somente dev/testes) | `Apache 2.0` |
| `typing-inspection` | `0.4.5` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `typing_extensions` | `4.16.0` | Transitiva runtime (M1.2 herdada) | `PSF-2.0` |
| `wheel` | `0.48.0` | Ferramenta `[dev]` (fora do runtime) | `MIT` |

## 2. Linux x86_64 Alpine Sem PyTorch (`Python 3.12`, `[dev-cognitive]` — 25 pacotes)

| Pacote | Versão Instalada | Escopo | Licença Declarada |
| :--- | :--- | :--- | :--- |
| `annotated-types` | `0.8.0` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `attrs` | `26.1.0` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `cffi` | `2.1.1` | Transitiva runtime (M1.2 herdada) | `MIT-0` |
| `cryptography` | `51.0.1` | Direta runtime (M1.2 herdada; DEV8 adiciona 0 deps) | `Apache-2.0 OR BSD-3-Clause` |
| `hypothesis` | `6.170.35` | Opcional `[dev-cognitive]` (somente dev/testes; fora do wheel runtime) | `MPL-2.0` |
| `iniconfig` | `2.3.1` | Ferramenta `[dev]` (fora do runtime) | `MIT` |
| `jsonschema` | `4.26.0` | Direta runtime (M1.2 herdada; DEV8 adiciona 0 deps) | `MIT` |
| `jsonschema-specifications` | `2025.9.1` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `packaging` | `26.4` | Ferramenta `[dev]` (fora do runtime) | `Apache-2.0 OR BSD-2-Clause` |
| `pip` | `26.3` | Ferramenta `[dev]` (fora do runtime) | `MIT` |
| `pluggy` | `1.7.0` | Ferramenta `[dev]` (fora do runtime) | `MIT` |
| `pycparser` | `3.12` | Transitiva runtime (M1.2 herdada) | `BSD-3-Clause` |
| `pydantic` | `2.14.4` | Direta runtime (M1.2 herdada; DEV8 adiciona 0 deps) | `MIT` |
| `pydantic_core` | `2.50.5` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `Pygments` | `2.21.0` | Ferramenta `[dev]` (fora do runtime) | `BSD-2-Clause` |
| `pytest` | `9.2.0` | Ferramenta `[dev]` (fora do runtime) | `MIT` |
| `PyYAML` | `6.0.4` | Direta runtime (M1.2 herdada; DEV8 adiciona 0 deps) | `MIT` |
| `referencing` | `0.37.0` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `rfc8785` | `0.1.4` | Direta runtime (M1.2 herdada; DEV8 adiciona 0 deps) | `License :: OSI Approved :: Apache Software License` |
| `rpds-py` | `2026.9.1` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `setuptools` | `84.2.1` | Ferramenta `[dev]` (fora do runtime) | `MIT` |
| `sortedcontainers` | `2.4.0` | Transitiva `[dev-cognitive]` via `hypothesis` (somente dev/testes) | `Apache 2.0` |
| `typing-inspection` | `0.4.5` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `typing_extensions` | `4.16.0` | Transitiva runtime (M1.2 herdada) | `PSF-2.0` |
| `wheel` | `0.48.0` | Ferramenta `[dev]` (fora do runtime) | `MIT` |

## 3. Linux Ubuntu 24.04.5 LTS CPU Acumulado (`[neural]` + `[dev-cognitive]` — 36 pacotes)

| Pacote | Versão Instalada | Escopo | Licença Declarada |
| :--- | :--- | :--- | :--- |
| `annotated-types` | `0.8.0` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `attrs` | `26.1.0` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `cffi` | `2.1.1` | Transitiva runtime (M1.2 herdada) | `MIT-0` |
| `cryptography` | `51.0.1` | Direta runtime (M1.2 herdada; DEV8 adiciona 0 deps) | `Apache-2.0 OR BSD-3-Clause` |
| `filelock` | `4.2.4` | Opcional `[neural]` M2-A CPU (fora do núcleo cognitivo sem PyTorch) | `MIT` |
| `fsspec` | `2026.9.0` | Opcional `[neural]` M2-A CPU (fora do núcleo cognitivo sem PyTorch) | `BSD-3-Clause` |
| `hypothesis` | `6.170.35` | Opcional `[dev-cognitive]` (somente dev/testes; fora do wheel runtime) | `MPL-2.0` |
| `iniconfig` | `2.3.1` | Ferramenta `[dev]` (fora do runtime) | `MIT` |
| `Jinja2` | `3.1.6` | Opcional `[neural]` M2-A CPU (fora do núcleo cognitivo sem PyTorch) | `License :: OSI Approved :: BSD License` |
| `jsonschema` | `4.26.0` | Direta runtime (M1.2 herdada; DEV8 adiciona 0 deps) | `MIT` |
| `jsonschema-specifications` | `2025.9.1` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `MarkupSafe` | `3.0.3` | Opcional `[neural]` M2-A CPU (fora do núcleo cognitivo sem PyTorch) | `BSD-3-Clause` |
| `mpmath` | `1.3.0` | Opcional `[neural]` M2-A CPU (fora do núcleo cognitivo sem PyTorch) | `BSD` |
| `networkx` | `3.7` | Opcional `[neural]` M2-A CPU (fora do núcleo cognitivo sem PyTorch) | `BSD-3-Clause` |
| `numpy` | `2.5.5` | Opcional `[neural]` M2-A CPU (fora do núcleo cognitivo sem PyTorch) | `BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0` |
| `packaging` | `26.4` | Ferramenta `[dev]` (fora do runtime) | `Apache-2.0 OR BSD-2-Clause` |
| `pip` | `26.3` | Ferramenta `[dev]` (fora do runtime) | `MIT` |
| `pluggy` | `1.7.0` | Ferramenta `[dev]` (fora do runtime) | `MIT` |
| `psutil` | `7.2.2` | Opcional `[neural]` M2-A CPU (fora do núcleo cognitivo sem PyTorch) | `BSD-3-Clause` |
| `pycparser` | `3.12` | Transitiva runtime (M1.2 herdada) | `BSD-3-Clause` |
| `pydantic` | `2.14.4` | Direta runtime (M1.2 herdada; DEV8 adiciona 0 deps) | `MIT` |
| `pydantic_core` | `2.50.5` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `Pygments` | `2.21.0` | Ferramenta `[dev]` (fora do runtime) | `BSD-2-Clause` |
| `pytest` | `9.2.0` | Ferramenta `[dev]` (fora do runtime) | `MIT` |
| `PyYAML` | `6.0.4` | Direta runtime (M1.2 herdada; DEV8 adiciona 0 deps) | `MIT` |
| `referencing` | `0.37.0` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `rfc8785` | `0.1.4` | Direta runtime (M1.2 herdada; DEV8 adiciona 0 deps) | `License :: OSI Approved :: Apache Software License` |
| `rpds-py` | `2026.9.1` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `safetensors` | `0.8.0` | Opcional `[neural]` M2-A CPU (fora do núcleo cognitivo sem PyTorch) | `License :: OSI Approved :: Apache Software License` |
| `setuptools` | `84.2.1` | Ferramenta `[dev]` (fora do runtime) | `MIT` |
| `sortedcontainers` | `2.4.0` | Transitiva `[dev-cognitive]` via `hypothesis` (somente dev/testes) | `Apache 2.0` |
| `sympy` | `1.14.0` | Opcional `[neural]` M2-A CPU (fora do núcleo cognitivo sem PyTorch) | `BSD` |
| `torch` | `2.15.0+cpu` | Opcional `[neural]` M2-A CPU (fora do núcleo cognitivo sem PyTorch) | `Apache-2.0 AND Apache-2.0 WITH LLVM-exception AND BSD-2-Clause AND BSD-3-Clause AND BSL-1.0 AND ISC AND MIT AND Zlib` |
| `typing-inspection` | `0.4.5` | Transitiva runtime (M1.2 herdada) | `MIT` |
| `typing_extensions` | `4.16.0` | Transitiva runtime (M1.2 herdada) | `PSF-2.0` |
| `wheel` | `0.48.0` | Ferramenta `[dev]` (fora do runtime) | `MIT` |
