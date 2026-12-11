# CHANGELOG_MISSAO_01_REV7 — Rastreabilidade Integral (Auditoria REV6 → Revisão REV7)

**Projeto:** THOTH.ai  
**Data:** 07/12/2026  
**Finalidade:** registrar 1-para-1 o fechamento integral dos 12 achados (`ACH-01`–`ACH-12`) e a disposição individual das 4 recomendações (`REC-01`–`REC-04`) de `01_RESEARCH/THOTH_INDEPENDENT_AUDIT_REV6.md` na nova cópia de trabalho `_WORKCOPY_MISSAO_01_REV7/`, preservando integralmente REV1–REV6, os documentos fundadores, todas as auditorias anteriores e as 13 pastas oficiais.

---

## 1. Preservação e Mapa de Arquivos (`REV6` → `REV7`) `(FATO DA PASTA)`

- **Preservados 100% intactos:** `00_FOUNDATION/` (3 fundadores), `01_RESEARCH/` (6 auditorias/pareceres), `02_NEURAL_MODEL/`–`12_BACKUPS/` (11 pastas oficiais vazias), REV1 (8 arq.), REV2 (9), REV3 (9), REV4 (9), REV5 (9) e REV6 (9).
- **Escopo estritamente documental:** zero código executável do THOTH.ai, zero JSON Schemas executáveis, zero banco SQLite, zero dependência instalada, zero download/ingestão de datasets e zero treinamento.
- **Governança preservada:** todas as 16 decisões `D-007` a `D-022` permanecem estritamente `PENDENTES`; `D-019` permanece escolha exclusiva do responsável; o gate de dados de `M3` permanece `D-008 + D-019 + D-020`; contratos atualizados textualmente para `0.7.0-draft` sem congelamento.

| Arquivo REV6 (Preservado em `_WORKCOPY_MISSAO_01_REV6/`) | Arquivo REV7 (em `_WORKCOPY_MISSAO_01_REV7/`) |
|---|---|
| `CHANGELOG_MISSAO_01_REV6.md` | `CHANGELOG_MISSAO_01_REV7.md` |
| `GEMINI_REVIEW_THOTH_v0.6.md` | `GEMINI_REVIEW_THOTH_v0.7.md` |
| `THOTH_TECHNICAL_SPEC_v0.7.md` | `THOTH_TECHNICAL_SPEC_v0.8.md` |
| `THOTH_NEURAL_DESIGN_v0.6.md` | `THOTH_NEURAL_DESIGN_v0.7.md` |
| `THOTH_COGNITIVE_DESIGN_v0.6.md` | `THOTH_COGNITIVE_DESIGN_v0.7.md` |
| `THOTH_INTERFACE_CONTRACTS_v0.6.md` | `THOTH_INTERFACE_CONTRACTS_v0.7.md` |
| `THOTH_EXPERIMENT_PLAN_v0.6.md` | `THOTH_EXPERIMENT_PLAN_v0.7.md` |
| `THOTH_DECISION_REGISTER_v0.6.md` | `THOTH_DECISION_REGISTER_v0.7.md` |
| `THOTH_IMPLEMENTATION_ROADMAP_v0.6.md` | `THOTH_IMPLEMENTATION_ROADMAP_v0.7.md` |

---

## 2. Matriz 1-para-1 de Fechamento dos 12 Achados (`ACH-01`–`ACH-12`)

