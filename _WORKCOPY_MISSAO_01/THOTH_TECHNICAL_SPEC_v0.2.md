# THOTH_TECHNICAL_SPEC_v0.2 — Especificação Técnica Consolidada

**Projeto:** THOTH.ai  
**Versão:** 0.2 (Proposta de evolução documental — pendente de revisão e aprovação)  
**Data:** 07/12/2026  
**Substitui (sem apagar ou sobrescrever):** `00_FOUNDATION/THOTH.ai — Especificação Técnica Inicial v0.1.docx` `(FATO DA PASTA)`  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01/THOTH_TECHNICAL_SPEC_v0.2.md`  
**Destino sugerido pós-aprovação:** `00_FOUNDATION/THOTH_TECHNICAL_SPEC_v0.2.md` (mantendo v0.1 arquivada como registro histórico) `(PROPOSTA)`

---

## 1. Histórico de Versões e Rastreamento de Mudanças (v0.1 → v0.2)

Em observância estrita às regras de integridade documental `(FATO DA PASTA: Carta §5)`, os arquivos originais v0.1 permanecem intactos. A tabela abaixo documenta exatamente o que mudou nesta proposta v0.2 e por quê:

| Área | Estado em v0.1 `(FATO DA PASTA)` | Evolução Proposta em v0.2 `(PROPOSTA)` | Motivo / Referência | Status |
|---|---|---|---|---|
| **Taxonomia de Memória** | Divergente: 3 tipos na Carta (§4.2) vs. 4 tipos na Spec (§5). | Unificada em **4 camadas** (Trabalho, Episódica, Semântica, Procedural) com persistência inicial em SQLite *append-only* + cadeia SHA-256. | Resolver `CONF-01`; tornar auditoria e rollback implementáveis (`D-013`). | `(PENDENTE DE VALIDAÇÃO)` |
| **Entidades Cognitivas** | 6 entidades na Spec (§4), omitindo `Inference`. | **7 entidades canônicas** (`Source`, `Claim`, `Evidence`, `Justification`, `Conflict`, `Inference`, `RevisionEvent`) + forma canônica de proposição. | Resolver `CONF-02`; alinhar com requisitos de auditoria (`D-014`). | `(PENDENTE DE VALIDAÇÃO)` |
| **Formalismo Cognitivo** | "Ainda não escolhido" (Spec §4). | Arquitetura híbrida em camadas **`FDE-JTMS-BR`**: Belnap–Dunn 4 valores + `NAO_VERIFICADA` + JTMS fundamentado + Revisão de Base + Abstenção Cética. | Resolver lacuna formal com mecanismos complementares (`D-012`, `D-015`). | `(PENDENTE DE VALIDAÇÃO)` |
| **Arquitetura Neural e T4** | "Decoder-only candidato", sem especificações de precisão/VRAM/T4 `sm_75`. | `Thoth-GPT-Modern` (`A-Nano 13,8M` e `A-Small 32,0M`), FP16 AMP + `GradScaler` + PyTorch `SDPA` CUTLASS; BF16 e FlashAttention-2 vedados na T4. | Aderência às restrições reais de Turing `sm_75` e 12,67 GB CPU RAM (`D-009`, `D-011`). | `(PENDENTE DE VALIDAÇÃO)` |
| **Ponte Neural → Cognitivo** | Spec §6 assumia extração estruturada direta pelo modelo neural pequeno. | Explicitação da camada de **Adaptador/Extrator Controlado** em v0.1 e quarentena obrigatória `NAO_VERIFICADA`; separação de métricas do LM e do extrator. | Corrigir risco crítico `R-01`; honestidade científica sobre limites de 14M–32M (`D-017`). | `(PENDENTE DE VALIDAÇÃO)` |
| **Escopo dos Experimentos** | Spec §7 mesclava testes puramente cognitivos sob o rótulo "integrado" e citava baseline contraditório. | Separação rigorosa em 3 suítes: Neural (`EXP-N1`–`N8`), Cognitive (`EXP-C1`–`C8`) e Integrada (`EXP-I1`–`I5`), com baselines formais corretos. | Resolver `CONF-04` e `CONF-05`; ver `THOTH_EXPERIMENT_PLAN_v0.1.md`. | `(PENDENTE DE VALIDAÇÃO)` |
| **Sequenciamento de Fases** | Numeração sequencial (Fase 2 → Fase 3) na Carta §8 vs. paralelo na Carta §10. | Execução em **duas trilhas paralelas** (Trilha A Neural + Trilha B Cognitive em CPU) convergindo na Fase 4. | Resolver `CONF-03`; acelerar entrega verificável sem bloquear no corpus (`D-018`). | `(PENDENTE DE VALIDAÇÃO)` |

---

## 2. Identidade, Escopo e Invariantes do Sistema

1. **Identidade:** THOTH.ai é um projeto independente de pesquisa e engenharia com raiz exclusiva em `Thoth.ai` `(FATO DA PASTA: D-001)`.
2. **Definição operacional de "do zero" `(FATO DA PASTA: D-003; Carta §2)`:**
   - O modelo neural central (`THOTH NEURAL`) é especificado pelo projeto, inicializado aleatoriamente sob `seed` registrada e treinado exclusivamente pelo projeto. **Nenhum peso de LLM pré-treinado pode inicializar ou substituir o núcleo neural.**
   - Bibliotecas de infraestrutura (Python, PyTorch, CUDA, SentencePiece/tokenizers, SQLite, Pydantic, pytest) são permitidas desde que função, versão e licença estejam documentadas no manifesto de dependências.
   - A arquitetura cognitiva (`THOTH COGNITIVE`), seus esquemas, motor de inferência, manutenção de justificativas, política de revisão e governança de memória são projetados e implementados especificamente para o THOTH.ai.
   - Modelos externos só podem aparecer como *baselines* comparativos explicitamente rotulados fora do núcleo.
3. **Invariantes não negociáveis de governança `(FATO DA PASTA: Carta §3, §4.3, §5; Spec §5, §6)`:**
   - **INV-01 (Isolamento de proveniência):** nenhum artefato, dataset, checkpoint ou benchmark de outro projeto (incluindo o Benchmark 001 externo) é aceito como evidência do THOTH.ai.
   - **INV-02 (Quarentena neural):** nenhuma saída de `THOTH NEURAL` é gravada como fato confirmado na Memória Semântica sem validação explícita por `THOTH COGNITIVE` e autorização pela `MemoryWritePolicy`.
   - **INV-03 (Não explosão):** a presença simultânea de afirmações contraditórias nunca autoriza a derivação de proposições arbitrárias.
   - **INV-04 (Preservação histórica e reversibilidade):** atualizações de conhecimento não apagam registros anteriores; toda mudança gera `RevisionEvent` auditável e permite restauração determinística de estado (`rollback`).
   - **INV-05 (Abstenção obrigatória):** quando as evidências disponíveis não permitem discriminar entre hipóteses ou decidir com suporte válido, o sistema **deve abster-se** explicitamente.
   - **INV-06 (Honestidade experimental):** nenhuma capacidade é declarada demonstrada fora do escopo, dados e condições testadas com código, protocolo e artefatos recuperáveis.

---

## 3. Arquitetura de Referência de Alto Nível

O sistema separa geração estatística (`THOTH NEURAL`), validação epistêmica e inferência controlada (`THOTH COGNITIVE`), armazenamento governado (`MEMORY`) e controle de fluxo/auditoria (`ORCHESTRATOR`) `(FATO DA PASTA: Spec §2)` `(PROPOSTA)`.

```mermaid
flowchart TB
    subgraph EXT["Entradas e Fontes Externas"]
        INP["Consultas, Documentos e Fontes Licenciadas"]
    end

    subgraph ING["Camada 1: Ingestão e Proveniência"]
        PROV["Registro de Source (origem, licença, data, SHA-256, filtro PII)"]
    end

    subgraph ORCH["Camada 5: Orquestrador e Governança"]
        CTRL["Roteador, Validador de Contratos v0.1.0, Timeouts, Idempotência, Auditoria"]
    end

    subgraph NEU["Pilar A: THOTH NEURAL (Probabilístico)"]
        LM["Thoth-GPT-Modern (pesos próprios do zero)"]
        ADP["Adaptador de Proposta Estruturada (v0.1: determinístico/restrito)"]
    end

    subgraph COG["Pilar B: THOTH COGNITIVE (Simbólico-Evidencial)"]
        FDE["Avaliador 4-Valores (Belnap-Dunn FDE + NAO_VERIFICADA)"]
        JTMS["Grafo de Justificativas Fundamentado (JTMS Acíclico)"]
        INF["Motor de Inferência Controlada (Regras Explícitas)"]
        REV["Motor de Revisão de Base e Política de Abstenção"]
    end

    subgraph MEM["Camada 4: Memória Governada (4 Camadas)"]
        MW["Memória de Trabalho (efêmera / TTL)"]
        ME["Memória Episódica (log imutável de interações e eventos)"]
        MS["Memória Semântica (Claims, Sources, Evidences, Justifications)"]
        MP["Memória Procedural (regras e políticas versionadas — read-only em v0.1)"]
        POL["MemoryWritePolicy (Portão de Escrita + Rollback)"]
    end

    OUT["Saída Auditável: Resposta Sustentada / Hipótese Não Verificada / Conflito / Abstenção"]

    INP --> PROV --> CTRL
    CTRL -->|"NeuralRequest"| LM
    LM --> ADP -->|"NeuralProposal (status: NAO_VERIFICADA)"| CTRL
    CTRL -->|"CognitiveEvalRequest"| FDE
    FDE <--> JTMS
    JTMS <--> INF
    FDE <--> REV
    MP -.->|"Regras e políticas versionadas"| INF
    MP -.->|"Política de revisão"| REV
    REV -->|"ValidationDecision"| CTRL
    CTRL -->|"WriteRequest (exige validação)"| POL
    POL -->|"Commit + SHA-256 chain"| MS
    CTRL -->|"Registro de sessão"| MW
    CTRL -->|"Log de auditoria"| ME
    MS -->|"Contexto verificado"| CTRL
    CTRL --> OUT
