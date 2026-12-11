# THOTH_M3_PLANNING_SPEC_v0.1-draft — Especificação de Planejamento Científico e Técnico do Marco M3

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`)  
**Marco planejado:** **M3** — Governança de Corpus PT-BR, Tokenizador Próprio, Pipeline de Dados Otimizado para T4 e Treinamento Piloto (`1M`–`5M` tokens) a partir de Pesos Aleatórios  
**Baseline de entrada obrigatório:** `0.7.0.dev9` (preservando `M2-A` `0.7.0.dev6` e `M1.2` `0.7.0.dev3` intactos)  
**Versão contratual vigente:** `0.7.0-draft` *(preservada sem congelamento automático)*  
**Status:** **RASCUNHO DE PLANEJAMENTO — ZERO CORPUS BAIXADO — ZERO TREINAMENTO EXECUTADO — ZERO GPU CONSUMIDA**  
**Data:** 09/12/2026  
**Localização oficial:** `11_DOCUMENTATION/THOTH_M3_PLANNING_SPEC_v0.1-draft.md`

---

## 1. Objetivo Científico e Fronteira Estrita de M3

O Marco **M3** tem como objetivo ensinar **português brasileiro (PT-BR)** ao núcleo neural próprio do THOTH.ai (`Thoth-GPT-Modern`, `A-Nano-Subword` e `A-Nano-Byte`) **estritamente a partir de pesos inicializados aleatoriamente** (`D-003`), sob governança jurídica e LGPD auditável por item (`D-008 + D-019 + D-020`), em escala piloto controlada de **1 milhão a 5 milhões de tokens**.

### 1.1 O Que M3 Faz (Escopo Autorizado Após Aprovação Futura)

1. **Auditoria jurídica e LGPD pré-ingestão:** definição de manifesto aprovado por item/documento antes de qualquer download (`THOTH_M3_DATA_GOVERNANCE_v0.1.md`).
2. **Construção de tokenizador próprio em PT-BR:** treinamento exclusivamente no `train` split congelado (zero vazamento de `val`/`test`), com avaliação comparativa rigorosa entre `A-Nano-Subword` (`V = 8.192`) e `A-Nano-Byte` (`V = 260`) via métrica comum **BPB** (*Bits Per Byte*) (`THOTH_M3_TOKENIZER_RESEARCH_v0.1.md`).
3. **Eliminação do gargalo de alimentação de dados observado na T4 (`DEV6`):** substituição do gerador sintético em CPU por pré-tokenização offline em shards binários (`memmap` / `uint16`), prefetch assíncrono e controle estrito de RAM (`F-09`) (`THOTH_M3_TRAINING_AND_COMPUTE_PLAN_v0.1.md`).
4. **Execução do piloto controlado (`1M`–`5M` tokens):** execução dos protocolos `EXP-N3`, `EXP-N4` (retomada atômica via Drive) e `EXP-N6b` (estabilidade FP16 AMP em texto real PT-BR), além de ablações controladas das hipóteses matemáticas aplicáveis (`THOTH_M3_EXPERIMENT_MATRIX_v0.1.md`).
5. **Avaliação rigorosa de generalização, memorização e contaminação:** auditoria de duplicação exata e quase-duplicação documental (MinHash/SimHash) + n-gramas entre `train`, `val` e `test` (mantendo `test` selado para avaliação única em `M4`/`EXP-N5`).

### 1.2 O Que M3 Explicitamente NÃO Faz (Limites Inegociáveis)

- **ZERO importação de pesos pré-treinados** (`D-003`), destilação de LLMs externos ou fine-tuning de modelos de terceiros.
- **ZERO acoplamento com `thoth_cognitive` ou `thoth_adapter`** (conforme `D-018`, `M3` atua exclusivamente sobre `THOTH NEURAL`; integração pertence a `M5`).
- **ZERO alegação de fluência comercial, factualidade confiável ou raciocínio multi-passo** em um piloto de `10,7M`–`13,8M` parâmetros e `1M`–`5M` tokens.
- **ZERO promoção de checkpoints para `10_CHECKPOINTS_RELEASES/releases/`** (restrito a `staging/` sob `D-021`; promoção somente após auditoria `M6`).
- **ZERO incorporação de hipóteses matemáticas não validadas** ao baseline de treino sem experimento comparativo controlado e aprovação explícita.

---

## 2. Pré-Requisitos e Portões Obrigatórios Antes de Qualquer Execução

| Portão | Descrição | Status Atual |
|---|---|---|
| **G-M3-01 (Encerramento M2-A & M2-B)** | `M2-A` (`0.7.0.dev6`) e `M2-B` (`0.7.0.dev9`) formalmente encerrados e preservados. | **ATENDIDO** |
| **G-M3-02 (Auditoria do Planejamento M3)** | Revisão independente pelo ChatGPT dos documentos `THOTH_M3_*_v0.1` sem bloqueadores abertos. | **PENDENTE** |
| **G-M3-03 (Gate Jurídico `D-008 + D-019 + D-020`)** | Deliberação formal e expressa do responsável aprovando: (i) licença própria `D-019` (privado/proprietário mantido), (ii) lista fechada de fontes licenciadas por item (`D-008`), e (iii) protocolo LGPD/PII (`D-020`). | **BLOQUEANTE — PENDENTE** |
| **G-M3-04 (Autorização de Implementação e Créditos GPU)** | Autorização expressa do responsável para implementar código M3 em workspace isolado (`_M3_WORKSPACE/`) e consumir orçamento teto de créditos Colab Pro T4. | **BLOQUEANTE — PENDENTE** |

---

## 3. Arquitetura de Referência Preservada de M2-A (`0.7.0.dev6`)

O baseline neural de M3 reutiliza **sem alterações arquiteturais não autorizadas** as duas variantes validadas em `M2-A` (`0.7.0.dev6`), com o mesmo backbone `Thoth-GPT-Modern` (`d_model=384, n_layers=6, n_heads=6, n_kv_heads=2, d_ff=1024`, RMSNorm FP32, RoPE FP32, SwiGLU sem bias, weight tying `W_lm = W_emb^T`, FP16 AMP + `GradScaler`, AdamW `beta1=0.9, beta2=0.95, wd=0.1` excluindo 1D/embeddings):

| Variante | Vocabulário (`V`) | Parâmetros Totais (`N_total`) | Parâmetros Não-Embedding (`N_non_emb`) | `N_rmsnorm` | `N_matmul_total` |
|---|---:|---:|---:|---:|---:|
| **`A-Nano-Subword`** | `8.192` *(BPE/Unigram próprio PT-BR treinado no `train` split)* | `13.768.448` *(medido T4 `EXP-N1`)* | `10.622.720` | `4.992` | `13.763.456` |
| **`A-Nano-Byte`** | `260` *(4 especiais + 256 bytes UTF-8 exatos)* | `10.722.560` *(medido T4 `EXP-N1`)* | `10.622.720` | `4.992` | `10.717.568` |

*Nota de rastreabilidade:* A diferença exata de `896` parâmetros entre a estimativa analítica REV7 (`13.767.552` / `10.721.664`) e a contagem real medida em `EXP-N1` (`13.768.448` / `10.722.560`, já auditada e aceita em `DEV6` com `n_kv_heads=2`) será reconciliada formalmente no código M3 sem alterar os pesos ou a topologia aprovada. A variante `A-Small` (`~31,99M`) permanece estritamente fora de M3 (condicional à decisão empírica de `M4`).

---

## 4. Mapa Documental Consolidado da Preparação de M3

| Documento (`11_DOCUMENTATION/`) | Papel no Planejamento M3 |
|---|---|
| `THOTH_M2B_TECHNICAL_CLOSURE_RECORD_v1.0.md` | Encerramento formal de M2-B (`0.7.0.dev9`) e transição governada para M3. |
| `THOTH_M3_PLANNING_SPEC_v0.1-draft.md` | Especificação mestre, escopo, portões e arquitetura de referência de M3. |
| `THOTH_M3_DATA_GOVERNANCE_v0.1.md` | Seleção jurídica de corpora PT-BR, direitos autorais, LGPD, PII e gate `D-008 + D-019 + D-020`. |
| `THOTH_M3_TOKENIZER_RESEARCH_v0.1.md` | Construção de tokenizador próprio PT-BR, comparação `A-Nano-Subword` vs `A-Nano-Byte`, compressão e BPB. |
| `THOTH_M3_MATHEMATICAL_EFFICIENCY_RESEARCH_v0.1.md` | Formulações matemáticas internas ao THOTH.ai para eficiência linguística e computacional em M3 (taxonomia rigorosa). |
| `THOTH_M3_TRAINING_AND_COMPUTE_PLAN_v0.1.md` | Remoção do gargalo de dados na T4, pré-processamento, piloto `1M`–`5M` tokens, orçamento RAM/VRAM/Colab e checkpoints. |
| `THOTH_M3_EXPERIMENT_MATRIX_v0.1.md` | Matriz completa de rastreabilidade (`EXP-N3`, `EXP-N4`, `EXP-N6b`, ablações M3, generalização/memorização/contaminação e critérios de parada). |
| `THOTH_M3_IMPLEMENTATION_ROADMAP_v0.1.md` | Fases sequenciais `M3-F0` a `M3-F6` com portões de aprovação objetivos. |
| `THOTH_M3_PREP_SHA256_MANIFEST_v0.1.md` | Manifesto criptográfico SHA-256 de todos os documentos da Missão 06. |
