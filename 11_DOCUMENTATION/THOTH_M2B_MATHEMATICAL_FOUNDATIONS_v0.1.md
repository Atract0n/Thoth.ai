# THOTH_M2B_MATHEMATICAL_FOUNDATIONS_v0.1 — Fundamentos Matemáticos e Formais do Motor Cognitivo M2-B

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`)  
**Marco:** **M2-B** — Motor Cognitivo Próprio (`03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/`)  
**Base normativa consolidada:** Carta de Fundação v0.1 + Ata de Aprovação M0 (`D-007`–`D-022`) + REV7.1 (`THOTH_COGNITIVE_DESIGN_v0.7.md`, `THOTH_INTERFACE_CONTRACTS_v0.7.md`, `THOTH_TECHNICAL_SPEC_v0.8.md`) + `THOTH_REV7.1_FORMAL_INFERENCE_ADDENDUM.md`  
**Versão:** `v0.1` *(preparação documental — ZERO alteração ou redesenho da arquitetura aprovada)*  
**Versão contratual vigente:** `0.7.0-draft` *(preservada sem congelamento automático)*  
**Data:** 08/12/2026  
**Localização oficial:** `11_DOCUMENTATION/THOTH_M2B_MATHEMATICAL_FOUNDATIONS_v0.1.md`

---

## 1. Hierarquia Normativa e Princípio de Preservação Arquitetural

Este documento consolida, em forma matemática unificada e executável para a preparação de M2-B, os **10 componentes cognitivos aprovados** sem redesenhar nenhuma decisão formal de M0 ou REV7.1. A precedência normativa estrita (Ata de Aprovação M0 §2) é:

1. **Ata de Aprovação M0 (`D-007`–`D-022`) e Carta de Fundação (`D-001`–`D-006`).**
2. **`THOTH_REV7.1_FORMAL_INFERENCE_ADDENDUM.md`** — prevalece expressamente sobre a antiga descrição de fechamento iterativo monotônico `T_S` da §3.4 de `THOTH_COGNITIVE_DESIGN_v0.7.md`, instituindo o **DAG finito acíclico de slots `G_slot` (`INV-INF-01`)**, a avaliação topológica em 3 fases, o bloqueio de inferência sob conflito e a decomposição honesta de complexidades (§4).
3. **`THOTH_COGNITIVE_DESIGN_v0.7.md`**, **`THOTH_INTERFACE_CONTRACTS_v0.7.md`** e **`THOTH_TECHNICAL_SPEC_v0.8.md`** (REV7.1) — definem a lógica Belnap–Dunn FDE, `propkey-v1`, os 4 domínios, os algoritmos exatos 1D sem `epsilon`, `UNDERCUTS` 1-nível, `DecisionMaterialTuple` vs. `ProvenanceTuple`, tabela total de decisão, identificabilidade finita e `P-MEM-01`.

---

## 2. Componente 1 — Lógica Paraconsistente Belnap–Dunn FDE

### 2.1 Espaço de Valores e Reticulados

O motor cognitivo avalia toda proposição em uma fatia temporal `S` no conjunto fechado de 4 valores epistêmicos da Lógica de Primeira Ordem com Aproximação (*First-Degree Entailment*, Belnap–Dunn FDE):

- `FDE = {T, F, B, N}`, codificado como par booleano ortogonal `(E+, E-) ∈ {False, True}^2`:
  - `(True, False)  -> T` (*Verdadeiro / Suportado apenas positivamente*)
  - `(False, True)  -> F` (*Falso / Suportado apenas negativamente*)
  - `(True, True)   -> B` (*Ambos / Contradição paraconsistente preservada*)
  - `(False, False) -> N` (*Nenhum / Ausência de evidência suficiente*)

O conjunto forma o bilaticado padrão com duas ordens parciais:
- **Ordem de informação (`<=_i`):** `N <_i T`, `N <_i F`, `T <_i B`, `F <_i B` (com `T` e `F` incomparáveis). A adição de nova evidência elegível dentro de uma mesma fatia sem retratação/undercut é **monotônica em `<=_i`** para os canais brutos `(E+, E-)`: `E+` e `E-` não podem regredir de `True` para `False` por simples acréscimo de evidência afirmativa ou negativa (propriedade violada em REV6 e restaurada em REV7.1 via `ACH-01`).
- **Ordem de verdade (`<=_t`):** `F <_t N`, `F <_t B`, `N <_t T`, `B <_t T`.

### 2.2 Paraconsistência e Ausência de Explosão Lógica (Sem EFQ)

O THOTH.ai **rejeita integralmente o Princípio de Explosão (*Ex Falso Quodlibet*)**:
- Se um slot `p` apresenta `raw_fde_value(p, S) == B` (ou conflito de domínio aberto), isso **jamais** implica `T` ou `B` para qualquer slot desconexo `q`.
- Para slots dependentes `r` que possuem justificativa com premissa `p` em `G_slot`, a contradição em `p` **bloqueia** a ativação da justificativa (falha fechada: `p` não satisfaz o requisito `SUSTAINED` com `raw_fde_value == T`), impedindo propagação silenciosa de conclusões derivadas de premissas contraditórias.

---

## 3. Componente 2 — Proposições (`propkey-v1`), Canonicalização e Proveniência

### 3.1 Identidade Canônica de Proposição (`propkey-v1`)

Cada slot cognitivo é identificado de forma única, imutável e determinística pela chave:

```text
proposition_key = "pk1:" + sha256_hex_lower(
    RFC8785_JCS(thoth_norm_v1({
        "subject_id": subject_id,
        "predicate_id": predicate_id,
        "value_domain_type": value_domain_type,
        "domain": domain,
        "qualifiers": qualifiers
    }))
)
```

Regras de normalização (`thoth-norm-v1`, já implementadas e validadas em `04_MEMORY/src/thoth_memory/thoth_norm_v1.py` e `rfc8785_jcs.py`):
- Unicode estritamente em **NFC** sem *surrogates* inválidos.
- `subject_id`, `predicate_id`, `domain` e chaves de `qualifiers`: normalizados de forma canônica (minúsculas e delimitadores controlados, com rejeição de chaves duplicadas e colisão de qualifiers).
- `RFC 8785 JCS`: ordenação UTF-16 das chaves de objeto, rejeição de chaves duplicadas, rejeição de `NaN`/`Infinity`, serialização determinística de strings.
- **Identificador canônico de conflito (`cf1:`):** `conflict_id = "cf1:" + sha256_hex_lower(RFC8785_JCS((proposition_key, conflict_type, sorted(conflicting_claim_ids), overlap_start_utc, overlap_end_utc)))` (`compute_canonical_conflict_id`).

### 3.2 Modelo de Entidades e Tuplas Ortogonais de Proveniência (W3C PROV-DM)

O grafo de memória semântica (`ActivePath(head)` em M1.2) contém 6 entidades tipadas:
1. `Source` (`source_id`, `reliability_tier`, `status ∈ {ACTIVE, COMPROMISED, REVOKED}`, `independence_group_id`, `content_sha256`, `license_spdx`).
2. `Proposition` (`proposition_key`, `value_domain_type`, `domain_config`).
3. `Claim` (`claim_id`, `proposition_key`, `polarity ∈ {AFFIRM, NEGATE}`, `object_value`, `Scope`, `origin_source_id`, `quarantine_state ∈ {NONE, UNVERIFIED_PROPOSAL}`, `lifecycle_status ∈ {ACTIVE, SUPERSEDED, RETRACTED}`).
4. `Evidence` (`evidence_id`, `source_id`, `stance ∈ {SUPPORTS, CONTESTS, UNDERCUTS}`, `claim_id` ou `(target_evidence_id XOR target_justification_id)`, `Scope`, `quarantine_state`, `intrinsic_status ∈ {ASSERTED_ACTIVE, RETRACTED_BY_SOURCE}`).
5. `Justification` (`justification_id`, `target_claim_id`, `target_proposition_key`, `in_premises` com `len >= 1`, `Scope`, `rule_id`, `rule_version`, `intrinsic_status ∈ {ASSERTED_ACTIVE, RETRACTED_BY_RULE_REVOCATION}`).
6. `Conflict` (`conflict_id`, `proposition_key`, `conflicting_claim_ids`, `conflict_type`, `[overlap_start_utc, overlap_end_utc)`, `status ∈ {OPEN, RESOLVED_BY_INVALIDATION}`).

Para cada fatia temporal elementar `S_i`, o motor constrói duas tuplas **estritamente separadas** (`QueryDecision` / `PropositionSlice`):

```text
DecisionMaterialTuple(S_i) = (
    raw_fde_value,
    quarantine_state,
    slot_consistency_status,
    feasible_region_exact,
    decision_status,
    sorted(open_conflict_ids)
)

