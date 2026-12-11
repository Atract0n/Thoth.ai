# THOTH.ai — Relatório de Correção Focalizada M2-B (`0.7.0.dev7` -> `0.7.0.dev8` / Missão 05.1)

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`, `D-020`)  
**Baseline imutável de origem:** `0.7.0.dev7` (`thoth_ai_m2b_v0.7.0.dev7.zip`, SHA-256 `D4277CA2515717409A6A0B130DD1249740BA60FFDD45B97C668B79A8B6A42944`)  
**Candidato corretivo local:** `0.7.0.dev8` (workspace Git isolado `_M2B_DEV8_WORKSPACE/`, origin `0dcce8dc602e8f74249f1004d953eaa1bdc5eb92`, head `4e92c2104d29446cf9719bac4235321636414e28`)  
**Versão contratual imutável:** `0.7.0-draft` (inalterada; zero congelamento automático)  
**Regime de execução:** 100% CPU local (`0` PyTorch em runtime cognitivo, `0` GPU, `0` créditos Colab Pro, `0` sincronização em nuvem neste ciclo).

---

## 1. Síntese Executiva das Correções

A Missão 05.1 fechou integralmente os quatro bloqueadores (`DEV7-B01` a `DEV7-B04`) e os seis requisitos complementares (`C-01` a `C-06`) apontados pela auditoria independente do ChatGPT sobre o candidato `DEV7`, sem alterar `M1.2` (`49/49` arquivos protegidos intactos), `DEV6` (`60/60` arquivos protegidos intactos), `DEV7` (`17/17` artefatos oficiais intactos) ou os schemas contratuais `0.7.0-draft`.

| Item | Severidade / Tipo | Arquivos Principais Alterados / Adicionados | Estado Local | Evidência Direta |
| :--- | :--- | :--- | :--- | :--- |
| `DEV7-B01` | CRÍTICA | `domain_fde_bridge.py`, `material_aggregation.py`, `temporal_slicer.py`, `engine.py` | **CORRIGIDO E PROVADO** | `AUTH-01`..`AUTH-10` + E2E `MemoryWritePolicyEngine` (`0` mutação em rejeição) |
| `DEV7-B02` | ALTA | `decision_status_table.py` | **CORRIGIDO E PROVADO** | `STR-01`..`STR-10` + matriz completa `1.728` estados (`100%` impossíveis rejeitados) |
| `DEV7-B03` | ALTA | `entities.py`, `scope.py`, `memory_snapshot.py` | **CORRIGIDO E PROVADO** | `SNAP-01`..`SNAP-12` (imutabilidade profunda, integridade referencial, `in_transaction`) |
| `DEV7-B04` | ALTA (experimental) | `witness_fde_1d.py`, `entities.py`, `scripts/profile_m2b_cpu.py` | **CORRIGIDO E PROVADO** | `WPLUS-FAST/PAIR/NONE/BOUNDARY` (`n` até `10.000`, `B` até `1.024`, heaps/células reais `> 0`) |
| `C-01` | Complementar | `test_dev8_corrective_regressions.py` | **ATENDIDO** | Multiplicidade `len(open_conflict_ids) in {0, 1, 2, 5}` nas `144` classes |
| `C-02` | Complementar | `test_b5_inf_t01_to_t10_protocols.py`, `tests/oracles/brute_force_dag.py` | **ATENDIDO** | Ordens topológicas estritamente distintas (`3/3` reais em `INF-T08`) + DAG completo vs oráculo |
| `C-03` | Complementar | `tests/oracles/independent_interval_ref.py`, `scripts/profile_m2b_cpu.py` | **ATENDIDO** | Inventário AST completo + `2.500` ensaios independentes (`0` imports de `thoth_cognitive`) |
| `C-04` | Complementar | `scripts/profile_m2b_cpu.py` | **ATENDIDO** | `GetCurrentProcess.restype = c_void_p` no Windows (`59,914 -> 71,578 MiB`, pico `71,867 MiB`); `None` se indisponível |
| `C-05` | Complementar | Relatórios DEV8 + `README.md` | **ATENDIDO** | Wheel DEV7 corrigido para `145 passed, 1 skipped, 50 warnings`, sync Drive DEV7 registrado, `O(1)` qualificado |
| `C-06` | Complementar | Lockfiles DEV8 + `THIRD_PARTY_LICENSES_M2B_DEV8.md` | **ATENDIDO** | `0` novas deps runtime; `hypothesis` restrito a `[dev-cognitive]`; `rfc8785==0.1.4` real |

---

## 2. Detalhamento Técnico dos Bloqueadores `DEV7-B01` a `DEV7-B04`

### 2.1 `DEV7-B01` — Vinculação Estrita de `APPEND_CONFLICT` (`engine.py`)

- **Falha no DEV7:** `evaluate_operation_write_authorization()` autorizava `APPEND_CONFLICT` apenas verificando se existia algum conflito em `query_decision`, permitindo autorizar um payload referente à proposição `B` ou com `conflict_id`/`claims`/`conflict_type`/`overlap_interval` adulterados após consulta conflitante na proposição `A`.
- **Correção em DEV8:**
  1. `DetectedSliceConflict` em `domain_fde_bridge.py` passou a carregar `proposition_key` e `overlap_interval: QueryIntervalRecord`.
  2. `AggregatedSlice` em `material_aggregation.py` preserva `detected_conflicts` estritamente em memória interna (sem alterar `PropositionSliceModel` nem os 5 JSON Schemas `0.7.0-draft`), preservado por `coalesce_adjacent_slices()` e retornado internamente por `evaluate_temporal_query_detailed()` em `temporal_slicer.py`.
  3. `evaluate_and_attest_write()` e `_authorize_append_conflict()` em `engine.py` passaram a exigir simultaneamente: (a) presença de conflito em `query_decision` e `detected_conflicts` não vazio do **mesmo snapshot**; (b) `payload.proposition_key == query_decision.proposition_key` existente em `snapshot.propositions`; (c) `payload.conflict_id` presente tanto em `sl.open_conflict_ids` quanto em `detected_conflicts`; (d) revalidação completa de `DetectedSliceConflict` contra `snapshot` e `query_interval` (impedindo provas externas forjadas: todas as claims devem existir na proposição certa, estarem `ACTIVE`, `quarantine_state == NONE`, sobrepostas a `overlap_interval` e presentes em `sl.provenance_tuple.active_claim_ids`); (e) igualdade exata de `conflict_type`, conjunto ordenado de `conflicting_claim_ids` sem duplicatas, `overlap_interval` canônico, `status == OPEN`, `resolved_at_event_seq is None` e recálculo integral de `compute_canonical_conflict_id(...) == payload.conflict_id`.
  4. Preservados integralmente HMAC-SHA256, digest RFC 8785 (`compute_canonical_write_digest`), vinculação ao `observed_head`, `request_id`, `idempotency_key`, `nonce`, `ttl`, política por operação e `write_autonomy_enabled = False`.

### 2.2 `DEV7-B02` — Validador Estrutural Completo (`decision_status_table.py`)

- **Separação estrita preservada:** `compute_decision_status()` permanece função normativa total pura sobre todas as `144` classes (`4 x 2 x 2 x 9`) e multiplicidades arbitrárias de conflito, sem lançar exceções estruturais.
- **Matriz explícita `ALLOWED_FDE_BY_DOMAIN_AND_STATUS` em `validate_slice_structural_invariants()`:** derivada de REV7.1 §4.2.1, §4.4, Adendo Formal e `THOTH_M2B_MATHEMATICAL_FOUNDATIONS_v0.1.1.md`:
  - `BOOLEAN` e `FREE_TEXT`: `UNASSIGNED->{N}`, `CONSISTENT_UNIQUE->{T}`, `REFUTED_ONLY->{F}`, `CONFLICTING_VALUES->{B}`; `feasible_region_exact` obrigatoriamente `None`.
  - `EXCLUSIVE_ENUM`: `UNASSIGNED->{N}`, `CONSISTENT_UNIQUE->{T, F}` (nunca `N`), `REFUTED_ONLY->{F, N}`, `DOMAIN_EXHAUSTED_BY_NEGATIONS->{F}`, `CONFLICTING_VALUES->{F, B}`; `feasible_region_exact` obrigatoriamente `None`.
  - `NUMERIC_INTERVAL`: `feasible_region_exact` não nulo; não conflitantes exigem sequência não vazia (ponto fechado `[c,c]` válido), conflitantes exigem sequência vazia `[]`; `UNASSIGNED->{N}`, `NEGATIONS_ONLY->{F, N}`, `CONSISTENT_FEASIBLE_REGION->{T, F, N}`, `DOMAIN_EXHAUSTED_BY_NEGATIONS->{F}`, `CONFLICTING_AFFIRM_INTERVALS` e `CONFLICTING_INTERVAL_NEGATION->{T, F, B, N}` (preserva conflitos numéricos legítimos onde FDE não é `B`).
  - Bidirecionalidade de conflito: `raw_fde_value == B` exige slot conflitante; `(slot in CONFLICTING_SLOT_STATES) == (len(open_conflict_ids) > 0)`; todo ID em `open_conflict_ids` validado com prefixo `cf1:`.
  - Todas as combinações impossíveis (`STR-01`..`STR-10` + matriz finita) levantam `THOTH-ERR-INTEGRITY-500:INCONSISTENT_SLICE_STATE`.

### 2.3 `DEV7-B03` — Imutabilidade Profunda, Integridade Referencial e Snapshot Transacional

- **Imutabilidade profunda (`entities.py`, `scope.py`):** `_freeze_json_value()` copia e congela recursivamente `dict`/`Mapping` -> novo `MappingProxyType`, `list`/`tuple` -> `tuple`, `set`/`frozenset` -> `frozenset`, `bytearray` -> `bytes`. Aplicado em `__post_init__` de `PropositionRecord` (`domain_config`, `qualifiers`), `ClaimRecord` (`object_value`), `PremiseSpec` (`target_query_spec`), `JustificationRecord` (`in_premises`, `evidence_ids`), `ConflictRecord` (`conflicting_claim_ids`), `QueryTargetSpec` (`raw_spec`), `ScopeRecord` (`qualifiers`) e `CognitiveGraphSnapshot.__post_init__()` — impedindo bypass por construção direta sem passar por `build()`.
- **Integridade de entidades (`entities.py`):** `_check_unique_sorted_records()` rejeita IDs vazios ou duplicados em qualquer ordem (`DUPLICATE_ENTITY_ID`); `_validate_snapshot_integrity()` valida chaves primárias, referências obrigatórias entre `Sources`, `Propositions`, `Claims`, `Evidences`, `Justifications` e `Conflicts`, consistência de proposição alvo e não-contenção de índices, preservando estados históricos legítimos da REV7.1 (`REVOKED`, `RETRACTED`, `RESOLVED_BY_INVALIDATION`).
- **Snapshot transacional (`memory_snapshot.py`):** `load_snapshot_from_readonly_connection(start_transaction=False)` verifica fail-closed `conn.in_transaction == True` (levantando `THOTH-ERR-INTEGRITY-500:MISSING_ACTIVE_READ_TRANSACTION` em autocommit), valida `PRAGMA query_only == 1`, e preserva aberta a transação externa pertencente ao chamador (`SNAP-08`). Preserva `mode=ro`, `BEGIN DEFERRED`, concorrência WAL e rollback Ed25519.

### 2.4 `DEV7-B04` — Telemetria Real e Caminho Completo de `W+` (`witness_fde_1d.py`, `profile_m2b_cpu.py`)

- Substituídas as estimativas `len * bit_length` nas linhas 166 e 265 de `witness_fde_1d.py` por `_CountingSortKey` real (contagem exata de `__lt__` no Timsort, zero contadores fabricados).
- Adicionados a `OperationTelemetry` os campos `distinct_coordinates`, `s_l_count`, `s_r_count` e `has_unitary_witness`.
- Implementadas as 4 baterias determinísticas em `profile_m2b_cpu.py`: `WPLUS-FAST` (histórico preservado), `WPLUS-PAIR` (sem testemunha unitária, pares sobrepostos e heaps ativos), `WPLUS-NONE` (ambos `S_L` e `S_R` não vazios porém disjuntos, heaps e células reais) e `WPLUS-BOUNDARY` (extremos abertos/fechados, pontos `[c,c]`, infinitos `+/-inf`, racionais exatos e empates lexicográficos), varrendo `n in {10, 100, 1.000, 5.000, 10.000}` e `B in {16, 64, 256, 1.024}` com registro do comprimento efetivo observado.

---

## 3. Requisitos Complementares de Auditoria (`C-01` a `C-06`)

### `C-01` — Multiplicidade de Conflitos
- Validado explicitamente `len(open_conflict_ids) in {0, 1, 2, 5}` sobre todas as `144` combinações (`576` avaliações em `test_dev8_c01_conflict_multiplicity_0_1_2_5_across_all_144_classes`), preservando a precedência total de conflito sobre quarentena.

### `C-02` — Correção do Protocolo `INF-T08`
- Substituída a lista estática com ordens duplicadas em `test_b5_inf_t01_to_t10_protocols.py` por enumeração retroativa de Kahn (`_enumerate_distinct_topological_orders`), constatando exatamente `3` ordens topológicas válidas e distintas neste DAG de 6 nós (`len(set(valid_orders)) == 3 == len(valid_orders)`), todas testadas e validadas junto com o oráculo de DAG completo (`oracle_evaluate_full_dag_state_at_fixed_point` em `tests/oracles/brute_force_dag.py`) cobrindo todos os slots `p0..p5`, conjunto global de justificativas ativas `fp`, FDE, estados de consistência, decisões, quarentena, conflitos, testemunhas e claims ativas.
- Complementarmente, `test_dev8_c02_distinct_topological_orders_and_full_dag_oracle_equivalence` exercita um DAG de 5 nós com exatamente `6` (`3!`) ordens topológicas estritamente distintas.

### `C-03` — Inventário AST e Independência dos Oráculos

| Arquivo de Oráculo | Classe de Independência | Funções / Símbolos Importados da Produção (`thoth_*`) |
| :--- | :--- | :--- |
| `tests/oracles/brute_force_1d.py` | Independência algorítmica (compartilha tipos/primitivas) | `thoth_cognitive.rational_intervals.RationalIntervalExact`, `thoth_cognitive.rational_intervals.intersect_all`, `thoth_cognitive.witness_fde_1d.ClaimInterval` |
| `tests/oracles/brute_force_dag.py` | Independência algorítmica (compartilha tipos/primitivas) | `thoth_cognitive.domain_fde_bridge.EffectiveAssertion`, `thoth_cognitive.domain_fde_bridge.evaluate_domain_slot`, `thoth_cognitive.domain_fde_bridge.resolve_effective_polarity`, `thoth_cognitive.entities.CognitiveGraphSnapshot`, `thoth_cognitive.entities.JustificationRecord`, `thoth_cognitive.entities.PremiseSpec`, `thoth_cognitive.entities.QueryTargetSpec`, `thoth_cognitive.justification_projection.classify_justification_pre_premise`, `thoth_cognitive.justification_projection.is_premise_satisfied`, `thoth_cognitive.justification_projection.parse_premise_query_target`, `thoth_cognitive.material_aggregation.AggregatedSlice`, `thoth_cognitive.material_aggregation.build_aggregated_slice`, `thoth_cognitive.positive_graph.collect_structural_ancestor_subgraph`, `thoth_cognitive.scope.QueryIntervalRecord`, `thoth_cognitive.scope.covers`, `thoth_cognitive.scope.intersects_query_interval`, `thoth_cognitive.undercut_projection.project_direct_evidence_status`, `thoth_cognitive.undercut_projection.project_justification_undercuts`, `thoth_runtime.models_pydantic.ClaimLifecycleStatus`, `thoth_runtime.models_pydantic.ClaimPolarity`, `thoth_runtime.models_pydantic.EvidenceStance`, `thoth_runtime.models_pydantic.IntrinsicEvidenceStatus`, `thoth_runtime.models_pydantic.QuarantineState`, `thoth_runtime.models_pydantic.ReliabilityTier`, `thoth_runtime.models_pydantic.SourceStatus` |
| `tests/oracles/independent_interval_ref.py` | **Independência completa de implementação (ZERO imports compartilhados)** | `[]` (somente `fractions.Fraction`, `itertools`, `typing`) |

Os 4 oráculos anteriores foram preservados (com comparação integral de DAG adicionada em `oracle_brute_fixed_point_dag`) e os 2 novos oráculos de implementação 100% independente em `independent_interval_ref.py` obtiveram `0` divergências em `2.500` ensaios aleatórios permutados (`1.500` para `W+`/`W-_aff` + `1.000` para `W-_cov`), além de `500` ensaios extras na suíte pytest.

### `C-04` — Medição Honesta de RSS

- Corrigidos `GetCurrentProcess.restype = ctypes.c_void_p` e `argtypes` em `profile_m2b_cpu.py` (`DEV7` truncava o handle 64-bit e registrava `0.0 MiB`).
- Separação explícita de: RSS inicial do processo (`59.914 MiB`), RSS final (`71.578 MiB`), variação de RSS (`+11.664 MiB`), pico de RSS do SO (`71.867 MiB`) e pico de alocações Python via `tracemalloc`. Se indisponível em algum SO, registra `null` e `rss_unavailable_reason` explícito. JSON original do `DEV7` preservado sem alteração retroativa.

### `C-05` — Rastreabilidade Documental

1. **Divergência histórica do wheel `DEV7`:** registrado formalmente que a execução do wheel `0.7.0.dev7` fora do checkout em Linux Alpine resultou em **`145 passed, 1 skipped, 50 warnings`** (não `146 passed`; `test_m1_r02_lockfiles_are_strict_utf8_without_bom` foi legitimamente ignorado com skip por ausência do checkout). Na execução do wheel `0.7.0.dev8` fora do checkout, `hypothesis` foi instalado no ambiente de teste `[dev-cognitive]` e `test_dev8_c04` foi adicionado ao diretório de scripts fora do wheel, resultando em **`154 passed, 2 skipped, 52 warnings`** (skips esperados apenas em `test_m1_r02` e `test_dev8_c04`, com `test_exp_c9_hypothesis` e os `154` testes aplicáveis aprovados).
2. **Sincronização DEV7 no Drive:** os `17` artefatos oficiais originais de `M2B_EVIDENCE_PACK_v0.7.0.dev7/` já foram sincronizados e conferidos `17/17` SHA-256 na pasta oficial `https://drive.google.com/drive/folders/1LEBAgVl9nXJSP4PKm1aduhUt8vpPB_lt` (os 2 pareceres independentes anteriores não existem localmente nem no Drive).
3. **Qualificação de desempenho (`Metric 6`):** o resultado de `3` slots ancestrais visitados em KBs de `25`, `100` e `250` proposições comprova poda seletiva nessa topologia de cadeia causal de 3 nós e **não** comprova complexidade global `O(1)` para DAGs arbitrários (cujo pior caso de busca ancestral é `O(|V| + |E|)`).

