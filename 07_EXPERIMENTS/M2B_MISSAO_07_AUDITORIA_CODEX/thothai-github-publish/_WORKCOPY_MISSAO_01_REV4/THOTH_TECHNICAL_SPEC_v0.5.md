# THOTH_TECHNICAL_SPEC_v0.5 — Especificação Técnica Consolidada (Revisão REV4)

**Projeto:** THOTH.ai  
**Versão:** `0.5` *(rodada **REV4** da Missão 01; evolui `THOTH_TECHNICAL_SPEC_v0.4.md` preservando intactas `v0.1`, `v0.2`, `v0.3` e `v0.4`)*  
**Estado:** Proposta documental revisada — **NÃO aprovada; contratos `0.4.0-draft` permanecem especificações textuais até criação e aprovação de JSON Schemas executáveis em `M1`**  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV4/THOTH_TECHNICAL_SPEC_v0.5.md`

---

## 1. Histórico Documental (`v0.1` → `v0.5`)

| Versão | Localização | Resumo da Evolução | Status |
|---|---|---|---|
| **v0.1** | `00_FOUNDATION/` `(FATO DA PASTA)` | Especificação fundadora inicial. | Original preservado |
| **v0.2** | `_WORKCOPY_MISSAO_01/` `(FATO DA PASTA)` | Primeira proposta Gemini (Parecer v0.1). | Linha de base v0.1 |
| **v0.3** | `_WORKCOPY_MISSAO_01_REV2/` `(FATO DA PASTA)` | Correções do Parecer v0.1 (Auditoria REV2). | Linha de base REV2 |
| **v0.4** | `_WORKCOPY_MISSAO_01_REV3/` `(FATO DA PASTA)` | Resolução de `B1`–`B5` e `M1`–`M8` (Auditoria REV3). | Linha de base REV3 |
| **v0.5** *(esta revisão)* | `_WORKCOPY_MISSAO_01_REV4/` `(PROPOSTA)` | Fecha integralmente `B1-R3`, `B4-R3`, `B4-R3a`, `B2-R3`, `B3/B4-R3`, `B5-R3`, `S1`–`S5` e matriz `M0` completa de `D-007` a `D-022`. | `(PENDENTE DE VALIDAÇÃO)` |

---

## 2. Invariantes Consolidados do Sistema (REV4)

1. **INV-01 (Independência e "do zero"):** `THOTH NEURAL` inicia exclusivamente de pesos aleatórios sob seed registrada; proibida importação de pesos de LLMs pré-treinados e proibido reaproveitamento de benchmarks externos (incluindo Benchmark 001).
2. **INV-02 (Quarentena, `decision_attestation` e `P-MEM-01` — `S1`):** saídas de `THOTH NEURAL` e `thoth.adapter` carregam `quarantine_state = UNVERIFIED_PROPOSAL`. A escrita na Memória Semântica exige autenticação do chamador, verificação criptográfica de `decision_attestation` (HMAC-SHA256 sobre JCS RFC 8785 com `key_id`, `audience`, `request_id`, `idempotency_key`, `nonce` anti-replay e TTL) e conformidade integral com a política operacional **`P-MEM-01`** (especificada em `THOTH_INTERFACE_CONTRACTS_v0.4.md`).
3. **INV-03 (FDE Temporal Segmentado sobre Proposição-Alvo Concreta — `B1-R3`, `B4-R3`, `B4-R3a`):** `Proposition` é registro atemporal (`timeless_scope = {domain, qualifiers}`) sem `raw_fde_value` global. Toda avaliação FDE `{T, F, B, N}` é uma projeção **`PropositionSlice`** calculada sobre fatias temporais elementares de `query_interval` para uma proposição-alvo concreta (`BOOLEAN`, `slot == v_target`, `value_in(K)` ou `text_equals`), acompanhada de visão separada `slot_consistency_status` para slots funcionais e de um único objeto `Scope` (`domain`, `qualifiers`, `valid_from`, `valid_to`) em `Claim.scope`, `Evidence.scope` e `ClaimCandidate.scope`.
4. **INV-04 (Distinção Formal das 3 Abstenções — `B2-R3`):** conflito aberto (`B`) gera `ABSTAINED_UNRESOLVED_CONFLICT`; ausência de evidência (`N`) gera `ABSTAINED_INSUFFICIENT_EVIDENCE`; `ABSTAINED_UNIDENTIFIABLE` exige modelo formal `M = (H_admissible, f_obs, g_query)` com hipóteses admissíveis `h1, h2` satisfazendo `f_obs(h1) == f_obs(h2) == O_obs` **e divergindo especificamente na resposta consultada `g_query(h1) != g_query(h2)`**.
5. **INV-05 (`UNDERCUTS` Segmentado Temporalmente e Reativável — `B3/B4-R3`, `S5`):** `Evidence` persiste apenas `intrinsic_status`; a projeção `effective_status(e, S)` é calculada por fatia temporal `S` pela interseção de `e.scope`, `u.scope` e `query_interval`. A remoção de undercutters reativa apenas os segmentos afetados (exceto se `RETRACTED_BY_SOURCE`). `UNDERCUTS` sobre `UNDERCUTS` é proibido no v0.1 (`M2-B`). A invalidação de uma justificativa não afeta justificativas alternativas independentes para a mesma conclusão.
6. **INV-06 (Mundo Aberto no Núcleo Mínimo `M2-B`):** regras estritamente positivas explícitas (`in_premises` apenas), disparando somente nos segmentos temporais de interseção onde todas as premissas-alvo atingem uniformemente o valor FDE requerido sem conflito aberto.
7. **INV-07 (Separação entre Linhagem de Estado e Cadeia Global + Concorrência Atômica — `B5-R3`):** no `event_log` SQLite (com linha gênese `event_seq = 0`), `parent_event_seq` (FK `event_log(event_seq)`, `CHECK (parent_event_seq < event_seq)`) define a linhagem de estado `ActivePath(head_seq)`, enquanto `prev_global_event_sha256` encadeia estritamente `event_seq - 1` global sobre payload canônico RFC 8785 (JCS), dentro de transação atômica `BEGIN IMMEDIATE` (com guarda opcional `expected_head_event_seq`). SQLite ativo opera apenas em disco local com backup WAL seguro (`Connection.backup()` ou `wal_checkpoint(TRUNCATE)` + fechamento limpo).
8. **INV-08 (Bloqueio de Dados e Honestidade):** nenhum corpus é baixado antes da aprovação formal de `D-008` e `D-019` + manifesto por item; nenhuma implementação (`M1`/`M2`) inicia antes de nova auditoria e decisão formal do responsável em `M0`.

---

## 3. Arquitetura de Referência (5 Componentes Desacoplados — REV4) `(PROPOSTA)`

```mermaid
flowchart TB
    INP["Entradas, Consultas (query_target + query_interval) e Fontes Licenciadas"] --> ING["Ingestão e Proveniência (Source + Licença por Item + SHA-256)"]
    ING --> ORCH["ORCHESTRATOR (Contratos textuais 0.4.0-draft -> congelamento só em M1)"]

    subgraph NEU["Pilar A: THOTH NEURAL (Estatístico Puro)"]
        LM["Thoth-GPT-Modern (pesos aleatórios; texto/tokens/logprobs)"]
    end

    subgraph ADP["Componente Independente: THOTH ADAPTER"]
        PARSE["thoth.adapter (parser determinístico; ClaimCandidate.scope canônico)"]
    end

    subgraph COG["Pilar B: THOTH COGNITIVE (M2-B Positivo Temporal em CPU)"]
        PART["Particionador Temporal (segmentos elementares S_1..S_m)"]
        EFF["Projeção Temporal de Evidence/UNDERCUTS: effective_status(e, S)"]
        SLICE["Avaliador FDE por Fatia: PropositionSlice(prop_key, target, S) + SlotConsistency"]
        POS["Grafo Positivo de Justificativas (interseção temporal + múltiplas justificativas)"]
        DEC["QueryDecision (SUSTAINED / CONTESTED / TEMPORALLY_SEGMENTED / 3 Abstenções / QUARANTINED)"]
    end

    subgraph MEM["Camada de Memória (4 Camadas — SQLite Local BEGIN IMMEDIATE + Backup WAL)"]
        MW["Memória de Trabalho (RAM / TTL <= 3600s)"]
        ME["Memória Episódica (bloqueada p/ conversas reais até P-EPI-01)"]
        POL["MemoryWritePolicy (P-MEM-01 + HMAC-SHA256 JCS + Nonce Anti-Replay)"]
        MS["Memória Semântica (event_log: parent_event_seq FK + prev_global_event_sha256)"]
        MP["Memória Procedural (YAML estritamente READ_ONLY em v0.1)"]
    end

    OUT["OrchestratorResponse (Validados / Segmentos / Quarentena / Conflitos OPEN / Abstenções)"]

    ORCH -->|"NeuralRequest"| LM
    LM -->|"NeuralProposal"| ORCH
    ORCH -->|"AdapterRequest"| PARSE
    PARSE -->|"AdapterExtractionResult"| ORCH
    ORCH -->|"CognitiveEvalRequest"| PART
    PART --> EFF --> SLICE
    SLICE <--> POS
    SLICE --> DEC
    MP -.->|"Regras positivas v0.1"| POS
    DEC -->|"ValidationDecision (HMAC-SHA256)"| ORCH
    ORCH -->|"MemoryWriteRequest"| POL
    POL -->|"BEGIN IMMEDIATE + JCS SHA-256"| MS
    ORCH --> MW
    ORCH --> ME
    MS -->|"Contexto verificado"| ORCH
    ORCH --> OUT
