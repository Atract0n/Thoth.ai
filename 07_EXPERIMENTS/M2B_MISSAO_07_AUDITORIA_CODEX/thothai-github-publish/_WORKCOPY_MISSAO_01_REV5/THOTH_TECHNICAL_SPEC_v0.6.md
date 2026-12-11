# THOTH_TECHNICAL_SPEC_v0.6 — Especificação Técnica Consolidada (Revisão REV5)

**Projeto:** THOTH.ai  
**Versão:** `0.6` *(rodada **REV5** da Missão 01; evolui `THOTH_TECHNICAL_SPEC_v0.5.md` preservando intactas `v0.1` a `v0.5`)*  
**Estado:** Proposta documental revisada — **NÃO aprovada; contratos `0.5.0-draft` permanecem especificações textuais até criação e aprovação de JSON Schemas executáveis e vetores RFC 8785 em `M1`**  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV5/THOTH_TECHNICAL_SPEC_v0.6.md`

---

## 1. Histórico Documental (`v0.1` → `v0.6`)

| Versão | Localização | Resumo da Evolução | Status |
|---|---|---|---|
| **v0.1** | `00_FOUNDATION/` `(FATO DA PASTA)` | Especificação fundadora inicial. | Original preservado |
| **v0.2–v0.5** | `_WORKCOPY_MISSAO_01/` até `_WORKCOPY_MISSAO_01_REV4/` `(FATO DA PASTA)` | Rodadas evolutivas REV1 a REV4 auditadas independentemente. | Linhas de base preservadas |
| **v0.6** *(esta revisão)* | `_WORKCOPY_MISSAO_01_REV5/` `(PROPOSTA)` | Fecha integralmente `B1-R4`–`B7-R4`, `S1-R4`–`S3-R4` e `M1-R4`–`M3-R4`: proibição de intervalos de duração zero (`valid_from < valid_to`), `U_just(j, S)` e `effective_justification_status(j, S)`, tabela normativa `stance x polarity` + filtro `Claim.quarantine_state == NONE`, `propkey-v1` + retroatividade global de `Source.status`/`RETRACTED_BY_SOURCE`, `MaterialTuple` para `TEMPORALLY_SEGMENTED`, álgebra exata de `Feasible(S)` em `Fraction` com universo `U_pred`, RFC 8785 real + NFC separado, TTL obrigatório `0 < exp - iat <= 60s`, `observed_head_event_seq` assinado, assinatura Ed25519 offline para `human.owner`, gate uniforme **`D-008 + D-019 + D-020`** em `M3`, numerador único `FLOPs_step_total` para `MFU_approx` e teto dinâmico de RAM considerando `ram_available_start_gb`. | `(PENDENTE DE VALIDAÇÃO)` |

---

## 2. Invariantes Estruturais Consolidados (REV5)

1. **INV-01 (Independência e "do zero"):** `THOTH NEURAL` inicia exclusivamente de pesos aleatórios próprios sob seed registrada; proibida importação de pesos de LLMs pré-treinados e proibido reaproveitamento de benchmarks externos (incluindo Benchmark 001).
2. **INV-02 (Quarentena, `decision_attestation` + `observed_head` e `P-MEM-01` — `S1-R4`, `S2-R4`, `S3-R4`):**
   - Saídas de `THOTH NEURAL` e `thoth.adapter` carregam `quarantine_state = UNVERIFIED_PROPOSAL`.
   - Toda escrita na Memória Semântica exige verificação independente pela `MemoryWritePolicy` sob **`P-MEM-01`**: (a) `decision_attestation` HMAC-SHA256 sobre **RFC 8785 (JCS)** verdadeiro (após pré-normalização `thoth-norm-v1` Unicode NFC separada), com `0 < expires_at_utc - issued_at_utc <= 60s`, `key_id` válida/não revogada, `audience`, `request_id`, `idempotency_key`, `nonce` single-use vinculado a `payload_sha256` em `used_attestation_nonces` + `idempotency_ledger`, **e vínculo obrigatório assinado a `observed_head_event_seq` + `observed_head_event_sha256`** (rejeitando com `THOTH-ERR-CONFLICT-409` se o head atual divergir!); (b) `Claim.quarantine_state == NONE` e `Claim.lifecycle_status == ACTIVE`.
   - Comandos `ROLLBACK_CHECKPOINT_SWITCH` exigem assinatura **Ed25519 offline** do responsável (`owner_rollback_authorization`, validada contra chave pública somente leitura em `owner_public_keys.json`).
3. **INV-03 (Intervalos Estritamente Positivos e FDE Temporal Segmentado — `B1-R4`, `B5-R4`, `B6-R4`):**
   - Todo `Scope` e `query_interval` no v0.1 satisfaz **`valid_from < valid_to`** (intervalo semiaberto não vazio `[start, end)`; duração zero rejeitada com `THOTH-ERR-SCHEMA-400` / `INVALID_TEMPORAL_INTERVAL`).
   - `Proposition` é atemporal (`propkey-v1` sobre JCS estruturado, sem colisão); toda avaliação FDE ocorre via projeção **`PropositionSlice`** por fatia temporal elementar.
   - `TEMPORALLY_SEGMENTED` dispara sempre que **qualquer** campo de `MaterialTuple(S_i) = (raw_fde_value, decision_status, quarantine_state, slot_consistency_status, sorted(open_conflict_ids), canonical(feasible_region_exact))` variar entre fatias dentro de `query_interval`.
4. **INV-04 (Ponte `stance x polarity`, `Feasible(S)` Exato e 3 Abstenções — `B2-R4`, `B4-R4`, `B7-R4`):**
   - Contribuição para `E+`/`E-` segue tabela normativa explícita `Evidence.stance x Claim.polarity` após pré-filtro `Claim.quarantine_state == NONE`, `Claim.lifecycle_status == ACTIVE`, `Source.status == ACTIVE` e `Source.reliability_tier != TIER_0_PROPOSAL_QUARANTINE`.
   - `NUMERIC_INTERVAL` usa aritmética racional exata (`fractions.Fraction`), universo `U_pred`, extremos abertos/fechados explícitos e 6 estados exaustivos de `slot_consistency_status`.
   - `ABSTAINED_UNIDENTIFIABLE` exige `len(Ans) >= 2` sobre o conjunto completo `H_cons = { h in H_admissible : f_obs(h) == O_obs }` para o `query_target` solicitado (`len(Ans) == 1` é identificável!).
5. **INV-05 (`UNDERCUTS` Temporal em `Evidence` e `Justification` — `B3-R4`):**
   - Projeções simétricas `U_ev(e, S)` / `effective_status(e, S)` e **`U_just(j, S)` / `effective_justification_status(j, S)`** (com `AND` interno entre premissas de `j` e `OR` entre justificativas alternativas independentes). `UNDERCUTS` sobre `UNDERCUTS` proibido em v0.1. `Source.status` e `RETRACTED_BY_SOURCE` são invalidações globais retroativas em v0.1.
6. **INV-06 (Mundo Aberto no Núcleo Mínimo `M2-B`):** regras estritamente positivas explícitas (`in_premises` apenas; zero `OUT-premises` no v0.1).
7. **INV-07 (Linhagem vs. Cadeia Global e SQLite WAL Seguro):** no `event_log` (com registro gênese `event_seq = 0`), `parent_event_seq` (FK `event_log(event_seq)`, `CHECK (parent_event_seq < event_seq)`) define `ActivePath(head_seq)`, enquanto `prev_global_event_sha256` encadeia estritamente `event_seq - 1` global sobre RFC 8785 JCS em transação atômica `BEGIN IMMEDIATE`. SQLite ativo somente em disco local com backup WAL seguro (`Connection.backup()` ou `wal_checkpoint(TRUNCATE)` + fechamento limpo).
8. **INV-08 (Gate Uniforme de Dados `M3` e Honestidade — `M1-R4`):** **nenhum dataset pode ser baixado ou ingerido (Marco `M3`) antes da aprovação formal conjunta de `D-008 + D-019 + D-020`** e de manifesto de licenças por item. Nenhum código, schema executável ou experimento foi criado/executado nesta etapa `(FATO DA PASTA)`.

---

## 3. Arquitetura Consolidada (5 Componentes Desacoplados — REV5) `(PROPOSTA)`

```mermaid
flowchart TB
    INP["Entradas, Consultas (query_target + query_interval valid_from < valid_to)"] --> ING["Ingestão e Proveniência (thoth-norm-v1 NFC + Source + Licença por Item)"]
    ING --> ORCH["ORCHESTRATOR (Contratos textuais 0.5.0-draft -> congelamento só em M1 pós-vetores JCS)"]

    subgraph NEU["Pilar A: THOTH NEURAL (Estatístico Puro)"]
        LM["Thoth-GPT-Modern (pesos aleatórios; texto/tokens/logprobs)"]
    end

    subgraph ADP["Componente Independente: THOTH ADAPTER"]
        PARSE["thoth.adapter (parser determinístico; ClaimCandidate.scope valid_from < valid_to)"]
    end

    subgraph COG["Pilar B: THOTH COGNITIVE (M2-B Positivo Temporal em CPU)"]
        PART["Particionador Temporal (m >= 1 fatias não vazias S_1..S_m)"]
        EFF["Projeções Temporais: effective_status(e, S) e effective_justification_status(j, S)"]
        SLICE["PropositionSlice(propkey-v1, target, S) + Feasible(S) em Fraction + MaterialTuple"]
        POS["Grafo Positivo (AND premissas / OR justificativas alternativas)"]
        DEC["QueryDecision (Uniforme / TEMPORALLY_SEGMENTED / 3 Abstenções / QUARANTINED)"]
    end

    subgraph MEM["Camada de Memória (4 Camadas — SQLite Local BEGIN IMMEDIATE + Backup WAL)"]
        MW["Memória de Trabalho (RAM / TTL <= 3600s)"]
        ME["Memória Episódica (bloqueada p/ conversas reais até P-EPI-01)"]
        POL["MemoryWritePolicy (P-MEM-01 + HMAC-SHA256 RFC8785 + observed_head + Ed25519 owner)"]
        MS["Memória Semântica (event_log: gênese 0, parent_event_seq FK, prev_global_event_sha256)"]
        MP["Memória Procedural (YAML + owner_public_keys.json READ_ONLY em v0.1)"]
    end

    OUT["OrchestratorResponse"]

    ORCH -->|"NeuralRequest"| LM
    LM -->|"NeuralProposal"| ORCH
    ORCH -->|"AdapterRequest"| PARSE
    PARSE -->|"AdapterExtractionResult"| ORCH
    ORCH -->|"CognitiveEvalRequest"| PART
    PART --> EFF --> SLICE
    SLICE <--> POS
    SLICE --> DEC
    MP -.->|"Regras positivas v0.1"| POS
    DEC -->|"ValidationDecision (HMAC + observed_head)"| ORCH
    ORCH -->|"MemoryWriteRequest"| POL
    POL -->|"BEGIN IMMEDIATE + RFC 8785"| MS
    ORCH --> MW
    ORCH --> ME
    MS -->|"Contexto verificado + head"| ORCH
    ORCH --> OUT
```

---

## 4. Documentos Irmãos da Revisão REV5 (`_WORKCOPY_MISSAO_01_REV5/`)

- `GEMINI_REVIEW_THOTH_v0.5.md`
- `THOTH_NEURAL_DESIGN_v0.5.md`
- `THOTH_COGNITIVE_DESIGN_v0.5.md`
- `THOTH_INTERFACE_CONTRACTS_v0.5.md`
- `THOTH_EXPERIMENT_PLAN_v0.5.md`
- `THOTH_DECISION_REGISTER_v0.5.md`
- `THOTH_IMPLEMENTATION_ROADMAP_v0.5.md`
- `CHANGELOG_MISSAO_01_REV5.md`
