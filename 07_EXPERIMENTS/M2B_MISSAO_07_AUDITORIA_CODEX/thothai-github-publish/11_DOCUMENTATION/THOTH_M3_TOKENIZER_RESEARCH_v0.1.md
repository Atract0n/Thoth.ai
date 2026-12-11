# THOTH_M3_TOKENIZER_RESEARCH_v0.1 — Pesquisa de Tokenizador Próprio em PT-BR e Comparação Controlada `A-Nano-Subword` vs. `A-Nano-Byte`

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`)  
**Marco:** `M3` (Preparação Documental — Missão 06)  
**Baseline preservado:** `0.7.0.dev9` / `M2-A 0.7.0.dev6` (`A-Nano-Subword V=8.192` e `A-Nano-Byte V=260`)  
**Regra anti-vazamento:** O tokenizador subword próprio deve ser treinado **exclusivamente sobre o `train` split congelado** — zero bytes de `val` ou `test` podem influenciar contagens de frequência ou merges.

---

## 1. Motivação Científica para Tokenizador Próprio em PT-BR

Tokenizadores de LLMs comerciais (treinados majoritariamente em inglês) fragmentam excessivamente a morfologia flexional do português brasileiro (sufixos verbais `-aram`, `-emos`, `-ando`, `-mente`, `-ção`, `-ções`, artigos contraídos `pelo`, `naquela`, e acentuação UTF-8 multibyte `ã, ç, é, ô`), inflando a taxa de tokens por palavra e desperdiçando contexto efetivo.

No THOTH.ai, dispomos de duas arquiteturas irmãs com **backbone não-embedding rigorosamente idêntico** (`10.622.720` parâmetros não-embedding medidos em `EXP-N1`):

1. **`A-Nano-Subword` (`V = 8.192`):** 4 tokens especiais (`<PAD>=0, <BOS>=1, <EOS>=2, <UNK>=3`) + `256` tokens de byte fallback UTF-8 (`4..259`, garantindo **0% de `<UNK>`** em qualquer sequência UTF-8 válida) + `7.932` merges aprendidos exclusivamente no `train` split PT-BR.
2. **`A-Nano-Byte` (`V = 260`):** 4 tokens especiais (`0..3`) + `256` bytes UTF-8 brutos (`4..259`), zero vocabulário treinado, zero merges, invariante a domínio e a ortografia.

---

## 2. Desenho do Tokenizador Subword Próprio (Sem Dependência de Modelos Externos)

### 2.1 Candidatos de Algoritmo de Tokenização Subword (Avaliados em CPU Pura sobre `train`)

| Algoritmo | Propriedades em PT-BR | Implementação / Reprodutibilidade | Status no Planejamento M3 |
|---|---|---|---|
| **Byte-Level BPE (Baseline primário M3)** | Determinístico, simples, sem `<UNK>` via alfabeto base de 256 bytes UTF-8, sem normalização destrutiva de caixa/acentos, reversível byte a byte (`decode(encode(x)) == x`). | Implementação própria auditável em Python/Cython ou biblioteca permissiva (`tokenizers` Apache-2.0, sujeita a auditoria de licença) com seed/empate lexicográfico determinístico. | **Baseline primário de M3 (`V = 8.192`)** |
| **Unigram LM (Kudo, 2018) com byte-fallback (Ablação controlada `TOK-ABL-01`)** | Hipótese de melhor segmentação morfológica em línguas flexionais (PT-BR) por otimização probabilística EM de subpalavras em vez de fusão gulosa por frequência. | Comparado apenas em ablação controlada sobre o mesmo `train` split e mesmo `V = 8.192`, avaliado em **BPB** no `val` split. | **Hipótese experimental** *(não substitui BPE sem ganho comprovado em BPB)* |

### 2.2 Invariantes Obrigatórios do Tokenizador Próprio

1. **Reversibilidade exata UTF-8 (`INV-TOK-01`):** para 100% dos documentos válidos UTF-8 NFC em `train` e `val`, `decode(encode(text)) == text` byte a byte.
2. **Zero `<UNK>` em UTF-8 válido (`INV-TOK-02`):** graças aos 256 tokens base de byte, nenhuma palavra rara, sigla técnica, símbolo jurídico ou caractere acentuado gera `<UNK>`.
3. **Pré-tokenização consciente de pontuação e dígitos (`INV-TOK-03`):** regex de pré-tokenização que separa espaços, pontuação e grupos curtos de dígitos (evitando fusões espúrias entre números distintos e palavras adjacentes) sem destruir espaços ou quebras de linha.
4. **Treinamento isolado no `train` split (`INV-TOK-04`):** hash SHA-256 do artefato `tokenizer_ptbr_v8192.json` vinculado ao hash do `train` split; verificação automatizada de zero leitura de `val`/`test`.

---

## 3. Protocolo de Comparação Controlada: `A-Nano-Subword` vs. `A-Nano-Byte`

**Regra fundamental (`D-010` / `THOTH_NEURAL_DESIGN_v0.7.md`):** **jamais** comparar perplexidade (`PPL = exp(loss)`) diretamente entre vocabulários distintos (`V = 8.192` vs. `V = 260`), pois a entropia por token depende da granularidade do tokenizador. Toda comparação entre sistemas de tokenização usa **BPB (*Bits Per Byte*)** sobre os **mesmos bytes UTF-8 brutos**:

`BPB = (loss_nats / ln(2)) * (N_tokens / N_bytes_utf8)`

### 3.1 Pareamento Justo de Contexto e Orçamento Computacional

Seja `r = N_bytes_utf8 / N_tokens` a taxa média de compressão do tokenizador subword medida no `train` split PT-BR (tipicamente esperada na faixa de `3,0` a `4,2` bytes/token para `V = 8.192` em PT-BR — **valor a medir empiricamente, não assumir**):

| Dimensão de Comparação | `A-Nano-Subword` (`V = 8.192`) | `A-Nano-Byte` (`V = 260`) | Critério de Justiça |
|---|---|---|---|
| **Backbone não-embedding** | `10.622.720` parâmetros | `10.622.720` parâmetros | **Idêntico** |
| **Delta de embeddings (reportado explicitamente)** | `3.145.728` (`22,8%` do total) | `99.840` (`0,9%` do total) | Delta de `+3.045.888` parâmetros sempre declarado |
| **Janela em tokens (Piloto M3 `EXP-N3`)** | `T_sub = 512` tokens (`~512 * r` bytes médios) | `T_byte = 512` bytes (regime de mesma FLOPs/passo) **E** ensaio pareado de contexto `T_byte_matched = min(1024, round(r * T_sub_matched))` | Separa comparação em **orçamento de FLOPs/wall-clock igual** vs. **contexto médio em bytes igual** (`EXP-N8` completo em M4) |
| **Quantis de bytes obrigatórios** | `min, p10, p50, média, p90, max` de bytes por janela e por batch | `min, p10, p50, média, p90, max` (constante `= T_byte` em byte-level) | Elimina viés de distribuição assimétrica de comprimentos |
| **Métricas obrigatórias** | `BPB`, `loss_nats`, `tokens/s`, **`bytes/s`**, `ms/step`, `MFU_approx`, `VRAM`, `RAM` | `BPB`, `loss_nats`, `tokens/s`, **`bytes/s`**, `ms/step`, `MFU_approx`, `VRAM`, `RAM` | **`bytes/s` + `BPB`** medem eficiência linguística real por segundo de GPU |

### 3.2 Métricas de Compressão e Eficiência de Representação (Avaliadas Antes do Treino)

Antes de gastar 1 segundo de GPU, o tokenizador subword PT-BR será auditado em CPU sobre o `val` split com as seguintes métricas diagnósticas:
1. **Taxa de compressão (`bytes/token`):** quantis `p10, p50, média, p90` por domínio (`Legislação`, `SciELO`, `Domínio Público`).
2. **Fertilidade morfológica (`tokens/palavra`):** número médio de tokens por palavra PT-BR, com recorte específico para palavras acentuadas vs. não acentuadas.
3. **Taxa de utilização do vocabulário (`active_vocab_ratio`):** fração dos `8.192` tokens efetivamente observada no `train` e no `val` split (detectando tokens mortos que desperdiçam capacidade de embedding em um modelo de `13,8M` parâmetros).
4. **Custo de fronteira UTF-8 multibyte:** taxa de caracteres acentuados (`ã, ç, é, ó, ...`) representados como token inteiro/subpalavra vs. divididos em 2 bytes UTF-8 crus.

---

## 4. Critério de Decisão Entre Variantes ao Final de M3

M3 **não** descarta prematuramente `A-Nano-Byte`: ambas as variantes executam o piloto controlado e fornecem evidência empírica (`BPB` no `val` split, `bytes/s` na T4, estabilidade FP16 e curva de convergência). A decisão formal de arquitetura e escala (`A-Nano-Subword` vs. `A-Nano-Byte` vs. `A-Small`) ocorre apenas em **`M4` (`EXP-N8` com 3 seeds + `EXP-N5` no `test` split congelado)**.
