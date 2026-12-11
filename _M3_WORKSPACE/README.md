# THOTH.ai — Base de Código `M1.2` + Núcleo Neural `M2-A` + Motor Cognitivo Próprio `M2-B` (`0.7.0.dev9` / `0.7.0-draft`)

> **Aviso `D-019`:** Projeto estritamente privado e proprietário (ver `NOTICE_PROPRIETARY.md`). Nenhuma licença pública concedida.  
> **Versionamento:**  
> - **Versão técnica do pacote:** **`0.7.0.dev9`** (correção residual focalizada Missão 05.2 `DEV8-B03-R` sobre o baseline imutável `0.7.0.dev8`: enforça completude, unicidade e ordenação canônica exata nos 5 índices secundários de `CognitiveGraphSnapshot`; preserva integralmente `M1.2`, `M2-A` `0.7.0.dev6` e as correções `DEV7-B01`–`DEV7-B04` / `C-01`–`C-06`).  
> - **Versão contratual (schemas):** **`0.7.0-draft`** — **IMUTÁVEL** (preservada sem congelamento automático e sem alterações nos 5 JSON Schemas executáveis de `M1.2`).  
> **Estado real da validação:**  
> - **Marco `M1.2` (`0.7.0.dev3`):** encerrado, aceito e preservado integralmente byte a byte (`40/40` arquivos core imutáveis, `104/104` testes preservados sem PyTorch).  
> - **Marco `M2-A` (`0.7.0.dev6`):** formalmente encerrado e aceito (`152/152` testes no Colab T4, `EXP-N1`, `EXP-N2`, `EXP-N6a` e `EXP-N7` aprovados, `F-01`–`F-09` aceitos; código neural `02_NEURAL_MODEL/` e `06_TRAINING/` preservado integralmente sem alterações).  
> - **Marco `M2-B` (`0.7.0.dev9`):** candidato final corretivo local em CPU pura (ZERO PyTorch, ZERO GPU, ZERO créditos Colab) aguardando aceite independente; encerramento formal **PENDENTE** de parecer independente.  
> - **Fora de escopo / BLOQUEADOS:** `M3` (corpus real e treinamento linguístico — bloqueado até gate `D-008 + D-019 + D-020`), `M4`, `M5` (`thoth_adapter` híbrido neural-cognitivo), `M6`, `REV8` e promoção em `releases/`.

---

## 1. Arquitetura do Motor Cognitivo Próprio (`M2-B` — `thoth_cognitive`)

O pacote `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/` implementa integralmente o núcleo lógico-epistêmico simbólico da **REV7.1**, do **Adendo Formal de Inferência** e do planejamento aprovado `v0.1.1` (`M2B-B01`–`M2B-B05`), com **zero novas dependências de runtime** além da base imutável `M1.2`:

- `scope.py`: `QueryIntervalRecord`, `ScopeRecord`, cobertura exata `covers()` e interseção temporal semi-aberta `[start, end)`.
- `propkey_v1.py`: delegação estrita para `compute_propkey_v1()` e `compute_canonical_conflict_id()` de `M1.2` (`v = 1`, preservação de caixa em `subject_id`, `canonical_text` obrigatório em `FREE_TEXT`).
- `entities.py`: registros imutáveis de snapshot (`CognitiveGraphSnapshot`, `QueryTargetSpec`, `OperationTelemetry`).
- `rational_intervals.py`: álgebra de intervalos 1D em racionais exatos (`fractions.Fraction` + sentinelas `-inf`/`+inf`), zero float, zero epsilon.
- `witness_fde_1d.py`: algoritmo exato 1D sem epsilon da REV7.1 §4.2.2 (`canonical_pos_witness_nlogn` com decomposição celular e *lazy min-heaps* `H_L`/`H_R`, `canonical_neg_aff_witness`, `greedy_neg_cover_mlogm` e partição exata em 6 estados de `NUMERIC_INTERVAL`).
- `decision_status_table.py`: partição exata `4/4/5/6` (união global `9`), função total pura `compute_decision_status()` (`144` classes normativas da Tabela §4.4) e validador estrutural separado `validate_slice_structural_invariants()` (`THOTH-ERR-INTEGRITY-500:INCONSISTENT_SLICE_STATE`).
- `domain_fde_bridge.py`: mapeamento normativo `stance x polarity` e avaliação unificada nos 4 domínios (`BOOLEAN`, `FREE_TEXT`, `EXCLUSIVE_ENUM`, `NUMERIC_INTERVAL`) com IDs canônicos `cf1:`.
- `material_aggregation.py`: agregação determinística de `DecisionMaterialTuple` e `ProvenanceTuple` em chaves canônicas RFC 8785 JCS.
- `undercut_projection.py`: Fase 1 pré-DAG das 7 cláusulas `(a)`–`(g)` e precedência fechada em 5 estados de `UNDERCUTS` com segregação total de `undercutter_records[]`.
- `justification_projection.py`: avaliação de premissas explícitas `AFFIRM -> T` e `NEGATE -> F` (`FDE N` jamais satisfaz `NEGATE`), bloqueio sob quarentena/conflito, `AND` interno e `OR` lógico.
- `positive_graph.py`: Fases 2 e 3 da consolidação topológica em passo único no DAG `G_slot` (validação defensiva `BLOCKED_CYCLE`, ordem canônica de Kahn, congelamento irreversível por slot, memoização intra-consulta alternável `use_memoization=True/False` e timeout cooperativo `408`).
- `temporal_slicer.py`: delegação direta a `collect_ancestor_temporal_boundaries()` de `M1.2` + coalescência ortogonal de fatias (`DecisionMaterialTuple` e `ProvenanceTuple`).
- `identifiability.py`: identificabilidade finita determinística (REV7.1 §5), contadores `observed_*` vs. `total_*` (`null` sob truncamento/parada antecipada) e rejeição fail-closed `400` de domínios ilimitados.
- `memory_snapshot.py`: snapshot de leitura transacional consistente em SQLite (`mode=ro`, `PRAGMA query_only = ON`, transação única `BEGIN DEFERRED`, zero DML).
- `engine.py`: fachada `ThothCognitiveEngine`, validação estática de bundles declarativos no boot (`INF-T10`), guarda `write_autonomy_enabled = False` (`D-020`), congelamento profundo de payload via JCS, política de autorização específica por operação e atestação HMAC-SHA256 via `compute_canonical_write_digest()` e `sign_decision_attestation()` de `M1.2`.
- `baselines.py`: controles comparativos formais `B1a`, `B1b`, `B2`, `B3` e `CTRL-REV6`.

