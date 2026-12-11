# GEMINI_REVIEW_THOTH_v0.1 — Auditoria Documental Independente, Pesquisa de Base e Matriz de Riscos

**Projeto:** THOTH.ai  
**Missão:** Missão 01 — Auditoria independente, aprofundamento científico e blueprint de engenharia  
**Versão:** 0.1 (Proposta de trabalho — não aprovada)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01/GEMINI_REVIEW_THOTH_v0.1.md`  
**Destino sugerido pós-aprovação:** `01_RESEARCH/audits/GEMINI_REVIEW_THOTH_v0.1.md` `(PROPOSTA)`  
**Documentos auditados (preservados integralmente sem modificação):**
- `00_FOUNDATION/THOTH.ai — Carta de Fundação e Plano de Construção v0.1.docx` `(FATO DA PASTA)`
- `00_FOUNDATION/THOTH.ai — Especificação Técnica Inicial v0.1.docx` `(FATO DA PASTA)`
- `00_FOUNDATION/THOTH.ai — Prompt Mestre para Gemini _ Missão 01.docx` `(FATO DA PASTA)`

> **Legenda epistêmica utilizada neste e em todos os entregáveis da Missão 01:**
> - `(FATO DA PASTA)`: constatado diretamente por leitura integral dos arquivos ou listagem do sistema de arquivos da pasta `Thoth.ai`.
> - `(FONTE EXTERNA)`: derivado de literatura científica, documentação oficial de hardware/software ou legislação verificada externamente.
> - `(INFERÊNCIA)`: dedução técnica, matemática ou analítica decorrente de fatos da pasta e/ou fontes externas.
> - `(PROPOSTA)`: recomendação do comitê técnico-científico; **não** constitui decisão aprovada.
> - `(PENDENTE DE VALIDAÇÃO)`: item que exige aprovação humana, confirmação de ambiente ou medição empírica em protótipo.

---

## 1. Sumário Executivo da Auditoria

A auditoria integral da pasta `Thoth.ai` confirma que o projeto encontra-se exclusivamente na **Fase 0 (Fundação)** e início documental da **Fase 1 (Especificação)** `(FATO DA PASTA)`. A raiz oficial contém 13 diretórios numerados (`00_FOUNDATION` a `12_BACKUPS`), dos quais 12 estão completamente vazios e apenas `00_FOUNDATION` contém 3 arquivos `.docx`, todos lidos integralmente via extração OOXML (`word/document.xml`) `(FATO DA PASTA)`. Não há código executável, notebooks, datasets, tokenizadores, checkpoints, testes, logs, benchmarks próprios, controle de versão (`.git`) ou arquivo de licença do projeto `(FATO DA PASTA)`.

**Pontos fortes identificados nos documentos fundadores `(FATO DA PASTA)`:**
1. **Rigor epistêmico incomum para projetos em estágio inicial:** ambos os documentos v0.1 rejeitam explicitamente alegações prematuras de inteligência, proíbem o aproveitamento de benchmarks de terceiros (explicitando a rejeição do "Benchmark 001" externo) e definem de forma clara o significado operacional de "criar do zero".
2. **Separação arquitetural saudável:** a divisão em dois pilares desacoplados (`THOTH NEURAL` e `THOTH COGNITIVE`), mediados por interfaces explícitas e com proibição de escrita neural direta na memória persistente, alinha-se às melhores práticas de sistemas neuro-simbólicos auditáveis `(INFERÊNCIA)` `(FONTE EXTERNA)`.

**Lacunas críticas e riscos de inviabilidade se não endereçados antes de codificar `(INFERÊNCIA)`:**
1. **Salto não justificado de capacidade neural na integração v0.1:** a `Especificação Técnica Inicial v0.1` (§6) presume que o modelo neural inicial receberá contexto e produzirá *"proposta estruturada: texto candidato, afirmações extraídas, referências disponíveis"*. Um modelo de linguagem pequeno (14M–32M parâmetros) treinado do zero em GPU T4 **não** executará extração estruturada confiável de afirmações/referências em zero-shot `(INFERÊNCIA)` `(FONTE EXTERNA)`. Sem desacoplar a modelagem de linguagem pura (v0.1) de um extrator/adaptador controlado na integração, o experimento integrado falhará por incapacidade do modelo, não por falha de contrato.
2. **Restrições reais da Tesla T4 (`sm_75`) e do runtime Colab Pro (12,67 GB RAM / 2 vCPU):** a T4 não possui suporte nativo em hardware para `bfloat16` nem para o pacote `flash-attn` (FlashAttention-2 exige `sm_80+`, Ampere ou superior) `(FONTE EXTERNA)`. Além disso, 12,67 GB de RAM de sistema e 2 vCPU criam risco imediato de OOM em CPU durante pré-processamento, serialização de checkpoints e compilação de extensões CUDA customizadas (como `mamba-ssm`) `(INFERÊNCIA)`.
3. **Inconsistências conceituais e taxonômicas entre Carta v0.1 e Spec v0.1:** divergência no número de tipos de memória (3 na Carta vs. 4 na Spec), divergência nas entidades cognitivas (6 na Spec vs. 7 no Prompt Mestre; ausência de `Entity`/`Concept` citados na Carta), confusão terminológica na seção 7 da Spec (*"experimento cognitivo integrado"* sem componente neural e referência a *"lógica consistente com regra de explosão controlada"* — termo logicamente contraditório) `(FATO DA PASTA)` `(INFERÊNCIA)`.
4. **Ausência de definições operacionais formais:** conceitos como *"confiança calibrada"*, *"sem apagar indiscriminadamente"*, *"rollback"*, *"tratamento de dados pessoais"* (LGPD) e *"política de confiança"* estão enunciados apenas qualitativamente `(FATO DA PASTA)`.

---

## 2. Inventário Real da Pasta `Thoth.ai`

A inspeção recursiva completa (`Get-ChildItem -Recurse -Force`) foi executada em `C:\Users\llipper.ink\Desktop\Thoth.ai\Thoth.ai` em `07/12/2026` `(FATO DA PASTA)`. Nenhum arquivo oculto ou subdiretório adicional foi encontrado além dos listados abaixo `(FATO DA PASTA)`.

### 2.1 Diretórios Existentes

| # | Caminho Relativo | Tipo | Qtd. Arquivos | Última Modificação (Local) | Estado Observado |
|---|---|---|---|---|---|
| 01 | `00_FOUNDATION` | Diretório | 3 | `2026-12-07 16:40:47` | Contém os 3 documentos `.docx` fundadores `(FATO DA PASTA)` |
| 02 | `01_RESEARCH` | Diretório | 0 | `2026-12-07 11:40:12` | Vazio `(FATO DA PASTA)` |
| 03 | `02_NEURAL_MODEL` | Diretório | 0 | `2026-12-07 11:40:12` | Vazio `(FATO DA PASTA)` |
| 04 | `03_COGNITIVE_ARCHITECTURE` | Diretório | 0 | `2026-12-07 11:40:12` | Vazio `(FATO DA PASTA)` |
| 05 | `04_MEMORY` | Diretório | 0 | `2026-12-07 11:40:12` | Vazio `(FATO DA PASTA)` |
| 06 | `05_DATASETS` | Diretório | 0 | `2026-12-07 11:40:12` | Vazio `(FATO DA PASTA)` |
| 07 | `06_TRAINING` | Diretório | 0 | `2026-12-07 11:40:12` | Vazio `(FATO DA PASTA)` |
| 08 | `07_EXPERIMENTS` | Diretório | 0 | `2026-12-07 11:40:12` | Vazio `(FATO DA PASTA)` |
| 09 | `08_EVALUATION` | Diretório | 0 | `2026-12-07 11:40:12` | Vazio `(FATO DA PASTA)` |
| 10 | `09_INTEGRATION_RUNTIME` | Diretório | 0 | `2026-12-07 11:40:12` | Vazio `(FATO DA PASTA)` |
| 11 | `10_CHECKPOINTS_RELEASES` | Diretório | 0 | `2026-12-07 11:40:12` | Vazio `(FATO DA PASTA)` |
| 12 | `11_DOCUMENTATION` | Diretório | 0 | `2026-12-07 11:40:12` | Vazio `(FATO DA PASTA)` |
| 13 | `12_BACKUPS` | Diretório | 0 | `2026-12-07 11:40:12` | Vazio `(FATO DA PASTA)` |

### 2.2 Arquivos Encontrados e Status de Leitura

| Caminho Relativo | Tipo | Bytes | Última Modificação | SHA-256 | Leitura | Conteúdo Identificado |
|---|---|---|---|---|---|---|
| `00_FOUNDATION/THOTH.ai — Carta de Fundação e Plano de Construção v0.1.docx` | OOXML `.docx` | 12.059 | `2026-12-07 11:33:22` | `EFB8D1087F7A3B43BD2C0F549896D7B9863F1FEF99CD96D68B6A8458F90012C9` | **Lido integralmente** (74 parágrafos; 0 tabelas/imagens/comentários) | Missão, definição de "do zero", proveniência, pilares Neural/Cognitive, princípios, ambiente reportado, estrutura de 13 pastas, 6 fases (0–5), critérios de progresso, decisões D-001 a D-006 `(FATO DA PASTA)` |
| `00_FOUNDATION/THOTH.ai — Especificação Técnica Inicial v0.1.docx` | OOXML `.docx` | 12.429 | `2026-12-07 11:34:56` | `AAA9B6AEE80AD690169BA772B6C18C9407D338AAB34C51FC6D334BE0350BA109` | **Lido integralmente** (87 parágrafos; 0 tabelas/imagens/comentários) | Arquitetura de alto nível, proposta Neural v0.1, Cognitive v0.1 (6 entidades, 6 módulos), memória (4 tipos), contrato neural-cognitivo, testes A–E, política inicial de dados/licenças, estratégia T4, critérios de conclusão v0.1, 8 decisões abertas `(FATO DA PASTA)` |
| `00_FOUNDATION/THOTH.ai — Prompt Mestre para Gemini _ Missão 01.docx` | OOXML `.docx` | 16.152 | `2026-12-07 11:38:24` | `C66C6E8871F75EF0BD87046253CAC9164C3FA85230DC461AE7899FFBA9B2794B` | **Lido integralmente** (115 parágrafos; 0 tabelas/imagens/comentários) | Instruções operacionais, regras de proveniência, 7 tarefas técnicas, lista dos 8 entregáveis obrigatórios e critérios de validação da Missão 01 `(FATO DA PASTA)` |

**Observações técnicas de inspeção `(FATO DA PASTA)`:**
- **Arquivos não inspecionáveis:** **nenhum** (100% dos arquivos presentes na pasta foram lidos integralmente).
- **Metadados OOXML:** nenhum dos três `.docx` contém `docProps/core.xml` (autor/criador/data de criação internos não fornecidos; provavelmente removidos por exportação/geração programática) `(FATO DA PASTA)` `(INFERÊNCIA)`.
- **Ausência de artefatos de implementação:** código próprio, testes, corpus, tokenizador, checkpoints, memória funcional, logs, benchmarks, arquivo `LICENSE`, `README.md` e repositório Git são todos **não fornecidos** `(FATO DA PASTA)`.
- **Observação menor de nomenclatura e autorreferência:** o arquivo do Prompt Mestre encontra-se salvo dentro de `00_FOUNDATION` com o caractere `_` no lugar de `:`/`|` (provável sanitização no download do Drive), enquanto a seção 4 do próprio texto menciona apenas Carta e Especificação como conteúdo da pasta inicial `(FATO DA PASTA)` `(INFERÊNCIA)`.

---

## 3. Auditoria Comparativa: Carta de Fundação v0.1 vs. Especificação Técnica v0.1

### 3.1 Objetivos Claros `(FATO DA PASTA)`
- Construir IA própria composta por dois pilares independentes durante o desenvolvimento e integrados via contratos explícitos: `THOTH NEURAL` e `THOTH COGNITIVE` (Carta §1, §4; Spec §1, §2).
- Proibição categórica de inicializar ou substituir o núcleo neural com pesos de LLMs pré-treinados (Carta §2, D-003; Spec §3).
- Permissão explícita para bibliotecas de engenharia (Python, PyTorch, CUDA, C++, tokenizadores, bibliotecas numéricas) com documentação de função e licença (Carta §2; Prompt §2).
- Controle estrito de proveniência, proibição de reutilização implícita de artefatos externos e exclusão formal do "Benchmark 001" externo (Carta §3, D-004).
- Primeiro modelo neural deliberadamente pequeno e experimental na T4, atuando como prova de pipeline de aprendizagem e não competidor de LLMs comerciais (Carta §4.1; Spec §3, §9).
- Proibição de escrita neural direta na memória persistente sem validação cognitiva, proveniência e reversibilidade (Carta §4.3, §5; Spec §5, §6).

### 3.2 Decisões Já Registradas `(FATO DA PASTA)`
As únicas decisões formalmente numeradas constam na Carta §11:
- **D-001** (Identidade independente), **D-002** (Objetivo dual Neural + Cognitive), **D-003** (Inicialização aleatória, sem pesos pré-treinados), **D-004** (Isolamento de proveniência), **D-005** (Infraestrutura reportada: T4 atual, A100 futura, 5 TB Drive informado), **D-006** (Estado científico: somente objetivos/especificações, sem implementação).

### 3.3 Decisões Ainda Abertas `(FATO DA PASTA)`
Registradas explicitamente na Spec §11 (8 itens) e ampliadas por lacunas descobertas nesta auditoria:
1. Escopo linguístico inicial e prioridade do português brasileiro (Spec §11).
2. Corpus de treinamento, fontes permitidas, licenças e política LGPD/PII (Spec §8, §11).
3. Tokenização byte-level vs. subword (Spec §3, §11).
4. Arquitetura neural, hiperparâmetros e tamanho do primeiro modelo (Spec §3, §11).
5. Formalismo lógico e mecanismo de revisão cognitiva (Spec §4, §11).
6. Esquema físico de armazenamento e banco de dados da memória (Spec §11).
7. Contrato exato e semântica de validação entre propostas neurais e núcleo cognitivo (Spec §6, §11).
8. Critérios de promoção de checkpoints e política de autonomia de escrita (Spec §11).
9. *(Adicionado pela auditoria)* Licença do próprio projeto THOTH.ai (código, pesos, documentação) — **não fornecida** `(FATO DA PASTA)`.
10. *(Adicionado pela auditoria)* Estratégia de tradução/ponte entre texto livre gerado por um modelo neural de 14M–32M parâmetros e afirmações estruturadas do núcleo cognitivo `(INFERÊNCIA)`.

### 3.4 Conflitos, Inconsistências e Propostas de Resolução

| ID | Seções Envolvidas `(FATO DA PASTA)` | Problema Identificado | Proposta de Resolução `(PROPOSTA)` |
|---|---|---|---|
| **CONF-01** | **Carta §4.2 (P024) e §7 (P046)** vs. **Spec §5 (P045–P048)** | **Taxonomia de Memória divergente:** Carta lista 3 memórias (*trabalho, episódica, semântica*) e descreve `04_MEMORY` sem nomear memória procedural; Spec §5 define 4 tipos, adicionando *Memória procedural* ("regras, procedimentos e políticas versionadas"). | Unificar em **4 camadas** na Spec v0.2 (`D-013`), mapeando explicitamente Memória Procedural como repositório versionado (somente leitura em runtime no v0.1) de regras de inferência, políticas de revisão e políticas de escrita em `04_MEMORY/procedural/`. |
| **CONF-02** | **Carta §4.2 (P023)** vs. **Spec §4 (P029–P035)** vs. **Prompt §8 (P065)** | **Conjunto inconsistente de entidades cognitivas:** Carta menciona *entidades, conceitos, afirmações, fontes, evidências, relações, justificativas, incerteza e conflitos*; Spec formaliza **6** entidades (`Source`, `Claim`, `Evidence`, `Justification`, `Conflict`, `RevisionEvent`), omitindo `Inference`; Prompt exige **7** entidades (incluindo `Inference`). | Adotar as **7 entidades canônicas** em Cognitive v0.1 (`D-014`): distinguir `Inference` (registro de execução de uma regra em um dado passo) de `Justification` (vínculo estrutural persistente no grafo JTMS). Suportar proposições estruturadas `(subject, predicate, object, polarity, scope)` dentro de `Claim` e adiar ontologias ricas de `Entity`/`Concept` para v0.2. |
| **CONF-03** | **Carta §8 (P058–P059)** vs. **Carta §10 (P067)** | **Sequenciamento das Fases 2 e 3:** §8 ordena Fase 2 (Protótipo neural) antes da Fase 3 (Protótipo cognitivo), sugerindo dependência serial; §10 propõe executá-los **em paralelo**. | Formalizar **duas trilhas paralelas independentes** (`D-018`): Trilha B (Cognitive v0.1 em CPU pura — sem bloqueio de GPU ou licenciamento de corpus) inicia imediatamente após aprovação, em paralelo com a Trilha A (curadoria de corpus e Neural v0.1 na T4), convergindo na Fase 4 (Integração v0.1). |
| **CONF-04** | **Spec §7 (P055–P063)** vs. **Spec §10 (P075)** | **Escopo ambíguo do "experimento cognitivo integrado":** Spec §7 chama os Testes A–E de *"Primeiro experimento cognitivo integrado"*, embora nenhum dos 5 testes envolva o modelo neural; já §10 define `Integrated v0.1` como integração neural-cognitiva. | Renomear os Testes A–E como **Suíte de Validação do Núcleo Cognitivo (`EXP-C1`–`EXP-C8`)** e criar uma suíte distinta **Integrada Neural-Cognitivo-Memória (`EXP-I1`–`EXP-I5`)** em `THOTH_EXPERIMENT_PLAN_v0.1.md`. |
| **CONF-05** | **Spec §7 (P063)** | **Contradição lógico-formal na descrição do baseline:** a frase *"implementação clássica com lógica consistente e regra de explosão controlada"* é cientificamente autocontraditória `(INFERÊNCIA)`. Na lógica clássica, contradições disparam o Princípio da Explosão (*ex falso quodlibet*); controlar a explosão já descaracteriza a lógica clássica. | Substituir por baselines formalmente precisos: **B1** (Base clássica ingênua com rejeição/falha em contradição ou explosão em derivação irrestrita), **B2** (Armazenamento *Last-Write-Wins* sem histórico) e **B3** (Belnap–Dunn FDE puro sem JTMS/revisão). |
| **CONF-06** | **Carta §10 (P066)** vs. presença de **Spec v0.1** em `00_FOUNDATION` | **Defasagem de estado documental:** Carta §10 diz *"A próxima entrega será a Especificação Técnica v0.1"*, embora Spec v0.1 já exista na pasta (criada ~1,5 minuto depois). | Introduzir cabeçalho padronizado de ciclo de vida documental (`Rascunho`, `Em Revisão`, `Aprovado`, `Substituído`) na Spec v0.2 e no Registro de Decisões, sem alterar o arquivo original v0.1. |

### 3.5 Conceitos Ambíguos ou Sem Definição Operacional `(FATO DA PASTA)` `(INFERÊNCIA)`

| Conceito (Onde Aparece) | Por que Está Subdefinido | Definição Operacional Proposta `(PROPOSTA)` |
|---|---|---|
| **Proposta estruturada do modelo neural** (Spec §6, P051) | Assume extração de afirmações e referências por um modelo pequeno treinado do zero sem explicar como isso é alcançável em 14M–32M parâmetros. | Em v0.1, `THOTH NEURAL` produz continuação textual/probabilidades (`raw_text`, `token_logprobs`, metadados). A extração de `ClaimCandidate` para testar o contrato integrado v0.1 ocorre via **adaptador determinístico explícito** (ou decodificação guiada por gramática finita em micro-domínio), claramente marcado como camada de interface, não como competência espontânea do LM `(D-017)`. |
| **"Sem apagar indiscriminadamente" e "Rollback"** (Carta §4.2, §5; Spec §5) | Não distingue imutabilidade histórica de revogação do estado ativo. | Modelo **Event-Sourced / Append-Only**: registros de `Source`, `Claim`, `Evidence` e `RevisionEvent` nunca sofrem `DELETE`. Revogações mudam o estado projetado (`ACTIVE` → `SUPERSEDED`/`RETRACTED`). Rollback grava um evento compensatório ou reconstrói a projeção determinística no ponto `event_seq = k`. |
| **Confiança calibrada / Metadados de confiabilidade** (Spec §4, §5; Prompt §9) | Falta métrica de calibração e regra de composição; risco de atribuir números arbitrários ("confiança = 0,87") sem base estatística. | Exigir campo explícito `calibration_status ∈ {UNCALIBRATED, EMPIRICALLY_CALIBRATED}`. Sem conjunto de calibração separado e medição de **ECE** (*Expected Calibration Error*) e **Brier Score** `(FONTE EXTERNA: Guo et al., 2017)`, scores neurais são apenas `raw_logprob`/`mean_token_prob` e **não** autorizam escrita em memória. |
| **Proposição, Contexto e Escopo em `Claim`** (Spec §4, P031) | Sem chave canônica de equivalência/incompatibilidade, o detector de conflitos não sabe quando duas frases se contradizem. | Definir forma canônica estruturada no v0.1: `proposition_key = (subject_id, predicate_id, object_value)` + `polarity ∈ {AFFIRM, NEGATE}` + `scope = (domain, valid_from, valid_to, qualifiers)`. Duas afirmações conflitam se compartilham `(subject_id, predicate_id, scope)` com valores mutuamente exclusivos ou polaridades opostas. |
| **Tratamento de dados pessoais** (Spec §8, P065) | Cita a necessidade, mas não define protocolo frente à LGPD (Lei nº 13.709/2018). | Estabelecer filtro determinístico pré-tokenização (regex + listas de padrões para CPF, CNPJ, e-mails, telefones, endereços) e preferência por corpora públicos/enciclopédicos/legais sem PII sensível `(D-008, D-020)`. |
| **Critérios de promoção de checkpoints** (Spec §11, P085) | Indefinido o que separa um checkpoint de experimento de uma versão "aprovada" em `10_CHECKPOINTS_RELEASES`. | Definir portões objetivos (`gates`): aprovação em todos os testes `EXP-N1`–`EXP-N8`, validação em split congelado, manifesto completo com SHA-256 e assinatura de aprovação humana (`D-021`). |

### 3.6 Afirmações na Pasta que Precisam de Evidência ou Verificação Adicional `(FATO DA PASTA)` `(PENDENTE DE VALIDAÇÃO)`

1. **Quota de 5 TB no Google Drive** (Carta §6, D-005): informada pelo responsável, **não verificada** via comando ou API do Drive.
2. **Alocação de hardware no Colab Pro** (Carta §6: T4 14,56 GB VRAM, 12,67 GB RAM, 2 vCPU, 235,68 GB disco): registro pontual de uma sessão em 07/12/2026; Colab Pro varia alocação dinamicamente por sessão e impõe limites de tempo/inatividade e quotas de unidades de computação.
3. **Disponibilidade futura de A100** (Carta §6, D-005): possibilidade reportada, não presumível no planejamento de v0.1.
4. **Suficiência da T4 para "benchmarks controlados" sem definir tamanho/tokens** (Spec §9, P069): plausível apenas para modelos de ~10M–40M parâmetros com contexto 512–1024; exige medição real em `EXP-N7`.
5. **Viabilidade de corpus PT-BR 100% licenciado sem ruído excessivo** (Spec §8, P066): requer auditoria jurídica/técnica individual das fontes candidatas antes de qualquer download (ver `THOTH_NEURAL_DESIGN_v0.1.md`).

---

## 4. Síntese da Pesquisa Técnica e Científica (Fontes Verificadas)

Todas as referências abaixo foram verificadas em fontes primárias. Onde aplicável, diferencia-se explicitamente: **Consenso estabelecido**, **Resultado de pesquisa**, **Hipótese** e **Recomendação para o THOTH.ai**.

### 4.1 Modelos de Linguagem Pequenos Treinados do Zero `(FONTE EXTERNA)`

| Tema / Abordagem | Referências Primárias Verificadas | O que Resolve | O que NÃO Resolve | Custo / Riscos na T4 | Adequação ao THOTH v0.1 |
|---|---|---|---|---|---|
| **Transformer Decoder-Only Moderno** (Pre-RMSNorm + RoPE + SwiGLU + GQA) | Vaswani et al. (2017) [arXiv:1706.03762](https://arxiv.org/abs/1706.03762); Zhang & Sennrich (2019) [arXiv:1910.07467](https://arxiv.org/abs/1910.07467); Shazeer (2020) [arXiv:2002.05202](https://arxiv.org/abs/2002.05202); Su et al. (2021) [arXiv:2104.09864](https://arxiv.org/abs/2104.09864); Ainslie et al. (2023) [arXiv:2305.13245](https://arxiv.org/abs/2305.13245) | **Consenso estabelecido:** arquitetura padrão de alta estabilidade, depuração madura, paralelismo total em treino, suporte nativo em PyTorch `SDPA` (backend *Memory-Efficient* CUTLASS funciona em Turing `sm_75` com FP16). | Escala quadrática $O(T^2)$ em atenção para contextos muito longos ($T \gg 4096$); modelos pequenos (14M–32M) têm memória paramétrica factual muito limitada. | Baixo risco de engenharia; zero compilação CUDA customizada; memória previsível. | **Alta — Recomendado como baseline e modelo v0.1 `(PROPOSTA)`**. |
| **Modelos de Espaço de Estados Seletivos (Mamba / SSM)** | Gu & Dao (2023) [arXiv:2312.00752](https://arxiv.org/abs/2312.00752) | **Resultado de pesquisa:** complexidade linear $O(T)$ em tempo/memória de sequência e estado constante em inferência; forte eficiência em sequências longas e sinais densos. | Menor maturidade de depuração; limitações documentadas em tarefas de recordação associativa exata (*in-context copying*) sem atenção. | **Alto risco operacional na T4/Colab:** `mamba-ssm` e `causal-conv1d` exigem compilação nativa CUDA para `sm_75` (`TORCH_CUDA_ARCH_LIST="7.5"`), sujeita a falhas e OOM nos 12,67 GB RAM / 2 vCPU efêmeros do Colab `(FONTE EXTERNA)` `(INFERÊNCIA)`. | **Baixa para v0.1** (manter como referência comparativa futura; não usar no primeiro protótipo) `(PROPOSTA)`. |
| **Híbridos Recorrência Linear com Gates + Atenção Local (Griffin/Hawk, RWKV)** | De et al. (2024) [arXiv:2402.19427](https://arxiv.org/abs/2402.19427); Peng et al. (2023) [DOI:10.18653/v1/2023.findings-emnlp.936](https://doi.org/10.18653/v1/2023.findings-emnlp.936) | **Resultado de pesquisa:** combina eficiência linear de recorrências com precisão local da atenção em janela deslizante; menor custo de KV-cache. | Em contexto curto ($T = 512\text{–}1024$) e escala 14M–32M, o ganho sobre atenção quadrática via SDPA é pequeno ou negativo sem kernels fundidos dedicados. | Médio risco de implementação (requer kernel eficiente para o scan linear ou paga penalidade de velocidade em PyTorch puro). | **Média — Candidato de ablação na Fase 5** caso contexto longo torne-se requisito `(PROPOSTA)`. |
| **Tokenização Subword (BPE / Unigram via SentencePiece)** vs. **Byte-Level** | Sennrich et al. (2016) [DOI:10.18653/v1/P16-1162](https://doi.org/10.18653/v1/P16-1162); Kudo & Richardson (2018) [DOI:10.18653/v1/D18-2012](https://doi.org/10.18653/v1/D18-2012); Xue et al. (2022) [DOI:10.1162/tacl_a_00461](https://doi.org/10.1162/tacl_a_00461) | **Consenso estabelecido:** Subword reduz comprimento de sequência em ~3,8×–4,5× no português UTF-8 (onde acentos `á, ã, ç` ocupam 2 bytes). Byte-level elimina vocabulário OOV e robustece contra ruído ortográfico. | Subword depende do corpus de treino do tokenizador (pode fragmentar domínios novos); Byte-level multiplica custo de atenção $O(T^2)$ por ~12×–20× para a mesma janela semântica de palavras `(INFERÊNCIA)`. | Subword ($V=8\text{k}$–$16\text{k}$ com *weight tying*) otimiza compute na T4; Byte-level encarece dramaticamente FLOPs por caractere útil. | **Subword Unigram/BPE como primário; Byte-level como ablação controlada comparada por BPB `(PROPOSTA)`**. |
| **Leis de Escala, Dados Limitados, Deduplicação e Precisão Mista** | Hoffmann et al. (2022) [DOI:10.48550/arXiv.2203.15556](https://doi.org/10.48550/arXiv.2203.15556); Muennighoff et al. (2023) [arXiv:2305.16264](https://arxiv.org/abs/2305.16264); Eldan & Li (2023) [arXiv:2305.07759](https://arxiv.org/abs/2305.07759); Lee et al. (2022) [DOI:10.18653/v1/2022.acl-long.577](https://doi.org/10.18653/v1/2022.acl-long.577); Loshchilov & Hutter (2019) [arXiv:1711.05101](https://arxiv.org/abs/1711.05101); Micikevicius et al. (2018) [arXiv:1710.03740](https://arxiv.org/abs/1710.03740); Biderman et al. (2023) [arXiv:2304.01373](https://arxiv.org/abs/2304.01373); Groeneveld et al. (2024) [arXiv:2402.00838](https://arxiv.org/abs/2402.00838) | **Consenso + Resultado de pesquisa:** Chinchilla sugere ~20 tokens/parâmetro como ponto ótimo de compute (~275M tokens para 13,8M; ~640M para 32M). Muennighoff et al. mostram que repetir até 4 épocas tem degradação mínima. Lee et al. provam que deduplicação reduz memorização e melhora generalização. Eldan & Li demonstram coerência sintática em <10M parâmetros apenas sob distribuição linguística limpa/restrita (não conhecimento enciclopédico amplo). | Não elimina limitação estrutural de escala: modelos de 14M–32M treinados em corpus geral aberto não atingem raciocínio multi-passo nem confiabilidade factual de LLMs comerciais de bilhões/trilhões de parâmetros `(INFERÊNCIA)`. | Na T4 (`sm_75`), precisão mista exige **FP16 + `GradScaler`** (Micikevicius et al., 2018), pois BF16 nativo não existe em Turing `(FONTE EXTERNA)`. | **Diretriz central do desenho neural v0.1 `(PROPOSTA)`**. |

### 4.2 Lógica, Contradição, Revisão de Crenças e Manutenção de Justificativas `(FONTE EXTERNA)`

| Abordagem | Referências Primárias Verificadas | Papel Formal (O que Resolve) | O que NÃO Resolve Sozinha | Custo / Adequação ao THOTH v0.1 |
|---|---|---|---|---|
| **Lógica Paraconsistente de 4 Valores (Belnap–Dunn FDE) e Bilattices** | Dunn (1976) [DOI:10.1007/bf00373152](https://doi.org/10.1007/bf00373152); Belnap (1977) [DOI:10.1007/978-94-010-1161-7_2](https://doi.org/10.1007/978-94-010-1161-7_2); Ginsberg (1988) [DOI:10.1111/j.1467-8640.1988.tb00278.x](https://doi.org/10.1111/j.1467-8640.1988.tb00278.x); da Costa (1974) [DOI:10.1305/ndjfl/1093891487](https://doi.org/10.1305/ndjfl/1093891487); Priest (1979) [DOI:10.1007/BF00258428](https://doi.org/10.1007/BF00258428) | **Consenso em representação paraconsistente:** distingue formalmente ignorância ($\mathbf{N}=\emptyset$), suporte ($\mathbf{T}=\{1\}$), contestação ($\mathbf{F}=\{0\}$) e conflito ($\mathbf{B}=\{1,0\}$); bloqueia o Princípio da Explosão (*ex falso quodlibet*) mantendo contradições localizadas. | Não rastreia dependências de derivação, não revoga conclusões dependentes quando premissas mudam e não define como nova evidência resolve um conflito $\mathbf{B}$. | Custo computacional baixíssimo ($O(1)$ por avaliação de proposição). **Recomendada como camada semântica do v0.1 `(PROPOSTA)`**. |
| **Revisão de Crenças (AGM e Belief Base Revision)** | Alchourrón, Gärdenfors & Makinson (1985) [DOI:10.2307/2274239](https://doi.org/10.2307/2274239); Hansson (1999) ISBN `978-0-7923-5324-9` | **Consenso teórico em dinâmica de crenças:** formaliza mudança mínima (*minimal change*), contração e revisão de bases finitas (*Belief Bases* de Hansson), preservando crenças ortogonais não afetadas. | AGM clássico opera sobre conjuntos dedutivamente fechados (intratável) e assume restauração obrigatória de consistência (incompatível com preservar conflito aberto antes de evidência discriminante). | Implementação tratável quando restrita a **bases finitas + política explícita de revisão**. **Recomendada como camada de política de revisão `(PROPOSTA)`**. |
| **Manutenção de Justificativas (JTMS / ATMS)** | Doyle (1979) [DOI:10.1016/0004-3702(79)90008-0](https://doi.org/10.1016/0004-3702(79)90008-0); de Kleer (1986) [DOI:10.1016/0004-3702(86)90080-9](https://doi.org/10.1016/0004-3702(86)90080-9) | **Consenso em sistemas baseados em justificativas:** JTMS registra grafos explícitos de dependências `(IN-list, OUT-list) -> conclusão`, permite propagação incremental restrita a dependentes e detecta ciclos de auto-justificação (*well-founded grounding*). | JTMS clássico usa apenas `IN`/`OUT` (não 4 valores) e recorre a backtracking para eliminar contradições; ATMS tem pior caso exponencial em conjuntos de suposições. | JTMS fundamentado é linear no subgrafo afetado $O(|V_{\text{af}}| + |E_{\text{af}}|)$. **Recomendado como camada de grafo de justificativas e propagação `(PROPOSTA)`**. |
| **Raciocínio Não Monotônico e Argumentação Abstrata** | Reiter (1980) [DOI:10.1016/0004-3702(80)90014-4](https://doi.org/10.1016/0004-3702(80)90014-4); Pollock (1987) [DOI:10.1207/s15516709cog1104_4](https://doi.org/10.1207/s15516709cog1104_4); Dung (1995) [DOI:10.1016/0004-3702(94)00041-X](https://doi.org/10.1016/0004-3702(94)00041-X) | **Consenso estabelecido:** fornece base formal para regras derrotáveis (*defeasible*), distinção entre derrotadores de refutação (*rebutting*) vs. enfraquecimento (*undercutting*, Pollock) e **semântica fundamentada (*grounded*, Dung)** que classifica ataques mútuos simétricos como `UNDECIDED` (fundamentando abstenção). | Semântica de extensões preferidas/estáveis em Dung pode ser NP-difícil; sem camada temporal/event-sourcing, não provê histórico nem rollback. | Semântica fundamentada de Dung é computável em tempo polinomial (ponto fixo mínimo). **Inspiração formal direta para abstenção cética em conflitos empatados `(PROPOSTA)`**. |

### 4.3 Memória, Proveniência e Versionamento `(FONTE EXTERNA)`

- **Taxonomia Cognitiva de Memória:** baseada na distinção clássica entre memória episódica e semântica de Tulving (1972, *Organization of Memory*, Academic Press, pp. 381–403) e sua integração com memória de trabalho e procedural em arquiteturas cognitivas como Soar (Laird, 2012, MIT Press, [DOI:10.7551/mitpress/7688.001.0001](https://doi.org/10.7551/mitpress/7688.001.0001)) `(FONTE EXTERNA)`. **Consenso estabelecido** em arquiteturas cognitivas, mas na prática de engenharia exige mapeamento explícito em esquemas transacionais (SQLite/event log) para não virar metáfora vaga `(INFERÊNCIA)`.
- **Padrão de Proveniência:** W3C **PROV-DM** (Recomendação W3C, 30/04/2013, [http://www.w3.org/TR/2013/REC-prov-dm-20130430/](http://www.w3.org/TR/2013/REC-prov-dm-20130430/)) define o modelo canônico `Entity` (artefatos/afirmações), `Activity` (inferências/revisões/gerações neurais) e `Agent` (fontes humanas, versão do modelo neural, política cognitiva), conectados por relações `wasGeneratedBy`, `used`, `wasDerivedFrom` e `wasAttributedTo` `(FONTE EXTERNA)`. **Recomendação `(PROPOSTA)`:** alinhar os campos de proveniência do THOTH.ai aos conceitos do W3C PROV-DM.
- **Event Sourcing e Rollback Auditável:** logs *append-only* com cadeia de hashes SHA-256 permitem reconstrução determinística do estado em qualquer `event_seq = k` sem jamais apagar eventos históricos `(INFERÊNCIA)`.

### 4.4 Integração Neuro-Simbólica, Calibração e Abstenção `(FONTE EXTERNA)`

- **Taxonomia Neuro-Simbólica:** Garcez & Lamb (2023, *Artificial Intelligence Review*, [DOI:10.1007/s10462-023-10448-w](https://doi.org/10.1007/s10462-023-10448-w)) e Kautz (2022, *AI Magazine*, [DOI:10.1002/aaai.12036](https://doi.org/10.1002/aaai.12036)) classificam arquiteturas neuro-simbólicas em tipos; o padrão proposto para o THOTH.ai corresponde ao acoplamento modular explícito onde o módulo simbólico governa validação, restrições e escrita em memória (Tipo `Symbolic[Neuro]` / `Neuro;Symbolic` com contrato forte) `(INFERÊNCIA)`.
- **Calibração e Abstenção:** redes neurais modernas frequentemente exibem excesso de confiança mal calibrado (Guo et al., 2017, [arXiv:1706.04599](https://arxiv.org/abs/1706.04599)); classificação seletiva com opção de rejeição/abstenção requer garantia empírica sobre distribuição de validação separada (Geifman & El-Yaniv, 2017, [arXiv:1705.08500](https://arxiv.org/abs/1705.08500)) `(FONTE EXTERNA)`.
- **Decodificação Guiada por Gramática (Constrained Decoding):** Willard & Louf (2023, [arXiv:2307.09702](https://arxiv.org/abs/2307.09702)) mostram como restringir tokens por autômatos finitos/CFG para garantir validade sintática (ex.: JSON) na saída neural `(FONTE EXTERNA)`. **Atenção crítica `(INFERÊNCIA)`:** restrição sintática garante *formato válido*, **nunca** *veracidade factual* — por isso toda saída continua entrando como `NAO_VERIFICADA`.

---

## 5. Matriz Consolidada de Riscos do Projeto

| ID | Categoria | Descrição do Risco | Prob. | Impacto | Mitigação Proposta `(PROPOSTA)` |
|---|---|---|---|---|---|
| **R-01** | Escopo / Expectativa | Esperar competências de LLMs comerciais (extração complexa, conversa geral factual) de um modelo de 14M–32M treinado na T4. | Alta | Crítico | Declarar explicitamente limites de escala; separar validação de LM (PPL/BPB) da ponte de extração controlada no Integrado v0.1 (`D-007`, `D-017`). |
| **R-02** | Computação (GPU) | Usar `bfloat16` ou `flash-attn` na T4 (`sm_75`), causando falha de execução ou fallback lento não detectado. | Alta | Alto | Travar FP16 AMP + `GradScaler` + PyTorch `SDPA` Memory-Efficient com teste automatizado de backend no startup (`D-011`). |
| **R-03** | Computação (CPU/Colab) | OOM nos 12,67 GB de RAM do sistema ou desconexão abrupta do Colab perdendo horas de treino, ou gargalo de I/O lendo direto do Drive FUSE. | Alta | Alto | Estagiar shards pré-tokenizados (`memmap` / `uint16`) no disco local (`/content`), checkpoints incrementais a cada N minutos com upload assíncrono + verificação SHA-256 no Drive (`D-021`). |
| **R-04** | Dados / Licenças / LGPD | Incorporar texto de web crawl com copyright incerto, licença incompatível (NC/ND/restrita) ou PII (CPF, nomes privados, e-mails). | Média | Crítico | Allowlist estrita de fontes com licença verificada, manifesto de proveniência por fonte, filtro determinístico de PII e aprovação humana prévia antes de qualquer download (`D-008`, `D-020`). |
| **R-05** | Avaliação | Vazamento de dados (*data leakage*) entre treino e validação/teste por duplicatas, quase-duplicatas ou divisão por chunk em vez de documento/fonte. | Média | Alto | Deduplicação exata (SHA-256) + aproximada (MinHash LSH) **antes** do split; divisão estrita por documento/domínio; congelamento do conjunto de teste com hash imutável (`D-022`). |
| **R-06** | Cognitivo (Lógica) | Ciclos de justificativa ($A \to B \to A$) criando auto-sustentação espúria ou propagação em loop infinito; ou explosão sob conflito. | Média | Alto | Semântica Belnap–Dunn 4-valores + JTMS com verificação estrita de fundamentação (*well-foundedness*) e detecção de ciclos em `EXP-C7` (`D-012`). |
| **R-07** | Segurança Cognitiva | Envenenamento da memória por saídas neurais alucinadas ou ataque Sybil (múltiplas fontes falsas repetindo a mesma afirmação para "vencer" por contagem). | Média | Crítico | Quarentena obrigatória (`NAO_VERIFICADA`), escrita controlada por política (`MemoryWritePolicy`), e proibição de resolução por contagem bruta de fontes não independentes (`D-015`, `D-016`, `D-020`). |
| **R-08** | Engenharia / Manutenção | Acoplamento acidental em scripts monolíticos de notebook Colab; incompatibilidade entre pastas numeradas (`02_NEURAL_MODEL`) e imports Python. | Alta | Médio | Pacote Python estruturado via `pyproject.toml` com `package-dir` mapeado para as pastas oficiais, testes `pytest` automatizados e notebooks apenas como *thin runners* (`THOTH_IMPLEMENTATION_ROADMAP_v0.1.md`). |

---

## 6. Conclusão da Auditoria

Os documentos v0.1 fornecem uma fundação ética, metodológica e de governança exemplar `(FATO DA PASTA)`. Contudo, o projeto ainda **não está pronto para codificação imediata** sem antes resolver as 6 inconsistências documentais, congelar os contratos entre componentes, definir realisticamente o escopo da ponte neural-cognitiva para um modelo de 14M–32M parâmetros na T4 e aprovar as decisões abertas registradas em `THOTH_DECISION_REGISTER_v0.1.md` `(INFERÊNCIA)` `(PROPOSTA)`.
