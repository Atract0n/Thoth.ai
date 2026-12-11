# CHANGELOG_MISSAO_01_REV5 — Rastreabilidade Integral (Auditoria Independente da REV4 → Revisão REV5)

**Projeto:** THOTH.ai  
**Data:** 07/12/2026  
**Finalidade:** registrar 1-para-1 todas as 13 correções aplicadas na nova cópia de trabalho `_WORKCOPY_MISSAO_01_REV5/` em resposta à **Auditoria Independente da REV4 (ChatGPT, v0.1, 07/12/2026)**, preservando integralmente `_WORKCOPY_MISSAO_01/`, `_WORKCOPY_MISSAO_01_REV2/`, `_WORKCOPY_MISSAO_01_REV3/`, `_WORKCOPY_MISSAO_01_REV4/` e todas as 13 pastas oficiais.

---

## 1. Mapa de Versões e Integridade Preservada `(FATO DA PASTA)`

- **Preservados 100% intactos:** os 3 documentos fundadores em `00_FOUNDATION/`, `01_RESEARCH/` (4 auditorias ChatGPT no Drive S3), `02_NEURAL_MODEL/`–`12_BACKUPS/` (11 pastas oficiais vazias no Drive S3), `_WORKCOPY_MISSAO_01/` (8 arquivos v0.1 reconfirmados), `_WORKCOPY_MISSAO_01_REV2/` (9 arquivos), `_WORKCOPY_MISSAO_01_REV3/` (9 arquivos) e `_WORKCOPY_MISSAO_01_REV4/` (9 arquivos).
- **Zero código executável, zero JSON Schemas executáveis, zero datasets e zero treinamento** nesta rodada documental.

| Arquivo REV4 (Preservado em `_WORKCOPY_MISSAO_01_REV4/`) | Arquivo REV5 (em `_WORKCOPY_MISSAO_01_REV5/`) |
|---|---|
| `GEMINI_REVIEW_THOTH_v0.4.md` | `GEMINI_REVIEW_THOTH_v0.5.md` |
| `THOTH_TECHNICAL_SPEC_v0.5.md` | `THOTH_TECHNICAL_SPEC_v0.6.md` |
| `THOTH_NEURAL_DESIGN_v0.4.md` | `THOTH_NEURAL_DESIGN_v0.5.md` |
| `THOTH_COGNITIVE_DESIGN_v0.4.md` | `THOTH_COGNITIVE_DESIGN_v0.5.md` |
| `THOTH_INTERFACE_CONTRACTS_v0.4.md` | `THOTH_INTERFACE_CONTRACTS_v0.5.md` |
| `THOTH_EXPERIMENT_PLAN_v0.4.md` | `THOTH_EXPERIMENT_PLAN_v0.5.md` |
| `THOTH_DECISION_REGISTER_v0.4.md` | `THOTH_DECISION_REGISTER_v0.5.md` |
| `THOTH_IMPLEMENTATION_ROADMAP_v0.4.md` | `THOTH_IMPLEMENTATION_ROADMAP_v0.5.md` |
| `CHANGELOG_MISSAO_01_REV4.md` | `CHANGELOG_MISSAO_01_REV5.md` |

---

## 2. Matriz 1-para-1 de Resolução (`B1-R4`–`B7-R4`, `S1-R4`–`S3-R4`, `M1-R4`–`M3-R4` e Snapshot S3)

