# THOTH_TECHNICAL_SPEC_v0.8 — Especificação Técnica Consolidada (Revisão REV7)

**Projeto:** THOTH.ai  
**Versão:** `0.8` *(rodada corretiva **REV7** da Missão 01; evolui `THOTH_TECHNICAL_SPEC_v0.7.md` preservando intactas `v0.1` a `v0.7`)*  
**Estado:** Proposta documental revisada — **NÃO aprovada; contratos `0.7.0-draft` permanecem especificações textuais até criação e aprovação de JSON Schemas executáveis e vetores RFC 8785 em `M1`**  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV7/THOTH_TECHNICAL_SPEC_v0.8.md`

---

## 1. Histórico Documental (`v0.1` → `v0.8`)

| Versão | Localização | Resumo da Evolução | Status |
|---|---|---|---|
| **v0.1** | `00_FOUNDATION/` `(FATO DA PASTA)` | Especificação fundadora inicial. | Original preservado |
| **v0.2–v0.6** | `_WORKCOPY_MISSAO_01/` até `_WORKCOPY_MISSAO_01_REV5/` `(FATO DA PASTA)` | Rodadas evolutivas REV1 a REV5 auditadas independentemente. | Linhas de base preservadas |
| **v0.7** *(REV6 preservada)* | `_WORKCOPY_MISSAO_01_REV6/` `(FATO DA PASTA)` | Incorporação pós-REV5 auditada em `01_RESEARCH/THOTH_INDEPENDENT_AUDIT_REV6.md`. | Linha de base preservada |
| **v0.8** *(esta revisão / REV7)* | `_WORKCOPY_MISSAO_01_REV7/` `(PROPOSTA)` | Fecha integralmente **`ACH-01` a `ACH-12`** e avalia `REC-01`–`REC-04`: FDE numérico paraconsistente baseado em testemunhas consistentes (equivalência provada em até 2 testemunhas para `E+` e 1 testemunha para `E-` afirmativo, em `O(n log n + m log m)`), `UNDERCUTS` simplificado (`claim_id = null`, `Evidence.quarantine_state`, separação escrita vs. consulta), autorização semântica e `target_layer` antes do ledger com exceção explícita de `observed_head` para replays, `ProvenanceTuple` completo (`PROVENANCE_UNIFORM`/`PROVENANCE_SEGMENTED`, `evidence_state` e `fde_witnesses`), `used_owner_nonces` e campos espelhados no Ed25519 + bloqueio de rollback *no-op*, tabela total de `decision_status`, enumeração canônica determinística e contadores observados vs. totais na identificabilidade, rejeição de colisão em `qualifiers` pós-NFC/casefold, e limpeza integral de versões/links para `v0.7`/`0.7.0-draft`. | `(PENDENTE DE VALIDAÇÃO)` |

---

## 2. Invariantes Estruturais Consolidados (REV7)

1. **INV-01 (Independência e "do zero"):** `THOTH NEURAL` inicia exclusivamente de pesos aleatórios próprios sob seed registrada; proibida importação de pesos de LLMs pré-treinados e proibido reaproveitamento de benchmarks externos (incluindo Benchmark 001).
2. **INV-02 (Quarentena, `decision_attestation`, `observed_head` e `P-MEM-01` — `ACH-02`, `ACH-03`, `ACH-05`, `ACH-10`):**
   - Saídas de `THOTH NEURAL` e `thoth.adapter` carregam `quarantine_state = UNVERIFIED_PROPOSAL` (tanto em `Claim` quanto em `Evidence`).
   - Toda escrita na Memória Semântica exige verificação independente pela `MemoryWritePolicy` sob **`P-MEM-01`**:
     - **(a) Fase pré-transação:** `decision_attestation` HMAC-SHA256 sobre **RFC 8785 (JCS)** (pós-`thoth-norm-v1` NFC), `0 < expires_at_utc - issued_at_utc <= 60 s`, `iat <= now + 5 s`, `now <= exp` (timestamps RFC 3339 UTC estritos), `key_id` válida/não revogada, `issuer`, `audience`, `request_id`, `idempotency_key`, **`target_layer == request.target_layer`**, `canonical_payload_sha256` e **`semantic_write_permitted == true`** (rejeitado com `403` antes do ledger se `false`).
     - **(b) Ordem em `BEGIN IMMEDIATE`:** consulta primeiro `used_attestation_nonces` e `idempotency_ledger` (replays idempotentes autenticados retornam o `receipt_json` armazenado com `idempotent_replay = true` sem nova escrita e **sem comparar `observed_head`**; payload divergente -> `409 THOTH-ERR-IDEMPOTENCY-409`). **Somente para operação nova** (nonce e `idempotency_key` inéditas), exige `observed_head_event_seq` e `observed_head_event_sha256` idênticos ao head atual (divergência -> `409 STALE_OBSERVED_HEAD`).
     - **(c) Elegibilidade de domínio:** `Claim.quarantine_state == NONE` e `Claim.lifecycle_status == ACTIVE` (em `SUPPORTS`/`CONTESTS`); `Evidence.quarantine_state == NONE`; `Source` `ACTIVE` e fora de `TIER_0_PROPOSAL_QUARANTINE`.
   - Comandos `ROLLBACK_CHECKPOINT_SWITCH` exigem assinatura **Ed25519 offline** sobre RFC 8785 JCS (`owner_rollback_authorization`, excluindo `signature_hex`), validada contra `owner_public_keys.json` somente leitura, com igualdade obrigatória de todos os campos espelhados (`operation`, `target_event_seq`, `allow_cross_branch_restore`), `0 <= target_event_seq < head_event_seq` (proibido *no-op*), `0 < exp - iat <= 300 s`, `iat <= now + 5 s`, `now <= exp`, `used_owner_nonces` single-use e `ActivePath` obrigatório quando `allow_cross_branch_restore == false` (`403 CROSS_BRANCH_RESTORE_FORBIDDEN`).
3. **INV-03 (Intervalos Positivos, `propkey-v1` Anti-Colisão e Segmentação Ortogonal — `ACH-04`, `ACH-08`):**
   - Todo `Scope` e `query_interval` satisfaz **`valid_from < valid_to`** (duração zero rejeitada com `400 INVALID_TEMPORAL_INTERVAL`).
   - `Proposition` é atemporal (`propkey-v1` sobre JCS estruturado, com rejeição obrigatória `400 QUALIFIER_KEY_COLLISION_AFTER_NORM` para colisões de chaves em `qualifiers` após `strip + NFC + casefold`).
   - Cada `PropositionSlice` separa `DecisionMaterialTuple` de `ProvenanceTuple` (com `active_*_ids`, mapa `evidence_state` restrito ao enum de `effective_status` e `fde_witnesses`). Fatias adjacentes só coalescem quando ambas as tuplas são idênticas. `overall_decision_status` dispara `TEMPORALLY_SEGMENTED` se `DecisionMaterialTuple` variar; `overall_provenance_status` assume o enum fechado **`PROVENANCE_UNIFORM`** ou **`PROVENANCE_SEGMENTED`** independentemente.
4. **INV-04 (FDE Numérico por Testemunhas Consistentes, `decision_status` Total e Identificabilidade Finita — `ACH-01`, `ACH-06`, `ACH-07`, `ACH-11`, `ACH-12`):**
   - `NUMERIC_INTERVAL` usa `fractions.Fraction` internamente e serialização wire/hash canônica `numerator/denominator` (`"0/1"`, `"-inf"`, `"+inf"`; rejeição wire `400 NON_CANONICAL_RATIONAL` para `"2/4"`, `"-0/1"`, floats/decimais).
   - A ponte FDE numérica avalia separadamente `E+` e `E-` por **testemunhas consistentes** (equivalência demonstrada em 1D: até 2 intervalos testemunhas para `E+` em `O(n log n)` e 1 intervalo para `E-` afirmativo em `O(n)`, mais cobertura `K ⊆ N_union` em `O(m log m)` — complexidade total `O(n log n + m log m)` sem enumeração exponencial `2^n`), garantindo monotonicidade de suportes brutos (distinta de revisões não-monotônicas), zero verdade vacuosa e separação face à consistência global do slot (`Feasible(S)` e 6 estados de `slot_consistency_status`).
   - `decision_status` por fatia segue tabela normativa total de precedência (Seção 4.4 de `COGNITIVE v0.7`): qualquer conflito aberto (`B`, `open_conflict_ids != []` ou estado conflitante de slot) prevalece como `ABSTAINED_UNRESOLVED_CONFLICT`.
   - Identificabilidade em v0.1 restringe-se a `H_admissible` finito enumerável (`400 UNBOUNDED_HYPOTHESIS_DOMAIN_UNSUPPORTED_IN_V01` para domínios infinitos) em **ordem canônica determinística**, separando contadores observados (`evaluated_*`, `observed_*`) de totais completos (`total_* == null` quando `enumeration_complete == false`), com 4 saídas exaustivas (incluindo `ABSTAINED_UNIDENTIFIABLE` e `ABSTAINED_IDENTIFIABILITY_UNPROVEN`).
5. **INV-05 (`UNDERCUTS` Simplificado em `Evidence` e `Justification` — `ACH-02`, `B6-R5`):**
   - Todo `Evidence(stance = UNDERCUTS)` possui **`claim_id = null`**, `quarantine_state` próprio, identidade/proveniência próprias e alvo único não-`UNDERCUTS` (sem aninhamento). Escrita exige sobreposição temporal com o alvo; consulta projeta via `eligible_undercutter(u, S, target)` (`U_ev`/`U_just`). `OR` entre justificativas alternativas é disjunção lógica sem pressupor independência epistêmica nem somar confiança. `Source.status` e `RETRACTED_BY_SOURCE` são invalidações globais retroativas em v0.1.
6. **INV-06 (Mundo Aberto no Núcleo Mínimo `M2-B`):** regras estritamente positivas explícitas (`len(in_premises) >= 1`; zero `OUT-premises` no v0.1).
7. **INV-07 (Linhagem vs. Cadeia Global e SQLite WAL Seguro):** gênese `0`, `parent_event_seq` FK (`CHECK (parent_event_seq < event_seq)`), `prev_global_event_sha256` encadeando `event_seq - 1` sobre RFC 8785 JCS em `BEGIN IMMEDIATE`; SQLite local com backup WAL testado (`Connection.backup()` / `wal_checkpoint(TRUNCATE)`).
8. **INV-08 (Gate Uniforme de Dados `M3`, Metodologia MFU e Honestidade — `M1-R4`, `M1-R5`, `M2-R5`):** **nenhum dataset pode ser baixado ou ingerido (Marco `M3`) antes da aprovação formal conjunta de `D-008 + D-019 + D-020`**; `MFU_approx` usa exclusivamente `N_matmul_total` (excluindo `RMSNorm` e ops elementwise); `M2-A` e `M2-B` executam em paralelo após `M1`, `M3` depende de `M2-A + D-008 + D-019 + D-020`, e `M5` depende de `M2-B + M4`. Zero código, schemas executáveis ou experimentos executados nesta etapa `(FATO DA PASTA)`.

---

## 3. Arquitetura Consolidada (5 Componentes Desacoplados — REV7) `(PROPOSTA)`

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
        EFF["Projeções Temporais: eligible_undercutter (claim_id=null), U_ev e U_just"]
        SLICE["PropositionSlice: Testemunhas 1D O(n log n + m log m) + Feasible(S) + DecisionMaterialTuple + ProvenanceTuple"]
        POS["Grafo Positivo (AND premissas / OR lógico entre provas alternativas)"]
        DEC["QueryDecision (Tabela Total + TEMPORALLY_SEGMENTED / PROVENANCE_SEGMENTED / 4 Abstenções / QUARANTINED)"]
    end

    subgraph MEM["Camada de Memória (4 Camadas — SQLite Local BEGIN IMMEDIATE + Backup WAL)"]
        MW["Memória de Trabalho (RAM / TTL <= 3600s)"]
        ME["Memória Episódica (bloqueada p/ conversas reais até P-EPI-01)"]
        POL["MemoryWritePolicy (P-MEM-01 + HMAC/semantic_write_permitted + Ledger antes do Head + Ed25519 owner)"]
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

## 4. Documentos Irmãos da Revisão REV7 (`_WORKCOPY_MISSAO_01_REV7/`) (`ACH-09` Corrigido)

- `GEMINI_REVIEW_THOTH_v0.7.md`
- `THOTH_NEURAL_DESIGN_v0.7.md`
- `THOTH_COGNITIVE_DESIGN_v0.7.md`
- `THOTH_INTERFACE_CONTRACTS_v0.7.md`
- `THOTH_EXPERIMENT_PLAN_v0.7.md`
- `THOTH_DECISION_REGISTER_v0.7.md`
- `THOTH_IMPLEMENTATION_ROADMAP_v0.7.md`
- `CHANGELOG_MISSAO_01_REV7.md`