| ID | Gravidade | Problema Apontado na Auditoria REV6 | Documentos Atualizados em REV7 | Solução Aplicada na REV7 |
|---|---|---|---|---|
| **ACH-01** | **BLOQUEADOR** | `Aff_Inter(S) == vazio` em `B1-R5` destruía suporte de afirmações disjuntas (`B -> N`, `F -> N`, `B -> F`). | `COGNITIVE v0.7`, `SPEC v0.8`, `EXPERIMENTS v0.7`, `DECISIONS v0.7`, `ROADMAP v0.7` | Adotada semântica de testemunhas consistentes com prova matemática da equivalência 1D em `1 <= len(W+) <= 2` testemunhas para `E+` (`sweep-line O(n log n)` sobre `S_L`/`S_R`) e `len(W-) == 1` para `E-` afirmativo (`O(n)`), mais cobertura `K ⊆ N_union` (`O(m log m)`). Eliminada enumeração `2^n`; preservadas monotonicidade bruta (distinta de revisões não-monotônicas), não explosão, ausência de verdade vacuosa, `fde_witnesses` e regressões 1A/1B/1C em `EXP-C1b`/`EXP-C9`. |
| **ACH-02** | **BLOQUEADOR** | `u.claim_id` obrigatório em `UNDERCUTS` sem referente definido, conflito com diagrama ER e "cobrir a fatia" na escrita `P-MEM-01`. | `COGNITIVE v0.7`, `CONTRACTS v0.7`, `SPEC v0.8`, `EXPERIMENTS v0.7`, `DECISIONS v0.7` | Adotado modelo simplificado: `claim_id = null` obrigatório em `Evidence(stance=UNDERCUTS)`, campo próprio `Evidence.quarantine_state`, identidade/proveniência próprias, fonte elegível (`ACTIVE`, fora de `TIER_0`) e alvo único não-undercut. Separadas validação de escrita (`APPEND_UNDERCUT`, sobreposição temporal com alvo) e projeção de consulta (`eligible_undercutter`). Diagrama ER e `EXP-C4a`/`C4b` atualizados. |
| **ACH-03** | **SIGNIFICATIVO** | Falta de `semantic_write_permitted == true` e `target_layer` pré-transação em `CONTRACTS` §2.2 e contradições sobre `observed_head` em `P-MEM-01`/`INV-02`/`COGNITIVE` §6. | `CONTRACTS v0.7`, `SPEC v0.8`, `COGNITIVE v0.7`, `EXPERIMENTS v0.7` | Incluídas validação de `target_layer == request.target_layer` (`401`) e `semantic_write_permitted == true` (`403`) antes do ledger em §2.2; alinhadas todas as menções de `observed_head` para restringi-lo a operações novas, preservando replay autenticado antes do head (`EXP-I1` cenário 18). |
| **ACH-04** | **SIGNIFICATIVO** | Enum uniforme de `overall_provenance_status` ausente, `evidence_state` sem tipo formal, JSON §4.1 contraditório (`UNASSIGNED` + IDs ativos + `"ACTIVE"`) e `EXP-C1c` não atualizado. | `COGNITIVE v0.7`, `CONTRACTS v0.7`, `SPEC v0.8`, `EXPERIMENTS v0.7` | Definido `overall_provenance_status in {PROVENANCE_UNIFORM, PROVENANCE_SEGMENTED}`, especificado `evidence_state` como mapa `{evidence_id: effective_status}` (enum de `effective_status`), adicionado `fde_witnesses`, corrigido exemplo §4.1, adicionado exemplo §4.1b (`SUSTAINED` + `PROVENANCE_SEGMENTED`) e atualizado efetivamente `EXP-C1c`. |
| **ACH-05** | **SIGNIFICATIVO** | Regressão de `used_owner_nonces` e `(RFC 8785 JCS)` em §2.3, igualdade externa só para `allow_cross_branch_restore`, e ausência de erro/teste para `false` fora de `ActivePath`. | `CONTRACTS v0.7`, `SPEC v0.8`, `EXPERIMENTS v0.7`, `ROADMAP v0.7` | Restaurados schema SQLite de `used_owner_nonces` e `(RFC 8785 JCS, excluindo signature_hex)`; estendida igualdade externo vs. assinado (`401 UNSIGNED_FIELD_MISMATCH`) a `operation`, `target_event_seq` e `allow_cross_branch_restore`; definidos `403 CROSS_BRANCH_RESTORE_FORBIDDEN` e cenários 19–20 em `EXP-I1`. |
| **ACH-06** | **SIGNIFICATIVO** | Ausência de tabela normativa total mapeando conflitos de slot + FDE para `decision_status`. | `COGNITIVE v0.7`, `SPEC v0.8`, `EXPERIMENTS v0.7`, `DECISIONS v0.7` | Adicionada Seção 4.4 em `COGNITIVE v0.7` com tabela determinística total por precedência (conflitos abertos de proposição/slot sempre prevalecem como `ABSTAINED_UNRESOLVED_CONFLICT`), testada em `EXP-C1b`. |
| **ACH-07** | **SIGNIFICATIVO** | Contadores totais vs. observados ambíguos sob parada antecipada e falta de ordem determinística de enumeração em `B5-R5`. | `COGNITIVE v0.7`, `CONTRACTS v0.7`, `SPEC v0.8`, `EXPERIMENTS v0.7` | Exigida ordem canônica determinística (`lexicographic_tuple_asc`); separados `evaluated_hypothesis_count`, `observed_consistent_count`, `observed_distinct_answer_count` de `total_*` (`null` quando `enumeration_complete == false`), com exemplo §4.2 exato (`17 / 2 / 2`) e regressão em `EXP-C6c`. |
| **ACH-08** | **SIGNIFICATIVO** | Falta de regra rejeitando colisões de chaves em `qualifiers` após `strip + NFC + casefold`. | `COGNITIVE v0.7`, `CONTRACTS v0.7`, `SPEC v0.8`, `EXPERIMENTS v0.7` | Exigida rejeição `400 QUALIFIER_KEY_COLLISION_AFTER_NORM` em `propkey-v1`, `P-MEM-01`, §5 de Contratos e `EXP-C8a`. |
| **ACH-09** | **MENOR** | Referências residuais `v0.5`/`0.5.0-draft`/`0.5.1`/`3 Abstenções`/`4 auditorias`. | `SPEC v0.8`, `EXPERIMENTS v0.7`, `ROADMAP v0.7` | Atualizados os 8 links irmãos em `SPEC v0.8` §4, Mermaid (`0.7.0-draft`, `4 Abstenções`, `DecisionMaterialTuple + ProvenanceTuple`), `EXP-I3` (`0.7.1 -> 0.7.0`) e `ROADMAP v0.7` (`6` auditorias em `01_RESEARCH/`). |
| **ACH-10** | **MENOR** | `0 <= target_event_seq < new_seq` permitia rollback *no-op* sobre `head_event_seq`. | `CONTRACTS v0.7`, `SPEC v0.8`, `EXPERIMENTS v0.7` | Ajustada fronteira para `0 <= target_event_seq < head_event_seq` (`400 INVALID_ROLLBACK_TARGET`), com cenário 21 em `EXP-I1`. |
| **ACH-11** | **MENOR** | Ambiguidade `"2/4"` wire vs. serialização, fronteiras TTL Ed25519 + UTC *naive* em `EXP-I1`, RAM indireta em `EXP-N7` e cabeçalho §4 de `NEURAL`. | `COGNITIVE v0.7`, `CONTRACTS v0.7`, `NEURAL v0.7`, `EXPERIMENTS v0.7` | Clarificado `serialize_fraction(Fraction(2,4)) -> "1/2"` vs. rejeição wire `400 NON_CANONICAL_RATIONAL`; explicitados RFC 3339 UTC estrito e `TTL <= 0`/`> 300 s` em `EXP-I1` (16); explicitadas desigualdades de RAM em `EXP-N7` e `M1-R5` em `NEURAL` §4. |
| **ACH-12** | **MENOR** | Guarda `A_set != vazio` no primeiro termo de `E-` e erro explícito para domínio infinito em `B5-R5`. | `COGNITIVE v0.7`, `CONTRACTS v0.7`, `EXPERIMENTS v0.7` | Ramo afirmativo de `E-` em `ACH-01` exige `∃ I in A_set` (`A_set != vazio` intrínseco); definido `400 UNBOUNDED_HYPOTHESIS_DOMAIN_UNSUPPORTED_IN_V01`. |

