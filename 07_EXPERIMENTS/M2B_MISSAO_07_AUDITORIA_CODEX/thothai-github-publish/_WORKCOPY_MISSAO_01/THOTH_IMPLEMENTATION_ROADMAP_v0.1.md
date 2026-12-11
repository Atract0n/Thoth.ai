# THOTH_IMPLEMENTATION_ROADMAP_v0.1 — Arquitetura de Diretórios, Módulos e Plano de Marcos

**Projeto:** THOTH.ai  
**Versão:** 0.1 (Proposta de engenharia — pendente de revisão e aprovação)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01/THOTH_IMPLEMENTATION_ROADMAP_v0.1.md`  
**Destino sugerido pós-aprovação:** `11_DOCUMENTATION/roadmaps/THOTH_IMPLEMENTATION_ROADMAP_v0.1.md` `(PROPOSTA)`

> **Princípio de compatibilidade estrutural `(FATO DA PASTA: Carta §7; Prompt §11)`:** todas as pastas oficiais `00_FOUNDATION` a `12_BACKUPS` são preservadas intactas, sem renomeação nem reorganização. Todo código, teste, configuração, dado, log e checkpoint é alocado dentro de sua pasta oficial correspondente.

---

## 1. Árvore de Diretórios Proposta (Compatível com as 13 Pastas Oficiais) `(PROPOSTA)`

### 1.1 Solução de Engenharia para Imports Python em Pastas Numeradas `(INFERÊNCIA)`
Em Python, nomes de diretórios iniciados por dígitos (`02_NEURAL_MODEL`, `03_COGNITIVE_ARCHITECTURE`) **não são identificadores válidos de módulo** (`import 02_NEURAL_MODEL` causa `SyntaxError`). Para manter 100% da estrutura oficial do Drive **sem** duplicar código nem recorrer a hacks frágeis de `sys.path`, propõe-se um único arquivo `pyproject.toml` na raiz (após aprovação) usando `package-dir` do `setuptools` para mapear subpacotes Python limpos diretamente às pastas oficiais:
- `thoth_neural` → `02_NEURAL_MODEL/src/thoth_neural`
- `thoth_cognitive` → `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive`
- `thoth_memory` → `04_MEMORY/src/thoth_memory`
- `thoth_runtime` → `09_INTEGRATION_RUNTIME/src/thoth_runtime`

Assim, `pip install -e .` (tanto localmente quanto no Colab) expõe imports limpos (`from thoth_cognitive.engine import CognitiveEngine`) preservando integralmente a taxonomia oficial de 13 pastas!

### 1.2 Mapa Completo de Diretórios e Separação Código / Dados / Logs / Checkpoints

```text
Thoth.ai/
├── pyproject.toml                       # [NOVO pós-aprovação] Mapeamento package-dir + deps fixadas
├── LICENSE                              # [NOVO pós-aprovação D-019] Licença oficial do THOTH.ai
├── THIRD_PARTY_LICENSES.md              # [NOVO pós-aprovação] Registro de bibliotecas permitidas e licenças
├── .gitignore                           # [NOVO pós-aprovação] Impede versionar dados brutos/checkpoints no Git
│
├── 00_FOUNDATION/                       # [PRESERVADA] Governança, decisões e especificações aprovadas
│   ├── THOTH.ai — Carta de Fundação e Plano de Construção v0.1.docx      (ORIGINAL — INTACTO)
│   ├── THOTH.ai — Especificação Técnica Inicial v0.1.docx                (ORIGINAL — INTACTO)
│   ├── THOTH.ai — Prompt Mestre para Gemini _ Missão 01.docx             (ORIGINAL — INTACTO)
│   ├── THOTH_TECHNICAL_SPEC_v0.2.md     # (após aprovação)
│   └── THOTH_DECISION_REGISTER_v0.1.md  # (após aprovação)
│
├── 01_RESEARCH/                         # Literatura, auditorias, notas e revisões bibliográficas
│   ├── audits/GEMINI_REVIEW_THOTH_v0.1.md
│   └── bibliography/references_verified.bib
│
├── 02_NEURAL_MODEL/                     # Código do modelo neural, tokenizador e testes unitários
│   ├── docs/THOTH_NEURAL_DESIGN_v0.1.md
│   ├── src/thoth_neural/
│   │   ├── config.py                    # Dataclasses/Pydantic (A-Nano, A-Small, A-Byte)
│   │   ├── layers.py                    # RMSNorm (FP32), RoPE (FP32), SwiGLU, CausalGQA (SDPA)
│   │   ├── model.py                     # ThothGPTModern + auditoria de init aleatório
│   │   ├── tokenizer.py                 # Wrapper SentencePiece/BPE + modo Byte-Level + SHA-256
│   │   ├── inference.py                 # Geração controlada (logprobs, seed, timeout)
│   │   └── adapter.py                   # Adaptador determinístico/restrito v0.1 (D-017)
│   └── tests/                           # pytest: shapes, causal mask, init audit, SDPA, FP16
│
├── 03_COGNITIVE_ARCHITECTURE/           # Núcleo simbólico-evidencial FDE-JTMS-BR (CPU pura)
│   ├── docs/THOTH_COGNITIVE_DESIGN_v0.1.md
│   ├── src/thoth_cognitive/
│   │   ├── entities.py                  # 7 entidades canônicas + proposition_key
│   │   ├── fde_semantics.py             # Avaliação Belnap-Dunn 4-valores + NAO_VERIFICADA
│   │   ├── jtms.py                      # Grafo de justificativas, propagação localizada, anti-ciclo
│   │   ├── inference_engine.py          # Regras R1-R5 (Guarded Defeasible MP, bloqueio sob conflito)
│   │   ├── revision.py                  # Política P-REV-01, anti-Sybil, RevisionEvent, abstenção
│   │   └── baselines.py                 # Baselines B1 (clássico), B2 (LWW), B3 (FDE puro) p/ EXP-C
│   └── tests/                           # pytest cobrindo EXP-C1 a EXP-C8
│
├── 04_MEMORY/                           # Camada de persistência governada (4 camadas + SQLite WAL)
│   ├── procedural/
│   │   ├── rules_v0.1.yaml              # Regras de inferência versionadas (read-only em v0.1)
│   │   ├── revision_policy_v0.1.yaml    # Política P-REV-01
│   │   └── write_policy_v0.1.yaml       # Política P-MEM-01
│   ├── src/thoth_memory/
│   │   ├── schema.sql                   # SQLite WAL: event_log + projeções + idempotency_ledger
│   │   ├── working_memory.py            # Memória de trabalho com TTL por sessão
│   │   ├── episodic_store.py            # Log imutável de interações/propostas/erros
│   │   ├── semantic_store.py            # Event sourcing SHA-256 + projeções + rollback determinístico
│   │   └── write_policy.py              # Portão obrigatório MemoryWritePolicy (barreira anti-bypass)
│   └── tests/                           # pytest: hash chain, idempotência, policy 403, rollback
│
├── 05_DATASETS/                         # SOMENTE dados, manifestos, licenças e ETL (separado de código de modelo)
│   ├── manifests/                       # JSONs de proveniência, licença SPDX e SHA-256 por fonte
│   ├── scripts/                         # Ingestão, filtro PII/LGPD, MinHash LSH, split, pré-tokenização
│   ├── raw/                             # Arquivos brutos imutáveis (populado só pós-aprovação D-008)
│   ├── processed/                       # Texto limpo/deduplicado
│   ├── splits/                          # train / val / test (congelado) + leakage_audit.json
│   └── tokenized/                       # Shards uint16 memmap + tokenizer.model + SHA-256
│
├── 06_TRAINING/                         # Scripts, configs e notebooks thin-runner para Colab T4
│   ├── configs/                         # YAMLs imutáveis (nano_smoke.yaml, small_v01.yaml, byte_ablation.yaml)
│   ├── scripts/                         # train.py, resume.py, checkpoint_io.py, profile_t4.py
│   └── notebooks/                       # Thin runners Colab (apenas montam Drive, estagiam shards e chamam scripts)
│
├── 07_EXPERIMENTS/                      # Protocolos, logs JSONL e artefatos por ID de experimento
│   ├── protocols/THOTH_EXPERIMENT_PLAN_v0.1.md
│   └── runs/                            # Subpastas EXP-N1..N8, EXP-C1..C8, EXP-I1..I5 (imutáveis após run)
│
├── 08_EVALUATION/                       # Avaliações consolidadas, baselines e relatórios finais
│   ├── scripts/                         # eval_ppl_bpb.py, eval_cognitive_suite.py, eval_integrated.py
│   └── reports/                         # Relatórios comparativos congelados v0.1
│
├── 09_INTEGRATION_RUNTIME/              # Contratos versionados, Orquestrador, logging e replay
│   ├── contracts/THOTH_INTERFACE_CONTRACTS_v0.1.md
│   ├── src/thoth_runtime/
│   │   ├── schemas.py                   # Pydantic v2 (contract_version 0.1.0, strict)
│   │   ├── errors.py                    # Taxonomia THOTH-ERR-*
│   │   ├── orchestrator.py              # Fluxo Neural -> Cognitive -> MemoryWritePolicy -> Response
│   │   ├── audit_logger.py              # Logs JSONL estruturados + W3C PROV-DM
│   │   └── replay.py                    # Executor de replay determinístico (EXP-I5)
│   ├── logs/                            # Logs JSONL de execução integrada
│   └── tests/                           # pytest cobrindo EXP-I1 a EXP-I5
│
├── 10_CHECKPOINTS_RELEASES/             # Checkpoints verificados por SHA-256 e releases aprovadas
│   ├── staging/                         # Checkpoints de experimentos em andamento
│   └── releases/                        # Somente versões promovidas por aprovação humana (D-021)
│
├── 11_DOCUMENTATION/                    # Manuais operacionais, roadmaps e guias de reprodução
│   └── roadmaps/THOTH_IMPLEMENTATION_ROADMAP_v0.1.md
│
└── 12_BACKUPS/                          # Backups periódicos do SQLite, manifestos e recuperação
    └── manifests/                       # Checksums de integridade dos backups
