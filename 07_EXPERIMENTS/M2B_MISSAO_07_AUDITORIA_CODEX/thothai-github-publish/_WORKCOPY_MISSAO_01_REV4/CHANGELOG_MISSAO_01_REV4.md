# CHANGELOG_MISSAO_01_REV4 — Rastreabilidade Integral (Auditoria Independente da REV3 → Revisão REV4)

**Projeto:** THOTH.ai  
**Data:** 07/12/2026  
**Finalidade:** registrar 1-para-1 todas as correções aplicadas na nova cópia de trabalho `_WORKCOPY_MISSAO_01_REV4/` em resposta à **Auditoria Independente da REV3 (ChatGPT, v0.1, 07/12/2026)**, preservando integralmente `_WORKCOPY_MISSAO_01/`, `_WORKCOPY_MISSAO_01_REV2/`, `_WORKCOPY_MISSAO_01_REV3/` e as 13 pastas oficiais.

---

## 1. Mapa de Versões e Integridade Preservada `(FATO DA PASTA)`

- **Preservados 100% intactos:** os 3 documentos fundadores em `00_FOUNDATION/`, `01_RESEARCH/` (3 auditorias ChatGPT no Drive S2), `02_NEURAL_MODEL/`–`12_BACKUPS/` (11 pastas vazias no Drive S2), `_WORKCOPY_MISSAO_01/` (8 arquivos v0.1), `_WORKCOPY_MISSAO_01_REV2/` (9 arquivos REV2) e `_WORKCOPY_MISSAO_01_REV3/` (9 arquivos REV3).
- **Zero código executável, zero JSON Schemas executáveis, zero datasets e zero treinamento** criados/executados nesta etapa.

| Arquivo REV3 (Preservado em `_WORKCOPY_MISSAO_01_REV3/`) | Arquivo REV4 (em `_WORKCOPY_MISSAO_01_REV4/`) |
|---|---|
| `GEMINI_REVIEW_THOTH_v0.3.md` | `GEMINI_REVIEW_THOTH_v0.4.md` |
| `THOTH_TECHNICAL_SPEC_v0.4.md` | `THOTH_TECHNICAL_SPEC_v0.5.md` |
| `THOTH_NEURAL_DESIGN_v0.3.md` | `THOTH_NEURAL_DESIGN_v0.4.md` |
| `THOTH_COGNITIVE_DESIGN_v0.3.md` | `THOTH_COGNITIVE_DESIGN_v0.4.md` |
| `THOTH_INTERFACE_CONTRACTS_v0.3.md` | `THOTH_INTERFACE_CONTRACTS_v0.4.md` |
| `THOTH_EXPERIMENT_PLAN_v0.3.md` | `THOTH_EXPERIMENT_PLAN_v0.4.md` |
| `THOTH_DECISION_REGISTER_v0.3.md` | `THOTH_DECISION_REGISTER_v0.4.md` |
| `THOTH_IMPLEMENTATION_ROADMAP_v0.3.md` | `THOTH_IMPLEMENTATION_ROADMAP_v0.4.md` |
| `CHANGELOG_MISSAO_01_REV3.md` | `CHANGELOG_MISSAO_01_REV4.md` |

---

## 2. Matriz Completa de Resolução (`B1-R3`–`B5-R3`, `S1`–`S5`, Governança M0 e Snapshot S2)

