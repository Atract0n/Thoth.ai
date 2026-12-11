# THOTH_M2B_PLANNING_SPEC_v0.1.1-draft — Especificação de Planejamento do Motor Cognitivo Próprio (M2-B — Revisão Corretiva Focalizada)

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`)  
**Marco alvo:** **M2-B** — Motor Cognitivo Simbólico-Paraconsistente (`03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/`)  
**Baseline técnico herdado:** **`0.7.0.dev6`** *(M2-A encerrado e aprovado)* + núcleo imutável **M1.2 (`40/40` arquivos)**  
**Versão contratual vigente:** **`0.7.0-draft`** *(preservada integralmente, sem congelamento automático)*  
**Status do documento:** **`v0.1.1-draft`** *(revisão corretiva focalizada da Missão 04.1 fechando `M2B-B01`–`M2B-B05` e requisitos complementares; preserva integralmente `THOTH_M2B_PLANNING_SPEC_v0.1-draft.md`; implementação de código BLOQUEADA até reauditoria independente do ChatGPT e liberação expressa do responsável)*  
**Data:** 08/12/2026  
**Localização oficial:** `11_DOCUMENTATION/THOTH_M2B_PLANNING_SPEC_v0.1.1-draft.md`

---

## 1. Propósito, Governança e Separação M2-B vs. M5

Esta especificação traduz integralmente os requisitos aprovados na **Carta de Fundação v0.1**, **Ata de Aprovação M0 (`D-007`–`D-022`)**, **REV7.1** (`THOTH_COGNITIVE_DESIGN_v0.7.md`, `THOTH_INTERFACE_CONTRACTS_v0.7.md`, `THOTH_EXPERIMENT_PLAN_v0.7.md`, `THOTH_IMPLEMENTATION_ROADMAP_v0.7.md`, `THOTH_TECHNICAL_SPEC_v0.8.md`) e **`THOTH_REV7.1_FORMAL_INFERENCE_ADDENDUM.md`**, alinhados literalmente às APIs reais do baseline **M1.2 / DEV6 (`0.7.0.dev6`)**.

### 1.1 Regras Vinculantes

1. **Zero redesenho arquitetural:** corrige exclusivamente divergências de transcrição identificadas pela auditoria independente (`M2B-B01`–`M2B-B05` e refinamentos complementares).
2. **Isolamento total de `DEV6` e `M1.2`:** zero modificação nos `40/40` arquivos do núcleo M1.2, em `_M2A_DEV6_WORKSPACE/`, nos contratos `0.7.0-draft` ou em `02_NEURAL_MODEL`/`06_TRAINING`. A futura implementação autorizada de M2-B ocorrerá em workspace Git isolado dedicado (`_M2B_WORKSPACE/`).
3. **Execução 100% em CPU pura (Zero GPU / Zero PyTorch):** nenhuma importação de `torch`, `numpy`, `scipy`, `safetensors` ou `thoth_neural`.
4. **Separação estrita entre avaliação simbólica M2-B e avaliação integrada M5:** M2-B valida exclusivamente correção lógica, paraconsistência, revisão, identificabilidade, escalabilidade em CPU e comparação contra baselines simbólicos (`B1a`, `B1b`, `B2`, `B3`). Nenhuma economia de latência, memória ou tokens é afirmada antes de medições controladas; a avaliação híbrida neural-cognitiva pertence exclusivamente a **`M5`**.

### 1.2 Escopo (In-Scope vs. Out-of-Scope)

| In-Scope (Obrigatório em M2-B) | Out-of-Scope (Explicitamente Excluído / Adiado) |
|---|---|
| Lógica paraconsistente Belnap–Dunn FDE (*First-Degree Entailment*, `{T, F, B, N}`, sem EFQ). | `P-REV-01`, `OUT-premises`, `UNDERCUTS` aninhados, `InstantQuery`, `REC-02` (`D-015`). |
| Identidade `propkey-v1` via reuso estrito de `compute_propkey_v1()` de M1.2 (`v=1`, `domain_type`, `subject_id` case-preserved, `canonical_text` em `FREE_TEXT`). | Semânticas não-acíclicas: WFS, ASP, Dung, AGM, ciclos estratificados (`D-015`). |
| Estados exatos nos 4 domínios (`BOOLEAN`: 4, `FREE_TEXT`: 4, `EXCLUSIVE_ENUM`: 5, `NUMERIC_INTERVAL`: 6; união global: 9 estados). | Intervalos multidimensionais (`d >= 2`) e provas mecanizadas em Lean/Coq. |
| Tabela total §4.4 (`144` classes de entrada com precedência estrita `conflito > T > F > N+quarentena > N`) separada do validador estrutural. | Adaptador neural-simbólico completo `thoth.adapter` e métricas integradas de tokens (`M5`). |
| Inferência em DAG de slots `G_slot` em 3 fases (`INV-INF-01`, Kahn) com premissas explícitas `AFFIRM` (`T`) e `NEGATE` (`F`, nunca `N`). | Alterações em `02_NEURAL_MODEL`, `06_TRAINING`, `schema.sql` de M1.2 ou schemas `0.7.0-draft`. |
| Particionamento temporal com propagação de fronteiras ancestrais e coalescência ortogonal (`DecisionMaterialTuple` AND `ProvenanceTuple`). | Corpus real, treinamento neural, `A-Small`, `M3`–`M6`, pesos externos, GPU/Colab. |
| Álgebra racional exata (`Fraction`) + seleção canônica 1D sem `epsilon` (`O(n log n)` / `O(m log m)` operações; `O((n log n + m log m) * M(B))` em bits). | Otimizações não validadas (`E-06`, `E-09`, `E-12`, `E-16`, `E-18`, `E-20`). |
| Snapshot de leitura transacional consistente (`BEGIN DEFERRED` + RO) sobre SQLite M1.2 + política de autorização específica por operação + HMAC-SHA256 com `compute_canonical_write_digest` exato de M1.2. | Escrita SQL direta (`INSERT`/`UPDATE`/`DELETE`) pelo motor cognitivo ou emissão indiscriminada de `semantic_write_permitted=True` apenas por `SUSTAINED`. |

---

## 2. Arquitetura Modular de `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/`

### 2.1 Fluxo Arquitetural e Fronteira Transacional

```mermaid
flowchart TD
    DB["SQLite M1.2 (ActivePath: head_pointer + 6 projecoes)"] -->|"Transacao unica BEGIN DEFERRED + RO"| SNAP["memory_snapshot.py (Snapshot transacional consistente)"]
    SNAP --> SLICER["temporal_slicer.py (collect_ancestor_temporal_boundaries + coalescencia)"]
    SLICER -->|"Fatia elementar S_i"| P1["Fase 1: undercut_projection.py (U_ev, U_just, undercutter_records)"]
    P1 --> P2["Fase 2: positive_graph.py (Subgrafo G_slot ancestral + Kahn min-heap)"]
    P2 --> JPROJ["justification_projection.py (Premissas AFFIRM->T e NEGATE->F; AND interno; OR alternativo)"]
    JPROJ --> BRIDGE["domain_fde_bridge.py (4 dominios: 4/4/5/6 estados; uniao 9)"]
    BRIDGE --> W1D["witness_fde_1d.py + rational_intervals.py (Celulas 1D + Guloso sem epsilon)"]
    W1D --> VAL["validate_slice_structural_invariants (Fail-closed 500 se corrompido)"]
    VAL --> DTAB["decision_status_table.py (Funcao total §4.4: conflito > T > F > N+Q > N)"]
    DTAB --> MAT["material_aggregation.py (DecisionMaterialTuple + ProvenanceTuple)"]
    MAT -->|"Coalescencia ortogonal"| OUT["engine.py -> QueryDecisionModel (0.7.0-draft)"]
    IDENT["identifiability.py (H_admissible finito canonico)"] --> OUTID["engine.py -> IdentifiabilityDecisionModel (0.7.0-draft)"]
    OUT -->|"WriteAuthorizationPolicy especifica por operacao"| ATT["compute_canonical_write_digest + sign_decision_attestation -> P-MEM-01"]
    NEURAL["02_NEURAL_MODEL / PyTorch / GPU"] -.->|"ZERO ACOPLAMENTO EM M2-B"| OUT
