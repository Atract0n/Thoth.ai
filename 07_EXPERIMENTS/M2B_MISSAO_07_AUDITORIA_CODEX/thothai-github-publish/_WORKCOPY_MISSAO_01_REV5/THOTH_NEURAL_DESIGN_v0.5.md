# THOTH_NEURAL_DESIGN_v0.5 — Desenho Neural Revisado (Fechamento de M1-R4, M2-R4 e M3-R4)

**Projeto:** THOTH.ai  
**Componente:** Pilar A — `THOTH NEURAL` (geração estatística pura; sem adaptador estruturado acoplado)  
**Versão:** 0.5 (Revisão REV5 pós-Auditoria Independente da REV4 — **não aprovada; zero código implementado; zero corpus baixado**)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV5/THOTH_NEURAL_DESIGN_v0.5.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/` (v0.1), `_WORKCOPY_MISSAO_01_REV2/` (v0.2), `_WORKCOPY_MISSAO_01_REV3/` (v0.3) e `_WORKCOPY_MISSAO_01_REV4/` (v0.4) `(FATO DA PASTA)`

> **Restrição inegociável `(FATO DA PASTA: Carta §2, D-003)`:** todos os pesos treináveis iniciam aleatoriamente sob `seed` registrada. Proibida a importação de pesos de LLMs pré-treinados.

---

## 1. Registro de Alterações (`v0.4` → `v0.5` / REV5)

| Item da Auditoria REV4 | Mudança Realizada em `v0.5` | Justificativa |
|---|---|---|
| **M1-R4 (Gate uniforme de `M3`)** | Alinhado o bloqueio de ingestão de dados e do Marco `M3` para exigir explicitamente a aprovação conjunta de **`D-008 + D-019 + D-020`** em 100% das seções. | Eliminar divergência normativa com o Roadmap e o Decision Register (G1 + G2). |
| **M2-R4 (`MFU_approx` numerador único)** | Definida uma única fórmula inequívoca `FLOPs_step_total = 6 * N_total * B_eff * T + 6 * L * H * d_head * T^2 * B_eff`, justificando exatamente a inclusão do LM head (matriz compartilhada contada **1 única vez**; gather de embedding de entrada = 0 FLOPs matmul) e o termo causal de atenção; `6 * N_non_emb * B_eff * T` fica estritamente separado como diagnóstico auxiliar `flops_aux_non_emb_only`. | Eliminar ambiguidade do símbolo `FLOPs_step` no numerador final do MFU e evitar dupla contagem ou omissão do LM head. |
| **M3-R4 (Teto dinâmico de RAM)** | Atualizado o critério de RAM de `EXP-N7` para considerar a memória disponível no início (`ram_available_start_gb`) e reserva explícita `reserve_gb = max(1.5, 0.15 * ram_total_gb)`: exigir **`ram_delta_peak_gb <= ram_available_start_gb - reserve_gb`** e **`ram_used_peak_gb <= min(0.80 * ram_total_gb, ram_total_gb - reserve_gb)`**, além de abortar com `RUNTIME_INSUFFICIENT_FREE_RAM` se `ram_available_start_gb <= reserve_gb`. | Evitar que `0.80 * ram_total_gb` exceda a RAM efetivamente livre quando outros processos ocupam o runtime. |

---

## 2. Escopo Escalonado e Limites Declarados `(PROPOSTA)`

1. **Marco `M2-A` (Smoke sintético — ZERO corpus real; depende de `M0`, `M1` e autorização expressa `G5`):** implementar `A-Nano-Subword` (`13.767.552`) e `A-Nano-Byte` (`10.721.664`), executar `test_param_counts()`, `EXP-N1`, `EXP-N2` (teste causal direto forward+backward + overfit sintético), `EXP-N6a` (FP16 vs. FP32 sintético) e `EXP-N7` (`SDPA`, VRAM, RAM dinâmica conservadora, `tokens/s`, `ms/step` e `MFU_approx`).
2. **Marco `M3` (Piloto 1M–5M tokens — BLOQUEADO até aprovação conjunta de `D-008 + D-019 + D-020`):** aprovar manifesto de licenças por item e protocolo LGPD; rodar `EXP-N3`, `EXP-N4` e `EXP-N6b`.
3. **Marco `M4` (Decisão empírica de escala):** com base nas medições de `M3`, decidir se `A-Small` (`31.990.272`) é justificável; executar `EXP-N8` (contexto médio esperado em bytes + quantis + trechos UTF-8 alinhados) e avaliação única `EXP-N5` no teste congelado.

**Limites explícitos `(INFERÊNCIA)`:** um protótipo de 10M–32M na T4 valida pipeline de treino, estabilidade numérica e padrões linguísticos locais; **não** demonstra factualidade confiável, raciocínio multi-passo, extração estruturada autônoma nem competência comparável a LLMs comerciais.

---

## 3. Configurações Candidatas e Comparação de Sistemas de Tokenização

```mermaid
flowchart LR
    subgraph A["Candidata A (Baseline Recomendada): Thoth-GPT-Modern"]
        direction TB
        A0["Tokens (B, T) -> Embedding gather (0 FLOPs matmul; tied c/ LM Head)"] --> A1["Bloco Transformer x L"]
        subgraph AB["Bloco A (Pre-Norm)"]
            direction TB
            AN1["RMSNorm (FP32)"] --> ATT["Causal MHA/GQA + RoPE (FP32) + PyTorch SDPA (backend testado)"]
            ATT --> AR1["Residual +"]
            AR1 --> AN2["RMSNorm (FP32)"] --> FFN["SwiGLU FFN (3 projeções sem bias)"]
            FFN --> AR2["Residual +"]
        end
        A1 --> AF["RMSNorm Final (FP32) -> LM Head matmul (W_emb^T) -> Logits FP32"]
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