| Código da Auditoria REV3 | Problema Identificado | Documentos Atualizados em REV4 | Solução Aplicada |
|---|---|---|---|
| **B1-R3** | `Proposition` guardava um único `raw_fde_value` global incompatível com consultas temporais variáveis (`T`, `B`, `T`). | `COGNITIVE v0.4`, `SPEC v0.5`, `CONTRACTS v0.4`, `EXPERIMENTS v0.4`, `DECISIONS v0.4` | `Proposition` tornou-se identidade atemporal (`timeless_scope`); toda avaliação FDE é projetada por fatia elementar em **`PropositionSlice(proposition_key, target_query_spec, seg_start, seg_end)`** com `TEMPORALLY_SEGMENTED` + `slices[]` e cache opcional invalidado por `head_event_seq` (`EXP-C1c`). |
| **B4-R3** | Mapeamento FDE incompleto para `EXCLUSIVE_ENUM` e `AFFIRM(I)` vs. `NEGATE(J)` parcial em `NUMERIC_INTERVAL`. | `COGNITIVE v0.4`, `SPEC v0.5`, `CONTRACTS v0.4`, `EXPERIMENTS v0.4` | Definida avaliação FDE estritamente sobre proposições-alvo concretas (`slot == v_target`, `value_in(K)`), separada da consistência de slot (`slot_consistency_status`), e região factível exata `Feasible(S) = Intersecao(I_a) \ Uniao(J_b)` (coberto em `EXP-C1b`). |
| **B4-R3a** | Inconsistência de caminho de campos de escopo (`valid_from`/`valid_to` soltos vs. `c1.scope.domain`). | `COGNITIVE v0.4`, `SPEC v0.5`, `CONTRACTS v0.4`, `DECISIONS v0.4` | Unificado um único objeto **`Scope`** (`domain`, `qualifiers`, `valid_from`, `valid_to`) em `Claim.scope`, `Evidence.scope` e `ClaimCandidate.scope`, e `Proposition.timeless_scope` (`domain`, `qualifiers`). |
| **B2-R3** | `ABSTAINED_UNIDENTIFIABLE` não exigia divergência na resposta consultada (`g_query`). | `COGNITIVE v0.4`, `SPEC v0.5`, `CONTRACTS v0.4`, `EXPERIMENTS v0.4` | Exigidas hipóteses admissíveis `h1, h2 in H_admissible` satisfazendo `f_obs(h1) == f_obs(h2) == O_obs` **e `g_query(h1) != g_query(h2)`** sobre `query_target`, com registro de `admissibility_basis`, `observation_model_version` e controle negativo (parâmetros irrelevantes não identificáveis com consulta identificável) em `EXP-C6c`. |
| **B3/B4-R3 & S5** | `UNDERCUTS` e `effective_status` não eram segmentados temporalmente; faltava caso de justificativa alternativa independente. | `COGNITIVE v0.4`, `CONTRACTS v0.4`, `EXPERIMENTS v0.4`, `ROADMAP v0.4` | Removido `effective_status` escalar de `Evidence`; projeção temporal `effective_status(e, S)` via interseção `e.scope`, `u.scope` e `query_interval`; adicionados testes de undercut parcial no tempo + reativação segmentada + preservação de justificativa alternativa `J2` em `EXP-C4b`. |
| **B5-R3** | Ambiguidade entre `prev_audit_sha256` global e `parent_event_seq`; faltavam canonicalização, FK raiz e serialização concorrente. | `COGNITIVE v0.4`, `SPEC v0.5`, `CONTRACTS v0.4`, `EXPERIMENTS v0.4`, `DECISIONS v0.4` | Separados `parent_event_seq` (FK `event_log(event_seq)` com linha gênese `event_seq = 0`) e `prev_global_event_sha256` (`event_seq - 1` global) + `parent_state_event_sha256`, canonicalização **RFC 8785 (JCS UTF-8 NFC)**, transação atômica **`BEGIN IMMEDIATE`** e guarda otimista `expected_head_event_seq` (`THOTH-ERR-CONFLICT-409`, `EXP-C8a`). |
| **S1** | `decision_attestation` e `P-MEM-01` não estavam especificadas como política operacional completa. | `CONTRACTS v0.4`, `SPEC v0.5`, `EXPERIMENTS v0.4`, `ROADMAP v0.4`, `DECISIONS v0.4` | Especificados protocolo completo **`decision_attestation`** (HMAC-SHA256 JCS, `key_id`/rotação/revogação, `audience`, `request_id`, `idempotency_key`, `nonce` anti-replay, TTL 60 s, fail-closed) e tabela operacional integral de **`P-MEM-01`** para as 4 camadas de memória (8 testes em `EXP-I1`). |
| **S2** | `EXP-N8` igualava médias `r`, não distribuição de bytes por sequência/lote. | `NEURAL v0.4`, `EXPERIMENTS v0.4`, `DECISIONS v0.4` | Renomeado para **contexto médio esperado em bytes**, exigindo relato de quantis (`min, p10, p50, média, p90, max`) de bytes por janela/sequência/batch + opção de avaliação em trechos UTF-8 brutos alinhados. |
| **S3** | Loss inicial em `EXP-N2` não provava correção da máscara causal. | `NEURAL v0.4`, `EXPERIMENTS v0.4`, `ROADMAP v0.4` | Adicionados em `EXP-N2` o **teste causal forward direto** (invariância de logits `0..t` ao mutar `t+1..T-1`) e o **teste backward** (gradiente zero em posições futuras). |
| **S4** | Limite fixo `12,67 GB` de RAM em `EXP-N7`. | `NEURAL v0.4`, `EXPERIMENTS v0.4`, `ROADMAP v0.4`, `DECISIONS v0.4` | Substituído por **teto dinâmico derivado do ambiente efetivo** (`ram_used_peak_gb <= 0.80 * ram_total_gb`) com registro de `ram_total_gb` e `ram_available_start_gb`. |
| **Governança M0 (§6)** | 7 decisões (`D-007, D-010, D-015, D-018, D-020, D-021, D-022`) sem mapeamento explícito na matriz M0. | `DECISIONS v0.4`, `ROADMAP v0.4`, `REVIEW v0.4` | Criada matriz M0 completa (Grupos `G1`–`G6`) cobrindo explicitamente **16/16 decisões (`D-007` a `D-022`)** + ficha individual de aprovação para cada ID; todas mantidas **PENDENTES** (inclusive `D-019` exclusiva do responsável). |
| **Snapshot S2 (§2.5)** | Atualização do inventário vivo do Drive com a Auditoria REV3 em `01_RESEARCH/` e atribuição datada da quota. | `REVIEW v0.4`, `DECISIONS v0.4`, `CHANGELOG REV4` | Registrado Snapshot S2 (`07/12/2026 18:25`: 3 auditorias em `01_RESEARCH/`, 11 pastas vazias `02_NEURAL_MODEL`–`12_BACKUPS`) e mantida atribuição datada da consulta de quota (`07/12/2026 17:23`). |

---

## 3. Pendências Mantidas

- Nova auditoria independente sobre `_WORKCOPY_MISSAO_01_REV4/`.
- Decisão explícita do responsável sobre **todos os 16 itens `D-007` a `D-022`** (especialmente **`D-019` licenciamento** e **`D-008` corpus/LGPD**).
- Nenhuma implementação (`M1`, `M2-B`, `M2-A`), congelamento de contratos ou download de dados (`M3`) iniciado.
