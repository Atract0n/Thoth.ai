# THOTH.ai — Base de Código `M1.2` + Núcleo Neural `M2-A` (`0.7.0.dev6` / `0.7.0-draft`)

> **Aviso `D-019`:** Projeto estritamente privado e proprietário (ver `NOTICE_PROPRIETARY.md`). Nenhuma licença pública concedida.  
> **Versionamento:**  
> - **Versão técnica do pacote:** **`0.7.0.dev6`** (patch focalizado sobre `M2-A` `0.7.0.dev5`, implementando exclusivamente `F-09` — guardrail ativo e cooperativo de RAM durante o profiling de `EXP-N7`).  
> - **Versão contratual (schemas):** **`0.7.0-draft`** — **IMUTÁVEL** (manutenção provisória expressamente autorizada durante `M2-A`, sem congelamento automático e sem alterações nos 5 schemas executáveis de `M1.2`).  
> **Estado real da validação:**  
> - **Marco `M1.2` (`0.7.0.dev3`):** baseline encerrado, aceito e integralmente preservado (`104` testes preservados sem alterações, funcionando **sem PyTorch**).  
> - **Marco `M2-A` (Etapas A e B em CPU + parcial T4 em `0.7.0.dev5`):** implementado e testado em CPU e parcialmente em NVIDIA Tesla T4 (`EXP-N1`, `EXP-N2` e `EXP-N6a` aprovados em ambas as variantes em `0.7.0.dev5`, sem alterações funcionais nesses protocolos em `0.7.0.dev6`).  
> - **Marco `M2-A` (Etapa C — `EXP-N7` completo em GPU NVIDIA T4 `sm_75` — Google Colab Pro):** **PENDENTE de execução real e auditoria final independente** (`EXP-N7` T4 com `EFFICIENT_ATTENTION`, `MATH`, paridade `FP32`/`FP16`, `RAM`, `VRAM`, `MFU_approx` e guardrail ativo `F-09`). **Nenhum aceite definitivo de `M2-A` foi declarado antes da auditoria final.**  
> - **Fora de escopo / BLOQUEADOS:** `A-Small`, `M2-B` (motor cognitivo FDE temporal completo), `M3` (corpus real e treinamento linguístico — **BLOQUEADO** até gate `D-008 + D-019 + D-020`), `M4`, `M5` (`thoth_adapter`), `M6` e promoção em `releases/`.

---

## 1. Variantes Neurais Implementadas em `M2-A` (`Thoth-GPT-Modern`)

Arquitetura Transformer Decoder-Only Pre-Norm puramente estatística (zero pesos pré-treinados externos, zero APIs externas de IA, zero acoplamento a `thoth_memory`/`thoth_cognitive`/`thoth_adapter`): `6` blocos, `d_model = 384`, `6` cabeças de atenção (`H = H_kv = 6`), `d_head = 64`, `SwiGLU` (`d_ff = 1024`), `RMSNorm` em `FP32`, `RoPE` em `FP32`, atenção causal via `PyTorch SDPA`, contexto nominal `T = 512`, projeções lineares sem viés e embeddings compartilhados obrigatórios (`tie_embeddings = true`, cabeça `LM Head` e `Cross-Entropy` em `FP32`).

| Variante | Vocabulário (`V`) | `N_total` | `N_emb` (tied) | `N_non_emb` | `N_rmsnorm` | `N_matmul_total` |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **`A-Nano-Subword`** | `8192` *(sintético fechado)* | `13.767.552` | `3.145.728` | `10.621.824` | `4.992` | `13.762.560` |
| **`A-Nano-Byte`** | `260` *(4 especiais + 256 bytes UTF-8)* | `10.721.664` | `99.840` | `10.621.824` | `4.992` | `10.716.672` |

---

## 2. Mapa de Módulos (Preservando as 13 Pastas Oficiais do `ROADMAP v0.7`)

