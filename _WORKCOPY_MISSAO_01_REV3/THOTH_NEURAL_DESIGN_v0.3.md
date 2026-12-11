# THOTH_NEURAL_DESIGN_v0.3 — Desenho Neural Revisado, Definição Explícita de MFU e Comparação Controlada de Tokenização

**Projeto:** THOTH.ai  
**Componente:** Pilar A — `THOTH NEURAL` (geração estatística pura; sem adaptador estruturado acoplado)  
**Versão:** 0.3 (Revisão REV3 pós-Auditoria Independente da REV2 — **não aprovada; zero código implementado; zero corpus baixado**)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV3/THOTH_NEURAL_DESIGN_v0.3.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/THOTH_NEURAL_DESIGN_v0.1.md` e `_WORKCOPY_MISSAO_01_REV2/THOTH_NEURAL_DESIGN_v0.2.md` `(FATO DA PASTA)`

> **Restrição inegociável `(FATO DA PASTA: Carta §2, D-003)`:** todos os pesos treináveis iniciam aleatoriamente sob `seed` registrada. Proibida a importação de pesos de LLMs pré-treinados.

---

## 1. Registro de Alterações (`v0.2` → `v0.3` / REV3)

| Item da Auditoria REV2 | Mudança Realizada em `v0.3` | Justificativa |
|---|---|---|
| **M1 (Ablação `EXP-N8`)** | Corrigido o desenho de comparação entre `A-Nano-Subword` e `A-Nano-Byte`: equalizado o **contexto efetivo em bytes UTF-8** (ex.: medir `bytes_per_token = r` no `train` split e parear `T_sub` com `T_byte = round(r * T_sub)`, ex.: `T_sub = 256` vs. `T_byte = 1024` para ~1.024 bytes) e o **batch efetivo em bytes/passo** via gradient accumulation; explicitamente rotulado como **comparação controlada de sistemas de tokenização** (e não ablação isolada pura de tokenizador), pois a tabela de embeddings difere em `3.045.888` parâmetros e `T` interage com atenção. | Em `v0.2`, `T=512, B=16` (subword) vs. `T=1024, B=8` (byte) misturava tokenização, janela efetiva em bytes e batch. |
| **M2 (Cronograma `EXP-N6`)** | Separado explicitamente `EXP-N6a` (teste sintético FP16 vs. FP32 no Marco `M2-A`, sem corpus real) de `EXP-N6b` (monitoramento contínuo FP16 no piloto `M3`, bloqueado até aprovação de `D-008` e `D-019`). | Eliminar contradição de cronograma entre gate de dados e linha de protocolo. |
| **M7 (Equações e símbolos)** | Todas as fórmulas e expressões matemáticas reescritas em texto UTF-8/ASCII inequívoco e spans de código (sem blocos LaTeX vulneráveis à extração do Google Drive). | Evitar truncamento de símbolos na leitura/auditoria via Drive/Docs. |
| **M8 (Definição de MFU)** | Adicionada definição explícita de `MFU_approx` para `EXP-N7` (numerador, exclusões declaradas e pico teórico de referência `65,0 TFLOPS` FP16 / `8,1 TFLOPS` FP32), mantendo métricas brutas medidas (`tokens/s`, `ms/step`, VRAM, CPU RAM) como critério primário de engenharia. | Evitar uso de "MFU medido" sem metodologia e pico de referência especificados. |

---

## 2. Escopo Realista e Etapas Condicionadas a Medição `(PROPOSTA)`

1. **Marco `M2-A` (Smoke sintético — ZERO corpus real):** implementar `A-Nano-Subword` e `A-Nano-Byte`, executar `test_param_counts()`, `EXP-N1` (init aleatório), `EXP-N2` (overfit sintético), `EXP-N6a` (FP16 vs. FP32 sintético) e `EXP-N7` (teste forçado de elegibilidade/fallback de `PyTorch SDPA` + medição real de VRAM, CPU RAM, `tokens/s` e `ms/step` na T4).
2. **Marco `M3` (Piloto curto 1M–5M tokens — BLOQUEADO até `D-008` + `D-019`):** aprovar manifesto de licenças por item e protocolo LGPD; rodar `EXP-N3`, `EXP-N4` e `EXP-N6b`; validar extrapolação de duração em uma segunda medição real.
3. **Marco `M4` (Decisão empírica de escala):** somente após os números reais de `M3`, decidir se `A-Small` (`31.990.272` parâmetros) é justificável e executar `EXP-N8` e avaliação única `EXP-N5` no split de teste congelado.

**Limites explícitos `(INFERÊNCIA)`:** um modelo de 10M–32M treinado do zero na T4 valida engenharia de pipeline, estabilidade numérica e estatística linguística local; **não** demonstra factualidade confiável, raciocínio multi-passo, extração estruturada autônoma nem desempenho comparável a LLMs comerciais.

---

## 3. Configurações Candidatas e Comparação Controlada de Tokenização

```mermaid
flowchart LR
    subgraph A["Candidata A (Baseline Recomendada): Thoth-GPT-Modern"]
        direction TB
        A0["Tokens (B, T) -> Embedding (weight tying)"] --> A1["Bloco Transformer x L"]
        subgraph AB["Bloco A (Pre-Norm)"]
            direction TB
            AN1["RMSNorm (FP32)"] --> ATT["Causal MHA/GQA + RoPE (FP32) + PyTorch SDPA (backend testado)"]
            ATT --> AR1["Residual +"]
            AR1 --> AN2["RMSNorm (FP32)"] --> FFN["SwiGLU FFN (3 projeções sem bias)"]
            FFN --> AR2["Residual +"]
        end
        A1 --> AF["RMSNorm Final (FP32) -> LM Head (tied) -> Logits FP32"]
    end

    subgraph B["Candidata B (Descartada v0.1): Thoth-SSM (Mamba)"]
        direction TB
        B0["Tokens -> Embedding"] --> B1["Selective SSM (build CUDA sm_75 frágil em Colab 2 vCPU)"] --> BF["LM Head"]
    end

    subgraph C["Candidata C (Adiada Fase 5): Thoth-Griffin-Lite"]
        direction TB
        C0["Tokens -> Embedding"] --> C1["RG-LRU + Local Attention (requer kernel fundido)"] --> CF["LM Head"]
    end