### `C-06` — Licenças e Dependências

- `0` novas dependências de runtime; `METADATA` do wheel `thoth_ai_m1-0.7.0.dev8-py3-none-any.whl` verificado em execução fora do checkout com exatamente as mesmas `5` dependências core de `M1.2` (`pydantic`, `jsonschema`, `PyYAML`, `cryptography`, `rfc8785==0.1.4` real).
- `hypothesis` mantido estritamente sob o extra opcional `[dev-cognitive]` (`MPL-2.0`). Zero modelos pré-treinados, zero APIs de IA externas, zero frameworks cognitivos de terceiros.

---

## 4. Justificativa Normativa e Diff Exato de Testes Existentes Modificados (Missão 05.1 §8)

Nenhum teste existente teve cobertura reduzida. As únicas alterações em arquivos de teste pré-existentes foram:

1. `test_b3_dag_undercuts_premises_and_temporal.py` e `test_b5_exp_c1_to_c8_protocols.py`: `DEV7-B03` ativou a validação referencial obrigatória de `ClaimRecord.origin_source_id in snapshot.sources`, revelando `4` fixtures de teste anteriores onde `_claim(...)` usava `origin_source_id='s1'` sem declarar `'s1'` em `sources=[...]`. As declarações faltantes de fonte foram explicitadas sem alterar nenhuma asserção ou cobertura.
2. `test_b5_inf_t01_to_t10_protocols.py` + `tests/oracles/brute_force_dag.py`: correção exigida por `C-02` (ordens topológicas genuinamente distintas + comparação completa do DAG contra o oráculo), **aumentando** significativamente a cobertura de validação.

