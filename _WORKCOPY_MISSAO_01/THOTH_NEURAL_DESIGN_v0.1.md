# THOTH_NEURAL_DESIGN_v0.1 — Arquitetura, Orçamento de Memória T4 e Pipeline do THOTH NEURAL

**Projeto:** THOTH.ai  
**Componente:** Pilar A — `THOTH NEURAL`  
**Versão:** 0.1 (Proposta de engenharia — pendente de revisão e aprovação)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01/THOTH_NEURAL_DESIGN_v0.1.md`  
**Destino sugerido pós-aprovação:** `02_NEURAL_MODEL/docs/THOTH_NEURAL_DESIGN_v0.1.md` `(PROPOSTA)`

> **Restrição inegociável `(FATO DA PASTA: Carta §2, D-003)`:** todos os pesos treináveis do `THOTH NEURAL` serão inicializados aleatoriamente sob `seed` controlada pelo projeto. **É terminantemente proibido inicializar o modelo com pesos de LLMs pré-treinados externos.**

---

## 1. Objetivo, Escopo Realista e Limites na GPU Tesla T4

O primeiro modelo `THOTH NEURAL v0.1` tem como objetivo único construir uma **prova rigorosa, reproduzível e auditável de pipeline de aprendizagem própria** em língua portuguesa brasileira (PT-BR) sobre a infraestrutura reportada (Google Colab Pro com NVIDIA Tesla T4 de 14,56 GB VRAM, 12,67 GB RAM e 2 vCPU) `(FATO DA PASTA: Carta §4.1, §6; Spec §3, §9)` `(PROPOSTA)`.

### 1.1 O que o Experimento v0.1 PODE e NÃO PODE Demonstrar `(INFERÊNCIA)`

| O que o Protótipo v0.1 (14M–32M na T4) PODE Demonstrar | O que o Protótipo v0.1 NÃO PODE Demonstrar (e NÃO deve alegar) |
|---|---|
| Inicialização própria verificável sem dependência de checkpoints externos. | Competência comparável a LLMs comerciais de bilhões/trilhões de parâmetros. |
| Redução estável de entropia cruzada (loss), perplexidade (PPL) e bits-por-byte (BPB) em split de validação/teste PT-BR não visto. | Factualidade confiável, verdade enciclopédica ou memória de longo prazo sem alucinação. |
| Aprendizado de padrões morfossintáticos, coligações e fluência local em português brasileiro. | Raciocínio lógico multi-passo, planejamento autônomo ou resolução geral de problemas. |
| Integridade ponta-a-ponta do pipeline (dados licenciados → deduplicação → tokenização própria → treino FP16 → checkpoint restaurável no Drive). | Extração estruturada confiável de afirmações/JSON em zero-shot sem adaptador ou supervisão dedicada. |
| Integração controlada via contratos versionados onde propostas neurais entram em quarentena (`NAO_VERIFICADA`) no `THOTH COGNITIVE`. | "Inteligência comprovada", "raciocínio geral", "aprendizagem autônoma" ou "descoberta científica". |

---

## 2. Comparação de Arquiteturas Candidatas

Em conformidade com a diretriz de comparar pelo menos duas arquiteturas incluindo uma baseline Transformer *decoder-only*, comparam-se **três alternativas**: **(A) `Thoth-GPT-Modern` (Transformer Decoder-Only moderno — recomendada como baseline primária)**, **(B) `Thoth-SSM` (Mamba / Espaço de Estados Seletivo)** e **(C) `Thoth-Griffin-Lite` (Híbrido Recorrência Linear com Gates + Atenção Local)** `(PROPOSTA)`.

### 2.1 Diagramas Estruturais Comparados `(PROPOSTA)`

```mermaid
flowchart LR
    subgraph A["Candidata A (Recomendada): Thoth-GPT-Modern"]
        direction TB
        A0["Tokens (B, T) -> Embedding (tied)"] --> A1["Bloco Transformer x L"]
        subgraph AB["Bloco A (Pre-Norm)"]
            direction TB
            AN1["RMSNorm"] --> ATT["Causal GQA/MHA + RoPE (PyTorch SDPA CUTLASS FP16)"]
            ATT --> AR1["Residual +"]
            AR1 --> AN2["RMSNorm"] --> FFN["SwiGLU FFN (3 projeções)"]
            FFN --> AR2["Residual +"]
        end
        A1 --> AF["RMSNorm Final -> LM Head (tied) -> Logits (B, T, V)"]
    end

    subgraph B["Candidata B: Thoth-SSM (Mamba)"]
        direction TB
        B0["Tokens (B, T) -> Embedding (tied)"] --> B1["Bloco Mamba x L"]
        subgraph BB["Bloco B"]
            direction TB
            BN1["RMSNorm"] --> BP["Linear In (2x d_inner)"]
            BP --> BC["Conv1D Causal (k=4) + SiLU"]
            BC --> BS["Selective Scan SSM (dt, B, C input-dep.)"]
            BP --> BG["Gate SiLU"]
            BS --> BM["Multiplicação Gated -> Linear Out"]
            BG --> BM
            BM --> BR["Residual +"]
        end
        B1 --> BF["RMSNorm Final -> LM Head (tied)"]
    end

    subgraph C["Candidata C: Thoth-Griffin-Lite (Híbrido)"]
        direction TB
        C0["Tokens (B, T) -> Embedding (tied)"] --> C1["Ciclo 2:1 x 3 (6 RG-LRU + 3 Local Attn)"]
        subgraph CB["Bloco Recorrente RG-LRU"]
            direction TB
            CN1["RMSNorm"] --> CG["RG-LRU + Conv1D (O(T))"] --> CR1["Residual +"] --> CN2["RMSNorm"] --> CF["SwiGLU FFN"] --> CR2["Residual +"]
        end
        C1 --> CF2["RMSNorm Final -> LM Head (tied)"]
    end