```

### 2.2 Catálogo Revisado dos Módulos de `thoth_cognitive`

| # | Módulo (`03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/`) | Responsabilidade Normativa Exata (`v0.1.1`) | APIs Reais de M1.2 / DEV6 Reutilizadas |
|---:|---|---|---|
| 1 | `scope.py` | Estruturas imutáveis `ScopeRecord` e `QueryIntervalRecord`; `covers(scope, slice_interval)`; validação temporal estrita `[valid_from, valid_to)` (`valid_from < valid_to`). | `parse_strict_utc_rfc3339`, `format_utc_rfc3339`, `validate_positive_temporal_interval`, `scopes_temporally_overlap` |
| 2 | `propkey_v1.py` | **Fachada fina (`M2B-B01`):** delega 100% para `compute_propkey_v1(domain_type, subject_id, predicate_id, domain, qualifiers, canonical_text=None)` e `compute_canonical_conflict_id(...)` de M1.2, preservando `v=1`, `domain_type`, caixa de `subject_id` e obrigatoriedade de `canonical_text` em `FREE_TEXT`, sem duplicação de código. | `compute_propkey_v1`, `compute_canonical_conflict_id`, `normalize_qualifiers`, `normalize_free_text`, `normalize_subject_id` |
| 3 | `entities.py` | Dataclasses imutáveis (`frozen=True, slots=True`) para as 6 entidades do `ActivePath`, `QueryTargetSpec` e `CognitiveGraphSnapshot` vinculado a `(head_event_seq, head_event_sha256, epoch_id)`. | Enums de `thoth_runtime.models_pydantic` |
| 4 | `rational_intervals.py` | Aritmética racional exata (`fractions.Fraction` + sentinelas `"-inf"`/`"+inf"`), chaves `lo_key`/`hi_key` sem `epsilon`, `is_empty`, `intersect`, `subset_of`, `subtract`, `union_canonical`, validação em `U_pred` e `unit_si`. | `serialize_fraction`, `parse_canonical_rational_wire`, `validate_rational_interval_wire` |
| 5 | `witness_fde_1d.py` | Seleção canônica normativa da REV7.1 §4.2.2 (`ACH-01` + `REV7.1-N4`): passo unitário `S_L ∩ S_R` (`O(n)`), decomposição celular 1D + *lazy min-heaps* `H_L`/`H_R` (`O(n log n)` operações; `O(n log n * M(B))` bits), cobertura gulosa mínima (`O(m log m)` operações), `W- = sorted(set(W_neg_aff ∪ W_neg_cov))`, `feasible_region_exact`. | `rational_intervals.py`, `ThothError` |
| 6 | `temporal_slicer.py` | Particionamento elementar propagando fronteiras de todos os ancestrais em `G_slot`; coalescência ortogonal (`DecisionMaterialTuple` AND `ProvenanceTuple`); `overall_decision_status` e `overall_provenance_status`. | `collect_ancestor_temporal_boundaries`, `SlotEdge` |
| 7 | `domain_fde_bridge.py` | **Ponte unificada dos 4 domínios (`M2B-B02`):** aplica a tabela `stance x polarity` (§4.1) e implementa exatamente `BOOLEAN` (4 estados, `object_value == true`), `FREE_TEXT` (4 estados, `canonical_text`), `EXCLUSIVE_ENUM` (5 estados, `REFUTED_ONLY` para negações parciais, `EXCLUSIVE_DOMAIN_EXHAUSTED` no esgotamento) e `NUMERIC_INTERVAL` (6 estados, `CONSISTENT_FEASIBLE_REGION` inclusive para ponto `[c, c]`, `INTERVAL_NEGATION_CONTRADICTION` no esgotamento numérico); união global exata de 9 estados. | `witness_fde_1d.py`, `compute_canonical_conflict_id`, `normalize_free_text` |
| 8 | `undercut_projection.py` | **Fase 1 pré-DAG:** `eligible_undercutter(u, S, target)` (7 cláusulas `(a)`–`(g)` da REV7.1 §3.2), `UndercutterStatus` (precedência 1..5), `U_ev`/`U_just`, `evidence_state` (exclusivamente diretas), `active_undercutter_ids[]` e `undercutter_records[]` segregados. | `UndercutterStatus`, `EffectiveEvidenceStatus`, `ReliabilityTier`, `SourceStatus` |
| 9 | `justification_projection.py` | **Premissas explícitas (`M2B-B04`):** `premises_satisfied(j, S)` exigindo `len(in_premises) >= 1`, consolidação topológica prévia, alvo exato `(prop_i, target_i)`, `quarantine_state == NONE`, `open_conflict_ids == []`, estado de slot não conflitante e `raw_fde_value == T` (se `AFFIRM`) ou **`raw_fde_value == F` (se `NEGATE`, nunca `N`)**; `AND` interno + `OR` lógico entre justificativas alternativas. | `scope.py`, `entities.py`, `ClaimPolarity`, `FdeValue` |
| 10 | `material_aggregation.py` | Montagem canônica de `DecisionMaterialTuple(S_i)` e `ProvenanceTuple(S_i)` com ordenação total, segregação de undercutters e validação estrutural pré-emissão via `validate_slice_structural_invariants(...)`. | `PropositionSliceModel`, `ProvenanceTupleModel`, `UndercutterRecordModel`, `FdeWitnessesModel` |
| 11 | `decision_status_table.py` | **Separação estrita (`M2B-B03`):** (a) função pura e total `compute_decision_status(raw_fde_value, quarantine_state, open_conflict_ids, slot_consistency_status)` com precedência REV7.1 §4.4 `(1) conflito -> ABSTAINED_UNRESOLVED_CONFLICT > (2) T -> SUSTAINED > (3) F -> CONTESTED > (4) N+quarentena -> QUARANTINED_PROPOSAL > (5) N+NONE -> ABSTAINED_INSUFFICIENT_EVIDENCE` sobre todas as `144` classes de entrada; (b) função separada `validate_slice_structural_invariants(...)` fail-closed `THOTH-ERR-INTEGRITY-500:INCONSISTENT_SLICE_STATE`. | `FdeValue`, `QuarantineState`, `SlotConsistencyStatus`, `DecisionStatus`, `ThothError` |
| 12 | `identifiability.py` | Identificabilidade finita canônica (REV7.1 §5): rejeição de domínio infinito (`400 UNBOUNDED_HYPOTHESIS_DOMAIN_UNSUPPORTED_IN_V01`), enumeração determinística (`enumeration_order_spec`), parada antecipada `>= 2`, separação `observed_*` vs. `total_*` (`null` quando `enumeration_complete == false`). | `sha256_jcs`, `IdentifiabilityDecisionModel`, `ObservationModelRefModel` |
| 13 | `positive_graph.py` | **Fases 2 e 3 do Adendo Formal:** extração de `G_slot(S)`, guarda `validate_slot_dag_acyclic(edges, extra_nodes=..., query_mode=True)` (`422 BLOCKED_CYCLE`), travessia única de Kahn, consolidação e congelamento irreversível por slot, memoização intra-consulta desativável (`use_memoization: bool = True`). | `validate_slot_dag_acyclic`, `SlotEdge`, `ThothError` |
| 14 | `baselines.py` | Baselines formais de `THOTH_EXPERIMENT_PLAN_v0.7.md`: `B1a` (clássico com rejeição explícita), `B1b` (clássico irrestrito / explosão EFQ), `B2` (*Last-Write-Wins*), `B3` (FDE puro sem grafo de justificativas) + controle `CTRL-REV6` (`Aff_Inter` ingênuo). | `entities.py`, `scope.py` |
| 15 | `memory_snapshot.py` | **Leitura transacional consistente (`M2B-B05`):** abre conexão em modo somente leitura (`file:{path}?mode=ro` com `uri=True`, `PRAGMA query_only = ON`, `PRAGMA foreign_keys = ON`, `PRAGMA busy_timeout = 5000`) e lê `head_pointer` + todas as 6 tabelas de projeção dentro de uma **única transação explícita `BEGIN DEFERRED` ... `COMMIT`/`ROLLBACK`**, garantindo snapshot pontual coerente mesmo sob escritas concorrentes em WAL. | `schema.sql` (leitura), `loads_strict_json`, `ThothError` |
| 16 | `engine.py` | **Fachada pública e política específica de autorização (`M2B-B05`):** `evaluate_query`, `evaluate_identifiability` e `evaluate_and_attest_write` (avalia `WriteAuthorizationPolicy` específica da operação, calcula `compute_canonical_write_digest` com os 4 argumentos exatos de M1.2, assina `sign_decision_attestation` com `observed_head_event_seq`/`observed_head_event_sha256`, retorna `ValidationDecisionResponseModel` e impõe `timeout_ms`). | `compute_canonical_write_digest`, `sign_decision_attestation`, `HmacKeyRecord`, `ThothSchemaRegistry`, `ValidationDecisionResponseModel` |

---

## 3. Auditoria Verificada das APIs Reais de M1.2 / DEV6 (`M2B-B05`)

Todas as assinaturas abaixo foram inspecionadas diretamente no código-fonte imutável de `_M2A_DEV6_WORKSPACE/` e são vinculantes para a implementação futura de M2-B:

| Módulo Real em DEV6 (`04_MEMORY` / `09_INTEGRATION_RUNTIME`) | Assinatura Pública Exata Verificada no Código-Fonte | Uso Normativo em M2-B |
|---|---|---|
| `thoth_memory.thoth_norm_v1` | `compute_propkey_v1(domain_type: str, subject_id: str, predicate_id: str, domain: str, qualifiers: dict[str, str] or Iterable[tuple[str, str]], canonical_text: Optional[str] = None) -> str` | Identidade única de proposições (`propkey_v1.py`). |
| `thoth_memory.thoth_norm_v1` | `compute_canonical_conflict_id(proposition_key: str, conflict_type: str, conflicting_claim_ids: Iterable[str], overlap_start_utc: str, overlap_end_utc: str) -> str` | Identificador determinístico `cf1:` de conflitos (`domain_fde_bridge.py`). |
| `thoth_memory.thoth_norm_v1` | `serialize_fraction(value: Fraction) -> str`, `parse_canonical_rational_wire(raw: Any)`, `validate_rational_interval_wire(low_exact, low_closed, high_exact, high_closed)` | Serialização e validação wire de `Fraction` (`rational_intervals.py`). |
| `thoth_memory.thoth_norm_v1` | `parse_strict_utc_rfc3339(ts, field_name)`, `format_utc_rfc3339(dt)`, `validate_positive_temporal_interval(valid_from, valid_to, min_duration_ms=1)`, `scopes_temporally_overlap(...)` | Escopos e janelas temporais (`scope.py`). |
| `thoth_memory.rfc8785_jcs` | `loads_strict_json(raw)`, `canonicalize_jcs(obj) -> bytes`, `sha256_jcs(obj) -> str` | Hashing canônico JCS (`identifiability.py`, `memory_snapshot.py`). |
| `thoth_memory.slot_dependency_validator` | `validate_slot_dag_acyclic(edges, extra_nodes=(), query_mode=False)`, `validate_static_rule_bundle(bundle, registry=None)`, `collect_ancestor_temporal_boundaries(*, target_slot, query_start_utc, query_end_utc, slot_edges, scopes_by_slot)` | DAG defensivo, boot estático e fronteiras temporais ancestrais (`positive_graph.py`, `temporal_slicer.py`, `engine.py`). |
| `thoth_memory.attestation` | `compute_canonical_write_digest(*, contract_version: str, target_layer: str, operation: str, payload: dict[str, Any]) -> str` | Digest vinculado à operação para `decision_attestation` (`engine.py`). |
| `thoth_memory.attestation` | `sign_decision_attestation(*, key: HmacKeyRecord, validation_decision_id: str, request_id: str, idempotency_key: str, nonce: str, target_layer: str, semantic_write_permitted: bool, observed_head_event_seq: int, observed_head_event_sha256: str, canonical_payload_sha256: str, issued_at_utc=None, ttl_seconds: int = 30) -> dict[str, Any]` | Assinatura HMAC-SHA256 com `observed_head` (`engine.py`). |
| `thoth_memory.write_policy` | `MemoryWritePolicyEngine.execute_semantic_write(self, *, request_id, idempotency_key, target_layer, operation, payload, decision_attestation, contract_version="0.7.0-draft", envelope=None, now_utc=None)` e `execute_memory_write_request(self, request, *, now_utc=None)` | Consumidor exclusivo das atestações emitidas por M2-B (`P-MEM-01`). |
| `thoth_runtime.schema_registry` | `ThothSchemaRegistry.validate(self, schema_file: str, payload: Any, def_name: Optional[str] = None) -> None` | Validação Draft 2020-12 de `QueryDecision`, `IdentifiabilityDecision` e `ValidationDecisionResponse`. |

### 3.1 Contrato Correto de Atestação e Política Específica por Operação (`M2B-B05`)

1. **Chamada obrigatória de digest canônico (exata contra DEV6):**
   ```python
   canonical_payload_sha256 = compute_canonical_write_digest(
       contract_version="0.7.0-draft",
       target_layer=target_layer,
       operation=operation,
       payload=payload,
   )
   ```
2. **Proibição de autorização indiscriminada baseada apenas em `SUSTAINED`:**
   `evaluate_and_attest_write(...)` aplica uma **`WriteAuthorizationPolicy` explícita por operação**, garantindo que `semantic_write_permitted = True` somente seja emitido quando **todas** as pré-condições específicas da operação forem satisfeitas:
   - **Guarda de camada (`D-020`):** `target_layer == "PROCEDURAL"` é sempre negada (`READ_ONLY`, `semantic_write_permitted = False` / `403`); `target_layer == "EPISODIC"` para conversas reais permanece bloqueada até `P-EPI-01`; escrita semântica exige `target_layer == "SEMANTIC"`.
   - **Proibição de promoção de quarentena (`INV-09`):** `APPEND_CLAIM`, `APPEND_EVIDENCE`, `APPEND_UNDERCUT` ou `APPEND_JUSTIFICATION` envolvendo fonte `TIER_0_PROPOSAL_QUARANTINE` ou `quarantine_state == UNVERIFIED_PROPOSAL` tentando operar como conhecimento aceito recebe `semantic_write_permitted = False`, **independentemente** de qualquer consulta paralela retornar `SUSTAINED`.
   - **Critério específico por operação:**
     - `APPEND_CONFLICT`: autorizado quando o motor detecta efetivamente um conflito aberto coerente com `(proposition_key, conflict_type, conflicting_claim_ids, overlap)` (`ABSTAINED_UNRESOLVED_CONFLICT` / `open_conflict_ids != []`) — **não** exige `SUSTAINED`.
     - `APPEND_UNDERCUT`: autorizado apenas quando satisfeitos `claim_id == None`, `intrinsic_status == ASSERTED_ACTIVE`, `quarantine_state == NONE`, fonte `ACTIVE` não-`TIER_0`, alvo existente não-`UNDERCUTS`, domínio/qualifiers coincidentes e sobreposição temporal não vazia.
     - `APPEND_JUSTIFICATION`: autorizado apenas quando o bundle de regras é válido, `len(in_premises) >= 1`, sem autoaresta nem ciclo em `G_slot` (`INV-INF-01`) e sem promoção indevida de quarentena.
     - `APPEND_CLAIM` / `APPEND_EVIDENCE` / `REGISTER_SOURCE` / `APPEND_RETRACTION` / `REACTIVATE_JUSTIFICATION` / `UPDATE_SOURCE_STATUS`: cada operação valida suas pré-condições contratuais próprias de `P-MEM-01` §3.1 antes de definir `semantic_write_permitted`.
   - **Defesa em profundidade:** mesmo após a emissão da atestação assinada com `observed_head_event_seq`, `observed_head_event_sha256`, `nonce` único e `ttl_seconds <= 60`, o `MemoryWritePolicyEngine` revalida assinatura, janela temporal, revogação de chave, `semantic_write_permitted == True`, nonce/idempotência e `observed_head` dentro de `BEGIN IMMEDIATE` (`ACH-03` / `M1-R03`).

---

## 4. Política de Dependências Reais Verificada contra DEV6 (`pyproject.toml`)

| Camada | Dependências Exatas (`_M2A_DEV6_WORKSPACE/pyproject.toml`) | Licenças | Restrição |
|---|---|---|---|
| **Runtime `thoth_cognitive`** | Python `>= 3.11` stdlib (`fractions`, `heapq`, `sqlite3`, `datetime`, `dataclasses`, `collections`, `hashlib`, `json`) + as **5 dependências leves já auditadas em M1.2**: `pydantic`, `jsonschema`, `PyYAML`, `cryptography`, **`rfc8785`**. | PSF / MIT / BSD / Apache-2.0 | **ZERO novas dependências de runtime; ZERO `torch`, `numpy`, `scipy`, `psutil` ou `safetensors`.** |
| **Testes de propriedades (`dev-cognitive` opcional)** | `pytest` (já em M1.2) + `hypothesis` (MPL-2.0, estritamente `dev-only`, fora do `wheel` e do runtime). | MIT / MPL-2.0 | Complementado por geradores determinísticos stdlib com sementes fixas para reprodutibilidade offline em Windows e Linux Alpine sem PyTorch. |

---

## 5. Critérios de Prontidão (*Exit Gate* de M2-B)

1. `100%` de conformidade com `THOTH_M2B_MATHEMATICAL_FOUNDATIONS_v0.1.1.md` (`M2B-B01`–`M2B-B05` fechados no código).
2. `100%` dos protocolos `EXP-C1a`–`EXP-C9` e `INF-T01`–`INF-T10` aprovados em **CPU pura** (Windows + Linux sem PyTorch), incluindo todas as `144` classes de entrada da tabela §4.4, o validador estrutural separado, todos os controles de premissas `AFFIRM`/`NEGATE` e o teste de snapshot transacional concorrente.
3. `100%` de paridade contra os 4 oráculos independentes de força bruta (`0` divergências) e `100%` invariância à permutação.
4. `100%` das saídas validadas via `ThothSchemaRegistry.validate("query_decision.schema.json", ...)` (`0.7.0-draft`).
5. Preservação byte a byte dos `40/40` arquivos M1.2 e `0` regressões nos `104` testes M1.2 sem PyTorch e `152` testes acumulados M1.2+M2-A.
6. Zero acoplamento neural/GPU (`wheel` fora do checkout em Linux sem `torch`), manifesto SHA-256 integral, auditoria independente do ChatGPT e deliberação expressa do responsável.