---

## 2. Mapa de Módulos (13 Pastas Oficiais)

- **`03_COGNITIVE_ARCHITECTURE/`** *(implementado em `M2-B` `0.7.0.dev7`, corrigido em `0.7.0.dev8` e `0.7.0.dev9`)*: `src/thoth_cognitive/` (17 módulos), `scripts/profile_m2b_cpu.py`, `tests/` (`test_b1`–`test_b5`, `test_dev8_corrective_regressions.py`, `test_dev9_b03r_snapshot_indices.py` + `tests/oracles/` incluindo `independent_interval_ref.py`).
- **`04_MEMORY/`** — baseline `M1.2` preservado byte a byte.
- **`09_INTEGRATION_RUNTIME/`** — baseline `M1.2` preservado byte a byte (`schemas/v0.7.0/` com os 5 JSON Schemas `0.7.0-draft`, `src/thoth_runtime/`, `src/thoth_adapter/` reservado para `M5`).
- **`02_NEURAL_MODEL/`** e **`06_TRAINING/`** — baseline `M2-A` `0.7.0.dev6` formalmente encerrado e preservado integralmente sem alterações (inclui `THOTH_M2A_COLAB_T4_v0.1.ipynb` e as duas variantes `Thoth-GPT-Modern` isoladas sob `[neural]`):

| Variante Neural (`M2-A` `0.7.0.dev6`) | Vocabulário (`V`) | `N_total` | `N_emb` (tied) | `N_non_emb` |
| :--- | ---: | ---: | ---: | ---: |
| **`A-Nano-Subword`** | `8192` *(sintético fechado)* | `13.767.552` | `3.145.728` | `10.621.824` |
| **`A-Nano-Byte`** | `260` *(4 especiais + 256 bytes UTF-8)* | `10.721.664` | `99.840` | `10.621.824` |

---

## 3. Instalação e Execução em CPU Pura (Sem PyTorch)

As dependências de runtime do pacote (`pydantic`, `jsonschema`, `PyYAML`, `cryptography`, `rfc8785`) permanecem estritamente idênticas a `M1.2`. **O núcleo `M1.2 + M2-B` (`thoth_memory`, `thoth_runtime`, `thoth_cognitive`) funciona 100% sem PyTorch e sem GPU.**

### 3.1 Núcleo `M1.2 + M2-B` Sem PyTorch (Linux / Windows)
```bash
python3 -m venv .venv_thoth_m2b
source .venv_thoth_m2b/bin/activate
pip install --upgrade pip
pip install -r requirements-m2b-dev8-cpu-linux-py312.lock   # ou requirements-m2b-dev8-cpu-windows-py315.lock
pip install --no-deps thoth_ai_m1-0.7.0.dev9-py3-none-any.whl
pytest 04_MEMORY/tests 09_INTEGRATION_RUNTIME/tests 03_COGNITIVE_ARCHITECTURE/tests
```

### 3.2 Regressão Completa Acumulada (`M1.2 + M2-A + M2-B`) com Ambiente Neural Opcional `[neural]`
```bash
pytest 04_MEMORY/tests 09_INTEGRATION_RUNTIME/tests 02_NEURAL_MODEL/tests 03_COGNITIVE_ARCHITECTURE/tests
```

### 3.3 Profiling Simbólico em CPU Pura e Oráculos de Força Bruta (§7)
```bash
python 03_COGNITIVE_ARCHITECTURE/scripts/profile_m2b_cpu.py --out-dir ./m2b_cpu_out
```

---

## 4. Governança e Segurança

- **Zero autonomia de escrita (`D-020`):** `write_autonomy_enabled = False` enforçado em boot e em política.
- **Zero DML SQL direto no motor cognitivo:** todas as leituras ocorrem via `mode=ro` + `PRAGMA query_only = ON` + `BEGIN DEFERRED`; escritas passam exclusivamente pela `MemoryWritePolicyEngine` de `M1.2` com atestação HMAC-SHA256 vinculada à operação e ao payload congelado.
- **Separação rigorosa `M2-B` vs. `M5`:** nenhuma reivindicação de economia de tokens, latência integrada ou ganho neural-cognitivo é declarada em `M2-B`.
- **Contratos não congelados:** `0.7.0-draft` mantido sem congelamento automático até deliberação expressa do responsável.