- **`02_NEURAL_MODEL/src/thoth_neural/`** *(implementado em `M2-A`)*: `config.py`, `layers.py`, `model.py`, `tokenizer.py`, `batches.py`, `inference.py`, `__init__.py` (importação *lazy* de símbolos dependentes de `torch`).
- **`02_NEURAL_MODEL/tests/`** *(implementado em `M2-A`)*: `test_param_counts.py`, `test_init_audit.py`, `test_causal_mask.py`, `test_sdpa.py`, `test_tokenizer_and_batches.py`, `test_synthetic_overfit.py` (overfit automatizado de `A-Nano-Byte` e `A-Nano-Subword` + checkpoint atômico `safetensors`), `test_ram_and_mfu_formula.py` e `test_m2a_dev5_regressions.py` (`F-01`–`F-08`).
- **`06_TRAINING/`** *(implementado em `M2-A`)*:
  - `configs/`: `exp_n1.yaml`, `exp_n2.yaml`, `exp_n6a.yaml`, `exp_n7.yaml`;
  - `scripts/` *(empacotado como `thoth_training`)*: `checkpoint_io.py` (gerações atômicas em `safetensors` + SHA-256), `metrics.py` (RAM global vs processo em `GiB`, `FLOPs_step_total`, `MFU_approx`, contadores separados), `train.py` (`EXP-N1`, `EXP-N2`, `EXP-N6a`) e `profile_t4.py` (sonda `NVIDIA T4 sm_75`, paridade forçada `SDPA`, `EXP-N7`);
  - `notebooks/`: `THOTH_M2A_COLAB_T4_v0.1.ipynb` (execução futura da Etapa C em Google Colab Pro T4, com verificação externa obrigatória de SHA-256, bloqueio fail-closed e gravação no Drive desabilitada por padrão).
- **`03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/`** — stub reservado para `M2-B` (não implementado).
- **`04_MEMORY/`** — baseline `M1.2` preservado byte a byte (`procedural/`, `src/thoth_memory/`, `tests/`).
- **`09_INTEGRATION_RUNTIME/`** — baseline `M1.2` preservado byte a byte (`schemas/v0.7.0/` com os 5 JSON Schemas `0.7.0-draft`, `src/thoth_runtime/`, `src/thoth_adapter/` reservado para `M5`, `tests/`).

---

## 3. Instalação em Ambiente Limpo e Dependências Opcionais `[neural]`

As dependências de `M2-A` (`torch`, `numpy`, `psutil`, `safetensors`) estão estritamente isoladas em `[project.optional-dependencies] neural` no `pyproject.toml`. **O núcleo `M1` (`thoth_memory` e `thoth_runtime`) continua 100% independente de PyTorch.**

### 3.1 Somente Núcleo `M1` (Sem PyTorch — Linux / Windows)
```bash
python3 -m venv .venv_thoth_m1
source .venv_thoth_m1/bin/activate
pip install --upgrade pip
pip install -r requirements-linux-py312.lock   # ou requirements-windows-py315.lock no Windows
pip install --no-deps thoth_ai_m1-0.7.0.dev6-py3-none-any.whl
pytest 04_MEMORY/tests 09_INTEGRATION_RUNTIME/tests
```

### 3.2 Ambiente Completo `M1` + `M2-A` CPU (`[neural]`)

**Linux x86_64 (Python `3.12`)**
```bash
python3 -m venv .venv_thoth_m2a
source .venv_thoth_m2a/bin/activate
pip install --upgrade pip
pip install -r requirements-m2a-cpu-linux-py312.lock
pip install --no-deps -e .
pytest
```

**Windows (PowerShell, Python `3.15`)**
```powershell
python -m venv .venv_thoth_m2a
.\.venv_thoth_m2a\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-m2a-cpu-windows-py315.lock
python -m pip install --no-deps -e .
pytest
```

