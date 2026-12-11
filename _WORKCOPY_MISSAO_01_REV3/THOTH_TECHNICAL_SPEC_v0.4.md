# THOTH_TECHNICAL_SPEC_v0.4 — Especificação Técnica Consolidada (Revisão REV3 Pós-Auditoria da REV2)

**Projeto:** THOTH.ai  
**Versão:** `0.4` *(rodada **REV3** da Missão 01; evolui `THOTH_TECHNICAL_SPEC_v0.3.md` preservando intactas `v0.1`, `v0.2` e `v0.3`)*  
**Estado:** Proposta documental revisada — **NÃO aprovada para implementação; contratos `0.3.0-draft` ainda são especificações textuais (não congelados até M1)**  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV3/THOTH_TECHNICAL_SPEC_v0.4.md`

---

## 1. Histórico Documental (`v0.1` → `v0.2` → `v0.3` → `v0.4`)

| Versão | Localização | Resumo da Evolução | Status |
|---|---|---|---|
| **v0.1** | `00_FOUNDATION/` (Google Docs nativos no Drive; `.docx` no export local S0) `(FATO DA PASTA)` | Especificação fundadora inicial. | Original preservado |
| **v0.2** | `_WORKCOPY_MISSAO_01/` `(FATO DA PASTA)` | Primeira proposta Gemini; auditada no Parecer v0.1. | Linha de base v0.1 |
| **v0.3** | `_WORKCOPY_MISSAO_01_REV2/` `(FATO DA PASTA)` | Correções do Parecer v0.1; auditada na Auditoria da REV2. | Linha de base REV2 |
| **v0.4** *(esta revisão)* | `_WORKCOPY_MISSAO_01_REV3/` `(PROPOSTA)` | Corrige `B1`–`B5` e `M1`–`M8`: entidade `Proposition` para `raw_fde_value`; 3 códigos de abstenção distintos; `UNDERCUTS` projetado e reativável (sem aninhamento no v0.1); regras formais de conflito por tipo/unidade/intervalo/escopo; rollback por DAG `parent_event_seq < event_seq`; `EXP-N8` controlado por janela em bytes; `EXP-N6a`/`EXP-N6b` separados; definição explícita de `MFU_approx`; notação matemática limpa sem LaTeX truncável; inventário S0 vs. S1 corrigido. | `(PENDENTE DE VALIDAÇÃO)` |

---

## 2. Invariantes Estruturais Consolidados `(FATO DA PASTA + REFINAMENTOS REV2/REV3)`

1. **INV-01 (Independência e "do zero"):** `THOTH NEURAL` inicia exclusivamente de pesos aleatórios próprios sob seed registrada; proibida importação de pesos de LLMs pré-treinados e proibido reaproveitamento de benchmarks externos (incluindo Benchmark 001).
2. **INV-02 (Quarentena e autenticação de escrita):** saídas de `THOTH NEURAL` e extrações de `thoth.adapter` carregam `quarantine_state = UNVERIFIED_PROPOSAL`. A escrita na Memória Semântica exige decisão autenticada emitida por `THOTH COGNITIVE` (`decision_attestation`) e validada independentemente pela `MemoryWritePolicy`.
3. **INV-03 (Pureza FDE no nível de `Proposition` — `B1`):** `raw_fde_value in {T, F, B, N}` é calculado e armazenado exclusivamente na entidade canônica sem polaridade `Proposition` (indexada por `proposition_key`). `Claim` assinado (`AFFIRM` ou `NEGATE`) registra suporte e proveniência próprios. Regras positivas verificam `(proposition_key, required_polarity)` e nunca disparam quando `raw_fde_value == B`.
4. **INV-04 (Distinção estrita de abstenção — `B2`):** conflito aberto (`B`) produz `ABSTAINED_UNRESOLVED_CONFLICT` (com `Conflict.status = OPEN`); falta de evidência (`N`) produz `ABSTAINED_INSUFFICIENT_EVIDENCE`; `ABSTAINED_UNIDENTIFIABLE` só é emitido quando um modelo de observação formal `M: H -> O` demonstra equivalência observacional entre hipóteses distintas.
5. **INV-05 (Invalidação não destrutiva e reativável — `B3`):** `UNDERCUTS` é projetado dinamicamente (`effective_status`) sobre `intrinsic_status`; se todos os undercutters válidos forem revogados, o alvo volta a `EFFECTIVE_ACTIVE` (exceto se `RETRACTED_BY_SOURCE`). `UNDERCUTS` sobre `UNDERCUTS` é proibido no v0.1 (`M2-B`).
6. **INV-06 (Mundo aberto em v0.1):** o núcleo `M2-B` aceita exclusivamente **regras estritamente positivas explícitas** (`in_premises` apenas; zero `OUT-premises` no v0.1).
7. **INV-07 (Rollback por DAG imutável e WAL seguro — `B5`):** `event_log` utiliza ponteiros `parent_event_seq < event_seq`, definindo caminho ativo `ActivePath(head_seq)` único sob múltiplos rollbacks, rollbacks aninhados e novos eventos; SQLite ativo reside exclusivamente em disco local com backups via `sqlite3.Connection.backup()` ou `PRAGMA wal_checkpoint(TRUNCATE)` + fechamento limpo.
8. **INV-08 (Bloqueio de dados e honestidade):** nenhum dataset é baixado antes da aprovação formal de `D-008` e `D-019` + manifesto por item; nenhum contrato `0.3.0-draft` é considerado congelado antes dos JSON Schemas executáveis e testes de `M1`; nenhum resultado experimental existe ainda `(FATO DA PASTA)`.

---

## 3. Arquitetura de Referência (5 Componentes Desacoplados) `(PROPOSTA)`

```mermaid
flowchart TB
    INP["Entradas, Consultas e Fontes Licenciadas"] --> ING["Ingestão e Proveniência (Source + Licença por Item + SHA-256)"]
    ING --> ORCH["ORCHESTRATOR (Contratos textuais 0.3.0-draft -> executáveis em M1)"]

    subgraph NEU["Pilar A: THOTH NEURAL (Estatístico Puro)"]
        LM["Thoth-GPT-Modern (pesos aleatórios; texto/tokens/logprobs)"]
    end

    subgraph ADP["Componente Independente: THOTH ADAPTER"]
        PARSE["thoth.adapter (parser determinístico; contrato e proveniência próprios)"]
    end

    subgraph COG["Pilar B: THOTH COGNITIVE (M2-B Positivo Mínimo em CPU)"]
        PROP["Registro Proposition (proposition_key -> raw_fde_value: T, F, B, N)"]
        EFF["Projeção Reativável de Evidence/UNDERCUTS (effective_status)"]
        POS["Grafo Positivo de Justificativas e Regras Positivas (prop_key, polarity)"]
        DEC["QueryDecision (SUSTAINED / CONTESTED / 3 Abstenções / QUARANTINED)"]
    end

    subgraph MEM["Camada de Memória (4 Camadas — SQLite Local + Backup WAL no Drive)"]
        MW["Memória de Trabalho (RAM / TTL)"]
        ME["Memória Episódica (bloqueada p/ conversas reais até política LGPD)"]
        POL["MemoryWritePolicy (Autenticação + Verificação Independente)"]
        MS["Memória Semântica (event_log DAG parent_event_seq + projeções)"]
        MP["Memória Procedural (YAML read-only em v0.1)"]
    end

    OUT["OrchestratorResponse (Validados / Quarentena / Conflitos OPEN / Abstenções)"]

    ORCH -->|"NeuralRequest"| LM
    LM -->|"NeuralProposal"| ORCH
    ORCH -->|"AdapterRequest"| PARSE
    PARSE -->|"AdapterExtractionResult"| ORCH
    ORCH -->|"CognitiveEvalRequest"| EFF
    EFF --> PROP
    PROP <--> POS
    PROP --> DEC
    MP -.->|"Regras positivas v0.1"| POS
    DEC -->|"ValidationDecision assinada"| ORCH
    ORCH -->|"MemoryWriteRequest"| POL
    POL -->|"Commit + parent_event_seq"| MS
    ORCH --> MW
    ORCH --> ME
    MS -->|"Contexto verificado"| ORCH
    ORCH --> OUT
