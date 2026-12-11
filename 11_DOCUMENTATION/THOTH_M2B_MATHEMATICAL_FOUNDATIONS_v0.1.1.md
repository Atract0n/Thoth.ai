# THOTH_M2B_MATHEMATICAL_FOUNDATIONS_v0.1.1 — Fundamentos Matemáticos e Formais do Motor Cognitivo M2-B (Revisão Corretiva Focalizada)

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`)  
**Marco:** **M2-B** — Motor Cognitivo Próprio (`03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/`)  
**Base normativa consolidada:** Carta de Fundação v0.1 + Ata de Aprovação M0 (`D-007`–`D-022`) + REV7.1 (`THOTH_COGNITIVE_DESIGN_v0.7.md`, `THOTH_INTERFACE_CONTRACTS_v0.7.md`, `THOTH_TECHNICAL_SPEC_v0.8.md`) + `THOTH_REV7.1_FORMAL_INFERENCE_ADDENDUM.md` + código real validado em M1.2 / DEV6 (`0.7.0.dev6`)  
**Versão:** **`v0.1.1`** *(revisão corretiva focalizada da Missão 04.1 fechando `M2B-B01` a `M2B-B05` e requisitos complementares; preserva integralmente `THOTH_M2B_MATHEMATICAL_FOUNDATIONS_v0.1.md` sem sobrescrita)*  
**Versão contratual vigente:** **`0.7.0-draft`** *(preservada sem congelamento automático)*  
**Data:** 08/12/2026  
**Localização oficial:** `11_DOCUMENTATION/THOTH_M2B_MATHEMATICAL_FOUNDATIONS_v0.1.1.md`

---

## 1. Hierarquia Normativa e Princípio de Preservação Arquitetural

Este documento consolida integralmente os **10 componentes cognitivos aprovados** para a preparação definitiva de M2-B, corrigindo exclusivamente divergências de transcrição identificadas pela auditoria independente do ChatGPT sobre `v0.1` (`M2B-B01`–`M2B-B05` e requisitos complementares), **sem redesenhar nenhuma decisão arquitetural ou matemática aprovada**. A precedência normativa estrita (Ata de Aprovação M0 §2) é:

1. **Ata de Aprovação M0 (`D-007`–`D-022`) e Carta de Fundação (`D-001`–`D-006`).**
2. **`THOTH_REV7.1_FORMAL_INFERENCE_ADDENDUM.md`** — prevalece sobre a antiga descrição de fechamento iterativo monotônico `T_S` da §3.4 de `THOTH_COGNITIVE_DESIGN_v0.7.md`, instituindo o **DAG finito acíclico de slots `G_slot` (`INV-INF-01`)**, a avaliação topológica em 3 fases, a definição explícita de premissas `AFFIRM`/`NEGATE`, o bloqueio sob conflito e a separação honesta de complexidades (§4).
3. **`THOTH_COGNITIVE_DESIGN_v0.7.md`**, **`THOTH_INTERFACE_CONTRACTS_v0.7.md`** e **`THOTH_TECHNICAL_SPEC_v0.8.md`** (REV7.1), juntamente com as APIs e schemas executáveis validados em **M1.2 / DEV6 (`0.7.0.dev6`)**.

---

## 2. Componente 1 — Lógica Paraconsistente Belnap–Dunn FDE (*First-Degree Entailment*)

### 2.1 Espaço de Valores e Reticulados

O motor cognitivo avalia toda proposição em uma fatia temporal `S` no conjunto fechado de 4 valores epistêmicos da **lógica paraconsistente proposicional de Belnap–Dunn — *First-Degree Entailment* (FDE)**:

- `FDE = {T, F, B, N}`, codificado pelo par booleano ortogonal `(E+, E-) ∈ {False, True}^2`:
  - `(True, False)  -> T` (*Suportado apenas positivamente*)
  - `(False, True)  -> F` (*Refutado apenas negativamente*)
  - `(True, True)   -> B` (*Ambos — contradição paraconsistente preservada*)
  - `(False, False) -> N` (*Nenhum — ausência de evidência elegível*)

O conjunto forma o bilaticado de Belnap–Dunn com duas ordens parciais:
- **Ordem de informação (`<=_i`):** `N <_i T`, `N <_i F`, `T <_i B`, `F <_i B` (com `T` e `F` incomparáveis). A adição de nova evidência elegível dentro de uma mesma fatia sem retratação/undercut é **monotônica em `<=_i`** para os suportes brutos `(E+, E-)`: `E+` e `E-` não regridem de `True` para `False` por acréscimo de evidência afirmativa ou negativa (propriedade restaurada em REV7.1 via `ACH-01`).
- **Ordem de verdade (`<=_t`):** `F <_t N`, `F <_t B`, `N <_t T`, `B <_t T`.

### 2.2 Paraconsistência e Ausência de Explosão Lógica (Sem EFQ)

O THOTH.ai **rejeita integralmente o Princípio de Explosão (*Ex Falso Quodlibet*)**:
- Se um slot `p` apresenta `raw_fde_value(p, S) == B` (ou qualquer estado conflitante de slot / `open_conflict_ids != []`), isso **jamais** implica `T`, `F` ou `B` para qualquer slot desconexo `q`.
- Para slots dependentes `r` que possuem justificativa com premissa sobre `p` em `G_slot`, qualquer conflito aberto ou estado conflitante em `p` **bloqueia** a ativação da justificativa (falha fechada em `premises_satisfied(j, S)`), impedindo propagação silenciosa de conclusões derivadas de premissas contraditórias.

---

## 3. Componente 2 — Proposições (`propkey-v1`), Normalização (`thoth-norm-v1`), JCS e Proveniência (`M2B-B01`)

### 3.1 Identidade Canônica Versionada `propkey-v1` (REV7.1 §2.3 e M1.2)

Cada slot cognitivo é identificado de forma única, imutável e determinística pela função já implementada e validada em M1.2 **`thoth_memory.thoth_norm_v1.compute_propkey_v1(...)`**, que **não deve ser duplicada nem alterada** em M2-B:

```python
compute_propkey_v1(
    domain_type: str,
    subject_id: str,
    predicate_id: str,
    domain: str,
    qualifiers: dict[str, str] | Iterable[tuple[str, str]],
    canonical_text: str | None = None,
) -> str
```

1. **Pré-normalização normativa `thoth-norm-v1` (separada do RFC 8785):**
   - Todas as strings recebem validação UTF-8 estrita (sem *surrogates*), **Unicode NFC** e `strip()`.
   - **`subject_id`:** **preserva maiúsculas e minúsculas** (`normalize_subject_id`: `NFC + strip`, sem `casefold`).
   - **`predicate_id` e `domain`:** normalizados com `NFC + strip + casefold()` (`normalize_identifier_lower`).
   - **`qualifiers`:** chaves normalizadas com `NFC + strip + casefold()` e valores com `NFC + strip`; **rejeição obrigatória de colisão de chaves** se duas chaves distintas colidirem após normalização -> `THOTH-ERR-SCHEMA-400:QUALIFIER_KEY_COLLISION_AFTER_NORM` (`ACH-08`).
   - **`canonical_text` (obrigatório exclusivamente em `FREE_TEXT`):** `NFC + strip + casefold()` com colapso de sequências de espaços em um único espaço ASCII (`normalize_free_text`). Ausência em `FREE_TEXT` -> `THOTH-ERR-SCHEMA-400:MISSING_CANONICAL_TEXT`; presença em `BOOLEAN`, `EXCLUSIVE_ENUM` ou `NUMERIC_INTERVAL` -> `THOTH-ERR-SCHEMA-400:UNEXPECTED_CANONICAL_TEXT`.
2. **Objeto estruturado canônico `K` (exato conforme REV7.1 §2.3):**
   - Para `BOOLEAN`, `EXCLUSIVE_ENUM` e `NUMERIC_INTERVAL`:
     ```json
     {
       "v": 1,
       "domain_type": "<dt>",
       "subject_id": "<s_nfc_case_preserved>",
       "predicate_id": "<p_norm_lower>",
       "domain": "<d_norm_lower>",
       "qualifiers": {"<k_norm_lower>": "<v_nfc>"}
     }
     ```
   - Para `FREE_TEXT`:
     ```json
     {
       "v": 1,
       "domain_type": "FREE_TEXT",
       "subject_id": "<s_nfc_case_preserved>",
       "predicate_id": "<p_norm_lower>",
       "canonical_text": "<txt_norm_lower_single_space>",
       "domain": "<d_norm_lower>",
       "qualifiers": {"<k_norm_lower>": "<v_nfc>"}
     }
     ```
3. **Chave final:** `proposition_key = "pk1:" + hex_lower(sha256(RFC8785_JCS_UTF8(K)))`.
4. **Identificador canônico de conflito (`cf1:`):** calculado exclusivamente via `thoth_memory.thoth_norm_v1.compute_canonical_conflict_id(proposition_key, conflict_type, conflicting_claim_ids, overlap_start_utc, overlap_end_utc)`.

### 3.2 Modelo de Entidades e Tuplas Ortogonais de Proveniência (W3C PROV-DM)

O grafo de memória semântica (`ActivePath(head)` em M1.2) mantém 6 entidades persistidas (`sources`, `propositions`, `claims`, `evidences`, `justifications`, `conflicts`). Para cada fatia temporal elementar `S_i`, o motor constrói duas tuplas **estritamente ortogonais** (`THOTH_COGNITIVE_DESIGN_v0.7.md` §4.3):

```text
DecisionMaterialTuple(S_i) = (
    raw_fde_value,
    decision_status,
    quarantine_state,
    slot_consistency_status,
    sorted(open_conflict_ids),
    canonical(feasible_region_exact)
)