### 3.3 Validação do Wheel Fora do Checkout Sem PyTorch (`M1-R01` / Independência `M1`)
```bash
pip wheel --no-deps --no-build-isolation . -w dist/
# Em um virtualenv limpo sem PyTorch e diretório de trabalho externo ao checkout:
pip install dist/thoth_ai_m1-0.7.0.dev6-py3-none-any.whl
cd /tmp
python3 -c "import importlib.util; assert importlib.util.find_spec('torch') is None; from thoth_runtime.schema_registry import ThothSchemaRegistry; from thoth_memory.write_policy import read_schema_sql_text, verify_procedural_integrity_manifest; assert len(ThothSchemaRegistry().loaded_files)==5; assert 'conflicts' in read_schema_sql_text(); assert len(verify_procedural_integrity_manifest())==4; print('WHEEL_OUTSIDE_CHECKOUT_NO_TORCH_OK')"
```

---

## 4. Comandos de Testes e Experimentos CPU (`M2-A`)

### 4.1 Execução Seletiva de Testes (`pytest`)
```bash
# Suíte completa (104 M1.2 + 30 M2-A base + overfit A-Nano-Subword + regressões dev5)
pytest

# Apenas regressão M1.2
pytest 04_MEMORY/tests 09_INTEGRATION_RUNTIME/tests

# Apenas testes neurais M2-A por marcador
pytest -m m2a_params
pytest -m m2a_init
pytest -m m2a_causal
pytest -m m2a_sdpa
pytest -m m2a_data
pytest -m m2a_overfit
pytest -m m2a_metrics
pytest -m m2a_dev5_regression
pytest -m m2a_dev6_f09
```

### 4.2 Execução dos Protocolos Sintéticos em CPU (Já Implementados)
```bash
python 06_TRAINING/scripts/train.py --exp EXP-N1 --variant A-Nano-Subword --device cpu
python 06_TRAINING/scripts/train.py --exp EXP-N1 --variant A-Nano-Byte --device cpu
python 06_TRAINING/scripts/train.py --exp EXP-N2 --variant A-Nano-Subword --device cpu
python 06_TRAINING/scripts/train.py --exp EXP-N2 --variant A-Nano-Byte --device cpu
python 06_TRAINING/scripts/profile_t4.py --mode cpu_smoke --variant A-Nano-Subword
python 06_TRAINING/scripts/profile_t4.py --mode cpu_smoke --variant A-Nano-Byte
```

### 4.3 Etapa C — Validação em GPU NVIDIA T4 `sm_75` (PENDENTE)
`EXP-N6a` (200 passos `FP16 AMP` vs `FP32`), `EXP-N2` (`FP16 AMP`) e `EXP-N7` real (`EFFICIENT_ATTENTION` e `MATH` forçados, VRAM, RAM e `MFU_approx`) **exigem GPU NVIDIA T4 (`sm_75`) real** e permanecem pendentes de execução autorizada via `06_TRAINING/notebooks/THOTH_M2A_COLAB_T4_v0.1.ipynb` no Google Colab Pro. `EXP-N6a` recusa execução em CPU (`RuntimeError`) para evitar emulação inválida.

---

## 5. Segurança Operacional e Governança

- **Zero chaves reais e zero corpus real no repositório:** `04_MEMORY/procedural/owner_public_keys.json` permanece vazio (`fail-closed`); todos os experimentos de `M2-A` utilizam exclusivamente lotes sintéticos determinísticos.
- **Serialização segura (`safetensors`):** checkpoints gravados como gerações atômicas (`staging` -> `generations/` -> `LATEST_COMMIT.json`) com SHA-256 e zero `pickle`.
- **Auditoria de licenças:** `THIRD_PARTY_LICENSES.md` (`M1.2`) preservado + `THIRD_PARTY_LICENSES_M2A.md` cobrindo todas as dependências diretas e transitivas de `[neural]` (zero copyleft `GPL`/`AGPL`).
- **Contratos não congelados:** `0.7.0-draft` permanece vigente sem congelamento automático até deliberação expressa do responsável.