ProvenanceTuple(S_i) = (
    sorted(active_claim_ids),
    sorted(active_evidence_ids),          # apenas SUPPORTS / CONTESTS
    sorted(active_justification_ids),
    sorted(active_source_ids),            # fontes de claims/evidences/justifications/undercutters ativos
    canonical(evidence_state),            # mapa evidence_id -> EffectiveEvidenceStatus (apenas diretas)
    sorted(active_undercutter_ids),       # apenas UNDERCUTS com EFFECTIVE_ACTIVE_UNDERCUT
    canonical(undercutter_records),       # lista ordenada por undercutter_id de todos os undercutters ligados
    canonical(fde_witnesses)              # {positive_witness_claim_ids, negative_witness_claim_ids}
)
```

---

## 4. Componente 3 — Preservação de Contradições, Domínios e Tabela Total de Decisão

### 4.1 Os Quatro Domínios e os Nove Estados de `slot_consistency_status`

Os valores de domínio e a detecção de conflitos são fechados e exaustivos:

| Domínio (`value_domain_type`) | Valores Elegíveis / Semântica | Tipos de Conflito Possíveis (`conflict_type`) | Estados Possíveis de `slot_consistency_status` |
|---|---|---|---|
| **`BOOLEAN`** | `AFFIRM(true/false)` / `NEGATE(true/false)` equivalentes a polaridade sobre proposição booleana. | `DIRECT_POLARITY` | `UNASSIGNED`, `REFUTED_ONLY`, `CONSISTENT_UNIQUE`, `CONFLICTING_VALUES` |
| **`FREE_TEXT`** | Texto normalizado `thoth-norm-v1`; `AFFIRM(v)` vs. `NEGATE(v)` sobre o mesmo valor canônico `v` (sem exclusividade automática entre textos distintos, salvo conflito direto de polaridade sobre o mesmo valor). | `DIRECT_POLARITY` | `UNASSIGNED`, `REFUTED_ONLY`, `NEGATIONS_ONLY`, `CONSISTENT_UNIQUE`, `CONSISTENT_FEASIBLE_REGION`, `CONFLICTING_VALUES` |
| **`EXCLUSIVE_ENUM`** | Conjunto finito fechado `allowed_values = {v_1, ..., v_k}` (`k >= 2`). No máximo um valor verdadeiro na fatia `S`. | `DIRECT_POLARITY`, `EXCLUSIVE_VALUE_MISMATCH`, `EXCLUSIVE_DOMAIN_EXHAUSTED` | `UNASSIGNED`, `REFUTED_ONLY`, `NEGATIONS_ONLY`, `CONSISTENT_UNIQUE`, `CONSISTENT_FEASIBLE_REGION`, `CONFLICTING_VALUES`, `DOMAIN_EXHAUSTED_BY_NEGATIONS` |
| **`NUMERIC_INTERVAL`** | Intervalos racionais 1D em `U_pred ⊆ Q ∪ {-inf, +inf}` com unidade SI obrigatória (`unit_si`). | `DIRECT_POLARITY`, `DISJOINT_NUMERIC_INTERVAL`, `INTERVAL_NEGATION_CONTRADICTION` | `UNASSIGNED`, `REFUTED_ONLY`, `NEGATIONS_ONLY`, `CONSISTENT_UNIQUE`, `CONSISTENT_FEASIBLE_REGION`, `CONFLICTING_AFFIRM_INTERVALS`, `CONFLICTING_INTERVAL_NEGATION` |

**Invariante de preservação de contradições (`INV-01`):** todo conflito detectado no slot na fatia `S` gera um registro auditável com `conflict_id` canônico (`cf1:`), `conflicting_claim_ids` ordenados e `overlap = [S.start, S.end)`. Um conflito nunca é sobrescrito por ordem de chegada; somente passa para `RESOLVED_BY_INVALIDATION` quando a contradição desaparece via retratação, revogação/comprometimento de fonte ou `UNDERCUTS` elegível.

### 4.2 Tabela Total de Decisão (`decision_status` em `PropositionSlice`)

A função `compute_decision_status(raw_fde_value, quarantine_state, slot_consistency_status, open_conflict_ids)` é **total** (definida sobre todo o produto cartesiano `4 x 2 x 9 = 72` combinações, sem lacunas) e segue **precedência estrita**:

1. **Prioridade 1 — Isolamento de Quarentena (`INV-09`):** se não existe suporte elegível não-quarentenado e há proposta ativa em quarentena (`quarantine_state == UNVERIFIED_PROPOSAL`, i.e., `TIER_0_PROPOSAL_QUARANTINE` ou `claim.quarantine_state == UNVERIFIED_PROPOSAL`) -> **`QUARANTINED_PROPOSAL`**. *(Proposta em quarentena jamais promove `SUSTAINED`, jamais gera conflito com conhecimento aceito e jamais atua como `UNDERCUTS` elegível.)*
2. **Prioridade 2 — Contradição ou Conflito de Domínio Aberto:** se `raw_fde_value == B` **OU** `len(open_conflict_ids) > 0` **OU** `slot_consistency_status ∈ {CONFLICTING_VALUES, DOMAIN_EXHAUSTED_BY_NEGATIONS, CONFLICTING_AFFIRM_INTERVALS, CONFLICTING_INTERVAL_NEGATION}` -> **`ABSTAINED_UNRESOLVED_CONFLICT`**.
3. **Prioridade 3 — Sustentação Positiva Consistente:** se `quarantine_state == NONE`, `raw_fde_value == T`, `len(open_conflict_ids) == 0` e `slot_consistency_status ∈ {CONSISTENT_UNIQUE, CONSISTENT_FEASIBLE_REGION}` -> **`SUSTAINED`**.
4. **Prioridade 4 — Refutação Consistente:** se `quarantine_state == NONE`, `raw_fde_value == F`, `len(open_conflict_ids) == 0` e `slot_consistency_status ∈ {REFUTED_ONLY, NEGATIONS_ONLY, CONSISTENT_UNIQUE, CONSISTENT_FEASIBLE_REGION}` -> **`CONTESTED`**.
5. **Prioridade 5 — Ausência de Evidência Suficiente:** se `quarantine_state == NONE` e `raw_fde_value == N` (sem conflito aberto) -> **`ABSTAINED_INSUFFICIENT_EVIDENCE`**.
6. **Guarda de integridade fail-closed:** qualquer combinação estruturalmente impossível (ex.: `raw_fde_value == T` com `slot_consistency_status == UNASSIGNED` ou `REFUTED_ONLY`) dispara **`THOTH-ERR-INTEGRITY-500:INCONSISTENT_SLICE_STATE`** em vez de emitir decisão silenciosa inválida.

---

## 5. Componente 4 — Inferência por DAG de Dependências entre Slots (`G_slot`)

Conforme **`THOTH_REV7.1_FORMAL_INFERENCE_ADDENDUM.md`** (que prevalece sobre §3.4 antiga):

### 5.1 Grafo Estrutural de Dependências e Invariante `INV-INF-01`

Dado o conjunto de justificativas estruturalmente presentes em `ActivePath(head)` (independentemente de estarem ou não undercutted em uma fatia específica `S`, pois um undercut pode expirar em outra fatia ou ser revogado), define-se o grafo direcionado de slots:

```text
G_slot = (V_slot, E_slot)
```

onde `V_slot` é o conjunto de `proposition_key` e existe aresta direcionada `u -> v` em `E_slot` se e somente se existe ao menos uma `Justification j` com `target_proposition_key == v` e alguma premissa `prem ∈ j.in_premises` pertencente ao slot `u`.

**Invariante `INV-INF-01` (Aciclicidade Estrita de Slots):**
- Proíbe toda autoaresta `(p -> p) ∈ E_slot` -> rejeição fail-closed `THOTH-ERR-CYCLE-422:REFLEXIVE_SLOT_DEPENDENCY_FORBIDDEN`.
- Proíbe todo ciclo direcionado `p_1 -> p_2 -> ... -> p_k -> p_1` (`k >= 2`) -> rejeição fail-closed `THOTH-ERR-CYCLE-422:CYCLIC_SLOT_DEPENDENCY_FORBIDDEN`.
- A verificação aplica-se nos 4 pontos de controle do Adendo (§3.6):
  1. Carga do bundle estático `positive_rules_v0.1.yaml` (`CYCLIC_RULE_SCHEMA_FORBIDDEN`);
  2. Escrita incremental `APPEND_JUSTIFICATION` em `P-MEM-01` (`O(|V_slot| + |E_slot|)` via BFS);
  3. Rollback / reativação de justificativa (`REACTIVATE_JUSTIFICATION` / `OWNER_ROLLBACK`);
  4. Defesa em profundidade na leitura/consulta (`BLOCKED_CYCLE`).

### 5.2 Ordenação Topológica Canônica e Algoritmo de 3 Fases na Fatia `S`

Dado um slot alvo `p_alvo` e uma fatia elementar `S`:
1. Extrai-se o subgrafo ancestral induzido `G_slot(S, p_alvo)` formado por `{p_alvo} ∪ Anc(p_alvo)`.
2. Verifica-se aciclicidade e obtém-se a **ordem topológica canônica única** `tau = (p_1, p_2, ..., p_r)` pelo algoritmo de Kahn usando *min-heap* lexicográfico sobre `proposition_key` (reutilizando `validate_slot_dag_acyclic` de M1.2).
3. Executa-se avaliação em **3 Fases**:
   - **Fase 1 (Projeção Pré-DAG de `UNDERCUTS`):** calcula-se `U_ev(e, S)` e `U_just(j, S)` para todas as evidências diretas e justificativas pertencentes aos slots de `G_slot(S, p_alvo)`, determinando `effective_status` e `undercutter_records` antes de qualquer inferência.
   - **Fase 2 (Consolidação Topológica em Passagem Única):** para cada slot `p_i` em `tau` (de `i = 1` até `r`), exatamente uma vez:
     - Coletam-se todas as evidências diretas elegíveis (`EFFECTIVE_ACTIVE`, `quarantine_state == NONE`, `Claim.lifecycle_status == ACTIVE`, `covers(scope, S)`).
     - Coletam-se todas as justificativas `j` com alvo `p_i` tais que: `j.intrinsic_status == ASSERTED_ACTIVE`, `covers(j.scope, S)`, `not U_just(j, S)`, e **para toda premissa `prem ∈ j.in_premises`** (cujo slot `q` necessariamente já foi consolidado em posição `< i` em `tau`), a premissa é satisfeita de forma consolidada (`decision_status == SUSTAINED`, `raw_fde_value == T`, `quarantine_state == NONE`, `len(open_conflict_ids) == 0` e match exato do valor/intervalo requerido pela premissa).
     - Combinam-se evidências diretas e conclusões de justificativas elegíveis (disjunção lógica **OR** entre justificativas alternativas) na ponte de domínio de `p_i`, consolidando definitivamente `DecisionMaterialTuple(p_i, S)` e `ProvenanceTuple(p_i, S)`.
   - **Fase 3 (Emissão Final):** retorna-se o estado consolidado de `p_alvo` na fatia `S`.

### 5.3 Teoremas 1 e 2 e Separação Honesta de Complexidades (Adendo §3–§4)

- **Teorema 1 (Terminação e Unicidade do Ponto Fixo `X*`):** sob `INV-INF-01` (DAG finito sem autoarestas nem ciclos), o procedimento em 3 fases termina em exatamente `|V_anc|` consolidações de slot e converge para um **único estado consolidado `X*`** (ponto fixo único da semântica estratificada por nível topológico `rank(p)`).
- **Teorema 2 (Determinismo Canônico e Invariância à Permutação):** como a ordenação de Kahn com *min-heap* sobre `proposition_key`, a seleção de testemunhas e a ordenação das listas de proveniência dependem exclusivamente de chaves canônicas, o resultado `X*` é **100% invariante a qualquer permutação arbitrária** na ordem de inserção ou leitura de `Claims`, `Evidences`, `Justifications` e `Undercuts`.
- **Decomposição Honesta de Complexidades (Adendo §4 — nunca alegar `O(V+E)` global!):**
  - Custo estrutural do DAG (por consulta): `O(|V_anc| log |V_anc| + |E_anc|)` (Kahn com *min-heap*) e `O(|V_slot| + |E_slot|)` (BFS na escrita).
  - Custo de projeção de `UNDERCUTS` na fatia `S`: `O(|Ev_anc| + |Just_anc| + |Undercut_anc|)`.
  - Custo interno por slot `NUMERIC_INTERVAL` em uma fatia `S`: `O(n log n + m log m)` por consulta distinta `K` (onde `n = |A_set|`, `m = |N_set|`).
  - Custo total sobre `M` fatias temporais elementares: soma dos custos por fatia sobre `M` (com `M <= 1 + 2 * total_scopes_anc`), passível de memoização intra-consulta por `(p, query_spec_hash, S)`.

---

## 6. Componente 5 — Avaliação Temporal por Fatias (`Scope` e Coalescência)

### 6.1 Semântica de Intervalos Temporais Semi-Abertos

Todo `Scope` e `QueryInterval` utiliza timestamps **RFC 3339 UTC estritos** (timestamps *naive* sem `Z`/offset são rejeitados com `THOTH-ERR-SCHEMA-400`) e representa o intervalo semi-aberto positivo `[valid_from, valid_to)` com:
- `valid_from < valid_to` estrito (`valid_from == valid_to` e `valid_from > valid_to` são rejeitados na entrada; `InstantQuery` de duração zero está adiado por `D-015`).
- `valid_to == null` representa `+inf`.
- Cobertura de fatia `S = [s_start, s_end)`: `covers(scope, S) <=> scope.valid_from <= s_start ∧ (scope.valid_to is None ∨ s_end <= scope.valid_to)`.

### 6.2 Particionamento Elementar com Propagação de Ancestrais (Ata M0 §5)

Para uma consulta `[q_start, q_end)` sobre `p_alvo`:
1. Coleta-se `B = {q_start, q_end}` unido a todos os extremos `valid_from` e `valid_to` estritamente em `(q_start, q_end)` de **todos** os `Claims`, `Evidences` (diretas e `UNDERCUTS`) e `Justifications` associados a `{p_alvo} ∪ Anc(p_alvo)` em `G_slot` (função `collect_ancestor_temporal_boundaries`, já validada em M1.2).
2. Ordenando `B = (t_0 < t_1 < ... < t_M)`, obtêm-se as `M >= 1` fatias elementares disjuntas `S_i = [t_{i-1}, t_i)` cuja união exata é `[q_start, q_end)`. Dentro de cada `S_i`, o predicado `covers(scope, S_i)` é estritamente constante para toda entidade relevante.

### 6.3 Coalescência Ortogonal e Status Globais

Duas fatias adjacentes `S_i = [a, b)` e `S_{i+1} = [b, c)` são fundidas em `[a, c)` **se e somente se**:

```text
DecisionMaterialTuple(S_i) == DecisionMaterialTuple(S_{i+1})
AND
ProvenanceTuple(S_i) == ProvenanceTuple(S_{i+1})
```

A partir das fatias coalescidas `C_1, ..., C_r`:
- **`overall_decision_status`:** se todas as `C_i` possuem exatamente o mesmo `DecisionMaterialTuple`, assume `C_1.decision_status`; caso contrário, **`TEMPORALLY_SEGMENTED`**.
- **`overall_provenance_status`:** se todas as `C_i` possuem exatamente o mesmo `ProvenanceTuple`, assume **`PROVENANCE_UNIFORM`**; caso contrário, **`PROVENANCE_SEGMENTED`**.
- *(Consequência chave de `B4-R5`: se duas fatias mantêm a mesma decisão `SUSTAINED` com `Source_A` em `[t0, t1)` e `Source_B` em `[t1, t2)`, elas **não** coalescem; `overall_decision_status == SUSTAINED` e `overall_provenance_status == PROVENANCE_SEGMENTED`!)*

---

## 7. Componente 6 — Aritmética Racional Exata (`Fraction` e Bijeção Wire)

Toda grandeza numérica lógica em M2-B opera estritamente no corpo ordenado dos racionais estendidos `Q_ext = Q ∪ {-inf, +inf}` via `fractions.Fraction` do Python padrão (zero `float`, zero `Decimal` aproximado, zero tolerância `epsilon` na avaliação semântica ou no cálculo de hashes):

- **Bijeção canônica wire (`RationalWire`):**
  - `0 -> "0/1"` (proibidos `"-0/1"`, `"0/2"`, `"0"`).
  - `p/q != 0 -> f"{p}/{q}"` com `q > 0`, `gcd(|p|, q) == 1`, sem sinal `+`, sem zeros à esquerda (proibidos `"2/4"`, `"+1/2"`, `"01/2"`, `"1.5"`, `"1e3"`).
  - Infinitos: `"-inf"` (obrigatoriamente `low_closed = False`) e `"+inf"` (obrigatoriamente `high_closed = False`).
- **Fail-closed na entrada:** qualquer string fora da forma reduzida canônica ou qualquer JSON number float dispara `THOTH-ERR-SCHEMA-400:NON_CANONICAL_RATIONAL` (reutilizando `parse_canonical_rational_wire` e `serialize_fraction` de M1.2).
- `ROUND_HALF_EVEN` só é permitido em camada de apresentação humana externa, jamais no motor lógico ou em hashes/assinaturas.

---

## 8. Componente 7 — Álgebra Exata sobre Intervalos 1D (`NUMERIC_INTERVAL`)

### 8.1 Representação Topológica Exata sem `epsilon`

Um intervalo racional `I = (lo, lo_c, hi, hi_c)` com `lo ∈ Q ∪ {-inf}`, `hi ∈ Q ∪ {+inf}` e bordas booleanas `lo_c, hi_c`:
- **Vazio:** `is_empty(I) <=> (lo != -inf ∧ hi != +inf) ∧ (lo > hi ∨ (lo == hi ∧ not (lo_c ∧ hi_c)))`.
- **Ponto degenerado fechado:** `[c, c]` (`lo == hi == c`, `lo_c == True`, `hi_c == True`) é válido e não vazio.
- **Ordem total de chaves de extremos (sem `epsilon`):**
  - Extremo esquerdo `lo_key(I)`: `(-1, 0, 0)` se `lo == -inf`; senão `(0, lo, 0 if lo_c else 1)` (intervalo fechado `[c, ...` começa estritamente antes do aberto `(c, ...`).
  - Extremo direito `hi_key(I)`: `(+1, 0, 0)` se `hi == +inf`; senão `(0, hi, 1 if hi_c else 0)` (intervalo aberto `..., c)` termina estritamente antes do fechado `..., c]`).
- **Interseção:** `I ∩ J` tem `lo_key = max(lo_key(I), lo_key(J))` e `hi_key = min(hi_key(I), hi_key(J))`.
- **Continência:** `I ⊆ K <=> lo_key(K) <= lo_key(I) ∧ hi_key(I) <= hi_key(K)` (para `I` não vazio).

### 8.2 Ponte `Evidence -> FDE` por Testemunhas Consistentes (`ACH-01`)

Para um slot `NUMERIC_INTERVAL` em uma fatia `S` com conjunto de claims afirmativos elegíveis `A_set` (`|A_set| = n`), conjunto de claims negativos elegíveis `N_set` (`|N_set| = m`), todos validados dentro de `U_pred`, e intervalo de consulta não vazio `K ⊆ U_pred`:

```text
E+(K)  <=>  exists W+ subseteq A_set, W+ != empty:  Inter(W+) != empty  AND  Inter(W+) subseteq K
E-(K)  <=>  (exists a in A_set: a inter K == empty)  OR  (K subseteq Union(N_set))
```

*(Ausência de verdade vacuosa: se `A_set == empty`, então `E+(K) == False` e o primeiro termo de `E-(K)` é `False`.)*

### 8.3 Teorema da Redução 1D e Algoritmo Canônico `O(n log n)` sem `epsilon` para `W+`

**Teorema (Redução para `<= 2` Testemunhas — Helly em Dimensão 1):**
Existe subconjunto não vazio `W+ ⊆ A_set` com `Inter(W+) != empty` e `Inter(W+) ⊆ K` **se e somente se** existe testemunho `W* ⊆ A_set` de cardinalidade `1 <= |W*| <= 2` satisfazendo a mesma condição.
*Demonstração resumida:* se `Inter(W+) != empty` é um intervalo não vazio `[L, R]` (com bordas exatas), então `L` é realizado por algum `a_L ∈ W+` (que maximiza `lo_key` em `W+`) e `R` é realizado por algum `a_R ∈ W+` (que minimiza `hi_key` em `W+`). Logo `a_L ∩ a_R == Inter(W+) != empty` e `a_L ∩ a_R ⊆ K`, com `{a_L, a_R}` de tamanho `1` (se `a_L == a_R`) ou `2`.

**Seleção Canônica Globalmente Mínima Lexicográfica de `W+` (`O(n log n)`):**
1. **Passo unitário `O(n)`:** coletar `U = {a ∈ A_set : a ⊆ K}`. Se `U != empty`, retornar `[min(a.claim_id for a in U)]` (cardinalidade `1` vence sempre cardinalidade `2`).
2. **Particionamento disjunto `S_L`, `S_R`:** caso `U == empty`, defina `S_L = {a ∈ A_set : lo_key(K) <= lo_key(a)}` e `S_R = {a ∈ A_set : hi_key(a) <= hi_key(K)}`. Como nenhum elemento está contido em `K`, tem-se necessariamente **`S_L ∩ S_R == empty`**, garantindo que todo par `(a, b) ∈ S_L x S_R` possui `a != b`.
3. **Decomposição Celular 1D sem `epsilon` + *Lazy Min-Heaps* (`H_L`, `H_R`):**
   - Extrair todas as coordenadas finitas distintas `c_0 < c_1 < ... < c_{k-1}` dos intervalos de `S_L ∪ S_R` (ordenado em `O(n log n)`).
   - Varredura de eventos em cada coordenada `c_j` na ordem topológica exata:
     1. `(-1)` *open-end* (`hi == c_j, hi_c == False`) — sai antes do ponto `{c_j}`;
     2. `(0)` *closed-start* (`lo == c_j, lo_c == True`) — entra no ponto `{c_j}`;
     3. **Avaliação da célula pontual `{c_j}`:** se ambos `H_L` e `H_R` têm topo ativo, registrar candidato `sorted((min_id(H_L), min_id(H_R)))`;
     4. `(+1)` *closed-end* (`hi == c_j, hi_c == True`) — sai após `{c_j}`;
     5. `(+2)` *open-start* (`lo == c_j, lo_c == False`) — entra para a célula aberta `(c_j, c_{j+1})`;
     6. **Avaliação da célula aberta `(c_j, c_{j+1})`:** (e inicialmente `(-inf, c_0)` e ao final `(c_{k-1}, +inf)`): se `H_L` e `H_R` têm topo ativo, registrar candidato `sorted((min_id(H_L), min_id(H_R)))`.
   - Retornar o menor par lexicográfico `(id_a, id_b)` dentre todos os candidatos registrados (ou `[]` se nenhum). Complexidade exata: **`O(n log n)`**.

### 8.4 Algoritmo Guloso Canônico `O(m log m)` sem `epsilon` para `K ⊆ N_union` e `W-`

Para decidir `K ⊆ Union(N_set)` e selecionar testemunho negativo canônico `W-` de cardinalidade mínima:
1. Se existe `a ∈ A_set` com `a ∩ K == empty`, o testemunho negativo afirmativo mínimo unitário é `[min(a.claim_id for a in A_set if a ∩ K == empty)]` (e em `B`, ambos `positive_witness_claim_ids` e `negative_witness_claim_ids` são preenchidos).
2. Para a cobertura negativa `K ⊆ Union(N_set)`:
   - Recortar cada `n_i ∈ N_set` em `r_i = n_i ∩ K`, descartando vazios.
   - Ordenar `r_i` por `(lo_key(r_i), claim_id)`.
   - Inicializar cursor exato `cur = lo_key(K)` e meta `target = hi_key(K)`.
   - Enquanto `cur` ainda não cobriu `K`: dentre todos os `r_i` com `lo_key(r_i) <= cur`, escolher o que maximiza `hi_key(r_i)` com desempate pelo **menor `claim_id`**. Se nenhum cobre `cur`, retornar `(False, [])`.
   - Avançar `cur` **sem `epsilon`**: se `best.hi == +inf` ou `hi_key(best) >= target`, cobertura completa! Caso contrário, o próximo ponto descoberto é exatamente `(0, best.hi, 1)` se `best.hi_c == True` (ponto `best.hi` coberto; próximo início requerido é aberto `(best.hi, ...`) ou `(0, best.hi, 0)` se `best.hi_c == False` (ponto `best.hi` ainda descoberto; próximo início requerido é fechado `[best.hi, ...`).
   - Retornar `(True, sorted(selected_ids))`. Complexidade exata: **`O(m log m)`**, garantindo cardinalidade mínima exata e invariância à permutação.

### 8.5 Região Factível Exata (`feasible_region_exact`) e Conflitos Numéricos

- `Aff_Inter(S) = Inter_{a ∈ A_set}(a)`.
- Se `A_set != empty` e `Aff_Inter(S) == empty` -> `slot_consistency_status = CONFLICTING_AFFIRM_INTERVALS` (`conflict_type = DISJOINT_NUMERIC_INTERVAL`), `feasible_region_exact = []`.
- Caso contrário, calcula-se `Feasible(S) = (Aff_Inter(S) se A_set != empty senão U_pred) \ Union(N_set)` por subtração exata de intervalos racionais, mantendo lista canônica ordenada de intervalos disjuntos não adjacentes (coalescendo `[a, b)` + `[b, c]` em `[a, c]`).
- Se `A_set != empty` e `Aff_Inter(S) != empty` e `Feasible(S) == empty` -> `slot_consistency_status = CONFLICTING_INTERVAL_NEGATION` (`conflict_type = INTERVAL_NEGATION_CONTRADICTION`).
- Se `A_set == empty` e `N_set != empty` e `U_pred \ Union(N_set) == empty` -> `slot_consistency_status = DOMAIN_EXHAUSTED_BY_NEGATIONS` (`conflict_type = EXCLUSIVE_DOMAIN_EXHAUSTED` ou análogo conforme contrato — conferir regra de mapeamento de domínio). *(Nota normativa: para `NUMERIC_INTERVAL`, quando `A_set == empty` e `N_set` cobre integralmente `U_pred`, trata-se de exaustão do domínio por negações; quando `Feasible(S)` é um único ponto `[c, c]`, `CONSISTENT_UNIQUE`; quando é intervalo/união não pontual não vazia com `A_set != empty`, `CONSISTENT_FEASIBLE_REGION`; quando `A_set == empty` e `N_set != empty` com `Feasible(S) != empty`, `NEGATIONS_ONLY`.)*

---

## 9. Componente 8 — `UNDERCUTS` 1-Nível e Revisão Não-Monotônica de Justificativas

### 9.1 Elegibilidade de `UNDERCUTS` (1-Nível, `claim_id = null`, `ACH-02` Fechado)

Na v0.1 (`THOTH_COGNITIVE_DESIGN_v0.7.md` §3.1):
- Toda evidência `u` com `stance == UNDERCUTS` exige `u.claim_id is None` e exatamente um alvo não nulo: `target_evidence_id` (apontando para uma evidência direta `SUPPORTS`/`CONTESTS`, nunca outro `UNDERCUTS`) **OU** `target_justification_id`.
- **Predicado fechado `eligible_undercutter(u, S, target)`:** verdadeiro se e somente se **todas** as 6 condições forem verdadeiras:
  1. `u.stance == UNDERCUTS` e `u` aponta para `target`;
  2. `covers(u.scope, S)` é verdadeiro;
  3. `u.quarantine_state == NONE`;
  4. `u.intrinsic_status == ASSERTED_ACTIVE`;
  5. `Source[u.source_id].status == ACTIVE`;
  6. `Source[u.source_id].reliability_tier != TIER_0_PROPOSAL_QUARANTINE`.
- **Classificação exaustiva de cada undercutter ligado ao slot em `undercutter_records[]` (`UndercutterStatus`):**
  - `NOT_IN_SCOPE` (se falha condição 2),
  - `RETRACTED` (se `u.intrinsic_status == RETRACTED_BY_SOURCE`),
  - `SOURCE_INVALIDATED` (se `Source.status ∈ {COMPROMISED, REVOKED}`),
  - `QUARANTINED_INELEGIBLE` (se `u.quarantine_state == UNVERIFIED_PROPOSAL` ou `reliability_tier == TIER_0_PROPOSAL_QUARANTINE`),
  - `EFFECTIVE_ACTIVE_UNDERCUT` (se todas as condições são satisfeitas).
- **Efeito nas projeções pré-DAG:**
  - `U_ev(e, S) = exists u: eligible_undercutter(u, S, e)` -> altera `evidence_state[e.id]` para `EFFECTIVE_UNDERCUT` apenas na fatia `S`.
  - `U_just(j, S) = exists u: eligible_undercutter(u, S, j)` -> desativa a justificativa `j` apenas na fatia `S`.

### 9.2 Revisão de Justificativas (`AND` Interno, `OR` Alternativo e Retroatividade Global)

- **AND interno:** uma justificativa `j` requer `len(j.in_premises) >= 1` (proibidas `OUT-premises` em v0.1) e todas as suas premissas satisfeitas no estado consolidado dos slots predecessores em `G_slot`.
- **OR lógico entre provas alternativas (`B6-R5`):** se uma mesma `Claim c` é alvo de múltiplas justificativas `j_1, ..., j_k`, basta que **ao menos uma** seja elegível e não-undercutted na fatia `S` para sustentar `c`. O OR é estritamente lógico (sem soma de pesos/probabilidades e sem exigir `independence_group_id` distintos, preservando esse campo para auditoria de correlação).
- **Global vs. Escopado:**
  - Retratação (`RETRACTED_BY_SOURCE`, `RETRACTED_BY_RULE_REVOCATION`) e revogação/comprometimento de fonte (`Source.status ∈ {COMPROMISED, REVOKED}`) têm **efeito retroativo global** sobre todas as fatias na v0.1 (`D-014`).
  - `UNDERCUTS` tem **efeito estritamente escopado** às fatias cobertas por `u.scope`, preservando a evidência/justificativa ativa nas fatias fora do escopo do ataque.

---

## 10. Componente 9 — Identificabilidade Finita Canônica e Abstenção Fundamentada

Para consultas sobre modelos observacionais `y = f(h)` e alvo `q = g(h)` (`THOTH_COGNITIVE_DESIGN_v0.7.md` §5, `query_decision.schema.json`):

- **Restrição estrita da v0.1:** o espaço de hipóteses admissíveis `H_admissible` deve ser **finito e explicitamente enumerável** segundo uma especificação determinística `enumeration_order_spec`, sujeito ao orçamento finito `max_hypotheses >= 1`. Qualquer domínio infinito ou não enumerável é rejeitado fail-closed com **`THOTH-ERR-SCHEMA-400:UNBOUNDED_HYPOTHESIS_DOMAIN_UNSUPPORTED_IN_V01`**.
- **Algoritmo determinístico:** itera `h ∈ H_admissible` na ordem canônica até esgotar `H_admissible`, atingir `max_hypotheses` avaliações, ou observar duas hipóteses consistentes `h_1, h_2 ∈ H_cons` (`f(h_i) == y_obs`) com `g(h_1) != g(h_2)` (parada antecipada existencial).
- **Quatro saídas exaustivas (`IdentifiabilityDecision`):**
  1. `observed_distinct_answer_count >= 2` -> **`ABSTAINED_UNIDENTIFIABLE`** *(com testemunhas obrigatórias `divergent_witness_hypotheses = [h_1, h_2]`, `divergent_query_values = [g(h_1), g(h_2)]` e `missing_discriminating_observation` explicando a ambiguidade)*.
  2. `enumeration_complete == true` e `observed_consistent_count == 0` -> **`ABSTAINED_UNRESOLVED_CONFLICT`** *(inconsistência modelo-observação `MODEL_OBSERVATION_CONFLICT`)*.
  3. `enumeration_complete == true` e `observed_consistent_count >= 1` e `observed_distinct_answer_count == 1` -> **`SUSTAINED`** *(única resposta identificável `g(h)` para todo `h ∈ H_cons`)*.
  4. `enumeration_complete == false` e `observed_distinct_answer_count < 2` -> **`ABSTAINED_IDENTIFIABILITY_UNPROVEN`** *(orçamento `max_hypotheses` esgotado sem refutação por contraexemplo e sem prova universal)*.
- **Invariante de contadores (`query_decision.schema.json` `if/then/else`):**
  - `observed_consistent_count` e `observed_distinct_answer_count` são sempre inteiros `>= 0`.
  - Se `enumeration_complete == false`, então **`total_consistent_hypothesis_count == null`** e **`total_distinct_query_answer_count == null`** (proibido extrapolar contagens parciais como totais!).
  - Se `enumeration_complete == true`, então `total_consistent_hypothesis_count == observed_consistent_count` e `total_distinct_query_answer_count == observed_distinct_answer_count`.

---

## 11. Componente 10 — Integração Formal com a Memória Persistente de M1.2

O motor cognitivo M2-B consome e produz contratos compatíveis 100% com a infraestrutura já validada de M1.2 (`04_MEMORY/src/thoth_memory/` e `09_INTEGRATION_RUNTIME/`), preservando duas fronteiras arquiteturais invioláveis:

1. **Leitura imutável de `ActivePath(head)`:** toda consulta cognitiva lê um snapshot consistente e somente leitura da projeção materializada no SQLite (`head_pointer`, `sources`, `propositions`, `claims`, `evidences`, `justifications`, `conflicts`), registrando o `observed_head` (`head_event_seq`, `head_event_sha256`, `epoch_id`) usado na avaliação.
2. **Fronteira *deep-freeze* e atestação criptográfica para escrita:** o motor cognitivo **nunca executa SQL mutante (`INSERT`/`UPDATE`/`DELETE`) diretamente**; para propor ou autorizar escrita semântica (ex.: `APPEND_CLAIM`, `APPEND_CONFLICT`, `APPEND_JUSTIFICATION`), emite `ValidationDecisionResponse` contendo `QueryDecision` + `decision_attestation` (HMAC-SHA256 gerado via `thoth_memory.attestation.sign_decision_attestation` vinculado a `observed_head`, `operation`, `target_layer`, `payload_sha256`, `nonce` e `ttl`), que é submetida exclusivamente ao `MemoryWritePolicyEngine.execute_semantic_write` (`P-MEM-01`).
3. **Zero dependência neural:** nenhum dos 10 componentes importa `torch`, `safetensors`, `thoth_neural` ou utiliza GPU; todo o motor cognitivo executa em **CPU pura com biblioteca padrão Python + dependências mínimas já aprovadas em M1.2**.
