# THOTH_COGNITIVE_DESIGN_v0.5 — Especificação Formal Fechada do Núcleo Cognitivo e Memória (Resolução de B1-R4 a B7-R4 e S1-R4)

**Projeto:** THOTH.ai  
**Componente:** Pilar B — `THOTH COGNITIVE` + Camada `MEMORY`  
**Versão:** 0.5 (Revisão REV5 pós-Auditoria Independente da REV4 — **não aprovada; zero código implementado**)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV5/THOTH_COGNITIVE_DESIGN_v0.5.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/` (v0.1), `_WORKCOPY_MISSAO_01_REV2/` (v0.2), `_WORKCOPY_MISSAO_01_REV3/` (v0.3) e `_WORKCOPY_MISSAO_01_REV4/` (v0.4) `(FATO DA PASTA)`

> **Esclarecimento científico:** composição modular de engenharia sobre formalismos clássicos estabelecidos (Belnap–Dunn FDE, álgebra exata de intervalos racionais, grafos positivos de justificativas e log append-only com DAG de linhagem). Não constitui nova lógica matemática nem alega inteligência geral `(PROPOSTA)`.

---

## 1. Registro de Alterações (`v0.4` → `v0.5` / REV5 — Fechamento de B1-R4 a B7-R4 e S1-R4)

| Bloqueador REV4 | Solução Formal Aplicada em `v0.5` |
|---|---|
| **B1-R4 (Intervalos pontuais `[t,t]`)** | **Opção A adotada:** proibidos escopos e `query_interval` de duração zero no v0.1. Exigido estritamente `valid_from < valid_to` (quando `valid_to != null`) e `start_utc < end_utc` (`THOTH-ERR-SCHEMA-400` / `INVALID_TEMPORAL_INTERVAL`). `InstantQuery` fora de v0.1. |
| **B2-R4 (Controle negativo `EXP-C6c`)** | Removido `z` não restringido do exemplo `x + y = 10`; formalizada a condição exata sobre o conjunto completo `H_cons = { h in H_admissible : f_obs(h) == O_obs }` e `Ans = { g_query(h) : h in H_cons }`: identificável se e somente se `len(Ans) == 1`; `ABSTAINED_UNIDENTIFIABLE` se e somente se `len(Ans) >= 2`. |
| **B3-R4 (`UNDERCUTS` em `Justification`)** | Definidas formalmente `U_just(j, S)`, `premises_satisfied(j, S)` (`AND` entre premissas internas), `effective_justification_status(j, S)` e a regra de combinação `OR` entre justificativas alternativas independentes na fatia `S`. |
| **B4-R4 (`stance x polarity` + elegibilidade)** | Especificada tabela normativa completa `Evidence.stance x Claim.polarity -> E+ / E-` (tratando com rigor `CONTESTS + NEGATE` em domínios bivalentes vs. multivalorados) e pré-filtro explícito exigindo `Claim.quarantine_state == NONE` e `Claim.lifecycle_status == ACTIVE` além da validação de `Source`. |
| **B5-R4 (`proposition_key` + temporalidade de status)** | Especificado algoritmo versionado `propkey-v1` na Seção 2.3 (`pk1:` + SHA-256 sobre JCS estruturado, imune a colisão por delimitador), corrigidas referências de seção e definido explicitamente que `Source.status` e `RETRACTED_BY_SOURCE` são invalidações globais retroativas em v0.1 (sem fronteira oculta fora de `B`). |
| **B6-R4 (Agregação `TEMPORALLY_SEGMENTED`)** | Definido `MaterialTuple(S_i) = (raw_fde_value, decision_status, quarantine_state, slot_consistency_status, sorted(open_conflict_ids), canonical(feasible_region_exact))`; variação de **qualquer** campo material aciona `TEMPORALLY_SEGMENTED` (jamais colapsa diferenças). |
| **B7-R4 (`Feasible(S)` exato e domínio)** | Especificada aritmética racional exata (`fractions.Fraction`), universo `U_pred` por predicado, intervalos abertos/fechados `(low, low_closed, high, high_closed)`, identidades de interseção/união vazias (`Intersecao(vazio) = U_pred`, `Uniao(vazio) = vazio`) e 6 estados exaustivos de `slot_consistency_status`. |
| **S1-R4 (RFC 8785 real + NFC separado)** | Separadas explicitamente a etapa de entrada `thoth-norm-v1` (Unicode NFC) da canonicalização **RFC 8785 (JCS)** conforme (ordenação UTF-16 e serialização numérica ECMAScript — vedado `json.dumps(sort_keys=True)` isolado), exigindo aprovação em vetores oficiais RFC 8785 Apêndice B antes de declarar pronta para hash/assinatura. |

---

## 2. Esquema Canônico Unificado (`Scope`, `Proposition`, `propkey-v1`, `PropositionSlice` e 7 Entidades)

### 2.1 Tipo Único `Scope` — Intervalos Semiabertos Estritamente Positivos (`B1-R4`)
```json
{
  "domain": "planta_piloto",
  "qualifiers": {},
  "valid_from": "2026-12-07T18:00:00.000Z",
  "valid_to": "2026-12-07T20:00:00.000Z"
}
```
- **Invariante temporal obrigatório (`B1-R4`):** todo `Scope` (em `Claim.scope`, `Evidence.scope`, `Justification.scope`, `ClaimCandidate.scope`) e todo `query_interval` representa um intervalo semiaberto não vazio `[start, end)` com **`valid_from < valid_to`** (quando `valid_to != null`; `valid_to == null` representa `+infinito`), com duração mínima `>= 1 ms`.
- Qualquer entrada com `valid_from >= valid_to` (inclusive `valid_from == valid_to`, intervalo pontual `[t, t]`) ou `query_interval.start_utc >= query_interval.end_utc` é **rejeitada deterministicamente com `THOTH-ERR-SCHEMA-400` (`INVALID_TEMPORAL_INTERVAL`)**. Eventos discretos são modelados por uma janela positiva explícita `[t, t + delta)`. `InstantQuery` não é suportada em v0.1.

### 2.2 Entidades Persistentes e Projeções Temporais

```mermaid
erDiagram
    PROPOSITION ||--o{ CLAIM : "agrupa_slot_ou_proposicao"
    PROPOSITION ||--o{ PROPOSITION_SLICE : "projeta_por_fatia_S"
    PROPOSITION ||--o{ CONFLICT : "registra_overlap_interval"
    SOURCE ||--o{ CLAIM : "origina"
    SOURCE ||--o{ EVIDENCE : "fundamenta"
    CLAIM ||--o{ EVIDENCE : "SUPPORTS_ou_CONTESTS"
    EVIDENCE ||--o{ EVIDENCE : "UNDERCUTS_1_nivel"
    JUSTIFICATION ||--o{ EVIDENCE : "UNDERCUTS_U_just"
    CLAIM ||--o{ JUSTIFICATION : "conclui"
    INFERENCE ||--|| JUSTIFICATION : "produz"
```

1. **`Proposition` (identidade atemporal — SEM `raw_fde_value` global):** `proposition_key` (PK gerada por `propkey-v1`, Seção 2.3), `subject_id`, `predicate_id`, `value_domain_type` (`BOOLEAN`, `EXCLUSIVE_ENUM`, `NUMERIC_INTERVAL`, `FREE_TEXT`), `timeless_scope` (`{domain, qualifiers}`).
2. **`PropositionSlice` (projeção temporal por fatia elementar `S = [seg_start, seg_end)` com `seg_start < seg_end`):** chave `(proposition_key, target_query_spec_hash, seg_start, seg_end, head_event_seq)`; campos `target_query_spec`, `raw_fde_value in {T, F, B, N}`, `evidence_state`, `quarantine_state`, `slot_consistency_status`, `feasible_region_exact` *(lista canônica de intervalos racionais exatos em `NUMERIC_INTERVAL`; `null` nos demais domínios)*, `decision_status`, `open_conflict_ids[]`, `active_claim_ids[]`, `preferred_hypothesis = null` (v0.1).
3. **`Source`:** `source_id`, `source_type`, `name`, `author_or_org`, `uri_or_location`, `acquired_at_utc`, `license_spdx`, `content_sha256`, `independence_group_id`, `reliability_tier`, `status` (`ACTIVE`, `COMPROMISED`, `REVOKED`).
4. **`Claim`:** `claim_id`, `proposition_key`, `polarity` (`AFFIRM`, `NEGATE`), `object_value`, `normalized_value_json`, **`scope` (`Scope`)**, `origin_source_id`, `origin_type`, **`quarantine_state`** (`NONE`, `UNVERIFIED_PROPOSAL`), **`lifecycle_status`** (`ACTIVE`, `SUPERSEDED`, `RETRACTED`), `event_seq_created`, `event_seq_updated`.
5. **`Evidence`:** `evidence_id`, `source_id`, `stance` (`SUPPORTS`, `CONTESTS`, `UNDERCUTS`), `claim_id`, `target_evidence_id`, `target_justification_id`, `evidence_kind`, `strength_class`, **`scope` (`Scope`)**, `method`, `excerpt_or_payload_hash`, `rationale`, **`intrinsic_status`** (`ASSERTED_ACTIVE`, `RETRACTED_BY_SOURCE`), `created_at_utc`. *(Sem `effective_status` escalar.)*
6. **`Inference`:** `inference_id`, `rule_id`, `rule_version`, `input_premises[]`, `derived_scope` (`Scope`), `output_claim_id`, `executed_at_utc`, `request_id`, `status`.
7. **`Justification`:** `justification_id`, `target_claim_id`, `target_proposition_key`, `inference_id`, `in_premises[]` (pares `{proposition_key, target_query_spec, required_polarity}` — somente positivos no v0.1), **`scope` (`Scope`)**, `evidence_ids[]`, `rule_id`, `rule_version`, **`intrinsic_status`** (`ASSERTED_ACTIVE`, `RETRACTED_BY_RULE_REVOCATION`). *(Sem `is_valid` escalar; validade projetada por fatia `S` via `effective_justification_status(j, S)`.)*
8. **`Conflict`:** `conflict_id`, `proposition_key`, `conflicting_claim_ids[]`, `conflict_type` (`DIRECT_POLARITY`, `EXCLUSIVE_VALUE_MISMATCH`, `DISJOINT_NUMERIC_INTERVAL`, `INTERVAL_NEGATION_CONTRADICTION`), `overlap_interval` (`{start_utc, end_utc}` com `start_utc < end_utc`), `status` (`OPEN`, `RESOLVED_BY_INVALIDATION`), `opened_at_event_seq`, `resolved_at_event_seq`, `resolution_revision_event_id`.
9. **`RevisionEvent`:** definido na Seção 6 (`event_log` com gênese `0`, `parent_event_seq` FK e `prev_global_event_sha256`).

### 2.3 Algoritmo Canônico Versionado `propkey-v1` e Semântica Temporal de Status (`B5-R4`)
1. **Pré-normalização de entrada (`thoth-norm-v1` — etapa explícita separada do RFC 8785):** aplicar Unicode `NFC` e remover espaços nas extremidades em todas as strings; converter `domain`, `predicate_id` e chaves de `qualifiers` para minúsculas (`casefold`); preservar maiúsculas/minúsculas em `subject_id`; em `FREE_TEXT`, aplicar `casefold` e colapsar sequências de espaços em um único espaço ASCII.
2. **Objeto estruturado `K` (imune a colisão por delimitador — nunca concatenar strings com separadores!):**
   - `BOOLEAN`, `EXCLUSIVE_ENUM`, `NUMERIC_INTERVAL`: `K = {"v": 1, "domain_type": dt, "subject_id": s, "predicate_id": p, "domain": d, "qualifiers": q_norm}`.
   - `FREE_TEXT`: `K = {"v": 1, "domain_type": "FREE_TEXT", "subject_id": s, "predicate_id": p, "canonical_text": txt_norm, "domain": d, "qualifiers": q_norm}`.
3. **Chave final:** `proposition_key = "pk1:" + hex(sha256(RFC8785_JCS_UTF8(K)))`.
4. **Semântica temporal de `Source.status` e `RETRACTED_BY_SOURCE` em v0.1 (`B5-R4`):**
   - Alterações de `Source.status` para `COMPROMISED`/`REVOKED` e alterações de `Evidence.intrinsic_status` para `RETRACTED_BY_SOURCE` (ou `Justification.intrinsic_status = RETRACTED_BY_RULE_REVOCATION`) são **invalidações globais retroativas em todo o eixo temporal** no v0.1 (sem timestamp `effective_at` separado).
   - Invalidação restrita a um subperíodo `[a, b)` é modelada exclusivamente via `Evidence(stance = UNDERCUTS)` com `Scope(valid_from = a, valid_to = b)`.
   - Consequentemente, **nenhum limite temporal oculto existe fora do conjunto de partição `B`** definido na Seção 3.1.

---

## 3. Particionamento Temporal e Projeções Simétricas `U_ev(e, S)` e `U_just(j, S)` (`B1-R4`, `B3-R4`)

### 3.1 Particionamento Elementar Garantido Não Vazio
Dada `query_interval = [q_start, q_end)` com `q_start < q_end`:
1. Coleta-se o conjunto finito `B` composto por `{q_start, q_end}` unido a todos os extremos `valid_from` e `valid_to` (quando `!= null`) situados estritamente em `(q_start, q_end)` de: todas as `Claim.scope`, todas as `Evidence.scope` (`SUPPORTS`, `CONTESTS`, `UNDERCUTS`) e todas as `Justification.scope` associadas ao subgrafo de `proposition_key`.
2. Ordena-se `B` sem duplicatas: `t_0 < t_1 < ... < t_m` (com `m >= 1` sempre garantido porque `q_start < q_end`). Cada fatia elementar é `S_i = [t_{i-1}, t_i)` com `t_{i-1} < t_i`.
3. `covers(scope, S_i)` é `TRUE` se e somente se `scope.valid_from <= t_{i-1}` e (`scope.valid_to == null` ou `t_i <= scope.valid_to`).

### 3.2 Projeção de Evidência `effective_status(e, S)` (`U_ev`)
Para `Evidence e` e fatia `S`:
- Se `not covers(e.scope, S)` -> `NOT_IN_SCOPE`.
- Senão, se `e.intrinsic_status == RETRACTED_BY_SOURCE` -> `RETRACTED`.
- Senão, se `Source[e.source_id].status != ACTIVE` -> `SOURCE_INVALIDATED`.
- Senão, calcula-se:
  `U_ev(e, S) = { u : u.stance == UNDERCUTS, u.target_evidence_id == e.evidence_id, u.intrinsic_status == ASSERTED_ACTIVE, Source[u.source_id].status == ACTIVE, u.scope.domain == e.scope.domain, u.scope.qualifiers == e.scope.qualifiers, covers(u.scope, S) }`.
- Se `U_ev(e, S)` não é vazio -> `EFFECTIVE_UNDERCUT`; senão -> **`EFFECTIVE_ACTIVE`** (reativação automática em `S` quando todos os undercutters em `U_ev(e, S)` caem por retratação ou fonte comprometida!).

### 3.3 Projeção Formal de Justificativa `effective_justification_status(j, S)` (`U_just` + AND/OR — `B3-R4`)
Para `Justification j` e fatia `S`:
1. **Undercutters ativos da justificativa em `S`:**
   `U_just(j, S) = { u : u.stance == UNDERCUTS, u.target_justification_id == j.justification_id, u.intrinsic_status == ASSERTED_ACTIVE, Source[u.source_id].status == ACTIVE, u.scope.domain == j.scope.domain, u.scope.qualifiers == j.scope.qualifiers, covers(u.scope, S) }`.
   *(Proibido `UNDERCUTS` sobre `UNDERCUTS` no v0.1: `THOTH-ERR-SCHEMA-400` / `NESTED_UNDERCUT_UNSUPPORTED_IN_V01`.)*
2. **Combinação `AND` das premissas internas de `j` em `S` (`premises_satisfied(j, S)`):**
   `TRUE` se e somente se `len(j.in_premises) >= 1` (proibida justificativa com lista vazia de premissas: `THOTH-ERR-SCHEMA-400`) **E** para **TODAS** as premissas `(prop_i, target_i, pol_i)` em `j.in_premises`: a fatia `PropositionSlice(prop_i, target_i, S)` está fundamentada (folha base ou justificativa válida em iteração anterior do ponto fixo), possui `quarantine_state == NONE`, `open_conflict_ids == []` e `raw_fde_value == (T se pol_i == AFFIRM; F se pol_i == NEGATE)`.
3. **Estado projetado `effective_justification_status(j, S)`:**
   - Se `not covers(j.scope, S)` -> `NOT_IN_SCOPE`.
   - Senão, se `j.intrinsic_status != ASSERTED_ACTIVE` -> `RETRACTED`.
   - Senão, se `U_just(j, S)` não é vazio -> **`EFFECTIVE_UNDERCUT`** *(reativa automaticamente em `S` se todos os `u in U_just(j, S)` forem retirados ou suas fontes invalidadas, desde que `premises_satisfied(j, S)` continue `TRUE`)*.
   - Senão, se `not premises_satisfied(j, S)` -> `PREMISES_UNSATISFIED`.
   - Senão -> **`EFFECTIVE_VALID`**.
4. **Combinação `OR` entre justificativas alternativas independentes:** uma `Claim` derivada `c` (com `c.quarantine_state == NONE` e `c.lifecycle_status == ACTIVE`) recebe suporte derivado na fatia `S` se e somente se **existir ao menos uma** `Justification j` concluindo `c` com `effective_justification_status(j, S) == EFFECTIVE_VALID` (avaliado dentro do ponto fixo mínimo bottom-up em `S`, de complexidade `O(V + E)` restrita ao núcleo positivo).

---

## 4. Ponte Normativa `stance x polarity`, `Feasible(S)` Exato e Agregação `MaterialTuple` (`B4-R4`, `B6-R4`, `B7-R4`)

### 4.1 Pré-Filtro de Elegibilidade e Tabela `Evidence.stance x Claim.polarity` (`B4-R4`)
Nenhuma afirmação ou evidência contribui para `E+` ou `E-` na fatia `S` sem satisfazer **TODAS** as condições de elegibilidade:
- **Elegibilidade de `Claim c`:** `c.quarantine_state == NONE` **E** `c.lifecycle_status == ACTIVE` **E** `covers(c.scope, S)`. *(Verificação obrigatória e independente do `reliability_tier` da `Source`!)*
- **Elegibilidade de `Evidence e` direta:** `e.stance in {SUPPORTS, CONTESTS}` **E** `effective_status(e, S) == EFFECTIVE_ACTIVE` **E** `Source[e.source_id].status == ACTIVE` **E** `Source[e.source_id].reliability_tier != TIER_0_PROPOSAL_QUARANTINE`.
- **Elegibilidade de `Justification j` derivada:** `effective_justification_status(j, S) == EFFECTIVE_VALID` (atua como `SUPPORTS` para sua `Claim` alvo `c` elegível).

**Tabela normativa de mapeamento `Evidence.stance x Claim.polarity` → Asserção Efetiva:**

| `Evidence.stance` | `Claim.polarity` | Domínios `BOOLEAN` e `FREE_TEXT` | Domínios `EXCLUSIVE_ENUM` e `NUMERIC_INTERVAL` |
|---|---|---|---|
| `SUPPORTS` | `AFFIRM` | Asserção efetiva **`AFFIRM(v)`** (`E+` em `BOOLEAN`/`FREE_TEXT`) | Asserção efetiva **`AFFIRM(v)`** (entra na tabela de domínio 4.2) |
| `SUPPORTS` | `NEGATE` | Asserção efetiva **`NEGATE(v)`** (`E-` em `BOOLEAN`/`FREE_TEXT`) | Asserção efetiva **`NEGATE(v)`** (entra na tabela de domínio 4.2) |
| `CONTESTS` | `AFFIRM` | Asserção efetiva **`NEGATE(v)`** (`E-` em `BOOLEAN`/`FREE_TEXT`) | Asserção efetiva **`NEGATE(v)`** (entra na tabela de domínio 4.2) |
| `CONTESTS` | `NEGATE` | Asserção efetiva **`AFFIRM(v)`** (`E+` — bivalente) | **Proibido gerar `AFFIRM(v)` implícito** (rejeitado em v0.1 com `THOTH-ERR-SCHEMA-400`: em domínios multivalorados, contestar `NEGATE(v)` exige `UNDERCUTS` na evidência contrária ou `AFFIRM(v)` explícito) |
| `UNDERCUTS` | *(qualquer)* | **Nunca entra diretamente em `E+` ou `E-`** (atua só via `U_ev`/`U_just`) | **Nunca entra diretamente em `E+` ou `E-`** (atua só via `U_ev`/`U_just`) |

### 4.2 Mapeamento de Asserções Efetivas para `E+(Q_target, S)` / `E-(Q_target, S)` e Álgebra Exata de `Feasible(S)` (`B7-R4`)

1. **`BOOLEAN` (`Q_target: pred(subj) == true`):** `Claim.object_value` é canonicalizado para `true` e a negação é expressa exclusivamente via `Claim.polarity == NEGATE` (rejeitando `NEGATE(false)` com `THOTH-ERR-SCHEMA-400` para eliminar ambiguidade de dupla negação); efetiva `AFFIRM(true)` -> `E+`; efetiva `NEGATE(true)` -> `E-`.
2. **`FREE_TEXT` (`Q_target: text_equals(txt_norm)`):** efetiva `AFFIRM(txt_norm)` -> `E+`; efetiva `NEGATE(txt_norm)` -> `E-`.
3. **`EXCLUSIVE_ENUM` (`Q_target: slot == v_target`):**
   - Efetiva `AFFIRM(v_target)` -> `E+`; efetiva `NEGATE(v_target)` -> `E-`; efetiva `AFFIRM(v_other)` (`v_other != v_target`) -> `E-` (exclusividade funcional); `NEGATE(v_other)` -> nem `E+` nem `E-`.
   - `slot_consistency_status`: `UNASSIGNED`, `REFUTED_ONLY`, `CONSISTENT_UNIQUE` ou `CONFLICTING_VALUES` (`Conflict(EXCLUSIVE_VALUE_MISMATCH)`).
4. **`NUMERIC_INTERVAL` (`Q_target: value_in(K)` em unidade SI canônica — `B7-R4`):**
   - **Aritmética exata obrigatória:** todos os extremos, tolerâncias e fatores de conversão SI (`y = a*x + b`, ex.: `K = C + 27315/100`) são manipulados em **números racionais exatos (`fractions.Fraction`)** — zero ponto flutuante binário em interseções/subtrações! Serialização decimal de exibição arredonda com `ROUND_HALF_EVEN` apenas na apresentação, preservando representação racional/decimal exata no cálculo e hash.
   - **Universo explícito `U_pred`:** cada predicado declara seu universo físico no registro procedural (ex.: `temperatura: [0, +inf) K`; valores fora de `U_pred` são rejeitados com `THOTH-ERR-SCHEMA-400` / `OUT_OF_PHYSICAL_DOMAIN`).
   - **Representação de intervalo elementar:** 4-tupla `(low, low_closed: bool, high, high_closed: bool)` (extremos `-inf`/`+inf` sempre `closed = false`); não vazio se e somente se `low < high` ou (`low == high` e `low_closed` e `high_closed`). Subtrair `[15, 25]` de `[10, 20]` produz exatamente `(10, true, 15, false)`, i.e., `[10, 15)`.
   - **Identidades de fronteira:** `Intersecao(vazio) = U_pred`; `Uniao(vazio) = vazio`. Sejam `A_set` os intervalos efetivos `AFFIRM(I_a)` e `N_set` os intervalos efetivos `NEGATE(J_b)` em `S`: `Aff_Inter(S) = Intersecao({U_pred} uniao A_set)` e **`Feasible(S) = Aff_Inter(S) \ Uniao(N_set)`** (lista canônica ordenada de intervalos elementares disjuntos não vazios).
   - **Contribuição FDE para `Q_target: value_in(K)`:** `AFFIRM(I)` entra em `E+` se e somente se `I` é subconjunto de `K` (incluindo extremos); `AFFIRM(I)` entra em `E-` se e somente se `I intersect K == vazio` *(sobreposição parcial estrita — `I intersect K != vazio` e `I` não contido em `K` — não entra em `E+` nem em `E-`)*; `NEGATE(J)` entra em `E-` se e somente se `K` é subconjunto de `J`.
   - **Enumeração exaustiva dos 6 estados de `slot_consistency_status` (`NUMERIC_INTERVAL`):**
     1. `A_set == vazio` e `N_set == vazio` -> **`UNASSIGNED`** (`Feasible(S) = U_pred`).
     2. `A_set == vazio` e `N_set != vazio` e `Feasible(S) != vazio` -> **`NEGATIONS_ONLY`** (`Feasible(S) = U_pred \ Uniao(N_set)`).
     3. `A_set == vazio` e `N_set != vazio` e `Feasible(S) == vazio` -> **`DOMAIN_EXHAUSTED_BY_NEGATIONS`** (`Conflict(INTERVAL_NEGATION_CONTRADICTION)`).
     4. `A_set != vazio` e `Aff_Inter(S) == vazio` -> **`CONFLICTING_AFFIRM_INTERVALS`** (`Conflict(DISJOINT_NUMERIC_INTERVAL)`).
     5. `A_set != vazio` e `Aff_Inter(S) != vazio` e `Feasible(S) == vazio` -> **`CONFLICTING_INTERVAL_NEGATION`** (`Conflict(INTERVAL_NEGATION_CONTRADICTION)`).
     6. `A_set != vazio` e `Feasible(S) != vazio` -> **`CONSISTENT_FEASIBLE_REGION`** (sem conflito).

### 4.3 Regra Completa de Agregação `TEMPORALLY_SEGMENTED` (`B6-R4`)
Para cada fatia elementar `S_i`, define-se a tupla material completa:
`MaterialTuple(S_i) = (raw_fde_value, decision_status, quarantine_state, slot_consistency_status, sorted(open_conflict_ids), canonical(feasible_region_exact))`.
- Fatias adjacentes com `MaterialTuple` 100% idêntico são coalescidas em uma única fatia maximal contígua.
- Se restar **exatamente 1 fatia** (`len(slices) == 1`): `overall_decision_status = slices[0].decision_status`.
- Se restarem **2 ou mais fatias** (`len(slices) >= 2` — variação de **qualquer** campo de `MaterialTuple`, mesmo com `raw_fde_value` constante!): **`overall_decision_status = "TEMPORALLY_SEGMENTED"`**, preservando todas as fatias em `slices[]` sem colapsar diferenças.

---

## 5. Regra Exata de Identificabilidade sobre `H_cons` (`B2-R4`)

Dado `M = (model_id, model_version, H_admissible, admissibility_basis, O_space, f_obs, g_query)` e observação completa verificada `O_obs`:
- Define-se o conjunto completo de hipóteses admissíveis compatíveis com `O_obs`: `H_cons = { h in H_admissible : f_obs(h) == O_obs }` e o conjunto de respostas induzidas para `query_target`: `Ans = { g_query(h) : h in H_cons }`.
- Se `len(H_cons) == 0` -> inconsistência entre modelo e observações (`MODEL_OBSERVATION_CONFLICT` -> `ABSTAINED_UNRESOLVED_CONFLICT`).
- Se `len(Ans) == 1` -> **`query_target` É IDENTIFICÁVEL** sob `M` (retorna o valor único `a in Ans` como `SUSTAINED` sob `M`, mesmo que outros parâmetros de `h` variem em `H_cons`!).
- Se `len(Ans) >= 2` -> **`ABSTAINED_UNIDENTIFIABLE`**, apresentando duas testemunhas `h1, h2 in H_cons` com `g_query(h1) != g_query(h2)` e a observação discriminante ausente.
- **Exemplo canônico fechado (sem `z` solto):** `H_admissible = { (x, y) in Z+ x Z+ }`, `f_obs(x, y) = {x + y}`, `O_obs = {x + y = 10}` -> `H_cons = { (1,9), (2,8), ..., (9,1) }` (`len(H_cons) = 9`):
  - `query_target = "x"` -> `Ans = {1..9}` (`len(Ans) = 9 >= 2`) -> **`ABSTAINED_UNIDENTIFIABLE`** (testemunhas `(4,6)` e `(5,5)`).
  - `query_target = "2*(x + y)"` -> `Ans = {20}` (`len(Ans) = 1` sobre todas as 9 hipóteses!) -> **IDENTIFICÁVEL (`SUSTAINED`, valor `20`)**.
  - *(Caso opcional com 3ª variável `z`: `O_obs = {x + y = 10, z = 1}` restringe explicitamente `z = 1` em todo `H_cons`, garantindo `Ans(z) = {1}`.)*

---

## 6. Linhagem vs. Cadeia Global, RFC 8785 Verdadeiro (`S1-R4`) e Concorrência SQLite

1. **Separação de vínculos no `event_log`:** linha gênese `event_seq = 0` (`parent_event_seq = NULL`, `prev_global_event_sha256 = "GENESIS_ZERO_ANCHOR"`); todo `event_seq >= 1` possui `parent_event_seq INTEGER NOT NULL REFERENCES event_log(event_seq)` com `CHECK (parent_event_seq < event_seq)` (linhagem de estado `ActivePath`), `prev_global_event_sha256` apontando **sempre** para `event_seq - 1` (cadeia global de auditoria) e `parent_state_event_sha256` apontando para `parent_event_seq`.
2. **Separação estrita entre Normalização NFC e RFC 8785 (JCS) (`S1-R4`):**
   - **Etapa 1 (`thoth-norm-v1`):** normalização de entrada Unicode NFC aplicada explicitamente **antes** da serialização (não atribuída ao RFC 8785).
   - **Etapa 2 (Canonicalização RFC 8785 / JCS):** executada obrigatoriamente por biblioteca/implementação comprovadamente conforme ao RFC 8785 (ordenação de chaves por unidades de código **UTF-16** e formatação numérica **ECMAScript**, incluindo `-0 -> 0`, inteiros grandes e notação científica). **É proibido usar `json.dumps(sort_keys=True)` isoladamente como substituto do RFC 8785.** A canonicalização **só é considerada pronta para hash e assinatura após passar vetores oficiais RFC 8785 Apêndice B e vetores independentes em `M1`** (chaves não-BMP, exponenciais, `-0`, inteiros grandes, escapes, NFC vs. NFD e `null`).
3. **Serialização concorrente e backup WAL:** transação atômica `BEGIN IMMEDIATE` com `PRAGMA foreign_keys = ON`, `PRAGMA synchronous = FULL`, `PRAGMA busy_timeout = 5000` e verificação obrigatória de `observed_head_event_seq` (falhando com `THOTH-ERR-CONFLICT-409` em divergência). SQLite ativo exclusivamente em disco local; backups via `sqlite3.Connection.backup()` ou `PRAGMA wal_checkpoint(TRUNCATE)` + fechamento limpo + teste real de restauração (`EXP-C8b`); política `P-EPI-01` obrigatória antes de persistir conversas reais na Memória Episódica.
