# THOTH_M3_MATHEMATICAL_EFFICIENCY_RESEARCH_v0.1 — Pesquisa Matemática para Eficiência Linguística e Computacional em M3

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`)  
**Marco:** `M3` (Preparação Documental — Missão 06)  
**Escopo da pesquisa:** **Exclusivamente interno ao projeto `Thoth.ai`** (Documentos Fundadores, `REV7.1`, Adendo Formal, `THOTH_RESEARCH_INVENTORY_v0.1.1.md`, fundamentos matemáticos de `M2-B` e medições reais de `DEV6`, `DEV8` e `DEV9`). **Zero mistura com outros projetos.**  
**Regra epistêmica vinculante:** Nenhuma `Hipótese experimental` ou `Proposta ainda não validada` entra no baseline de M3 sem experimento comparativo controlado contra o baseline `Thoth-GPT-Modern` (`DEV6`) e autorização expressa do responsável.

---

## 1. Ponte Científica Entre M2-A (`DEV6`), M2-B (`DEV9`) e M3

A tese científica fundadora do THOTH.ai (`DOC-F01` / Missão 04 §9) investiga **como aumentar capacidade cognitiva e eficiência linguística sem escalar proporcionalmente parâmetros, tokens e computação**.

- Em **M2-A (`DEV6`)**, demonstramos na Tesla T4 (`sm_75`) que o backbone `Thoth-GPT-Modern` (`10,7M`–`13,8M`) opera com `0` OOM, paridade FP16/FP32 validada e VRAM muito baixa (`0,74`–`1,26 GiB` em `EFFICIENT_ATTENTION`), mas revelou um **gargalo severo de alimentação em CPU (`2` vCPUs)**: `~1,60–1,69 s/step`, limitando `MFU_approx` a `1,12%–1,36%`.
- Em **M2-B (`DEV9`)**, demonstramos em CPU pura que toda a lógica paraconsistente FDE, aritmética racional exata, revisão por `UNDERCUTS`, DAG de slots e identificabilidade finita executam com `0` parâmetros neurais, `0` tokens gerados e `0` divergências contra oráculos de força bruta (`E-01`–`E-05`, `E-10`, `E-11`, `E-14`, `E-15`, `E-17`).
- Em **M3**, o foco é estritamente o **motor neural em PT-BR (`THOTH NEURAL`)**: como aplicar rigor matemático para (a) eliminar o gargalo de I/O e pré-processamento na T4, (b) maximizar a compressão linguística em `BPB` por FLOP e por parâmetro de `10,7M`–`13,8M`, e (c) preparar medições honestas que fundamentarão a futura avaliação integrada `M5`.

---

## 2. Taxonomia Epistêmica das Formulações Matemáticas Relevantes para M3

Cada formulação abaixo é classificada rigorosamente segundo a taxonomia normativa do projeto: **Técnica conhecida**, **Resultado demonstrado**, **Hipótese experimental** ou **Proposta ainda não validada**.

| ID | Formulação / Mecanismo | Classificação Epistêmica | Origem Interna (`Thoth.ai`) | Papel em M3 (Baseline vs. Ablação vs. Excluída) |
|---|---|---|---|---|
| **M3-M01** | **Weight Tying (`W_lm = W_emb^T`) + Inicialização Escalada (`Normal(0, 0.02)` e projeções residuais `1 / sqrt(2 * L)`) + RMSNorm/RoPE em FP32 + SwiGLU sem bias** | **Técnica conhecida** + **Resultado demonstrado** *(validado em `EXP-N1`, `EXP-N2`, `EXP-N6a` na T4 em `DEV6`)* | `THOTH_NEURAL_DESIGN_v0.7.md`, `DEV6` | **Baseline obrigatório de M3** (reduz `3,15M` parâmetros redundantes em `A-Nano-Subword` e estabiliza variância de ativações em FP16 AMP). |
| **M3-M02** | **Contabilidade exata de FLOPs úteis causais (`N_matmul_total` excluindo `RMSNorm` e `SiLU(x)*y`) e guarda ativa de RAM (`F-09`)** | **Resultado demonstrado** *(validado em `DEV6` `EXP-N7` e `17/17` regressões `F-09`)* | `THOTH_NEURAL_DESIGN_v0.7.md` §4, `DEV6` | **Baseline obrigatório de M3** (evita subestimação/superestimação de MFU e protege contra OOM de host RAM no Colab). |
| **M3-M03** | **Armazenamento contíguo pré-tokenizado em shards binários (`uint16` para `V <= 65.535`) acessados por `mmap` + empacotamento determinístico sem padding desperdiçado (document-boundary packing com `<EOS>`)** | **Técnica conhecida** *(engenharia de sistemas de treino)* + **Hipótese experimental** *(magnitude real do ganho de `tokens/s` e `MFU_approx` na T4 ainda não medida no THOTH.ai)* | Diagnóstico de gargalo `DEV6` §6.2 (`1,12%–1,36%` MFU) | **Baseline de engenharia de dados de M3** — ganho medido empiricamente em ablação `M3-ABL-IO` antes de qualquer declaração de speedup. |
| **M3-M04** | **Métrica comum de teoria da informação **BPB** (`(loss_nats / ln 2) * (N_tokens / N_bytes_utf8)`) + pareamento por quantis de bytes (`D-010`)** | **Técnica conhecida** *(teoria da informação / codificação aritmética)* | `THOTH_NEURAL_DESIGN_v0.7.md` §3, `D-010` | **Baseline obrigatório de avaliação em M3** (única métrica matematicamente comparável entre `V = 8.192` e `V = 260`). |
| **M3-M05** | **Segmentação subword probabilística Unigram LM (Kudo, 2018) vs. Byte-Level BPE em PT-BR com mesmo `V = 8.192`** | **Técnica conhecida** + **Hipótese experimental** *(ganho real de BPB/compressão em PT-BR nesta escala `1M–5M` ainda não demonstrado)* | `THOTH_M3_TOKENIZER_RESEARCH_v0.1.md` | **Ablação controlada `M3-ABL-TOK` (fora do baseline até validação comparativa em `val` BPB)**. |
| **M3-M06** | **Curriculização determinística por comprimento/entropia (janelas curtas `T=256` -> `T=512` no piloto ou mistura estratificada por domínio `Legislação/SciELO/Literatura`)** | **Hipótese experimental** *(estabilidade e ganho de convergência em `1M–5M` tokens não demonstrados)* | Planejamento científico M3 | **Ablação opcional pós-baseline `M3-ABL-CUR`** — nunca entra no baseline `EXP-N3` sem comparação controlada contra mistura uniforme fixa. |
| **M3-M07** | **Atenção com máscara de fronteira de documento (*document-level causal masking* dentro de sequências empacotadas)** | **Técnica conhecida** + **Hipótese experimental** *(redução de contaminação de gradiente entre documentos não relacionados vs. custo de kernel `SDPA` na T4 `sm_75` ainda não medido)* | Derivada de `M3-M03` + restrição `sm_75` (`DEV6`) | **Ablação controlada `M3-ABL-DOCMASK`** — medir impacto em `BPB` e verificar compatibilidade real com `EFFICIENT_ATTENTION` na T4 (sem fallback silencioso para `MATH`). |
| **M3-M08** | **Z-loss auxiliar sobre `logsumexp` dos logits (`1e-4 * mean(log Z)^2`) para estabilidade de treinamento em FP16 AMP** | **Técnica conhecida** *(PaLM / estabilização de softmax)* + **Hipótese experimental** *(necessidade em `A-Nano` PT-BR real ainda não verificada)* | Derivada de `EXP-N6b` (`D-011`) | **Condicional (inativa no baseline)** — só ativada em ablação controlada se `EXP-N6b` apresentar instabilidade de `grad_scale` ou `loss spikes` em texto PT-BR real. |
| **M3-M09** | **Externalização de fatos/inferência para `M2-B` (`E-13`, `E-14`) reduzindo necessidade de memorização paramétrica no motor neural** | **Hipótese experimental** *(correção simbólica demonstrada em `DEV9`; economia de tokens/parâmetros em sistema integrado **ainda não medida**)* | `THOTH_RESEARCH_INVENTORY_v0.1.1.md` (`E-13`, `E-14`) | **FORA DE M3 — avaliação integrada estritamente em `M5`** (M3 mede apenas o pilar neural puro, preservando `D-018`). |
| **M3-M10** | **Arquiteturas alternativas (`Thoth-SSM / Mamba`, `Thoth-Griffin-Lite / RG-LRU`), quantização de treino `INT8/FP8`, ou otimizadores não-AdamW (`Muon`/`Lion`/`Shampoo`)** | **Proposta ainda não validada** *(no hardware T4 `sm_75` do projeto)* | `THOTH_NEURAL_DESIGN_v0.7.md` §3 | **EXCLUÍDAS DO BASELINE M3** (`sm_75` não possui suporte nativo FP8; `Mamba` descartado por build CUDA frágil; `Griffin-Lite` adiado). |

---

## 3. Disciplina Contra Alegações Prematuras

1. **Zero reivindicação prévia de speedup ou ganho de BPB:** qualquer ganho de `M3-M03` (pipeline binário `mmap`), `M3-M05` (Unigram vs. BPE) ou `M3-M07` (máscara por documento) só será declarado **após execução real na T4 e comparação pareada sob mesma seed e mesmos splits**.
2. **Separação de complexidade teórica vs. gargalo real de hardware:** na Tesla T4 (`65,0 TFLOPS` FP16, `320 GB/s` largura de banda GDDR6, `2` vCPUs no Colab), modelos de `10,7M`–`13,8M` parâmetros com `B_eff = 32` e `T = 512` são frequentemente **limitados por latência de lançamento de kernel, largura de banda de memória ou preparação de batch em CPU**, e não por FLOPs puros. O plano de computação de M3 mede explicitamente `t_data_ms`, `t_fwd_bwd_ms` e `t_opt_ms` por passo para diagnosticar o gargalo real sem suposições.
3. **Preservação integral das frentes de pesquisa de `M2-B` (`E-06`, `E-09`, `E-16`, `E-18`, `E-20`):** permanecem documentadas como frentes futuras separadas e **não** interferem no código de `M2-B` (`0.7.0.dev9`) nem no escopo neural de `M3`.
