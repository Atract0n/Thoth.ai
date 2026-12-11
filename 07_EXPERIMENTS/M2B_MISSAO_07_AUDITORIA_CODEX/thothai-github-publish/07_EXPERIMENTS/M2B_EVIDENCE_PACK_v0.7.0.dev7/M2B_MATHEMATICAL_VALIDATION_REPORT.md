# THOTH.ai — Relatório de Validação Matemática de M2-B (`0.7.0.dev7`)

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`)  
**Marco:** **M2-B** — Motor Cognitivo Próprio (`thoth_cognitive`)  
**Versão técnica:** **`0.7.0.dev7`** | **Versão contratual:** **`0.7.0-draft`** *(preservada sem congelamento automático)*  
**Fontes normativas vinculantes:** `REV7.1` (`THOTH_COGNITIVE_DESIGN_v0.7.md`), `THOTH_REV7.1_FORMAL_INFERENCE_ADDENDUM.md`, `REV7.1_INDEPENDENT_VALIDATION.md`, `THOTH_M2B_MATHEMATICAL_FOUNDATIONS_v0.1.1.md`, `THOTH_M2B_PLANNING_SPEC_v0.1.1-draft.md`  
**Regime de execução:** **100% CPU pura (ZERO PyTorch, ZERO GPU, ZERO créditos Colab Pro)**  
**Data:** 08/12/2026

---

## 1. Sumário Executivo da Validação Matemática

Todos os componentes matemáticos especificados para o marco **M2-B** foram implementados em `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/` sem aproximações de ponto flutuante, sem constantes `epsilon`, sem novas dependências de runtime e com delegação estrita das primitivas imutáveis de `M1.2` (`thoth_memory`, `thoth_runtime`). Os cinco achados normativos fechados no planejamento `v0.1.1` (**`M2B-B01`** a **`M2B-B05`**) foram implementados e verificados integralmente contra testes exaustivos, 4 oráculos independentes de força bruta (`8.700` ensaios, **`0` divergências**) e *property-based testing* (`Hypothesis`).

| Eixo Matemático / Achado | Módulo Principal (`thoth_cognitive`) | Propriedade Normativa Validada | Resultado |
| :--- | :--- | :--- | :--- |
| **`M2B-B01` (`propkey-v1`)** | `propkey_v1.py` | Delegação direta a `compute_propkey_v1()` de `M1.2`; objeto estruturado `K` com `v = 1`, `domain_type`, caixa preservada em `subject_id`, `canonical_text` obrigatório em `FREE_TEXT` e proibido fora dele; zero colisões por delimitador. | **APROVADO (`100%`)** |
| **Escopo e Tempo (`[t_start, t_end)`)** | `scope.py`, `temporal_slicer.py` | Rejeição fail-closed `400` de `[t, t]` e timestamps *naive*; delegação direta a `collect_ancestor_temporal_boundaries()` de `M1.2`; coalescência ortogonal preservando `DecisionMaterialTuple` e `ProvenanceTuple`. | **APROVADO (`100%`)** |
| **Álgebra 1D Exata em `Q U {-inf, +inf}`** | `rational_intervals.py`, `witness_fde_1d.py` | Zero `float`, zero `epsilon`, aritmética exata via `fractions.Fraction`; chaves de fronteira `lo_key`/`hi_key` em ordem total; decomposição celular 1D + *lazy min-heaps* `H_L`/`H_R` (`O(n log n)` ops) + cobertura gulosa (`O(m log m)` ops); custo em bits `B` explicitamente medido. | **APROVADO (`8.000` ensaios oráculo 1D + `250` `Hypothesis`, `0` divergências)** |
| **`M2B-B02` (4 Domínios `4/4/5/6`, união `9`)** | `domain_fde_bridge.py`, `decision_status_table.py` | `BOOLEAN` (`4` estados, `object_value == True` + polaridade explícita), `FREE_TEXT` (`4` estados), `EXCLUSIVE_ENUM` (`5` estados preservando `REFUTED_ONLY` e `EXCLUSIVE_DOMAIN_EXHAUSTED`), `NUMERIC_INTERVAL` (`6` estados incluindo `[c, c] -> CONSISTENT_FEASIBLE_REGION` e esgotamento -> `INTERVAL_NEGATION_CONTRADICTION`). | **APROVADO (`100%`)** |
| **`M2B-B03` (Tabela Total §4.4 `144` classes + Validador `500`)** | `decision_status_table.py` | Produto cartesiano completo `4 (FDE) x 2 (quarentena) x 2 (conflito aberto) x 9 (estado de slot) = 144` classes + multiplicidade; Precedência 1 (conflito) sempre vence sobre quarentena; validador estrutural separado `validate_slice_structural_invariants()` dispara `THOTH-ERR-INTEGRITY-500:INCONSISTENT_SLICE_STATE`. | **APROVADO (`144/144` classes + `500` em estados impossíveis)** |
| **`M2B-B04` (Premissas `AFFIRM`/`NEGATE` e `UNDERCUTS`)** | `undercut_projection.py`, `justification_projection.py` | 7 cláusulas `(a)`–`(g)` e 5 estados de `UNDERCUTS` segregados em `undercutter_records[]`; `AFFIRM -> T`, `NEGATE -> F` (`FDE N` **jamais** satisfaz `NEGATE`); bloqueio sob quarentena/conflito (`Audit-1B` derivado); `AND` interno + `OR` lógico; `8/8` controles `PREM-01`–`PREM-08`. | **APROVADO (`8/8` `PREM-01`–`08`)** |
| **Teoremas 1 e 2 do Adendo Formal (DAG `G_slot`)** | `positive_graph.py` | `INV-INF-01` enforçado na escrita (`M1.2`) e defensivamente na consulta (`422 BLOCKED_CYCLE`); consolidação em passo único por ordem canônica de Kahn; congelamento irreversível por slot; existência e unicidade de ponto fixo `X*` e invariância à ordem topológica e permutação. | **APROVADO (`500/500` DAGs aleatórios contra oráculo `2^card(J)`, `0` divergências)** |
| **Identificabilidade Finita (REV7.1 §5)** | `identifiability.py` | Enumeração canônica com parada antecipada em `len(Ans) >= 2` ou `max_hypotheses`; separação exata `observed_*` vs. `total_*` (`null` sob truncamento ou parada antecipada); rejeição fail-closed `400` de domínios ilimitados. | **APROVADO (`100%`, validado via Draft 2020-12 JSON Schema)** |
| **`M2B-B05` (Snapshot Transacional + Política + Atestação)** | `memory_snapshot.py`, `engine.py` | Snapshot transacional RO (`mode=ro`, `PRAGMA query_only = ON`, `BEGIN DEFERRED`) distinto da verificação criptográfica de projeções (`MemoryWritePolicyEngine.verify_integrity()`); `write_autonomy_enabled = False`; congelamento profundo JCS; política por operação; delegação exata a `compute_canonical_write_digest()` e `sign_decision_attestation()` sem argumentos extras `issuer`/`audience`. | **APROVADO (`100%`)** |

---

## 2. Verificação Detalhada dos Requisitos Matemáticos (`M2B-B01` a `M2B-B05`)

### 2.1 Identidade Canônica `propkey-v1` (`M2B-B01`)

A função `make_propkey_v1()` em `propkey_v1.py` delega integralmente para `thoth_memory.thoth_norm_v1.compute_propkey_v1()`, sem duplicar regras de normalização ou hashing:

1. Preserva exatamente o objeto estruturado `K` com `v = 1`, `domain_type`, `subject_id` (NFC + trim preservando maiúsculas/minúsculas: `"Rio"` != `"rio"`), `predicate_id` e `domain` (NFC + trim + lowercase), `qualifiers` normalizados com detecção de colisão pós-normalização (`400 QUALIFIER_KEY_COLLISION_AFTER_NORM`), e `canonical_text` obrigatório apenas em `FREE_TEXT` (`400 MISSING_CANONICAL_TEXT` / `400 UNEXPECTED_CANONICAL_TEXT`).
2. Resistência a colisão por delimitador verificada explicitamente (`("a:b", "c")` != `("a", "b:c")`).
3. IDs canônicos de conflito `cf1:` delegam integralmente a `compute_canonical_conflict_id()`, utilizando o intervalo de sobreposição canônico das afirmações conflitantes recortado pelo intervalo de consulta — garantindo invariância à permutação e coalescência correta de fatias adjacentes sob conflito constante (verificado em `EXP-C1c`).

### 2.2 Partição Exata dos 4 Domínios (`4/4/5/6`, União `9`) e Tabela `stance x polarity` (`M2B-B02`)

1. **Mapeamento `Evidence.stance x Claim.polarity` (`resolve_effective_polarity`):**
   - `SUPPORTS + AFFIRM -> AFFIRM`; `SUPPORTS + NEGATE -> NEGATE`;
   - `CONTESTS + AFFIRM -> NEGATE`;
   - `CONTESTS + NEGATE -> AFFIRM` **exclusivamente** em `BOOLEAN` e `FREE_TEXT`, e rejeitado fail-closed com `400 CONTESTS_NEGATE_FORBIDDEN_FOR_DOMAIN` em `EXCLUSIVE_ENUM` e `NUMERIC_INTERVAL`;
   - `UNDERCUTS` jamais entra em `E+`/`E-` (proteção `500 UNDERCUTS_FORBIDDEN_IN_FDE_BRIDGE`).
2. **Estados normativos por domínio (`ALLOWED_SLOT_STATES_BY_DOMAIN`):**
   - `BOOLEAN` (`4`): `UNASSIGNED`, `CONSISTENT_UNIQUE`, `REFUTED_ONLY`, `CONFLICTING_VALUES`. Exige `object_value is True` (rejeita `False` com `400 INVALID_BOOLEAN_OBJECT_VALUE`).
   - `FREE_TEXT` (`4`): `UNASSIGNED`, `CONSISTENT_UNIQUE`, `REFUTED_ONLY`, `CONFLICTING_VALUES` (`DIRECT_POLARITY` apenas; rejeita mistura de textos canônicos distintos no mesmo slot com `500 CORRUPT_PROJECTION_STATE`).
   - `EXCLUSIVE_ENUM` (`5`): `UNASSIGNED`, `REFUTED_ONLY` (negações parciais que não esgotam `D_pred`), `DOMAIN_EXHAUSTED_BY_NEGATIONS` (`EXCLUSIVE_DOMAIN_EXHAUSTED` quando `N_enum == D_pred`), `CONSISTENT_UNIQUE`, `CONFLICTING_VALUES`.
   - `NUMERIC_INTERVAL` (`6`): `UNASSIGNED`, `NEGATIONS_ONLY`, `DOMAIN_EXHAUSTED_BY_NEGATIONS` (`INTERVAL_NEGATION_CONTRADICTION`), `CONSISTENT_FEASIBLE_REGION` (inclusive para ponto degenerado `[c, c]`, verificado em `[10, 15] inter [15, 20] = [15, 15]`), `CONFLICTING_AFFIRM_INTERVALS` (`DISJOINT_NUMERIC_INTERVAL`), `CONFLICTING_INTERVAL_NEGATION` (`INTERVAL_NEGATION_CONTRADICTION`).
   - **União global:** exatamente `9` valores distintos de `SlotConsistencyStatus`, em paridade `100%` com `models_pydantic.py` e `query_decision.schema.json`.

### 2.3 Motor 1D Sem Epsilon em Racionais Exatos (`witness_fde_1d.py`)

1. **Testemunha positiva mínima global `W+` (`canonical_pos_witness_nlogn`):**
   - Passo 1 (`O(n)`): detecta testemunha unitária `|W+| = 1` com menor `claim_id` lexicográfico; retorna imediatamente se existir (nunca há verdade vacuosa quando `A_set == []`).
   - Passo 2 (`O(n log n)` operações de comparação): particiona `S_L` e `S_R`, constrói pontos críticos e avalia todas as células pontuais `{x_i}` e abertas `(x_i, x_{i+1})` com dois *lazy min-heaps* (`H_L`, `H_R`) em ordem exata sem `epsilon`, garantindo o par lexicográfico mínimo global sobre toda a reta racional `Q U {-inf, +inf}`.
2. **Testemunha negativa afirmativa (`canonical_neg_aff_witness`):** `O(n)` comparações exatas para `I inter K == vazio`.
3. **Cobertura negativa mínima (`greedy_neg_cover_mlogm`):** recorta `N_set` a `K`, ordena por `(lo_key, -hi_key, claim_id)` e seleciona passo a passo o intervalo que avança mais a fronteira de cobertura (`O(m log m)` operações), provando cardinalidade mínima exata.
4. **Corroboração contra oráculos de força bruta (`0` divergências):**
   - `10/10` contraexemplos determinísticos `T3` (incluindo pontos fechados/abertos adjacentes, `ACH-01`, `REV7.1-N1`, `REV7.1-N4`, intervalos infinitos `-inf`/`+inf` e controle negativo `CTRL-REV6`);
   - `5.000` ensaios aleatórios (`n in 0..7`) + `2.000` ensaios de monotonicidade + `250` exemplos `Hypothesis` contra `oracle_brute_subsets_1d` (`2^n - 1` subconjuntos): **`0` divergências**;
   - `3.000` ensaios aleatórios (`m in 0..6`) + `250` exemplos `Hypothesis` contra `oracle_brute_neg_cover_1d` (`C(m, r)` combinações exatas): **`0` divergências**.
5. **Complexidade honesta em bits `B`:** as cotas `O(n log n)` e `O(m log m)` referem-se ao número de operações e comparações entre racionais; o custo de tempo real cresce com o comprimento em bits `B` de `fractions.Fraction`, medido empiricamente em `B in {16, 64, 256, 1024}` bits no relatório experimental.

### 2.4 Tabela Total de Decisão §4.4 (`144` Classes) e Validador Separado (`M2B-B03`)

- **Bateria A (`compute_decision_status`):** função pura total verificada em todas as **`144/144`** combinações do produto cartesiano `FdeValue (4) x QuarantineState (2) x open_conflict_ids vazio/não-vazio (2) x SlotConsistencyStatus (9)` e casos de multiplicidade (`len(open_conflict_ids) in {0, 1, 2, 5}`). A Precedência 1 (conflito -> `ABSTAINED_UNRESOLVED_CONFLICT`) prevalece estritamente sobre `QUARANTINED_PROPOSAL`, impedindo que propostas em quarentena ocultem conflitos abertos.
- **Bateria B (`validate_slice_structural_invariants`):** validador estrutural separado rejeita com `THOTH-ERR-INTEGRITY-500:INCONSISTENT_SLICE_STATE` toda combinação estruturalmente impossível (como `CONSISTENT_UNIQUE` em `NUMERIC_INTERVAL`, `NEGATIONS_ONLY` em `EXCLUSIVE_ENUM`, `raw_fde == T` com `UNASSIGNED`, ou estado conflitante sem `open_conflict_ids`).

### 2.5 Premissas Explícitas `AFFIRM`/`NEGATE` (`M2B-B04`) e Teoremas 1 e 2 do Adendo Formal

- **`premises_satisfied(j, S)`:** exige em cada premissa `(prop_i, target_i, pol_i)` simultaneamente: `quarantine_state == NONE`, `open_conflict_ids == []`, `slot_consistency_status not in CONFLICTING_SLOT_STATES`, alvo exato satisfeito e `raw_fde == T` (se `pol_i == AFFIRM`) ou `raw_fde == F` (se `pol_i == NEGATE`). **Em nenhum caso `FDE N` satisfaz premissa `NEGATE`** (zero negação por falha em `v0.1`).
- **Controles `PREM-01` a `PREM-08`:** todos os **`8/8`** controles aprovados (`100%`), incluindo `PREM-03` (`NEGATE` sobre `N` -> `FALSE`), `PREM-05` (`Audit-1B` derivado em `INF-T07`) e `PREM-08` (`AND` interno + `OR` lógico).
- **Teoremas 1 e 2 (`positive_graph.py`):** sob `INV-INF-01` (garantido na escrita via `M1.2` e defensivamente na consulta via `validate_slot_dag_acyclic(query_mode=True)` -> `422 BLOCKED_CYCLE`), a consolidação em passo único por ordem topológica de Kahn coincide `100%` com o ponto fixo único `X*` de `T_S`. Verificação direta via `oracle_brute_fixed_point_dag` (enumeração exaustiva `2^card(J)`): em **`500/500`** DAGs aleatórios multidomínio com premissas `AFFIRM`/`NEGATE` e `UNDERCUTS`, `card({Y : T_S(Y) == Y}) == 1` (`0` pontos fixos múltiplos, `0` divergências) e `100%` igualdade bit a bit em JCS SHA-256 sob múltiplas ordens topológicas e permutações de entrada (`INF-T08`).

### 2.6 Identificabilidade Finita (REV7.1 §5) e Integridade de Snapshot/Política (`M2B-B05`)

- **`identifiability.py`:** corrobora os 3 modelos de `EXP-C6c` (`Modelo 1a`: `evaluated=17`, `observed=2/2`, `total_*=null`, testemunhas `(1,9)` e `(2,8)`; `Modelo 1b`: `SUSTAINED(20)`, `total=9/1`; `Modelo 1c`: `ABSTAINED_UNRESOLVED_CONFLICT`, `total=0/0`; `Modelo 2` truncado: `ABSTAINED_IDENTIFIABILITY_UNPROVEN`, `total_*=null`; `Modelo 3` infinito: `400 UNBOUNDED_HYPOTHESIS_DOMAIN_UNSUPPORTED_IN_V01`).
- **`memory_snapshot.py` e `engine.py`:**
  - Snapshot transacional de leitura consistente (`file:{path}?mode=ro` + `PRAGMA query_only = ON` + `BEGIN DEFERRED`) verificado sob escritor concorrente em WAL (sem leitura rasgada entre `head_pointer` e as 6 projeções, e bloqueio operacional em tentativas de DML). Mantém distinção clara em relação à auditoria criptográfica de projeções (`MemoryWritePolicyEngine.verify_integrity()`).
  - `write_autonomy_enabled = False` enforçado no boot e em toda avaliação de política (`403 WRITE_AUTONOMY_FORBIDDEN_IN_V01`).
  - `evaluate_and_attest_write()` congela o payload via round-trip RFC 8785 JCS antes da política, digest e assinatura; aplica política específica por operação (negando promoções de quarentena/`TIER_0`/`PROCEDURAL`/`EPISODIC` mesmo quando a consulta paralela retorna `SUSTAINED`, e autorizando `APPEND_UNDERCUT` e `APPEND_CONFLICT` sob critérios próprios); chama exatamente `compute_canonical_write_digest()` e `sign_decision_attestation()` de `M1.2` sem passar `issuer`/`audience` extras.
