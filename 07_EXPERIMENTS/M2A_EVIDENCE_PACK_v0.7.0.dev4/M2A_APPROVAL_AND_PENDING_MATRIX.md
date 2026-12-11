# THOTH.ai — Matriz de Aprovação, Evidências e Pendências (`M2-A` / `0.7.0.dev4`)

**Documento:** `M2A_APPROVAL_AND_PENDING_MATRIX.md`  
**Pacote:** `07_EXPERIMENTS/M2A_EVIDENCE_PACK_v0.7.0.dev4/`  
**Data:** 08/12/2026  
**Versão técnica:** `0.7.0.dev4` | **Versão contratual:** `0.7.0-draft` (exceção provisória expressamente autorizada)  

> **CLASSIFICAÇÃO OFICIAL DESTA ENTREGA:** **CANDIDATO CPU VALIDADO (`Etapas A, B e D-CPU concluídas`).**  
> **O aceite técnico final de `M2-A` permanece PENDENTE da execução real da Etapa C em Google Colab Pro com GPU NVIDIA T4 (`sm_75`), pois o host local não possui GPU NVIDIA.** Nenhum resultado em GPU foi simulado ou inventado. A decisão de viabilidade de `M3` permanece completamente separada (`B05`) e **BLOQUEADA**.

---

## 1. Matriz Consolidada por Requisito, Camada e Estado Real

