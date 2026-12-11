# THOTH_M2B_PLANNING_SPEC_v0.1-draft — Especificação de Planejamento do Motor Cognitivo Próprio (M2-B)

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`)  
**Marco alvo:** **M2-B** — Motor Cognitivo Simbólico-Paraconsistente (`03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/`)  
**Baseline técnico herdado:** **`0.7.0.dev6`** *(M2-A encerrado e aprovado)* + núcleo imutável **M1.2 (`0.7.0.dev3`)**  
**Versão contratual vigente:** **`0.7.0-draft`** *(preservada integralmente, sem congelamento automático)*  
**Status do documento:** **`v0.1-draft`** *(preparação documental da Missão 04 — implementação de código BLOQUEADA até validação independente do ChatGPT e autorização expressa do responsável)*  
**Data:** 08/12/2026  
**Localização oficial:** `11_DOCUMENTATION/THOTH_M2B_PLANNING_SPEC_v0.1-draft.md`

---

## 1. Propósito, Princípio de Não-Redesenho e Escopo de Governança

Esta especificação traduz os requisitos normativos já aprovados na **Carta de Fundação v0.1**, na **Ata de Aprovação M0 (`D-007`–`D-022`)**, na **REV7.1** (`THOTH_COGNITIVE_DESIGN_v0.7.md`, `THOTH_INTERFACE_CONTRACTS_v0.7.md`, `THOTH_EXPERIMENT_PLAN_v0.7.md`, `THOTH_IMPLEMENTATION_ROADMAP_v0.7.md`, `THOTH_TECHNICAL_SPEC_v0.8.md`) e no **`THOTH_REV7.1_FORMAL_INFERENCE_ADDENDUM.md`** em um plano executável, verificável e desacoplado de engenharia de software para o marco **M2-B**.

### 1.1 Regras Vinculantes de Governança

1. **Zero redesenho arquitetural:** nenhuma regra lógica, domínio de valor, enum de contrato `0.7.0-draft`, invariante `INV-01`–`INV-10` ou teorema `INV-INF-01` é alterado por este planejamento.
2. **Isolamento total do baseline `0.7.0.dev6`:** nenhuma linha de `_M2A_DEV6_WORKSPACE/`, `07_EXPERIMENTS/M2A_EVIDENCE_PACK_v0.7.0.dev6/` ou dos `40/40` arquivos do núcleo M1.2 será modificada retroativamente. Quando a implementação de M2-B for expressamente autorizada, ocorrerá em workspace Git isolado dedicado (`_M2B_WORKSPACE/`), com versão técnica própria (ex.: `0.7.0.dev7` para a linha M2-B, preservando `0.7.0-draft` como versão contratual).
3. **Execução 100% em CPU pura (Zero GPU / Zero PyTorch):** todo o motor cognitivo M2-B opera estritamente em CPU com Python padrão e dependências leves já auditadas em M1.2 — zero créditos de GPU consumidos, zero importação de `torch`, `safetensors` ou `thoth_neural`.
4. **Separação estrita de hipóteses não validadas:** otimizações classificadas como `Proposta ainda não validada` em `THOTH_RESEARCH_INVENTORY_v0.1.md` (`E-06`, `E-09`, `E-12`, `E-16`, `E-18`, `E-20`) ficam **explicitamente excluídas** do baseline v0.1 de M2-B.

### 1.2 Matriz de Escopo (In-Scope vs. Out-of-Scope)

| In-Scope (Obrigatório em M2-B) | Out-of-Scope (Explicitamente Excluído / Adiado) |
|---|---|
| Lógica paraconsistente Belnap–Dunn FDE (`{T, F, B, N}`, sem EFQ). | `P-REV-01`, `OUT-premises`, `UNDERCUTS` aninhados, `InstantQuery`, `REC-02` (`D-015`). |
| Proposições `propkey-v1` + evidências + proveniência ortogonal (`DecisionMaterialTuple` vs. `ProvenanceTuple`). | Semânticas não-acíclicas: WFS, ASP, Dung, AGM, ciclos estratificados (`D-015`). |
| Preservação de contradições (`5` `conflict_type`, `9` `slot_consistency_status`, `4` domínios, `cf1:` canônico). | Intervalos multidimensionais (`d >= 2`) e provas mecanizadas em Lean/Coq. |
| Inferência por DAG de slots `G_slot` em 3 fases (Adendo Formal + `INV-INF-01` + Kahn canônico). | Adaptador neural-simbólico completo `thoth.adapter` (`M5` / `D-017`). |
| Avaliação temporal por fatias semi-abertas `[valid_from, valid_to)` com propagação de fronteiras ancestrais e coalescência ortogonal. | Alterações em `02_NEURAL_MODEL`, `06_TRAINING`, `schema.sql` de M1.2 ou JSON Schemas `0.7.0-draft`. |
| Aritmética racional exata (`Fraction`) + formato wire canônico + álgebra 1D `O(n log n)` / `O(m log m)` sem `epsilon`. | Corpus linguístico real, treinamento neural, `A-Small`, `M3`–`M6`, pesos externos. |
| `UNDERCUTS` 1-nível (`claim_id = null`), `AND`/`OR` de justificativas, retroatividade global vs. escopada. | Cache persistente cross-query (`E-18`) ou manutenção incremental do DAG (`E-06`). |
| Identificabilidade finita canônica (`4` saídas exaustivas, `observed_*` vs. `total_*`, rejeição de domínio infinito). | Congelamento automático de `0.7.0-draft` ou publicação pública (`D-019`). |
| Integração somente leitura com SQLite M1.2 (`ActivePath(head)`) + emissão de `ValidationDecisionResponse` com atestação HMAC-SHA256 para `P-MEM-01`. | Escrita SQL direta (`INSERT`/`UPDATE`/`DELETE`) pelo motor cognitivo (proibida pela fronteira *deep-freeze*). |
| Baselines comparativos (`B1a`, `B1b`, `B2`, `B3`) + suíte integral `EXP-C1a`–`EXP-C9` e `INF-T01`–`INF-T10` em CPU pura. | Execução em GPU ou Google Colab. |

---

## 2. Arquitetura Modular de `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/`

A estrutura abaixo segue integralmente os **14 módulos normativos** definidos em `THOTH_IMPLEMENTATION_ROADMAP_v0.7.md` §3, acrescentando apenas dois módulos finos de fronteira operacional (`memory_snapshot.py` para leitura imutável do SQLite M1.2 e `engine.py` como fachada pública coesa).

### 2.1 Fluxo Arquitetural e Fronteiras de Isolamento

```mermaid
flowchart TD
    DB["SQLite M1.2 (ActivePath head_pointer, event_log, projections)"] -->|"Leitura estrita RO"| SNAP["memory_snapshot.py (CognitiveGraphSnapshot imutável)"]
    SNAP --> SLICER["temporal_slicer.py (collect_ancestor_temporal_boundaries + coalescência)"]
    SLICER -->|"Para cada fatia elementar S_i"| P1["Fase 1: undercut_projection.py (U_ev, U_just, undercutter_records)"]
    P1 --> P2["Fase 2: positive_graph.py (Subgrafo G_slot ancestral + Kahn min-heap)"]
    P2 --> JPROJ["justification_projection.py (AND premissas consolidadas + OR alternativo)"]
    JPROJ --> BRIDGE["domain_fde_bridge.py (BOOLEAN, FREE_TEXT, EXCLUSIVE_ENUM, NUMERIC_INTERVAL)"]
    BRIDGE --> W1D["witness_fde_1d.py + rational_intervals.py (Células 1D O(n log n) + Guloso O(m log m))"]
    W1D --> DTAB["decision_status_table.py (Tabela total 4x2x9 + fail-closed 500)"]
    DTAB --> MAT["material_aggregation.py (DecisionMaterialTuple + ProvenanceTuple)"]
    MAT -->|"Coalescência ortogonal"| OUT["engine.py -> QueryDecisionModel (0.7.0-draft)"]
    IDENT["identifiability.py (H_admissible finito canônico)"] --> OUTID["engine.py -> IdentifiabilityDecisionModel (0.7.0-draft)"]
    OUT -->|"Assinatura HMAC-SHA256 (observed_head)"| ATT["ValidationDecisionResponseModel -> P-MEM-01 (M1.2 Write Policy)"]
    NEURAL["02_NEURAL_MODEL / PyTorch / GPU"] -.->|"ZERO ACOPLAMENTO EM M2-B"| OUT