```

Todas as contagens abaixo assumem embeddings compartilhados (`W_lm = W_emb^T`) e projeções lineares sem bias. **Nenhuma contagem abaixo está ainda reproduzida em código executável `(PENDENTE DE VALIDAÇÃO via test_param_counts() em M2-A)`.**

| Parâmetro / Atributo | `A-Nano-Subword` *(Smoke M2-A / EXP-N8)* | `A-Nano-Byte` *(Par EXP-N8, Mesmo Backbone)* | `A-Small` *(Candidato M4, pós-M3)* | `B-SSM-Small` *(Descartado v0.1)* | `C-Griffin-Lite` *(Adiado Fase 5)* |
|---|---|---|---|---|---|
| **Família** | Transformer Decoder-Only (`Thoth-GPT-Modern`) | Transformer Decoder-Only (backbone idêntico) | Transformer Decoder-Only (GQA 8/4) | Mamba Selective SSM (Gu & Dao, 2023) | 6 RG-LRU + 3 Local Attn (De et al., 2024) |
| **Parâm. Totais (`N`, cálculo analítico)** | **13.767.552** *(13,77M)* | **10.721.664** *(10,72M)* | **31.990.272** *(31,99M)* | ~35.512.832 *(35,51M)* | ~38.101.504 *(38,10M)* |
| **Parâm. Não-Embedding (`N_non_emb`)** | **10.621.824** *(idêntico)* | **10.621.824** *(idêntico)* | 23.601.664 | ~27.124.224 | ~29.712.896 |
| **Parâm. Embedding (`V * d_model`)** | 3.145.728 *(22,8%)* | 99.840 *(0,9%)* | 8.388.608 *(26,2%)* | 8.388.608 *(23,6%)* | 8.388.608 *(22,0%)* |
| **Dimensões (`d / L / H / H_kv / d_ff`)** | `384 / 6 / 6 / 6 / 1024` | **`384 / 6 / 6 / 6 / 1024`** | `512 / 8 / 8 / 4 / 1408` | `512 / 16` (`E=2, d_s=16`) | `512 / 9` (6+3) / `1408` |
| **Vocabulário (`V`)** | Subword `V = 8.192` | UTF-8 Byte `V = 260` | Subword `V = 16.384` | Subword `V = 16.384` | Subword `V = 16.384` |
| **Janela de Contexto (`T`)** | `T = 512` em M2-A; em `EXP-N8`, `T_sub` pareado para mesma janela em bytes que `A-Nano-Byte` (ex.: `T_sub = 256` vs. `T_byte = 1024` se `r ~ 4,0`) | `T_byte = 1024` bytes (mesma janela efetiva em bytes de `EXP-N8`) | `T = 512` a `1024` | `T = 512` | `T = 512` |
| **Otimizador / Perda / Init** | AdamW (`beta1=0.9, beta2=0.95, wd=0.1` sem 1D/emb), CE FP32, `Normal(0, 0.02)` e projeções residuais escaladas por `1 / sqrt(2 * L)` | Idem | Idem | Idem | Idem |
| **Precisão na T4 (`sm_75`)** | **FP16 AMP + `GradScaler`** (normas, RoPE, loss e AdamW em FP32) | Idem | Idem | Exige build CUDA `sm_75` customizado | Exige estado recorrente FP32 |

### 3.1 Métrica Comum e Honesta de Comparação (`M1` e `M7`)
- **Métrica comum de compressão (única comparável entre vocabulários distintos):**
  `BPB = (loss_nats / ln(2)) * (N_tokens / N_bytes_utf8)`
- **Honestidade do desenho de `EXP-N8` (`M1`):** mesmo equalizando o backbone não-embedding (`10.621.824`), o contexto efetivo em bytes UTF-8 (`T_sub * r == T_byte`), o batch efetivo em bytes/passo e o orçamento de compute (FLOPs/tempo), a diferença de `3.045.888` parâmetros na tabela de embeddings e o comprimento interno de atenção (`T_sub` vs. `T_byte`) são intrínsecos ao sistema de tokenização. Por isso, `EXP-N8` é classificado explicitamente como **comparação controlada de sistemas de tokenização**, e não como ablação puramente isolada de tokenizador.

---

## 4. Restrições Reais da T4 (`sm_75`), Hipóteses de VRAM e Definição de MFU (`M8`)

### 4.1 Fatos de Hardware e Framework `(FONTE EXTERNA)`
1. **NVIDIA Tesla T4 (`Compute Capability 7.5`, Turing):** 16 GB GDDR6 (14,56 GB reportados em sessão Colab `(FATO DA PASTA)`), **65,0 TFLOPS** FP16 *mixed precision* e **8,1 TFLOPS** FP32 ([nvidia.com/en-us/data-center/tesla-t4](https://www.nvidia.com/en-us/data-center/tesla-t4/)).
2. **`bfloat16` indisponível na família `7.x`:** [CUDA Programming Guide — Compute Capabilities](https://docs.nvidia.com/cuda/cuda-programming-guide/05-appendices/compute-capabilities.html).
3. **FlashAttention-2:** [Dao-AILab/flash-attention](https://github.com/Dao-AILab/flash-attention) declara suporte a Ampere/Ada/Hopper (Turing usa projeto separado).
4. **PyTorch `SDPA` não presumido:** [docs.pytorch.org — `scaled_dot_product_attention`](https://docs.pytorch.org/docs/stable/generated/torch.nn.functional.scaled_dot_product_attention.html) alerta sobre fallback silencioso para o backend `MATH`. `EXP-N7` exige teste forçado de elegibilidade na T4 real.

### 4.2 Hipóteses Analíticas de VRAM (NÃO Medições) `(INFERÊNCIA)` `(PENDENTE DE VALIDAÇÃO)`
O overhead de `~1,20 GB` abaixo é **hipótese exploratória**, não constante da T4. **Nenhuma projeção de horas ou MFU é adotada como prazo antes de `EXP-N7`**. A referência `20 * N` de Hoffmann et al. (2022, calibrada entre ~70M e >16B parâmetros com 5B–500B tokens) é tratada apenas como ordem de grandeza informal, nunca como meta fixa para 13,8M/32M.

| Configuração | Memória Estática Analítica (`18 * N`) | Ativações + Logits Analíticos *(hipótese sem fallback MATH)* | Overhead *(hipótese)* | Hipótese VRAM Total `(INFERÊNCIA)` | Status |
|---|---|---|---|---|---|
| `A-Nano-Subword` (`13,77M, V=8k, T=512, B=16`) | ~236 MB | ~1.161 MB | ~1.229 MB | ~2,6 GB | `(PENDENTE DE VALIDAÇÃO em EXP-N7)` |
| `A-Nano-Byte` (`10,72M, V=260, T=1024, B=8`) | ~184 MB | ~665 MB | ~1.229 MB | ~2,1 GB | `(PENDENTE DE VALIDAÇÃO em EXP-N7)` |
| `A-Small` (`31,99M, V=16k, T=512, B=16`, sem ckpt) | ~549 MB | ~2.194 MB | ~1.229 MB | ~3,9 GB | `(PENDENTE DE VALIDAÇÃO em M4)` |
| `A-Small` (`31,99M, V=16k, T=1024, B=8`, com ckpt) | ~549 MB | ~1.234 MB | ~1.229 MB | ~3,0 GB | `(PENDENTE DE VALIDAÇÃO em M4)` |

### 4.3 Definição Explícita de Métricas e `MFU_approx` no `EXP-N7` (`M8`) `(PROPOSTA)`
- **Métricas primárias obrigatórias (base de toda decisão de engenharia):** `tokens/s`, `bytes/s`, `ms/step`, `max_memory_allocated_gb`, `max_memory_reserved_gb`, `peak_cpu_ram_gb`, `sdpa_backend_active`.
- **Métrica diagnóstica secundária `MFU_approx` (somente reportada com fórmula completa e exclusões declaradas):**
  - `FLOPs_step_6ND = 6 * N_non_emb * B_eff * T` *(reportando também a variante `6 * N_total * B_eff * T` e, quando disponível, contagem via `torch.profiler` para contraste).*
  - **Operações explicitamente excluídas do numerador `6ND` simplificado:** termo quadrático da atenção (`12 * L * H * d_head * T^2 * B_eff`), `RMSNorm`, rotações `RoPE`, `softmax`, cópias de memória e atualização do otimizador `AdamW`. *(Para modelos pequenos ou `T = 1024`, reportar separadamente o termo de atenção `FLOPs_attn_step = 12 * L * H * d_head * T^2 * B_eff` e a soma `FLOPs_step_with_attn = FLOPs_step_6ND + FLOPs_attn_step`.)*
  - **Pico teórico de referência (`Peak_TFLOPS_ref`):** `65,0 TFLOPS` para execução em **FP16 AMP Tensor Cores** na Tesla T4; `8,1 TFLOPS` caso executado em **FP32 puro** (nunca misturar o pico FP16 com corrida FP32!).
  - **Fórmula:** `MFU_approx = (FLOPs_step / step_time_seconds) / (Peak_TFLOPS_ref * 1e12)`.

---

## 5. Bloqueio Jurídico de Dados, Licenças e LGPD (ZERO DOWNLOAD ANTES DE `D-008` + `D-019`)

> **BLOQUEIO INEGOCIÁVEL:** nenhum dataset pode ser baixado ou processado até aprovação formal de `D-008` e `D-019`, auditoria de licença **por item/documento** e aprovação de manifesto de corpus. **Este documento não constitui aconselhamento jurídico.**

| Candidato | Situação Jurídica e Restrições Verificadas `(FONTE EXTERNA)` | Status Atual `(PROPOSTA)` |
|---|---|---|
| **Atos Oficiais e Legislação Federal BR** | [Lei nº 9.610/1998, Art. 8º, IV](https://planalto.gov.br/ccivil_03/leis/l9610.htm) exclui leis, decretos, regulamentos, decisões judiciais e atos oficiais da proteção autoral, mas **não** elimina deveres da LGPD (Lei nº 13.709/2018), privacidade nem segurança. Regex de PII é apenas uma camada técnica auxiliar e não substitui base legal, minimização, retenção e revisão humana. | **BLOQUEADO** até `D-008` + protocolo LGPD (restringir a normas gerais sem PII). |
| **SciELO Brasil** | Não é homogêneo; exige verificação da licença efetiva (`CC BY 4.0`) **por artigo** tanto nos metadados quanto no texto completo. | **BLOQUEADO** até `D-008` + `D-019` + auditoria por artigo. |
| **Wikipédia PT (`ptwiki`)** | `CC BY-SA 4.0` (+ GFDL). Consequências de *ShareAlike* sobre pesos treinados não devem ser presumidas aqui. | **EM QUARENTENA JURÍDICA** até `D-019` e revisão jurídica. |
| **Corpus Carolina (USP)** | [sites.usp.br/corpuscarolina/corpus/](https://sites.usp.br/corpuscarolina/corpus/): cabeçalho **`CC BY-NC-SA 4.0`** e licenças individuais variadas por documento, de observância obrigatória. | **BLOQUEADO** até verificação por documento compatível com `D-019`. |
| **FineWeb-2 (`por_Latn`)** | [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/) (§§2.2 e 2.4) cobre apenas direitos de base de dados, **não** direitos autorais individuais dos textos; sujeito aos termos do Common Crawl ([HuggingFaceFW/fineweb-2](https://huggingface.co/datasets/HuggingFaceFW/fineweb-2)). | **BLOQUEADO / DESCARTADO PARA v0.1.** |
| **brWaC (UFRGS)** | Web crawl acadêmico (~2018) sem garantia uniforme de licença individual dos textos. | **BLOQUEADO / DESCARTADO PARA v0.1.** |

---

## 6. Referências Verificadas `(FONTE EXTERNA)`

1. NVIDIA Tesla T4: [https://www.nvidia.com/en-us/data-center/tesla-t4/](https://www.nvidia.com/en-us/data-center/tesla-t4/)
2. NVIDIA CUDA Compute Capabilities: [https://docs.nvidia.com/cuda/cuda-programming-guide/05-appendices/compute-capabilities.html](https://docs.nvidia.com/cuda/cuda-programming-guide/05-appendices/compute-capabilities.html)
3. PyTorch SDPA: [https://docs.pytorch.org/docs/stable/generated/torch.nn.functional.scaled_dot_product_attention.html](https://docs.pytorch.org/docs/stable/generated/torch.nn.functional.scaled_dot_product_attention.html)
4. Dao-AILab FlashAttention: [https://github.com/Dao-AILab/flash-attention](https://github.com/Dao-AILab/flash-attention)
5. Hoffmann et al. (2022): [NeurIPS Proceedings](https://proceedings.neurips.cc/paper_files/paper/2022/hash/c1e2faff6f588870935f114ebe04a3e5-Abstract.html)
6. Vaswani et al. (2017) `arXiv:1706.03762`; Zhang & Sennrich (2019) `arXiv:1910.07467`; Shazeer (2020) `arXiv:2002.05202`; Su et al. (2021) `arXiv:2104.09864`; Ainslie et al. (2023) `arXiv:2305.13245`; Sennrich et al. (2016) `DOI:10.18653/v1/P16-1162`; Kudo & Richardson (2018) `DOI:10.18653/v1/D18-2012`; Xue et al. (2022) `DOI:10.1162/tacl_a_00461`; Lee et al. (2022) `DOI:10.18653/v1/2022.acl-long.577`; Micikevicius et al. (2018) `arXiv:1710.03740`; Loshchilov & Hutter (2019) `arXiv:1711.05101`; Gu & Dao (2023) `arXiv:2312.00752`; De et al. (2024) `arXiv:2402.19427`.
7. ODC-By 1.0: [https://opendatacommons.org/licenses/by/1-0/](https://opendatacommons.org/licenses/by/1-0/); FineWeb2: [https://huggingface.co/datasets/HuggingFaceFW/fineweb-2](https://huggingface.co/datasets/HuggingFaceFW/fineweb-2); Carolina USP: [https://sites.usp.br/corpuscarolina/corpus/](https://sites.usp.br/corpuscarolina/corpus/); Lei nº 9.610/1998 Art. 8º IV: [https://planalto.gov.br/ccivil_03/leis/l9610.htm](https://planalto.gov.br/ccivil_03/leis/l9610.htm).