```

### 2.2 Especificações Técnicas Comparativas (Escala Pequena para T4)

Todos os cálculos de contagem exata de parâmetros abaixo foram verificados por script analítico considerando *weight tying* entre matriz de embedding de entrada e cabeça de projeção de saída ($W_{\text{lm}} = W_{\text{emb}}^\top$) e camadas lineares sem bias (padrão LLaMA/PaLM) `(INFERÊNCIA)` `(FONTE EXTERNA)`.

| Parâmetro / Atributo | **A-Nano** *(Smoke / Debug)* `(PROPOSTA)` | **A-Small** *(Alvo v0.1)* `(PROPOSTA)` | **A-Byte** *(Ablação Byte)* `(PROPOSTA)` | **B-SSM-Small** *(Mamba)* `(PROPOSTA)` | **C-Griffin-Lite** *(Híbrido)* `(PROPOSTA)` |
|---|---|---|---|---|---|
| **Família** | Transformer Decoder-Only (Pre-RMSNorm, RoPE, SwiGLU) | Transformer Decoder-Only (Pre-RMSNorm, RoPE, SwiGLU, GQA) | Transformer Decoder-Only (idêntico ao A-Small, vocabulário byte) | Mamba Selective SSM (Gu & Dao, 2023) | Híbrido 6 RG-LRU + 3 Local Attention (De et al., 2024) |
| **Parâmetros Totais ($N$)** | **13.767.552 (13,77M)** | **31.990.272 (31,99M)** | **23.734.784 (23,73M)** | **35.512.832 (35,51M)** | **38.101.504 (38,10M)** |
| **Parâm. Embeddings (% $N$)** | 3.145.728 (22,8%) | 8.388.608 (26,2%) | 133.120 (0,6%) | 8.388.608 (23,6%) | 8.388.608 (22,0%) |
| **Parâm. Não-Embedding** | 10.621.824 (10,62M) | 23.601.664 (23,60M) | 23.601.664 (23,60M) | 27.124.224 (27,12M) | 29.712.896 (29,71M) |
| **Dimensão $d_{\text{model}}$** | 384 | 512 | 512 | 512 ($d_{\text{inner}}=1024, E=2$) | 512 |
| **Camadas ($L$)** | 6 | 8 | 8 | 16 (blocos Mamba sem FFN separado) | 9 (6 RG-LRU + 3 Local Attn, ciclo 2:1) |
| **Cabeças ($H$ / $H_{\text{kv}}$)** | 6 / 6 (MHA, $d_{\text{head}}=64$) | 8 / 4 (GQA 2:1, $d_{\text{head}}=64$) | 8 / 4 (GQA 2:1, $d_{\text{head}}=64$) | N/A ($d_{\text{state}}=16, d_{\text{conv}}=4$) | 8 / 4 nos 3 blocos de atenção local ($w=256$) |
| **FFN ($d_{\text{ff}}$ SwiGLU)** | 1.024 ($\approx \frac{8}{3} d$) | 1.408 (múltiplo de 64, $\approx \frac{8}{3} d$) | 1.408 | Integrado na projeção $2 d_{\text{inner}}$ | 1.408 |
| **Contexto ($T$)** | 512 tokens | 512 (extensível a 1.024) | 1.024 bytes (~230–270 subwords PT) | 512 (ou 1.024+) | 512 (ou 1.024+) |
| **Tokenização ($V$)** | Subword Unigram/BPE ($V=8.192$) | Subword Unigram/BPE ($V=16.384$) | UTF-8 Byte-Level ($V=260$) | Subword Unigram/BPE ($V=16.384$) | Subword Unigram/BPE ($V=16.384$) |
| **Função de Perda** | Cross-Entropy causal (`ignore_index=pad_id`), computada em FP32 | Idem | Idem (relatada também em **BPB**) | Idem | Idem |
| **Otimizador** | AdamW ($\beta_1=0.9, \beta_2=0.95, \epsilon=10^{-8}$, `weight_decay=0.1` excluindo 1D/norms/embeddings) | Idem | Idem | Idem (sem decay em $A_{\log}, D$) | Idem |
| **Scheduler / LR** | Warmup linear (5% dos passos) + Cosine decay até 10% do LR pico ($6 \times 10^{-4}$) | Warmup linear (5%) + Cosine decay (LR pico $4 \times 10^{-4}$ → $4 \times 10^{-5}$) | LR pico $4 \times 10^{-4}$ | LR pico $6 \times 10^{-4}$ | LR pico $4 \times 10^{-4}$ |
| **Inicialização** | $\mathcal{N}(0, 0.02)$; projeções residuais (`o_proj`, `w_down`) escaladas por $1/\sqrt{2L}$ | Idem | Idem | Padrão HiPPO/S4D em $A_{\log}$; $\mathcal{N}(0, 0.02)$ nas projeções | Padrão RG-LRU ($a \in [0.9, 0.999]$) + $1/\sqrt{2L}$ |
| **Micro-Batch / Grad. Accum.** | $B_{\text{micro}}=16$, `accum=8` → **65.536 tok/step** | $B_{\text{micro}}=16$, `accum=8` ($T=512$, **65k tok/step**) ou $B_{\text{micro}}=8$, `accum=16` ($T=1024$, **131k tok/step**) | $B_{\text{micro}}=8$, `accum=16` → 131.072 bytes/step | $B_{\text{micro}}=16$, `accum=8` → 65.536 tok/step | $B_{\text{micro}}=16$, `accum=8` → 65.536 tok/step |
| **Precisão Numérica (T4)** | **FP16 AMP + `GradScaler`** (pesos mestre e AdamW em FP32) | **FP16 AMP + `GradScaler`** | **FP16 AMP + `GradScaler`** | FP16 AMP (scan seletivo requer acumulação FP32 interna) | FP16 AMP (recorrência RG-LRU requer estado FP32 interno) |
| **Compatibilidade T4 (`sm_75`)** | **Nativa em PyTorch puro** (`SDPA` CUTLASS) `(FONTE EXTERNA)` | **Nativa em PyTorch puro** (`SDPA` CUTLASS) `(FONTE EXTERNA)` | **Nativa em PyTorch puro** | **Frágil:** requer compilar `mamba-ssm`/`causal-conv1d` com `TORCH_CUDA_ARCH_LIST="7.5"` `(FONTE EXTERNA)` | **Média:** sem kernel CUDA customizado, scan recorrente em PyTorch puro é significativamente mais lento `(INFERÊNCIA)` |

### 2.3 Justificativa Técnica da Escolha Recomendada (`D-009`) `(PROPOSTA)`

1. **Por que `Thoth-GPT-Modern` (A-Nano + A-Small) é a recomendação primária:**
   - **Benefício:** zero compilação de extensões CUDA em sessões efêmeras do Colab (2 vCPU / 12,67 GB RAM); uso direto de `F.scaled_dot_product_attention` com backend *Memory-Efficient* (CUTLASS) suportado nativamente em `sm_75` FP16 `(FONTE EXTERNA)`; máxima facilidade de diagnóstico de gradientes, mapas de atenção e reprodutibilidade.
   - **Alternativas descartadas para v0.1 e motivo:**
     - `B-SSM (Mamba)` descartada como v0.1 pelo risco operacional de compilação nativa (`mamba-ssm`/`causal-conv1d`) na Turing `sm_75` em Colab efêmero e por evidências na literatura de maior fragilidade em recordação associativa exata sem atenção `(FONTE EXTERNA)`.
     - `C-Griffin-Lite` adiada para ablação futura (Fase 5), pois em $T=512\text{–}1024$ o custo quadrático da atenção é mínimo (~15–20% do tempo do bloco) e a complexidade adicional de um scan recorrente em PyTorch puro reduz o *throughput* real na T4 `(INFERÊNCIA)`.
   - **Por que NÃO iniciar com ~88M–125M+ parâmetros na T4:** conforme o cálculo da Seção 3, um modelo de 88M parâmetros exige ~1,76 bilhão de tokens no ponto Chinchilla ($20N$), consumindo ~11–26 horas de GPU na T4 por rodada, tornando inviável iterar com agilidade sobre bugs de tokenização, seeds e hiperparâmetros no v0.1 `(INFERÊNCIA)`.

### 2.4 Análise Subword vs. Byte-Level em Português Brasileiro (`D-010`)

- No português (UTF-8), letras acentuadas (`á, â, ã, ç, é, ê, í, ó, ô, õ, ú`) ocupam **2 bytes** cada `(FONTE EXTERNA)`. Consequentemente, um texto PT-BR possui aproximadamente **3,8 a 4,5 bytes por token BPE/Unigram (16k)** `(INFERÊNCIA)` `(PENDENTE DE VALIDAÇÃO no corpus real)`.
- Isso significa que, para uma mesma janela semântica (ex.: ~380 palavras ≈ 512 subwords), um modelo byte-level precisa de $T \approx 2.048$ posições — elevando o termo quadrático da atenção ($O(T^2)$) em ~16× e o total de FLOPs por palavra em ~4× `(INFERÊNCIA)`.
- **Proposta (`D-010`):** usar **SentencePiece Unigram (ou Byte-Level BPE via `tokenizers`)** treinado exclusivamente no split de treino do corpus aprovado ($V=8.192$ em `A-Nano`, $V=16.384$ em `A-Small`), e executar **uma ablação controlada `A-Byte` ($V=260$, UTF-8 + 4 tokens especiais)** comparada obrigatoriamente em **Bits-Per-Byte (BPB)** — única métrica matematicamente comparável entre vocabulários distintos `(INFERÊNCIA)` `(FONTE EXTERNA: Xue et al., 2022)`:
  $$\text{BPB} = \frac{\mathcal{L}_{\text{nats}}}{\ln(2)} \times \frac{N_{\text{tokens}}}{N_{\text{bytes\_utf8}}}$$

---

## 3. Orçamento Detalhado de VRAM, RAM e Tempo na Tesla T4

> **Hardware de referência para planejamento (NÃO garantia de alocação):** NVIDIA Tesla T4 (`sm_75`, Turing, 16 GB GDDR6 nominal / **14,56 GB VRAM** reportados, 65 TFLOPS FP16 Tensor Core pico, 8,1 TFLOPS FP32, ~300–320 GB/s banda de memória), **12,67 GB RAM de sistema**, **2 vCPU**, **~235,68 GB disco local** `(FATO DA PASTA: Carta §6)` `(FONTE EXTERNA: NVIDIA T4 Datasheet)`.

### 3.1 Regras Críticas de Precisão e Atenção na Turing (`sm_75`) `(FONTE EXTERNA)`

1. **`bfloat16` NÃO é suportado em hardware na T4 (`sm_75`):** requer `compute_capability >= 8.0` (Ampere/A100+) `(FONTE EXTERNA)`. O código deve usar **`torch.amp.autocast(device_type="cuda", dtype=torch.float16)` + `torch.amp.GradScaler("cuda")`** na T4, reservando `bfloat16` apenas quando `torch.cuda.get_device_capability()[0] >= 8`.
2. **FlashAttention-2 (`flash-attn`) NÃO é suportado na T4 (`sm_75`):** kernels restritos a `sm_80+` `(FONTE EXTERNA)`. Usar **`F.scaled_dot_product_attention(..., is_causal=True)`** com `torch.nn.attention.sdpa_kernel([SDPBackend.EFFICIENT_ATTENTION, SDPBackend.MATH])`, ativando o backend CUTLASS *Memory-Efficient* em FP16 (evita materializar a matriz $B \times H \times T \times T$).
3. **Estabilidade numérica em FP16:** calcular `RMSNorm`, rotações `RoPE`, `softmax` da loss e estados do `AdamW` em **FP32**, com *gradient clipping* (`max_norm = 1.0`) após `scaler.unscale_(optimizer)` `(FONTE EXTERNA: Micikevicius et al., 2018)`.

### 3.2 Estimativa Analítica de VRAM vs. Medição Obrigatória

**Fórmulas analíticas aproximadas usadas abaixo `(INFERÊNCIA)`:**
- Memória estática (FP16 AMP + AdamW FP32): pesos mestre FP32 ($4N$) + cache de casts FP16 ($2N$, conservador) + gradientes FP32 ($4N$) + momentos AdamW $m_t, v_t$ FP32 ($8N$) = **$18N$ bytes**.
- Ativações por camada (FP16, SDPA *memory-efficient*, SwiGLU): $\approx B_{\text{micro}} \cdot T \cdot (10 d_{\text{model}} + 3 d_{\text{ff}}) \cdot 2 + 4 B_{\text{micro}} H T$ bytes (com *activation checkpointing*, cai para $L \cdot 2 B_{\text{micro}} T d_{\text{model}} + 1\text{ camada}$).
- Buffer de logits + loss em FP32: $2 \times 4 \cdot B_{\text{micro}} \cdot T \cdot V$ bytes (conservador, incluindo gradiente de saída).
- Overhead de runtime (contexto CUDA + workspaces cuBLAS/CUTLASS + fragmentação do alocador PyTorch): **~1,20 GB** (estimativa conservadora).

| Configuração | Pesos FP32 + Cache FP16 | Gradientes FP32 | Estados AdamW FP32 | Ativações (Camadas + Logits FP32) | Overhead CUDA/PyTorch | **VRAM Est. Total `(INFERÊNCIA)`** | Margem p/ 14,56 GB | Status de Validação |
|---|---|---|---|---|---|---|---|---|
| **A-Nano** (13,77M, $V=8\text{k}, T=512, B=16$, sem ckpt) | 78,8 MB | 52,5 MB | 105,0 MB | 649,1 + 512,0 = 1.161,1 MB | 1.228,8 MB | **~2,56 GB** | ~12,00 GB | `(PENDENTE DE VALIDAÇÃO em EXP-N7)` |
| **A-Small** (31,99M, $V=16\text{k}, T=512, B=16$, sem ckpt) | 183,0 MB | 122,0 MB | 244,1 MB | 1.170,0 + 1.024,0 = 2.194,0 MB | 1.228,8 MB | **~3,88 GB** | ~10,68 GB | `(PENDENTE DE VALIDAÇÃO em EXP-N7)` |
| **A-Small** (31,99M, $V=16\text{k}, T=1024, B=8$, **com ckpt**) | 183,0 MB | 122,0 MB | 244,1 MB | 210,2 + 1.024,0 = 1.234,2 MB | 1.228,8 MB | **~2,94 GB** | ~11,62 GB | `(PENDENTE DE VALIDAÇÃO em EXP-N7)` |
| **A-Byte** (23,73M, $V=260, T=1024, B=8$, sem ckpt) | 135,8 MB | 90,5 MB | 181,1 MB | 1.170,0 + 16,2 = 1.186,2 MB | 1.228,8 MB | **~2,76 GB** | ~11,80 GB | `(PENDENTE DE VALIDAÇÃO em EXP-N7)` |
| **B-SSM-Small** (35,51M, $V=16\text{k}, T=512, B=16$) | 203,2 MB | 135,5 MB | 270,9 MB | 1.792,0 + 1.024,0 = 2.816,0 MB | 1.228,8 MB | **~4,55 GB** | ~10,01 GB | `(PENDENTE DE VALIDAÇÃO)` |
| **C-Griffin-Lite** (38,10M, $V=16\text{k}, T=512, B=16$) | 218,0 MB | 145,3 MB | 290,7 MB | 1.314,0 + 1.024,0 = 2.338,0 MB | 1.228,8 MB | **~4,12 GB** | ~10,44 GB | `(PENDENTE DE VALIDAÇÃO)` |
| *Referência fora de v0.1: A-Medium (88,10M, $T=1024, B=4$, ckpt)* | *504,1 MB* | *336,1 MB* | *672,1 MB* | *180,2 + 512,0 = 692,2 MB* | *1.228,8 MB* | *~3,35 GB* | *~11,21 GB* | *Descartado p/ v0.1 pelo tempo de treino* |

### 3.3 Estimativa de Tokens Chinchilla, Tempo na T4 e Memória de CPU (`12,67 GB RAM`)

Usando a aproximação de FLOPs de treino $C \approx 6 N D$ `(FONTE EXTERNA: Hoffmann et al., 2022)` e eficiência realista (*Model FLOPs Utilization* — MFU) de **20% a 35%** na T4 para modelos pequenos (13,0 a 22,75 TFLOPS efetivos sobre o pico de 65 TFLOPS FP16, penalizado por overhead de lançamento de kernels e CPU de 2 núcleos) `(INFERÊNCIA)`:

| Configuração | Alvo Chinchilla ($D = 20N$) | FLOPs ($6ND$) | Tempo Est. Puro de GPU na T4 `(INFERÊNCIA)` | Tamanho Checkpoint Completo (Pesos + AdamW + Metadados) | Uso Est. CPU RAM (Dataloader + Save) |
|---|---|---|---|---|---|
| **A-Nano (13,77M)** | ~275M tokens (ou 50M–100M em piloto) | $2,27 \times 10^{16}$ | **~0,3 – 0,6 h** *(~5–15 min no piloto 50M)* | ~165 MB | < 2,5 GB (seguro em 12,67 GB) |
| **A-Small (31,99M)** | ~640M tokens | $1,23 \times 10^{17}$ | **~1,5 – 2,8 h** *(+ overhead I/O/val → 2–4 h)* | ~385 MB | < 3,5 GB (seguro em 12,67 GB) |
| *A-Medium (88,10M)* | *~1,76B tokens* | *$9,31 \times 10^{17}$* | *~11,4 – 20+ h (+ I/O → múltiplas sessões)* | *~1,06 GB* | *~4,5–6 GB (risco em saves simultâneos)* |

**O que é cálculo aproximado vs. o que precisa ser medido em protótipo (`EXP-N7`):**
- **Aproximado `(INFERÊNCIA)`:** fragmentação real do alocador PyTorch (`max_memory_allocated` vs `max_memory_reserved`), MFU efetivo na T4 sob `SDPA` CUTLASS, latência real de leitura de shards no SSD local e tempo de upload de checkpoints para o Google Drive.
- **Obrigatório medir antes de escalar (`EXP-N7`) `(PENDENTE DE VALIDAÇÃO)`:** pico real via `torch.cuda.max_memory_allocated()`, pico de RAM via `psutil`/`/proc/meminfo`, `tokens/s` reais e taxa de *overflow* do `GradScaler`.

---

## 4. Pipeline Completo de Dados e Treinamento

```mermaid
flowchart TD
    S1["1. Catálogo Candidato (Aprovação Humana Prévia)"] --> S2["2. Ingestão + Registro de Licença + SHA-256 Bruto"]
    S2 --> S3["3. Normalização Unicode (NFC) + Limpeza Estrutural"]
    S3 --> S4["4. Filtro PII/LGPD (CPF, CNPJ, Email, Tel.) + Filtro Qualidade/Idioma"]
    S4 --> S5["5. Deduplicação Exata (SHA-256) + Aproximada (MinHash LSH)"]
    S5 --> S6["6. Split Estrito por Documento/Fonte (90% Treino / 5% Val / 5% Teste Congelado)"]
    S6 --> S7["7. Treino do Tokenizador EXCLUSIVAMENTE no Split de Treino"]
    S7 --> S8["8. Pré-tokenização em Shards Binários (uint16 memmap) + Manifesto SHA-256"]
    S8 --> S9["9. Staging para SSD Local (/content) na Sessão Colab"]
    S9 --> S10["10. Treinamento FP16 AMP + GradScaler + SDPA (Seed Fixa)"]
    S10 --> S11["11. Validação Periódica (Loss, PPL, BPB)"]
    S11 --> S12["12. Checkpoint Atômico (pesos, AdamW, scaler, RNG, passo) + Upload Drive + SHA-256"]
    S12 --> S13["13. Retomada Determinística / Avaliação Final Única no Split Teste"]
    S13 --> S14["14. Manifesto de Proveniência Completo (W3C PROV-DM)"]
