# THOTH_COGNITIVE_DESIGN_v0.7 — Especificação Formal Fechada do Núcleo Cognitivo e Memória (REV7.1: Correções Cirúrgicas N1 a N4)

**Projeto:** THOTH.ai  
**Componente:** Pilar B — `THOTH COGNITIVE` + Camada `MEMORY`  
**Versão:** 0.7 — revisão cirúrgica **REV7.1** *(evolui `_WORKCOPY_MISSAO_01_REV7/` preservando-o imutável; contratos permanecem **`0.7.0-draft`** não congelados; zero código implementado)*  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV7.1/THOTH_COGNITIVE_DESIGN_v0.7.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/` até `_WORKCOPY_MISSAO_01_REV7/` (REV1–REV7 imutáveis) e todas as 13 pastas oficiais `(FATO DA PASTA)`

> **Esclarecimento científico:** composição modular de engenharia sobre formalismos clássicos estabelecidos (Belnap–Dunn FDE, álgebra exata de intervalos racionais 1D, grafos positivos de justificativas e log append-only com DAG de linhagem). Não constitui nova lógica matemática nem alega inteligência geral `(PROPOSTA)`.

---

## 1. Registro de Alterações Cirúrgicas REV7.1 (`REV7` → `REV7.1`, preservando soluções validadas)

| Achado REV7.1 | Ajuste Cirúrgico Aplicado neste Documento |
|---|---|
| **REV7.1-N1 (Estados de consistência por domínio)** | Formalizada na Seção 4.2 a tabela normativa completa de `slot_consistency_status` para **todos os quatro domínios** (`BOOLEAN`, `FREE_TEXT`, `EXCLUSIVE_ENUM`, `NUMERIC_INTERVAL`), cobrindo explicitamente esgotamento do domínio finito `D_pred` por negações em `EXCLUSIVE_ENUM` (`DOMAIN_EXHAUSTED_BY_NEGATIONS` -> `Conflict(EXCLUSIVE_DOMAIN_EXHAUSTED)`), reutilizando o conjunto fechado de 9 estados sem introduzir estados redundantes e preservando integralmente a semântica FDE e a função total de `decision_status` (§4.4). |
| **REV7.1-N2 (Proveniência dos `UNDERCUTS`)** | Adicionados em `PropositionSlice` / `ProvenanceTuple` (§2.2 e §4.3) os campos dedicados **`active_undercutter_ids[]`** e **`undercutter_records[]`** (com `undercutter_id`, `undercutter_status`, `target_evidence_id`, `target_justification_id`, `source_id`, `scope`, `quarantine_state`), preservando a separação estrita entre evidências diretas (`active_evidence_ids`/`evidence_state`) e ataques à admissibilidade (`UNDERCUTS`), sem permitir aninhamento e garantindo não-coalescência quando a proveniência do undercutter muda entre fatias. |
| **REV7.1-N3 (Alinhamento da política de escrita)** | Alinhadas as pré-condições de escrita (§3.2 e §4.1) com `P-MEM-01` (`CONTRACTS v0.7` §3.1), exigindo explicitamente `intrinsic_status == ASSERTED_ACTIVE` tanto em `APPEND_EVIDENCE` quanto em `APPEND_UNDERCUT` e separando validação de escrita de projeção temporal de consulta. |
| **REV7.1-N4 (Determinismo matemático dos testemunhos FDE sem `epsilon`)** | Eliminada integralmente a menção a `epsilon` arbitrário na varredura 1D (§4.2): formalizada a decomposição exata da reta em pontos `{c_j}` e células abertas entre coordenadas consecutivas `(c_j, c_{j+1})` (mais `(-inf, c_0)` e `(c_{k-1}, +inf)`), demonstrado o algoritmo canônico com *min-heaps* de remoção *lazy* (`H_L`, `H_R`) que seleciona o par lexicograficamente mínimo global em **`O(n log n)`** (incluindo decisão, seleção e materialização), e formalizado o algoritmo guloso canônico sem `epsilon` para cobertura mínima `K ⊆ N_union` em **`O(m log m)`** (com desempate por `claim_id`). |

---

## 2. Esquema Canônico Unificado (`Scope`, `Proposition`, `propkey-v1`, `PropositionSlice` e Entidades)

### 2.1 Tipo Único `Scope` — Intervalos Semiabertos Estritamente Positivos (`B1-R4`)
```json
{
  "domain": "planta_piloto",
  "qualifiers": {},
  "valid_from": "2026-12-07T18:00:00.000Z",
  "valid_to": "2026-12-07T20:00:00.000Z"
}
```
- **Invariante temporal obrigatório:** todo `Scope` (em `Claim.scope`, `Evidence.scope`, `Justification.scope`, `ClaimCandidate.scope`) e todo `query_interval` representa um intervalo semiaberto não vazio `[start, end)` com **`valid_from < valid_to`** (quando `valid_to != null`; `valid_to == null` representa `+infinito`), duração mínima `>= 1 ms` e timestamps RFC 3339 UTC estritos (rejeitando timestamps *naive* sem timezone `Z` ou offset explícito).
- Qualquer entrada com `valid_from >= valid_to` (inclusive intervalo pontual `[t, t]`) ou `query_interval.start_utc >= query_interval.end_utc` é rejeitada com `THOTH-ERR-SCHEMA-400` (`INVALID_TEMPORAL_INTERVAL`). `InstantQuery` fica fora de v0.1.

### 2.2 Entidades Persistentes e Projeções Temporais (`ACH-02`, `REV7.1-N1`, `REV7.1-N2`)

```mermaid
erDiagram
    PROPOSITION ||--o{ CLAIM : "agrupa_slot_ou_proposicao"
    PROPOSITION ||--o{ PROPOSITION_SLICE : "projeta_por_fatia_S"
    PROPOSITION ||--o{ CONFLICT : "registra_overlap_interval"
    SOURCE ||--o{ CLAIM : "origina"
    SOURCE ||--o{ EVIDENCE : "fundamenta_ou_undercut"
    CLAIM ||--o{ EVIDENCE : "SUPPORTS_ou_CONTESTS"
    EVIDENCE ||--o{ EVIDENCE : "UNDERCUTS_1_nivel_claim_id_null"
    JUSTIFICATION ||--o{ EVIDENCE : "UNDERCUTS_U_just_claim_id_null"
    CLAIM ||--o{ JUSTIFICATION : "conclui"
    INFERENCE ||--|| JUSTIFICATION : "produz"
```

1. **`Proposition` (identidade atemporal — SEM `raw_fde_value` global):** `proposition_key` (PK gerada por `propkey-v1`, Seção 2.3), `subject_id`, `predicate_id`, `value_domain_type` (`BOOLEAN`, `EXCLUSIVE_ENUM`, `NUMERIC_INTERVAL`, `FREE_TEXT`), `timeless_scope` (`{domain, qualifiers}`).
2. **`PropositionSlice` (projeção temporal por fatia elementar `S = [seg_start, seg_end)` com `seg_start < seg_end`):**
   - Chave: `(proposition_key, target_query_spec_hash, seg_start, seg_end, head_event_seq)`.
   - Campos de decisão (`DecisionMaterialTuple`): `raw_fde_value in {T, F, B, N}`, `decision_status`, `quarantine_state in {NONE, UNVERIFIED_PROPOSAL}`, `slot_consistency_status` *(conjunto fechado por domínio conforme §4.2)*, `open_conflict_ids[]` (ordenado), `feasible_region_exact` *(lista canônica de intervalos racionais exatos em `NUMERIC_INTERVAL`; `null` nos demais domínios)*.
   - Campos de proveniência (`ProvenanceTuple` — `ACH-04`, `REV7.1-N2`):
     - **Evidências diretas e derivações:** `active_claim_ids[]` (ordenado), `active_evidence_ids[]` (ordenado — **exclusivamente evidências diretas `SUPPORTS`/`CONTESTS`** efetivamente ativas em `S`), `active_justification_ids[]` (ordenado), `active_source_ids[]` (ordenado — fontes das evidências diretas e justificativas ativas), **`evidence_state`** *(mapa canônico ordenado `{evidence_id: effective_status}` para todas as evidências diretas `SUPPORTS`/`CONTESTS` da proposição cujo escopo intersecta `query_interval`, restrito ao enum `{EFFECTIVE_ACTIVE, EFFECTIVE_UNDERCUT, RETRACTED, SOURCE_INVALIDATED, NOT_IN_SCOPE}`)* e **`fde_witnesses`** (`{positive_witness_claim_ids[], negative_witness_claim_ids[]}` ordenados, determinísticos).
     - **Proveniência dedicada dos `UNDERCUTS` (`REV7.1-N2` — separada das evidências diretas):**
       - **`active_undercutter_ids[]`**: lista ordenada dos `evidence_id` de undercutters que satisfazem `eligible_undercutter(u, S, target) == TRUE` na fatia `S`.
       - **`undercutter_records[]`**: lista ordenada por `undercutter_id` contendo, para cada `Evidence(stance = UNDERCUTS)` que aponta para uma evidência direta ou justificativa do subgrafo da consulta e cujo escopo intersecta `query_interval`, o registro canônico:
         `{undercutter_id, undercutter_status, target_evidence_id, target_justification_id, source_id, scope, quarantine_state}`.
       - Enum fechado de **`undercutter_status`** na fatia `S` (ordem estrita de precedência):
         1. `NOT_IN_SCOPE` se `not covers(u.scope, S)`;
         2. `QUARANTINED_INELEGIBLE` se `u.quarantine_state != NONE` ou `Source[u.source_id].reliability_tier == TIER_0_PROPOSAL_QUARANTINE`;
         3. `RETRACTED` se `u.intrinsic_status == RETRACTED_BY_SOURCE`;
         4. `SOURCE_INVALIDATED` se `Source[u.source_id].status != ACTIVE`;
         5. `EFFECTIVE_ACTIVE_UNDERCUT` se satisfaz integralmente `eligible_undercutter(u, S, target) == TRUE`.
       - Exatamente um entre `target_evidence_id` e `target_justification_id` é não nulo; nunca aponta para outro undercutter (`allow_nested_undercuts_v01 = false`).
   - Campo reservado: `preferred_hypothesis = null` (v0.1).
3. **`Source`:** `source_id`, `source_type`, `name`, `author_or_org`, `uri_or_location`, `acquired_at_utc`, `license_spdx`, `content_sha256`, `independence_group_id`, `reliability_tier` (`TIER_1_VERIFIED_PRIMARY`, `TIER_2_CORROBORATED`, `TIER_3_UNVERIFIED_EXTERNAL`, `TIER_0_PROPOSAL_QUARANTINE`), `status` (`ACTIVE`, `COMPROMISED`, `REVOKED`).
4. **`Claim`:** `claim_id`, `proposition_key`, `polarity` (`AFFIRM`, `NEGATE`), `object_value`, `normalized_value_json`, **`scope` (`Scope`)**, `origin_source_id`, `origin_type`, **`quarantine_state`** (`NONE`, `UNVERIFIED_PROPOSAL`), **`lifecycle_status`** (`ACTIVE`, `SUPERSEDED`, `RETRACTED`), `event_seq_created`, `event_seq_updated`.
5. **`Evidence` (`ACH-02`):** `evidence_id`, `source_id`, `stance` (`SUPPORTS`, `CONTESTS`, `UNDERCUTS`), **`claim_id`** *(obrigatório FK `Claim` quando `stance in {SUPPORTS, CONTESTS}`; **obrigatoriamente `null` quando `stance == UNDERCUTS`**)*, **`target_evidence_id`** *(nullable; exatamente um entre `target_evidence_id` e `target_justification_id` não nulo quando `stance == UNDERCUTS`; ambos `null` em `SUPPORTS`/`CONTESTS`)*, **`target_justification_id`** *(nullable)*, `evidence_kind`, `strength_class`, **`scope` (`Scope`)**, `method`, `excerpt_or_payload_hash`, `rationale`, **`quarantine_state`** (`NONE`, `UNVERIFIED_PROPOSAL`), **`intrinsic_status`** (`ASSERTED_ACTIVE`, `RETRACTED_BY_SOURCE`), `created_at_utc`. *(Sem `effective_status` escalar.)*
6. **`Inference`:** `inference_id`, `rule_id`, `rule_version`, `input_premises[]`, `derived_scope` (`Scope`), `output_claim_id`, `executed_at_utc`, `request_id`, `status`.
7. **`Justification`:** `justification_id`, `target_claim_id`, `target_proposition_key`, `inference_id`, `in_premises[]` (pares `{proposition_key, target_query_spec, required_polarity}` — somente positivos e `len(in_premises) >= 1` no v0.1), **`scope` (`Scope`)**, `evidence_ids[]`, `rule_id`, `rule_version`, **`intrinsic_status`** (`ASSERTED_ACTIVE`, `RETRACTED_BY_RULE_REVOCATION`).
8. **`Conflict` (`REV7.1-N1`):** `conflict_id`, `proposition_key`, `conflicting_claim_ids[]`, `conflict_type` (`DIRECT_POLARITY`, `EXCLUSIVE_VALUE_MISMATCH`, `EXCLUSIVE_DOMAIN_EXHAUSTED`, `DISJOINT_NUMERIC_INTERVAL`, `INTERVAL_NEGATION_CONTRADICTION`), `overlap_interval` (`{start_utc, end_utc}` com `start_utc < end_utc`), `status` (`OPEN`, `RESOLVED_BY_INVALIDATION`), `opened_at_event_seq`, `resolved_at_event_seq`, `resolution_revision_event_id`.
9. **`RevisionEvent`:** definido na Seção 6 (`event_log` com gênese `0`, `parent_event_seq` FK e `prev_global_event_sha256`).

### 2.3 Algoritmo Canônico Versionado `propkey-v1`, Anti-Colisão de `qualifiers` (`ACH-08`) e Semântica Temporal de Status
1. **Pré-normalização de entrada (`thoth-norm-v1` — separada do RFC 8785):**
   - Aplicar Unicode `NFC` e `strip` em todas as strings; converter `domain`, `predicate_id` e chaves de `qualifiers` para minúsculas (`casefold`); preservar maiúsculas/minúsculas em `subject_id`; em `FREE_TEXT`, aplicar `casefold` e colapsar espaços consecutivos em um único espaço ASCII.
   - **Rejeição obrigatória de colisão de chaves em `qualifiers` (`ACH-08`):** se duas ou mais chaves distintas do dicionário `qualifiers` original produzirem a mesma chave após `strip + NFC + casefold`, **rejeitar com `THOTH-ERR-SCHEMA-400` (`QUALIFIER_KEY_COLLISION_AFTER_NORM`)**, vedada sobrescrita silenciosa.
2. **Objeto estruturado `K`:**
   - `BOOLEAN`, `EXCLUSIVE_ENUM`, `NUMERIC_INTERVAL`: `K = {"v": 1, "domain_type": dt, "subject_id": s, "predicate_id": p, "domain": d, "qualifiers": q_norm}`.
   - `FREE_TEXT`: `K = {"v": 1, "domain_type": "FREE_TEXT", "subject_id": s, "predicate_id": p, "canonical_text": txt_norm, "domain": d, "qualifiers": q_norm}`.
3. **Chave final:** `proposition_key = "pk1:" + hex(sha256(RFC8785_JCS_UTF8(K)))`.
4. **Semântica temporal de `Source.status` e `RETRACTED_BY_SOURCE` em v0.1 (`B5-R4`):** invalidações globais retroativas em todo o eixo temporal; invalidação restrita a `[a, b)` é modelada exclusivamente por `Evidence(stance = UNDERCUTS)` com `Scope(valid_from = a, valid_to = b)`.

---

## 3. Particionamento Temporal, `UNDERCUTS` Simplificado (`ACH-02`, `REV7.1-N2`, `REV7.1-N3`) e Projeções `U_ev` / `U_just`

### 3.1 Particionamento Elementar Garantido Não Vazio
Dada `query_interval = [q_start, q_end)` com `q_start < q_end`:
1. Coleta-se o conjunto finito `B` composto por `{q_start, q_end}` unido a todos os extremos `valid_from` e `valid_to` (quando `!= null`) situados estritamente em `(q_start, q_end)` de todas as `Claim.scope`, todas as `Evidence.scope` (`SUPPORTS`, `CONTESTS`, `UNDERCUTS`) e todas as `Justification.scope` associadas ao subgrafo de `proposition_key`.
2. Ordena-se `B` sem duplicatas: `t_0 < t_1 < ... < t_m` (`m >= 1`). Cada fatia elementar é `S_i = [t_{i-1}, t_i)` com `t_{i-1} < t_i`.
3. `covers(scope, S_i)` é `TRUE` sse `scope.valid_from <= t_{i-1}` e (`scope.valid_to == null` ou `t_i <= scope.valid_to`).

### 3.2 Separação Estrita: Escrita (`APPEND_UNDERCUT`) vs. Projeção de Consulta (`eligible_undercutter`) (`ACH-02`, `REV7.1-N3`)
Todo `Evidence` com `stance == UNDERCUTS` é uma meta-evidência autônoma com `claim_id = null`, identidade própria (`evidence_id`), proveniência própria (`source_id`, `method`, `excerpt_or_payload_hash`, `rationale`, `created_at_utc`), escopo próprio (`scope`) e quarentena própria (`quarantine_state`):

1. **Validação em Tempo de Escrita (`APPEND_UNDERCUT` sob `P-MEM-01` — §3.1 de `CONTRACTS v0.7`):**
   - Autenticação e autorização: `decision_attestation` válida com `target_layer == "SEMANTIC"` e `semantic_write_permitted == true` (antes do ledger).
   - Schema e validade temporal: `u.stance == UNDERCUTS`, **`u.claim_id == null`**, `u.scope.valid_from < u.scope.valid_to` (RFC 3339 UTC estrito), `qualifiers` sem colisão pós-NFC/casefold.
   - Quarentena e status intrínseco: **`u.quarantine_state == NONE`**, **`u.intrinsic_status == ASSERTED_ACTIVE`**, `Source[u.source_id].status == ACTIVE` e `Source[u.source_id].reliability_tier != TIER_0_PROPOSAL_QUARANTINE` (com `license_spdx` e `content_sha256`).
   - Integridade referencial: exatamente um entre `u.target_evidence_id` e `u.target_justification_id` não nulo, alvo existente no `ActivePath`, não-self e alvo não sendo `UNDERCUTS` (proibido aninhamento -> `400 NESTED_UNDERCUT_UNSUPPORTED_IN_V01`), domínio/qualifiers idênticos ao alvo e **sobreposição temporal não vazia com o escopo do alvo** (`400 UNDERCUT_OUT_OF_TARGET_SCOPE` se disjunto). Propostas neurais ou adaptadas não verificadas são bloqueadas com `403`.
2. **Predicado de Projeção Temporal em Tempo de Consulta (`eligible_undercutter(u, S, target)`):**
   `TRUE` sse **TODAS** as condições forem satisfeitas (fail-closed): `(a)` `u.stance == UNDERCUTS` e `u.claim_id == null`; `(b)` `u.quarantine_state == NONE`; `(c)` `u.intrinsic_status == ASSERTED_ACTIVE`; `(d)` `Source[u.source_id].status == ACTIVE` e `Source[u.source_id].reliability_tier != TIER_0_PROPOSAL_QUARANTINE`; `(e)` `covers(u.scope, S)`; `(f)` `u.scope.domain == target.scope.domain` e `u.scope.qualifiers == target.scope.qualifiers`; `(g)` identificador de alvo corresponde exatamente ao `Evidence` (`target.stance != UNDERCUTS`) ou `Justification` avaliado. Undercutters inelegíveis não entram em `U_ev`/`U_just` e têm zero efeito sobre o alvo, sendo reportados em `undercutter_records[]` com seu respectivo `undercutter_status` não ativo.

### 3.3 Projeção de Evidência Direta `effective_status(e, S)` (`U_ev`)
Para `Evidence e` (`e.stance in {SUPPORTS, CONTESTS}`) e fatia `S`:
- Se `not covers(e.scope, S)` -> `NOT_IN_SCOPE`.
- Senão, se `e.intrinsic_status == RETRACTED_BY_SOURCE` -> `RETRACTED`.
- Senão, se `Source[e.source_id].status != ACTIVE` -> `SOURCE_INVALIDATED`.
- Senão, calcula-se `U_ev(e, S) = { u : eligible_undercutter(u, S, e) == TRUE and u.target_evidence_id == e.evidence_id }`.
- Se `U_ev(e, S)` não é vazio -> `EFFECTIVE_UNDERCUT`; senão -> **`EFFECTIVE_ACTIVE`**.

### 3.4 Projeção Formal de Justificativa `effective_justification_status(j, S)` (`U_just` + AND/OR — `B3-R4`, `B6-R5`)
Para `Justification j` e fatia `S`:
1. `U_just(j, S) = { u : eligible_undercutter(u, S, j) == TRUE and u.target_justification_id == j.justification_id }`.
2. **`premises_satisfied(j, S)` (`AND` interno):** `TRUE` sse `len(j.in_premises) >= 1` **E** para todas as premissas `(prop_i, target_i, pol_i)` em `j.in_premises`: a fatia `PropositionSlice(prop_i, target_i, S)` está fundamentada (folha base ou justificativa válida em iteração anterior do ponto fixo), possui `quarantine_state == NONE`, `open_conflict_ids == []` e `raw_fde_value == (T se pol_i == AFFIRM; F se pol_i == NEGATE)`.
3. **`effective_justification_status(j, S)`:** `NOT_IN_SCOPE` se `not covers(j.scope, S)`; senão `RETRACTED` se `j.intrinsic_status != ASSERTED_ACTIVE`; senão `EFFECTIVE_UNDERCUT` se `U_just(j, S) != vazio`; senão `PREMISES_UNSATISFIED` se `not premises_satisfied(j, S)`; senão **`EFFECTIVE_VALID`**.
4. **Combinação `OR` entre justificativas alternativas (`B6-R5`):** `Claim` derivada `c` (`c.quarantine_state == NONE`, `c.lifecycle_status == ACTIVE`, `covers(c.scope, S)`) recebe suporte derivado em `S` sse existir ao menos uma `Justification j` concluindo `c` com `effective_justification_status(j, S) == EFFECTIVE_VALID` (ponto fixo mínimo positivo `O(V + E)`). `OR` é disjunção lógica entre provas alternativas; não exige independência de raízes nem soma força probatória (`independence_group_id` permanece aplicável às regras de correlação/Sybil).

---

## 4. Ponte `stance x polarity`, Estados por Domínio (`REV7.1-N1`), FDE Numérico sem `epsilon` (`REV7.1-N4`) e `DecisionStatus` Total

### 4.1 Pré-Filtro de Elegibilidade e Tabela `Evidence.stance x Claim.polarity` (`B4-R4`, `REV7.1-N3`)
Nenhuma afirmação ou evidência contribui para `E+` ou `E-` na fatia `S` sem satisfazer todas as condições:
- **`Claim c`:** `c.quarantine_state == NONE` **E** `c.lifecycle_status == ACTIVE` **E** `covers(c.scope, S)`.
- **`Evidence e` direta:** `e.stance in {SUPPORTS, CONTESTS}` **E** `e.claim_id != null` **E** `e.quarantine_state == NONE` **E** `e.intrinsic_status == ASSERTED_ACTIVE` **E** `effective_status(e, S) == EFFECTIVE_ACTIVE` **E** `Source[e.source_id].status == ACTIVE` **E** `Source[e.source_id].reliability_tier != TIER_0_PROPOSAL_QUARANTINE`.
- **`Justification j` derivada:** `effective_justification_status(j, S) == EFFECTIVE_VALID` (atua como `SUPPORTS` para sua `Claim` alvo `c` elegível).

| `Evidence.stance` | `Claim.polarity` | Domínios `BOOLEAN` e `FREE_TEXT` | Domínios `EXCLUSIVE_ENUM` e `NUMERIC_INTERVAL` |
|---|---|---|---|
| `SUPPORTS` | `AFFIRM` | Asserção efetiva **`AFFIRM(v)`** (`E+`) | Asserção efetiva **`AFFIRM(v)`** (entra na Seção 4.2) |
| `SUPPORTS` | `NEGATE` | Asserção efetiva **`NEGATE(v)`** (`E-`) | Asserção efetiva **`NEGATE(v)`** (entra na Seção 4.2) |
| `CONTESTS` | `AFFIRM` | Asserção efetiva **`NEGATE(v)`** (`E-`) | Asserção efetiva **`NEGATE(v)`** (entra na Seção 4.2) |
| `CONTESTS` | `NEGATE` | Asserção efetiva **`AFFIRM(v)`** (`E+` — bivalente) | **Proibido gerar `AFFIRM(v)` implícito** (`THOTH-ERR-SCHEMA-400`) |
| `UNDERCUTS` | *(não aplicável; `claim_id = null`)* | **Nunca entra em `E+`/`E-`** (atua só via `U_ev`/`U_just`) | **Nunca entra em `E+`/`E-`** (atua só via `U_ev`/`U_just`) |

### 4.2 Estados de Consistência por Domínio (`REV7.1-N1`) e FDE Numérico sem `epsilon` (`ACH-01`, `REV7.1-N4`)

#### 4.2.1 Conjunto Fechado de `slot_consistency_status` nos 4 Domínios (`REV7.1-N1`)
O conjunto global fechado de `slot_consistency_status` possui **9 estados** (5 não conflitantes: `UNASSIGNED`, `REFUTED_ONLY`, `NEGATIONS_ONLY`, `CONSISTENT_UNIQUE`, `CONSISTENT_FEASIBLE_REGION`; e 4 conflitantes: `CONFLICTING_VALUES`, `DOMAIN_EXHAUSTED_BY_NEGATIONS`, `CONFLICTING_AFFIRM_INTERVALS`, `CONFLICTING_INTERVAL_NEGATION`), particionando exaustivamente cada domínio sem estados redundantes:

| Domínio (`value_domain_type`) | Mapeamento FDE (`E+` / `E-`) | Estados Aplicáveis de `slot_consistency_status` (Exaustivos e Mutuamente Exclusivos) | Tratamento de Esgotamento por Negações |
|---|---|---|---|
| **`BOOLEAN`** (`Q_target: pred(subj) == true`; `object_value == true` canônico; `NEGATE(false)` rejeitado `400`) | `AFFIRM(true)` -> `E+`; `NEGATE(true)` -> `E-`. | (1) `E+ == vazio` e `E- == vazio` -> **`UNASSIGNED`**; (2) `E+ != vazio` e `E- == vazio` -> **`CONSISTENT_UNIQUE`**; (3) `E+ == vazio` e `E- != vazio` -> **`REFUTED_ONLY`**; (4) `E+ != vazio` e `E- != vazio` -> **`CONFLICTING_VALUES`** (`Conflict(DIRECT_POLARITY)`). | No domínio bivalente `{true, false}` com `object_value` canonicalizado para `true`, `NEGATE(true)` seleciona `false` (não esgota o domínio); o único esgotamento de atribuição consistente ocorre quando `AFFIRM(true)` e `NEGATE(true)` coexistem (`CONFLICTING_VALUES`, `raw_fde_value == B`). |
| **`FREE_TEXT`** (`Q_target: text_equals(txt_norm)`, proposição textual única em domínio aberto infinito de strings) | `AFFIRM(txt_norm)` -> `E+`; `NEGATE(txt_norm)` -> `E-`. | (1) `E+ == vazio` e `E- == vazio` -> **`UNASSIGNED`**; (2) `E+ != vazio` e `E- == vazio` -> **`CONSISTENT_UNIQUE`**; (3) `E+ == vazio` e `E- != vazio` -> **`REFUTED_ONLY`**; (4) `E+ != vazio` e `E- != vazio` -> **`CONFLICTING_VALUES`** (`Conflict(DIRECT_POLARITY)`). | Não aplicável em v0.1: `FREE_TEXT` não declara domínio finito fechado `D_pred`; o único conflito é `DIRECT_POLARITY` (`CONFLICTING_VALUES`). |
| **`EXCLUSIVE_ENUM`** (domínio finito não vazio `D_pred` declarado; `A_enum = {v : AFFIRM(v)}`, `N_enum = {v : NEGATE(v)}`) | Para `Q_target: slot == v_target`: `AFFIRM(v_target)` -> `E+`; `NEGATE(v_target)` ou `AFFIRM(v_other)` (`v_other != v_target`) -> `E-`; `NEGATE(v_other)` -> nem `E+` nem `E-`. | (1) `A_enum == vazio` e `N_enum == vazio` -> **`UNASSIGNED`**; (2) `A_enum == vazio` e `vazio != N_enum` e `N_enum != D_pred` -> **`REFUTED_ONLY`**; (3) `A_enum == vazio` e **`N_enum == D_pred`** -> **`DOMAIN_EXHAUSTED_BY_NEGATIONS`** (`Conflict(EXCLUSIVE_DOMAIN_EXHAUSTED)`); (4) `len(A_enum) == 1` e `A_enum ∩ N_enum == vazio` -> **`CONSISTENT_UNIQUE`**; (5) `len(A_enum) >= 2` (`Conflict(EXCLUSIVE_VALUE_MISMATCH)`) **OU** `(len(A_enum) == 1 e A_enum ⊆ N_enum)` (`Conflict(DIRECT_POLARITY)`) -> **`CONFLICTING_VALUES`**. | Quando todos os valores do domínio finito `D_pred` recebem `NEGATE(v)` (`N_enum == D_pred`, `A_enum == vazio`), nenhum valor resta factível -> **`DOMAIN_EXHAUSTED_BY_NEGATIONS`** (`Conflict(EXCLUSIVE_DOMAIN_EXHAUSTED)`), que dispara Precedência 1 na tabela §4.4 (`ABSTAINED_UNRESOLVED_CONFLICT`). |
| **`NUMERIC_INTERVAL`** (`Q_target: value_in(K)`, `K ⊆ U_pred` não vazio; `A_set`, `N_set`, `Aff_Inter(S)`, `N_union(S)`, `Feasible(S)`) | Testemunhas consistentes 1D (§4.2.2 abaixo): `E+` via até 2 intervalos em `A_set`; `E-` via 1 intervalo em `A_set` disjunto de `K` ou `K ⊆ N_union(S)`. | (1) `A_set == vazio` e `N_set == vazio` -> **`UNASSIGNED`** (`Feasible(S) = U_pred`); (2) `A_set == vazio`, `N_set != vazio`, `Feasible(S) != vazio` -> **`NEGATIONS_ONLY`**; (3) `A_set == vazio`, `N_set != vazio`, `Feasible(S) == vazio` -> **`DOMAIN_EXHAUSTED_BY_NEGATIONS`** (`Conflict(INTERVAL_NEGATION_CONTRADICTION)`); (4) `A_set != vazio`, `Aff_Inter(S) == vazio` -> **`CONFLICTING_AFFIRM_INTERVALS`** (`Conflict(DISJOINT_NUMERIC_INTERVAL)`); (5) `A_set != vazio`, `Aff_Inter(S) != vazio`, `Feasible(S) == vazio` -> **`CONFLICTING_INTERVAL_NEGATION`** (`Conflict(INTERVAL_NEGATION_CONTRADICTION)`); (6) `A_set != vazio`, `Feasible(S) != vazio` -> **`CONSISTENT_FEASIBLE_REGION`**. | Quando `N_union(S) == U_pred` (`A_set == vazio`, `Feasible(S) == vazio`), dispara **`DOMAIN_EXHAUSTED_BY_NEGATIONS`** (`Conflict(INTERVAL_NEGATION_CONTRADICTION)`) e Precedência 1 na tabela §4.4 (`ABSTAINED_UNRESOLVED_CONFLICT`). |

#### 4.2.2 Álgebra Exata `NUMERIC_INTERVAL`, Decomposição Celular sem `epsilon` e Seleção Canônica em `O(n log n + m log m)` (`ACH-01`, `REV7.1-N4`)
1. **Aritmética exata e serialização wire/hash (`B3-R5`, `ACH-11`):** cálculo interno exclusivamente em `fractions.Fraction`. Serialização canônica: string ASCII reduzida `numerator/denominator` com `denominator > 0`, `gcd(abs(numerator), denominator) == 1`, sem zeros à esquerda, sem `+`, zero exclusivo `"0/1"`, infinitos `"-inf"`/`"+inf"`. A função interna `serialize_fraction(Fraction(2, 4))` produz `"1/2"`; na entrada wire/hash canônica, `"2/4"`, `"-0/1"`, `"01/2"`, denominador `0`, floats ou decimais são rejeitados com `400 NON_CANONICAL_RATIONAL`. Cada predicado declara universo físico `U_pred` (fora de `U_pred` -> `400 OUT_OF_PHYSICAL_DOMAIN`). Intervalo elementar é `(low, low_closed, high, high_closed)` com infinitos sempre abertos; não vazio sse `low < high` ou (`low == high` e `low_closed` e `high_closed` — **intervalo degenerado pontual `[c, c]` permitido** quando ambos fechados).
2. **Semântica FDE numérica baseada em testemunhas consistentes (`ACH-01` — preservada integralmente):** sejam `A_set` os `n` intervalos efetivos `AFFIRM(I_i)` indexados por `claim_id` distintos e `N_set` os `m` intervalos efetivos `NEGATE(J_r)` indexados por `claim_id` distintos na fatia `S`:
   - **`E+`:** `∃ C ⊆ A_set : C != vazio, Inter(C) != vazio, Inter(C) ⊆ K`.
   - **`E-`:** `(∃ C ⊆ A_set : C != vazio, Inter(C) != vazio, Inter(C) ∩ K == vazio) OU (K ⊆ N_union(S))`.
   - **`raw_fde_value`:** `B` (ambos), `T` (só `E+`), `F` (só `E-`), `N` (nenhum). Ausência de verdade vacuosa garantida por `C != vazio` e `Inter(C) != vazio`.
3. **Teorema da Equivalência em até 2 Testemunhas (1D) (`ACH-01` — preservado):**
   - Sob as ordens totais de restrição `(a, aberto) >_L (a, fechado)` e `(b, aberto) <_R (b, fechado)`, todo `C ⊆ A_set` finito não vazio com `J = Inter(C) != vazio` satisfaz `I_L ∩ I_R == J` para `I_L, I_R in C` que atingem os extremos de `J`. Logo:
     - `E+` equivale exatamente a `∃ I_a, I_b in A_set (possivelmente iguais) : I_a ∩ I_b != vazio ∧ (I_a ∩ I_b) ⊆ K`, ou equivalentemente `(Uniao(S_L)) ∩ (Uniao(S_R)) != vazio` onde `S_L = {I in A_set : lo(I) >=_L lo(K)}` e `S_R = {I in A_set : hi(I) <=_R hi(K)}`.
     - O ramo afirmativo de `E-` equivale exatamente a `∃ I in A_set : I ∩ K == vazio` (`len(W-) == 1`).
4. **Eliminação de `epsilon` e Algoritmo Canônico de Seleção + Materialização de `W+` em `O(n log n)` (`REV7.1-N4`):**
   - **Caso de testemunha unitária (`len(W+) == 1`):** verifica-se `S_L ∩ S_R` por conjunto de `claim_id` em `O(n)`. Se não vazio, retorna-se deterministicamente **`[min(claim_id em S_L ∩ S_R)]`** (`E+ = True`, `O(n)`).
   - **Caso de par testemunha (`len(W+) == 2`, com `S_L ∩ S_R == vazio` garantido):**
     - **Decomposição celular exata sem `epsilon`:** sejam `c_0 < c_1 < ... < c_{k-1}` (`k <= 2n`) todas as coordenadas racionais finitas distintas dos extremos de `S_L ∪ S_R`. Elas particionam exatamente `R` em no máximo `2k + 1 <= 4n + 1` **células atômicas disjuntas** sem qualquer `epsilon` arbitrário:
       `(-inf, c_0), {c_0}, (c_0, c_1), {c_1}, ..., {c_{k-1}}, (c_{k-1}, +inf)` *(ou apenas `(-inf, +inf)` se `k == 0`)*.
     - **Lema celular (exatidão de pontos, células abertas e intervalos degenerados):** dois intervalos `I_a in S_L` e `I_b in S_R` (abertos, fechados, semiabertos, infinitos ou degenerados `[c, c]`) possuem `I_a ∩ I_b != vazio` se e somente se existe pelo menos uma célula `X` da partição tal que `X ⊆ I_a` e `X ⊆ I_b`. *(Prova: se `x in I_a ∩ I_b`, ou `x = c_j` -> célula pontual `{c_j} ⊆ I_a ∩ I_b`, ou `x` está no interior de uma única célula aberta `C` entre coordenadas consecutivas; como nenhum extremo de `I_a`/`I_b` está no interior de `C`, `x in I_a` implica `C ⊆ I_a` e `x in I_b` implica `C ⊆ I_b`.)*
     - **Transições determinísticas de eventos na coordenada `c_j`:** (1) intervalos com `lo == -inf` entram ativos na célula inicial `(-inf, c_0)`; (2) antes da célula pontual `{c_j}`, removem-se fins abertos `c_j)` e inserem-se inícios fechados `[c_j` (capturando inclusive intervalos degenerados `[c_j, c_j]` em `{c_j}`); (3) avalia-se a célula pontual `{c_j}`; (4) após `{c_j}`, removem-se fins fechados `c_j]` (incluindo `[c_j, c_j]`) e inserem-se inícios abertos `(c_j`; (5) avalia-se a célula aberta seguinte `(c_j, c_{j+1})` (ou `(c_{k-1}, +inf)`).
     - **Seleção canônica lexicograficamente mínima em `O(n log n)`:** mantêm-se dois *min-heaps* de `claim_id` com remoção *lazy* (`H_L` para `S_L` ativo e `H_R` para `S_R` ativo). Em cada célula `X` onde ambos são não vazios, sejam `u = min(H_L)` e `v = min(H_R)` (`u != v` pois `S_L ∩ S_R == vazio`) e forma-se `cand(X) = (min(u, v), max(u, v))`. **Lema de otimalidade canônica:** para todo `(a, b) in active_L(X) x active_R(X)`, temos `u <= a` e `v <= b`, logo `min(u, v) <= min(a, b)`; e no empate `min(u, v) == min(a, b)`, como `S_L ∩ S_R == vazio`, o elemento mínimo só pode pertencer ao mesmo lado (`u == a => max = b >= v`, ou `v == b => max = a >= u`), donde **`cand(X) <=_lex (min(a, b), max(a, b))`** em toda célula `X`. Portanto `best = min_X cand(X)` sobre as `<= 4n + 1` células é **exatamente o par globalmente lexicograficamente mínimo** `(id_a, id_b)` (`id_a < id_b`)!
     - **Complexidade demonstrada (decisão + seleção + materialização de `W+`):** ordenação dos `<= 4n` eventos em `O(n log n)`; cada intervalo é inserido no heap 1 vez (`O(log n)`), marcado inativo 1 vez (`O(1)`) e removido do topo no máximo 1 vez amortizado (`O(log n)`); `<= 4n + 1` consultas de topo `O(1)` amortizado; materialização de no máximo 2 IDs `O(1)`. **Total exato: `O(n log n)` comparações racionais/lexicográficas**, 100% invariante à ordem de entrada!
5. **Seleção Canônica sem `epsilon` + Materialização de `W-` em `O(n + m log m)` (`REV7.1-N4`):**
   - **Ramo afirmativo (i) (`O(n)`):** varredura linear sobre `A_set` coletando `W_neg_aff = [min(claim_id for I in A_set if I ∩ K == vazio)]` (ou `[]` se nenhum).
   - **Ramo negativo (ii) (`K ⊆ N_union(S)`, cobertura gulosa mínima canônica em `O(m log m)` sem `epsilon`):**
     - Recorta-se cada `J_r in N_set` para `J'_r = J_r ∩ K` mantendo apenas interseções não vazias (`O(m)`).
     - Ordenam-se os `J'_r` por `(lo_key(J'_r), claim_id)`, onde `lo_key(-inf) = (0, 0, 0)` e `lo_key(val, closed) = (1, val, 0 se closed senão 1)`; analogamente `hi_key(val, closed) = (1, val, 1 se closed senão 0)` e `hi_key(+inf) = (2, 0, 0)`.
     - Inicia-se a fronteira descoberta exata em `cur = lo_key(K)` (sem `epsilon`). Em um único ponteiro linear crescente sobre a lista ordenada (`O(m)`): entre todos os `J'` com `lo_key(J') <= cur`, escolhe-se `best` que maximiza `hi_key(J')`, **desempatando estritamente pelo menor `claim_id` lexicográfico**. Se nenhum `best` existir, `K` não é coberto (`W_neg_cov = []`). Caso contrário, adiciona-se `best.claim_id` a `W_neg_cov`; se `hi_key(best) >= hi_key(K)`, termina com sucesso (`W_neg_cov` ordenado por `claim_id` em `O(m log m)`); senão, avança-se `cur` exatamente para a próxima fronteira descoberta após `best.hi`: `(1, best.hi, 1 se best.hi_closed senão 0)` (isto é, se `best` fechou em `best.hi`, resta descobrir `(best.hi, ...`; se abriu em `best.hi)`, resta descobrir `[best.hi, ...` — trata intervalos abertos, fechados e pontos degenerados `[c, c]` com exatidão algébrica). Se `next_cur <= cur`, há lacuna -> não coberto (`W_neg_cov = []`).
     - **Complexidade demonstrada (decisão + cobertura mínima canônica + materialização):** `O(m log m)` (ordenação + varredura linear única + ordenação final dos IDs escolhidos), garantindo cardinalidade mínima exata e invariância total à permutação de entrada.
   - **Campo final `fde_witnesses`:** `positive_witness_claim_ids = W+` (`len in {0, 1, 2}`); `negative_witness_claim_ids = sorted(set(W_neg_aff ∪ W_neg_cov))`.
   - **Complexidade total demonstrada por fatia `S` (incluindo decisão, seleção canônica e materialização de todos os testemunhos):** **`O(n log n + m log m)`** (`n = len(A_set)`, `m = len(N_set)`).
6. **Monotonicidade bruta vs. revisões não-monotônicas (`ACH-01` — preservado):** adicionar evidência elegível a `A_set` ou `N_set` em `(S, K)` fixos é estritamente monotônico em `E+` e `E-` (`N <i T, F <i B`); remoções legítimas de elegibilidade (retratação, comprometimento/revogação de `Source`, ativação de `UNDERCUTS` elegível ou rollback) alteram `A_set`/`N_set` de modo legitimamente não-monotônico entre épocas/revisões. Permanece válida a nota explícita de que `AFFIRM([10,20]) + NEGATE([15,25])` mantém `Feasible(S) = [10,15)` com `raw_fde_value = N` para `K = [10,15)` porque `E+` deriva apenas de testemunhas afirmativas.

### 4.3 Agregação Ortogonal: `DecisionMaterialTuple` vs. `ProvenanceTuple` (`B6-R4`, `B4-R5`, `ACH-04`, `REV7.1-N2`)
Para cada fatia elementar `S_i`, definem-se duas tuplas ortogonais:
- `DecisionMaterialTuple(S_i) = (raw_fde_value, decision_status, quarantine_state, slot_consistency_status, sorted(open_conflict_ids), canonical(feasible_region_exact))`. *(`MaterialTuple` permanece como alias retrocompatível.)*
- `ProvenanceTuple(S_i) = (sorted(active_claim_ids), sorted(active_evidence_ids), sorted(active_justification_ids), sorted(active_source_ids), canonical(evidence_state), sorted(active_undercutter_ids), canonical(undercutter_records), canonical(fde_witnesses))`.

Regras de coalescência e agregação:
1. Fatias adjacentes só coalescem quando **ambas** as tuplas (`DecisionMaterialTuple` **e** `ProvenanceTuple`, incluindo proveniência dos undercutters) forem 100% idênticas.
2. **`overall_decision_status`:** `slices[0].decision_status` se `DecisionMaterialTuple` for constante em todas as fatias; caso contrário, **`"TEMPORALLY_SEGMENTED"`**.
3. **`overall_provenance_status` (enum fechado):** **`"PROVENANCE_UNIFORM"`** se `ProvenanceTuple` for constante em todas as fatias; **`"PROVENANCE_SEGMENTED"`** se variar (inclusive por troca de undercutter ou de fonte mantendo decisão uniforme).

### 4.4 Tabela Normativa Total de `decision_status` por Fatia (`ACH-06`, `REV7.1-N1`)
Função determinística total sobre `(raw_fde_value, quarantine_state, open_conflict_ids, slot_consistency_status)` para toda fatia `S` avaliada sem modelo de identificabilidade `M` anexado (ordem estrita de precedência):

| Ordem | Condição sobre a Fatia `S` | `decision_status` Resultante | Justificativa Formal |
|---:|---|---|---|
| **1** | `raw_fde_value == B` **OU** `len(open_conflict_ids) > 0` **OU** `slot_consistency_status in {CONFLICTING_VALUES, DOMAIN_EXHAUSTED_BY_NEGATIONS, CONFLICTING_AFFIRM_INTERVALS, CONFLICTING_INTERVAL_NEGATION}` | **`ABSTAINED_UNRESOLVED_CONFLICT`** | Conflito proposicional ou de slot em qualquer um dos 4 domínios (inclusive esgotamento de `EXCLUSIVE_ENUM` ou `NUMERIC_INTERVAL` por negações) prevalece sempre e impede explosão lógica. |
| **2** | Não satisfaz (1) **E** `raw_fde_value == T` | **`SUSTAINED`** | Suporte positivo elegível sem refutação e sem conflito aberto. |
| **3** | Não satisfaz (1) **E** `raw_fde_value == F` | **`CONTESTED`** | Refutação negativa elegível sem suporte positivo e sem conflito aberto (inclui `REFUTED_ONLY` em `BOOLEAN`/`FREE_TEXT`/`EXCLUSIVE_ENUM` e `NEGATIONS_ONLY` consistente em `NUMERIC_INTERVAL`). |
| **4** | Não satisfaz (1)–(3) (`raw_fde_value == N`) **E** `quarantine_state == UNVERIFIED_PROPOSAL` | **`QUARANTINED_PROPOSAL`** | Sem evidência elegível, porém há proposta neural/adaptada em quarentena cobrindo `S`. |
| **5** | Não satisfaz (1)–(4) (`raw_fde_value == N` **E** `quarantine_state == NONE`) | **`ABSTAINED_INSUFFICIENT_EVIDENCE`** | Ausência total de evidência elegível e de proposta em quarentena na fatia `S`. |

*(Totalidade verificada: `raw_fde_value in {T, F, B, N}` e `quarantine_state in {NONE, UNVERIFIED_PROPOSAL}` cobrem 100% dos estados possíveis sem lacuna. Sob modelo formal `M` anexado, aplicam-se as 4 saídas da Seção 5.)*

---

## 5. Regra Exata de Identificabilidade Finita e Enumeração Canônica (`B2-R4`, `B5-R5`, `ACH-07`, `ACH-12`)

Dado `M = (model_id, model_version, H_admissible, admissibility_basis, O_space, f_obs, g_query, max_hypotheses)` e observação completa verificada `O_obs`:
- `H_admissible` deve ser **finito e explicitamente enumerável** (domínio infinito ou solver simbólico geral -> `400 UNBOUNDED_HYPOTHESIS_DOMAIN_UNSUPPORTED_IN_V01`), percorrido em **ordem canônica determinística** (ex.: `lexicographic_tuple_asc`).
- Contadores obrigatórios separados: `enumeration_complete: bool`, `evaluated_hypothesis_count: int`, `observed_consistent_count: int`, `observed_distinct_answer_count: int`; `total_consistent_hypothesis_count` e `total_distinct_query_answer_count` são inteiros exatos apenas quando `enumeration_complete == true` e **`null`** quando `enumeration_complete == false`.
- **4 saídas exaustivas:** (1) `observed_distinct_answer_count >= 2` -> `ABSTAINED_UNIDENTIFIABLE` com o primeiro par canônico de testemunhas divergentes; (2) `enumeration_complete == true` e `total_consistent_hypothesis_count == 0` -> `ABSTAINED_UNRESOLVED_CONFLICT` (`MODEL_OBSERVATION_CONFLICT`); (3) `enumeration_complete == true` e `total_distinct_query_answer_count == 1` -> `SUSTAINED`; (4) `enumeration_complete == false` e `observed_distinct_answer_count < 2` -> `ABSTAINED_IDENTIFIABILITY_UNPROVEN`.

---

## 6. Linhagem vs. Cadeia Global, RFC 8785 Verdadeiro (`S1-R4`) e Concorrência SQLite (`ACH-03`, `REV7.1-N3`)

1. **Separação de vínculos no `event_log`:** gênese `event_seq = 0` (`parent_event_seq = NULL`, `prev_global_event_sha256 = "GENESIS_ZERO_ANCHOR"`); todo `event_seq >= 1` possui `parent_event_seq INTEGER NOT NULL REFERENCES event_log(event_seq)` com `CHECK (parent_event_seq < event_seq)`, `prev_global_event_sha256` apontando sempre para `event_seq - 1` e `parent_state_event_sha256` apontando para `parent_event_seq`.
2. **Normalização `thoth-norm-v1` (NFC + anti-colisão `qualifiers`) separada de RFC 8785 (JCS):** vedado `json.dumps(sort_keys=True)`; habilitação somente após vetores oficiais RFC 8785 Apêndice B em `M1` (`EXP-C8a`).
3. **Serialização concorrente e backup WAL:** transação atômica `BEGIN IMMEDIATE` com `PRAGMA foreign_keys = ON`, `PRAGMA synchronous = FULL`, `PRAGMA busy_timeout = 5000`. A ordem obrigatória antes de qualquer mutação do ledger segue estritamente `CONTRACTS v0.7` §2.2 e §3.1 (autenticação/autorização pré-transação -> nonce/ledger -> `observed_head` apenas em operação nova -> validação de domínio/referencial -> commit atômico). SQLite ativo exclusivamente em disco local; backups via `sqlite3.Connection.backup()` ou `PRAGMA wal_checkpoint(TRUNCATE)` + fechamento limpo + teste de restauração (`EXP-C8b`); `P-EPI-01` obrigatória antes de persistir conversas reais na Memória Episódica.