```diff
# 03_COGNITIVE_ARCHITECTURE/tests/test_b3_dag_undercuts_premises_and_temporal.py
diff --git a/03_COGNITIVE_ARCHITECTURE/tests/test_b3_dag_undercuts_premises_and_temporal.py b/03_COGNITIVE_ARCHITECTURE/tests/test_b3_dag_undercuts_premises_and_temporal.py
index c0287aa..16f5ace 100644
--- a/03_COGNITIVE_ARCHITECTURE/tests/test_b3_dag_undercuts_premises_and_temporal.py
+++ b/03_COGNITIVE_ARCHITECTURE/tests/test_b3_dag_undercuts_premises_and_temporal.py
@@ -177,7 +177,7 @@ def test_b3_exp_c1c_orthogonal_coalescing_and_rev71_n2_undercutter_provenance():
     qi = QueryIntervalRecord.from_utc(T0, T2)
 
     # Case 4: Source A in [T0, T1), Source B in [T1, T2) -> SUSTAINED + PROVENANCE_SEGMENTED
-    c1 = _claim("c1", p, scope=_sc(T0, T2))
+    c1 = _claim("c1", p, scope=_sc(T0, T2), src_id="sA")
     e1 = _ev("e1", "c1", src_id="sA", scope=_sc(T0, T1))
     e2 = _ev("e2", "c1", src_id="sB", scope=_sc(T1, T2))
     snap_src = CognitiveGraphSnapshot.build(head=HEAD_STD, sources=[sa, sb], propositions=[p], claims=[c1], evidences=[e1, e2], justifications=[])
# 03_COGNITIVE_ARCHITECTURE/tests/test_b5_exp_c1_to_c8_protocols.py
diff --git a/03_COGNITIVE_ARCHITECTURE/tests/test_b5_exp_c1_to_c8_protocols.py b/03_COGNITIVE_ARCHITECTURE/tests/test_b5_exp_c1_to_c8_protocols.py
index 68c2bea..48a165b 100644
--- a/03_COGNITIVE_ARCHITECTURE/tests/test_b5_exp_c1_to_c8_protocols.py
+++ b/03_COGNITIVE_ARCHITECTURE/tests/test_b5_exp_c1_to_c8_protocols.py
@@ -608,7 +608,7 @@ def test_exp_c3_thirty_positive_provenance_chains_and_prem01_to_prem08_vs_b3():
 
     for idx in range(1, 31):
         depth = ((idx - 1) % 5) + 1
-        sources = [_src("s_root1"), _src("s_root2")]
+        sources = [_src("s1"), _src("s_root1"), _src("s_root2")]
         props: list[PropositionRecord] = []
         claims: list[ClaimRecord] = []
         evidences: list[EvidenceRecord] = []
@@ -881,7 +881,8 @@ def test_exp_c6a_fifteen_unresolved_conflicts_sybil_and_quarantine_non_hiding_vs
     for idx in range(1, 6):
         p = _prop(f"CfBool-{idx}", "p")
         srcs = [_src(f"syb_{k}", ig="ig-sybil-cluster") for k in range(10 if idx == 5 else idx)] + [_src("s_indep", ig="ig-independent")]
-        c_pos, c_neg = _claim("cp", p, pol=ClaimPolarity.AFFIRM), _claim("cn", p, pol=ClaimPolarity.NEGATE)
+        c_pos = _claim("cp", p, pol=ClaimPolarity.AFFIRM, src_id=srcs[0].source_id)
+        c_neg = _claim("cn", p, pol=ClaimPolarity.NEGATE, src_id="s_indep")
         evs = [_ev(f"ep_{k}", s.source_id, claim_id="cp") for k, s in enumerate(srcs[:-1])] + [_ev("en", "s_indep", claim_id="cn")]
         snap = _snap(sources=srcs, props=[p], claims=[c_pos, c_neg], evidences=evs)
         qd = eng.evaluate_query(snapshot=snap, proposition_key=p.proposition_key, query_start_utc=T0, query_end_utc=T4, query_target=QueryTargetSpec.for_boolean())
@@ -964,7 +965,7 @@ def test_exp_c6b_ten_insufficient_evidence_and_five_clean_quarantine_controls():
         if idx <= 3:
             sn = _snap(sources=[_src("sq", tier=ReliabilityTier.TIER_0_PROPOSAL_QUARANTINE)], props=[pq], claims=[_claim("cq", pq, q_state=QuarantineState.UNVERIFIED_PROPOSAL, src_id="sq")], evidences=[])
         else:
-            sn = _snap(sources=[_src("sq", tier=ReliabilityTier.TIER_0_PROPOSAL_QUARANTINE)], props=[pq], claims=[_claim("cq", pq)], evidences=[_ev("eq", "sq", claim_id="cq", q_state=QuarantineState.UNVERIFIED_PROPOSAL)])
+            sn = _snap(sources=[_src("s1"), _src("sq", tier=ReliabilityTier.TIER_0_PROPOSAL_QUARANTINE)], props=[pq], claims=[_claim("cq", pq)], evidences=[_ev("eq", "sq", claim_id="cq", q_state=QuarantineState.UNVERIFIED_PROPOSAL)])
         qd_q = eng.evaluate_query(snapshot=sn, proposition_key=pq.proposition_key, query_start_utc=T0, query_end_utc=T4, query_target=QueryTargetSpec.for_boolean())
         assert qd_q.overall_decision_status == OverallDecisionStatus.QUARANTINED_PROPOSAL
         assert qd_q.slices[0].raw_fde_value == FdeValue.N and qd_q.slices[0].quarantine_state == QuarantineState.UNVERIFIED_PROPOSAL
# 03_COGNITIVE_ARCHITECTURE/tests/test_b5_inf_t01_to_t10_protocols.py
diff --git a/03_COGNITIVE_ARCHITECTURE/tests/test_b5_inf_t01_to_t10_protocols.py b/03_COGNITIVE_ARCHITECTURE/tests/test_b5_inf_t01_to_t10_protocols.py
index 31af175..a7d9dd1 100644
--- a/03_COGNITIVE_ARCHITECTURE/tests/test_b5_inf_t01_to_t10_protocols.py
+++ b/03_COGNITIVE_ARCHITECTURE/tests/test_b5_inf_t01_to_t10_protocols.py
@@ -26,7 +26,7 @@ from thoth_cognitive.entities import (
     SnapshotHead,
     SourceRecord,
 )
-from thoth_cognitive.positive_graph import evaluate_slice_on_dag
+from thoth_cognitive.positive_graph import collect_structural_ancestor_subgraph, evaluate_slice_on_dag
 from thoth_cognitive.propkey_v1 import make_propkey_v1
 from thoth_cognitive.scope import QueryIntervalRecord, ScopeRecord
 from thoth_memory.attestation import (
@@ -59,7 +59,53 @@ from thoth_runtime.models_pydantic import (
     ValueDomainType,
 )
 
-from oracles.brute_force_dag import oracle_brute_fixed_point_dag
+from oracles.brute_force_dag import (
+    oracle_brute_fixed_point_dag,
+    oracle_evaluate_full_dag_state_at_fixed_point,
+)
+
+
+def _enumerate_distinct_topological_orders(
+    nodes: list[str],
+    edges: list[tuple[str, str]],
+    *,
+    limit: int = 5,
+) -> list[tuple[str, ...]]:
+    """Deterministic backtracking Kahn enumeration of up to `limit` genuinely distinct valid topological orders (C-02)."""
+    unique_nodes = sorted(set(nodes))
+    adj: dict[str, set[str]] = {n: set() for n in unique_nodes}
+    indeg: dict[str, int] = {n: 0 for n in unique_nodes}
+    for u, v in set(edges):
+        if u in adj and v in adj and v not in adj[u]:
+            adj[u].add(v)
+            indeg[v] += 1
+
+    results: list[tuple[str, ...]] = []
+    chosen: list[str] = []
+    remaining: set[str] = set(unique_nodes)
+
+    def _backtrack() -> None:
+        if len(results) >= limit:
+            return
+        if not remaining:
+            results.append(tuple(chosen))
+            return
+        ready = sorted(n for n in remaining if indeg[n] == 0)
+        for node in ready:
+            if len(results) >= limit:
+                return
+            remaining.remove(node)
+            chosen.append(node)
+            for nxt in adj[node]:
+                indeg[nxt] -= 1
+            _backtrack()
+            for nxt in adj[node]:
+                indeg[nxt] += 1
+            chosen.pop()
+            remaining.add(node)
+
+    _backtrack()
+    return results
 
 
 NOW = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
@@ -438,24 +484,66 @@ def test_inf_t08_topological_orders_permutations_and_brute_force_dag_oracle():
         assert info["fixed_point_count"] == 1
         fp = fps[0]
 
+        # C-02: Evaluate ALL 6 slots (not only target p5!) and compare full DAG state against brute-force oracle:
+        #   - full active justification set across the ENTIRE DAG (== fp),
+        #   - consolidated slot_consistency_status, raw_fde_value, decision_status, quarantine_state,
+        #   - open_conflict_ids, positive/negative witnesses, and active_claim_ids per slot!
+        slot_queries = {
+            p0.proposition_key: QueryTargetSpec.for_boolean(),
+            p1.proposition_key: QueryTargetSpec.for_enum_value("x"),
+            p2.proposition_key: QueryTargetSpec.for_free_text(f"txt {trial}"),
+            p3.proposition_key: QueryTargetSpec.for_numeric_interval_wire({"low_exact": "0/1", "low_closed": True, "high_exact": "30/1", "high_closed": True, "unit_si": "K"}),
+            p4.proposition_key: QueryTargetSpec.for_boolean(),
+            p5.proposition_key: QueryTargetSpec.for_boolean(),
+        }
+        oracle_full = oracle_evaluate_full_dag_state_at_fixed_point(
+            snapshot=base_snap, slot_queries=slot_queries, active_justs=fp,
+            slice_interval=sl_iv, query_interval=sl_iv,
+        )
+
         ref_agg = evaluate_slice_on_dag(snapshot=base_snap, target_slot=p5.proposition_key, target_query=QueryTargetSpec.for_boolean(), slice_interval=sl_iv, query_interval=sl_iv)
         ref_hash = sha256_jcs(ref_agg.model.model_dump(mode="json"))
 
-        active_p5_j = {jid for jid in ref_agg.model.provenance_tuple.active_justification_ids if jid in {"j5", "j6"}}
-        expected_p5_j = {jid for jid in fp if jid in {"j5", "j6"}}
-        assert active_p5_j == expected_p5_j
-
-        # 5 distinct valid topological orders (p0,p2 independent; p3,p4 independent except p3->p4 via j3)
-        valid_orders = [
-            (p0.proposition_key, p1.proposition_key, p2.proposition_key, p3.proposition_key, p4.proposition_key, p5.proposition_key),
-            (p0.proposition_key, p2.proposition_key, p1.proposition_key, p3.proposition_key, p4.proposition_key, p5.proposition_key),
-            (p2.proposition_key, p0.proposition_key, p1.proposition_key, p3.proposition_key, p4.proposition_key, p5.proposition_key),
-            (p0.proposition_key, p1.proposition_key, p2.proposition_key, p3.proposition_key, p4.proposition_key, p5.proposition_key),
-            (p2.proposition_key, p0.proposition_key, p1.proposition_key, p3.proposition_key, p4.proposition_key, p5.proposition_key),
+        # Collect FULL-DAG active justifications & per-slot canonical hashes from production engine
+        prod_all_active_justs: set[str] = set()
+        ref_slot_hashes: dict[str, str] = {}
+        for sk, qt in slot_queries.items():
+            agg_k = evaluate_slice_on_dag(snapshot=base_snap, target_slot=sk, target_query=qt, slice_interval=sl_iv, query_interval=sl_iv)
+            ref_slot_hashes[sk] = sha256_jcs(agg_k.model.model_dump(mode="json"))
+            prod_all_active_justs.update(agg_k.model.provenance_tuple.active_justification_ids)
+            o_k = oracle_full[sk]
+            assert agg_k.model.raw_fde_value.value == o_k["raw_fde_value"]
+            assert agg_k.model.slot_consistency_status.value == o_k["slot_consistency_status"]
+            assert agg_k.model.decision_status.value == o_k["decision_status"]
+            assert agg_k.model.quarantine_state.value == o_k["quarantine_state"]
+            assert list(agg_k.model.open_conflict_ids) == o_k["open_conflict_ids"]
+            assert list(agg_k.model.provenance_tuple.fde_witnesses.positive_witness_claim_ids) == o_k["positive_witness_claim_ids"]
+            assert list(agg_k.model.provenance_tuple.fde_witnesses.negative_witness_claim_ids) == o_k["negative_witness_claim_ids"]
+            assert list(agg_k.model.provenance_tuple.active_claim_ids) == o_k["active_claim_ids"]
+        assert frozenset(prod_all_active_justs) == fp
+
+        # C-02: Enumerate ALL genuinely distinct valid topological orders (up to 5; here this 6-node DAG has exactly 3)
+        dag_edges = [
+            (prem.proposition_key, j.target_proposition_key)
+            for j in justs
+            for prem in j.in_premises
         ]
+        valid_orders = _enumerate_distinct_topological_orders(
+            [pr.proposition_key for pr in props], dag_edges, limit=5
+        )
+        assert len(valid_orders) == 3  # Exact real count of valid topological orders for this 6-node DAG
+        assert len(set(valid_orders)) == len(valid_orders)  # Strictly distinct (ZERO duplicates!)
         for topo_ord in valid_orders:
+            pos_map = {node: idx for idx, node in enumerate(topo_ord)}
+            assert all(pos_map[u] < pos_map[v] for u, v in dag_edges)
             agg_o = evaluate_slice_on_dag(snapshot=base_snap, target_slot=p5.proposition_key, target_query=QueryTargetSpec.for_boolean(), slice_interval=sl_iv, query_interval=sl_iv, canonical_order=topo_ord)
             assert sha256_jcs(agg_o.model.model_dump(mode="json")) == ref_hash
+            # Also confirm EVERY slot's full provenance/decision/conflict/witness hash matches across all distinct orders
+            for sk, qt in slot_queries.items():
+                rel_sk = collect_structural_ancestor_subgraph(snapshot=base_snap, target_slot=sk)[0]
+                sub_ord = tuple(node for node in topo_ord if node in rel_sk)
+                agg_sk = evaluate_slice_on_dag(snapshot=base_snap, target_slot=sk, target_query=qt, slice_interval=sl_iv, query_interval=sl_iv, canonical_order=sub_ord)
+                assert sha256_jcs(agg_sk.model.model_dump(mode="json")) == ref_slot_hashes[sk]
 
         for _ in range(10):
             p_shuf, c_shuf, e_shuf, j_shuf = list(props), list(claims), list(evs), list(justs)
# 03_COGNITIVE_ARCHITECTURE/tests/oracles/brute_force_dag.py
diff --git a/03_COGNITIVE_ARCHITECTURE/tests/oracles/brute_force_dag.py b/03_COGNITIVE_ARCHITECTURE/tests/oracles/brute_force_dag.py
index eaf36e5..9ff1971 100644
--- a/03_COGNITIVE_ARCHITECTURE/tests/oracles/brute_force_dag.py
+++ b/03_COGNITIVE_ARCHITECTURE/tests/oracles/brute_force_dag.py
@@ -227,6 +227,74 @@ def oracle_brute_fixed_point_dag(
     return fixed_points, {"candidate_count": len(j_cand), "fixed_point_count": len(fixed_points)}
 
 
+def oracle_evaluate_full_dag_state_at_fixed_point(
+    *,
+    snapshot: CognitiveGraphSnapshot,
+    slot_queries: dict[str, QueryTargetSpec],
+    active_justs: frozenset[str],
+    slice_interval: QueryIntervalRecord,
+    query_interval: QueryIntervalRecord,
+) -> dict[str, dict[str, Any]]:
+    """Compute consolidated slot state, conflicts, witnesses, provenance, and decision_status
+    for EVERY slot in `slot_queries` directly from the brute-force fixed-point subset `active_justs` (C-02).
+    """
+    relevant_slots = frozenset(slot_queries.keys())
+    slot_states = _eval_state_under_justification_subset(
+        snapshot=snapshot,
+        relevant_slots=relevant_slots,
+        active_justs=active_justs,
+        slice_interval=slice_interval,
+        query_interval=query_interval,
+    )
+    out: dict[str, dict[str, Any]] = {}
+    for slot_key in sorted(slot_queries.keys()):
+        prop = snapshot.propositions[slot_key]
+        assertions, q_state = slot_states[slot_key]
+        active_cids = sorted({a.claim_id for a in assertions})
+        claim_scopes = {cid: snapshot.claims[cid].scope for cid in active_cids if cid in snapshot.claims}
+        d_ev = evaluate_domain_slot(
+            proposition=prop,
+            assertions=assertions,
+            query_target=slot_queries[slot_key],
+            slice_interval=slice_interval,
+            claim_scopes=claim_scopes,
+            query_interval=query_interval,
+        )
+        agg = build_aggregated_slice(
+            value_domain_type=prop.value_domain_type,
+            slice_interval=slice_interval,
+            domain_eval=d_ev,
+            quarantine_state=q_state,
+            active_claim_ids=active_cids,
+            active_evidence_ids=[],
+            active_justification_ids=[],
+            active_source_ids=[],
+            evidence_state={},
+            active_undercutter_ids=[],
+            undercutter_records=[],
+        )
+        local_active_justs = sorted(
+            j.justification_id
+            for j in snapshot.justifications_by_target_prop.get(slot_key, ())
+            if j.justification_id in active_justs
+            and snapshot.claims[j.target_claim_id].quarantine_state == QuarantineState.NONE
+            and snapshot.claims[j.target_claim_id].lifecycle_status == ClaimLifecycleStatus.ACTIVE
+            and covers(snapshot.claims[j.target_claim_id].scope, slice_interval)
+        )
+        out[slot_key] = {
+            "raw_fde_value": agg.model.raw_fde_value.value,
+            "slot_consistency_status": agg.model.slot_consistency_status.value,
+            "decision_status": agg.model.decision_status.value,
+            "quarantine_state": agg.model.quarantine_state.value,
+            "open_conflict_ids": list(agg.model.open_conflict_ids),
+            "positive_witness_claim_ids": list(agg.model.provenance_tuple.fde_witnesses.positive_witness_claim_ids),
+            "negative_witness_claim_ids": list(agg.model.provenance_tuple.fde_witnesses.negative_witness_claim_ids),
+            "active_claim_ids": active_cids,
+            "local_active_justification_ids": local_active_justs,
+        }
+    return out
+
+
 def oracle_brute_temporal_ref(
     elementary_slices: list[AggregatedSlice],
     coalesced_slices: list[AggregatedSlice],
```

---

## 5. Preservação de Baselines Protegidos

- **M1.2 protegido:** `49/49` arquivos (incl. `40/40` core) — `0` divergências.
- **DEV6 (`M2-A`) protegido:** `60/60` arquivos (`02_NEURAL_MODEL/`, `04_MEMORY/`, `06_TRAINING/`, `09_INTEGRATION_RUNTIME/`) — `0` divergências.
- **DEV7 (`M2-B`) imutável:** `17/17` artefatos em `07_EXPERIMENTS/M2B_EVIDENCE_PACK_v0.7.0.dev7/` preservados intactos; `_M2B_WORKSPACE/` HEAD preservado em `d705d9da7f681010c4e6695143c88433aa349255`.
- **Pasta raiz oficial `03_COGNITIVE_ARCHITECTURE/`:** `0` arquivos `.py` presentes (não modificada).
- **Contratos `0.7.0-draft`:** inalterados.