```

---

## 2. Matriz de Responsabilidades por Módulo `(PROPOSTA)`

| Módulo | Responsabilidade Principal | Dependências | Interface Pública | Testes Obrigatórios | Critério de Conclusão |
|---|---|---|---|---|---|
| **`thoth_runtime.schemas`** | Esquemas Pydantic v2 versionados (`0.1.0`) e erros `THOTH-ERR-*` | `pydantic>=2.0` | `Envelope`, `NeuralProposal`, `ValidationDecision`, `MemoryWriteRequest`, `OrchestratorResponse`, `ThothError` | Validação positiva/negativa, rejeição de campos extras, versão incompatível | 100% dos exemplos JSON de `THOTH_INTERFACE_CONTRACTS_v0.1.md` validados em `pytest`. |
| **`thoth_memory`** | 4 camadas de memória, SQLite WAL *append-only*, cadeia SHA-256, `MemoryWritePolicy`, rollback | `sqlite3` (stdlib), `thoth_runtime.schemas` | `WorkingMemory`, `EpisodicStore`, `SemanticStore`, `MemoryWritePolicy`, `rollback_to(seq)` | Integridade SHA-256, bloqueio `403` sem validação, idempotência (`EXP-I4`), rollback (`EXP-C8`) | Zero mutação destrutiva; replay reconstrói hash exato. |
| **`thoth_cognitive`** | Entidades canônicas, FDE 4-valores, JTMS acíclico, motor de inferência guardado, revisão `P-REV-01`, baselines | `thoth_memory`, `thoth_runtime.schemas`, `pyyaml` | `CognitiveEngine.evaluate()`, `ingest_evidence()`, `resolve_or_abstain()` | Suíte completa `EXP-C1`–`EXP-C8` + comparação contra B1/B2/B3 | 100% aprovação em `EXP-C1`–`EXP-C8` rodando em CPU < 10 s. |
| **`05_DATASETS/scripts`** | Ingestão licenciada, filtro LGPD/PII, deduplicação exata+MinHash, split por documento, shards `uint16` | `sentencepiece` ou `tokenizers`, `datasketch`/MinHash, `numpy` | CLI `ingest`, `clean_pii`, `dedup_split`, `train_tokenizer`, `build_shards` | Teste de 0% vazamento, auditoria PII em amostra sintética, reprodutibilidade de SHA-256 | Manifesto completo + `leakage_audit.json` com 0 duplicatas entre splits. |
| **`thoth_neural`** | `ThothGPTModern`, auditoria de inicialização aleatória, inferência controlada, adaptador v0.1 | `torch`, `numpy`, `thoth_runtime.schemas` | `ThothGPTModern`, `NeuralService.propose()`, `audit_random_init()` | `EXP-N1`, `EXP-N2` (CPU/T4), verificação de máscara causal e `SDPA` CUTLASS | `EXP-N1` e `EXP-N2` aprovados; 0 chamadas a pesos pré-treinados. |
| **`06_TRAINING/scripts`** | Loop FP16 AMP + `GradScaler`, checkpoint atômico local + verificação Drive SHA-256, profiling T4 | `thoth_neural`, `torch`, `psutil`, `pyyaml` | CLI `train.py`, `resume.py`, `profile_t4.py` | `EXP-N3`–`EXP-N8` na T4 | Treino estável em FP16, retomada verificada, avaliação única no teste congelado. |
| **`thoth_runtime.orchestrator`** | Mediação Neural → Cognitive → MemoryWritePolicy, timeouts, fail-closed, audit log e replay | `thoth_neural`, `thoth_cognitive`, `thoth_memory` | `Orchestrator.handle(request)`, `ReplayRunner.replay(log)` | `EXP-I1`–`EXP-I5` | 0% bypass de quarentena; 100% reprodutibilidade por replay. |

---

## 3. Marcos Sequenciais e Trilhas Paralelas (`M0` a `M6`) `(PROPOSTA)`

O roadmap prioriza o **menor caminho verificável** para demonstrar separadamente (1) um motor cognitivo de contradições em CPU (mais rápido e livre de dependência de GPU/corpus) e (2) um modelo neural próprio treinável na T4, evitando começar por coleta massiva ou treinamento caro `(FATO DA PASTA: Prompt §11)`.

```mermaid
flowchart LR
    M0["M0: Aprovação Humana + Verificação Drive/T4 (Portão de Governança)"]
    M1["M1: Fundação de Código + Contratos v0.1.0 + CI Local (pytest)"]
    M2B["M2-B (Trilha CPU): Memory SQLite + Cognitive FDE-JTMS-BR (EXP-C1..C8)"]
    M2A["M2-A (Trilha Dados): Corpus Licenciado + PII + Dedup + Splits + Tokenizador"]
    M3A["M3-A (Trilha T4): Thoth-GPT-Modern A-Nano + Smoke/Overfit/Profile (EXP-N1,N2,N6,N7)"]
    M4A["M4-A (Trilha T4): Treino A-Small + Checkpoint Drive + Ablação + Teste (EXP-N3,N4,N5,N8)"]
    M5["M5: Integração Controlada Neural+Cognitive+Memory (EXP-I1..I5)"]
    M6["M6: Auditoria Independente v0.1 + Decisão de Escala (Fase 5)"]

    M0 --> M1
    M1 --> M2B
    M1 --> M2A
    M2A --> M3A
    M3A --> M4A
    M2B --> M5
    M4A --> M5
    M5 --> M6