Contagens analíticas assumindo embeddings compartilhados (`W_lm = W_emb^T`) e projeções sem bias — **pendentes de `test_param_counts()` em `M2-A`**:

| Parâmetro / Atributo | `A-Nano-Subword` *(Smoke M2-A / EXP-N8)* | `A-Nano-Byte` *(Par EXP-N8, Mesmo Backbone)* | `A-Small` *(Candidato M4, pós-M3)* | `B-SSM-Small` *(Descartado v0.1)* | `C-Griffin-Lite` *(Adiado Fase 5)* |
|---|---|---|---|---|---|
| **Família** | Transformer Decoder-Only (`Thoth-GPT-Modern`) | Transformer Decoder-Only (backbone idêntico) | Transformer Decoder-Only (GQA 8/4) | Mamba Selective SSM (Gu & Dao, 2023) | 6 RG-LRU + 3 Local Attn (De et al., 2024) |
| **Parâm. Totais (`N_total`, cálculo analítico)** | **13.767.552** *(13,77M)* | **10.721.664** *(10,72M)* | **31.990.272** *(31,99M)* | ~35.512.832 *(35,51M)* | ~38.101.504 *(38,10M)* |
| **Parâm. Não-Embedding (`N_non_emb`)** | **10.621.824** *(idêntico)* | **10.621.824** *(idêntico)* | 23.601.664 | ~27.124.224 | ~29.712.896 |
| **Parâm. Embedding/LM Head (`V * d_model`)** | 3.145.728 *(22,8%)* | 99.840 *(0,9%)* | 8.388.608 *(26,2%)* | 8.388.608 *(23,6%)* | 8.388.608 *(22,0%)* |
| **Dimensões (`d / L / H / H_kv / d_ff`)** | `384 / 6 / 6 / 6 / 1024` | **`384 / 6 / 6 / 6 / 1024`** | `512 / 8 / 8 / 4 / 1408` | `512 / 16` (`E=2, d_s=16`) | `512 / 9` (6+3) / `1408` |
| **Vocabulário (`V`)** | Subword `V = 8.192` | UTF-8 Byte `V = 260` | Subword `V = 16.384` | Subword `V = 16.384` | Subword `V = 16.384` |
| **Contexto (`T`) e Janela em Bytes** | `T = 512` em M2-A; em `EXP-N8`, pareado por contexto médio esperado em bytes (`T_sub` com `r = mean_bytes_per_token`) + trechos UTF-8 alinhados | `T_byte = round(r * T_sub)` (reportando quantis `min, p10, p50, média, p90, max` de bytes por sequência e por batch) | `T = 512` a `1024` | `T = 512` | `T = 512` |
| **Otimizador / Perda / Init / Precisão T4** | AdamW (`beta1=0.9, beta2=0.95, wd=0.1` sem 1D/emb), CE FP32, `Normal(0, 0.02)` + `1 / sqrt(2 * L)`, FP16 AMP + `GradScaler` | Idem | Idem | Build CUDA `sm_75` customizado | Estado recorrente FP32 |