```

### 3.1 Responsabilidades e Fronteiras dos Componentes `(PROPOSTA)`

| Componente | Pode Fazer | É Proibido de Fazer | Documento Detalhado |
|---|---|---|---|
| **Ingestão / Proveniência** | Registrar `Source`, calcular SHA-256, validar licença contra allowlist, aplicar filtro PII/LGPD, gerar manifestos. | Alterar arquivos originais; ingerir corpus sem licença registrada. | `THOTH_NEURAL_DESIGN_v0.1.md` |
| **THOTH NEURAL** | Executar inferência probabilística (continuação, logprobs, embeddings internos); emitir `NeuralProposal` rotulada com `model_version` e `checkpoint_sha256`. | Gravar na Memória Semântica; declarar fatos confirmados; sobrescrever classificações cognitivas; usar pesos pré-treinados externos. | `THOTH_NEURAL_DESIGN_v0.1.md` |
| **THOTH COGNITIVE** | Classificar afirmações (`SUSTENTADA`, `CONTESTADA`, `CONFLITANTE`, `INDETERMINADA`, `NAO_VERIFICADA`), detectar conflitos e ciclos, aplicar regras explícitas, executar revisões mínimas e emitir abstenções. | Apagar afirmações/evidências antigas; derivar conclusões arbitrárias sob conflito; promover proposta neural sem evidência independente. | `THOTH_COGNITIVE_DESIGN_v0.1.md` |
| **MEMORY (4 Camadas)** | Persistir eventos *append-only*, manter projeções indexadas, validar pré-condições de `MemoryWritePolicy`, prover `rollback` determinístico. | Aceitar escrita sem `request_id`, `actor`, `validation_decision_id` (para Memória Semântica) ou quebrar cadeia de integridade. | `THOTH_COGNITIVE_DESIGN_v0.1.md` & `THOTH_INTERFACE_CONTRACTS_v0.1.md` |
| **ORCHESTRATOR** | Validar contratos JSON/Pydantic, impor timeouts e idempotência, coordenar fluxos, formatar saída com distinção explícita entre fato validado, hipótese e abstenção. | Contornar `THOTH COGNITIVE` ou `MemoryWritePolicy`; silenciar erros de interface. | `THOTH_INTERFACE_CONTRACTS_v0.1.md` |

---

## 4. Resumo Especificado dos Pilares (Síntese Vinculada)

### 4.1 Pilar A — THOTH NEURAL v0.1 `(PROPOSTA)`
- **Escopo inicial:** modelo de linguagem causal autorregressivo pequeno em **português brasileiro (PT-BR)**, treinado do zero, avaliado em perplexidade (PPL) e bits-por-byte (BPB) em split congelado sem vazamento `(D-007)`.
- **Arquitetura primária candidata:** `Thoth-GPT-Modern` (Transformer Decoder-Only com Pre-RMSNorm, RoPE, SwiGLU, *weight tying*, PyTorch `SDPA` CUTLASS *memory-efficient*) `(D-009)`.
- **Configurações-alvo na T4:**
  - `A-Nano` (**13,77M parâmetros**, $L=6, d=384, H=6, d_{\text{ff}}=1024, V=8{,}192, T=512$): verificação de pipeline, overfit, ablação byte-level vs. subword; VRAM estimada ~2,56 GB `(INFERÊNCIA)` `(PENDENTE DE VALIDAÇÃO)`.
  - `A-Small` (**31,99M parâmetros**, $L=8, d=512, H=8, H_{\text{kv}}=4, d_{\text{ff}}=1408, V=16{,}384, T=512\text{–}1024$): primeiro benchmark de generalização em PT-BR; VRAM estimada ~2,94–3,88 GB `(INFERÊNCIA)` `(PENDENTE DE VALIDAÇÃO)`.
- **Restrições de hardware da T4 (`sm_75`):** usar estritamente **FP16 AMP + `GradScaler`**; proibir `bfloat16` nativo e `flash-attn` (FlashAttention-2) na T4; proteger os 12,67 GB de RAM de sistema com `memmap` (`uint16`) no SSD local (`/content`) `(FONTE EXTERNA)` `(D-011)`.
- **Limites declarados:** o modelo v0.1 comprovará funcionamento do pipeline próprio de treino, convergência reprodutível e modelagem estatística básica de texto PT-BR; **não** comprovará raciocínio geral, factualidade autônoma ou desempenho comparável a LLMs comerciais `(INFERÊNCIA)`.

### 4.2 Pilar B — THOTH COGNITIVE v0.1 `(PROPOSTA)`
- **Formalismo híbrido em camadas (`FDE-JTMS-BR`):**
  1. **Semântica:** Belnap–Dunn FDE ($\mathbf{T}, \mathbf{F}, \mathbf{B}, \mathbf{N}$) acrescida do estado de quarentena `NAO_VERIFICADA` para propostas sem evidência independente `(D-012)`.
  2. **Dependências:** JTMS fundamentado (*well-founded*) com listas `(in_premises, out_premises)`, propagação incremental restrita a dependentes e bloqueio formal de ciclos auto-sustentados `(D-012)`.
  3. **Revisão e Abstenção:** Revisão de Base Auditável (Hansson) com política determinística explícita e abstenção cética inspirada na semântica fundamentada de Dung em empates ou casos não identificáveis `(D-015)`.
- **Entidades canônicas (7):** `Source`, `Claim`, `Evidence`, `Justification`, `Conflict`, `Inference`, `RevisionEvent` `(D-014)`.
- **Persistência v0.1:** SQLite em modo WAL com tabela *append-only* `event_log` encadeada por SHA-256 + tabelas de projeção materializada, executável integralmente em CPU `(D-013)`.

### 4.3 Contratos e Integração v0.1 `(PROPOSTA)`
- Todos os contratos adotam versionamento semântico (`contract_version: "0.1.0"`), validação estrita por JSON Schema / Pydantic v2, `request_id` (UUIDv4), `idempotency_key`, `timestamp_utc` (ISO-8601), metadados de proveniência (alinhados ao W3C PROV-DM) e códigos de erro padronizados (`THOTH-ERR-*`) `(D-016)`.
- **Ponte Neural → Cognitivo em v0.1 (`D-017`):** dado que um LM de 14M–32M treinado do zero não realiza extração confiável de triplas JSON em zero-shot, o fluxo integrado v0.1 utiliza um **Adaptador de Proposta Estruturada** explícito (parser determinístico ou decodificação restrita em micro-domínio controlado) que converte texto candidato em `ClaimCandidate` com `source_type = NEURAL_PROPOSAL` e `status = NAO_VERIFICADA`, preservando intacta a barreira de governança e evitando atribuir falhas de extração ao motor cognitivo.

---

## 5. Requisitos Mensuráveis de Aceitação (Critérios v0.1)

Nenhuma versão será declarada concluída por apenas compilar ou executar `(FATO DA PASTA: Spec §10)`. Os critérios abaixo consolidam `THOTH_EXPERIMENT_PLAN_v0.1.md` `(PROPOSTA)`:

| Marco | Critérios Objetivos Obrigatórios | Evidência Requerida |
|---|---|---|
| **Neural v0.1** | Aprovação integral em `EXP-N1` a `EXP-N8`: pesos 100% aleatórios verificados; overfit em micro-lote (loss < 0,05); redução monotônica de loss em treino e validação; restauração bit-exata/estável de checkpoint após upload no Drive com SHA-256 idêntico; 0% de vazamento entre splits; 0 `NaN`/`Inf` fatais em FP16; pico de VRAM < 12,0 GB e RAM < 9,0 GB medidos na T4; 3 seeds comparadas. | Relatório de execução, curvas de loss/PPL/BPB, manifesto de corpus, hashes de splits e checkpoints em `07_EXPERIMENTS` e `10_CHECKPOINTS_RELEASES`. |
| **Cognitive v0.1** | Aprovação integral em `EXP-C1` a `EXP-C8`: 100% de preservação de afirmações conflitantes; 0% de inferências indevidas (não explosão); 100% de completude de proveniência até fontes base; revisão justificada sob evidência discriminante com histórico intacto; 100% de estabilidade de conclusões não afetadas; 100% de abstenção nos cenários não identificáveis; 100% de detecção de ciclos; 100% de fidelidade de rollback ao estado `k`. | Suíte `pytest` verde, banco SQLite de teste, dump de `event_log`, relatório de comparação com baselines B1/B2/B3. |
| **Integrated v0.1** | Aprovação integral em `EXP-I1` a `EXP-I5`: 0% de propostas neurais promovidas a fato sem validação; 100% de rastreabilidade ponta-a-ponta (`request_id` → `model_version` → `validation_decision` → `event_seq`); degradação segura sob falhas injetadas; 100% de idempotência em retentativas; reprodução exata via replay de logs. | Logs estruturados JSONL, testes de integração automatizados, relatório de auditoria ponta-a-ponta. |

---

## 6. Infraestrutura, Armazenamento e Restrições Operacionais

| Recurso | Valor Reportado `(FATO DA PASTA)` | Status | Restrição Operacional Aplicada nesta Spec `(PROPOSTA)` |
|---|---|---|---|
| **GPU** | NVIDIA Tesla T4 (14,56 GB VRAM reportados; 16 GB GDDR6 nominal) | Reportado em 07/12/2026 `(PENDENTE DE VALIDAÇÃO)` | Planejar teto operacional de **≤ 10–12 GB VRAM** (margem de segurança); exigir FP16 + `GradScaler` + SDPA CUTLASS; detectar e logar `torch.cuda.get_device_capability()` no início de toda execução. |
| **RAM do Sistema** | 12,67 GB | Reportado `(PENDENTE DE VALIDAÇÃO)` | Manter uso de RAM **≤ 8–9 GB**: usar shards em disco com `numpy.memmap`, `num_workers ≤ 2`, evitar cópias integrais de corpus em memória. |
| **CPU** | 2 vCPU | Reportado `(PENDENTE DE VALIDAÇÃO)` | Pré-tokenizar offline em etapas pequenas; evitar compilação CUDA C++ pesada em sessões efêmeras. |
| **Disco Local Colab** | ~235,68 GB (efêmero) | Reportado `(PENDENTE DE VALIDAÇÃO)` | Área de *staging* rápida para shards ativos e checkpoints temporários; nunca tratar como armazenamento definitivo. |
| **Google Drive** | 5 TB informados | **Não verificado** `(PENDENTE DE VALIDAÇÃO)` | Armazenamento persistente oficial; validar quota efetiva antes da Fase 2; exigir verificação SHA-256 após cada cópia de checkpoint/manifesto. |
| **GPU A100** | Possibilidade futura | Não alocada `(FATO DA PASTA)` | Fora do caminho crítico de v0.1; código deve suportar `bf16` automaticamente **apenas** quando `compute_capability >= (8, 0)` for detectado em runtime. |

---

## 7. Mapeamento dos Documentos Complementares desta Especificação

Esta especificação consolida a arquitetura geral e remete o detalhamento normativo aos seguintes documentos da cópia de trabalho `_WORKCOPY_MISSAO_01/`:
- **Auditoria e Pesquisa:** `GEMINI_REVIEW_THOTH_v0.1.md`
- **Desenho Neural:** `THOTH_NEURAL_DESIGN_v0.1.md`
- **Desenho Cognitivo:** `THOTH_COGNITIVE_DESIGN_v0.1.md`
- **Contratos de Interface:** `THOTH_INTERFACE_CONTRACTS_v0.1.md`
- **Plano Experimental:** `THOTH_EXPERIMENT_PLAN_v0.1.md`
- **Registro de Decisões:** `THOTH_DECISION_REGISTER_v0.1.md`
- **Roadmap de Implementação:** `THOTH_IMPLEMENTATION_ROADMAP_v0.1.md`