| ID / Protocolo | Escopo | Camada | Estado Atual | Evidência Real / Motivo da Pendência |
| :--- | :--- | :--- | :--- | :--- |
| **Etapa A (`B01`)** | `ThothGPTModern` (`A-Nano-Subword` e `A-Nano-Byte`), `RMSNorm` FP32, `RoPE` FP32, `CausalSelfAttention` SDPA, `SwiGLU`, `tie_embeddings=True`, init do zero | `CPU_AUTOMATED` | **APROVADO (CPU)** | `test_param_counts.py` (5/5), `test_init_audit.py` (4/4), `M2A_PARAM_COUNT_REPORT.md`. |
| **`EXP-N1` (CPU)** | Contagem paramétrica real (`13.767.552` / `10.721.664`), `L0` vs `ln(V)`, `RMSNorm == 1.0`, `std`, distância L2 entre seeds, zero pesos externos (`INV-01`) | `CPU_AUTOMATED` | **APROVADO (CPU)** | Subword `L0 = 9,0950` (`lnV = 9,0109`, `L2 = 92,95`); Byte `L0 = 5,6676` (`lnV = 5,5607`, `L2 = 78,73`); `0 NaN/Inf`. |
| **`EXP-N1` (GPU T4)** | Repetição de `EXP-N1` em GPU NVIDIA T4 `sm_75` | `GPU_T4_REAL` | **PENDENTE (Etapa C Colab Pro)** | Pronto na Célula 6 de `THOTH_M2A_COLAB_T4_v0.1.ipynb`. |
| **`EXP-N2` Parte A — Causal (`B03`)** | Forward `FP32` (`max_abs_diff == 0.0`), Backward via `h_emb.retain_grad()` (`== 0.0`, sem `W_emb.grad`), controles negativos `NC-1`, `NC-2` e `NC-3` (alinhamento contra `raw_seq` permitindo repetições legítimas) | `CPU_AUTOMATED` | **APROVADO (CPU)** | 100% dos cortes `t in {0, 1, 32, 62}` com `0.0` em ambas as variantes; `NC-1`/`NC-2`/`NC-3` verdes em `test_causal_mask.py`. |
| **`EXP-N2` Parte B — Overfit (CPU FP32)** | Micro-lote `prefix_unique_overfit` (`B=4, T=256`, `prefix_conflict_count == 0`, `max_steps <= 300`, `final_loss <= 0.10`, redução `>= 95%`, `acc >= 99.0%`) | `CPU_AUTOMATED` | **APROVADO (CPU)** | Subword: `88` passos, `loss = 0,03449`, redução `99,62%`, `acc = 99,32%` (`1017/1024`). Byte: `53` passos, `loss = 0,02195`, redução `99,61%`, `acc = 99,71%` (`1021/1024`). |
| **`EXP-N2` Parte B — Overfit (GPU T4 FP16 AMP)** | Mesmo protocolo sob `FP16 AMP + GradScaler` na GPU NVIDIA T4 `sm_75` | `GPU_T4_REAL` | **PENDENTE (Etapa C Colab Pro)** | Pronto na Célula 7 de `THOTH_M2A_COLAB_T4_v0.1.ipynb`. |
| **`EXP-N6a` (200 passos `FP16 AMP` vs `FP32`)** | Estabilidade numérica de 200 passos sobre `structured_markov_stream` idêntico (`batch_sha256` 100% conferido), `effective_steps >= 180`, sem piso de `grad_scale` | `GPU_T4_REAL` | **PENDENTE (Etapa C Colab Pro)** | Código bloqueia emulação em CPU (`test_exp_n6a_refuses_cpu_emulation_without_real_cuda` verde). Pronto na Célula 8 de `THOTH_M2A_COLAB_T4_v0.1.ipynb`. |
| **`EXP-N7` — Fórmulas, SDPA CPU e Smoke CPU** | Guardrail `RUNTIME_INSUFFICIENT_FREE_RAM`, 2 desigualdades RAM, `FLOPs_step_total`, `MFU_approx` (com nota FP32 LM Head), contadores separados (`Adjustment #3`), `SDPA` sem fallback silencioso e smoke CPU (`B_eff=2, T=128`) | `CPU_AUTOMATED` | **PIPELINE VALIDADO (CPU) / RAM GLOBAL RESTRITA NO HOST DEV** | Testes unitários de fórmulas e SDPA 100% verdes (`test_sdpa.py`, `test_ram_and_mfu_formula.py`). No host dev Windows (`7,749 GiB`), a RAM global pré-existente (`82%` ocupada pelo SO) disparou legitimamente `RUNTIME_INSUFFICIENT_FREE_RAM`; o modo diagnóstico executou `10` passos com `0 OOM` e `proc_rss_peak = 0,645 GiB` (Subword) / `0,609 GiB` (Byte), mantendo `ram_safety.passed = False` sem mascaramento. |
| **`EXP-N7` — Profiling Real T4 (`sm_75`)** | Teste forçado `EFFICIENT_ATTENTION` vs `MATH`, `warmup = 20`, `100` (2x) + `300` passos, VRAM alocada/reservada, RAM global `12,7 GiB` Colab, `tokens/s`, `ms/step` e `MFU_approx` | `GPU_T4_REAL` | **PENDENTE (Etapa C Colab Pro)** | Pronto na Célula 9 de `THOTH_M2A_COLAB_T4_v0.1.ipynb`. |
| **Tokenizadores, Lotes e Checkpoints Atômicos** | `ByteTokenizer` (`V=260` UTF-8), `SyntheticSubwordTokenizer` (`V=8192`), `structured_markov_stream` fixado (`Adjustment #1`), `safetensors` atômico geracional + recuperação pós-falha + detecção de 1 byte (`Adjustment #2`) | `CPU_AUTOMATED` | **APROVADO (CPU)** | `test_tokenizer_and_batches.py` (4/4) e `test_synthetic_overfit.py` (2/2) verdes. |
| **Regressão `M1.2` e Wheel sem PyTorch** | `104/104` testes `M1.2` intactos em Windows e Linux + wheel canônico `0.7.0.dev4` fora do checkout removido **sem PyTorch instalado** | `CPU_AUTOMATED` | **APROVADO (Linux + Windows)** | Windows `134 passed in 92.04s`; Linux Py3.12 sem PyTorch `104 passed in 20.70s`; wheel fora do checkout sem PyTorch `103 passed, 1 skipped in 19.47s` + cross-verify Windows OK. |
| **Licenças, Governança e Baselines** | Auditoria de `35` pacotes diretos/transitivos (`0` copyleft), `0.7.0-draft` preservado, zero alterações em `M1`/`M1.1`/`M1.2`/`REV7.1`, `M2-B`/`M3`–`M6` bloqueados | `DOCUMENTARY_ONLY` | **APROVADO** | `THIRD_PARTY_LICENSES_M2A.md` e `M2A_SHA256_MANIFEST.md` verificados. |

---

## 2. Pendências Exatas para Fechamento Final de `M2-A` (Etapa C)

1. Sincronização (somente após autorização expressa do responsável) de `07_EXPERIMENTS/M2A_EVIDENCE_PACK_v0.7.0.dev4/` para o Google Drive.
2. Execução integral de `THOTH_M2A_COLAB_T4_v0.1.ipynb` pelo responsável em **Google Colab Pro com GPU NVIDIA T4 (`sm_75`)**, produzindo os artefatos brutos de `EXP-N1` (T4), `EXP-N2` (`FP16 AMP`), `EXP-N6a` (`200` passos `FP16` vs `FP32`), `EXP-N7` (profiling real `SDPA`, RAM, VRAM e `MFU_approx`) e `T4_EXECUTION_SHA256_MANIFEST.json`.
3. Auditoria independente do conjunto consolidado (evidências CPU + evidências reais T4) para concessão do aceite técnico final de `M2-A`.
4. **Portão separado (`B05`):** somente após aceite final de `M2-A` será avaliada em deliberação própria a viabilidade técnica/econômica e jurídica (`D-008 + D-019 + D-020`) de `M3`.