| Código da Auditoria REV4 | Problema Identificado | Documentos Atualizados em REV5 | Correção Aplicada |
|---|---|---|---|
| **B1-R4** | `Scope` admitia intervalo pontual `[t,t]` incompatível com o particionador semiaberto. | `COGNITIVE v0.5`, `SPEC v0.6`, `CONTRACTS v0.5`, `EXPERIMENTS v0.5` | **Opção A:** proibidos intervalos de duração zero em `Scope` e `query_interval` (`valid_from < valid_to`, `start_utc < end_utc`; rejeição `THOTH-ERR-SCHEMA-400` / `INVALID_TEMPORAL_INTERVAL`, testada em `EXP-C1c`). `InstantQuery` fora de v0.1. |
| **B2-R4** | `EXP-C6c` usava `z` como controle negativo sem restringir `z` em `O_obs`. | `COGNITIVE v0.5`, `CONTRACTS v0.5`, `EXPERIMENTS v0.5` | Removido `z` solto do exemplo `x + y = 10`; formalizada regra sobre `H_cons = { h in H_admissible : f_obs(h) == O_obs }` completo (`len(Ans) == 1` identificável vs. `len(Ans) >= 2` não identificável); controle negativo usa `2*(x + y)` (constante `20` em todo `H_cons`) e modelo 2 com `z = 1` explicitamente em `O_obs`. |
| **B3-R4** | `UNDERCUTS` sobre `Justification` não tinha `U_just(j, S)` nem `effective_justification_status(j, S)`. | `COGNITIVE v0.5`, `SPEC v0.6`, `EXPERIMENTS v0.5`, `ROADMAP v0.5` | Formalizadas `U_just(j, S)`, `premises_satisfied(j, S)` (`AND` interno), `effective_justification_status(j, S)` (reativação parcial no tempo, múltiplos undercutters, invalidação de fonte) e combinação `OR` entre justificativas alternativas (`EXP-C4b`). |
| **B4-R4** | Faltava tabela normativa `Evidence.stance x Claim.polarity -> E+/E-` e filtro explícito de `Claim.quarantine_state` / `lifecycle_status`. | `COGNITIVE v0.5`, `SPEC v0.6`, `EXPERIMENTS v0.5` | Adicionada tabela normativa completa `stance x polarity` (rejeitando `CONTESTS+NEGATE` implícito em domínios multivalorados) e pré-filtro explícito exigindo `Claim.quarantine_state == NONE` e `Claim.lifecycle_status == ACTIVE` (`EXP-C1b`). |
| **B5-R4** | Referência incorreta à construção de `proposition_key` e ausência de regra temporal para `Source.status` e retrações. | `COGNITIVE v0.5`, `CONTRACTS v0.5`, `EXPERIMENTS v0.5` | Especificado `propkey-v1` na Seção 2.3 (`pk1:` + SHA-256 sobre JCS estruturado, sem colisão por delimitador); corrigida referência; declarado que `Source.status` e `RETRACTED_BY_SOURCE` são invalidações globais retroativas no v0.1 (sem fronteira temporal oculta fora de `B`). |
| **B6-R4** | `TEMPORALLY_SEGMENTED` só disparava quando `raw_fde_value` variava. | `COGNITIVE v0.5`, `SPEC v0.6`, `CONTRACTS v0.5`, `EXPERIMENTS v0.5` | Definido `MaterialTuple(S_i)` cobrindo todos os campos materiais (`raw_fde_value`, `decision_status`, `quarantine_state`, `slot_consistency_status`, `open_conflict_ids`, `feasible_region_exact`); qualquer variação aciona `TEMPORALLY_SEGMENTED` (`EXP-C1c`). |
| **B7-R4** | Faltavam casos-limite, universo `U_pred`, extremos abertos/fechados e aritmética exata em `Feasible(S)`. | `COGNITIVE v0.5`, `CONTRACTS v0.5`, `EXPERIMENTS v0.5` | Especificada aritmética racional exata (`fractions.Fraction`), universo `U_pred`, 4-tupla `(low, low_closed, high, high_closed)`, identidades `Intersecao(vazio) = U_pred` e `Uniao(vazio) = vazio`, e enumeração exaustiva de 6 estados de `slot_consistency_status` (`EXP-C1b`). |
| **S1-R4** | RFC 8785 descrito incorretamente como `sort_keys=True` + NFC interno. | `COGNITIVE v0.5`, `CONTRACTS v0.5`, `EXPERIMENTS v0.5`, `ROADMAP v0.5` | Separada pré-normalização `thoth-norm-v1` (Unicode NFC) de biblioteca **RFC 8785 (JCS)** conforme (UTF-16 + ECMAScript; proibido `json.dumps(sort_keys=True)` isolado), condicionada à aprovação nos vetores oficiais RFC 8785 Apêndice B em `M1` (`EXP-C8a`). |
| **S2-R4** | Faltavam limite máximo obrigatório `0 < exp - iat <= 60s` e esquema explícito de `payload_sha256` em `used_attestation_nonces`. | `CONTRACTS v0.5`, `EXPERIMENTS v0.5`, `DECISIONS v0.5` | Exigido `0 < (expires_at_utc - issued_at_utc) <= 60s`; definido esquema acoplado `idempotency_ledger` + `used_attestation_nonces` armazenando `payload_sha256` e `receipt_json` na mesma transação `BEGIN IMMEDIATE` (`EXP-I1`). |
| **S3-R4** | `observed_head` não era obrigatório nem assinado na attestation; `human.owner` era apenas rótulo. | `CONTRACTS v0.5`, `SPEC v0.6`, `EXPERIMENTS v0.5`, `ROADMAP v0.5` | Tornados obrigatórios e assinados `observed_head_event_seq` e `observed_head_event_sha256` (falhando com `409 STALE_OBSERVED_HEAD` se o head divergir); definido mecanismo **Ed25519 offline** (`owner_rollback_authorization` validada contra `owner_public_keys.json` somente leitura) para rollback (`EXP-I1`, `EXP-C8a`). |
| **M1-R4** | `D-020` exigida no gate de `M3` apenas no Roadmap. | `SPEC v0.6`, `NEURAL v0.5`, `EXPERIMENTS v0.5`, `DECISIONS v0.5`, `ROADMAP v0.5` | Uniformizado o gate **`D-008 + D-019 + D-020`** em 100% dos documentos. |
| **M2-R4** | Numerador final `FLOPs_step` ambíguo em `MFU_approx`. | `NEURAL v0.5`, `EXPERIMENTS v0.5`, `DECISIONS v0.5` | Fixada fórmula única `FLOPs_step_total = 6 * N_total * B_eff * T + 6 * L * H * d_head * T^2 * B_eff` (LM head contado 1 vez, gather de entrada = 0 FLOPs matmul, exclusões declaradas); `6 * N_non_emb` mantido apenas como campo auxiliar separado. |
| **M3-R4** | Limite de RAM em `EXP-N7` não incorporava `ram_available_start_gb`. | `NEURAL v0.5`, `EXPERIMENTS v0.5`, `DECISIONS v0.5`, `ROADMAP v0.5` | Adotado teto conservador com `reserve_gb = max(1.5, 0.15 * ram_total_gb)`: exigir `ram_delta_peak_gb <= ram_available_start_gb - reserve_gb` e `ram_used_peak_gb <= min(0.80 * ram_total_gb, ram_total_gb - reserve_gb)` + `0 OOM`. |

---

## 3. Pendências Mantidas

- Nova auditoria independente sobre `_WORKCOPY_MISSAO_01_REV5/`.
- Decisão expressa do responsável sobre todos os 16 itens `D-007` a `D-022` (especialmente **`D-019` licenciamento** e **`D-008 + D-020` corpus/LGPD**).
- Nenhuma implementação (`M1`, `M2-B`, `M2-A`), congelamento de contratos ou download de dados (`M3`) iniciado.