```

### 2.2 Catálogo Detalhado dos Módulos de `thoth_cognitive`

| # | Módulo (`03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/`) | Responsabilidade Exata | Primitivas Reutilizadas de M1.2 (`thoth_memory` / `thoth_runtime`) |
|---:|---|---|---|
| 1 | `scope.py` | Estruturas imutáveis `ScopeRecord` e `QueryIntervalRecord`; predicado `covers(scope, slice_interval)`; verificação de sobreposição temporal `[a, b)` com rejeição de duração zero ou invertida. | `parse_strict_utc_rfc3339`, `format_utc_rfc3339`, `validate_positive_temporal_interval`, `scopes_temporally_overlap` |
| 2 | `propkey_v1.py` | Fachada canônica de identidade de proposição (`pk1:`) e conflito (`cf1:`), sem duplicação de normalização ou hashing. | `compute_propkey_v1`, `compute_canonical_conflict_id`, `normalize_qualifiers` |
| 3 | `entities.py` | Dataclasses imutáveis (`frozen=True, slots=True`) para `SourceRecord`, `PropositionRecord`, `ClaimRecord`, `EvidenceRecord`, `JustificationRecord`, `ConflictRecord`, `QueryTargetSpec` (ex.: valor alvo ou intervalo `K` em `NUMERIC_INTERVAL`) e `CognitiveGraphSnapshot`. | Enums de `thoth_runtime.models_pydantic` |
| 4 | `rational_intervals.py` | Aritmética racional exata em `Q ∪ {-inf, +inf}` via `fractions.Fraction`; `RationalIntervalExact`; chaves ordenadas `lo_key`/`hi_key` sem `epsilon`; `is_empty`, `intersect`, `subset_of`, `subtract`, `union_canonical`, `is_point`, validação contra `U_pred` e `unit_si`. | `serialize_fraction`, `parse_canonical_rational_wire`, `validate_rational_interval_wire` |
| 5 | `witness_fde_1d.py` | Ponte `Evidence -> FDE` para `NUMERIC_INTERVAL` (`ACH-01` + `REV7.1-N4`): testemunho positivo unitário `O(n)`, decomposição celular 1D + *lazy min-heaps* `H_L`/`H_R` para `W+` lex-mínimo (`O(n log n)`), cobertura gulosa mínima sem `epsilon` para `K ⊆ N_union` e `W-` (`O(m log m)`), detecção de `DISJOINT_NUMERIC_INTERVAL` / `INTERVAL_NEGATION_CONTRADICTION` e cálculo de `feasible_region_exact`. | `rational_intervals.py`, `ThothError` |
| 6 | `temporal_slicer.py` | Construção da partição elementar `[t_0, t_1), ..., [t_{M-1}, t_M)` propagando todas as fronteiras dos slots ancestrais em `G_slot`; coalescência ortogonal estrita (`DecisionMaterialTuple` AND `ProvenanceTuple`); cálculo de `overall_decision_status` e `overall_provenance_status`. | `collect_ancestor_temporal_boundaries`, `SlotEdge` |
| 7 | `domain_fde_bridge.py` | Despachante unificado para os 4 domínios (`BOOLEAN`, `FREE_TEXT`, `EXCLUSIVE_ENUM`, `NUMERIC_INTERVAL`): avalia claims elegíveis + conclusões justificadas na fatia `S`, gera `raw_fde_value`, `slot_consistency_status`, `feasible_region_exact`, lista de conflitos canônicos (`cf1:`) e `FdeWitnesses` ordenados. | `witness_fde_1d.py`, `compute_canonical_conflict_id`, `normalize_free_text` |
| 8 | `undercut_projection.py` | **Fase 1 pré-DAG:** avalia `eligible_undercutter(u, S, target)` sob as 6 condições normativas, gera mapa `U_ev(e, S)` e `U_just(j, S)`, calcula `EffectiveEvidenceStatus` exclusivamente para evidências diretas (`SUPPORTS`/`CONTESTS`) e constrói `active_undercutter_ids[]` + `undercutter_records[]` ordenados por `undercutter_id`. | Enums `UndercutterStatus`, `EffectiveEvidenceStatus`, `ReliabilityTier`, `SourceStatus` |
| 9 | `justification_projection.py` | Avalia elegibilidade de cada `Justification j` na fatia `S`: `ASSERTED_ACTIVE`, `covers(j.scope, S)`, `not U_just(j, S)`, verificação **AND** de `in_premises` sobre o estado já consolidado de predecessores em `G_slot` (`SUSTAINED`, `raw_fde_value == T`, `quarantine_state == NONE`, zero conflitos abertos, match de valor/intervalo); aplica **OR lógico** entre provas alternativas. | `scope.py`, `entities.py` |
| 10 | `material_aggregation.py` | Montagem e validação canônica de `DecisionMaterialTuple(S_i)` e `ProvenanceTuple(S_i)`, impondo ordenação lexicográfica estrita em todos os arrays, segregação absoluta de undercutters e construção de `PropositionSliceModel` compatível com JSON Schema `0.7.0-draft`. | `PropositionSliceModel`, `ProvenanceTupleModel`, `UndercutterRecordModel`, `FdeWitnessesModel` |
| 11 | `decision_status_table.py` | Função total `compute_decision_status(raw_fde_value, quarantine_state, slot_consistency_status, open_conflict_ids)` com precedência determinística e guarda fail-closed `THOTH-ERR-INTEGRITY-500:INCONSISTENT_SLICE_STATE`. | `FdeValue`, `QuarantineState`, `SlotConsistencyStatus`, `DecisionStatus`, `ThothError` |
| 12 | `identifiability.py` | Avaliador de identificabilidade finita canônica (`evaluate_identifiability`): valida finitude/enumerabilidade (`THOTH-ERR-SCHEMA-400:UNBOUNDED_HYPOTHESIS_DOMAIN_UNSUPPORTED_IN_V01`), executa enumeração determinística (`enumeration_order_spec`) até `max_hypotheses` ou parada antecipada (`len(Ans) >= 2`), computa `observation_set_sha256` via RFC 8785 JCS, impõe `total_* = null` quando `enumeration_complete == false`. | `sha256_jcs`, `IdentifiabilityDecisionModel`, `ObservationModelRefModel` |
| 13 | `positive_graph.py` | **Fase 2 do Adendo Formal:** extração do subgrafo ancestral `G_slot(S, p_alvo)`, defesa em profundidade de aciclicidade (`validate_slot_dag_acyclic(query_mode=True)` -> `THOTH-ERR-CYCLE-422:BLOCKED_CYCLE`), travessia topológica única de Kahn, consolidação de cada slot exatamente uma vez e suporte a memoização intra-consulta desativável (`use_memoization: bool = True`). | `validate_slot_dag_acyclic`, `SlotEdge`, `ThothError` |
| 14 | `baselines.py` | Implementação controlada dos 4 baselines formais de `THOTH_EXPERIMENT_PLAN_v0.7.md` (`B1a` lógico clássico com rejeição explícita de contradições, `B1b` clássico irrestrito com explosão EFQ, `B2` *Last-Write-Wins* com sobrescrita silenciosa, `B3` Belnap–Dunn FDE puro sem grafo de justificativas) para comparação controlada em `EXP-C1a`–`EXP-C7`. | `entities.py`, `scope.py` |
| 15 | `memory_snapshot.py` | Carregador **estritamente somente leitura** de `ActivePath(head)` a partir do banco SQLite M1.2 (`sqlite3.connect(f"file:{path}?mode=ro", uri=True)` ou conexão existente em modo `PRAGMA query_only = ON`), lendo `head_pointer`, `sources`, `propositions`, `claims`, `evidences`, `justifications`, `conflicts` com ordenação `ORDER BY` determinística e validação de integridade estrutural. | `schema.sql` (leitura), `loads_strict_json`, `ThothError` |
| 16 | `engine.py` | Fachada pública `ThothCognitiveEngine`: coordena `evaluate_query`, `evaluate_identifiability`, `evaluate_and_attest_write` (emite `ValidationDecisionResponseModel` com `decision_attestation` HMAC-SHA256 vinculado a `observed_head` pronto para `MemoryWritePolicyEngine.execute_semantic_write`) e impõe orçamento cooperativo de `timeout_ms`. | `QueryDecisionModel`, `ValidationDecisionResponseModel`, `sign_decision_attestation`, `compute_canonical_write_digest`, `ThothSchemaRegistry` |

---

## 3. Contratos de Interface, Integração com M1.2 e Fronteira *Deep-Freeze*

### 3.1 Preservação Integral do Núcleo M1.2 (`40/40` Arquivos Imutáveis)

O pacote `thoth_cognitive` integra-se aos pacotes existentes `thoth_memory` e `thoth_runtime` **exclusivamente por importação de APIs públicas e validação de schemas `0.7.0-draft`**, sob as seguintes regras invioláveis:

1. **Zero modificação em `04_MEMORY/src/thoth_memory/` e `09_INTEGRATION_RUNTIME/schemas/v0.7.0/`.**
2. **Zero DML direto pelo motor cognitivo:** `memory_snapshot.py` abre ou consulta o SQLite com `PRAGMA query_only = ON`. Qualquer tentativa acidental de escrita SQL dispara erro imediato no driver SQLite.
3. **Validação produtor/consumidor de ponta a ponta:** toda resposta emitida por `ThothCognitiveEngine` (`QueryDecisionModel`, `IdentifiabilityDecisionModel`, `ValidationDecisionResponseModel`) passa por validação estrita de modelo Pydantic e, nos testes de contrato, por validação direta contra `ThothSchemaRegistry.validate("query_decision.schema.json", ...)` (JSON Schema Draft 2020-12).
4. **Fluxo de escrita atestada (`P-MEM-01`):** para operações semânticas de escrita que requeiram decisão cognitiva (ex.: registrar `APPEND_CONFLICT` detectado ou validar `APPEND_CLAIM`/`APPEND_JUSTIFICATION`), o motor cognitivo:
   - lê o `observed_head = (head_event_seq, head_event_sha256, epoch_id)` do snapshot;
   - executa `evaluate_query(...)`;
   - calcula `payload_sha256 = compute_canonical_write_digest(operation, target_layer, payload)`;
   - assina `decision_attestation` com `sign_decision_attestation(...)` usando chave ativa do `HmacKeyring`, vinculando `observed_head`, `semantic_write_permitted`, `nonce`, `issued_at_utc` e `expires_at_utc` (`<= 60 s`);
   - retorna `ValidationDecisionResponseModel` para que a camada chamadora submeta a `MemoryWritePolicyEngine.execute_semantic_write(...)` dentro de `BEGIN IMMEDIATE`.

### 3.2 Taxonomia de Erros Fail-Closed de M2-B

| Código de Erro (`ThothErrorCode`) | `reason` Normativo | Condição de Disparo em M2-B |
|---|---|---|
| `THOTH-ERR-SCHEMA-400` | `NON_CANONICAL_RATIONAL` | Racional wire fora da forma reduzida (`"2/4"`, `"-0/1"`, `"+1/2"`, float/decimal) ou intervalo vazio/invertido/fora de `U_pred`. |
| `THOTH-ERR-SCHEMA-400` | `INVALID_TEMPORAL_INTERVAL` | `valid_from >= valid_to`, timestamp *naive* sem UTC/offset RFC 3339 ou `QueryInterval` de duração zero (`InstantQuery`). |
| `THOTH-ERR-SCHEMA-400` | `UNBOUNDED_HYPOTHESIS_DOMAIN_UNSUPPORTED_IN_V01` | Tentativa de executar `evaluate_identifiability` sobre espaço de hipóteses infinito ou não enumerável. |
| `THOTH-ERR-SCHEMA-400` | `INVALID_QUERY_TARGET_SPEC` | Consulta `K` incompatível com `value_domain_type` ou unidade SI divergente (`unit_si`). |
| `THOTH-ERR-CYCLE-422` | `BLOCKED_CYCLE` | Defesa em profundidade: detecção de autoaresta ou ciclo no `G_slot` carregado do snapshot durante consulta. |
| `THOTH-ERR-INTEGRITY-500` | `INCONSISTENT_SLICE_STATE` | Combinação estruturalmente impossível na tabela total de decisão (ex.: `T` com `UNASSIGNED`). |
| `THOTH-ERR-INTEGRITY-500` | `CORRUPT_PROJECTION_STATE` | Snapshot SQLite inconsistente (ex.: `UNDERCUTS` com `claim_id != null`, alvo inexistente ou unidade SI ausente em `NUMERIC_INTERVAL`). |
| `THOTH-ERR-TIMEOUT-408` | `COGNITIVE_EVALUATION_TIMEOUT` | Excedimento cooperativo do orçamento `timeout_ms` durante fatiamento temporal extenso ou enumeração de identificabilidade (sem mutação de estado). |

---

## 4. Requisitos Não-Funcionais: Determinismo, Replay e Política de Dependências

### 4.1 Determinismo Absoluto e Replay Bit-a-Bit (`INV-07` / `EXP-I5a`)

- **Ordenação total em todas as coleções:** todas as listas em `QueryDecision`, `ProvenanceTuple`, `open_conflict_ids`, `undercutter_records`, `fde_witnesses` e `feasible_region_exact` têm ordenação canônica total e única.
- **Invariância à permutação:** permutar arbitrariamente a ordem de inserção ou leitura de `Claims`, `Evidences`, `Undercuts`, `Justifications` e `Sources` no SQLite ou no snapshot em memória produz **exatamente o mesmo JSON canônico RFC 8785 JCS e o mesmo hash SHA-256 bit-a-bit**.
- **Invariância à memoização intra-consulta:** executar `evaluate_query(..., use_memoization=True)` e `evaluate_query(..., use_memoization=False)` sobre qualquer DAG (incluindo diamantes e multi-fatias) produz saída bit-a-bit idêntica.
- **Sem aleatoriedade em produção:** nenhum módulo de `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/` importa `random` ou depende de relógio de parede para a lógica semântica (o único timestamp de relógio permitido é `issued_at_utc` na emissão opcional da `decision_attestation`, sempre injetável por parâmetro `now_utc` para testes 100% determinísticos).

### 4.2 Política de Dependências e Licenças (`D-019`)

| Camada | Dependências Permitidas | Licenças | Restrição |
|---|---|---|---|
| **Runtime `thoth_cognitive`** | Apenas Python stdlib (`fractions`, `heapq`, `sqlite3`, `datetime`, `dataclasses`, `collections`, `hashlib`, `json`) + dependências já auditadas em M1.2 (`pydantic`, `jsonschema`, `PyYAML`, `cryptography`). | PSF / MIT / BSD / Apache-2.0 | **ZERO novas dependências de runtime; ZERO `torch`, `numpy`, `scipy`, `safetensors`.** |
| **Testes de propriedades (`dev-cognitive` opcional)** | `pytest` (MIT, já em M1.2) + `hypothesis` (MPL-2.0, opcional e estritamente `dev-only`, fora do runtime e fora do `wheel`). | MIT / MPL-2.0 | Testes baseados em propriedades devem também dispor de sementes fixas reprodutíveis e compatibilidade com execução offline/CI em Windows e Linux Alpine sem PyTorch. |

---

## 5. Critérios de Prontidão (*Exit Gate*) para Futura Aprovação de M2-B

O marco M2-B só poderá ser considerado tecnicamente concluído após sua futura implementação autorizada satisfazer **100% dos 9 critérios objetivos**:

1. **Conformidade integral com os 10 componentes cognitivos** (`THOTH_M2B_MATHEMATICAL_FOUNDATIONS_v0.1.md`), verificada contra `THOTH_M2B_EXPERIMENT_MATRIX_v0.1.md`.
2. **`100%` dos protocolos `EXP-C1a`–`EXP-C9` e `INF-T01`–`INF-T10` aprovados em CPU pura** (Windows + Linux sem PyTorch), incluindo todos os controles negativos, casos adversariais `ACH-01`–`ACH-12` e comparações contra os baselines `B1a`, `B1b`, `B2`, `B3`.
3. **Paridade `100%` contra oráculos independentes de força bruta** (subconjuntos `2^n - 1` para `W+`, subtração/combinações `2^m` para `W-`, e oráculo estratificado/iterativo em DAGs pequenos `|J| <= 8`), com **0 divergências**.
4. **Invariância à permutação `100%`** verificada em todos os domínios, no particionador temporal, nos `UNDERCUTS` e no DAG `G_slot`.
5. **Validação contratual `0.7.0-draft` `100%`:** todas as saídas de `QueryDecision`, `IdentifiabilityDecision` e `ValidationDecisionResponse` validadas contra os JSON Schemas Draft 2020-12 de `09_INTEGRATION_RUNTIME/schemas/v0.7.0/`.
6. **Zero regressão em M1.2 e M2-A:** preservação byte a byte dos `40/40` arquivos do núcleo M1.2 e execução verde dos `104` testes M1.2 sem PyTorch + `152` testes acumulados M1.2+M2-A (quando em ambiente com PyTorch).
7. **Zero acoplamento neural/GPU:** validação em ambiente Linux limpo (sem `torch` e sem GPU) + instalação de `wheel` fora do checkout com `100%` de testes cognitivos + M1.2 aprovados.
8. **Evidência auditável com manifesto SHA-256 completo:** pacote ZIP, `wheel`, logs de testes Windows/Linux, relatório de benchmarks em CPU (`EXP-C9`), tabela de licenças e manifesto SHA-256 integral.
9. **Auditoria independente do ChatGPT e deliberação expressa do responsável humano** — mantendo `0.7.0-draft` preservada até deliberação explícita sobre congelamento.
