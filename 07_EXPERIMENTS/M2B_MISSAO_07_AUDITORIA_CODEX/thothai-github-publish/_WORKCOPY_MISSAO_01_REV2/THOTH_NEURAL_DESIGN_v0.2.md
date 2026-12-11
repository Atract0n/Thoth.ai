# THOTH_NEURAL_DESIGN_v0.2 — Desenho Neural Revisado, Hipóteses T4 e Governança de Dados

**Projeto:** THOTH.ai  
**Componente:** Pilar A — `THOTH NEURAL` (modelo estatístico puro; **sem** adaptador estruturado acoplado)  
**Versão:** 0.2 (Proposta revisada pós-Parecer Independente v0.1 — **não aprovada; sem código implementado**)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV2/THOTH_NEURAL_DESIGN_v0.2.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/THOTH_NEURAL_DESIGN_v0.1.md` `(FATO DA PASTA)`

> **Restrição inegociável `(FATO DA PASTA: Carta §2, D-003)`:** todos os pesos treináveis iniciam aleatoriamente sob `seed` controlada pelo projeto. É proibido importar pesos de LLMs pré-treinados para o núcleo neural.

---

## 1. Registro de Alterações (`v0.1` → `v0.2`)

| Item do Parecer | Mudança Realizada em `v0.2` | Justificativa |
|---|---|---|
| **§5.1** | Contagens de `A-Nano` (13.767.552) e `A-Small` (31.990.272) explicitadas como **cálculos analíticos pendentes de teste automatizado no código**. | Sem código/script no pacote, contagem não é considerada reproduzida. |
| **§5.3** | Removida a presunção de que `PyTorch SDPA` executará CUTLASS *Memory-Efficient* na T4 sem fallback; exigido teste de elegibilidade e backend forçado em `EXP-N7`. | Documentação PyTorch alerta que kernels fundidos podem cair silenciosamente para backend matemático conforme build/dtype/máscara. |
| **§5.4** | Removidas as projeções de MFU (20%–35%) e tempo de treino (0,3–2,8 h) como base de orçamento/prazo; `1,20 GB` de overhead marcado como **hipótese**, não constante da T4. | Exige profiling empírico de 100–500 passos com modelo e dataloader reais antes de extrapolar durações. |
| **§5.5** | Regra Chinchilla ($20N$) rebaixada a mera referência qualitativa de ordem de grandeza; removida como requisito de 275M/640M tokens. | Hoffmann et al. (2022) calibraram entre ~70M e >16B parâmetros (5B–500B tokens), fora do regime de 13,8M/32M em corpora pequenos. |
| **§5.6** | **Ablação de tokenização corrigida:** substituído `A-Byte (23,73M)` por **`A-Nano-Byte` (10.721.664 total / mesmos 10.621.824 não-emb de `A-Nano-Subword`)**. | Eliminar confundimento de tamanho de backbone na comparação Subword vs. Byte-Level (`EXP-N8`). |
| **§6.1–§6.5** | Endurecido o **bloqueio total de download de corpus** até `D-008` e `D-019`, detalhando restrições jurídicas de `ODC-By 1.0`, Carolina (`CC BY-NC-SA 4.0`), Wikipédia (`CC BY-SA 4.0`), Lei 9.610/98 vs. LGPD e verificação por artigo no SciELO. | Evitar uso não autorizado de textos protegidos ou dados pessoais; este documento não constitui aconselhamento jurídico. |
| **§8.5** | Removida qualquer menção ao Adaptador Estruturado como responsabilidade interna de `THOTH NEURAL`. | `THOTH NEURAL` emite apenas texto/tokens/logprobs (`NeuralProposal`); a extração estruturada pertence ao componente independente `thoth.adapter@0.2.0`. |

---

## 2. Escopo Realista e Limites Declarados

O primeiro ciclo neural segue a sequência cautelosa da Seção 11/13 do Parecer `(PROPOSTA)`:
1. **Marco `M2-A` (Smoke sintético — zero corpus real):** construir `A-Nano`, verificar contagem exata de parâmetros por teste automatizado, executar `init`, `forward`, `backward`, `overfit` em micro-lote sintético e **profiling real na T4** (backend `SDPA`, VRAM, RAM, `tokens/s`).
2. **Marco `M3` (Piloto curto — somente após aprovação de `D-008` e `D-019`):** executar piloto de **1M–5M tokens** em corpus licenciado por item e medir perda, throughput, VRAM, RAM e tempo real.
3. **Marco `M4` (Decisão de escala baseada em medição):** somente com as medições empíricas de `M3`, decidir se `A-Small` é justificável e qual orçamento de tokens/épocas adotar.

**Limites explícitos `(INFERÊNCIA)`:** um modelo de 10M–32M treinado do zero na T4 pode validar engenharia de pipeline, estabilidade numérica e padrões linguísticos locais; **não** demonstra factualidade confiável, raciocínio multi-passo, extração estruturada autônoma nem competência comparável a LLMs comerciais.

---

## 3. Comparação de Arquiteturas Candidatas (Com Ablação de Mesmo Backbone)

### 3.1 Diagrama Estrutural das Candidatas `(PROPOSTA)`

```mermaid
flowchart LR
    subgraph A["Candidata A (Baseline Recomendada): Thoth-GPT-Modern"]
        direction TB
        A0["Tokens (B, T) -> Embedding (tied)"] --> A1["Bloco Transformer x L"]
        subgraph AB["Bloco A (Pre-Norm)"]
            direction TB
            AN1["RMSNorm (FP32)"] --> ATT["Causal MHA/GQA + RoPE (FP32) + PyTorch SDPA (testar backend real)"]
            ATT --> AR1["Residual +"]
            AR1 --> AN2["RMSNorm (FP32)"] --> FFN["SwiGLU FFN (3 projeções sem bias)"]
            FFN --> AR2["Residual +"]
        end
        A1 --> AF["RMSNorm Final (FP32) -> LM Head (tied) -> Logits FP32"]
    end

    subgraph B["Candidata B (Descartada p/ v0.1): Thoth-SSM (Mamba)"]
        direction TB
        B0["Tokens -> Embedding"] --> B1["Blocos Selective SSM (CUDA sm_75 customizado — alto risco em Colab)"] --> BF["LM Head"]
    end

    subgraph C["Candidata C (Futura Fase 5): Thoth-Griffin-Lite"]
        direction TB
        C0["Tokens -> Embedding"] --> C1["RG-LRU + Local Attention (requer kernel fundido para eficiência)"] --> CF["LM Head"]
    end
