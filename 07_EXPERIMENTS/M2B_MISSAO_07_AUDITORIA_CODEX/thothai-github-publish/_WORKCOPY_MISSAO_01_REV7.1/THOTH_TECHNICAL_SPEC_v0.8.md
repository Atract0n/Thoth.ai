# THOTH_TECHNICAL_SPEC_v0.8 — Especificação Técnica Consolidada (REV7.1)

**Projeto:** THOTH.ai  
**Versão:** `0.8` — revisão cirúrgica **REV7.1** *(evolui `_WORKCOPY_MISSAO_01_REV7/` preservando REV1–REV7 imutáveis; contratos permanecem **`0.7.0-draft`** não congelados)*  
**Estado:** Proposta documental revisada — **NÃO aprovada; preparação exclusivamente local; zero código, zero schemas executáveis e zero sincronização automática com o Drive**  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV7.1/THOTH_TECHNICAL_SPEC_v0.8.md`

---

## 1. Histórico Documental (`v0.1` → `v0.8` / REV7.1)

| Versão | Localização | Resumo da Evolução | Status |
|---|---|---|---|
| **v0.1** | `00_FOUNDATION/` `(FATO DA PASTA)` | Especificação fundadora inicial. | Original preservado |
| **v0.2–v0.7** | `_WORKCOPY_MISSAO_01/` até `_WORKCOPY_MISSAO_01_REV6/` `(FATO DA PASTA)` | Rodadas evolutivas REV1 a REV6 auditadas independentemente. | Linhas de base preservadas |
| **v0.8 (REV7)** | `_WORKCOPY_MISSAO_01_REV7/` `(FATO DA PASTA)` | Fechamento de `ACH-01`–`ACH-12`, sincronizado e verificado no Drive (Snapshot S5). | Imutável preservada |
| **v0.8 (REV7.1)** *(esta revisão)* | `_WORKCOPY_MISSAO_01_REV7.1/` `(PROPOSTA)` | Correção cirúrgica dos 6 achados **`REV7.1-N1` a `REV7.1-N6`**: estados de `slot_consistency_status` para todos os 4 domínios (incluindo esgotamento de `EXCLUSIVE_ENUM`), proveniência dedicada de undercutters (`active_undercutter_ids` + `undercutter_records`), matriz individual de escrita `P-MEM-01` (`APPEND_CLAIM`/`APPEND_EVIDENCE`/`APPEND_UNDERCUT` com `intrinsic_status == ASSERTED_ACTIVE`), varredura celular 1D sem `epsilon` com seleção canônica lexicográfica + cobertura gulosa mínima em `O(n log n + m log m)` incluindo materialização, Snapshot S5 do Drive preservando S4, e manifesto documental de validação (`REV7.1_INDEPENDENT_VALIDATION.md`). | `(PENDENTE DE VALIDAÇÃO)` |

---

## 2. Invariantes Estruturais Consolidados (REV7.1)

1. **INV-01 (Independência e "do zero"):** `THOTH NEURAL` inicia exclusivamente de pesos aleatórios próprios sob seed registrada; proibida importação de pesos de LLMs pré-treinados e proibido reaproveitamento de benchmarks externos (incluindo Benchmark 001).
2. **INV-02 (Quarentena, `decision_attestation`, `observed_head` e `P-MEM-01` — `REV7.1-N3`):**
   - Saídas de `THOTH NEURAL` e `thoth.adapter` carregam `quarantine_state = UNVERIFIED_PROPOSAL` (tanto em `Claim` quanto em `Evidence`).
   - Toda escrita na Memória Semântica executa estritamente na ordem: **(a) Fase A pré-transação** (HMAC-SHA256 sobre RFC 8785 JCS pós-`thoth-norm-v1`, `0 < exp - iat <= 60 s`, `iat <= now + 5 s`, `now <= exp` em RFC 3339 UTC estrito, `target_layer == request.target_layer`, `semantic_write_permitted == true`, `write_autonomy_enabled == false`); **(b) Fase B em `BEGIN IMMEDIATE`** (consulta primeiro `used_attestation_nonces` e `idempotency_ledger` devolvendo `idempotent_replay = true` sem comparar head em replays autenticados; **somente para operação nova** exige `observed_head` idêntico ao head atual -> `409 STALE_OBSERVED_HEAD`); **(c) pré-condições individuais por operação** (`APPEND_CLAIM`, `APPEND_EVIDENCE`, `APPEND_UNDERCUT` em `CONTRACTS v0.7` §3.1 — incluindo `intrinsic_status == ASSERTED_ACTIVE`, quarentena `NONE`, `Source` elegível e integridade referencial — **antes de qualquer mutação do ledger**).
   - Comandos `ROLLBACK_CHECKPOINT_SWITCH` exigem assinatura **Ed25519 offline** sobre RFC 8785 JCS (`owner_rollback_authorization`, excluindo `signature_hex`), validada contra `owner_public_keys.json`, com igualdade de todos os campos espelhados (`operation`, `target_event_seq`, `allow_cross_branch_restore`), `0 <= target_event_seq < head_event_seq` (proibido *no-op*), `0 < exp - iat <= 300 s`, `iat <= now + 5 s`, `now <= exp`, `used_owner_nonces` single-use e `ActivePath` obrigatório quando `allow_cross_branch_restore == false` (`403 CROSS_BRANCH_RESTORE_FORBIDDEN`).
3. **INV-03 (Intervalos Positivos, `propkey-v1` Anti-Colisão e Segmentação Ortogonal — `REV7.1-N2`):**
   - Todo `Scope` e `query_interval` satisfaz **`valid_from < valid_to`** (`400 INVALID_TEMPORAL_INTERVAL`).
   - `Proposition` é atemporal (`propkey-v1`, com rejeição `400 QUALIFIER_KEY_COLLISION_AFTER_NORM` para colisões de chaves em `qualifiers`).
   - Cada `PropositionSlice` separa `DecisionMaterialTuple` de `ProvenanceTuple`. Em `ProvenanceTuple`, evidências diretas (`active_evidence_ids`, `evidence_state`) permanecem estritamente separadas da proveniência dedicada de undercutters (`active_undercutter_ids[]`, `undercutter_records[]` com `undercutter_id`, `undercutter_status`, `target_evidence_id`, `target_justification_id`, `source_id`, `scope`, `quarantine_state`), mais `fde_witnesses`. Fatias adjacentes só coalescem se ambas as tuplas forem idênticas; `overall_provenance_status in {"PROVENANCE_UNIFORM", "PROVENANCE_SEGMENTED"}`.
4. **INV-04 (Estados por Domínio, FDE Numérico sem `epsilon`, `decision_status` Total e Identificabilidade Finita — `REV7.1-N1`, `REV7.1-N4`):**
   - `slot_consistency_status` possui enum fechado de 9 estados particionando exaustivamente **`BOOLEAN`**, **`FREE_TEXT`**, **`EXCLUSIVE_ENUM`** (incluindo esgotamento `DOMAIN_EXHAUSTED_BY_NEGATIONS` -> `Conflict(EXCLUSIVE_DOMAIN_EXHAUSTED)`) e **`NUMERIC_INTERVAL`** (6 estados preservados).
   - `NUMERIC_INTERVAL` usa `fractions.Fraction` internamente e serialização wire/hash `numerator/denominator` (`"0/1"`, `"-inf"`, `"+inf"`; rejeição wire `400 NON_CANONICAL_RATIONAL`).
   - A ponte FDE numérica avalia separadamente `E+` e `E-` por **testemunhas consistentes** (equivalência em 1D: `<= 2` testemunhas para `E+`, `1` testemunha para `E-` afirmativo, cobertura gulosa mínima `K ⊆ N_union`), mediante **decomposição celular exata sem `epsilon`** (`{c_j}` e `(c_j, c_{j+1})`), *min-heaps* de remoção *lazy* (`H_L`, `H_R`) e desempate lexicográfico por `claim_id`, em complexidade demonstrada **`O(n log n + m log m)` incluindo decisão, seleção canônica e materialização de testemunhos**. Preserva monotonicidade de suportes brutos (distinta de revisões não-monotônicas), zero verdade vacuosa e separação face à consistência global do slot.
   - `decision_status` por fatia segue função determinística total por precedência (`COGNITIVE v0.7` §4.4): qualquer conflito proposicional ou de slot nos 4 domínios prevalece como `ABSTAINED_UNRESOLVED_CONFLICT`.
   - Identificabilidade em v0.1 restringe-se a `H_admissible` finito enumerável (`400 UNBOUNDED_HYPOTHESIS_DOMAIN_UNSUPPORTED_IN_V01`) em ordem canônica determinística, separando contadores observados de totais completos (`total_* == null` se `enumeration_complete == false`).
5. **INV-05 (`UNDERCUTS` Simplificado em `Evidence` e `Justification` — `ACH-02`, `REV7.1-N2`, `REV7.1-N3`):**
   - Todo `Evidence(stance = UNDERCUTS)` possui **`claim_id = null`**, `quarantine_state` próprio, `intrinsic_status == ASSERTED_ACTIVE` na escrita, identidade/proveniência próprias e alvo único não-`UNDERCUTS` (sem aninhamento). Escrita exige sobreposição temporal com o alvo; consulta projeta via `eligible_undercutter(u, S, target)` (`U_ev`/`U_just`) e expõe proveniência em `active_undercutter_ids` / `undercutter_records`. `OR` entre justificativas alternativas é disjunção lógica sem pressupor independência epistêmica.
6. **INV-06 (Mundo Aberto no Núcleo Mínimo `M2-B`):** regras estritamente positivas explícitas (`len(in_premises) >= 1`; zero `OUT-premises` no v0.1).
7. **INV-07 (Linhagem vs. Cadeia Global e SQLite WAL Seguro):** gênese `0`, `parent_event_seq` FK (`CHECK (parent_event_seq < event_seq)`), `prev_global_event_sha256` encadeando `event_seq - 1` sobre RFC 8785 JCS em `BEGIN IMMEDIATE`; SQLite local com backup WAL testado (`Connection.backup()` / `wal_checkpoint(TRUNCATE)`).
8. **INV-08 (Gate Uniforme de Dados `M3`, Metodologia MFU e Honestidade):** **nenhum dataset pode ser baixado ou ingerido (Marco `M3`) antes da aprovação formal conjunta de `D-008 + D-019 + D-020`**; `MFU_approx` usa exclusivamente `N_matmul_total` (`THOTH_NEURAL_DESIGN_v0.7.md` preservado sem alteração); `M2-A` e `M2-B` executam em paralelo após `M1`, `M3` depende de `M2-A + D-008 + D-019 + D-020`, e `M5` depende de `M2-B + M4`. Zero código, schemas executáveis ou experimentos funcionais executados nesta etapa `(FATO DA PASTA)`.

---

## 3. Arquitetura Consolidada (5 Componentes Desacoplados — REV7.1) `(PROPOSTA)`

```mermaid
flowchart TB
    INP["Entradas e Consultas (query_target + query_interval valid_from < valid_to)"] --> ING["Ingestão e Proveniência (thoth-norm-v1 NFC + Anti-Colisão qualifiers + Licença por Item)"]
    ING --> ORCH["ORCHESTRATOR (Contratos textuais 0.7.0-draft -> congelamento só em M1 pós-vetores JCS)"]

    subgraph NEU["Pilar A: THOTH NEURAL (Estatístico Puro)"]
        LM["Thoth-GPT-Modern (pesos aleatórios; texto/tokens/logprobs)"]
    end

    subgraph ADP["Componente Independente: THOTH ADAPTER"]
        PARSE["thoth.adapter (parser determinístico; ClaimCandidate.scope valid_from < valid_to)"]
    end

    subgraph COG["Pilar B: THOTH COGNITIVE (M2-B Positivo Temporal em CPU)"]
        PART["Particionador Temporal (m >= 1 fatias não vazias S_1..S_m)"]
        EFF["Projeções Temporais: eligible_undercutter (claim_id=null), U_ev, U_just + undercutter_records"]
        SLICE["PropositionSlice: Células 1D sem epsilon O(n log n + m log m) + 4 Domínios + DecisionMaterialTuple + ProvenanceTuple"]
        POS["Grafo Positivo (AND premissas / OR lógico entre provas alternativas)"]
        DEC["QueryDecision (Tabela Total + TEMPORALLY_SEGMENTED / PROVENANCE_SEGMENTED / 4 Abstenções / QUARANTINED)"]
    end

    subgraph MEM["Camada de Memória (4 Camadas — SQLite Local BEGIN IMMEDIATE + Backup WAL)"]
        MW["Memória de Trabalho (RAM / TTL <= 3600s)"]
        ME["Memória Episódica (bloqueada p/ conversas reais até P-EPI-01)"]
        POL["MemoryWritePolicy (P-MEM-01 §3.1: APPEND_CLAIM/EVIDENCE/UNDERCUT + Ledger antes do Head + Ed25519 owner)"]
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