- **Métrica comum de compressão:** `BPB = (loss_nats / ln(2)) * (N_tokens / N_bytes_utf8)`.
- **Teste causal direto obrigatório em `EXP-N2`:** (1) invariância forward de `logits[:, :t+1, :]` ao mutar `x[:, t+1:]`; (2) gradiente identicamente zero em embeddings de entrada futuros `t+1..T-1` para perda avaliada na posição `t`.

---

## 4. Restrições T4 (`sm_75`), RAM Dinâmica Conservadora (`M3-R4`) e Fórmula Única de `MFU_approx` (`M2-R4`)

- **Fatos verificados `(FONTE EXTERNA)`:** Tesla T4 (`sm_75`, Turing, 16 GB GDDR6, `65,0 TFLOPS` FP16 *mixed precision*, `8,1 TFLOPS` FP32); `bfloat16` indisponível na família `7.x`; FlashAttention-2 restrito a Ampere/Ada/Hopper; `PyTorch SDPA` pode recuar para `MATH` e deve ser testado forçadamente em `EXP-N7`.
- **Hipóteses analíticas de VRAM (não medições; overhead `~1,20 GB` é hipótese):** `A-Nano-Subword` ~2,6 GB; `A-Nano-Byte` ~2,1 GB; `A-Small` ~3,0–3,9 GB `(INFERÊNCIA)` `(PENDENTE DE VALIDAÇÃO em EXP-N7)`. Nenhuma projeção de horas/MFU serve de prazo antes de profiling real. A referência `20 * N` (Hoffmann et al., 2022, calibrada em 70M–16B / 5B–500B tokens) é apenas ordem de grandeza informal.

### 4.1 Critério Dinâmico Conservador de CPU RAM (`M3-R4`) `(PROPOSTA)`
No início de cada execução de `EXP-N7`, o script consulta `ram_total_gb` e `ram_available_start_gb` via `psutil.virtual_memory()` e define:
- `reserve_gb = max(1.5, 0.15 * ram_total_gb)` (margem mínima reservada ao SO/kernel/cache).
- **Pré-checagem de ambiente:** se `ram_available_start_gb <= reserve_gb`, aborta antes do treino com `RUNTIME_INSUFFICIENT_FREE_RAM`.
- **Teto conservador obrigatório:** `0 OOM` **E** `ram_delta_peak_gb <= (ram_available_start_gb - reserve_gb)` **E** `ram_used_peak_gb <= min(0.80 * ram_total_gb, ram_total_gb - reserve_gb)`.