```

---

## 4. Resumo Consolidado dos Pilares Revisados `(PROPOSTA)`

- **`THOTH NEURAL` (`THOTH_NEURAL_DESIGN_v0.3.md`):** `A-Nano` (`13.767.552` parâmetros analíticos, pendentes de `test_param_counts()`) executa primeiro apenas smoke sintético e profiling real na T4 (`M2-A`: `EXP-N1`, `EXP-N2`, `EXP-N6a`, `EXP-N7` com teste forçado de `SDPA` e definição explícita de `MFU_approx`). Piloto real de 1M–5M tokens (`M3`: `EXP-N3`, `EXP-N4`, `EXP-N6b`) bloqueado até `D-008` + `D-019`. Decisão sobre `A-Small` (`31.990.272`) e comparação de sistemas de tokenização com janela efetiva em bytes equalizada (`EXP-N8`) ocorrem somente em `M4`.
- **`THOTH COGNITIVE` + `MEMORY` (`THOTH_COGNITIVE_DESIGN_v0.3.md`):** entidade canônica `Proposition` + 7 entidades operacionais (`Source`, `Claim`, `Evidence`, `Justification`, `Conflict`, `Inference`, `RevisionEvent`), semântica completa de conflito para `BOOLEAN`, `EXCLUSIVE_ENUM`, `NUMERIC_INTERVAL` (unidades SI e interseção) e `FREE_TEXT`, `UNDERCUTS` reativável sem aninhamento no v0.1, regras positivas explícitas com algoritmo `O(|V| + |E|)` restrito ao núcleo positivo, estabilidade condicional testada no escopo modelado, DAG de rollback multi-época (`parent_event_seq < event_seq`) e backup SQLite WAL testado.
- **Contratos (`THOTH_INTERFACE_CONTRACTS_v0.3.md`):** especificação textual `0.3.0-draft` (não congelada até `M1`), placeholders inválidos, `thoth.adapter` independente, autenticação `decision_attestation`, `Proposition` vs. `Claim`, 3 códigos de abstenção, `UNDERCUTS` com alvo e `parent_event_seq` no rollback.
- **Experimentos (`THOTH_EXPERIMENT_PLAN_v0.3.md`):** `EXP-N1`–`N8` (com `EXP-N6a`/`N6b` separados, `MFU_approx` definido em `EXP-N7` e janela em bytes equalizada em `EXP-N8`), `EXP-C1`–`C9` (com `EXP-C4b` reativação, `EXP-C6a/b/c` separados, `EXP-C8a` rollback aninhado/de-rollback, `EXP-C8b` WAL, `EXP-C9` Hypothesis) e `EXP-I1`–`I5a/I5b`.
- **Decisões (`THOTH_DECISION_REGISTER_v0.3.md`) e Roadmap (`THOTH_IMPLEMENTATION_ROADMAP_v0.3.md`):** `D-001`–`D-006` preservadas; `D-007`–`D-022` (incluindo `D-019` e `D-008`) mantidas integralmente **PENDENTES**; nenhuma implementação autorizada antes de nova auditoria independente sobre `_WORKCOPY_MISSAO_01_REV3/`.