## 4. Documentos Irmãos da Revisão REV7.1 (`_WORKCOPY_MISSAO_01_REV7.1/`)

- `GEMINI_REVIEW_THOTH_v0.7.md` *(atualizado para Snapshot S5 e `REV7.1-N5`/`N6`)*
- `THOTH_NEURAL_DESIGN_v0.7.md` *(preservado idêntico byte-a-byte à REV7 — não afetado por `REV7.1-N1`–`N6`)*
- `THOTH_COGNITIVE_DESIGN_v0.7.md` *(atualizado para `REV7.1-N1`–`N4`)*
- `THOTH_INTERFACE_CONTRACTS_v0.7.md` *(atualizado para `REV7.1-N1`–`N4`, mantendo `0.7.0-draft`)*
- `THOTH_EXPERIMENT_PLAN_v0.7.md` *(atualizado para `REV7.1-N1`–`N4` e `N6`)*
- `THOTH_DECISION_REGISTER_v0.7.md` *(atualizado para REV7.1; `D-007`–`D-022` permanecem `PENDENTES`)*
- `THOTH_IMPLEMENTATION_ROADMAP_v0.7.md` *(atualizado para REV7.1 e Snapshot S5)*
- `CHANGELOG_MISSAO_01_REV7.1.md`
- `REV7.1_INDEPENDENT_VALIDATION.md`
- `REV7.1_INTEGRITY_MANIFEST.md`
