# THOTH_DECISION_REGISTER_v0.1 — Registro de Decisões Fundadoras e Propostas Pendentes de Aprovação

**Projeto:** THOTH.ai  
**Versão:** 0.1 (Proposta consolidada — nenhuma proposta abaixo está aprovada automaticamente)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01/THOTH_DECISION_REGISTER_v0.1.md`  
**Destino sugerido pós-aprovação:** `00_FOUNDATION/THOTH_DECISION_REGISTER_v0.1.md` `(PROPOSTA)`

> **Governança `(FATO DA PASTA: Prompt §3, §15)`:** As decisões `D-001` a `D-006` são reproduções fiéis das decisões já registradas na `Carta de Fundação v0.1`. Todas as entradas `D-007` a `D-022` são **propostas técnicas `(PROPOSTA)`** aguardando classificação explícita do responsável pelo projeto como **Aceitar**, **Revisar**, **Testar** ou **Rejeitar** `(PENDENTE DE VALIDAÇÃO)`.

---

## 1. Decisões Já Registradas na Fundação (`D-001` a `D-006`) `(FATO DA PASTA)`

| ID | Tema | Registro Original (`Carta de Fundação v0.1`, §11) | Estado |
|---|---|---|---|
| **D-001** | Identidade | THOTH.ai é um projeto independente, com raiz própria no Google Drive (`Thoth.ai`). | Registrada em v0.1 |
| **D-002** | Objetivo | Desenvolver um modelo neural próprio e uma arquitetura cognitiva própria, integrados em um único sistema. | Registrada em v0.1 |
| **D-003** | Treinamento | O modelo neural central começará com pesos inicializados por nós; não utilizará pesos de modelos pré-treinados. | Registrada em v0.1 |
| **D-004** | Proveniência | Nenhum artefato ou resultado de outro projeto será considerado parte do Thoth sem revisão e decisão explícitas. | Registrada em v0.1 |
| **D-005** | Infraestrutura | T4 é o ambiente atualmente reportado para testes; A100 permanece possibilidade futura; armazenamento informado de 5 TB no Drive *(não verificado)*. | Registrada em v0.1 *(verificar quota)* |
| **D-006** | Estado científico | Os componentes são objetivos e especificações iniciais; não há alegação de modelo treinado ou arquitetura cognitiva validada. | Registrada em v0.1 |

---

## 2. Top 5 Decisões Mais Críticas (Bloqueantes Antes de Implementar) `(PROPOSTA)`

Antes de escrever a primeira linha de código ou baixar qualquer dado, o responsável precisa decidir prioritariamente estes **5 portões bloqueantes**:

1. **`D-008` — Allowlist de Corpus PT-BR, Licenças e Protocolo LGPD/PII:** bloqueia toda a Trilha A (Neural), pois nenhum dado pode ser baixado ou pré-processado sem aprovação explícita das fontes permitidas (ex.: Wikipédia PT CC BY-SA 4.0 + Legislação Federal Domínio Público + SciELO CC BY 4.0 + subconjunto permissivo do Carolina).
2. **`D-009` + `D-010` — Arquitetura e Escala Neural Inicial (`A-Nano 13,8M` + `A-Small 32,0M`, Decoder-Only + Subword 8k/16k vs. ablação Byte-Level):** define o envelope de compute viável na T4 (`sm_75`) e impede desperdiçar sessões Colab com modelos grandes demais ou kernels CUDA incompatíveis.
3. **`D-012` + `D-015` — Formalismo Cognitivo (`FDE-JTMS-BR`) e Política de Revisão/Abstenção (`P-REV-01`):** desbloqueia imediatamente a implementação da Trilha B (Cognitive v0.1 em CPU pura) e define exatamente o que constitui evidência discriminante vs. abstenção obrigatória.
4. **`D-016` + `D-017` — Quarentena Neural e Adaptador Estruturado na Ponte Neural → Cognitivo em v0.1:** resolve o maior risco de escopo/honestidade da Spec v0.1, garantindo que a integração v0.1 teste governança real sem exigir extração estruturada zero-shot impossível de um modelo de 14M–32M.
5. **`D-019` — Licença Própria do THOTH.ai e Governança de Dependências:** determina se o código, pesos e documentação do THOTH.ai serão permissivos (ex.: Apache-2.0/MIT), copyleft ou fechados — o que impacta diretamente a compatibilidade jurídica com fontes *ShareAlike* (como Wikipédia CC BY-SA 4.0).

---

## 3. Catálogo Completo de Decisões Propostas (`D-007` a `D-022`) `(PROPOSTA)` `(PENDENTE DE VALIDAÇÃO)`

### `D-007` — Escopo Linguístico e Tarefa Inicial do `THOTH NEURAL v0.1`
- **Proposta:** Fixar **português brasileiro (PT-BR)** como idioma primário e **modelagem de linguagem causal (previsão do próximo token)** como tarefa única do núcleo neural v0.1, avaliada intrinsecamente por Loss, PPL e BPB.
- **Benefício:** Foco claro e mensurável alinhado à Spec §8; evita dispersão multilíngue em orçamento de 14M–32M parâmetros.
- **Custo:** Menor volume de literatura/benchmarks prontos em PT-BR em comparação ao inglês; exige curadoria própria de fontes.
- **Risco:** Mistura involuntária de PT-PT e PT-BR em fontes como Wikipédia PT.
- **Alternativa Descartada:** Modelo bilíngue PT+EN ou multitarefa instruído em v0.1 (dilui capacidade em 14M–32M parâmetros e exige dados de instrução sintéticos de LLMs externos, violando o espírito de independência).
- **Evidência:** Spec v0.1 §3, §8 `(FATO DA PASTA)`; Eldan & Li (2023) mostram que coerência em modelos minúsculos exige distribuição focada `(FONTE EXTERNA)`.
- **Decisão do Responsável:** `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar`

### `D-008` — Seleção de Fontes Candidatas do Corpus v0.1 e Filtro LGPD/PII
- **Proposta:** Aprovar um **Corpus Piloto PT-BR de Alta Proveniência** composto exclusivamente por: (1) Wikipédia PT (`CC BY-SA 4.0`), (2) Legislação/Atos Oficiais Federais (Domínio Público — Lei 9.610/98 Art. 8º IV, excluindo autos judiciais com dados pessoais), (3) SciELO Brasil filtrado programaticamente para `CC BY 4.0`, e (4) opcionalmente subconjunto estritamente permissivo/domínio público do Carolina USP — todos submetidos a filtro determinístico de PII (LGPD) e deduplicação pré-split.
- **Benefício:** Rastreabilidade legal clara por documento, baixo ruído web e volume suficiente (~300M–650M+ tokens após limpeza, a medir) para A-Nano/A-Small.
- **Custo:** Esforço inicial de ETL/scripts de extração e validação de metadados de licença.
- **Risco:** Dependência jurídica da cláusula *ShareAlike* (`CC BY-SA 4.0`) caso o projeto adote licença proprietária fechada (ver `D-019`); heterogeneidade de registro (enciclopédico + jurídico + científico).
- **Alternativas Descartadas:** FineWeb-2 (`por_Latn`, ~257 GB, crawl web com copyright de terceiros incerto e PII residual) e brWaC (crawl 2018 sem licença uniforme por página) — adiados para avaliação futura.
- **Evidência:** Lei nº 9.610/1998 Art. 8º IV, política CC BY 4.0 SciELO, documentação Carolina USP e FineWeb2 `(FONTE EXTERNA)`; Lee et al. (2022) sobre deduplicação `(FONTE EXTERNA)`.
- **Decisão do Responsável:** `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar`

### `D-009` — Arquitetura e Escala do Primeiro Modelo Neural (`Thoth-GPT-Modern`)
- **Proposta:** Adotar Transformer Decoder-Only moderno (`Pre-RMSNorm + RoPE + SwiGLU + Weight Tying`, PyTorch puro) em duas configurações sequenciais: **`A-Nano` (13,77M, $T=512$)** para validação rápida de pipeline/debug e **`A-Small` (31,99M, GQA 8/4, $T=512\text{–}1024$)** como alvo principal de avaliação v0.1 na T4.
- **Benefício:** Estimativa de ~2,56–3,88 GB VRAM (folga ampla nos 14,56 GB da T4), ~1,5–3,5 h para 20N tokens Chinchilla no A-Small, zero compilação CUDA customizada, depuração transparente.
- **Custo:** Complexidade quadrática $O(T^2)$ em atenção (irrelevante em $T=512\text{–}1024$, limitante se futuramente exigir $T \ge 8192$).
- **Risco:** Capacidade expressiva estritamente limitada pela escala de 32M (não gera conhecimento factual confiável).
- **Alternativas Descartadas:** `Mamba / SSM` (compilação nativa frágil na T4 `sm_75` em Colab 2 vCPU/12,67 GB RAM), `Griffin-Lite` (penalidade de velocidade sem kernel fundido em PyTorch puro), modelos $\ge 88\text{M}$ (11–26 h na T4 por rodada, inviabilizando ablações).
- **Evidência:** Vaswani et al. (2017), Su et al. (2021), Zhang & Sennrich (2019), Shazeer (2020), Ainslie et al. (2023), Hoffmann et al. (2022) `(FONTE EXTERNA)` + cálculos analíticos em `THOTH_NEURAL_DESIGN_v0.1.md` `(INFERÊNCIA)`.
- **Decisão do Responsável:** `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar`

### `D-010` — Estratégia de Tokenização (Subword Primário + Ablação Byte-Level em BPB)
- **Proposta:** Treinar tokenizador **Subword (SentencePiece Unigram ou Byte-Level BPE)** exclusivamente no split de treino aprovado ($V=8.192$ em `A-Nano`, $V=16.384$ em `A-Small`) e rodar uma ablação controlada `A-Byte` ($V=260$) em `EXP-N8`, comparando ambas rigorosamente por **Bits-Per-Byte (BPB)**.
- **Benefício:** Evita penalidade de ~3,8×–4,5× no comprimento de sequência causada por diacríticos UTF-8 de 2 bytes em português, maximizando contexto semântico por FLOP na T4.
- **Custo:** Artefato adicional versionado (`tokenizer.model` + SHA-256); sensibilidade a mudanças futuras de domínio.
- **Risco:** Fragmentação de palavras raras se o corpus piloto for muito estreito.
- **Alternativa Descartada:** Adotar Byte-Level como única opção padrão antes de medir custo real na T4 (encarece FLOPs em ~4× para o mesmo texto).
- **Evidência:** Sennrich et al. (2016), Kudo & Richardson (2018), Xue et al. (2022) `(FONTE EXTERNA)`.
- **Decisão do Responsável:** `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar`

### `D-011` — Precisão Numérica e Backend de Atenção na T4 (`sm_75`)
- **Proposta:** Padronizar **FP16 AMP + `GradScaler`** (mantendo `RMSNorm`, `RoPE`, *loss* e estados `AdamW` em FP32) e PyTorch **`F.scaled_dot_product_attention`** com backend *Memory-Efficient* (CUTLASS) em `sm_75`; habilitar `bfloat16` automaticamente apenas se `compute_capability >= (8, 0)` (ex.: futura A100).
- **Benefício:** Compatibilidade 100% nativa com Turing `sm_75` sem erros de runtime nem instalação de `flash-attn`.
- **Custo:** Requer monitoramento ativo de `grad_scale` e *overflow* FP16 (`EXP-N6`).
- **Risco:** Instabilidade numérica em LR alto se camadas de normalização/loss forem acidentalmente mantidas em FP16.
- **Alternativas Descartadas:** `bfloat16` (sem suporte em hardware na T4), `flash-attn` v2 (exige Ampere `sm_80+`), FP32 puro (perde até ~8× de throughput Tensor Core: 8,1 vs. 65 TFLOPS).
- **Evidência:** NVIDIA T4 Datasheet e documentação PyTorch SDPA `(FONTE EXTERNA)`; Micikevicius et al. (2018) `(FONTE EXTERNA)`.
- **Decisão do Responsável:** `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar`

### `D-012` — Formalismo Híbrido do `THOTH COGNITIVE v0.1` (`FDE-JTMS-BR`)
- **Proposta:** Combinar em camadas distintas: **(1) Belnap–Dunn FDE 4-valores** ($\mathbf{T},\mathbf{F},\mathbf{B},\mathbf{N}$) + estado `NAO_VERIFICADA` (semântica anti-explosão); **(2) JTMS fundamentado** (grafo de justificativas, propagação localizada, bloqueio de ciclos); **(3) Revisão de Base de Hansson + Abstenção Cética inspirada em Dung**.
- **Benefício:** Resolve simultaneamente preservação de conflitos, não explosão, rastreabilidade, invariância de nós ortogonais, ciclos e abstenção em tempo polinomial/linear em CPU pura.
- **Custo:** Maior rigor de especificação do que um banco chave-valor simples.
- **Risco:** Expressividade proposicional/relacional restrita a triplas estruturadas em v0.1 (sem quantificadores de primeira ordem completos).
- **Alternativas Descartadas:** Lógica clássica (explode ou falha em contradições), Priest LP (3 valores — não distingue ignorância $\mathbf{N}$), ATMS (pior caso exponencial), AGM puro sobre conjuntos fechados (intratável e proíbe manter conflito aberto).
- **Evidência:** Dunn (1976), Belnap (1977), Doyle (1979), Hansson (1999), Dung (1995) `(FONTE EXTERNA)`.
- **Decisão do Responsável:** `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar`

### `D-013` — Unificação da Memória em 4 Camadas e Persistência SQLite *Append-Only*
- **Proposta:** Unificar a taxonomia em **4 camadas** (Trabalho, Episódica, Semântica, Procedural — resolvendo `CONF-01`) e persistir Memória Episódica e Semântica em **SQLite (modo WAL)** com tabela *append-only* `event_log` encadeada por SHA-256 + projeções materializadas; manter Memória Procedural em YAML/JSON versionado (somente leitura em v0.1).
- **Benefício:** Zero infraestrutura de servidor, transações ACID, auditoria criptográfica de integridade, rollback determinístico sem deleção de histórico e cópia trivial com SHA-256 para o Google Drive.
- **Custo:** Concorrência de escrita limitada a 1 escritor simultâneo (adequado para protótipo/experimento v0.1).
- **Risco:** Evolução futura para alto volume multiusuário exigirá migração de adaptador (ex.: PostgreSQL), mitigável isolando interface de repositório (`MemoryRepository`).
- **Alternativas Descartadas:** Neo4j/PostgreSQL em v0.1 (complexidade operacional alta em Colab efêmero); arquivos JSON soltos (sem ACID e propensos a corrupção parcial).
- **Evidência:** Tulving (1972), Laird (2012), W3C PROV-DM (2013) `(FONTE EXTERNA)`; `CONF-01` `(FATO DA PASTA)`.
- **Decisão do Responsável:** `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar`

### `D-014` — Modelo de 7 Entidades Cognitivas Canônicas
- **Proposta:** Padronizar `Source`, `Claim`, `Evidence`, `Justification`, `Conflict`, `Inference` e `RevisionEvent` (resolvendo `CONF-02`), adotando representação estruturada `(subject_id, predicate_id, object_value, polarity, scope)` em `Claim`.
- **Benefício:** Alinha completamente Especificação, Contratos, Banco de Dados e Prompt Mestre; separa execução (`Inference`) de dependência persistente (`Justification`).
- **Custo:** Exige normalização canônica de proposições na entrada.
- **Risco:** Proposições em linguagem natural livre não normalizadas podem passar despercebidas como conflito (mitigado no escopo v0.1 estruturado e registrado para evolução futura).
- **Alternativa Descartada:** Manter apenas 6 entidades sem `Inference` (perde rastreabilidade de tentativas bloqueadas `BLOCKED_CONFLICT`/`BLOCKED_CYCLE`).
- **Evidência:** Spec §4 e Prompt §8 `(FATO DA PASTA)`.
- **Decisão do Responsável:** `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar`

### `D-015` — Política Explícita de Revisão Evidencial e Abstenção (`P-REV-01`)
- **Proposta:** Usar política determinística baseada em **grupos de independência de fontes** (defesa anti-Sybil), derrotadores `UNDERCUTS`/`RETRACTION_NOTICE` e hierarquia ordinal explícita de evidências (`HIGH_PRIMARY > MEDIUM_CORROBORATED > LOW_PRELIMINARY`), proibindo pesos numéricos mágicos e exigindo **abstenção obrigatória** em qualquer empate ou incomparabilidade.
- **Benefício:** Decisões 100% explicáveis, auditáveis, imunes a ataque Sybil por repetição de cópias e livres de números heurísticos arbitrários.
- **Custo:** Menor granularidade probabilística contínua em v0.1 (que poderá ser adicionada via bilattices graduados/evidência bayesiana apenas quando houver dados empíricos para calibração).
- **Risco:** Necessidade de classificar criteriosamente `reliability_tier` e `independence_group_id` na ingestão de `Source`.
- **Alternativa Descartada:** Soma ponderada ad-hoc de scores de confiança não calibrados (vulnerável a ataque Sybil e pseudoprecisão numérica).
- **Evidência:** Pollock (1987), Dung (1995), Guo et al. (2017) `(FONTE EXTERNA)`.
- **Decisão do Responsável:** `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar`

### `D-016` — Contratos Versionados (`0.1.0`) e Quarentena de Saídas Neurais
- **Proposta:** Validar 100% das chamadas internas via JSON Schema / Pydantic v2 (`additionalProperties: false`, SemVer `0.1.0`), com `idempotency_key`, timeouts, códigos `THOTH-ERR-*` e política fail-closed (`P-MEM-01`) bloqueando qualquer gravação de `NeuralProposal` (`NAO_VERIFICADA`) na Memória Semântica.
- **Benefício:** Garante em código (e não apenas em documento) a fronteira de segurança entre geração probabilística e memória confirmada (`INV-02`).
- **Custo:** Overhead leve de serialização/validação (~1–3 ms por chamada, desprezível frente à inferência neural).
- **Risco:** Rigidez de schema durante prototipação rápida (mitigada por versionamento explícito).
- **Alternativa Descartada:** Dicionários Python livres sem contrato (alto risco de vazamento silencioso de saída neural para memória).
- **Evidência:** Spec §6 `(FATO DA PASTA)`; Garcez & Lamb (2023), Kautz (2022) `(FONTE EXTERNA)`.
- **Decisão do Responsável:** `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar`

### `D-017` — Ponte Neural → Cognitivo em v0.1 via Adaptador Controlado
- **Proposta:** Na integração v0.1, desacoplar explicitamente a geração textual do modelo neural pequeno (14M–32M) de um **Adaptador de Proposta Estruturada** (parser determinístico de padrões ou decodificação guiada por gramática finita em micro-domínio — Willard & Louf, 2023), registrando separadamente a proveniência do modelo e a do adaptador.
- **Benefício:** Elimina a principal armadilha de inviabilidade da Spec v0.1 §6 (`R-01`), permitindo testar os protocolos integrados `EXP-I1`–`EXP-I5` de modo honesto e mensurável.
- **Custo:** Restringe a integração v0.1 a micro-domínios com predicados conhecidos.
- **Risco:** Confundir sucesso do adaptador com capacidade de compreensão do modelo neural — mitigado por separação obrigatória de métricas nos relatórios.
- **Alternativa Descartada:** Esperar que um LM de 14M–32M treinado do zero extraia JSON/citações confiáveis em texto livre (inviável empiricamente nessa escala).
- **Evidência:** Willard & Louf (2023) [arXiv:2307.09702](https://arxiv.org/abs/2307.09702) `(FONTE EXTERNA)`; análise de capacidade de 14M–32M `(INFERÊNCIA)`.
- **Decisão do Responsável:** `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar`

### `D-018` — Execução Paralela das Trilhas Cognitive (CPU) e Neural (T4)
- **Proposta:** Iniciar a **Trilha B (`THOTH COGNITIVE` + `MEMORY` em CPU pura)** imediatamente após aprovação das decisões cognitivas, em paralelo com a **Trilha A (curadoria de corpus + `THOTH NEURAL` na T4)**, resolvendo `CONF-03`.
- **Benefício:** Permite entregar e validar `Cognitive v0.1` (`EXP-C1`–`EXP-C8`) em dias, sem depender de GPU Colab nem do término da limpeza do corpus.
- **Custo:** Coordenação de contratos compartilhados (já mitigada por congelar `contract_version: 0.1.0` no Marco `M1`).
- **Risco:** Baixo (pilares são desacoplados por design).
- **Alternativa Descartada:** Bloquear o protótipo cognitivo até o término do treinamento neural.
- **Evidência:** Carta §10 e Prompt §11 `(FATO DA PASTA)`.
- **Decisão do Responsável:** `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar`

### `D-019` — Licença Própria do Projeto THOTH.ai e Matriz de Dependências
- **Proposta:** Definir formalmente a licença do código, documentação e pesos próprios do THOTH.ai (opções recomendadas para análise jurídica/estratégica do responsável: **Apache-2.0** para código aberto permissivo com proteção de patentes, **MIT**, **AGPL/GPL**, ou **Proprietária/Todos os direitos reservados**) e criar `LICENSE` + `THIRD_PARTY_LICENSES.md` listando PyTorch (BSD-3-Clause), SentencePiece/tokenizers (Apache-2.0), Pydantic (MIT), pytest (MIT) e SQLite (Public Domain).
- **Benefício:** Segurança jurídica antes de qualquer ingestão de corpus (especialmente quanto a licenças `CC BY-SA 4.0` vs. `CC BY 4.0` / Domínio Público).
- **Custo:** Decisão estratégica do responsável (zero custo técnico).
- **Risco:** Ingerir fontes `CC BY-SA` ou `NC` sem ter definido o modelo de licenciamento/distribuição do projeto.
- **Alternativa Descartada:** Postergar definição de licença até depois do treinamento.
- **Evidência:** Ausência de arquivo `LICENSE` na pasta `(FATO DA PASTA)`.
- **Decisão do Responsável:** `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` *(especificar licença escolhida)*

### `D-020` — Segurança, LGPD e Defesa Contra Envenenamento Cognitivo
- **Proposta:** Adotar 3 salvaguardas desde v0.1: (1) sanitização determinística de PII (LGPD) antes da tokenização; (2) defesa anti-Sybil via `independence_group_id` em `Source`; (3) proibição de autonomia de escrita semântica por padrão (`write_autonomy_enabled = False`) e modo *read-only* automático em caso de violação da cadeia SHA-256 (`THOTH-ERR-INTEGRITY-500`).
- **Benefício:** Mitiga riscos éticos, legais (LGPD) e de corrupção silenciosa da base de conhecimento (`R-04`, `R-07`).
- **Custo:** Pequeno esforço adicional nos módulos de ingestão e política.
- **Risco:** Falsos positivos no filtro regex de PII (mitigado por amostra de auditoria manual de 200 documentos).
- **Alternativa Descartada:** Tratar segurança e privacidade apenas em fases tardias.
- **Evidência:** Carta §5 e Spec §8 `(FATO DA PASTA)`; Lei nº 13.709/2018 (LGPD) `(FONTE EXTERNA)`.
- **Decisão do Responsável:** `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar`

### `D-021` — Governança de Checkpoints, Quota Real do Drive e Integridade
- **Proposta:** Antes da Fase 2, executar verificação real de quota no Google Drive (confirmando os 5 TB reportados); exigir salvamento atômico local + cópia para `10_CHECKPOINTS_RELEASES` + confirmação de igualdade SHA-256; promover checkpoint para `releases/` somente após aprovação em `EXP-N1`–`EXP-N8` e aprovação humana explícita.
- **Benefício:** Previne perda silenciosa de progresso em sessões Colab efêmeras e corrupção de arquivos no Drive FUSE.
- **Custo:** ~10–30 segundos adicionais por checkpoint para cálculo de SHA-256 e upload.
- **Risco:** Quota ou latência do Drive abaixo do esperado se não verificado antecipadamente.
- **Alternativa Descartada:** Gravar checkpoints diretamente via `torch.save` no mount FUSE do Drive sem staging local (alto risco de corrupção em desconexão).
- **Evidência:** Carta §5, §6 e Spec §9 `(FATO DA PASTA)`.
- **Decisão do Responsável:** `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar`

### `D-022` — Protocolo de Split Congelado e Honestidade de Calibração
- **Proposta:** Congelar o split de teste (5% por documento/fonte, deduplicado) com hash SHA-256 imutável antes do primeiro treino; exigir que toda saída neural reporte `calibration_status = "UNCALIBRATED"` e `calibrated_confidence = null` até que exista um protocolo formal de calibração em validação separada com medição de **ECE** e **Brier Score** (Guo et al., 2017).
- **Benefício:** Impede *overfitting* implícito ao teste e elimina métricas de confiança ilusórias.
- **Custo:** Disciplina rigorosa de execução única do script de avaliação final.
- **Risco:** Tentação de reajustar hiperparâmetros após ver resultado de teste (bloqueada por governança de split).
- **Evidência:** Carta §5 `(FATO DA PASTA)`; Guo et al. (2017) [arXiv:1706.04599](https://arxiv.org/abs/1706.04599), Geifman & El-Yaniv (2017) [arXiv:1705.08500](https://arxiv.org/abs/1705.08500) `(FONTE EXTERNA)`.
- **Decisão do Responsável:** `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar`