ProvenanceTuple(S_i) = (
    sorted(active_claim_ids),
    sorted(active_evidence_ids),          # exclusivamente SUPPORTS / CONTESTS efetivamente ativas
    sorted(active_justification_ids),
    sorted(active_source_ids),            # fontes das evidências diretas e justificativas ativas
    canonical(evidence_state),            # mapa evidence_id -> EffectiveEvidenceStatus (apenas diretas)
    sorted(active_undercutter_ids),       # exclusivamente UNDERCUTS com EFFECTIVE_ACTIVE_UNDERCUT
    canonical(undercutter_records),       # ordenado por undercutter_id (todos os undercutters ligados)
    canonical(fde_witnesses)              # {positive_witness_claim_ids, negative_witness_claim_ids}
)
```

---

## 4. Componente 3 — Ponte `stance x polarity`, Estados por Domínio e Tabela Total de Decisão (`M2B-B02`, `M2B-B03`)

### 4.1 Pré-Filtro de Elegibilidade e Tabela `Evidence.stance x Claim.polarity` (REV7.1 §4.1)

Nenhuma `Claim`, `Evidence` direta ou `Justification` contribui para `E+`/`E-` em `S` sem satisfazer integralmente:
- `Claim c`: `c.quarantine_state == NONE`, `c.lifecycle_status == ACTIVE`, `covers(c.scope, S)`.
- `Evidence e` direta: `e.stance in {SUPPORTS, CONTESTS}`, `e.claim_id != null`, `e.quarantine_state == NONE`, `e.intrinsic_status == ASSERTED_ACTIVE`, `effective_status(e, S) == EFFECTIVE_ACTIVE`, `Source[e.source_id].status == ACTIVE`, `Source[e.source_id].reliability_tier != TIER_0_PROPOSAL_QUARANTINE`.
- `Justification j` derivada: `effective_justification_status(j, S) == EFFECTIVE_VALID` (atua como `SUPPORTS` para `c` elegível).

| `Evidence.stance` | `Claim.polarity` | `BOOLEAN` e `FREE_TEXT` | `EXCLUSIVE_ENUM` e `NUMERIC_INTERVAL` |
|---|---|---|---|
| `SUPPORTS` | `AFFIRM` | Asserção efetiva `AFFIRM(v)` (`E+`) | Asserção efetiva `AFFIRM(v)` |
| `SUPPORTS` | `NEGATE` | Asserção efetiva `NEGATE(v)` (`E-`) | Asserção efetiva `NEGATE(v)` |
| `CONTESTS` | `AFFIRM` | Asserção efetiva `NEGATE(v)` (`E-`) | Asserção efetiva `NEGATE(v)` |
| `CONTESTS` | `NEGATE` | Asserção efetiva `AFFIRM(v)` (`E+` — bivalente) | **Proibido gerar `AFFIRM(v)` implícito** (`THOTH-ERR-SCHEMA-400`) |
| `UNDERCUTS` | *(não aplicável; `claim_id = null`)* | Nunca entra em `E+`/`E-` (atua só via `U_ev`/`U_just`) | Nunca entra em `E+`/`E-` (atua só via `U_ev`/`U_just`) |

### 4.2 Tabela Normativa Exata dos 4 Domínios e 9 Estados de `slot_consistency_status` (REV7.1 §4.2.1 — `M2B-B02`)

A união global fechada contém **exatamente 9 estados** (`5` não conflitantes: `UNASSIGNED`, `REFUTED_ONLY`, `NEGATIONS_ONLY`, `CONSISTENT_UNIQUE`, `CONSISTENT_FEASIBLE_REGION`; `4` conflitantes: `CONFLICTING_VALUES`, `DOMAIN_EXHAUSTED_BY_NEGATIONS`, `CONFLICTING_AFFIRM_INTERVALS`, `CONFLICTING_INTERVAL_NEGATION`), particionando cada domínio de modo exaustivo e mutuamente exclusivo:

| Domínio (`value_domain_type`) | Quantidade de Estados | Regras Normativas Exatas de `slot_consistency_status` e Conflitos (`REV7.1` §4.2.1) | Mapeamento `E+` / `E-` |
|---|---:|---|---|
| **`BOOLEAN`** (`object_value == true` canônico; polaridade explícita `AFFIRM`/`NEGATE`; `NEGATE(false)` rejeitado `400`) | **4** | (1) `E+ == vazio` e `E- == vazio` -> **`UNASSIGNED`**; (2) `E+ != vazio` e `E- == vazio` -> **`CONSISTENT_UNIQUE`**; (3) `E+ == vazio` e `E- != vazio` -> **`REFUTED_ONLY`**; (4) `E+ != vazio` e `E- != vazio` -> **`CONFLICTING_VALUES`** (`Conflict(DIRECT_POLARITY)`). | `AFFIRM(true)` -> `E+`; `NEGATE(true)` -> `E-`. |
| **`FREE_TEXT`** (proposição textual única identificada por `canonical_text` em `propkey-v1`; domínio aberto infinito) | **4** | (1) `E+ == vazio` e `E- == vazio` -> **`UNASSIGNED`**; (2) `E+ != vazio` e `E- == vazio` -> **`CONSISTENT_UNIQUE`**; (3) `E+ == vazio` e `E- != vazio` -> **`REFUTED_ONLY`**; (4) `E+ != vazio` e `E- != vazio` -> **`CONFLICTING_VALUES`** (`Conflict(DIRECT_POLARITY)`). *(Não usa `NEGATIONS_ONLY` nem `CONSISTENT_FEASIBLE_REGION`.)* | `AFFIRM(txt_norm)` -> `E+`; `NEGATE(txt_norm)` -> `E-`. |
| **`EXCLUSIVE_ENUM`** (domínio finito não vazio `D_pred`; `A_enum = {v : AFFIRM(v)}`, `N_enum = {v : NEGATE(v)}`) | **5** | (1) `A_enum == vazio` e `N_enum == vazio` -> **`UNASSIGNED`**; (2) `A_enum == vazio`, `N_enum != vazio` e `N_enum != D_pred` -> **`REFUTED_ONLY`**; (3) `A_enum == vazio` e `N_enum == D_pred` -> **`DOMAIN_EXHAUSTED_BY_NEGATIONS`** (`Conflict(EXCLUSIVE_DOMAIN_EXHAUSTED)`); (4) `len(A_enum) == 1` e `A_enum ∩ N_enum == vazio` -> **`CONSISTENT_UNIQUE`**; (5) `len(A_enum) >= 2` (`Conflict(EXCLUSIVE_VALUE_MISMATCH)`) OU (`len(A_enum) == 1` e `A_enum ⊆ N_enum`) (`Conflict(DIRECT_POLARITY)`) -> **`CONFLICTING_VALUES`**. *(Não usa `NEGATIONS_ONLY` nem `CONSISTENT_FEASIBLE_REGION`.)* | Para `Q_target: slot == v_target`: `AFFIRM(v_target)` -> `E+`; `NEGATE(v_target)` ou `AFFIRM(v_other)` (`v_other != v_target`) -> `E-`; `NEGATE(v_other)` -> nem `E+` nem `E-`. |
| **`NUMERIC_INTERVAL`** (universo físico `U_pred`, unidade `unit_si`; `A_set`, `N_set`, `Aff_Inter(S)`, `N_union(S)`, `Feasible(S)`) | **6** | (1) `A_set == vazio` e `N_set == vazio` -> **`UNASSIGNED`** (`Feasible(S) = U_pred`); (2) `A_set == vazio`, `N_set != vazio`, `Feasible(S) != vazio` -> **`NEGATIONS_ONLY`**; (3) `A_set == vazio`, `N_set != vazio`, `Feasible(S) == vazio` -> **`DOMAIN_EXHAUSTED_BY_NEGATIONS`** (**`Conflict(INTERVAL_NEGATION_CONTRADICTION)`**, nunca `EXCLUSIVE_DOMAIN_EXHAUSTED`); (4) `A_set != vazio`, `Aff_Inter(S) == vazio` -> **`CONFLICTING_AFFIRM_INTERVALS`** (`Conflict(DISJOINT_NUMERIC_INTERVAL)`); (5) `A_set != vazio`, `Aff_Inter(S) != vazio`, `Feasible(S) == vazio` -> **`CONFLICTING_INTERVAL_NEGATION`** (`Conflict(INTERVAL_NEGATION_CONTRADICTION)`); (6) `A_set != vazio`, `Feasible(S) != vazio` -> **`CONSISTENT_FEASIBLE_REGION`** *(inclusive quando `Feasible(S)` é um único ponto `[c, c]`; nunca usa `CONSISTENT_UNIQUE` nem `REFUTED_ONLY`)*. | Testemunhas consistentes 1D (§8): `E+` via até 2 intervalos em `A_set`; `E-` via 1 intervalo em `A_set` disjunto de `K` ou `K ⊆ N_union(S)`. |

### 4.3 Tabela Normativa Total de `decision_status` e Separação de Validação Estrutural (REV7.1 §4.4 — `M2B-B03`)

A função normativa de decisão `compute_decision_status(raw_fde_value, quarantine_state, open_conflict_ids, slot_consistency_status)` é **total, pura e determinística** sobre todas as dimensões de entrada `(raw_fde_value ∈ {T, F, B, N}, quarantine_state ∈ {NONE, UNVERIFIED_PROPOSAL}, has_open_conflicts ∈ {False, True}, slot_consistency_status ∈ 9 estados)` (`4 x 2 x 2 x 9 = 144` classes de entrada, além da multiplicidade de `open_conflict_ids`), seguindo **estritamente a precedência da REV7.1 §4.4**:

| Ordem | Condição sobre a Fatia `S` | `decision_status` Resultante | Justificativa Normativa |
|---:|---|---|---|
| **1** | `raw_fde_value == B` **OU** `len(open_conflict_ids) > 0` **OU** `slot_consistency_status in {CONFLICTING_VALUES, DOMAIN_EXHAUSTED_BY_NEGATIONS, CONFLICTING_AFFIRM_INTERVALS, CONFLICTING_INTERVAL_NEGATION}` | **`ABSTAINED_UNRESOLVED_CONFLICT`** | Conflito proposicional ou de slot prevalece **sempre**. Quarentena jamais oculta conflito entre evidências elegíveis. |
| **2** | Não satisfaz (1) **E** `raw_fde_value == T` | **`SUSTAINED`** | Suporte positivo elegível sem refutação e sem conflito aberto. |
| **3** | Não satisfaz (1) **E** `raw_fde_value == F` | **`CONTESTED`** | Refutação negativa elegível sem suporte positivo e sem conflito aberto. |
| **4** | Não satisfaz (1)–(3) (`raw_fde_value == N`) **E** `quarantine_state == UNVERIFIED_PROPOSAL` | **`QUARANTINED_PROPOSAL`** | Sem evidência elegível e sem conflito, porém há proposta em quarentena cobrindo `S`. |
| **5** | Não satisfaz (1)–(4) (`raw_fde_value == N` **E** `quarantine_state == NONE`) | **`ABSTAINED_INSUFFICIENT_EVIDENCE`** | Ausência total de evidência elegível e de proposta em quarentena na fatia `S`. |

**Separação obrigatória entre função de decisão e validador de coerência estrutural:**
- `compute_decision_status(...)` implementa **exclusivamente** a função total acima (sempre retorna um `DecisionStatus` válido; nunca lança exceção sobre combinações válidas do domínio de entrada).
- A verificação de que o slice produzido pela ponte de domínio é estruturalmente possível (ex.: `slot_consistency_status` pertence ao subconjunto permitido de `value_domain_type`; `raw_fde_value == T` não coexiste com `UNASSIGNED`; conflitos abertos batem com estados conflitantes) reside em uma função separada **`validate_slice_structural_invariants(...)`**, que falha fechado com `THOTH-ERR-INTEGRITY-500:INCONSISTENT_SLICE_STATE` em caso de corrupção interna do motor.

---

## 5. Componente 4 — Inferência por DAG de Dependências entre Slots (`G_slot`) e Premissas Explícitas (`M2B-B04`)

Conforme **`THOTH_REV7.1_FORMAL_INFERENCE_ADDENDUM.md` §3**:

### 5.1 Grafo Estrutural `G_slot` e Aciclicidade Estrita (`INV-INF-01`)

Sobre o `ActivePath(head)` da Memória Semântica:
- `V_slot` é o conjunto finito de `proposition_key` (`propkey-v1`).
- `E_slot` contém aresta direcionada `prop_i -> j.target_proposition_key` para cada `Justification j` com `j.intrinsic_status == ASSERTED_ACTIVE` no `ActivePath` e cada premissa `(prop_i, target_i, pol_i) in j.in_premises`.
- **`INV-INF-01`:** proíbe toda autoaresta `(p, p)` (`THOTH-ERR-CYCLE-422:REFLEXIVE_SLOT_DEPENDENCY_FORBIDDEN`) e todo ciclo direcionado de comprimento `k >= 2` (`THOTH-ERR-CYCLE-422:CYCLIC_SLOT_DEPENDENCY_FORBIDDEN` na escrita / `CYCLIC_RULE_SCHEMA_FORBIDDEN` na carga estática / `BLOCKED_CYCLE` na defesa em profundidade em consulta).

### 5.2 Algoritmo em 3 Fases e Definição Normativa de `premises_satisfied(j, S)` (`M2B-B04`)

Em cada fatia elementar `S = [t_{i-1}, t_i)`:
- **Fase 1 (Projeção Pré-Inferência):** computa `U_ev(e, S)`, `effective_status(e, S)`, `U_just(j, S)`, `active_undercutter_ids[]` e `undercutter_records[]`, determinando o conjunto candidato `J_cand(S)` (justificativas em escopo, `ASSERTED_ACTIVE` e com `U_just(j, S) == vazio`).
- **Fase 2 (Defesa em Profundidade e Ordenação de Kahn):** constrói o subgrafo ancestral relevante `G_slot(S) = (V_slot(S), E_slot(S))` a partir do slot consultado pelas arestas reversas de `J_cand(S)`, valida aciclicidade (`THOTH-ERR-CYCLE-422:BLOCKED_CYCLE` se houver ciclo) e obtém a ordem topológica canônica única `pi = (p_1, ..., p_r)` via algoritmo de Kahn com *min-heap* lexicográfico sobre `proposition_key`.
- **Fase 3 (Consolidação Única por Slot em `p_1, ..., p_r`):** ao visitar `p = p_idx`, todas as premissas de justificativas com alvo `p` pertencem a `{p_1, ..., p_{idx-1}}` e já estão **100% consolidadas e congeladas**.
  - **Definição exata de `premises_satisfied(j, S)` (`AND` interno — Adendo Formal §3.3 Fase 3.2):**
    `premises_satisfied(j, S)` é `TRUE` se e somente se `len(j.in_premises) >= 1` **E**, para **toda** premissa `(prop_i, target_i, pol_i) in j.in_premises`, o slice consolidado `sl = ConsolidatedSlice(prop_i, target_i, S)` (correspondência exata do alvo consultado `(prop_i, target_i)`, obtido por consolidação topológica prévia) satisfaz simultaneamente:
    1. `sl.quarantine_state == NONE`;
    2. `sl.open_conflict_ids == []`;
    3. `sl.slot_consistency_status not in {CONFLICTING_VALUES, DOMAIN_EXHAUSTED_BY_NEGATIONS, CONFLICTING_AFFIRM_INTERVALS, CONFLICTING_INTERVAL_NEGATION}`;
    4. **Polaridade explícita:**
       - se `pol_i == AFFIRM`: **`sl.raw_fde_value == T`** *(equivalente pela Tabela §4.4 a `sl.decision_status == SUSTAINED` com `quarantine_state == NONE`)*;
       - se `pol_i == NEGATE`: **`sl.raw_fde_value == F`** *(equivalente pela Tabela §4.4 a `sl.decision_status == CONTESTED` com `quarantine_state == NONE`)*.
    - **Regra anti-negação-por-falha:** **`sl.raw_fde_value == N` NUNCA satisfaz uma premissa `NEGATE`** (ausência de evidência não constitui refutação; `OUT-premises` estão proibidas em v0.1 por `D-015`).
  - **Combinação `OR` entre justificativas alternativas (`B6-R5`):** uma `Claim` elegível `c` de `p` entra como asserção derivada efetiva (`SUPPORTS` sobre `c`) sse existe ao menos uma `Justification j` com alvo `c` e `effective_justification_status(j, S) == EFFECTIVE_VALID`.
  - **Consolidação única de `p`:** combinam-se simultaneamente asserções diretas elegíveis e asserções derivadas efetivas de `p`, congelando definitivamente o estado de `p` na fatia `S`.

### 5.3 Teoremas 1 e 2 e Separação de Complexidade em Operações vs. Bits (Adendo §3.4 e §4)

- **Teorema 1 (Terminação e Unicidade do Ponto Fixo `X*`):** sob `INV-INF-01`, o algoritmo em 3 fases termina sempre e converge para o **único** ponto fixo `X*` de `T_S` sobre `P(J_cand(S))`.
- **Teorema 2 (Determinismo, Invariância à Ordem Topológica e à Permutação):** `DecisionMaterialTuple` e `ProvenanceTuple` são 100% invariantes à escolha da ordem topológica válida e a qualquer permutação de entrada.
- **Separação rigorosa de complexidade (operações vs. bits):**
  - **Complexidade em número de operações (comparações racionais/lexicográficas e operações de grafo):**
    - Gate de escrita (`APPEND_JUSTIFICATION`): `O(card(V_slot) + card(E_slot))`.
    - Kahn com *min-heap* em consulta: `O(card(V_slot) log card(V_slot) + card(E_slot))`.
    - Projeção `UNDERCUTS` por fatia: `O(card(Ev_S) log card(Ev_S) + card(U_S) log card(U_S) + card(J_S))`.
    - Operação interna por slot `NUMERIC_INTERVAL` por consulta distinta `(p, K)`: `O(n log n + m log m)` comparações racionais/lexicográficas.
    - Total temporal sobre `M_slices` fatias: `O(M_slices log M_slices + sum_{i=1}^{M_slices} T_slice(S_i))` — jamais reduzível a `O(V + E)` global.
  - **Complexidade em bits da aritmética racional (`Fraction`):**
    - Sejam `B` o comprimento máximo em bits dos numeradores e denominadores dos extremos racionais fornecidos na entrada e `M(B)` o custo em operações de bit de uma multiplicação inteira de `B` bits (para comparar `a/b < c/d` via `a*d < c*b`).
    - Como o motor v0.1 executa exclusivamente **comparações, interseções e subtrações de extremos já presentes na entrada** (sem adições ou multiplicações iteradas que produzam novos denominadores compostos), o tamanho em bits `B` **permanece estritamente limitado pelos dados de entrada** (sem crescimento exponencial de denominadores / *coefficient swell* no núcleo 1D v0.1).
    - Consequentemente, a complexidade em operações de bit do núcleo `NUMERIC_INTERVAL` por consulta distinta `(p, K)` é **`O((n log n + m log m) * M(B))`** (mais o custo de comparação lexicográfica de IDs `O(L_id)`). Em entradas patológicas com `B` arbitrariamente grande, o custo real em CPU escala com `M(B)` além de `n` e `m`.

---

## 6. Componente 5 — Avaliação Temporal por Fatias (`Scope` e Coalescência Ortogonal)

- Todo `Scope` e `QueryInterval` utiliza timestamps **RFC 3339 UTC estritos** (`valid_from < valid_to`; `valid_to == null` significa `+inf`; `InstantQuery` de duração zero rejeitada com `400 INVALID_TEMPORAL_INTERVAL`).
- O particionamento elementar `S_1, ..., S_m` (`m >= 1`) sobre `[q_start, q_end)` propaga as fronteiras de **todos** os `Claims`, `Evidences` (`SUPPORTS`, `CONTESTS`, `UNDERCUTS`) e `Justifications` de `{p_alvo} ∪ Anc(p_alvo)` via `thoth_memory.slot_dependency_validator.collect_ancestor_temporal_boundaries` (Ata M0 §5).
- **Coalescência ortogonal (REV7.1 §4.3):** duas fatias adjacentes coalescem **se e somente se** `DecisionMaterialTuple(S_i) == DecisionMaterialTuple(S_{i+1})` **E** `ProvenanceTuple(S_i) == ProvenanceTuple(S_{i+1})`.
- `overall_decision_status`: igual a `slices[0].decision_status` se `DecisionMaterialTuple` for constante em todas as fatias, ou `TEMPORALLY_SEGMENTED` caso contrário.
- `overall_provenance_status`: `PROVENANCE_UNIFORM` se `ProvenanceTuple` for constante em todas as fatias, ou `PROVENANCE_SEGMENTED` caso contrário.

---

## 7. Componente 6 — Aritmética Racional Exata (`Fraction` e Bijeção Wire)

- Cálculo interno exclusivamente em `fractions.Fraction` e sentinelas exatos `"-inf"` / `"+inf"` (zero `float`, zero `epsilon`, zero arredondamento no motor lógico ou hashes).
- Serialização canônica via `thoth_memory.thoth_norm_v1.serialize_fraction`: `"0/1"` ou `"n/d"` reduzido (`d > 0`, `gcd(abs(n), d) == 1`, sem `+`, sem zeros à esquerda).
- Entrada wire validada via `parse_canonical_rational_wire` e `validate_rational_interval_wire`: rejeita `"2/4"`, `"-0/1"`, `"01/2"`, floats, decimais, infinitos fechados e intervalos vazios/invertidos com `THOTH-ERR-SCHEMA-400`.

---

## 8. Componente 7 — Álgebra Exata 1D (`NUMERIC_INTERVAL`) e Seleção Canônica de Testemunhas (REV7.1 §4.2.2)

Preserva-se integralmente a definição normativa da REV7.1 §4.2.2 (`ACH-01` + `REV7.1-N4`), **sem alterações**:

1. **Semântica FDE numérica por testemunhas consistentes:**
   - `E+(K) <=> exists C subseteq A_set : C != vazio, Inter(C) != vazio, Inter(C) subseteq K`.
   - `E-(K) <=> (exists C subseteq A_set : C != vazio, Inter(C) != vazio, Inter(C) inter K == vazio) OR (K subseteq N_union(S))`.
2. **Teorema da Equivalência em até 2 Testemunhas (Helly 1D):**
   - `S_L = {I in A_set : lo_key(I) >= lo_key(K)}` e `S_R = {I in A_set : hi_key(I) <= hi_key(K)}`, com chaves totais exatas:
     - `lo_key(-inf) = (0, 0, 0)` e `lo_key(val, closed) = (1, val, 0 se closed senão 1)`;
     - `hi_key(val, closed) = (1, val, 1 se closed senão 0)` e `hi_key(+inf) = (2, 0, 0)`.
   - `E+(K)` equivale a `Uniao(S_L) ∩ Uniao(S_R) != vazio` (`1 <= len(W+) <= 2`); o ramo afirmativo de `E-(K)` equivale a `exists I in A_set : I ∩ K == vazio` (`len == 1`).
3. **Seleção Canônica de `W+` sem `epsilon` em `O(n log n)` operações (`O(n log n * M(B))` em bits):**
   - **Caso unitário (`len(W+) == 1`):** se `S_L ∩ S_R != vazio`, retorna `[min(claim_id em S_L ∩ S_R)]`.
   - **Caso par (`len(W+) == 2`, garantindo `S_L ∩ S_R == vazio`):** decomposição celular exata `(-inf, c_0), {c_0}, (c_0, c_1), ..., {c_{k-1}}, (c_{k-1}, +inf)` sobre as coordenadas finitas distintas de `S_L ∪ S_R`, transições determinísticas na coordenada `c_j` (`open-end` -> `closed-start` -> célula `{c_j}` -> `closed-end` -> `open-start` -> célula aberta seguinte) e *lazy min-heaps* `H_L`, `H_R` por `claim_id`, elegendo `best = min_X (min(u, v), max(u, v))` — comprovadamente o par lexicográfico mínimo global.
4. **Seleção Canônica de `W-` sem `epsilon` em `O(n + m log m)` operações:**
   - **Ramo afirmativo:** `W_neg_aff = [min(claim_id for I in A_set if I ∩ K == vazio)]` (ou `[]`).
   - **Ramo negativo (`K ⊆ N_union(S)`):** recorte `J'_r = J_r ∩ K` não vazio, ordenação por `(lo_key(J'_r), claim_id)`, escolha gulosa do máximo `hi_key(J')` com desempate pelo menor `claim_id` lexicográfico, avanço exato sem `epsilon` `next_cur = (1, best.hi, 1 se best.hi_closed senão 0)` (falha se `next_cur <= cur`), retornando `W_neg_cov` de cardinalidade mínima ordenado por `claim_id`.
   - **Campo final:** `positive_witness_claim_ids = W+` (`len in {0, 1, 2}`); `negative_witness_claim_ids = sorted(set(W_neg_aff ∪ W_neg_cov))`.
5. **Região factível exata:** `Feasible(S) = (Aff_Inter(S) se A_set != vazio senão U_pred) \ N_union(S)`, representada como lista canônica ordenada de intervalos racionais disjuntos e não adjacentes; se `A_set != vazio` e `Feasible(S) != vazio`, `slot_consistency_status = CONSISTENT_FEASIBLE_REGION` (inclusive quando `Feasible(S) = [[c, c]]`).

---

## 9. Componente 8 — `UNDERCUTS` 1-Nível e Revisão de Justificativas

- `Evidence(stance == UNDERCUTS)` exige `claim_id == null`, exatamente um de `(target_evidence_id, target_justification_id)` não nulo, proibição de aninhamento (`allow_nested_undercuts_v01 = false`), `quarantine_state` próprio e `intrinsic_status == ASSERTED_ACTIVE` na escrita.
- **Predicado fechado `eligible_undercutter(u, S, target)` (REV7.1 §3.2):** `TRUE` sse `(a)` `u.stance == UNDERCUTS` e `u.claim_id == null`, `(b)` `u.quarantine_state == NONE`, `(c)` `u.intrinsic_status == ASSERTED_ACTIVE`, `(d)` `Source[u.source_id].status == ACTIVE` e `reliability_tier != TIER_0_PROPOSAL_QUARANTINE`, `(e)` `covers(u.scope, S)`, `(f)` `u.scope.domain == target.scope.domain` e `u.scope.qualifiers == target.scope.qualifiers`, `(g)` identificador de alvo corresponde exatamente ao `Evidence` (`target.stance != UNDERCUTS`) ou `Justification` avaliado.
- **Precedência estrita de `undercutter_status` (REV7.1 §2.2):** (1) `NOT_IN_SCOPE`, (2) `QUARANTINED_INELEGIBLE`, (3) `RETRACTED`, (4) `SOURCE_INVALIDATED`, (5) `EFFECTIVE_ACTIVE_UNDERCUT`.
- **Segregação obrigatória:** undercutters aparecem exclusivamente em `active_undercutter_ids[]` e `undercutter_records[]`, nunca em `active_evidence_ids[]` nem em `evidence_state`.
- **Global vs. Escopado:** retratações e `Source.status ∈ {COMPROMISED, REVOKED}` têm efeito retroativo global na v0.1 (`D-014`); `UNDERCUTS` tem efeito estritamente escopado às fatias cobertas por `u.scope`.

---

## 10. Componente 9 — Identificabilidade Finita Canônica e Abstenção Fundamentada

Preserva integralmente REV7.1 §5 (`B5-R5`, `ACH-07`, `ACH-12`):
- `H_admissible` estritamente finito e enumerável em ordem determinística `enumeration_order_spec` com `max_hypotheses >= 1`. Domínio infinito -> `THOTH-ERR-SCHEMA-400:UNBOUNDED_HYPOTHESIS_DOMAIN_UNSUPPORTED_IN_V01`.
- Quatro saídas exaustivas: `ABSTAINED_UNIDENTIFIABLE` (parada antecipada em `observed_distinct_answer_count >= 2` com testemunhas canônicas), `ABSTAINED_UNRESOLVED_CONFLICT` (`enumeration_complete == true` e `total_consistent_hypothesis_count == 0`), `SUSTAINED` (`enumeration_complete == true` e `total_distinct_query_answer_count == 1`), `ABSTAINED_IDENTIFIABILITY_UNPROVEN` (`enumeration_complete == false` e `observed_distinct_answer_count < 2`).
- Separação obrigatória: quando `enumeration_complete == false`, `total_consistent_hypothesis_count == null` e `total_distinct_query_answer_count == null`.

---

## 11. Componente 10 — Integração Formal com a Persistência e Autenticação de M1.2 (`M2B-B05`)

1. **Snapshot transacional consistente de leitura (`ActivePath(head)`):** toda avaliação cognitiva lê `head_pointer` e todas as projeções materializadas (`sources`, `propositions`, `claims`, `evidences`, `justifications`, `conflicts`) dentro de uma **única transação de leitura SQLite consistente (`BEGIN DEFERRED` com modo somente leitura `mode=ro` / `PRAGMA query_only = ON`)**, garantindo visão atômica de um único ponto temporal `(head_event_seq, head_event_sha256, epoch_id)`. `PRAGMA query_only = ON` isoladamente apenas impede DML e não substitui a transação de leitura consistente.
2. **Digest canônico de escrita vinculado à operação (API exata de M1.2 / DEV6):**
   ```python
   canonical_payload_sha256 = compute_canonical_write_digest(
       contract_version="0.7.0-draft",
       target_layer=target_layer,
       operation=operation,
       payload=payload,
   )
   ```
3. **Atestação HMAC-SHA256 e política específica por operação:**
   - A emissão de `decision_attestation` usa exatamente `thoth_memory.attestation.sign_decision_attestation(...)` com `observed_head_event_seq`, `observed_head_event_sha256`, `canonical_payload_sha256`, `nonce` único, `ttl_seconds <= 60`, `issuer="thoth.cognitive"` e `audience="thoth.memory.write_policy"`.
   - **`semantic_write_permitted = True` jamais é emitido indiscriminadamente apenas porque uma consulta cognitiva retornou `SUSTAINED`:** a autorização depende de uma política explícita específica da operação (`operation`, `target_layer`, `payload`, regras de quarentena/fonte/escopo e resultado cognitivo aplicável), submetida ao `MemoryWritePolicyEngine.execute_semantic_write(...)` (`P-MEM-01`).
4. **Separação de avaliação M2-B vs. M5:** este marco valida exclusivamente a correção formal e o desempenho simbólico em **CPU pura** (`0` PyTorch, `0` GPU); nenhuma medição ou alegação sobre economia de tokens ou desempenho neural-cognitivo integrado pertence a M2-B (escopo de `M5`).
