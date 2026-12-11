# GEMINI_REVIEW_THOTH_v0.2 — Auditoria Documental, Revisão Pós-Parecer Independente e Matriz de Riscos

**Projeto:** THOTH.ai  
**Missão:** Missão 01 — Revisão v0.2 (incorporando o Parecer de Validação Independente v0.1 de 07/12/2026)  
**Versão:** 0.2 (Proposta revisada — **não aprovada automaticamente; aguarda nova auditoria independente**)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV2/GEMINI_REVIEW_THOTH_v0.2.md`  
**Preserva integralmente sem alteração:**
- Os 3 arquivos `.docx` fundadores em `00_FOUNDATION/` `(FATO DA PASTA)`
- As 12 pastas oficiais vazias `01_RESEARCH/` a `12_BACKUPS/` `(FATO DA PASTA)`
- A primeira proposta completa v0.1 em `_WORKCOPY_MISSAO_01/` `(FATO DA PASTA)`

> **Legenda epistêmica utilizada em todos os entregáveis desta revisão:**
> - `(FATO DA PASTA)`: constatado diretamente nos arquivos da pasta `Thoth.ai`.
> - `(FONTE EXTERNA)`: derivado de literatura científica, documentação oficial de hardware/software ou legislação verificada.
> - `(INFERÊNCIA)`: dedução técnica, matemática ou analítica.
> - `(PROPOSTA)`: recomendação técnica **não aprovada** pelo responsável.
> - `(PENDENTE DE VALIDAÇÃO)`: item que exige aprovação humana, confirmação jurídica/operacional ou medição empírica.

---

## 1. Registro de Alterações em Relação à v0.1 (`GEMINI_REVIEW_THOTH_v0.1.md` → `v0.2`)

Em atendimento ao **Parecer de Validação Independente v0.1 (07/12/2026)** `(FATO DA PASTA: entrada do responsável)`, esta revisão corrige os seguintes pontos sem apagar nem sobrescrever `v0.1`:

| Seção do Parecer | Alteração Realizada em `v0.2` | Justificativa |
|---|---|---|
| **§4.1–§4.7** | Removida qualquer mistura entre semântica FDE e preferência/revisão; removido `NAO_VERIFICADA` como 5º valor lógico; removida equiparação entre JTMS fundamentado, Dung e $O(V+E)$; explicitado que a arquitetura cognitiva v0.1 é composição de técnicas existentes (não nova lógica). | Rigor formal e alinhamento ao recorte enxuto da Seção 13 (regras estritamente positivas em M2-B). |
| **§5.3–§5.6** | `SDPA` CUTLASS na T4 rebaixado de garantia para hipótese sujeita a teste real; removidas projeções de MFU (20%–35%) e horas (0,3–2,8 h) como base de orçamento; regra Chinchilla ($20N$) recontextualizada como referência fora da faixa calibrada (70M–16B). | Evitar extrapolações não medidas antes de profiling empírico real na T4. |
| **§6.1–§6.5** | Endurecida a seção de dados/licenças/LGPD: esclarecidos limites da `ODC-By 1.0` (§§2.2/2.4), cabeçalho `CC BY-NC-SA 4.0` do Carolina, quarentena jurídica da Wikipédia `CC BY-SA 4.0` até `D-019`, limites do Art. 8º IV da Lei 9.610/98 perante a LGPD e verificação por artigo no SciELO. | Impedir ingestão ou promessa de licenciamento não auditado; este documento não constitui aconselhamento jurídico. |
| **§7** | Incluídos riscos de backup SQLite sob modo WAL (`-wal`), proibição de SQLite concorrente no Drive FUSE, limites do modelo de ameaça da cadeia SHA-256, necessidade de semântica formal de rollback e política LGPD da Memória Episódica. | Fechar lacunas operacionais de persistência, integridade e privacidade. |
| **§10–§13** | Incorporada a matriz de validação do Parecer (Princípio / Revisar / Bloquear / Testar) mantendo `D-007` a `D-022` (incluindo `D-019`) explicitamente **PENDENTES**. | Preservar governança estrita antes de qualquer implementação de código. |

---

## 2. Sumário Executivo da Auditoria

A inspeção completa da pasta `Thoth.ai` confirma que o projeto encontra-se exclusivamente em fase documental (Fase 0 e Fase 1): as 13 pastas oficiais (`00_FOUNDATION` a `12_BACKUPS`) possuem 12 diretórios vazios e apenas 3 documentos `.docx` fundadores em `00_FOUNDATION`, todos lidos integralmente via extração OOXML `(FATO DA PASTA)`. Não há código executável (`.py`, `.ipynb`), datasets, tokenizador, banco SQLite, pesos, checkpoints, benchmarks próprios ou arquivo `LICENSE` `(FATO DA PASTA)`.

A proposta v0.1 em `_WORKCOPY_MISSAO_01/` passou por validação independente, que a classificou como **aproveitável como base de trabalho com revisões obrigatórias antes de implementar**. Esta revisão **v0.2** (`_WORKCOPY_MISSAO_01_REV2/`) incorpora integralmente todas as correções exigidas nas Seções 4 a 11 do Parecer, mantendo todas as decisões `D-007` a `D-022` pendentes de aprovação explícita e **nenhum código implementado** nesta etapa `(PROPOSTA)` `(PENDENTE DE VALIDAÇÃO)`.

---

## 3. Inventário Real Verificado da Pasta `Thoth.ai`

### 3.1 Pastas Oficiais (Preservadas Intactas) `(FATO DA PASTA)`
- `00_FOUNDATION`: contém 3 arquivos `.docx` fundadores (hashes verificados integralmente abaixo).
- `01_RESEARCH`, `02_NEURAL_MODEL`, `03_COGNITIVE_ARCHITECTURE`, `04_MEMORY`, `05_DATASETS`, `06_TRAINING`, `07_EXPERIMENTS`, `08_EVALUATION`, `09_INTEGRATION_RUNTIME`, `10_CHECKPOINTS_RELEASES`, `11_DOCUMENTATION`, `12_BACKUPS`: **12 pastas vazias (0 arquivos)**.

### 3.2 Documentos Fundadores Originais (Lidos Integralmente; 0 Ilegíveis) `(FATO DA PASTA)`

| Arquivo em `00_FOUNDATION/` | Bytes | Parágrafos | SHA-256 (Confirmado na Auditoria e no Parecer) | Status |
|---|---:|---:|---|---|
| `THOTH.ai — Carta de Fundação e Plano de Construção v0.1.docx` | 12.059 | 74 | `EFB8D1087F7A3B43BD2C0F549896D7B9863F1FEF99CD96D68B6A8458F90012C9` | Lido integralmente; intacto |
| `THOTH.ai — Especificação Técnica Inicial v0.1.docx` | 12.429 | 87 | `AAA9B6AEE80AD690169BA772B6C18C9407D338AAB34C51FC6D334BE0350BA109` | Lido integralmente; intacto |
| `THOTH.ai — Prompt Mestre para Gemini _ Missão 01.docx` | 16.152 | 115 | `C66C6E8871F75EF0BD87046253CAC9164C3FA85230DC461AE7899FFBA9B2794B` | Lido integralmente; intacto |

### 3.3 Pastas de Cópia de Trabalho (Não Oficiais) `(FATO DA PASTA)`
- `_WORKCOPY_MISSAO_01/`: contém os 8 arquivos Markdown da proposta v0.1 auditada pelo Parecer (mantidos intactos como linha de base histórica).
- `_WORKCOPY_MISSAO_01_REV2/`: contém os entregáveis revisados da rodada v0.2 (esta revisão), aguardando nova auditoria independente.

---

## 4. Auditoria Comparativa: Carta v0.1 vs. Especificação Técnica v0.1 (Consolidada)

### 4.1 Conflitos e Lacunas Identificados nos Documentos Originais `(FATO DA PASTA)` `(INFERÊNCIA)`

| ID | Seções Envolvidas | Problema | Resolução Proposta em `v0.2` `(PROPOSTA)` |
|---|---|---|---|
| **CONF-01** | Carta §4.2, §7 vs. Spec §5 | 3 tipos de memória na Carta vs. 4 na Spec (adição de Memória Procedural). | Unificar em 4 camadas (`D-013`), com Procedural somente leitura em v0.1 e política de privacidade explícita para Memória Episódica. |
| **CONF-02** | Carta §4.2 vs. Spec §4 vs. Prompt §8 | 6 entidades na Spec (sem `Inference`) vs. 7 no Prompt Mestre; Carta menciona também *entidades/conceitos/relações*. | Adotar as 7 entidades canônicas (`D-014`), com esquema normativo completo de `Evidence` (incluindo `target_evidence_id` e `target_justification_id` para `UNDERCUTS`). |
| **CONF-03** | Carta §8 vs. Carta §10 | Numeração serial Fase 2 → Fase 3 vs. desenvolvimento paralelo. | Trilhas paralelas M2-B (núcleo cognitivo positivo mínimo em CPU) e M2-A (`A-Nano` smoke sintético na T4/CPU), após congelar contratos `0.2.0` (`D-018`). |
| **CONF-04** | Spec §7 vs. Spec §10 | Spec §7 rotula testes puramente cognitivos como "experimento cognitivo integrado". | Separar rigorosamente em `EXP-N` (Neural), `EXP-C` (Cognitive) e `EXP-I` (Integrado Neural + Adaptador + Cognitive + Memory). |
| **CONF-05** | Spec §7 (P063) | Expressão contraditória *"lógica consistente e regra de explosão controlada"*. | Substituir por 4 baselines explícitos e não-espantalho: `B1a` (clássico com rejeição de inconsistência), `B1b` (clássico com derivação irrestrita/explosão), `B2` (*Last-Write-Wins*) e `B3` (FDE puro sem justificativas). |
| **CONF-06** | Carta §10 vs. Spec v0.1 | Carta ainda anuncia Spec v0.1 como próxima entrega embora já exista na pasta. | Controle explícito de ciclo de vida documental (`Rascunho / Em Auditoria / Aprovado / Substituído`) sem alterar arquivos v0.1. |

### 4.2 Decisões Já Registradas vs. Pendentes `(FATO DA PASTA)`
- **Registradas na Carta v0.1:** `D-001` a `D-006` (identidade, objetivo dual, inicialização aleatória, proveniência isolada, hardware reportado, estado documental sem alegação de implementação).
- **Todas as propostas novas (`D-007` a `D-022`, incluindo `D-019` licenciamento):** permanecem **EXPLICITAMENTE PENDENTES DE APROVAÇÃO HUMANA** `(PENDENTE DE VALIDAÇÃO)`.

---

## 5. Síntese Científica Revisada (Alinhada ao Parecer v0.1)

### 5.1 Modelos Pequenos Treinados do Zero e T4 (`sm_75`) `(FONTE EXTERNA)`
- **Arquitetura Transformer Decoder-Only:** Pre-RMSNorm (Zhang & Sennrich, 2019), SwiGLU (Shazeer, 2020), RoPE (Su et al., 2021) e GQA (Ainslie et al., 2023) são escolhas maduras em PyTorch puro. Contudo, **nenhuma contagem de parâmetros é tratada como reproduzida até existir teste automatizado no código** `(PENDENTE DE VALIDAÇÃO)`.
- **Compatibilidade Tesla T4 (`sm_75`):** o *CUDA Programming Guide* confirma que operações `bfloat16` não são suportadas na família Compute Capability `7.x` ([docs.nvidia.com](https://docs.nvidia.com/cuda/cuda-programming-guide/05-appendices/compute-capabilities.html)); o datasheet oficial da T4 reporta 16 GB GDDR6, 65 TFLOPS FP16 *mixed precision* e 8,1 TFLOPS FP32 ([nvidia.com](https://www.nvidia.com/en-us/data-center/tesla-t4/)); o repositório oficial de FlashAttention-2 declara suporte a Ampere/Ada/Hopper, usando projeto separado para Turing ([github.com/Dao-AILab/flash-attention](https://github.com/Dao-AILab/flash-attention)) `(FONTE EXTERNA)`.
- **Cautela obrigatória sobre PyTorch SDPA:** a documentação de `F.scaled_dot_product_attention` alerta que cada kernel fundido tem restrições de dtype, forma, máscara e build, podendo cair silenciosamente para o backend matemático ([docs.pytorch.org](https://docs.pytorch.org/docs/stable/generated/torch.nn.functional.scaled_dot_product_attention.html)) `(FONTE EXTERNA)`. Logo, **não se presume** que CUTLASS *Memory-Efficient* estará ativo na T4 sem teste forçado e profiling real em `EXP-N7` `(PENDENTE DE VALIDAÇÃO)`.
- **Limites da regra Chinchilla ($20N$):** Hoffmann et al. (2022, [NeurIPS](https://proceedings.neurips.cc/paper_files/paper/2022/hash/c1e2faff6f588870935f114ebe04a3e5-Abstract.html)) avaliaram >400 modelos de ~70M a >16B parâmetros (5B–500B tokens) `(FONTE EXTERNA)`. Portanto, $20N$ **não foi calibrado** para 13,8M ou 32M nem para corpora pequenos/repetidos — serve apenas como referência exploratória, não como requisito rígido de tokens.

### 5.2 Formalismo Cognitivo: Disciplina de Camadas e Escopo v0.1 `(FONTE EXTERNA)` `(PROPOSTA)`
- **Belnap–Dunn FDE ($\mathcal{FOUR}$)** (Dunn, 1976; Belnap, 1977): representa estritamente o estado bruto das evidências ativas ($\mathbf{T}, \mathbf{F}, \mathbf{B}, \mathbf{N}$) sem explosão lógica. **Preferência operacional nunca sobrescreve `raw_fde_value = B`**; somente a invalidação ou retratação formal da evidência oposta retira a proposição do estado `B`.
- **Quarentena ortogonal:** `UNVERIFIED_PROPOSAL` é um estado operacional de proveniência (`quarantine_state`), jamais um 5º valor lógico de FDE.
- **Regras positivas em v0.1 (M2-B):** para respeitar a Hipótese de Mundo Aberto (onde `N` = desconhecido ≠ falso), o protótipo v0.1 limita-se a **regras positivas explícitas** (`in_premises` apenas) + grafo positivo de justificativas + proveniência + abstenção. Regras derrotáveis (`OUT-premises`), revisão AGM/Hansson completa e argumentação de Dung (1995) ficam **adiados para v0.2 formal**, evitando mistura indevida de semânticas ou alegações falsas de complexidade linear sobre regras não monotônicas.

### 5.3 Dados, Licenças e LGPD — Revisão Crítica de Bloqueio `(FONTE EXTERNA)`
> **Aviso:** esta seção é análise técnica de governança e **não constitui aconselhamento jurídico**. Nenhum corpus pode ser baixado até aprovação formal de `D-008` e `D-019` e registro de licença por item.

- **FineWeb-2 (`ODC-By 1.0`):** a licença [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/) (seções 2.2 e 2.4) cobre direitos sobre a *base de dados*, **não** os direitos autorais individuais dos textos originais; além disso, o [card do FineWeb-2](https://huggingface.co/datasets/HuggingFaceFW/fineweb-2) sujeita o uso aos termos do Common Crawl `(FONTE EXTERNA)`. Bloqueado para v0.1.
- **Corpus Carolina (USP):** a página oficial ([sites.usp.br/corpuscarolina/corpus/](https://sites.usp.br/corpuscarolina/corpus/)) informa que o cabeçalho do corpus usa **`CC BY-NC-SA 4.0`** e que licenças individuais variam por documento, devendo ser observadas estritamente `(FONTE EXTERNA)`. Bloqueado até leitura e verificação por documento compatível com `D-019`.
- **Wikipédia PT (`CC BY-SA 4.0`):** *ShareAlike* impõe obrigações cujas consequências jurídicas sobre pesos treinados não devem ser presumidas aqui; permanece em **quarentena** até decisão `D-019` e revisão jurídica.
- **Atos Oficiais Brasileiros (Lei nº 9.610/1998, Art. 8º, IV):** [planalto.gov.br/ccivil_03/leis/l9610.htm](https://planalto.gov.br/ccivil_03/leis/l9610.htm) exclui leis, decretos, regulamentos, decisões judiciais e atos oficiais da proteção autoral, **porém não elimina deveres de privacidade/LGPD** (Lei nº 13.709/2018) nem segurança `(FONTE EXTERNA)`. Regex de PII é apenas uma camada técnica auxiliar, não substituta de base legal, minimização, retenção e revisão humana.
- **SciELO Brasil:** não é homogêneo; exige verificação da licença efetiva (`CC BY 4.0`) **por artigo** tanto nos metadados quanto no texto completo.

---

## 6. Matriz Consolidada de Riscos (Atualizada em `v0.2`)

| ID | Categoria | Descrição do Risco | Prob. | Impacto | Mitigação Revisada em `v0.2` `(PROPOSTA)` |
|---|---|---|---|---|---|
| **R-01** | Escopo / Expectativa | Atribuir extração estruturada ou factualidade a um modelo de 14M–32M treinado do zero. | Alta | Crítico | Desacoplar **Adaptador Estruturado** (`thoth.adapter@0.2.0`) como componente separado fora do contrato neural; declarar limites explicitamente (`D-007`, `D-017`). |
| **R-02** | Computação (T4 `sm_75`) | Erro de `bfloat16`/`flash-attn` ou fallback silencioso de `SDPA` para backend matemático lento. | Alta | Alto | Usar FP16 + `GradScaler`; testar elegibilidade real de `SDPA` com backend forçado em `EXP-N7` antes de estimar prazos (`D-011`). |
| **R-03** | Computação (RAM / Drive / WAL) | OOM em 12,67 GB RAM; perda de transações SQLite em arquivo `-wal` por cópia crua; escrita concorrente no Drive FUSE. | Alta | Alto | SQLite e shards ativos exclusivamente em disco local; backups via `sqlite3.Connection.backup()` ou `wal_checkpoint(TRUNCATE)` + fechamento limpo + teste de restauração no Colab (`D-013`, `D-021`). |
| **R-04** | Dados / Licenças / LGPD | Violação de direitos autorais (`ODC-By`, `CC BY-SA`, `CC BY-NC-SA`) ou exposição de dados pessoais (LGPD) em corpus ou Memória Episódica. | Média | Crítico | **Bloqueio total de download** até `D-008`/`D-019`; licença registrada por item; política de minimização/retenção/redaction/exclusão antes de gravar conversas reais na Memória Episódica (`D-008`, `D-019`, `D-020`). |
| **R-05** | Formalismo Cognitivo | Confusão entre conflito bruto (`B`) e preferência; regras `OUT` violando Mundo Aberto; ciclos/dependências ocultas quebrando estabilidade. | Média | Alto | Separar `raw_fde_value`/`quarantine_state`/`decision_status`; restringir v0.1 a regras positivas explícitas; completar `UNDERCUTS` com alvo; testar estabilidade apenas sob escopo de grafo completo + *property-based testing* (`D-012`, `D-014`). |
| **R-06** | Segurança de Contratos / Integridade | Bypass de `MemoryWritePolicy` via spoofing de `actor`/`validation_decision_id`; reescrita maliciosa da cadeia SHA-256 interna. | Média | Crítico | Autenticação/verificação independente da decisão emitida pelo Cognitive na `MemoryWritePolicy`; declarar que SHA-256 interno detecta corrupção acidental (adulteração deliberada exige assinatura/ancoragem externa + controle de acesso) (`D-016`, `D-020`). |
| **R-07** | Metodologia Experimental | Ablação confundida de tokenizadores com backbones diferentes; critérios numéricos arbitrários; confundir variância CUDA com não-determinismo cognitivo. | Média | Alto | Mesmo backbone em `EXP-N8`; limiares calibrados em piloto; separar `EXP-I5a` (replay cognitivo) de `EXP-I5b` (reprodução neural); baselines `B1a/B1b/B2/B3` não-espantalho (`D-022`). |

---

## 7. Próximo Passo Obrigatório

Nenhuma linha de código foi implementada e nenhum arquivo foi promovido às pastas oficiais. Esta revisão `v0.2` em `_WORKCOPY_MISSAO_01_REV2/` aguarda **nova auditoria independente** e posterior decisão formal do responsável pelo projeto em `M0` `(PENDENTE DE VALIDAÇÃO)`.