### 4.2 Fórmula Única e Inequívoca de `MFU_approx` (`M2-R4`) `(PROPOSTA)`
- **Métricas primárias de engenharia:** `tokens/s`, `bytes/s`, `ms/step`, `max_memory_allocated_gb`, `max_memory_reserved_gb`, `ram_used_peak_gb`, `ram_delta_peak_gb`.
- **Numerador único oficial de `MFU_approx` (`FLOPs_step_total`, sem omissão do LM head nem dupla contagem):**
  - No modelo com *weight tying* (`W_lm = W_emb^T`), a busca de embedding de entrada (*gather*) executa **0 FLOPs de multiplicação de matrizes**, enquanto a projeção de saída do LM head (`(B_eff * T, d_model) x (d_model, V)`) executa `6 * (V * d_model) * B_eff * T` FLOPs (forward + backward).
  - Somando os `L` blocos (`6 * N_non_emb * B_eff * T`) com a projeção do LM head (`6 * V * d_model * B_eff * T`), a matriz compartilhada entra **exatamente 1 vez**, resultando em `6 * N_total * B_eff * T` (onde `N_total = N_non_emb + V * d_model`).
  - Acrescenta-se o termo quadrático exato da atenção causal (`Q*K^T` e `P*V` com máscara triangular inferior: `2 * (1/2) * 2 * L * H * d_head * T^2 = 2 * L * H * d_head * T^2` no forward e ~2x no backward -> `6 * L * H * d_head * T^2 * B_eff`):
    **`FLOPs_step_total = (6 * N_total * B_eff * T) + (6 * L * H * d_head * T^2 * B_eff)`**
  - **Exclusões explicitamente declaradas do numerador:** `RMSNorm`, rotações `RoPE`, `softmax`, logsumexp da cross-entropy, cópias de memória e atualização do `AdamW`.
  - **Pico teórico de referência (`Peak_TFLOPS_ref`):** `65,0 TFLOPS` (FP16 AMP Tensor Cores na T4) ou `8,1 TFLOPS` (FP32 puro).
  - **Fórmula final:** **`MFU_approx = (FLOPs_step_total / step_time_seconds) / (Peak_TFLOPS_ref * 1e12)`**.
  - *(Diagnóstico auxiliar separado — nunca misturado em `MFU_approx`: `flops_aux_non_emb_only = 6 * N_non_emb * B_eff * T` e contagem opcional via `torch.profiler`.)*

---

## 5. Bloqueio Jurídico de Dados, Licenças e LGPD (ZERO DOWNLOAD ANTES DE `D-008 + D-019 + D-020` — `M1-R4`)

> **BLOQUEIO INEGOCIÁVEL (`M1-R4`):** nenhum dataset pode ser baixado ou ingerido (Marco `M3`) até aprovação formal conjunta de **`D-008 + D-019 + D-020`**, auditoria de licença **por item/documento** e aprovação de manifesto de corpus. **Este documento não constitui aconselhamento jurídico.**

| Candidato | Situação Jurídica Verificada `(FONTE EXTERNA)` | Status `(PROPOSTA)` |
|---|---|---|
| **Atos Oficiais e Legislação Federal BR** | Lei nº 9.610/1998 Art. 8º IV exclui proteção autoral, mas **não** elimina deveres da LGPD (Lei nº 13.709/2018), privacidade nem segurança; regex PII é apenas camada técnica auxiliar. | **BLOQUEADO** até `D-008 + D-019 + D-020` (restringir a normas gerais sem PII). |
| **SciELO Brasil** | Não homogêneo; exige verificação da licença `CC BY 4.0` **por artigo** nos metadados e no texto completo. | **BLOQUEADO** até `D-008 + D-019 + D-020` + auditoria por artigo. |
| **Wikipédia PT (`ptwiki`)** | `CC BY-SA 4.0` (+ GFDL); implicações *ShareAlike* sobre pesos não presumidas aqui. | **EM QUARENTENA JURÍDICA** até `D-019` e revisão jurídica. |
| **Corpus Carolina (USP)** | Cabeçalho **`CC BY-NC-SA 4.0`** e licenças heterogêneas por documento de observância estrita. | **BLOQUEADO** até `D-008 + D-019 + D-020` e verificação por documento. |
| **FineWeb-2 (`por_Latn`)** | `ODC-By 1.0` (§§2.2 e 2.4) cobre apenas direitos de base de dados, não direitos autorais individuais dos textos; sujeito aos termos do Common Crawl. | **BLOQUEADO / DESCARTADO PARA v0.1.** |
| **brWaC (UFRGS)** | Web crawl acadêmico (~2018) sem garantia uniforme de licença individual dos textos. | **BLOQUEADO / DESCARTADO PARA v0.1.** |
