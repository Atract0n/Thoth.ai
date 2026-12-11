# THOTH.ai — Relatório de Implementação da Missão 03 (`M2-A` / `0.7.0.dev4`)

**Documento:** `M2A_IMPLEMENTATION_REPORT.md`  
**Pacote:** `07_EXPERIMENTS/M2A_EVIDENCE_PACK_v0.7.0.dev4/`  
**Data:** 08/12/2026  
**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`, sem licença pública nesta fase)  
**Versão técnica:** `0.7.0.dev4` | **Versão contratual:** `0.7.0-draft` (mantida sem congelamento automático conforme autorização expressa)  
**Baseline de origem:** `M1.2` (`0.7.0.dev3`, ZIP SHA-256 `D686280DA3414EC3B6EB5DBF52363CC4947E7325CB0880C291412DA02E4DDEC1`)  
**Especificação de referência:** `THOTH_M2A_PLANNING_SPEC_v0.2-draft.md` (SHA-256 `C151E025E7F42CFE4611304C648A1AD923DAA321962B4C8E632486762EAEF3FB`)  
**Estado da entrega:** **CANDIDATO CPU VALIDADO** (`Etapas A, B e D-CPU concluídas com 134/134 testes verdes`; **aceite final de `M2-A` pendente da execução real da Etapa C em Google Colab Pro com GPU NVIDIA T4 `sm_75`**).

---

## 1. Resumo Executivo

Foram construídos, testados e auditados localmente os primeiros modelos neurais próprios e executáveis do **THOTH.ai** (`Thoth-GPT-Modern` nas duas variantes aprovadas **`A-Nano-Subword`** com `13.767.552` parâmetros e **`A-Nano-Byte`** com `10.721.664` parâmetros), inicializados integralmente do zero sob sementes registradas (`INV-01`), sem pesos externos, sem APIs externas, sem corpus real e sem qualquer acoplamento à camada cognitiva ou à memória SQLite (`INV-02`).

Todos os **5 schemas `0.7.0-draft`**, os componentes aceitos de **`M1.2`** e todos os **104 testes anteriores** permaneceram integralmente intactos, tendo sido comprovado em Linux (`Python 3.12.13`) e Windows (`Python 3.15.1`) que o wheel canônico `0.7.0.dev4` executa integralmente o núcleo `M1` fora do checkout removido **sem PyTorch instalado**.

Como o host local de desenvolvimento não possui GPU NVIDIA (`NO_NVIDIA_SMI_ON_HOST`), nenhum experimento em GPU (`EXP-N2 FP16 AMP`, `EXP-N6a`, `EXP-N7 T4 real`) foi declarado executado. Em conformidade com a Seção 7 da missão, foi construído e validado sintaticamente o notebook executável **`THOTH_M2A_COLAB_T4_v0.1.ipynb`** contendo integralmente os 10 passos obrigatórios para execução direta pelo responsável no Google Colab Pro (`NVIDIA T4 sm_75`).

---

## 2. Arquitetura Implementada (Etapa A) e Estrutura do Workspace Isolado

O desenvolvimento ocorreu exclusivamente no workspace isolado `_M2A_WORKSPACE/` (Git local inicializado com commit base `64891a8` do ZIP `M1.2` verificado e commit `a6315ed` da implementação `M2-A`, tocando apenas `pyproject.toml`, `02_NEURAL_MODEL/src/thoth_neural/__init__.py` e 25 novos arquivos `M2-A`):

- **`02_NEURAL_MODEL/src/thoth_neural/`**
  - `config.py`: `ThothModelConfig` imutável e validada (`A-Nano-Subword`, `A-Nano-Byte`), impondo `tie_embeddings = True`, `bias = False` e rejeitando explicitamente `A-Small` ou variantes não autorizadas.
  - `layers.py`: `RMSNorm` (`FP32` estrito, `norm_eps = 1e-5`, pesos determinísticos `1.0`), `RotaryEmbedding` (`RoPE` `FP32` estrito, `rope_theta = 10000.0`, buffers `persistent=False`, `0` parâmetros), `CausalSelfAttention` (projeções sem viés + `run_causal_sdpa` com lista de backend único `sdpa_kernel([backend])` sem fallback silencioso), `SwiGLUFFN` (3 projeções sem viés) e `TransformerBlock` Pre-Norm.
  - `model.py`: `ThothGPTModern` com compartilhamento efetivo `self.lm_head.weight = self.tok_emb.weight`, inicialização do zero sob gerador CPU isolado (`Normal(0, 0.02)` + escala residual `1 / sqrt(12) = 0,288675` em `o_proj` e `w_down` + `RMSNorm = 1.0`), cabeça `LM Head` e `Cross-Entropy` estritamente em `FP32`, `parameter_audit()` dinâmico sobre os tensores reais do modelo e `build_adamw_param_groups()` excluindo parâmetros 1D e embeddings do `weight_decay`.
  - `tokenizer.py`: `ByteTokenizer` (`V = 260`, `0=<PAD>`, `1=<BOS>`, `2=<EOS>`, `3=<UNK>`, `4..259 = byte + 4`, UTF-8 estrito/replace) e `SyntheticSubwordTokenizer` (`V = 8192`, `0..3` especiais + `TOK_0004..TOK_8191`, zero tokenizer pré-treinado).
  - `batches.py`: `SyntheticBatchGenerator` determinístico em CPU (`uniform_non_special`, `prefix_unique_overfit` com `prefix_conflict_count == 0`, `structured_markov_stream` totalmente fixado), hashes SHA-256 canônicos sobre `int64` little-endian e `validate_next_token_alignment()` contra `raw_seq`.
  - `inference.py`: `generate_tokens()` puramente estatístico (greedy e amostragem `top_k` com semente).
  - `__init__.py`: exportação preguiçosa (*lazy*) de símbolos dependentes de `torch`, garantindo que `M1` e utilitários puros (`config`, `tokenizer`) funcionem sem PyTorch.
- **`06_TRAINING/configs/`**: `exp_n1.yaml`, `exp_n2.yaml`, `exp_n6a.yaml`, `exp_n7.yaml`.
- **`06_TRAINING/scripts/`** (empacotado também como `thoth_training`): `checkpoint_io.py`, `metrics.py`, `train.py`, `profile_t4.py`.
- **`06_TRAINING/notebooks/THOTH_M2A_COLAB_T4_v0.1.ipynb`**: notebook executável `nbformat 4.5` (21 células, 100% validado em AST Python 3).

---

## 3. Registro dos 7 Ajustes Operacionais Determinados pela Auditoria (§6)

| # | Ajuste Operacional da Auditoria | Implementação Efetiva em `0.7.0.dev4` |
| :-: | :--- | :--- |
| **1** | Fixar integralmente `structured_markov_stream` e registrar hashes dos lotes | `MarkovStreamSpec` em `batches.py` e nos YAMLs `exp_n6a.yaml`/`exp_n7.yaml`: núcleo ativo `4..259` (`core_size = 256`), tabelas `succ1 = 4 + ((s*17 + 13) % 256)` e `succ2 = 4 + ((s*31 + 29) % 256)` (com ajuste `+1` se colidir), probabilidades `0,60 / 0,25 / 0,15` (salto em `[4, V-1]`), `step_seed = (data_seed + step_idx * 1000003) & 0x7FFFFFFF`, geração coluna `0` -> posições `1..T` vetorizada por linha em `torch.Generator(device="cpu")`, e `raw_seq_sha256` verificado em 100% dos passos `FP16`/`FP32`. |
| **2** | Salvamento atômico geracional do conjunto de checkpoint | `checkpoint_io.py`: grava `model.safetensors` (deduplicando `lm_head.weight` via `tied_weights`), `checkpoint_meta.json` e `generation_manifest.json` em `staging/.tmp_<gen_id>_<pid>/` com `fsync`, publica `generations/<gen_id>/` via `os.replace`, e por último troca atomicamente `LATEST_COMMIT.json`. Testado em `test_synthetic_overfit.py` contra falha simulada no commit (preservando a geração anterior intacta) e contra adulteração de 1 byte em qualquer dos 4 arquivos. |
| **3** | Separar passos tentados, passos efetivos, *skipped steps*, tokens e tempo de parede | `StepThroughputCounters` em `metrics.py` registra separadamente `attempted_steps`, `effective_optimizer_steps`, `skipped_steps`, `max_consecutive_skipped_steps`, `effective_update_ratio`, `tokens_processed_attempted`, `tokens_processed_effective`, `wall_time_seconds`, `compute_tokens_per_sec` e `effective_tokens_per_sec`. |
| **4** | Manter fórmula `MFU_approx` declarando seu caráter aproximado (`LM Head` em `FP32`) | `compute_flops_and_mfu()` preserva `FLOPs_step_total = 6 * N_matmul_total * B_eff * T + 6 * L * H * d_head * T^2 * B_eff` e emite o campo explícito `mfu_approximation_note` destacando que `LM Head` executa em `FP32`, as operações não-matmul excluídas e o trabalho efetivo do backend (`~7x` vs `12x`). |
| **5** | Não presumir determinismo bit a bit entre plataformas/versões; usar hashes de fixtures | Todos os executores (`EXP-N1`, `EXP-N2`, `EXP-N6a`, `EXP-N7`) registram `batch_raw_seq_sha256` / cadeia de hashes das entradas para comprovar identidade das entradas sem presumir igualdade bit a bit cross-versão de PyTorch. |
| **6** | `NC-3` valida deslocamento contra `raw_seq` sem rejeitar repetições legítimas | `validate_next_token_alignment(raw_seq, input_ids, targets)` verifica `input_ids == raw_seq[:, :-1]` e `targets == raw_seq[:, 1:]`; testado em `test_causal_mask.py` aceitando sequências com repetições adjacentes `[5, 5, 5, 12, 12, 19, 20]` e rejeitando alvos não deslocados com `BatchAlignmentError`. |
| **7** | Preservar integralmente os critérios quantitativos pré-registrados | Todos os limiares pré-registrados da `v0.2-draft` foram preservados sem qualquer enfraquecimento (inclusive o guardrail `RUNTIME_INSUFFICIENT_FREE_RAM`, que disparou legitimamente no host de desenvolvimento restrito e foi reportado transparentemente sem relaxamento). |

---

## 4. Resultados Efetivamente Medidos em CPU (Etapa B)

### 4.1 Suítes Automatizadas (`pytest`) e Empacotamento sem PyTorch

| Execução | Ambiente | Resultado Real | Log Bruto |
| :--- | :--- | :--- | :--- |
| Suíte completa `M1.2` + `M2-A` (Etapa B) | Windows x86_64, `Python 3.15.1`, `torch 2.15.0+cpu`, `numpy 2.5.5`, `psutil 7.2.2`, `safetensors 0.8.0`, `pytest 9.2.0` | **`134 passed in 92.04s`** (`0` falhas, `0` erros, `0` avisos: `104` M1.2 + `30` M2-A) | `cpu_logs/M2A_PYTEST_WINDOWS_PY315.log` |
| Regressão `M1.2` sem PyTorch (checkout) | WSL2 Alpine Linux `3.20.10`, `Python 3.12.13`, **ZERO PyTorch** | **`104 passed in 20.70s`** | `cpu_logs/M2A_M1_REGRESSION_LINUX_PY312_NO_TORCH.log` |
| Wheel canônico `0.7.0.dev4` fora do checkout removido (**ZERO PyTorch**) | Linux `Python 3.12.13` (`Checkout deleted: YES`) + cross-verify Windows `Python 3.15.1` | **`103 passed, 1 skipped in 19.47s`** (`torch_installed = False`, 5 schemas carregados, `ThothGPTModern` exige `[neural]`) + `CROSS_VERIFY_SHIPPED_CANONICAL_0_7_0_DEV4_WHEEL_ON_WINDOWS_NO_TORCH_OK` | `cpu_logs/M2A_WHEEL_OUTSIDE_CHECKOUT_NO_TORCH_LOG.txt` |

### 4.2 Resultados Reais de `EXP-N1`, `EXP-N2` e Smoke CPU de `EXP-N7`

| Experimento | `A-Nano-Subword` (`13.767.552`) | `A-Nano-Byte` (`10.721.664`) |
| :--- | :--- | :--- |
| **`EXP-N1` (CPU)** | **PASSOU** — `L0 = 9,0950` vs `ln(8192) = 9,0109` (`\|diff\| = 0,0841 <= 0,50`), `emb_std = 0,02000`, `resid_std in [0,005751; 0,005787]`, `RMSNorm_dev = 0,0`, `L2_same = 0,0`, `L2_diff = 92,955`, `0 NaN/Inf`. | **PASSOU** — `L0 = 5,6676` vs `ln(260) = 5,5607` (`\|diff\| = 0,1069 <= 0,50`), `emb_std = 0,02012`, `resid_std in [0,005765; 0,005796]`, `RMSNorm_dev = 0,0`, `L2_same = 0,0`, `L2_diff = 78,732`, `0 NaN/Inf`. |
| **`EXP-N2` Parte A — Causal (CPU FP32)** | **PASSOU** — Cortes `t in {0, 1, 32, 62}`: forward `0,0` e backward `h_emb.retain_grad()` `0,0` em 100% dos cortes; `NC-1`/`NC-2`/`NC-3` validados. | **PASSOU** — Cortes `t in {0, 1, 32, 62}`: forward `0,0` e backward `h_emb.retain_grad()` `0,0` em 100% dos cortes; `NC-1`/`NC-2`/`NC-3` validados. |
| **`EXP-N2` Parte B — Overfit (CPU FP32)** | **PASSOU** — `88` passos (`<= 300`), `L0 = 9,0861` -> `final_loss = 0,03449` nats (`<= 0,10`), redução `99,62%` (`>= 95%`), acurácia `99,32%` (`1017/1024 >= 99%`), `wall = 104,80s`, `batch_sha256 = B92111EA...`. | **PASSOU** — `53` passos (`<= 300`), `L0 = 5,6502` -> `final_loss = 0,02195` nats (`<= 0,10`), redução `99,61%` (`>= 95%`), acurácia `99,71%` (`1021/1024 >= 99%`), `wall = 47,06s`, `batch_sha256 = 7F1A8F90...`. |
| **`EXP-N7` Smoke CPU (`B_eff=2, T=128`, `MATH`)** | `pipeline_executed_ok = True`, `0 OOM`, mediana `430,80 ms/step`, `594,25 compute tok/s`, `proc_rss_peak = 0,645 GiB` (`delta = 0,247 GiB`, `34` amostras). Guardrail global disparou legitimamente no host dev `7,749 GiB` (`1,182 GiB <= 1,500 GiB` reserva; reportado sem mascaramento como `ram_safety.passed = False`). | `pipeline_executed_ok = True`, `0 OOM`, mediana `336,65 ms/step`, `760,44 compute tok/s`, `proc_rss_peak = 0,609 GiB` (`delta = 0,093 GiB`, `30` amostras). Guardrail global disparou legitimamente no host dev `7,749 GiB` (`1,064 GiB <= 1,500 GiB` reserva; reportado sem mascaramento como `ram_safety.passed = False`). |

---

## 5. Instruções Claras para Execução da Etapa C no Google Colab Pro (NVIDIA T4 `sm_75`)

1. Após autorização expressa e sincronização de `M2A_EVIDENCE_PACK_v0.7.0.dev4/` para `07_EXPERIMENTS/M2A_EVIDENCE_PACK_v0.7.0.dev4/` no Google Drive do THOTH.ai, abrir `THOTH_M2A_COLAB_T4_v0.1.ipynb` no **Google Colab Pro**.
2. Selecionar `Runtime -> Change runtime type -> T4 GPU`.
3. Na Célula 1, conferir `DRIVE_PACK_DIR` apontando para a pasta do pacote no Drive; opcionalmente colar o SHA-256 oficial de `thoth_ai_m2a_v0.7.0.dev4.zip` (`2580F0E317433A7E546D25CE7755190C98E17772051182CE76917E16B94FB725`) em `EXPECTED_ZIP_SHA256` na Célula 2.
4. Executar sequencialmente as Células 1 a 10 sem pular etapas: o notebook verifica o SHA-256 do ZIP, exige `sm_75` fail-closed, roda a regressão `134` testes no ambiente Linux do Colab, executa `EXP-N1`, `EXP-N2` (`FP16 AMP`), `EXP-N6a` (`200` passos `FP16` vs `FP32`) e `EXP-N7` (`EFFICIENT_ATTENTION` vs `MATH` forçados, `100` x 2 + `300` passos), salva checkpoints sintéticos somente em `staging/` e exporta `T4_EXECUTION_SHA256_MANIFEST.json`.
5. Retornar os artefatos brutos gerados em `staging/m2a_t4_run_v0.7.0.dev4/` para consolidação e auditoria independente final de `M2-A`.

---

## 6. Dependências, Licenças e Integridade de Baselines

- **Dependências `[neural]` adicionadas:** `torch==2.15.0+cpu`, `numpy==2.5.5`, `psutil==7.2.2`, `safetensors==0.8.0` (mais transitivas registradas em `requirements-m2a-cpu-windows-py315.lock`).
- **Auditoria de licenças (`THIRD_PARTY_LICENSES_M2A.md`):** `35/35` pacotes diretos e transitivos auditados com **0 licenças copyleft (`GPL`/`AGPL`/`LGPL`)**, 100% compatíveis com `D-019`.
- **Restrições preservadas:** `M1`, `M1.1`, `M1.2`, `REV1`–`REV7.1`, `11_DOCUMENTATION/` e Adendo Formal intactos; zero `REV8`; zero `A-Small`; zero corpus real; zero pesos pré-treinados; `M2-B`, `M3`–`M6` e `releases/` mantidos bloqueados; zero sincronização no Google Drive sem autorização expressa.
