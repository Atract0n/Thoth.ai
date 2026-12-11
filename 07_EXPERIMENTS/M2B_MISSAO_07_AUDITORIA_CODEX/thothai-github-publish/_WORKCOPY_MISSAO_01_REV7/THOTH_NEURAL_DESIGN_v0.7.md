# THOTH_NEURAL_DESIGN_v0.7 — Desenho Neural Revisado (REV7: Alinhamento ACH-11 e REC-01)

**Projeto:** THOTH.ai  
**Componente:** Pilar A — `THOTH NEURAL` (geração estatística pura; sem adaptador estruturado acoplado)  
**Versão:** 0.7 (Revisão corretiva REV7 pós-`THOTH_INDEPENDENT_AUDIT_REV6.md` — **não aprovada; zero código implementado; zero corpus baixado**)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV7/THOTH_NEURAL_DESIGN_v0.7.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/` (v0.1), `_WORKCOPY_MISSAO_01_REV2/` (v0.2), `_WORKCOPY_MISSAO_01_REV3/` (v0.3), `_WORKCOPY_MISSAO_01_REV4/` (v0.4), `_WORKCOPY_MISSAO_01_REV5/` (v0.5) e `_WORKCOPY_MISSAO_01_REV6/` (v0.6) `(FATO DA PASTA)`

> **Restrição inegociável `(FATO DA PASTA: Carta §2, D-003)`:** todos os pesos treináveis iniciam aleatoriamente sob `seed` registrada. Proibida a importação de pesos de LLMs pré-treinados.

---

## 1. Registro de Alterações REV7 (`v0.6` → `v0.7`, preservando M1-R4, M3-R4 e M1-R5 validados)

| Item da Auditoria REV6 | Correção / Esclarecimento Aplicado em `v0.7` |
|---|---|
| **ACH-11 (`MENOR` — Cabeçalho §4)** | Atualizado o título da Seção 4 para referenciar explicitamente `M1-R5` (além de `M3-R4`), refletindo a fórmula oficial `N_matmul_total` já validada na Auditoria REV6. |
| **REC-01 (`ADOTADA` — Convenção de atenção causal e SwiGLU em `MFU_approx`)** | Explicitado na Seção 4.2 que o coeficiente `6` no termo quadrático de atenção (`6 * L * H * d_head * T^2 * B_eff`) mede **FLOPs úteis causais** sem recomputação (enquanto o backend `MATH` denso executa trabalho bruto equivalente a `12x` por não saltar o triângulo superior e kernels *memory-efficient* com recomputação de backward executam ~`7x`), e incluída explicitamente a operação elementwise `SiLU(x) * y` do bloco SwiGLU na lista de exclusões não-matmul. |

*(Todas as contagens paramétricas `A-Nano-Subword = 13.767.552`, `A-Nano-Byte = 10.721.664`, `A-Small = 31.990.272`, `N_rmsnorm = 4.992` / `8.704`, `N_matmul_total = 13.762.560` / `10.716.672` / `31.981.568`, critério conservador de RAM e gate jurídico `D-008 + D-019 + D-020` foram validados independentemente na Auditoria REV6 e permanecem integralmente preservados.)*

---

## 2. Escopo Escalonado e Limites Declarados `(PROPOSTA)`

1. **Marco `M2-A` (Smoke sintético — ZERO corpus real; depende de `M0`, `M1` e autorização expressa `G5`):** implementar `A-Nano-Subword` (`13.767.552`) e `A-Nano-Byte` (`10.721.664`), executar `test_param_counts()`, `EXP-N1`, `EXP-N2` (teste causal direto forward+backward + overfit sintético), `EXP-N6a` (FP16 vs. FP32 sintético) e `EXP-N7` (`SDPA`, VRAM, RAM dinâmica conservadora, `tokens/s`, `ms/step` e `MFU_approx` com `N_matmul_total`).
2. **Marco `M3` (Piloto 1M–5M tokens — BLOQUEADO até `M2-A` + aprovação formal conjunta de `D-008 + D-019 + D-020`):** aprovar manifesto de licenças por item e protocolo LGPD; rodar `EXP-N3`, `EXP-N4` e `EXP-N6b`. *(Independe de `M2-B`, conforme `D-018` / `M2-R5`.)*
3. **Marco `M4` (Decisão empírica de escala — depende de `M3`):** com base nas medições de `M3`, decidir se `A-Small` (`31.990.272`) é justificável; executar `EXP-N8` (contexto médio esperado em bytes + quantis + trechos UTF-8 alinhados) e avaliação única `EXP-N5` no teste congelado.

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

Contagens analíticas assumindo embeddings compartilhados (`W_lm = W_emb^T`) e projeções sem bias — **reproduzidas analiticamente na Auditoria REV6 e pendentes de `test_param_counts()` em `M2-A`**:

| Parâmetro / Atributo | `A-Nano-Subword` *(Smoke M2-A / EXP-N8)* | `A-Nano-Byte` *(Par EXP-N8, Mesmo Backbone)* | `A-Small` *(Candidato M4, pós-M3)* | `B-SSM-Small` *(Descartado v0.1)* | `C-Griffin-Lite` *(Adiado Fase 5)* |
|---|---|---|---|---|---|
| **Família** | Transformer Decoder-Only (`Thoth-GPT-Modern`) | Transformer Decoder-Only (backbone idêntico) | Transformer Decoder-Only (GQA 8/4) | Mamba Selective SSM (Gu & Dao, 2023) | 6 RG-LRU + 3 Local Attn (De et al., 2024) |
| **Parâm. Totais (`N_total`, analítico)** | **13.767.552** *(13,77M)* | **10.721.664** *(10,72M)* | **31.990.272** *(31,99M)* | ~35.512.832 *(35,51M)* | ~38.101.504 *(38,10M)* |
| **Parâm. Não-Embedding (`N_non_emb`)** | **10.621.824** *(idêntico)* | **10.621.824** *(idêntico)* | 23.601.664 | ~27.124.224 | ~29.712.896 |
| **Parâm. `RMSNorm` (`N_rmsnorm`)** | **4.992** | **4.992** | **8.704** | — | — |
| **Parâm. Matmul (`N_matmul_total`)** | **13.762.560** | **10.716.672** | **31.981.568** | — | — |
| **Parâm. Embedding/LM Head (`V * d_model`)** | 3.145.728 *(22,8%)* | 99.840 *(0,9%)* | 8.388.608 *(26,2%)* | 8.388.608 *(23,6%)* | 8.388.608 *(22,0%)* |
| **Dimensões (`d / L / H / H_kv / d_ff`)** | `384 / 6 / 6 / 6 / 1024` | **`384 / 6 / 6 / 6 / 1024`** | `512 / 8 / 8 / 4 / 1408` | `512 / 16` (`E=2, d_s=16`) | `512 / 9` (6+3) / `1408` |
| **Vocabulário (`V`)** | Subword `V = 8.192` | UTF-8 Byte `V = 260` | Subword `V = 16.384` | Subword `V = 16.384` | Subword `V = 16.384` |
| **Contexto (`T`) e Janela em Bytes** | `T = 512` em M2-A; em `EXP-N8`, pareado por contexto médio esperado em bytes (`T_sub`, `r = mean_bytes_per_token`) + trechos UTF-8 alinhados | `T_byte = round(r * T_sub)` (reportando quantis `min, p10, p50, média, p90, max` de bytes por sequência e por batch) | `T = 512` a `1024` | `T = 512` | `T = 512` |
| **Otimizador / Perda / Init / Precisão T4** | AdamW (`beta1=0.9, beta2=0.95, wd=0.1` sem 1D/emb), CE FP32, `Normal(0, 0.02)` + `1 / sqrt(2 * L)`, FP16 AMP + `GradScaler` | Idem | Idem | Build CUDA `sm_75` customizado | Estado recorrente FP32 |

- **Métrica comum de compressão:** `BPB = (loss_nats / ln(2)) * (N_tokens / N_bytes_utf8)`.
- **Teste causal direto obrigatório em `EXP-N2`:** (1) invariância forward de `logits[:, :t+1, :]` ao mutar `x[:, t+1:]`; (2) gradiente identicamente zero em embeddings de entrada futuros `t+1..T-1` para perda avaliada na posição `t`.

---

## 4. Restrições T4 (`sm_75`), RAM Dinâmica Conservadora (`M3-R4`) e Fórmula Única de `MFU_approx` (`M1-R5`, `ACH-11`, `REC-01`)

- **Fatos verificados `(FONTE EXTERNA)`:** Tesla T4 (`sm_75`, Turing, 16 GB GDDR6, `65,0 TFLOPS` FP16 *mixed precision*, `8,1 TFLOPS` FP32); `bfloat16` indisponível na família `7.x`; FlashAttention-2 restrito a Ampere/Ada/Hopper; `PyTorch SDPA` pode recuar para `MATH` e deve ser testado forçadamente em `EXP-N7`.
- **Hipóteses analíticas de VRAM (não medições; overhead `~1,20 GB` é hipótese):** `A-Nano-Subword` ~2,6 GB; `A-Nano-Byte` ~2,1 GB; `A-Small` ~3,0–3,9 GB `(INFERÊNCIA)` `(PENDENTE DE VALIDAÇÃO em EXP-N7)`. Nenhuma projeção de horas/MFU serve de prazo antes de profiling real. A referência `20 * N` (Hoffmann et al., 2022, calibrada em 70M–16B / 5B–500B tokens) é apenas ordem de grandeza informal.

### 4.1 Critério Dinâmico Conservador de CPU RAM (`M3-R4`) `(PROPOSTA)`
No início de cada execução de `EXP-N7`, o script consulta `ram_total_gb` e `ram_available_start_gb` via `psutil.virtual_memory()` e define:
- `reserve_gb = max(1.5, 0.15 * ram_total_gb)` (margem mínima reservada ao SO/kernel/cache).
- **Pré-checagem de ambiente:** se `ram_available_start_gb <= reserve_gb`, aborta antes do treino com `RUNTIME_INSUFFICIENT_FREE_RAM`.
- **Teto conservador obrigatório:** `0 OOM` **E** `ram_delta_peak_gb <= (ram_available_start_gb - reserve_gb)` **E** `ram_used_peak_gb <= min(0.80 * ram_total_gb, ram_total_gb - reserve_gb)`.

### 4.2 Fórmula Única e Inequívoca de `MFU_approx` (`M1-R5`, `REC-01`)
- **Contagem por classe de parâmetro:** `N_total` é a contagem de todos os parâmetros treináveis; `N_rmsnorm = (2 * L + 1) * d_model` para dois RMSNorms por bloco e um RMSNorm final (`4.992` em `A-Nano`; `8.704` em `A-Small`); `N_other_non_matmul_trainable` conta qualquer outro parâmetro treinável que não participe de multiplicação de matrizes (`0` em `A-Nano` e `A-Small`).
- **Parâmetros de multiplicação de matrizes:** `N_matmul_total = N_total - N_rmsnorm - N_other_non_matmul_trainable`. O embedding compartilhado `W_emb` / LM head é contado exatamente uma vez: o gather de entrada custa `0` FLOPs de multiplicação de matrizes, enquanto a projeção de saída do LM head é contada.
- **Numerador oficial (`M1-R5`):** **`FLOPs_step_total = 6 * N_matmul_total * B_eff * T + 6 * L * H * d_head * T^2 * B_eff`**.
- **Nota metodológica de convenção (`REC-01`):** o coeficiente `6` no termo quadrático de atenção (`2` forward triangular inferior + `4` backward) mede **FLOPs úteis da atenção causal sem recomputação**. Caso o backend `SDPA` recaia para `MATH` denso (computando também o triângulo superior mascarado, trabalho bruto `12x`) ou utilize kernel *memory-efficient* com recomputação de `Q*K^T` no backward (~`7x`), `MFU_approx` continua ancorado na mesma convenção de FLOPs úteis (`6x`) para comparabilidade direta entre backends, registrando-se obrigatoriamente o backend efetivo utilizado.
- **Exclusões explícitas (`REC-01`):** `RMSNorm`, rotações `RoPE`, operação elementwise `SiLU(x) * y` do bloco SwiGLU, `softmax`, logsumexp da cross-entropy, cópias de memória e atualização do `AdamW`. Nenhum parâmetro excluído permanece dentro de `N_matmul_total`.
- **Auditoria obrigatória em `EXP-N7`:** reportar `N_total`, `N_rmsnorm`, `N_other_non_matmul_trainable` e `N_matmul_total` separadamente a partir da classificação real dos parâmetros do modelo, reconciliando sua soma com `N_total`.
- **MFU:** **`MFU_approx = (FLOPs_step_total / step_time_seconds) / (Peak_TFLOPS_ref * 1e12)`**, com `Peak_TFLOPS_ref = 65,0` (FP16 AMP) ou `8,1` (FP32) na T4.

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
