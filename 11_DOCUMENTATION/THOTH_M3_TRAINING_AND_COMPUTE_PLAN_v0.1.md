# THOTH_M3_TRAINING_AND_COMPUTE_PLAN_v0.1 — Pipeline de Dados, Plano de Treinamento Piloto (`1M`–`5M` Tokens), Orçamento T4 e Checkpoints

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`)  
**Marco:** `M3` (Preparação Documental — Missão 06)  
**Hardware alvo:** Google Colab Pro — NVIDIA Tesla T4 (`sm_75`, `14,56 GiB` VRAM utilizáveis, `~12,67 GiB` host RAM, `2` vCPUs — perfil real medido em `DEV6`).  
**Status:** **PLANEJAMENTO — ZERO CRÉDITOS GPU CONSUMIDOS — ZERO TREINAMENTO INICIADO.**

---

## 1. Diagnóstico e Eliminação do Gargalo de Alimentação de Dados Observado na T4 (`DEV6`)

No encerramento de `M2-A` (`DEV6`, `THOTH_M2A_TECHNICAL_CLOSURE_RECORD_v1.0.md` §6.2), a execução real na Tesla T4 (`2` vCPUs) registrou:
- `A-Nano-Subword` (`B_eff=32, T=512`, `EFFICIENT_ATTENTION`): `p50 ≈ 1.634–1.661 ms/step`, `9.863 tok/s`, `MFU_approx = 1,360%`, VRAM `1,26–1,32 GiB`, RAM pico `2,50 GiB`.
- `A-Nano-Byte` (`B_eff=32, T=512`, `EFFICIENT_ATTENTION`): `p50 ≈ 1.605–1.613 ms/step`, `10.206 tok/s`, `MFU_approx = 1,121%`, VRAM `0,74–0,81 GiB`, RAM pico `2,50 GiB`.

**Causa raiz identificada:** geração sintética sequencial em Python puro nas `2` vCPUs do Colab antes de cada passo, deixando a GPU ociosa durante a maior parte do intervalo de `~1,6 s`.

### 1.1 Arquitetura do Pipeline de Dados Otimizado para M3

1. **Pré-tokenização 100% offline em CPU local (zero tokenização durante o loop GPU):**
   - Cada split (`train`, `val`, `test`) é convertido uma única vez em um arquivo binário contíguo `uint16` (`train_subword.bin`, `val_subword.bin`, `train_byte.bin`, `val_byte.bin`) acompanhado de índice de offsets de documento (`*.idx.npy`) e hash SHA-256.
   - Tamanho em disco para `5M` tokens `uint16`: apenas **`~10 MB`** (`train` + `val`), cabendo integralmente em cache de página do SO ou em `numpy.memmap` sem sobrecarregar RAM.
2. **Leitura `mmap` + `DataLoader` enxuto calibrado para `2` vCPUs:**
   - Acesso direto O(1) por índice de janela sobre `numpy.memmap(mode="r")`.
   - `pin_memory=True`, transferência `non_blocking=True` para GPU, e `num_workers in {0, 1, 2}` benchmarkado em `M3-F3` (em ambientes de `2` vCPUs com `memmap` de `10 MB`, `num_workers=0` ou `1` evita duplicação de RAM por fork e contenção de CPU).
3. **Telemetria de decomposição de tempo por passo:**
   - Medição explícita e separada de `t_data_ms`, `t_h2d_ms`, `t_fwd_bwd_ms`, `t_opt_ms` e `t_step_total_ms` usando eventos CUDA (`torch.cuda.Event`), permitindo comprovar objetivamente a remoção do gargalo de alimentação em `M3-ABL-IO`.
4. **Preservação obrigatória do guardrail ativo de RAM (`F-09`):**
   - As duas desigualdades conservadoras de `DEV6` (`reserve = max(1.5, 0.15 * RAM_total)`, `RAM_delta_peak <= RAM_available_start - reserve` e `RAM_used_peak <= min(0.80 * RAM_total, RAM_total - reserve)`) com amostragem a cada `250 ms` + parada cooperativa permanecem **ativamente ligadas** durante todo o treinamento M3.

---

## 2. Desenho do Treinamento Piloto (`1M` a `5M` Tokens)

### 2.1 Configuração Base de Treinamento (`EXP-N3` e `EXP-N6b`)

| Hiperparâmetro | `A-Nano-Subword` (`V = 8.192`) | `A-Nano-Byte` (`V = 260`) |
|---|---|---|
| **Inicialização** | Aleatória pura sob seed fixa (`seed=42`, `Normal(0, 0.02)` + `1/sqrt(2L)`), **0 pesos externos** | Idem |
| **Precisão & Atenção** | FP16 AMP + `GradScaler` dinâmico; `sdpa_kernel(EFFICIENT_ATTENTION)` forçado (zero fallback silencioso) | Idem |
| **Contexto (`T`)** | `512` tokens | `512` bytes (piloto base) + ensaio pareado `T_byte` de contexto |
| **Batch efetivo (`B_eff`)** | `32` sequências (`16.384` tokens/passo) — ou micro-batch `16 × grad_accum 2` se necessário | Idem |
| **Passos para `1M` / `5M` tokens** | `~62` passos (`1M` tokens) / `~306` passos (`5M` tokens) por época (com `1` a `3` épocas monitoradas contra overfitting em `val`) | Idem em tokens; ou ajustado em `bytes` no ensaio pareado |
| **Otimizador** | `AdamW(lr=3e-4, betas=(0.9, 0.95), eps=1e-8, weight_decay=0.1)` excluindo `RMSNorm` e embeddings; *gradient clipping* `1.0` | Idem |
| **Schedule de LR** | Warm-up linear de `5%` dos passos + decaimento cosseno até `10%` de `lr_max` (`3e-5`) | Idem |
| **Avaliação periódica** | A cada `25` ou `50` passos sobre `val` split fixo (registra `val_loss`, `val_bpb`, `train_bpb`, gap `val - train`) | Idem |

### 2.2 Escalonamento Seguro em 2 Degraus

1. **Degrau 1 — Micro-piloto `1M` tokens (`~62` passos):** valida pipeline de dados real, curva de perda vs. unigrama, ausência de `NaN`/`Inf`, `EXP-N4` (retomada atômica no Drive) e eficiência real de alimentação na T4.
2. **Degrau 2 — Piloto completo `5M` tokens (`~306` passos × épocas controladas, interrompendo por *early stopping* se `val_bpb` degradar por 3 avaliações consecutivas):** somente executado após aprovação do Degrau 1.

---

## 3. Orçamento Realista de Recursos (RAM, VRAM, Armazenamento e Créditos Colab Pro)

*Aviso epistêmico: tempos de parede abaixo são **estimativas de orçamento máximo conservador** ancoradas nas medições reais de `DEV6` (`~1,6 s/step` no pior caso sem otimização de I/O até `~0,08–0,25 s/step` esperado após `mmap` — valor real a medir em `M3-F3`, nunca assumido como fato prévio).*

| Recurso | Estimativa Conservadora M3 (`A-Nano-Subword` / `A-Nano-Byte`) | Teto Disponível Verificado (`DEV6`) | Margem de Segurança |
|---|---|---|---|
| **VRAM GPU (Tesla T4)** | `1,3`–`2,2 GiB` (`B_eff=32, T=512`, `EFFICIENT_ATTENTION`; até `~3,5 GiB` se `T_byte=1024`) | `14,56 GiB` utilizáveis | `> 11 GiB` livres (`> 75%` de folga) |
| **RAM do Host (Colab)** | `2,5`–`4,0 GiB` (shards `uint16` `~10 MB` em `mmap`, guardrail `F-09` ativo) | `12,67 GiB` totais (`~10,16 GiB` livres, `reserve = 1,90 GiB`) | `> 6 GiB` de folga abaixo do teto `F-09` |
| **Armazenamento (Local + Drive)** | Corpus bruto + limpo + shards `uint16`: `< 150 MB`. Checkpoints `safetensors` (`~55 MB` subword / `~43 MB` byte + estado otimizador `~110 MB`): `~1,0`–`1,5 GB` para toda a campanha M3 | `5.120 GB` Drive (`~2 GB` em uso) | `> 99,9%` livre |
| **Tempo GPU T4 & Créditos Colab Pro** | Pior caso (sem ganho de I/O): `~306 steps × 1,65 s ≈ 8,5 min` por rodada de `5M` tokens. Com `mmap` esperado: `~1–3 min` por rodada. Campanha completa M3 (`EXP-N3` + `EXP-N4` + `EXP-N6b` + ablações + 2 variantes): **`1,5` a `3,0` horas totais de T4** (`~3` a `6` unidades de computação Colab Pro T4, teto duro de parada em **`10` unidades de computação**). | Sessão Colab Pro T4 | Teto duro explícito de créditos antes de iniciar |

---

## 4. Estratégia de Checkpoints, Retomada e Integridade (`D-021` / `EXP-N4`)

1. **Formato atômico preservado de `DEV6`:** gravação em diretório temporário local (`model.safetensors`, `optimizer_and_scaler.pt`, `rng_and_cursor_state.json`, `checkpoint_meta.json`, `generation_manifest.json` com hashes SHA-256), `fsync` + `os.replace` atômico de `LATEST_COMMIT.json`.
2. **Sincronização verificada com staging privado no Drive:** gravação exclusiva em `10_CHECKPOINTS_RELEASES/staging/m3_pilot_<run_id>/` respeitando a dupla confirmação de escrita do notebook e conferência SHA-256 pós-cópia (proibida promoção para `releases/`).
3. **Protocolo obrigatório de retomada (`EXP-N4`):**
   - Rodada A: `100` passos contínuos (`0..99`).
   - Rodada B: `50` passos (`0..49`), checkpoint atômico local + cópia Drive + verificação SHA-256 + encerramento limpo do processo + recarregamento integral do estado (pesos, AdamW, `GradScaler`, LR scheduler, RNG Python/NumPy/PyTorch/CUDA, cursor determinístico do dataset) + passos `50..99`.
   - Critério: SHA-256 local == Drive, zero salto anômalo em `loss`, `lr` ou `grad_scale`, e trajetória consistente dentro da tolerância numérica CUDA FP16 documentada.
4. **Política de retenção:** manter `best_val_bpb`, `latest` e marcos de auditoria (`step=0`, `step=mid`, `step=final`), evitando acúmulo descontrolado no Drive.