```

---

## 4. Documentos Irmãos da Revisão REV4 (`_WORKCOPY_MISSAO_01_REV4/`)

- `GEMINI_REVIEW_THOTH_v0.4.md` — Auditoria, inventário S0/S2 e resumo de fechamento REV4.
- `THOTH_NEURAL_DESIGN_v0.4.md` — Desenho neural, `EXP-N8` com quantis de bytes, teste causal direto (`S3`), RAM dinâmica (`S4`) e `MFU_approx`.
- `THOTH_COGNITIVE_DESIGN_v0.4.md` — `PropositionSlice` temporal (`B1-R3`), ponte FDE por domínio e `Feasible(S)` (`B4-R3`), `Scope` unificado (`B4-R3a`), `ABSTAINED_UNIDENTIFIABLE` vinculado a `g_query` (`B2-R3`), `UNDERCUTS` temporal (`B3/B4-R3`), linhagem vs. hash global + RFC 8785 + `BEGIN IMMEDIATE` (`B5-R3`).
- `THOTH_INTERFACE_CONTRACTS_v0.4.md` — Contratos `0.4.0-draft`, protocolo operacional `decision_attestation` e especificação completa de `P-MEM-01` (`S1`).
- `THOTH_EXPERIMENT_PLAN_v0.4.md` — Protocolos atualizados cobrindo todos os novos casos (`EXP-N2`, `EXP-N7`, `EXP-N8`, `EXP-C1b`, `EXP-C4b`, `EXP-C6c`, `EXP-C8a`, `EXP-I1`).
- `THOTH_DECISION_REGISTER_v0.4.md` — Matriz completa `M0` mapeando explicitamente todas as `D-007` a `D-022` (todas **PENDENTES**).
- `THOTH_IMPLEMENTATION_ROADMAP_v0.4.md` — Roadmap `M0`–`M6` atualizado.
- `CHANGELOG_MISSAO_01_REV4.md` — Rastreabilidade integral contra a Auditoria da REV3.