```

### 3.1 Detalhamento de Cada Marco

| Marco | Objetivo e Entregas Concretas | Dependências | Esforço Qualitativo `(INFERÊNCIA)` | Critério Objetivo de Conclusão (Portão) | Aprovação Humana Exigida |
|---|---|---|---|---|---|
| **M0 — Governança e Ambiente** | Classificar propostas da Missão 01 (`D-007`–`D-022`), incorporar documentos aprovados às pastas oficiais, inicializar Git, definir `LICENSE`, verificar quota real do Drive e ambiente Colab T4. | Conclusão da Missão 01 | Baixo (1–2 dias de revisão) | Decisões críticas (`D-008, D-009, D-010, D-012, D-015, D-017, D-019`) decididas; log real de quota do Drive salvo. | **Obrigatória (Top 5 decisões)** |
| **M1 — Base de Pacote e Contratos** | Criar `pyproject.toml`, `THIRD_PARTY_LICENSES.md`, `thoth_runtime.schemas` (`0.1.0`), `errors.py`, suíte `pytest` de contratos. | M0 | Baixo (2–3 dias) | `pip install -e .` e `pytest` 100% verdes com validação estrita de todos os payloads JSON. | Revisão rápida dos schemas finais |
| **M2-B — `Cognitive v0.1` + `Memory` (Trilha B — CPU)** | Implementar SQLite WAL *append-only*, `MemoryWritePolicy`, motor `FDE-JTMS-BR`, baselines B1/B2/B3 e executar `EXP-C1`–`EXP-C8`. | M1 | Médio (1–2 semanas) | **100% aprovação em `EXP-C1`–`EXP-C8`** + relatório comparativo `cognitive_v0.1_report.md` em `08_EVALUATION`. | **Portão de aprovação `Cognitive v0.1`** |
| **M2-A — Pipeline de Dados Licenciados (Trilha A)** | Baixar fontes **aprovadas em `D-008`**, rodar filtro PII/LGPD, deduplicação MinHash LSH, split congelado por documento, treino do tokenizador (8k/16k) e shards `uint16`. | M0 (`D-008`), M1 | Médio (1–2 semanas) | Manifesto com SHA-256 de todas as fontes; `leakage_audit.json` com 0% vazamento; amostra PII auditada manualmente. | **Aprovação do manifesto de corpus antes de treinar** |
| **M3-A — `Neural` Smoke & Profiling T4** | Implementar `ThothGPTModern`, `train.py` (FP16 AMP + `GradScaler` + `SDPA`), rodar `EXP-N1` (init), `EXP-N2` (overfit), `EXP-N6` (FP16) e `EXP-N7` (profiling T4). | M2-A (ou sintético para N1/N2) | Médio (1 semana) | Loss overfit < 0,05; 0 `NaN`; pico VRAM ≤ 12 GB e RAM ≤ 9 GB medidos na T4; `SDPA` CUTLASS confirmado. | Validação dos números reais da T4 vs. estimativa |
| **M4-A — `Neural v0.1` Treino, Ablação e Avaliação** | Rodar `EXP-N3` (A-Nano piloto), `EXP-N4` (checkpoint Drive + resume), `EXP-N8` (3 seeds + ablação Byte-Level em BPB), treinar `A-Small` e executar avaliação única `EXP-N5` no teste congelado. | M3-A | Médio-Alto (1–2 semanas, incluindo sessões Colab) | **100% aprovação em `EXP-N1`–`EXP-N8`**; checkpoint `A-Small` verificado no Drive; relatório `neural_v0.1_report.md`. | **Portão de aprovação `Neural v0.1` e promoção em `10_CHECKPOINTS_RELEASES`** |
| **M5 — `Integrated v0.1`** | Implementar `Orchestrator`, adaptador controlado (`D-017`), `audit_logger`, `replay.py` e executar `EXP-I1`–`EXP-I5`. | M2-B + M4-A | Médio (1 semana) | **100% aprovação em `EXP-I1`–`EXP-I5`**; 0% bypass de quarentena neural; replay determinístico comprovado. | **Portão de aprovação `Integrated v0.1`** |
| **M6 — Avaliação e Planejamento de Escala (Fase 5)** | Consolidar limites observados, comparar baselines externos (fora do núcleo, se decidido), planejar evolução para v0.2 (A100, corpus maior, calibração ECE, formalismo estendido). | M5 | Baixo-Médio (1 semana) | Relatório final v0.1 sem alegações extrapoladas; plano v0.2 submetido ao responsável. | **Decisão de seguir para v0.2 / escala** |

---

## 4. Nota Sobre Esqueleto de Código (Conformidade com Prompt §13)

Em aderência estrita à diretriz da Missão 01 (`Prompt §13`: *"priorize auditoria, pesquisa, especificação, contratos, pseudocódigo e plano de implementação. Não execute treinamento real, não consuma recursos de GPU, não baixe datasets e não faça alterações destrutivas"*):
- **Nenhum código executável foi criado nas pastas oficiais `02_NEURAL_MODEL` a `09_INTEGRATION_RUNTIME`**, preservando intacto o estado documental atual da pasta `Thoth.ai` `(FATO DA PASTA)`.
- Abaixo apresenta-se apenas o **pseudocódigo estrutural mínimo da fronteira crítica de governança** (`Orchestrator` → `Cognitive` → `MemoryWritePolicy`), demonstrando como os contratos se materializam sem ambiguidade no Marco `M1`/`M5` `(PROPOSTA)`:

```python
# PSEUDOCÓDIGO PROPOSTO (NÃO IMPLEMENTADO — TODO: criar em 09_INTEGRATION_RUNTIME/src/thoth_runtime/orchestrator.py após aprovação)

