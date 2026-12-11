# THOTH_COGNITIVE_DESIGN_v0.7 — Especificação Formal Fechada do Núcleo Cognitivo e Memória (REV7: Fechamento de ACH-01 a ACH-12)

**Projeto:** THOTH.ai  
**Componente:** Pilar B — `THOTH COGNITIVE` + Camada `MEMORY`  
**Versão:** 0.7 (Revisão corretiva REV7 pós-`THOTH_INDEPENDENT_AUDIT_REV6.md` — **não aprovada; zero código implementado; contratos `0.7.0-draft` não congelados**)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV7/THOTH_COGNITIVE_DESIGN_v0.7.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/` (v0.1), `_WORKCOPY_MISSAO_01_REV2/` (v0.2), `_WORKCOPY_MISSAO_01_REV3/` (v0.3), `_WORKCOPY_MISSAO_01_REV4/` (v0.4), `_WORKCOPY_MISSAO_01_REV5/` (v0.5) e `_WORKCOPY_MISSAO_01_REV6/` (v0.6) `(FATO DA PASTA)`

> **Esclarecimento científico:** composição modular de engenharia sobre formalismos clássicos estabelecidos (Belnap–Dunn FDE, álgebra exata de intervalos racionais 1D, grafos positivos de justificativas e log append-only com DAG de linhagem). Não constitui nova lógica matemática nem alega inteligência geral `(PROPOSTA)`.

---

## 1. Registro de Alterações REV7 (`v0.6` → `v0.7`, preservando soluções validadas de REV1–REV6)

| Achado da Auditoria REV6 | Correção Formal Aplicada em `v0.7` (REV7) |
|---|---|
| **ACH-01 (`BLOQUEADOR` — FDE numérico paraconsistente)** | Substituída a dependência de `Aff_Inter(S) != vazio` por semântica de **testemunhas consistentes** preservando separadamente `E+` e `E-`, com **demonstração matemática completa** da equivalência exata em até **2 intervalos testemunhas** para `E+` (`1 <= len(W+) <= 2`) e **1 intervalo testemunha** para o ramo afirmativo de `E-` (`len(W-) == 1`), avaliada em tempo polinomial demonstrado `O(n log n + m log m)` sem enumeração exponencial `2^n`. Preservadas monotonicidade de suportes brutos (distinta de revisões não-monotônicas), não explosão, ausência de verdade vacuosa, consistência de slot e proveniência determinística das testemunhas (`fde_witnesses`). |
| **ACH-02 (`BLOQUEADOR` — Modelo simplificado de `UNDERCUTS`)** | Adotada integralmente a solução simplificada da Seção 6 da Auditoria REV6: `Evidence(stance = UNDERCUTS)` possui **`claim_id = null` obrigatório**, campo próprio **`quarantine_state`** (`NONE` / `UNVERIFIED_PROPOSAL`), identidade e proveniência próprias, fonte elegível (`ACTIVE`, fora de `TIER_0_PROPOSAL_QUARANTINE`), alvo válido não-undercut e proibição de aninhamento. Separadas estritamente a validação de escrita (`APPEND_UNDERCUT`, sobreposição temporal com o alvo) e a projeção temporal de consulta (`eligible_undercutter(u, S, target)`, cobertura da fatia `S`). Diagrama ER atualizado. |
| **ACH-03 (`SIGNIFICATIVO` — Replay vs. `observed_head`)** | Alinhada a Seção 6 (concorrência SQLite) para explicitar que a exigência de igualdade de `observed_head_event_seq` aplica-se exclusivamente a operações novas, sendo precedida pela consulta ao ledger/nonce em replays idempotentes autenticados com `semantic_write_permitted == true`. |
| **ACH-04 (`SIGNIFICATIVO` — `ProvenanceTuple` & enums completos)** | Definido o enum fechado `overall_provenance_status in {"PROVENANCE_UNIFORM", "PROVENANCE_SEGMENTED"}`, especificado formalmente o tipo de `evidence_state` como mapa canônico `{evidence_id: effective_status}` restrito ao enum de `effective_status(e, S)` e incorporada a proveniência `fde_witnesses` no `ProvenanceTuple`. |
| **ACH-06 (`SIGNIFICATIVO` — Tabela total de `decision_status`)** | Adicionada na Seção 4.4 a função determinística total por precedência explícita mapeando `(raw_fde_value, quarantine_state, open_conflict_ids, slot_consistency_status) -> decision_status` (garantindo precedência de conflitos de slot como `DOMAIN_EXHAUSTED_BY_NEGATIONS` e `CONFLICTING_AFFIRM_INTERVALS`). |
| **ACH-07 & ACH-12 (`SIGNIFICATIVO` / `MENOR` — Identificabilidade `B5-R5`)** | Especificada ordem canônica determinística de enumeração de `H_admissible` (garantindo replay bit-a-bit `EXP-I5a`), separados contadores observados (`evaluated_hypothesis_count`, `observed_consistent_count`, `observed_distinct_answer_count`) de totais completos (`total_*`, obrigatoriamente `null` quando `enumeration_complete == false`), e especificado erro `THOTH-ERR-SCHEMA-400` (`UNBOUNDED_HYPOTHESIS_DOMAIN_UNSUPPORTED_IN_V01`) para domínios infinitos. |
| **ACH-08 (`SIGNIFICATIVO` — Colisão em `qualifiers`)** | Exigida rejeição obrigatória com `THOTH-ERR-SCHEMA-400` (`QUALIFIER_KEY_COLLISION_AFTER_NORM`) quando duas chaves distintas de `qualifiers` colidirem após `thoth-norm-v1` (`strip + NFC + casefold`), proibindo sobrescrita silenciosa dependente de ordem do parser. |
| **ACH-11 & ACH-12 (`MENOR` — `Fraction` wire vs. serialização & guarda `E-`)** | Clarificada distinção entre serialização interna (`serialize_fraction(Fraction(2, 4)) -> "1/2"`) e rejeição wire de strings não canônicas (`"2/4"`, `"-0/1"`, `"01/2"`, float/decimal -> `THOTH-ERR-SCHEMA-400` / `NON_CANONICAL_RATIONAL`). Em `ACH-01`, o ramo afirmativo de `E-` exige existência de `I in A_set` (logo `A_set != vazio` é satisfeito intrinsecamente). |
| **REC-02 (`ADIADA` para v0.2)** | Exposição do campo derivado `distinct_independence_group_count` diretamente em `PropositionSlice` foi adiada para v0.2 para evitar ampliação desnecessária da superfície contratual v0.1 (`active_source_ids` já preserva todas as fontes ativas e seus respectivos `independence_group_id` auditáveis em `EXP-C6a`). |

*(Soluções já validadas integralmente preservadas: `B1-R4`–`B7-R4`, `S1-R4`, `B3-R5`, `B5-R5`, `B6-R5`.)*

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
- **Invariante temporal obrigatório:** todo `Scope` (em `Claim.scope`, `Evidence.scope`, `Justification.scope`, `ClaimCandidate.scope`) e todo `query_interval` representa um intervalo semiaberto não vazio `[start, end)` com **`valid_from < valid_to`** (quando `valid_to != null`; `valid_to == null` representa `+infinito`), com duração mínima `>= 1 ms` e timestamps RFC 3339 UTC estritos (rejeitando timestamps *naive* sem timezone `Z` ou offset explícito).
- Qualquer entrada com `valid_from >= valid_to` (inclusive intervalo pontual `[t, t]`) ou `query_interval.start_utc >= query_interval.end_utc` é rejeitada deterministicamente com `THOTH-ERR-SCHEMA-400` (`INVALID_TEMPORAL_INTERVAL`). `InstantQuery` fica fora de v0.1.

### 2.2 Entidades Persistentes e Projeções Temporais (Diagrama ER Atualizado — `ACH-02`)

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
   - Campos de decisão (`DecisionMaterialTuple`): `raw_fde_value in {T, F, B, N}`, `decision_status`, `quarantine_state in {NONE, UNVERIFIED_PROPOSAL}`, `slot_consistency_status`, `open_conflict_ids[]` (ordenado), `feasible_region_exact` *(lista canônica de intervalos racionais exatos em `NUMERIC_INTERVAL`; `null` nos demais domínios)*.
   - Campos de proveniência (`ProvenanceTuple` — `ACH-04`): `active_claim_ids[]` (ordenado), `active_evidence_ids[]` (ordenado), `active_justification_ids[]` (ordenado), `active_source_ids[]` (ordenado), **`evidence_state`** *(mapa canônico ordenado `{evidence_id: effective_status}` utilizando exclusivamente o enum `{EFFECTIVE_ACTIVE, EFFECTIVE_UNDERCUT, RETRACTED, SOURCE_INVALIDATED, NOT_IN_SCOPE}` para todas as evidências associadas à proposição cujo escopo intersecta o `query_interval`)* e **`fde_witnesses`** (`{positive_witness_claim_ids[], negative_witness_claim_ids[]}` ordenados, determinísticos).
   - Campo reservado: `preferred_hypothesis = null` (v0.1).
3. **`Source`:** `source_id`, `source_type`, `name`, `author_or_org`, `uri_or_location`, `acquired_at_utc`, `license_spdx`, `content_sha256`, `independence_group_id`, `reliability_tier` (`TIER_1_VERIFIED_PRIMARY`, `TIER_2_CORROBORATED`, `TIER_3_UNVERIFIED_EXTERNAL`, `TIER_0_PROPOSAL_QUARANTINE`), `status` (`ACTIVE`, `COMPROMISED`, `REVOKED`).
4. **`Claim`:** `claim_id`, `proposition_key`, `polarity` (`AFFIRM`, `NEGATE`), `object_value`, `normalized_value_json`, **`scope` (`Scope`)**, `origin_source_id`, `origin_type`, **`quarantine_state`** (`NONE`, `UNVERIFIED_PROPOSAL`), **`lifecycle_status`** (`ACTIVE`, `SUPERSEDED`, `RETRACTED`), `event_seq_created`, `event_seq_updated`.
5. **`Evidence` (atualizada por `ACH-02`):** `evidence_id`, `source_id`, `stance` (`SUPPORTS`, `CONTESTS`, `UNDERCUTS`), **`claim_id`** *(obrigatório FK `Claim` quando `stance in {SUPPORTS, CONTESTS}`; **obrigatoriamente `null` quando `stance == UNDERCUTS`**)*, **`target_evidence_id`** *(nullable; exatamente um entre `target_evidence_id` e `target_justification_id` não nulo quando `stance == UNDERCUTS`; ambos `null` em `SUPPORTS`/`CONTESTS`)*, **`target_justification_id`** *(nullable)*, `evidence_kind`, `strength_class`, **`scope` (`Scope`)**, `method`, `excerpt_or_payload_hash`, `rationale`, **`quarantine_state`** (`NONE`, `UNVERIFIED_PROPOSAL` — quarentena própria da evidência, inclusive para `UNDERCUTS`!), **`intrinsic_status`** (`ASSERTED_ACTIVE`, `RETRACTED_BY_SOURCE`), `created_at_utc`. *(Sem `effective_status` escalar.)*
6. **`Inference`:** `inference_id`, `rule_id`, `rule_version`, `input_premises[]`, `derived_scope` (`Scope`), `output_claim_id`, `executed_at_utc`, `request_id`, `status`.
7. **`Justification`:** `justification_id`, `target_claim_id`, `target_proposition_key`, `inference_id`, `in_premises[]` (pares `{proposition_key, target_query_spec, required_polarity}` — somente positivos e `len(in_premises) >= 1` no v0.1), **`scope` (`Scope`)**, `evidence_ids[]`, `rule_id`, `rule_version`, **`intrinsic_status`** (`ASSERTED_ACTIVE`, `RETRACTED_BY_RULE_REVOCATION`). *(Sem `is_valid` escalar; validade projetada por fatia `S` via `effective_justification_status(j, S)`.)*
8. **`Conflict`:** `conflict_id`, `proposition_key`, `conflicting_claim_ids[]`, `conflict_type` (`DIRECT_POLARITY`, `EXCLUSIVE_VALUE_MISMATCH`, `DISJOINT_NUMERIC_INTERVAL`, `INTERVAL_NEGATION_CONTRADICTION`), `overlap_interval` (`{start_utc, end_utc}` com `start_utc < end_utc`), `status` (`OPEN`, `RESOLVED_BY_INVALIDATION`), `opened_at_event_seq`, `resolved_at_event_seq`, `resolution_revision_event_id`.
9. **`RevisionEvent`:** definido na Seção 6 (`event_log` com gênese `0`, `parent_event_seq` FK e `prev_global_event_sha256`).

### 2.3 Algoritmo Canônico Versionado `propkey-v1`, Anti-Colisão de `qualifiers` (`ACH-08`) e Semântica Temporal de Status
1. **Pré-normalização de entrada (`thoth-norm-v1` — etapa explícita separada do RFC 8785):**
   - Aplicar Unicode `NFC` e remover espaços nas extremidades (`strip`) em todas as strings; converter `domain`, `predicate_id` e chaves de `qualifiers` para minúsculas (`casefold`); preservar maiúsculas/minúsculas em `subject_id`; em `FREE_TEXT`, aplicar `casefold` e colapsar sequências de espaços em um único espaço ASCII.
   - **Rejeição obrigatória de colisão de chaves em `qualifiers` (`ACH-08`):** se duas ou mais chaves distintas do dicionário `qualifiers` original produzirem a mesma chave após `strip + NFC + casefold` (ex.: `"Temp"` e `"temp"`, ou `"caf\u00e9"` NFC e `"cafe\u0301"` NFD), **rejeitar imediatamente com `THOTH-ERR-SCHEMA-400` (`QUALIFIER_KEY_COLLISION_AFTER_NORM`)**. É estritamente proibida qualquer sobrescrita silenciosa dependente da ordem de parsing do JSON.
2. **Objeto estruturado `K` (imune a colisão por delimitador):**
   - `BOOLEAN`, `EXCLUSIVE_ENUM`, `NUMERIC_INTERVAL`: `K = {"v": 1, "domain_type": dt, "subject_id": s, "predicate_id": p, "domain": d, "qualifiers": q_norm}`.
   - `FREE_TEXT`: `K = {"v": 1, "domain_type": "FREE_TEXT", "subject_id": s, "predicate_id": p, "canonical_text": txt_norm, "domain": d, "qualifiers": q_norm}`.
3. **Chave final:** `proposition_key = "pk1:" + hex(sha256(RFC8785_JCS_UTF8(K)))`.
4. **Semântica temporal de `Source.status` e `RETRACTED_BY_SOURCE` em v0.1 (`B5-R4`):**
   - Alterações de `Source.status` para `COMPROMISED`/`REVOKED` e alterações de `Evidence.intrinsic_status` para `RETRACTED_BY_SOURCE` (ou `Justification.intrinsic_status = RETRACTED_BY_RULE_REVOCATION`) são **invalidações globais retroativas em todo o eixo temporal** no v0.1.
   - Invalidação restrita a um subperíodo `[a, b)` é modelada exclusivamente via `Evidence(stance = UNDERCUTS)` com `Scope(valid_from = a, valid_to = b)`. Nenhum limite temporal oculto existe fora do conjunto de partição `B`.

---

## 3. Particionamento Temporal, `UNDERCUTS` Simplificado (`ACH-02`) e Projeções `U_ev` / `U_just`

### 3.1 Particionamento Elementar Garantido Não Vazio
Dada `query_interval = [q_start, q_end)` com `q_start < q_end`:
1. Coleta-se o conjunto finito `B` composto por `{q_start, q_end}` unido a todos os extremos `valid_from` e `valid_to` (quando `!= null`) situados estritamente em `(q_start, q_end)` de: todas as `Claim.scope`, todas as `Evidence.scope` (`SUPPORTS`, `CONTESTS`, `UNDERCUTS`) e todas as `Justification.scope` associadas ao subgrafo de `proposition_key`.
2. Ordena-se `B` sem duplicatas: `t_0 < t_1 < ... < t_m` (`m >= 1` garantido por `q_start < q_end`). Cada fatia elementar é `S_i = [t_{i-1}, t_i)` com `t_{i-1} < t_i`.
3. `covers(scope, S_i)` é `TRUE` sse `scope.valid_from <= t_{i-1}` e (`scope.valid_to == null` ou `t_i <= scope.valid_to`).

### 3.2 Separação Estrita: Escrita (`APPEND_UNDERCUT`) vs. Projeção de Consulta (`eligible_undercutter`) (`ACH-02`)
Em v0.1, todo `Evidence` com `stance == UNDERCUTS` é uma **meta-evidência autônoma com `claim_id = null`**, identidade própria (`evidence_id`), proveniência própria (`source_id`, `method`, `excerpt_or_payload_hash`, `rationale`, `created_at_utc`), escopo próprio (`scope`) e quarentena própria (`quarantine_state`):

1. **Validação em Tempo de Escrita (`APPEND_UNDERCUT` sob `P-MEM-01` — sem noção de fatia de consulta):**
   - Exige `decision_attestation` autenticada com `semantic_write_permitted == true` e `target_layer == "SEMANTIC"`.
   - Exige `u.stance == UNDERCUTS`, **`u.claim_id == null`** (se preenchido -> `THOTH-ERR-SCHEMA-400`), exatamente um entre `u.target_evidence_id` e `u.target_justification_id` não nulo, alvo existente no `ActivePath`, não-auto-referencial e alvo não sendo `UNDERCUTS` (proibido aninhamento -> `THOTH-ERR-SCHEMA-400` / `NESTED_UNDERCUT_UNSUPPORTED_IN_V01`).
   - Exige **`u.quarantine_state == NONE`** e `u.intrinsic_status == ASSERTED_ACTIVE`; exige `Source[u.source_id].status == ACTIVE` e **`Source[u.source_id].reliability_tier != TIER_0_PROPOSAL_QUARANTINE`** (com `license_spdx` e `content_sha256`).
   - Exige `u.scope.valid_from < u.scope.valid_to`, `u.scope.domain == target.scope.domain`, `u.scope.qualifiers == target.scope.qualifiers`, e **sobreposição temporal não vazia com o escopo do alvo** (`overlap(u.scope, target.scope) != vazio`; se disjunto -> `THOTH-ERR-SCHEMA-400` / `UNDERCUT_OUT_OF_TARGET_SCOPE`).
   - Propostas neurais ou adaptadas não verificadas (`quarantine_state = UNVERIFIED_PROPOSAL` ou `TIER_0_PROPOSAL_QUARANTINE`) são bloqueadas com `THOTH-ERR-POLICY-403` e **jamais** podem gravar `APPEND_UNDERCUT` na Memória Semântica.
2. **Predicado de Projeção Temporal em Tempo de Consulta (`eligible_undercutter(u, S, target)`):**
   `eligible_undercutter(u, S, target)` é `TRUE` se e somente se **TODAS** as condições abaixo forem satisfeitas (fail-closed diante de qualquer ausência ou divergência):
   - `(a)` `u.stance == UNDERCUTS` e `u.claim_id == null`;
   - `(b)` `u.quarantine_state == NONE`;
   - `(c)` `u.intrinsic_status == ASSERTED_ACTIVE`;
   - `(d)` `Source[u.source_id].status == ACTIVE` e `Source[u.source_id].reliability_tier != TIER_0_PROPOSAL_QUARANTINE`;
   - `(e)` `covers(u.scope, S)`;
   - `(f)` `u.scope.domain == target.scope.domain` e `u.scope.qualifiers == target.scope.qualifiers`;
   - `(g)` o identificador de alvo (`target_evidence_id` ou `target_justification_id`) corresponde exatamente ao `Evidence` (com `target.stance != UNDERCUTS`) ou `Justification` avaliado.
   - Qualquer undercutter inelegível (inclusive oriundo de fonte posteriormente marcada `COMPROMISED`/`REVOKED`, fonte `TIER_0`, ou `u.quarantine_state == UNVERIFIED_PROPOSAL`) **não entra em `U_ev` nem em `U_just` e produz zero efeito sobre o alvo**.

### 3.3 Projeção de Evidência `effective_status(e, S)` (`U_ev`)
Para `Evidence e` (com `e.stance in {SUPPORTS, CONTESTS}`) e fatia `S`:
- Se `not covers(e.scope, S)` -> `NOT_IN_SCOPE`.
- Senão, se `e.intrinsic_status == RETRACTED_BY_SOURCE` -> `RETRACTED`.
- Senão, se `Source[e.source_id].status != ACTIVE` -> `SOURCE_INVALIDATED`.
- Senão, calcula-se:
  `U_ev(e, S) = { u : eligible_undercutter(u, S, e) == TRUE and u.target_evidence_id == e.evidence_id }`.
- Se `U_ev(e, S)` não é vazio -> `EFFECTIVE_UNDERCUT`; senão -> **`EFFECTIVE_ACTIVE`** (reativação automática em `S` quando todos os undercutters em `U_ev(e, S)` caem por retratação ou fonte comprometida).

### 3.4 Projeção Formal de Justificativa `effective_justification_status(j, S)` (`U_just` + AND/OR — `B3-R4`, `B6-R5`)
Para `Justification j` e fatia `S`:
1. **Undercutters ativos da justificativa em `S`:**
   `U_just(j, S) = { u : eligible_undercutter(u, S, j) == TRUE and u.target_justification_id == j.justification_id }`.
2. **Combinação `AND` das premissas internas de `j` em `S` (`premises_satisfied(j, S)`):**
   `TRUE` sse `len(j.in_premises) >= 1` (lista vazia proibida: `THOTH-ERR-SCHEMA-400`) **E** para **TODAS** as premissas `(prop_i, target_i, pol_i)` em `j.in_premises`: a fatia `PropositionSlice(prop_i, target_i, S)` está fundamentada (folha base ou justificativa válida em iteração anterior do ponto fixo), possui `quarantine_state == NONE`, `open_conflict_ids == []` e `raw_fde_value == (T se pol_i == AFFIRM; F se pol_i == NEGATE)`.
3. **Estado projetado `effective_justification_status(j, S)`:**
   - Se `not covers(j.scope, S)` -> `NOT_IN_SCOPE`.
   - Senão, se `j.intrinsic_status != ASSERTED_ACTIVE` -> `RETRACTED`.
   - Senão, se `U_just(j, S)` não é vazio -> **`EFFECTIVE_UNDERCUT`** *(reativa automaticamente em `S` se todos os `u in U_just(j, S)` deixarem de ser elegíveis e `premises_satisfied(j, S)` continuar `TRUE`)*.
   - Senão, se `not premises_satisfied(j, S)` -> `PREMISES_UNSATISFIED`.
   - Senão -> **`EFFECTIVE_VALID`**.
4. **Combinação `OR` entre justificativas alternativas (`B6-R5`):** uma `Claim` derivada `c` (`c.quarantine_state == NONE`, `c.lifecycle_status == ACTIVE`, `covers(c.scope, S)`) recebe suporte derivado na fatia `S` sse **existir ao menos uma** `Justification j` concluindo `c` com `effective_justification_status(j, S) == EFFECTIVE_VALID` (ponto fixo mínimo bottom-up em `S`, complexidade `O(V + E)` restrita ao núcleo positivo). **Não se exige independência de raízes:** `OR` é disjunção lógica entre provas alternativas, não soma confiança e não conta fontes correlacionadas como evidências independentes (`independence_group_id` permanece restrito às regras de correlação/Sybil).

---

## 4. Ponte `stance x polarity`, FDE Numérico por Testemunhas Consistentes (`ACH-01`), `DecisionStatus` Total (`ACH-06`) e Tuplas (`ACH-04`)

### 4.1 Pré-Filtro de Elegibilidade e Tabela `Evidence.stance x Claim.polarity` (`B4-R4`)
Nenhuma afirmação ou evidência contribui para `E+` ou `E-` na fatia `S` sem satisfazer **TODAS** as condições de elegibilidade:
- **Elegibilidade de `Claim c`:** `c.quarantine_state == NONE` **E** `c.lifecycle_status == ACTIVE` **E** `covers(c.scope, S)`.
- **Elegibilidade de `Evidence e` direta:** `e.stance in {SUPPORTS, CONTESTS}` **E** `e.claim_id != null` **E** `e.quarantine_state == NONE` **E** `effective_status(e, S) == EFFECTIVE_ACTIVE` **E** `Source[e.source_id].status == ACTIVE` **E** `Source[e.source_id].reliability_tier != TIER_0_PROPOSAL_QUARANTINE`.
- **Elegibilidade de `Justification j` derivada:** `effective_justification_status(j, S) == EFFECTIVE_VALID` (atua como `SUPPORTS` para sua `Claim` alvo `c` elegível).

| `Evidence.stance` | `Claim.polarity` | Domínios `BOOLEAN` e `FREE_TEXT` | Domínios `EXCLUSIVE_ENUM` e `NUMERIC_INTERVAL` |
|---|---|---|---|
| `SUPPORTS` | `AFFIRM` | Asserção efetiva **`AFFIRM(v)`** (`E+`) | Asserção efetiva **`AFFIRM(v)`** (entra na Seção 4.2) |
| `SUPPORTS` | `NEGATE` | Asserção efetiva **`NEGATE(v)`** (`E-`) | Asserção efetiva **`NEGATE(v)`** (entra na Seção 4.2) |
| `CONTESTS` | `AFFIRM` | Asserção efetiva **`NEGATE(v)`** (`E-`) | Asserção efetiva **`NEGATE(v)`** (entra na Seção 4.2) |
| `CONTESTS` | `NEGATE` | Asserção efetiva **`AFFIRM(v)`** (`E+` — bivalente) | **Proibido gerar `AFFIRM(v)` implícito** (`THOTH-ERR-SCHEMA-400`: em domínios multivalorados, exige `UNDERCUTS` na evidência contrária ou `AFFIRM(v)` explícito) |
| `UNDERCUTS` | *(não aplicável; `claim_id = null`)* | **Nunca entra em `E+`/`E-`** (atua só via `U_ev`/`U_just`) | **Nunca entra em `E+`/`E-`** (atua só via `U_ev`/`U_just`) |

### 4.2 Mapeamento por Domínio e FDE Numérico Paraconsistente por Testemunhas Consistentes (`ACH-01`, `B3-R5`, `ACH-11`, `ACH-12`)

1. **`BOOLEAN` (`Q_target: pred(subj) == true`):** `Claim.object_value` canonicalizado para `true`; negação expressa exclusivamente via `Claim.polarity == NEGATE` (rejeitando `NEGATE(false)` com `THOTH-ERR-SCHEMA-400`); efetiva `AFFIRM(true)` -> `E+`; efetiva `NEGATE(true)` -> `E-`.
2. **`FREE_TEXT` (`Q_target: text_equals(txt_norm)`):** efetiva `AFFIRM(txt_norm)` -> `E+`; efetiva `NEGATE(txt_norm)` -> `E-`.
3. **`EXCLUSIVE_ENUM` (`Q_target: slot == v_target`):** efetiva `AFFIRM(v_target)` -> `E+`; efetiva `NEGATE(v_target)` -> `E-`; efetiva `AFFIRM(v_other)` (`v_other != v_target`) -> `E-`; `NEGATE(v_other)` -> nem `E+` nem `E-`. Estados `slot_consistency_status`: `UNASSIGNED`, `REFUTED_ONLY`, `CONSISTENT_UNIQUE` ou `CONFLICTING_VALUES` (`Conflict(EXCLUSIVE_VALUE_MISMATCH)`).
4. **`NUMERIC_INTERVAL` (`Q_target: value_in(K)` em unidade SI canônica, com consulta não vazia `K ⊆ U_pred`):**
   - **Aritmética exata e serialização canônica wire/hash (`B3-R5`, `ACH-11`):**
     - Cálculo interno exclusivamente em `fractions.Fraction`; float binário nunca participa de interseções, uniões, subtrações, comparações ou hash.
     - Serialização wire/hash canônica: todo racional finito é string ASCII reduzida `numerator/denominator` com `denominator > 0`, `gcd(abs(numerator), denominator) == 1`, sem zeros à esquerda, sem `+` em numerador positivo e zero exclusivo `"0/1"` (infinitos exclusivamente `"-inf"` ou `"+inf"`).
     - **Distinção entrada wire vs. serialização interna (`ACH-11`):** a função interna `serialize_fraction(Fraction(2, 4))` produz `"1/2"`; na camada de entrada wire/hash canônica, strings não reduzidas ou não canônicas (`"2/4"`, `"-0/1"`, `"01/2"`, denominador `0`, floats ou decimais arredondados) são **rejeitadas com `THOTH-ERR-SCHEMA-400` (`NON_CANONICAL_RATIONAL`)**. `ROUND_HALF_EVEN` existe somente na apresentação humana.
   - **Universo `U_pred` e 4-tupla de intervalo:** cada predicado declara seu universo físico `U_pred` no registro procedural (ex.: temperatura `[0/1, +inf)` K; valores fora de `U_pred` -> `THOTH-ERR-SCHEMA-400` / `OUT_OF_PHYSICAL_DOMAIN`). Intervalo elementar é `(low, low_closed: bool, high, high_closed: bool)` com extremos infinitos sempre abertos (`closed = false`), não vazio sse `low < high` ou (`low == high` e ambos fechados).
   - **Consistência global do slot (distinta do valor FDE):** sejam `A_set` os `n` intervalos efetivos `AFFIRM(I_i)` (cada `I_i ⊆ U_pred` não vazio) e `N_set` os `m` intervalos efetivos `NEGATE(J_r)` na fatia `S`. Definem-se `Aff_Inter(S) = Intersecao({U_pred} ∪ A_set)`, `N_union(S) = Uniao(N_set)` e `Feasible(S) = Aff_Inter(S) \ N_union(S)`, com `Intersecao(vazio) = U_pred` e `Uniao(vazio) = vazio`. Os **6 estados exaustivos de `slot_consistency_status`** permanecem inalterados:
     1. `A_set == vazio` e `N_set == vazio` -> **`UNASSIGNED`** (`Feasible(S) = U_pred`).
     2. `A_set == vazio` e `N_set != vazio` e `Feasible(S) != vazio` -> **`NEGATIONS_ONLY`**.
     3. `A_set == vazio` e `N_set != vazio` e `Feasible(S) == vazio` -> **`DOMAIN_EXHAUSTED_BY_NEGATIONS`** (`Conflict(INTERVAL_NEGATION_CONTRADICTION)`).
     4. `A_set != vazio` e `Aff_Inter(S) == vazio` -> **`CONFLICTING_AFFIRM_INTERVALS`** (`Conflict(DISJOINT_NUMERIC_INTERVAL)`).
     5. `A_set != vazio` e `Aff_Inter(S) != vazio` e `Feasible(S) == vazio` -> **`CONFLICTING_INTERVAL_NEGATION`** (`Conflict(INTERVAL_NEGATION_CONTRADICTION)`).
     6. `A_set != vazio` e `Feasible(S) != vazio` -> **`CONSISTENT_FEASIBLE_REGION`** (sem conflito).
   - **Semântica FDE numérica baseada em testemunhas consistentes (`ACH-01`):**
     - **`E+` (suporte positivo bruto):** verdadeiro se e somente se existir subconjunto finito não vazio e consistente `C ⊆ A_set` tal que `Inter(C) != vazio` **E** `Inter(C) ⊆ K`.
     - **`E-` (suporte negativo bruto):** verdadeiro se e somente se **(i)** existir subconjunto finito não vazio e consistente `C ⊆ A_set` tal que `Inter(C) != vazio` **E** `Inter(C) ∩ K == vazio`, **OU (ii)** `K ⊆ N_union(S)`.
     - **`raw_fde_value`:** `B` se (`E+` e `E-`); `T` se (`E+` e não `E-`); `F` se (não `E+` e `E-`); `N` se (nem `E+` nem `E-`).
     - **Ausência de verdade vacuosa:** exige-se `C != vazio` e `Inter(C) != vazio`; se `A_set == vazio`, nenhum `C` existe (logo `E+ = False` e o ramo (i) de `E- = False`, eliminando qualquer suporte vacuoso).
   - **Teorema da Equivalência em até 2 Intervalos Testemunhas (1D) e Demonstração de Complexidade (`ACH-01`):**
     - Defina as ordens totais de restrição de extremos: à esquerda, `(a, aberto) >_L (a, fechado)` (pois `(a, ...` restringe mais que `[a, ...`); à direita, `(b, aberto) <_R (b, fechado)` (pois `..., b)` restringe mais que `..., b]`).
     - **Prova para `E+` (equivalência em `1 <= len(W+) <= 2` testemunhas):** Seja `C ⊆ A_set` finito e não vazio com `J = Inter(C) != vazio` e `J ⊆ K`. Como `C` é finito e não vazio, existe `I_L in C` que atinge o extremo esquerdo máximo `(j_lo, j_lo_c)` de `J` sob `<=_L`, e existe `I_R in C` que atinge o extremo direito mínimo `(j_hi, j_hi_c)` de `J` sob `<=_R`. Tomando `W+ = {I_L, I_R} ⊆ C` (`len(W+) = 1` se `I_L == I_R`, ou `2` se distintos): como `W+ ⊆ C`, tem-se `J ⊆ I_L ∩ I_R`, logo `I_L ∩ I_R != vazio`; simultaneamente, o extremo esquerdo de `I_L ∩ I_R` é `max_L(lo(I_L), lo(I_R)) = lo(I_L) = lo(J)` e o direito é `min_R(hi(I_L), hi(I_R)) = hi(I_R) = hi(J)`. Portanto **`I_L ∩ I_R == J ⊆ K`**. A recíproca é trivial tomando `C = W+`. Logo `E+` equivale exatamente a: **`∃ I_a, I_b in A_set (possivelmente iguais) : I_a ∩ I_b != vazio ∧ (I_a ∩ I_b) ⊆ K`**.
     - **Prova para `E-`, ramo (i) (equivalência em `len(W-) == 1` testemunha):** Seja `C ⊆ A_set` finito e não vazio com `J = Inter(C) != vazio` e `J ∩ K == vazio`. Como `J` e `K` são intervalos 1D não vazios e disjuntos, ou `J` está estritamente à esquerda de `K` (caso em que `I_R in C`, tendo o mesmo extremo direito de `J`, já satisfaz `I_R ∩ K == vazio`), ou `J` está estritamente à direita de `K` (caso em que `I_L in C`, tendo o mesmo extremo esquerdo de `J`, já satisfaz `I_L ∩ K == vazio`). Reciprocamente, `C = {I}` com `I ∩ K == vazio` satisfaz o ramo (i). Logo o ramo (i) de `E-` equivale exatamente a **`∃ I in A_set : I ∩ K == vazio`** (`len(W-) = 1`, caso particular de até 2 testemunhas).
     - **Algoritmo polinomial exato e complexidade demonstrada (sem enumeração exponencial `2^n`):**
       - Sejam `S_L = { I in A_set : lo(I) >=_L lo(K) }` e `S_R = { I in A_set : hi(I) <=_R hi(K) }` (computados em `O(n)`). Qualquer par `(I_a, I_b) in S_L x S_R` com `I_a ∩ I_b != vazio` satisfaz automaticamente `I_a ∩ I_b ⊆ K` (pois herda `lo >=_L lo(K)` de `I_a` e `hi <=_R hi(K)` de `I_b`), e reciprocamente todo par `(I_a, I_b)` com `I_a ∩ I_b != vazio` e `I_a ∩ I_b ⊆ K` tem um elemento em `S_L` e outro em `S_R`. Logo `E+` equivale a **`(Uniao(S_L)) ∩ (Uniao(S_R)) != vazio`**.
       - **Avaliação de `E+` em `O(n log n)`:** ordenam-se os `<= 4n` eventos de extremo de `S_L` e `S_R` por `(coordenada, prioridade)` na ordem `(-1) fim aberto x)`, `(0) início fechado [x`, verificação no ponto `x`, `(+1) fim fechado x]`, `(+2) início aberto (x`, verificação na vizinhança `(x, x+eps)` — uma única varredura linear (*1D sweep-line*) decide `E+` em `O(n log n)` comparações racionais exatas. *(Uma busca direta sobre `S_L x S_R` também é polinomial `O(n^2)` e produz resultado idêntico.)*
       - **Avaliação de `E-` em `O(n + m log m)`:** ramo (i) executa varredura linear `O(n)` testando `I ∩ K == vazio`; ramo (ii) ordena e funde os `m` intervalos de `N_set` em `O(m log m)` e verifica em `O(m)` se algum componente fundido cobre `K`.
       - **Complexidade total demonstrada por fatia `S`:** **`O(n log n + m log m)`** comparações racionais exatas (`n = len(A_set)`, `m = len(N_set)`).
     - **Proveniência determinística das testemunhas (`fde_witnesses`):** para preservar replay bit-a-bit (`EXP-I5a`), `positive_witness_claim_ids` registra: (1) se `S_L ∩ S_R != vazio`, `[min(claim_id em S_L ∩ S_R)]` (`len = 1`); (2) senão, se `E+ == True`, o par lexicograficamente mínimo `[id_a, id_b]` (`id_a < id_b`) com interseção não vazia e contida em `K` (`len = 2`); (3) se `E+ == False`, `[]`. Analogamente, `negative_witness_claim_ids` registra o menor `claim_id` de `I in A_set` disjunto de `K` (se ramo (i)) e/ou o subconjunto canônico mínimo de negações em `N_set` que cobrem `K` (se ramo (ii), ordenado por `claim_id`).
     - **Monotonicidade de suportes brutos vs. revisão legítima:** para uma fatia `S` e consulta `K` fixas, adicionar qualquer evidência elegível a `A_set` ou `N_set` é estritamente **monotônico** nos suportes brutos (`E+` e `E-` nunca deixam de valer; o valor FDE move-se apenas para cima no retículo de informação `N <i T, F <i B`), resolvendo integralmente os Contraexemplos 1A (`B`), 1B (`F`) e 1C (`B`). **Distinção essencial:** alterações legítimas que **removem** elegibilidade de evidências — retratação (`RETRACTED_BY_SOURCE`), comprometimento/revogação de `Source`, ativação de `UNDERCUTS` elegível (`U_ev`/`U_just`) ou `ROLLBACK_CHECKPOINT_SWITCH` — reduzem `A_set`/`N_set` entre épocas/revisões e podem legitimamente alterar o valor FDE de maneira não-monotônica (sem violar a monotonicidade do suporte bruto para um conjunto elegível fixo).
     - **Nota explícita sobre interação `AFFIRM + NEGATE`:** quando `AFFIRM([10,20])` e `NEGATE([15,25])` coexistem, `Feasible(S) = [10,15)` é consistente (`CONSISTENT_FEASIBLE_REGION`), enquanto a consulta `K = [10,15)` retorna `raw_fde_value = N` em v0.1 porque `E+` deriva exclusivamente de testemunhas afirmativas (não promovendo exclusão negativa a prova positiva).

### 4.3 Regra Completa de Agregação: `DecisionMaterialTuple` vs. `ProvenanceTuple` (`B6-R4`, `B4-R5`, `ACH-04`)
Para cada fatia elementar `S_i`, definem-se duas tuplas ortogonais:
- `DecisionMaterialTuple(S_i) = (raw_fde_value, decision_status, quarantine_state, slot_consistency_status, sorted(open_conflict_ids), canonical(feasible_region_exact))`. *(`MaterialTuple` permanece como alias retrocompatível de `DecisionMaterialTuple`.)*
- `ProvenanceTuple(S_i) = (sorted(active_claim_ids), sorted(active_evidence_ids), sorted(active_justification_ids), sorted(active_source_ids), canonical(evidence_state), canonical(fde_witnesses))`.

Regras normativas de coalescência e agregação em `QueryDecision`:
1. Fatias adjacentes só são coalescidas quando **ambas** as tuplas (`DecisionMaterialTuple` **e** `ProvenanceTuple`) forem 100% idênticas.
2. **`overall_decision_status`:** se `DecisionMaterialTuple` for idêntico em todas as fatias, assume `slices[0].decision_status`; se variar entre quaisquer duas fatias, assume **`"TEMPORALLY_SEGMENTED"`**.
3. **`overall_provenance_status` (enum fechado completo — `ACH-04`):**
   - **`"PROVENANCE_UNIFORM"`:** todas as fatias no intervalo consultado possuem exatamente o mesmo `ProvenanceTuple`.
   - **`"PROVENANCE_SEGMENTED"`:** `ProvenanceTuple` varia entre duas ou mais fatias (mesmo que `overall_decision_status` permaneça uniforme, ex.: `"SUSTAINED"`).
4. Portanto, `len(slices) >= 2` com `DecisionMaterialTuple` constante produz `overall_decision_status = slices[0].decision_status` e `overall_provenance_status = "PROVENANCE_SEGMENTED"`, preservando todas as subfatias sem apagar transições de `Claim`/`Evidence`/`Source`.

### 4.4 Tabela Normativa Total de `decision_status` por Fatia (`ACH-06`)
Para toda fatia `S` avaliada sem modelo de identificabilidade `M` anexado, `decision_status` é função determinística total da primeira regra satisfeita na ordem estrita de precedência abaixo:

| Ordem | Condição sobre a Fatia `S` | `decision_status` Resultante | Justificativa Formal |
|---:|---|---|---|
| **1** | `raw_fde_value == B` **OU** `len(open_conflict_ids) > 0` **OU** `slot_consistency_status in {CONFLICTING_VALUES, DOMAIN_EXHAUSTED_BY_NEGATIONS, CONFLICTING_AFFIRM_INTERVALS, CONFLICTING_INTERVAL_NEGATION}` | **`ABSTAINED_UNRESOLVED_CONFLICT`** | Conflito aberto no nível proposicional ou de slot (ex.: `DOMAIN_EXHAUSTED_BY_NEGATIONS` ou `CONFLICTING_AFFIRM_INTERVALS`) sempre prevalece, bloqueando decisão unilateral e impedindo explosão lógica. |
| **2** | Não satisfaz (1) **E** `raw_fde_value == T` | **`SUSTAINED`** | Suporte positivo elegível sem refutação e sem conflito aberto no slot. |
| **3** | Não satisfaz (1) **E** `raw_fde_value == F` | **`CONTESTED`** | Refutação negativa elegível sem suporte positivo e sem conflito aberto no slot (inclui `REFUTED_ONLY` / `NEGATIONS_ONLY` consistentes). |
| **4** | Não satisfaz (1)–(3) (`raw_fde_value == N`) **E** `quarantine_state == UNVERIFIED_PROPOSAL` | **`QUARANTINED_PROPOSAL`** | Sem evidência elegível no slot/proposição, porém há proposta neural/adaptada em quarentena cobrindo `S`. |
| **5** | Não satisfaz (1)–(4) (`raw_fde_value == N` **E** `quarantine_state == NONE`) | **`ABSTAINED_INSUFFICIENT_EVIDENCE`** | Ausência total de evidência elegível e de proposta em quarentena na fatia `S`. |

*(Quando um modelo formal de observação `M` é anexado à consulta, aplicam-se os 4 estados da Seção 5: `SUSTAINED`, `ABSTAINED_UNIDENTIFIABLE`, `ABSTAINED_UNRESOLVED_CONFLICT` por `MODEL_OBSERVATION_CONFLICT` ou `ABSTAINED_IDENTIFIABILITY_UNPROVEN`.)*

---

## 5. Regra Exata de Identificabilidade Finita e Enumeração Canônica (`B2-R4`, `B5-R5`, `ACH-07`, `ACH-12`)

Dado `M = (model_id, model_version, H_admissible, admissibility_basis, O_space, f_obs, g_query, max_hypotheses)` e observação completa verificada `O_obs`:
- **Restrição estrita de domínio em v0.1:** `H_admissible` deve ser **finito e explicitamente enumerável**; qualquer modelo com domínio infinito ou que exija solver simbólico geral é rejeitado com **`THOTH-ERR-SCHEMA-400` (`UNBOUNDED_HYPOTHESIS_DOMAIN_UNSUPPORTED_IN_V01`)**.
- **Ordem canônica determinística (`ACH-07`):** a enumeração de `H_admissible` deve percorrer as hipóteses em **ordem canônica estritamente determinística** (ordem lexicográfica da representação canônica RFC 8785 ou da tupla ordenada de parâmetros da hipótese), garantindo que as testemunhas retornadas e o comportamento sob `max_hypotheses` sejam 100% reproduzíveis bit-a-bit em `EXP-I5a`.
- **Orçamento e contadores separados (`ACH-07`):** `max_hypotheses` é inteiro positivo obrigatório definido antes da consulta. O motor registra obrigatoriamente `enumeration_complete: bool`, `evaluated_hypothesis_count: int`, `observed_consistent_count: int` e `observed_distinct_answer_count: int`; os campos de total global `total_consistent_hypothesis_count` e `total_distinct_query_answer_count` contêm inteiros exatos **somente quando `enumeration_complete == true`**, sendo obrigatoriamente **`null`** quando `enumeration_complete == false`.
- **Regras de decisão (4 saídas exaustivas):**
  1. Se duas respostas distintas forem encontradas durante a enumeração (`observed_distinct_answer_count >= 2`) -> retorna **`ABSTAINED_UNIDENTIFIABLE`** com o primeiro par canônico de testemunhas divergentes `(h1, h2)` (parada antecipada válida e matematicamente sã, pois não-identificabilidade é existencial).
  2. Se `enumeration_complete == true` e `total_consistent_hypothesis_count == 0` -> retorna **`ABSTAINED_UNRESOLVED_CONFLICT`** (`MODEL_OBSERVATION_CONFLICT`).
  3. Se `enumeration_complete == true` e `total_distinct_query_answer_count == 1` -> **`query_target` é identificável**, retornando **`SUSTAINED`** com o valor único.
  4. Se `max_hypotheses` for atingido antes de completar a enumeração (`enumeration_complete == false`) com `observed_distinct_answer_count < 2` -> retorna **`ABSTAINED_IDENTIFIABILITY_UNPROVEN`** (proibido inferir identificabilidade ou conflito a partir de busca incompleta).
- **Exemplo canônico finito:** `H_admissible = {(x, y) in Z+ x Z+ : 1 <= x <= 9, 1 <= y <= 9}` (81 hipóteses em ordem lexicográfica `(1,1), (1,2), ..., (9,9)`), `O_obs = {x + y = 10}` (9 hipóteses consistentes): `query_target = "x"` -> `ABSTAINED_UNIDENTIFIABLE` (primeiras testemunhas canônicas `(1,9)` e `(2,8)` sob parada antecipada, ou testemunhas explicitamente enumeradas); `query_target = "2*(x + y)"` -> `SUSTAINED` (`20`, com `enumeration_complete == true`).

---

## 6. Linhagem vs. Cadeia Global, RFC 8785 Verdadeiro (`S1-R4`) e Concorrência SQLite (`ACH-03`)

1. **Separação de vínculos no `event_log`:** linha gênese `event_seq = 0` (`parent_event_seq = NULL`, `prev_global_event_sha256 = "GENESIS_ZERO_ANCHOR"`); todo `event_seq >= 1` possui `parent_event_seq INTEGER NOT NULL REFERENCES event_log(event_seq)` com `CHECK (parent_event_seq < event_seq)` (linhagem de estado `ActivePath`), `prev_global_event_sha256` apontando **sempre** para `event_seq - 1` (cadeia global de auditoria) e `parent_state_event_sha256` apontando para `parent_event_seq`.
2. **Separação estrita entre Normalização NFC e RFC 8785 (JCS):**
   - **Etapa 1 (`thoth-norm-v1`):** normalização de entrada Unicode NFC aplicada explicitamente **antes** da serialização (com rejeição `QUALIFIER_KEY_COLLISION_AFTER_NORM` em colisões de chaves — `ACH-08`), nunca atribuída ao RFC 8785.
   - **Etapa 2 (Canonicalização RFC 8785 / JCS):** biblioteca/implementação estritamente conforme ao RFC 8785 (ordenação de chaves por unidades de código **UTF-16** e formatação numérica **ECMAScript**, incluindo `-0 -> 0`). **Proibido usar `json.dumps(sort_keys=True)` isoladamente.** Só habilitada após aprovação nos vetores oficiais RFC 8785 Apêndice B e vetores independentes em `M1` (`EXP-C8a`).
3. **Serialização concorrente (`ACH-03`) e backup WAL:** transação atômica `BEGIN IMMEDIATE` com `PRAGMA foreign_keys = ON`, `PRAGMA synchronous = FULL`, `PRAGMA busy_timeout = 5000`. A verificação de igualdade de `observed_head_event_seq` / `observed_head_event_sha256` (falhando com `THOTH-ERR-CONFLICT-409` / `STALE_OBSERVED_HEAD` em divergência) aplica-se **somente a operações novas**; replays idempotentes autenticados (com `semantic_write_permitted == true` validado antes da transação) consultam primeiro `used_attestation_nonces` e `idempotency_ledger` dentro de `BEGIN IMMEDIATE` e retornam o recibo armazenado sem nova mutação (`CONTRACTS v0.7` §2.2). SQLite ativo exclusivamente em disco local; backups via `sqlite3.Connection.backup()` ou `PRAGMA wal_checkpoint(TRUNCATE)` + fechamento limpo + teste real de restauração (`EXP-C8b`); política `P-EPI-01` obrigatória antes de persistir conversas reais na Memória Episódica.