---

## 3. Matriz de Disposição das Recomendações (`REC-01`–`REC-04`)

| ID | Status | Resumo |
|---|---|---|
| **REC-01** | **ADOTADA** | Convenção causal `6x` (vs. `MATH` `12x` / recomputação ~`7x`) e exclusão de `SiLU(x)*y` registradas em `NEURAL v0.7` §4.2 e `EXP-N7`. |
| **REC-02** | **ADIADA (v0.2)** | Campo derivado `distinct_independence_group_count` adiado para não ampliar a superfície contratual da v0.1 (`active_source_ids` já preserva todas as fontes e seus `independence_group_id`). |
| **REC-03** | **ADOTADA** | Limpeza segura de `used_attestation_nonces` pós-`expires_at_utc + 5 s` (preservando `idempotency_ledger`) e metadado `idempotent_replay = true` formalizados em `CONTRACTS v0.7` §2.2. |
| **REC-04** | **ADOTADA** | Inventário datado do Drive (**Snapshot S4**) restaurado em `GEMINI_REVIEW_THOTH_v0.7.md` §2. |

---

## 4. Pendências Mantidas

- Validação independente de `_WORKCOPY_MISSAO_01_REV7/` pelo ChatGPT.
- Decisão expressa do responsável sobre todas as 16 propostas `D-007` a `D-022` (especialmente **`D-019` licenciamento** e **`D-008 + D-020` corpus/LGPD**).
- Nenhuma implementação (`M1`, `M2-B`, `M2-A`), congelamento de `0.7.0-draft` ou download de dados (`M3`) iniciado.