```

### 3.2 Tabela Comparativa de Configurações (Cálculos Analíticos Pendentes de Teste de Código)

Todas as contagens assumem embeddings compartilhados com a cabeça de saída (*weight tying*, $W_{\text{lm}} = W_{\text{emb}}^\top$) e projeções lineares sem bias. **Nenhuma contagem abaixo está ainda reproduzida em código executável `(PENDENTE DE VALIDAÇÃO em M2-A)`.**

| Parâmetro / Atributo | **`A-Nano-Subword`** *(Smoke M2-A / Ablação)* | **`A-Nano-Byte`** *(Ablação Mesmo Backbone)* | **`A-Small`** *(Candidato M4 — pós-piloto)* | **`B-SSM-Small`** *(Descartado v0.1)* | **`C-Griffin-Lite`** *(Adiado Fase 5)* |
|---|---|---|---|---|---|
| **Família** | Transformer Decoder-Only (`Thoth-GPT-Modern`) | Transformer Decoder-Only (backbone idêntico a `A-Nano-Subword`) | Transformer Decoder-Only (GQA 8/4) | Mamba Selective SSM (Gu & Dao, 2023) | 6 RG-LRU + 3 Local Attn (De et al., 2024) |
| **Parâm. Totais ($N$) `(INFERÊNCIA)`** | **13.767.552** *(13,77M)* | **10.721.664** *(10,72M)* | **31.990.272** *(31,99M)* | ~35.512.832 *(35,51M)* | ~38.101.504 *(38,10M)* |
| **Parâm. Não-Embedding** | **10.621.824** *(idêntico)* | **10.621.824** *(idêntico)* | 23.601.664 | ~27.124.224 | ~29.712.896 |
| **Parâm. Embedding** | 3.145.728 *(22,8%)* | 99.840 *(0,9%)* | 8.388.608 *(26,2%)* | 8.388.608 *(23,6%)* | 8.388.608 *(22,0%)* |
| **Dimensões ($d / L / H / H_{\text{kv}} / d_{\text{ff}}$)** | `384 / 6 / 6 / 6 / 1024` | **`384 / 6 / 6 / 6 / 1024`** | `512 / 8 / 8 / 4 / 1408` | `512 / 16` ($E=2, d_s=16$) | `512 / 9` (6+3) / `1408` |
| **Vocabulário ($V$) / Contexto ($T$)** | Subword $V=8.192$, $T=512$ | UTF-8 Byte $V=260$, $T=1024$ *(ou pareado em chars)* | Subword $V=16.384$, $T=512\text{–}1024$ | Subword $V=16.384$, $T=512$ | Subword $V=16.384$, $T=512$ |
| **Otimizador / Perda / Init** | AdamW ($\beta_1=0.9, \beta_2=0.95, wd=0.1$ sem 1D/emb), CE FP32, $\mathcal{N}(0,0.02)$ + $1/\sqrt{2L}$ | Idem | Idem | Idem | Idem |
| **Precisão T4 (`sm_75`)** | **FP16 AMP + `GradScaler`** (normas/RoPE/loss/AdamW em FP32) | Idem | Idem | Requer scan seletivo FP32 + extensão CUDA `sm_75` | Requer estado recorrente FP32 |
| **Decisão Recomendada `(PROPOSTA)`** | **Primário M2-A/M3** | **Ablação controlada `EXP-N8`** | **Decidir em M4 após piloto M3** | **Descartado p/ v0.1** (risco compilação Colab) | **Adiado p/ Fase 5** |

**Nota sobre a ablação justa Subword vs. Byte-Level (`EXP-N8`, atendendo §5.6):** `A-Nano-Subword` e `A-Nano-Byte` compartilham exatamente os mesmos **10.621.824 parâmetros de backbone** (`d=384, L=6, H=6, d_ff=1024`). A diferença de `3.045.888` parâmetros provém exclusivamente da matriz de embeddings ($8.192 \times 384$ vs. $260 \times 384$), sendo **explicitamente reportada e controlada** junto com BPB, `bytes/s`, `tokens/s` e FLOPs medidos sob o mesmo corpus bruto e mesmos splits.

---

## 4. Restrições Reais da Tesla T4 (`sm_75`) e Protocolo de Profiling Empírico

### 4.1 Fatos Verificados de Hardware e Framework `(FONTE EXTERNA)`
1. **Tesla T4 (`Compute Capability 7.5`, Turing):** 16 GB GDDR6 (14,56 GB reportados na sessão Colab em 07/12/2026 `(FATO DA PASTA)`), 65 TFLOPS FP16 *mixed precision* e 8,1 TFLOPS FP32 ([NVIDIA Tesla T4](https://www.nvidia.com/en-us/data-center/tesla-t4/)).
2. **`bfloat16` indisponível em hardware na família `7.x`:** conforme o [NVIDIA CUDA Programming Guide — Compute Capabilities](https://docs.nvidia.com/cuda/cuda-programming-guide/05-appendices/compute-capabilities.html), operações nativas BF16 não são suportadas em `sm_75`. Portanto, FP16 AMP + `GradScaler` é a hipótese técnica adequada na T4.
3. **FlashAttention-2:** o repositório oficial [Dao-AILab/flash-attention](https://github.com/Dao-AILab/flash-attention) declara suporte a Ampere/Ada/Hopper (Turing usa projeto separado). Não instalar `flash-attn` no v0.1.
4. **PyTorch `SDPA` não deve ser presumido (§5.3):** a [documentação oficial de `F.scaled_dot_product_attention`](https://docs.pytorch.org/docs/stable/generated/torch.nn.functional.scaled_dot_product_attention.html) alerta que cada kernel fundido tem restrições específicas (dtype, *head_dim*, máscara, *dropout*, build PyTorch/CUDA), podendo recuar silenciosamente para o backend matemático (`MATH`). **Obrigatório em `EXP-N7`:** testar no Colab real forçando `SDPBackend.EFFICIENT_ATTENTION`, registrar se foi elegível ou se houve exceção/fallback e medir impacto em VRAM e throughput `(PENDENTE DE VALIDAÇÃO)`.

### 4.2 Hipóteses Analíticas de VRAM (NÃO Medições) e Remoção de Projeções de Prazo

> **Aviso metodológico (§5.4 e §5.5):** os valores de VRAM abaixo são **hipóteses analíticas aproximadas `(INFERÊNCIA)`**, não medições reais. Em particular, o termo de overhead (`~1,20 GB`) é uma **hipótese exploratória**, não uma constante da T4. **Nenhuma estimativa de MFU ou horas de treino é usada como orçamento ou prazo neste documento** até a execução do profiling real de 100–500 passos (`EXP-N7`) com modelo real, dataloader real e backend `SDPA` confirmado. Da mesma forma, a razão ~20 tokens/parâmetro de Hoffmann et al. (2022, calibrada entre ~70M e >16B parâmetros com 5B–500B tokens) aparece apenas como referência informal, jamais como meta fixa de 275M/640M tokens.

| Configuração | Memória Estática Analítica ($18N$: FP32 master + cache FP16 + grads + AdamW) | Ativações + Logits Analíticos *(hipótese sem fallback MATH)* | Overhead *(hipótese, não constante)* | **Hipótese VRAM Total `(INFERÊNCIA)`** | Status |
|---|---|---|---|---|---|
| **`A-Nano-Subword`** ($13,77\text{M}, V=8\text{k}, T=512, B=16$) | ~236 MB | ~1.161 MB | ~1.229 MB *(hipótese)* | **~2,6 GB** | `(PENDENTE DE VALIDAÇÃO em EXP-N7)` |
| **`A-Nano-Byte`** ($10,72\text{M}, V=260, T=1024, B=8$) | ~184 MB | ~665 MB | ~1.229 MB *(hipótese)* | **~2,1 GB** | `(PENDENTE DE VALIDAÇÃO em EXP-N7)` |
| **`A-Small`** ($31,99\text{M}, V=16\text{k}, T=512, B=16$, sem ckpt) | ~549 MB | ~2.194 MB | ~1.229 MB *(hipótese)* | **~3,9 GB** | `(PENDENTE DE VALIDAÇÃO em M4)` |
| **`A-Small`** ($31,99\text{M}, V=16\text{k}, T=1024, B=8$, com ckpt) | ~549 MB | ~1.234 MB | ~1.229 MB *(hipótese)* | **~3,0 GB** | `(PENDENTE DE VALIDAÇÃO em M4)` |

**Protocolo obrigatório de extrapolação de tempo (`EXP-N7` → `M3`):** (1) rodar 100–500 passos reais com dataloader `uint16 memmap` no SSD local e backend `SDPA` confirmado; (2) medir `tokens/s`, `ms/step`, `max_memory_allocated()`, `max_memory_reserved()` e pico de CPU RAM (`12,67 GB` reportados); (3) extrapolar tempo de piloto com intervalo de incerteza; (4) validar a extrapolação em uma segunda duração real antes de planejar corridas maiores.

---

## 5. Pipeline de Dados, Licenças e Bloqueio LGPD (ZERO DOWNLOAD ANTES DE `D-008` + `D-019`)

> **BLOQUEIO OBRIGATÓRIO (§6 do Parecer):** nenhum dataset deve ser baixado ou ingerido até que `D-008` (política de corpus) e `D-019` (licença própria do THOTH.ai) sejam formalmente decididas pelo responsável, as licenças **por item/documento** sejam verificadas e registradas, e um manifesto de corpus seja aprovado. **Esta documentação não constitui aconselhamento jurídico.**

### 5.1 Análise Crítica de Candidatos e Restrições Jurídicas `(FONTE EXTERNA)`

| Candidato | Origem | Situação Real de Licença / Restrições Verificadas | Status Atual `(PROPOSTA)` |
|---|---|---|---|
| **Atos Oficiais e Legislação Federal BR** | Planalto / Câmara / Senado | [Lei nº 9.610/1998, Art. 8º, IV](https://planalto.gov.br/ccivil_03/leis/l9610.htm) exclui leis, decretos, regulamentos, decisões judiciais e atos oficiais da proteção autoral. **Atenção:** isso **não** elimina deveres de privacidade/LGPD (Lei nº 13.709/2018), segurança ou sensibilidade de dados em decisões judiciais. Filtro regex de PII é apenas uma camada técnica e **não substitui** avaliação de base legal, minimização, retenção e revisão humana. | **BLOQUEADO** até aprovação de recorte estrito (normas gerais sem dados pessoais) + protocolo LGPD (`D-008`, `D-020`). |
| **SciELO Brasil** | `scielo.br` | **Não é um corpus homogêneo sob licença única.** A filtragem para `CC BY 4.0` exige verificação programática **por artigo** tanto nos metadados quanto na licença efetiva do texto completo. | **BLOQUEADO** até aprovação de auditoria por artigo (`D-008`, `D-019`). |
| **Wikipédia PT (`ptwiki`)** | Wikimedia Foundation | Licenciada sob **CC BY-SA 4.0** (+ GFDL). A obrigação de *ShareAlike* para derivações tem implicações jurídicas sobre pesos treinados que **não** devem ser presumidas aqui; incompatível com decisões de licenciamento ainda abertas. | **EM QUARENTENA JURÍDICA** até decisão `D-019` e revisão jurídica. |
| **Corpus Carolina (USP)** | [sites.usp.br/corpuscarolina/corpus/](https://sites.usp.br/corpuscarolina/corpus/) | O cabeçalho do corpus é licenciado sob **`CC BY-NC-SA 4.0`** (não comercial + *ShareAlike*), e **as licenças individuais variam por documento**, devendo ser observadas estritamente. | **BLOQUEADO** até leitura/registro de licença por documento e confirmação de compatibilidade (inclusive comercial/não comercial) com `D-019`. |
| **FineWeb-2 (`por_Latn`)** | [HuggingFaceFW/fineweb-2](https://huggingface.co/datasets/HuggingFaceFW/fineweb-2) | [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/) (seções 2.2 e 2.4) cobre direitos sobre a *base de dados*, **não** os direitos autorais individuais dos textos originais; sujeito ainda aos termos do Common Crawl. | **BLOQUEADO / DESCARTADO PARA v0.1.** |
| **brWaC (UFRGS)** | Wagner Filho et al. (LREC 2018) | Web crawl acadêmico (~2018) sem garantia uniforme de licença individual dos textos nem triagem moderna de LGPD/PII. | **BLOQUEADO / DESCARTADO PARA v0.1.** |

### 5.2 Pipeline Técnico Pós-Aprovação (`M3`) `(PROPOSTA)`
1. **Ingestão por item:** manifesto JSON com `doc_id`, URL, data de captura, licença verificada do documento (SPDX), base legal LGPD e SHA-256 bruto.
2. **Normalização e privacidade:** Unicode `NFC`, remoção de markup corrompido, camada técnica de detecção/redaction de PII + revisão amostral humana + registro de minimização/retenção.
3. **Deduplicação pré-split:** hash exato + MinHash LSH (Lee et al., 2022) **antes** do split.
4. **Split congelado por documento/fonte:** `train` / `val` / `test` (com `test` congelado por SHA-256 antes do treino e **nunca** usado para tuning).
5. **Tokenizador sem vazamento:** treinado exclusivamente no `train` split (com SHA-256 registrado).
6. **Shards locais e checkpoints seguros:** `uint16 memmap` estagiados no SSD local (`/content`); checkpoints salvos atomicamente em disco local + cópia verificada por SHA-256 para `10_CHECKPOINTS_RELEASES` no Drive (incluindo estado do otimizador, `GradScaler`, `scheduler`, cursor de dados e RNG).

---

## 6. Referências Verificadas `(FONTE EXTERNA)`

1. NVIDIA — *Tesla T4 Specifications*: [https://www.nvidia.com/en-us/data-center/tesla-t4/](https://www.nvidia.com/en-us/data-center/tesla-t4/)
2. NVIDIA — *CUDA Programming Guide: Compute Capabilities* (indisponibilidade de BF16 na família 7.x): [https://docs.nvidia.com/cuda/cuda-programming-guide/05-appendices/compute-capabilities.html](https://docs.nvidia.com/cuda/cuda-programming-guide/05-appendices/compute-capabilities.html)
3. PyTorch — *`torch.nn.functional.scaled_dot_product_attention`* (seleção e restrições de backends): [https://docs.pytorch.org/docs/stable/generated/torch.nn.functional.scaled_dot_product_attention.html](https://docs.pytorch.org/docs/stable/generated/torch.nn.functional.scaled_dot_product_attention.html)
4. Dao-AILab — *FlashAttention README* (suporte Ampere/Ada/Hopper; projeto separado para Turing): [https://github.com/Dao-AILab/flash-attention](https://github.com/Dao-AILab/flash-attention)
5. Hoffmann, J. et al. (2022). *An Empirical Analysis of Compute-Optimal Large Language Model Training*. NeurIPS 2022. [Proceedings](https://proceedings.neurips.cc/paper_files/paper/2022/hash/c1e2faff6f588870935f114ebe04a3e5-Abstract.html) | [arXiv:2203.15556](https://arxiv.org/abs/2203.15556)
6. Vaswani, A. et al. (2017) [arXiv:1706.03762](https://arxiv.org/abs/1706.03762); Zhang & Sennrich (2019) [arXiv:1910.07467](https://arxiv.org/abs/1910.07467); Shazeer (2020) [arXiv:2002.05202](https://arxiv.org/abs/2002.05202); Su et al. (2021) [arXiv:2104.09864](https://arxiv.org/abs/2104.09864); Ainslie et al. (2023) [arXiv:2305.13245](https://arxiv.org/abs/2305.13245).
7. Sennrich et al. (2016) [DOI:10.18653/v1/P16-1162](https://doi.org/10.18653/v1/P16-1162); Kudo & Richardson (2018) [DOI:10.18653/v1/D18-2012](https://doi.org/10.18653/v1/D18-2012); Xue et al. (2022) [DOI:10.1162/tacl_a_00461](https://doi.org/10.1162/tacl_a_00461); Lee et al. (2022) [DOI:10.18653/v1/2022.acl-long.577](https://doi.org/10.18653/v1/2022.acl-long.577); Micikevicius et al. (2018) [arXiv:1710.03740](https://arxiv.org/abs/1710.03740); Loshchilov & Hutter (2019) [arXiv:1711.05101](https://arxiv.org/abs/1711.05101); Gu & Dao (2023) [arXiv:2312.00752](https://arxiv.org/abs/2312.00752); De et al. (2024) [arXiv:2402.19427](https://arxiv.org/abs/2402.19427).
8. Open Data Commons — *ODC-By 1.0* (seções 2.2 e 2.4): [https://opendatacommons.org/licenses/by/1-0/](https://opendatacommons.org/licenses/by/1-0/)
9. Hugging Face — *FineWeb2 Dataset Card*: [https://huggingface.co/datasets/HuggingFaceFW/fineweb-2](https://huggingface.co/datasets/HuggingFaceFW/fineweb-2)
10. USP / C4AI — *Corpus Carolina (Download e Termos de Uso)*: [https://sites.usp.br/corpuscarolina/corpus/](https://sites.usp.br/corpuscarolina/corpus/)
11. Brasil — *Lei nº 9.610/1998, Art. 8º, IV*: [https://planalto.gov.br/ccivil_03/leis/l9610.htm](https://planalto.gov.br/ccivil_03/leis/l9610.htm) e *Lei nº 13.709/2018 (LGPD)*.
