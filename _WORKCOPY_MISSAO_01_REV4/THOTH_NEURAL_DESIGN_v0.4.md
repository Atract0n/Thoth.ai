# THOTH_NEURAL_DESIGN_v0.4 — Desenho Neural Revisado (Fechamento de S2, S3 e S4)

**Projeto:** THOTH.ai  
**Componente:** Pilar A — `THOTH NEURAL` (geração estatística pura; sem adaptador estruturado acoplado)  
**Versão:** 0.4 (Revisão REV4 pós-Auditoria Independente da REV3 — **não aprovada; zero código implementado; zero corpus baixado**)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV4/THOTH_NEURAL_DESIGN_v0.4.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/` (v0.1), `_WORKCOPY_MISSAO_01_REV2/` (v0.2) e `_WORKCOPY_MISSAO_01_REV3/` (v0.3) `(FATO DA PASTA)`

> **Restrição inegociável `(FATO DA PASTA: Carta §2, D-003)`:** todos os pesos treináveis iniciam aleatoriamente sob `seed` registrada. Proibida a importação de pesos de LLMs pré-treinados.

---

## 1. Registro de Alterações (`v0.3` → `v0.4` / REV4)

| Item da Auditoria REV3 | Mudança Realizada em `v0.4` | Justificativa |
|---|---|---|
| **S2 (`EXP-N8` distribuição de contexto em bytes)** | Pareamento `T_byte = round(r * T_sub)` renomeado explicitamente para **contexto médio esperado em bytes (`expected_mean_byte_context`)**, exigindo relato da **distribuição real de bytes por janela (`min`, `p10`, `mediana`, `média`, `p90`, `max`), por sequência e por batch**, além da opção preferencial de avaliação sobre **trechos UTF-8 brutos alinhados** (mesmos recortes de bytes antes da tokenização). | Igualar média `r` não iguala a distribuição de bytes por sequência nem por lote. |
| **S3 (`EXP-N2` teste causal direto)** | Adicionado requisito obrigatório de **teste causal direto** (mutar tokens futuros `x[t+1..T-1]` verificando invariância estrita de logits em `0..t`, e verificar gradiente identicamente zero de posições futuras `t+1..T-1` sobre perda avaliada em `t`), complementando o diagnóstico de loss no passo zero. | Ausência de colapso na loss inicial não prova correção da máscara causal. |
| **S4 (`EXP-N7` RAM dinâmica)** | Removido o limite fixo `12,67 GB` do critério de falha; substituído por **teto derivado do ambiente efetivamente alocado** (`ram_used_peak_gb <= 0.80 * ram_total_gb`), com registro obrigatório de `ram_total_gb` e `ram_available_start_gb` em toda sessão. | A memória disponível varia dinamicamente entre sessões Colab/runtime. |

---

## 2. Escopo Escalonado e Limites Declarados `(PROPOSTA)`

1. **Marco `M2-A` (Smoke sintético — ZERO corpus real; exige aprovação expressa em `M0`):** implementar `A-Nano-Subword` (`13.767.552`) e `A-Nano-Byte` (`10.721.664`), rodar `test_param_counts()`, `EXP-N1` (init aleatório), `EXP-N2` (**teste causal direto** + overfit sintético), `EXP-N6a` (FP16 vs. FP32 sintético) e `EXP-N7` (elegibilidade `SDPA`, VRAM, **RAM dinâmica**, `tokens/s`, `ms/step` e `MFU_approx`).
2. **Marco `M3` (Piloto 1M–5M tokens — BLOQUEADO até `D-008` + `D-019`):** aprovar manifesto de licenças por item e protocolo LGPD; rodar `EXP-N3`, `EXP-N4` e `EXP-N6b`.
3. **Marco `M4` (Decisão empírica de escala):** com base nas medições de `M3`, decidir se `A-Small` (`31.990.272`) é justificável; executar `EXP-N8` (com quantis de bytes) e avaliação única `EXP-N5` no split de teste congelado.

**Limites explícitos `(INFERÊNCIA)`:** um protótipo de 10M–32M na T4 valida pipeline de treino, estabilidade numérica e padrões linguísticos locais; **não** demonstra factualidade confiável, raciocínio multi-passo, extração estruturada autônoma nem competência comparável a LLMs comerciais.

---

## 3. Configurações Candidatas e Comparação de Sistemas de Tokenização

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

Contagens analíticas assumindo embeddings compartilhados (`W_lm = W_emb^T`) e projeções sem bias — **todas pendentes de `test_param_counts()` em `M2-A`**:

| Parâmetro / Atributo | `A-Nano-Subword` *(Smoke M2-A / EXP-N8)* | `A-Nano-Byte` *(Par EXP-N8, Mesmo Backbone)* | `A-Small` *(Candidato M4, pós-M3)* | `B-SSM-Small` *(Descartado v0.1)* | `C-Griffin-Lite` *(Adiado Fase 5)* |
|---|---|---|---|---|---|
| **Família** | Transformer Decoder-Only (`Thoth-GPT-Modern`) | Transformer Decoder-Only (backbone idêntico) | Transformer Decoder-Only (GQA 8/4) | Mamba Selective SSM (Gu & Dao, 2023) | 6 RG-LRU + 3 Local Attn (De et al., 2024) |
| **Parâm. Totais (`N`, cálculo analítico)** | **13.767.552** *(13,77M)* | **10.721.664** *(10,72M)* | **31.990.272** *(31,99M)* | ~35.512.832 *(35,51M)* | ~38.101.504 *(38,10M)* |
| **Parâm. Não-Embedding (`N_non_emb`)** | **10.621.824** *(idêntico)* | **10.621.824** *(idêntico)* | 23.601.664 | ~27.124.224 | ~29.712.896 |
| **Parâm. Embedding (`V * d_model`)** | 3.145.728 *(22,8%)* | 99.840 *(0,9%)* | 8.388.608 *(26,2%)* | 8.388.608 *(23,6%)* | 8.388.608 *(22,0%)* |
| **Dimensões (`d / L / H / H_kv / d_ff`)** | `384 / 6 / 6 / 6 / 1024` | **`384 / 6 / 6 / 6 / 1024`** | `512 / 8 / 8 / 4 / 1408` | `512 / 16` (`E=2, d_s=16`) | `512 / 9` (6+3) / `1408` |
| **Vocabulário (`V`)** | Subword `V = 8.192` | UTF-8 Byte `V = 260` | Subword `V = 16.384` | Subword `V = 16.384` | Subword `V = 16.384` |
| **Contexto (`T`) e Janela em Bytes (`S2`)** | `T = 512` em M2-A; em `EXP-N8`, pareado por **contexto médio esperado em bytes** (`T_sub` com `r = mean_bytes_per_token`) + avaliação em trechos UTF-8 brutos alinhados | `T_byte = round(r * T_sub)` (reportando quantis `p10/p50/p90` de bytes por sequência e por batch) | `T = 512` a `1024` | `T = 512` | `T = 512` |
| **Otimizador / Perda / Init** | AdamW (`beta1=0.9, beta2=0.95, wd=0.1` sem 1D/emb), CE FP32, `Normal(0, 0.02)` e projeções residuais escaladas por `1 / sqrt(2 * L)` | Idem | Idem | Idem | Idem |
| **Precisão na T4 (`sm_75`)** | **FP16 AMP + `GradScaler`** (normas, RoPE, loss e AdamW em FP32) | Idem | Idem | Build CUDA `sm_75` customizado | Estado recorrente FP32 |

### 3.1 Métrica Comum, Controle de Distribuição (`S2`) e Teste Causal Direto (`S3`)
- **Métrica comum entre vocabulários:** `BPB = (loss_nats / ln(2)) * (N_tokens / N_bytes_utf8)`.
- **Qualificação de `EXP-N8` (`S2`):** `T_byte = round(r * T_sub)` iguala o **contexto médio esperado em bytes**, não a distribuição exata por janela. Portanto, `EXP-N8` registra obrigatoriamente `min`, `p10`, `mediana (p50)`, `média`, `p90` e `max` de bytes por sequência e por batch efetivo, além de avaliar a perda em **trechos UTF-8 brutos idênticos alinhados** (mesmo recorte de bytes alimentado a cada tokenizador). Classificado explicitamente como **comparação controlada de sistemas de tokenização** (não ablação isolada pura).
- **Verificação direta da máscara causal (`S3`):** em `EXP-N2`, além de verificar `L0` no passo 0, o teste executa obrigatoriamente:
  1. *Teste forward de invariância causal:* perturbar tokens futuros `x[:, t+1:]` e confirmar que os logits `logits[:, :t+1, :]` permanecem invariantes;
  2. *Teste backward de isolamento de gradiente:* calcular perda exclusivamente sobre a posição `t` (`loss = logits[:, t, :].sum()`) e confirmar que o gradiente nos embeddings de entrada para todas as posições futuras `t+1..T-1` é identicamente zero (`max_abs_grad == 0.0`).

---

## 4. Restrições T4 (`sm_75`), RAM Dinâmica (`S4`) e Definição de `MFU_approx` (`M8`)

- **Fatos verificados `(FONTE EXTERNA)`:** Tesla T4 (`sm_75`, Turing, 16 GB GDDR6, `65,0 TFLOPS` FP16 *mixed precision*, `8,1 TFLOPS` FP32); `bfloat16` indisponível na família `7.x`; FlashAttention-2 restrito a Ampere/Ada/Hopper; `PyTorch SDPA` pode recuar para `MATH` e **não** deve ser presumido sem teste forçado em `EXP-N7`.
- **Hipóteses analíticas de VRAM (não medições; overhead `~1,20 GB` é hipótese, não constante):** `A-Nano-Subword` ~2,6 GB; `A-Nano-Byte` ~2,1 GB; `A-Small` ~3,0–3,9 GB `(INFERÊNCIA)` `(PENDENTE DE VALIDAÇÃO em EXP-N7)`. Nenhuma estimativa de horas ou MFU serve de prazo antes de profiling real. A razão `20 * N` (Hoffmann et al., 2022, calibrada em 70M–16B / 5B–500B tokens) é referência informal, não meta fixa.
- **Critério dinâmico de CPU RAM (`S4`):** em vez de um limite fixo de `12,67 GB`, `EXP-N7` consulta `ram_total_gb` e `ram_available_start_gb` no runtime real e exige `0 OOM` e `ram_used_peak_gb <= 0.80 * ram_total_gb`.
- **Métricas primárias vs. `MFU_approx` (`M8`):** decisões de engenharia baseiam-se em `tokens/s`, `bytes/s`, `ms/step`, VRAM (`allocated`/`reserved`) e CPU RAM medidos. `MFU_approx` é métrica diagnóstica secundária definida explicitamente por:
  - `FLOPs_step_6ND = 6 * N_non_emb * B_eff * T` (reportando também `6 * N_total * B_eff * T`, o termo quadrático de atenção `FLOPs_attn_step = 12 * L * H * d_head * T^2 * B_eff` e exclusões declaradas: RMSNorm, RoPE, softmax, I/O e AdamW);
  - `Peak_TFLOPS_ref = 65,0 TFLOPS` em FP16 AMP Tensor Cores na T4 (`8,1 TFLOPS` em FP32);
  - `MFU_approx = (FLOPs_step / step_time_seconds) / (Peak_TFLOPS_ref * 1e12)`.

---

## 5. Bloqueio Jurídico de Dados, Licenças e LGPD (ZERO DOWNLOAD ANTES DE `D-008` + `D-019`)

> **BLOQUEIO INEGOCIÁVEL:** nenhum dataset pode ser baixado até aprovação formal de `D-008` e `D-019`, verificação de licença **por item/documento** e aprovação de manifesto de corpus. **Este documento não constitui aconselhamento jurídico.**

| Candidato | Situação Jurídica Verificada `(FONTE EXTERNA)` | Status `(PROPOSTA)` |
|---|---|---|
| **Atos Oficiais e Legislação Federal BR** | Lei nº 9.610/1998 Art. 8º IV exclui proteção autoral, mas **não** elimina deveres da LGPD (Lei nº 13.709/2018), privacidade nem segurança; regex PII é apenas camada técnica auxiliar. | **BLOQUEADO** até `D-008` + protocolo LGPD (normas gerais sem PII). |
| **SciELO Brasil** | Não homogêneo; exige verificação da licença `CC BY 4.0` **por artigo** nos metadados e no texto completo. | **BLOQUEADO** até `D-008` + `D-019` + auditoria por artigo. |
| **Wikipédia PT (`ptwiki`)** | `CC BY-SA 4.0` (+ GFDL); implicações *ShareAlike* sobre pesos não presumidas aqui. | **EM QUARENTENA JURÍDICA** até `D-019` e revisão jurídica. |
| **Corpus Carolina (USP)** | Cabeçalho **`CC BY-NC-SA 4.0`** e licenças heterogêneas por documento de observância estrita. | **BLOQUEADO** até verificação por documento compatível com `D-019`. |
| **FineWeb-2 (`por_Latn`)** | `ODC-By 1.0` (§§2.2 e 2.4) cobre apenas direitos de base de dados, não direitos autorais individuais dos textos; sujeito aos termos do Common Crawl. | **BLOQUEADO / DESCARTADO PARA v0.1.** |
| **brWaC (UFRGS)** | Web crawl acadêmico (~2018) sem garantia uniforme de licença individual dos textos. | **BLOQUEADO / DESCARTADO PARA v0.1.** |