```

### 4.1 Regras Obrigatórias por Etapa `(PROPOSTA)`

1. **Ingestão e Verificação de Licença (`05_DATASETS/manifests/`):** nenhum arquivo entra em `05_DATASETS/raw/` sem registro prévio contendo `source_id`, URL exata, data de captura, licença verificada (SPDX), termos de redistribuição e hash SHA-256 do arquivo bruto.
2. **Normalização e Filtros (`05_DATASETS/scripts/`):** normalização Unicode `NFC`, remoção de marcações HTML/wiki corrompidas, filtro determinístico de idioma (`pt`), comprimento mínimo/máximo de documento e **sanitização de PII (LGPD — Lei nº 13.709/2018)** mascarando/removendo padrões de CPF, CNPJ, e-mails, telefones e documentos pessoais `(PROPOSTA)`.
3. **Deduplicação Pré-Split (Lee et al., 2022) `(FONTE EXTERNA)`:** deduplicação exata por hash de documento/parágrafo seguida de deduplicação aproximada por **MinHash LSH** (n-gramas de 5 palavras, limiar Jaccard ≥ 0,80) executada **antes** da divisão dos splits para eliminar vazamento silencioso.
4. **Splits Sem Vazamento:** divisão estrita no nível de **documento/domínio/obra** (nunca por fatia de texto). O conjunto de **Teste Final** recebe hash SHA-256 congelado em `05_DATASETS/splits/test_manifest.json` e só é consultado após o congelamento da arquitetura/hiperparâmetros.
5. **Treino do Tokenizador Sem Vazamento:** o tokenizador (`SentencePiece` Unigram ou `tokenizers` BPE) é ajustado **somente** sobre o split de treino (ou amostra estratificada dele), nunca vendo documentos de validação ou teste.
6. **Dataloader Seguro para 12,67 GB RAM / 2 vCPU:** shards gravados como arrays contíguos `np.uint16` lidos via `np.memmap(..., mode="r")`, com `num_workers=2` (ou `0` em modo determinístico estrito), `pin_memory=True` e `prefetch_factor=2`.
7. **Checkpoints, Retomada e Persistência no Drive:** cada checkpoint salva `model_state_dict`, `optimizer_state_dict`, `scaler_state_dict`, `scheduler_state_dict`, `step`, `tokens_seen`, `data_cursor`, estados RNG (`python`, `numpy`, `torch`, `cuda`), `config_hash` e `git_commit/code_hash`. A escrita usa arquivo temporário + renomeação atômica + cópia para `10_CHECKPOINTS_RELEASES` no Drive + verificação de igualdade do SHA-256 local vs. Drive `(PROPOSTA)`.
8. **Logs e Manifesto de Proveniência:** logs estruturados em JSONL por passo (`step`, `loss`, `grad_norm`, `lr`, `grad_scale`, `vram_mb`, `ram_mb`, `tok_per_sec`) + manifesto final vinculando código, ambiente (`pip freeze`, CUDA/PyTorch/GPU real), manifesto do corpus e hashes dos checkpoints.

---

## 5. Catálogo de Datasets Candidatos (SOMENTE ANÁLISE — SEM DOWNLOAD)

> **Governança `(FATO DA PASTA: Prompt §7; Spec §8)`:** nenhum dataset foi escolhido ou baixado. A tabela abaixo apresenta candidatos verificados para decisão e aprovação explícita do responsável pelo projeto (`D-008`).

| Candidato | Origem / Mantenedor | Idioma | Licença Verificada `(FONTE EXTERNA)` | Tamanho Aproximado | Restrições e Riscos | Adequação v0.1 `(PROPOSTA)` |
|---|---|---|---|---|---|---|
| **1. Wikipédia em Português (`ptwiki` dump)** | Wikimedia Foundation (`dumps.wikimedia.org/ptwiki`) | PT (BR + PT) | **CC BY-SA 4.0** + GFDL | ~6–8 GB comprimido (`bz2`); ~20–30+ GB XML bruto; estimativa ~300M–450M tokens limpos `(PENDENTE DE VALIDAÇÃO)` | Exige atribuição e *ShareAlike* se o texto redistribuído derivar da Wikipédia (interpretação jurídica sobre pesos treinados varia; manter registro explícito). Mistura PT-BR e PT-PT; estilo enciclopédico homogêneo. | **Alta (candidato âncora)** — texto limpo, baixo risco de PII privado, licença pública clara. |
| **2. Atos Oficiais e Legislação Brasileira (Planalto / Câmara / Senado)** | Governo Federal / Congresso Nacional | PT-BR | **Domínio Público por força de lei** — Lei nº 9.610/1998, Art. 8º, IV `(FONTE EXTERNA)` | Dezenas a centenas de MB (varia por recorte) `(PENDENTE DE VALIDAÇÃO)` | Linguagem altamente jurídica/formal; requer cuidado para excluir processos judiciais com nomes de pessoas físicas/dados pessoais sob LGPD (restringir a leis, decretos, constituição e normas gerais). | **Alta (complemento limpo)** — domínio público inequívoco em PT-BR. |
| **3. SciELO Brasil (Artigos Open Access CC BY 4.0)** | SciELO (`scielo.br` / OAI-PMH / XML) | PT-BR (e EN/ES — filtrar `pt`) | **CC BY 4.0** (verificar metadado `<license>` por artigo!) `(FONTE EXTERNA)` | Centenas de milhares de artigos científicos `(PENDENTE DE VALIDAÇÃO)` | Nem 100% do acervo histórico é CC BY 4.0 (há periódicos com CC BY-NC); **obrigatório filtrar programaticamente apenas registros explicitamente marcados `CC BY 4.0`**. | **Alta (complemento técnico-científico)** — excelente prosa argumentativa PT-BR e licenciamento explícito por documento. |
| **4. Projeto Gutenberg / Wikisource / Portal Domínio Público (MEC)** | Project Gutenberg / Wikimedia / MEC Brasil | PT / PT-BR | **Domínio Público** (e CC BY-SA no Wikisource) `(FONTE EXTERNA)` | Dezenas a centenas de MB `(PENDENTE DE VALIDAÇÃO)` | Ortografia arcaica (pré-Acordo Ortográfico), OCR com ruído em PDFs antigos, possível mistura com obras que têm direitos autorais distintos fora do Brasil (verificar ano de morte do autor +70 anos no Brasil). | **Média** — útil para diversidade literária após filtro de qualidade/OCR. |
| **5. Corpus Carolina (USP / C4AI)** | LaViHD / C4AI — USP (`sites.usp.br/corpuscarolina`; HF `carolina-c4ai/corpus-carolina`) | PT-BR contemporâneo | **Mista / Heterogênea:** metadados em CC BY 4.0 / CC BY-NC-SA 4.0; textos individuais possuem licenças variadas (de domínio público a uso não comercial restrito) `(FONTE EXTERNA)` | ~825M a 1,29B tokens (~11 GB) `(FONTE EXTERNA)` | **Atenção jurídica:** só pode ser usado filtrando rigorosamente os subconjuntos por metadado de licença permissiva/domínio público compatível com a política aprovada em `D-008` e `D-019`. | **Média-Alta (se filtrado por licença por documento)** — excelente metadado de proveniência nativa (WaC-wiPT). |
| **6. FineWeb-2 (`por_Latn`)** | HuggingFaceFW (`HuggingFaceFW/fineweb-2`, arXiv:2506.20920) | PT (BR + PT) | **ODC-By v1.0** para a coleção; textos originados de Common Crawl `(FONTE EXTERNA)` | ~109,5B palavras / ~569 GB UTF-8 / ~257 GB em disco `(FONTE EXTERNA)` | **Risco de direitos autorais dos sites originais e PII residual** (típico de web crawls); grande demais para baixar integralmente no Colab (exigiria amostragem auditada). | **Baixa para v0.1** (reservar para Fase 5 se política de dados web for aprovada). |
| **7. brWaC (UFRGS)** | Wagner Filho et al. (LREC 2018, `UFRGS/brwac`) | PT-BR | Uso acadêmico/aberto de web crawl; **sem licença uniforme de copyright dos sites de origem** `(FONTE EXTERNA)` | ~2,7B tokens (3,5M páginas) `(FONTE EXTERNA)` | Crawl antigo (~2018), licenciamento subjacente incerto por página e possível PII web. | **Baixa para v0.1** (apenas referência bibliográfica ou baseline acadêmico se aprovado). |

**Recomendação preliminar para aprovação humana (`D-008`) `(PROPOSTA)`:** para `Neural v0.1` (alvo ~300M–650M tokens para A-Nano/A-Small, repetindo até 2–4 épocas dentro da zona segura de Muennighoff et al., 2023), montar um **Corpus Piloto PT-BR de Alta Proveniência** combinando exclusivamente fontes com licença clara e verificável por documento: **(1) Wikipédia PT (CC BY-SA 4.0) + (2) Legislação Federal Brasileira (Domínio Público, Art. 8º IV) + (3) SciELO Brasil filtrado estritamente para `CC BY 4.0` + (4) subconjunto estritamente permissivo/domínio público do Carolina/Wikisource**, após filtro de PII e aprovação formal do responsável.

---

## 6. Referências Verificadas `(FONTE EXTERNA)`

1. Vaswani, A. et al. (2017). *Attention Is All You Need*. NeurIPS 2017. [arXiv:1706.03762](https://arxiv.org/abs/1706.03762)
2. Zhang, B., & Sennrich, R. (2019). *Root Mean Square Layer Normalization*. NeurIPS 2019. [arXiv:1910.07467](https://arxiv.org/abs/1910.07467)
3. Shazeer, N. (2020). *GLU Variants Improve Transformer*. [arXiv:2002.05202](https://arxiv.org/abs/2002.05202)
4. Su, J. et al. (2021). *RoFormer: Enhanced Transformer with Rotary Position Embedding*. [arXiv:2104.09864](https://arxiv.org/abs/2104.09864)
5. Ainslie, J. et al. (2023). *GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints*. EMNLP 2023. [arXiv:2305.13245](https://arxiv.org/abs/2305.13245)
6. Hoffmann, J. et al. (2022). *Training Compute-Optimal Large Language Models*. [arXiv:2203.15556](https://arxiv.org/abs/2203.15556) | DOI: [10.48550/arXiv.2203.15556](https://doi.org/10.48550/arXiv.2203.15556)
7. Muennighoff, N. et al. (2023). *Scaling Data-Constrained Language Models*. NeurIPS 2023 / JMLR. [arXiv:2305.16264](https://arxiv.org/abs/2305.16264)
8. Eldan, R., & Li, Y. (2023). *TinyStories: How Small Can Language Models Be and Still Speak Coherent English?* [arXiv:2305.07759](https://arxiv.org/abs/2305.07759)
9. Gu, A., & Dao, T. (2023). *Mamba: Linear-Time Sequence Modeling with Selective State Spaces*. [arXiv:2312.00752](https://arxiv.org/abs/2312.00752)
10. De, S. et al. (2024). *Griffin: Mixing Gated Linear Recurrences with Local Attention for Efficient Language Models*. [arXiv:2402.19427](https://arxiv.org/abs/2402.19427)
11. Sennrich, R., Haddow, B., & Birch, A. (2016). *Neural Machine Translation of Rare Words with Subword Units*. ACL 2016. DOI: [10.18653/v1/P16-1162](https://doi.org/10.18653/v1/P16-1162)
12. Kudo, T., & Richardson, J. (2018). *SentencePiece: A simple and language independent subword tokenizer and detokenizer for Neural Text Processing*. EMNLP 2018. DOI: [10.18653/v1/D18-2012](https://doi.org/10.18653/v1/D18-2012)
13. Xue, L. et al. (2022). *ByT5: Towards a Token-Free Future with Pre-trained Byte-to-Byte Models*. TACL 10:291–306. DOI: [10.1162/tacl_a_00461](https://doi.org/10.1162/tacl_a_00461)
14. Loshchilov, I., & Hutter, F. (2019). *Decoupled Weight Decay Regularization*. ICLR 2019. [arXiv:1711.05101](https://arxiv.org/abs/1711.05101)
15. Micikevicius, P. et al. (2018). *Mixed Precision Training*. ICLR 2018. [arXiv:1710.03740](https://arxiv.org/abs/1710.03740)
16. Lee, K. et al. (2022). *Deduplicating Training Data Makes Language Models Better*. ACL 2022. DOI: [10.18653/v1/2022.acl-long.577](https://doi.org/10.18653/v1/2022.acl-long.577)
17. Biderman, S. et al. (2023). *Pythia: A Suite for Analyzing Large Language Models Across Training and Scaling*. [arXiv:2304.01373](https://arxiv.org/abs/2304.01373)
18. Groeneveld, D. et al. (2024). *OLMo: Accelerating the Science of Language Models*. [arXiv:2402.00838](https://arxiv.org/abs/2402.00838)
19. Wagner Filho, J. A. et al. (2018). *The brWaC Corpus: A New Open Resource for Brazilian Portuguese*. LREC 2018. [https://aclanthology.org/L18-1686/](https://aclanthology.org/L18-1686/)
20. FineWeb2 (2025). *FineWeb2: One Pipeline to Scale Them All*. [arXiv:2506.20920](https://arxiv.org/abs/2506.20920)
21. Brasil. *Lei nº 9.610, de 19 de fevereiro de 1998* (Direitos Autorais, Art. 8º, IV) e *Lei nº 13.709/2018* (LGPD).
