# THOTH_TECHNICAL_SPEC_v0.3 — Especificação Técnica Consolidada (Revisão Pós-Parecer Independente)

**Projeto:** THOTH.ai  
**Versão:** `0.3` *(corresponde à rodada **Revisão v0.2** da Missão 01; avança `THOTH_TECHNICAL_SPEC_v0.2.md` sem colisão de nome e sem alterar v0.1 nem v0.2)*  
**Estado:** Proposta técnica revisada — **pendente de nova auditoria independente e aprovação do responsável**  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV2/THOTH_TECHNICAL_SPEC_v0.3.md`  
**Documentos preservados sem alteração:** `00_FOUNDATION/THOTH.ai — Especificação Técnica Inicial v0.1.docx` `(FATO DA PASTA)` e `_WORKCOPY_MISSAO_01/THOTH_TECHNICAL_SPEC_v0.2.md` `(FATO DA PASTA)`.

---

## 1. Histórico de Evolução Documental (`v0.1` → `v0.2` → `v0.3`)

| Versão | Origem / Local | Principais Mudanças | Status |
|---|---|---|---|
| **v0.1** | `00_FOUNDATION/*.docx` `(FATO DA PASTA)` | Especificação inicial fundadora (6 entidades, 4 memórias, testes A–E, 8 decisões abertas). | Documento fundador intacto |
| **v0.2** | `_WORKCOPY_MISSAO_01/` `(FATO DA PASTA)` | Primeira proposta técnica Gemini (resolução de `CONF-01..06`, proposta `Thoth-GPT-Modern`, `FDE-JTMS-BR`, contratos `0.1.0`). Auditada pelo Parecer v0.1 com bloqueadores formais/operacionais. | Cópia histórica auditada |
| **v0.3** *(esta revisão)* | `_WORKCOPY_MISSAO_01_REV2/` `(PROPOSTA)` | Incorpora integralmente as Seções 4–11 do Parecer Independente: separação estrita FDE vs. preferência vs. quarentena; `UNDERCUTS` com alvo explícito; recorte M2-B positivo sem `OUT-premises`; separação física do **Adaptador Estruturado** (`thoth.adapter@0.2.0`); contratos `0.2.0` com autenticação na `MemoryWritePolicy`; política de backup SQLite WAL e privacidade da Memória Episódica; bloqueio total de download de corpus até `D-008`/`D-019`; eliminação de estimativas não medidas de MFU/horas e limiares arbitrários. | `(PENDENTE DE VALIDAÇÃO)` |

---

## 2. Identidade, Escopo e Invariantes Inegociáveis

1. **Identidade e "Do Zero" `(FATO DA PASTA: D-001 a D-004)`:** projeto independente na raiz `Thoth.ai`; `THOTH NEURAL` inicializado exclusivamente com pesos aleatórios próprios sob seed registrada (zero importação de pesos de LLMs pré-treinados); bibliotecas de engenharia (Python, PyTorch, CUDA, tokenizadores, SQLite, Pydantic, pytest) permitidas mediante registro de versão e licença; `THOTH COGNITIVE` projetado e implementado especificamente para o THOTH.ai.
2. **Invariantes Operacionais `(FATO DA PASTA + REFINAMENTO DO PARECER)`:**
   - **INV-01 (Isolamento de proveniência):** nenhum código, dataset, benchmark (incluindo o Benchmark 001 externo) ou resultado de outro projeto conta como evidência do THOTH.ai.
   - **INV-02 (Quarentena neural + autenticação de escrita):** toda saída de `THOTH NEURAL` é proposta não verificada (`quarantine_state = UNVERIFIED_PROPOSAL`). A escrita na Memória Semântica exige decisão verificável e autenticada emitida por `THOTH COGNITIVE` validada independentemente pela `MemoryWritePolicy`.
   - **INV-03 (Não explosão e pureza FDE):** em Belnap–Dunn FDE, evidências ativas concorrentes para $p$ e $\neg p$ mantêm `raw_fde_value = B` sem autorizar derivações arbitrárias; preferência operacional não apaga conflito bruto.
   - **INV-04 (Mundo Aberto no núcleo mínimo v0.1):** `raw_fde_value = N` significa ausência de evidência, **nunca** falsidade. Regras do protótipo M2-B são estritamente positivas explícitas.
   - **INV-05 (Preservação histórica, backup seguro e reversibilidade formal):** registros históricos não são apagados; rollback usa semântica formal de anulação/época explícita; backups SQLite sob WAL usam API de backup ou checkpoint + fechamento limpo.
   - **INV-06 (Abstenção obrigatória):** conflitos abertos não identificáveis mantêm `Conflict.status = OPEN` enquanto consultas retornam `decision_status = ABSTAINED_UNIDENTIFIABLE` indicando as evidências ausentes.
   - **INV-07 (Honestidade experimental e bloqueio de dados):** nenhum corpus é baixado antes de `D-008` e `D-019`; nenhuma capacidade ou throughput é afirmado antes de medição empírica documentada.

---

## 3. Arquitetura de Referência Atualizada (5 Componentes Desacoplados) `(PROPOSTA)`

A principal evolução estrutural desta versão v0.3 (atendendo à **Seção 8.5 do Parecer**) é a promoção do **Adaptador Estruturado (`thoth.adapter`)** a componente independente, removendo qualquer acoplamento de extração estruturada de dentro do contrato do `THOTH NEURAL`:

```mermaid
flowchart TB
    INP["Entradas, Consultas e Documentos Licenciados"] --> ING["Camada de Ingestão e Proveniência (Source + Licença por Item + SHA-256)"]
    ING --> ORCH["ORCHESTRATOR (Contratos v0.2.0, Negociação de Versão, Timeouts, Idempotência, Auditoria)"]

    subgraph NEU["Pilar A: THOTH NEURAL (Probabilístico Puro)"]
        LM["Thoth-GPT-Modern (pesos aleatórios do zero; texto/tokens/logprobs)"]
    end

    subgraph ADP["Componente Independente: ADAPTADOR ESTRUTURADO"]
        PARSE["thoth.adapter@0.2.0 (parser determinístico / gramática restrita — versão e testes próprios)"]
    end

    subgraph COG["Pilar B: THOTH COGNITIVE (v0.1 Mínimo Positivo em CPU)"]
        FDE["Valoração FDE 4-Valores (raw_fde_value: T, F, B, N)"]
        QUAR["Quarentena Ortogonal (quarantine_state)"]
        POS["Grafo Positivo de Justificativas e Regras Positivas Explícitas"]
        ABST["Decisor de Consulta e Abstenção (QueryDecision)"]
    end

    subgraph MEM["Camada de Memória (4 Camadas — SQLite Local + Backup Verificado no Drive)"]
        MW["Memória de Trabalho (RAM / TTL)"]
        ME["Memória Episódica (sujeita à Política de Privacidade/Retenção LGPD)"]
        POL["MemoryWritePolicy (Autenticação / Verificação Independente da Decisão Cognitiva)"]
        MS["Memória Semântica (event_log append-only + projeção por época/rollback)"]
        MP["Memória Procedural (YAML versionado — read-only em v0.1)"]
    end

    OUT["OrchestratorResponse: Validados / Hipóteses em Quarentena / Conflitos Abertos / Abstenções"]

    ORCH -->|"NeuralRequest (puro)"| LM
    LM -->|"NeuralProposal (texto + logprobs)"| ORCH
    ORCH -->|"AdapterRequest"| PARSE
    PARSE -->|"AdapterExtractionResult (candidates + proveniência própria)"| ORCH
    ORCH -->|"CognitiveEvalRequest"| FDE
    FDE <--> POS
    QUAR <--> ABST
    FDE <--> ABST
    MP -.->|"Regras positivas v0.1"| POS
    ABST -->|"ValidationDecision (assinada/verificável)"| ORCH
    ORCH -->|"MemoryWriteRequest"| POL
    POL -->|"Verifica decisão + política P-MEM-01"| MS
    ORCH --> MW
    ORCH --> ME
    MS -->|"Contexto verificado (read-only)"| ORCH
    ORCH --> OUT
```

---

## 4. Resumo Normativo Revisado dos Pilares `(PROPOSTA)`

### 4.1 Pilar A — `THOTH NEURAL` (`THOTH_NEURAL_DESIGN_v0.2.md`)
- **Escopo v0.1:** modelo autorregressivo *decoder-only* (`Thoth-GPT-Modern`: Pre-RMSNorm + RoPE + SwiGLU + *Weight Tying*) começando pelo protótipo **`A-Nano` (13.767.552 parâmetros — a confirmar por teste automatizado no código)** em dados sintéticos (Marco `M2-A`) para validar init, *forward/backward*, *overfit* e profiling real na T4 (`SDPA`, VRAM, RAM, `tokens/s`).
- **T4 (`sm_75`) sem pressupostos não testados:** usar FP16 AMP + `GradScaler` (BF16 não suportado na família `7.x`; FlashAttention-2 restrito a Ampere+); **não presumir** execução CUTLASS no PyTorch `SDPA` nem overhead fixo ou MFU — medir empiricamente em `EXP-N7` antes de decidir escala ou aprovar `A-Small` (31.990.272 parâmetros) no Marco `M4`.
- **Bloqueio de dados:** zero download de corpus até decisões formais `D-008` e `D-019` e manifesto licenciado por documento; após desbloqueio, piloto curto de **1M–5M tokens** em `M3` antes de qualquer corrida maior.
- **Ablação de tokenização justa (`EXP-N8`):** comparar `A-Nano-Subword` ($V=8.192$, 13,77M total / 10,62M não-emb) contra `A-Nano-Byte` ($V=260$, 10,72M total / **mesmos 10,62M não-emb**), no mesmo corpus bruto, mesmos splits e orçamento fixo de compute.

### 4.2 Pilar B — `THOTH COGNITIVE` (`THOTH_COGNITIVE_DESIGN_v0.2.md`)
- **Recorte M2-B (primeira entrega em CPU — mínimo formalmente limpo):**
  - Entidades canônicas (`Source`, `Claim`, `Evidence` com `target_evidence_id`/`target_justification_id`, `Justification`, `Conflict`, `Inference`, `RevisionEvent`).
  - Valoração Belnap–Dunn estritamente pura (`raw_fde_value ∈ {T, F, B, N}`) + estado ortogonal `quarantine_state ∈ {NONE, UNVERIFIED_PROPOSAL}` + `decision_status` separado.
  - **Regras estritamente positivas e explícitas** (`in_premises` apenas, sem `OUT-premises` no v0.1) + algoritmo positivo de ponto fixo mínimo sobre o grafo de justificativas (complexidade $O(|V|+|E|)$ delimitada exclusivamente a esse núcleo positivo).
  - Preservação de conflitos (`Conflict.status = OPEN`), não explosão, proveniência completa e abstenção explícita (`QueryDecision.decision_status = ABSTAINED_UNIDENTIFIABLE`).
- **Adiado explicitamente para Iteração Cognitiva v0.2 (após formalização dedicada):** regras derrotáveis com `OUT-premises` sob hipótese declarada de completude local, política de preferência/revisão `P-REV-01` completa, revisão de base estilo Hansson/AGM e extensão fundamentada de Dung.

### 4.3 Camada de Memória (`04_MEMORY`)
- **SQLite ativo exclusivamente em disco local** (nunca escrita concorrente via Drive FUSE).
- **Backup seguro sob WAL:** `sqlite3.Connection.backup()` ou `PRAGMA wal_checkpoint(TRUNCATE)` + fechamento limpo antes de copiar snapshot ao Drive + teste de restauração real.
- **Rollback formal:** semântica baseada em eventos compensatórios com intervalo anulado explícito (`annulled_range`) para que a projeção de eventos futuros pós-rollback seja única e determinística.
- **Integridade e privacidade:** cadeia SHA-256 declarada como detectora de corrupção acidental (não substituta de assinatura/ancoragem externa contra adulteração deliberada); política formal de retenção, minimização, redaction de PII e exclusão obrigatória antes de gravar conversas reais na Memória Episódica.

### 4.4 Contratos de Interface (`THOTH_INTERFACE_CONTRACTS_v0.2.md`)
- Versão `0.2.0-draft` com 5 correções obrigatórias: placeholders explicitamente inválidos para hashes de exemplo; `target_evidence_id`/`target_justification_id` em `Evidence`; resolução da tensão SemVer `MINOR` vs. `additionalProperties: false` via negociação explícita por versão + bloco `extensions`; verificação autenticada da decisão cognitiva na `MemoryWritePolicy`; e contrato independente para `thoth.adapter@0.2.0`.

---

## 5. Critérios de Aceitação e Portões de Qualidade (Calibrados)

Conforme Seções 5.7, 5.8 e 9 do Parecer, os critérios de aceitação deixam de usar limiares arbitrários pré-piloto e passam a ancorar-se em:
- **Neural (`EXP-N1`–`N8`):** contagem exata de parâmetros verificada por teste; 0 carregamento de pesos externos; 0 `NaN`/`Inf` persistentes; gradientes finitos; capacidade demonstrada de *overfit* em micro-lote sintético; verificação real do backend `SDPA` e profiling de VRAM/RAM/throughput na T4; tendência líquida de validação superando baseline unigrama no piloto licenciado; integridade verificada na restauração de checkpoint; ablação controlada de mesmo backbone.
- **Cognitive (`EXP-C1`–`C8`):** conformidade de 100% nos cenários determinísticos + **testes baseados em propriedades (*property-based testing*)** com permutações de ordem, grafos/regras aleatórios, escopos temporais, valores exclusivos e falhas de proveniência; comparação contra 4 baselines reais (`B1a`, `B1b`, `B2`, `B3`); verificação de completude do grafo de dependências em `EXP-C5`; teste real de backup/restauração SQLite WAL em `EXP-C8`.
- **Integrated (`EXP-I1`–`I5a/I5b`):** 0% bypass de quarentena neural (mesmo sob tentativa de spoofing de `actor`/`validation_decision_id`); separação entre **`EXP-I5a` (Replay Cognitivo Determinístico)** e **`EXP-I5b` (Reprodução Neural em Hardware Registrado)**.

---

## 6. Documentos Irmãos desta Revisão (`_WORKCOPY_MISSAO_01_REV2/`)

- [GEMINI_REVIEW_THOTH_v0.2.md](file:///c:/Users/llipper.ink/Desktop/Thoth.ai/Thoth.ai/_WORKCOPY_MISSAO_01_REV2/GEMINI_REVIEW_THOTH_v0.2.md)
- [THOTH_NEURAL_DESIGN_v0.2.md](file:///c:/Users/llipper.ink/Desktop/Thoth.ai/Thoth.ai/_WORKCOPY_MISSAO_01_REV2/THOTH_NEURAL_DESIGN_v0.2.md)
- [THOTH_COGNITIVE_DESIGN_v0.2.md](file:///c:/Users/llipper.ink/Desktop/Thoth.ai/Thoth.ai/_WORKCOPY_MISSAO_01_REV2/THOTH_COGNITIVE_DESIGN_v0.2.md)
- [THOTH_INTERFACE_CONTRACTS_v0.2.md](file:///c:/Users/llipper.ink/Desktop/Thoth.ai/Thoth.ai/_WORKCOPY_MISSAO_01_REV2/THOTH_INTERFACE_CONTRACTS_v0.2.md)
- [THOTH_EXPERIMENT_PLAN_v0.2.md](file:///c:/Users/llipper.ink/Desktop/Thoth.ai/Thoth.ai/_WORKCOPY_MISSAO_01_REV2/THOTH_EXPERIMENT_PLAN_v0.2.md)
- [THOTH_DECISION_REGISTER_v0.2.md](file:///c:/Users/llipper.ink/Desktop/Thoth.ai/Thoth.ai/_WORKCOPY_MISSAO_01_REV2/THOTH_DECISION_REGISTER_v0.2.md)
- [THOTH_IMPLEMENTATION_ROADMAP_v0.2.md](file:///c:/Users/llipper.ink/Desktop/Thoth.ai/Thoth.ai/_WORKCOPY_MISSAO_01_REV2/THOTH_IMPLEMENTATION_ROADMAP_v0.2.md)
- [CHANGELOG_MISSAO_01_REV2.md](file:///c:/Users/llipper.ink/Desktop/Thoth.ai/Thoth.ai/_WORKCOPY_MISSAO_01_REV2/CHANGELOG_MISSAO_01_REV2.md)