def handle_query(req: QueryRequest) -> OrchestratorResponse:
    # 1. Validar contrato e idempotência; registrar contexto na Memória de Trabalho (TTL)
    working_mem.put(req.envelope.request_id, req.payload, ttl_s=300)

    # 2. Ler contexto verificado (read-only) da Memória Semântica
    verified_ctx = semantic_store.query_relevant_claims(req.payload.topic)

    # 3. Solicitar proposta ao THOTH NEURAL (com timeout e degradação segura se 503)
    proposal: NeuralProposal | None = neural_client.propose_safe(req, verified_ctx)
    episodic_store.append_raw_proposal(req.envelope.request_id, proposal)

    # 4. Submeter SEMPRE ao THOTH COGNITIVE (proposta entra como TIER_0 / NAO_VERIFICADA)
    decision: ValidationDecision = cognitive_engine.evaluate(
        proposal=proposal,
        external_evidences=req.payload.attached_external_evidences,
        verified_ctx=verified_ctx,
    )

    # 5. Barreira estrita de escrita na Memória Semântica (INV-02)
    semantic_mutated = False
    if decision.any_semantic_write_permitted():
        # MemoryWritePolicy revalida independentemente: rejeita com THOTH-ERR-POLICY-403 se só houver proposta neural
        receipt = memory_write_policy.commit_if_authorized(decision, req.envelope)
        semantic_mutated = receipt.committed

    # 6. Montar resposta separando estritamente fatos validados, hipóteses não verificadas, conflitos e abstenções
    response = build_separated_response(req, proposal, decision, semantic_mutated)
    episodic_store.append_decision(req.envelope.request_id, response)
    return response
```

---

## 5. Riscos de Execução do Roadmap e Pontos de Controle `(INFERÊNCIA)` `(PROPOSTA)`

1. **Risco de bloqueio longo na curadoria de corpus (`M2-A`):** mitigado pelo paralelismo com `M2-B` (Trilha Cognitiva em CPU avança imediatamente) e pelo uso de lote sintético determinístico para validar `EXP-N1`/`EXP-N2` antes mesmo do corpus completo ficar pronto.
2. **Risco de desconexão Colab durante `M4-A`:** mitigado por checkpoint atômico a cada 15–20 minutos com cópia verificada por SHA-256 para o Drive e retomada validada previamente em `EXP-N4`.
3. **Risco de *scope creep* (tentar adicionar agentes autônomos, RAG amplo ou fine-tuning de instrução antes de fechar v0.1):** mitigado pelos portões objetivos `M2-B`, `M4-A` e `M5` — nenhuma funcionalidade fora do escopo entra antes da conclusão auditada dos 21 protocolos experimentais.
