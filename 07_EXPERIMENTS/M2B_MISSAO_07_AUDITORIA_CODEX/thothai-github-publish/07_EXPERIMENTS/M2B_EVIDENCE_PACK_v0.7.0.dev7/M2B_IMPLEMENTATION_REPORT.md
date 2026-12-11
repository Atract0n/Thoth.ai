# THOTH.ai — Relatório de Implementação de M2-B (`0.7.0.dev7`)

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`)  
**Marco:** **M2-B** — Motor Cognitivo Próprio (Fases **B0** a **B6**)  
**Versão técnica:** **`0.7.0.dev7`** *(avanço exclusivo de M2-B sobre o baseline neural encerrado `0.7.0.dev6`; não constitui patch de M2-A)*  
**Versão contratual:** **`0.7.0-draft`** *(preservada integralmente sem congelamento automático)*  
**Workspace Git isolado (`_M2B_WORKSPACE`):** origem `090d95db1915cd855417a8e6ebb8b18f22f28175` -> final `d705d9da7f681010c4e6695143c88433aa349255`  
**Baseline de origem verificado:** `thoth_ai_m2a_v0.7.0.dev6.zip` (`204.995 B`, SHA-256 `DA04FB05DC3F3741EE648D6E60842E1C72182477E538C4FC9832A884A491AC50`)  
**Regime de execução:** **100% CPU local pura (ZERO PyTorch no núcleo cognitivo, ZERO GPU, ZERO créditos Colab Pro)**  
**Data:** 08/12/2026

---

## 1. Resumo Executivo por Fase (B0–B6)

| Fase | Escopo Executado | Portão de Validação | Resultado |
| :--- | :--- | :--- | :--- |
| **B0** | Verificação de hash de `DEV6`, extração limpa em `_M2B_WORKSPACE/`, inicialização Git isolada, configuração `0.7.0.dev7` em `pyproject.toml`, auditoria de imutabilidade de `M1.2` e baseline `104/104` sem PyTorch. | `104/104` M1.2 sem `torch`; `49/49` arquivos `M1.2` intactos. | **APROVADO** |
| **B1** | `scope.py`, `propkey_v1.py`, `entities.py`, `rational_intervals.py`, `witness_fde_1d.py` + oráculo independente `tests/oracles/brute_force_1d.py` + `test_b1_foundations_and_1d.py`. | `5/5` suítes B1; `10/10` casos `T3`; `0` divergências nos oráculos 1D. | **APROVADO** |
| **B2** | `decision_status_table.py`, `domain_fde_bridge.py`, `material_aggregation.py` + `test_b2_fde_domains_and_decision_table.py`. | `4/4/5/6` (união `9`); `144/144` classes §4.4; validador estrutural `500`; `stance x polarity`. | **APROVADO** |
| **B3** | `undercut_projection.py`, `justification_projection.py`, `positive_graph.py`, `temporal_slicer.py` + oráculo `tests/oracles/brute_force_dag.py` + `test_b3_dag_undercuts_premises_and_temporal.py`. | `8/8` `PREM-01`–`08`; `EXP-C1c` + `REV7.1-N2`; `INF-T01`–`09`; `0` divergências no oráculo DAG `2^card(J)`. | **APROVADO** |
| **B4** | `identifiability.py`, `memory_snapshot.py`, `engine.py`, `baselines.py`, `__init__.py` + `test_b4_identifiability_snapshot_and_engine.py`. | `EXP-C6c`; `INF-T10`; snapshot RO transacional sob WAL concorrente; política específica por operação; rollback Ed25519; backup WAL; timeout cooperativo `408`. | **APROVADO** |
| **B5** | `test_b5_exp_c1_to_c8_protocols.py`, `test_b5_inf_t01_to_t10_protocols.py`, `test_b5_exp_c9_property_and_oracles.py` + script reproduzível `scripts/profile_m2b_cpu.py`. | `43/43` testes M2-B (`25/25` protocolos); `8.700` ensaios em 4 oráculos (`0` divergências); `250` exemplos `Hypothesis`; `8/8` métricas CPU §7. | **APROVADO** |
| **B6** | Auditoria de imutabilidade (`49/49` M1.2 + `60/60` DEV6 protegidos), `THIRD_PARTY_LICENSES_M2B.md` + lockfiles, 4 baterias de regressão (Win sem/com `torch`, Linux checkout e wheel fora do checkout), ZIP + wheel + evidências. | `100%` regressões verdes em Windows e Linux; paridade `17/17` módulos `thoth_cognitive` no wheel vs. ZIP; `0` mutações em baselines históricos. | **APROVADO** |

---

## 2. Inventário dos 17 Módulos de Produção (`thoth_cognitive`)

| Módulo | Linhas | Tamanho (bytes) | Responsabilidade Normativa |
| :--- | ---: | ---: | :--- |
| `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/__init__.py` | `65` | `1914` | Exportações públicas do pacote `thoth_cognitive` (`__version__ = 0.7.0.dev7`, `CONTRACT_VERSION = 0.7.0-draft`). |
| `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/baselines.py` | `154` | `6080` | Controles comparativos formais `B1a`, `B1b`, `B2`, `B3` e `CTRL-REV6` (`THOTH_EXPERIMENT_PLAN_v0.7.md` §3). |
| `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/decision_status_table.py` | `214` | `8858` | Partição normativa `4/4/5/6` (união `9`), função total pura `compute_decision_status` (`144` classes §4.4) e validador estrutural separado `validate_slice_structural_invariants` (`500`). |
| `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/domain_fde_bridge.py` | `563` | `21270` | Tabela `stance x polarity` e ponte unificada evidência -> FDE nos 4 domínios com IDs canônicos `cf1:` e sobreposição canônica de conflito. |
| `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/engine.py` | `491` | `22572` | Fachada `ThothCognitiveEngine`, validação estática de bundles (`INF-T10`), guarda `write_autonomy_enabled = False`, deep-freeze JCS, política por operação e atestação HMAC-SHA256 via `M1.2`. |
| `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/entities.py` | `335` | `12043` | Registros imutáveis de snapshot (`CognitiveGraphSnapshot`, `QueryTargetSpec`, `OperationTelemetry`). |
| `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/identifiability.py` | `171` | `6821` | Identificabilidade finita determinística (REV7.1 §5), contadores `observed_*` vs. `total_*` (`null` sob truncamento/parada antecipada) e rejeição `400` de domínios infinitos. |
| `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/justification_projection.py` | `166` | `6495` | Projeção de premissas explícitas `AFFIRM -> T` e `NEGATE -> F` (`FDE N` jamais satisfaz `NEGATE`), bloqueio sob conflito/quarentena (`Audit-1B`), `AND` e `OR`. |
| `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/material_aggregation.py` | `162` | `6380` | Construção canônica de `DecisionMaterialTuple` e `ProvenanceTuple` com chaves RFC 8785 JCS para coalescência ortogonal. |
| `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/memory_snapshot.py` | `299` | `11663` | Snapshot transacional consistente de leitura SQLite (`mode=ro`, `PRAGMA query_only = ON`, `BEGIN DEFERRED`, zero DML). |
| `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/positive_graph.py` | `428` | `18952` | Fases 2 e 3 da consolidação topológica no DAG `G_slot` (validação defensiva `422 BLOCKED_CYCLE`, ordem de Kahn, congelamento irreversível, memoização alternável e timeout cooperativo `408`). |
| `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/propkey_v1.py` | `52` | `1468` | Delegação estrita a `compute_propkey_v1()` e `compute_canonical_conflict_id()` de `M1.2` (`M2B-B01`). |
| `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/rational_intervals.py` | `377` | `14037` | Álgebra exata de intervalos 1D em `Q U {-inf, +inf}` via `fractions.Fraction`, zero float, zero epsilon. |
| `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/scope.py` | `116` | `3858` | Intervalos temporais semi-abertos `[start, end)`, escopo normalizado e cobertura exata `covers()`. |
| `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/temporal_slicer.py` | `162` | `6599` | Delegação a `collect_ancestor_temporal_boundaries()` de `M1.2` + coalescência ortogonal de fatias e estados globais. |
| `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/undercut_projection.py` | `204` | `7628` | Fase 1 pré-DAG de `UNDERCUTS` (7 cláusulas `(a)`–`(g)`, 5 estados em precedência fechada e segregação em `undercutter_records[]`). |
| `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/witness_fde_1d.py` | `426` | `15645` | Algoritmo 1D sem epsilon da REV7.1 §4.2.2 (`canonical_pos_witness_nlogn` com células e *lazy min-heaps* `H_L`/`H_R`, `canonical_neg_aff_witness`, `greedy_neg_cover_mlogm` e 6 estados numéricos). |

---

## 3. Garantias de Integração Segura com `M1.2` e Invariantes de Governança

1. **Preservação Integral de Baselines Imutáveis:** `49/49` arquivos imutáveis herdados de `M1.2` (incluindo os `40/40` arquivos core de `04_MEMORY/`, `09_INTEGRATION_RUNTIME/` e raiz) e `60/60` arquivos protegidos de `DEV6` (`02_NEURAL_MODEL/`, `04_MEMORY/`, `06_TRAINING/`, `09_INTEGRATION_RUNTIME/`) foram verificados byte a byte via SHA-256 sem nenhuma alteração.
2. **Zero Novas Dependências de Runtime:** `thoth_cognitive` utiliza exclusivamente a biblioteca padrão Python + as 5 dependências base de `M1.2` (`pydantic`, `jsonschema`, `PyYAML`, `cryptography`, `rfc8785`). `hypothesis` está estritamente isolado em `[project.optional-dependencies] dev-cognitive`. **ZERO PyTorch/GPU.**
3. **Assinatura Exata de `sign_decision_attestation` e `compute_canonical_write_digest`:** `engine.py` delega integralmente às funções imutáveis de `thoth_memory.attestation` sem introduzir `issuer` ou `audience` como parâmetros externos (constantes internas de `M1.2`).
4. **Isolamento Operacional e Zero Autonomia de Escrita (`D-020`):** `write_autonomy_enabled = False` é enforçado no construtor e na política; o payload é congelado via round-trip RFC 8785 JCS antes da política, digest e assinatura; `memory_snapshot.py` nunca executa DML SQL (`mode=ro`, `PRAGMA query_only = ON`, `BEGIN DEFERRED`).
5. **Consistência de Snapshot vs. Integridade Criptográfica:** `memory_snapshot.py` assegura consistência transacional de leitura sem rasgo entre tabelas sob WAL concorrente, distinguindo-se explicitamente da verificação criptográfica completa de projeções executada por `MemoryWritePolicyEngine.verify_integrity()` em `M1.2`.

---

## 4. Resumo das 4 Baterias de Regressão Multiplataforma Executadas

| Bateria / Log (`regression_logs/`) | Ambiente | PyTorch | Resultado Bruto Registrado |
| :--- | :--- | :---: | :--- |
| `M2B_DEV7_NO_TORCH_WINDOWS_PY315.log` | Windows x86_64, Python `3.15.1` (`[dev-cognitive]`) | **NÃO** | `======================= 147 passed in 86.84s (0:01:26) ========================` |
| `M2B_DEV7_FULL_CPU_LINUX_PY312.log` | Linux x86_64 Ubuntu `24.04.5` (WSL2), Python `3.12` (`[neural]` CPU) | SIM (opcional) | `======================= 194 passed in 275.92s (0:04:35) ========================` |
| `M2B_DEV7_LINUX_NO_TORCH.log` | Linux x86_64 Alpine (WSL2), Python `3.12` (checkout) | **NÃO** | `======================= 146 passed in 154.72s (0:02:34) ========================` |
| `M2B_DEV7_LINUX_WHEEL_OUTSIDE_CHECKOUT_NO_TORCH.log` | Linux x86_64 Alpine (WSL2), Python `3.12` (**wheel fora do checkout deletado**) | **NÃO** | `145 passed, 1 skipped, 50 warnings in 92.79s (0:01:32)` |

*Nota de transparência (F-09 e contagem `147` vs `146` / `194`):*
- No host Windows com `7,75 GiB` de RAM total operando acima de `84%` de uso global pelo sistema operacional, o guardrail ativo de RAM `F-09` de `M2-A` (`RAM_used_peak <= 0.80 * RAM_total`) atuou corretamente em `test_exp_n7_cpu_smoke`; no ambiente Linux Ubuntu `24.04.5` CPU (`7,5%` de RAM ocupada), a suíte acumulada completa passou `194/194` (`104` `M1.2` + `48` `M2-A` + `42` `M2-B`).
- O teste adicional #43 de `M2-B` (`test_exp_c9_hypothesis_1d_witness_cover_and_permutation_invariance`) executa automaticamente quando o extra opcional `[dev-cognitive]` (`hypothesis`) está instalado (`147` = `104` `M1.2` + `43` `M2-B` no Windows sem PyTorch), enquanto os ambientes estritamente livres de `hypothesis` executam todos os `104` `M1.2` + `42` `M2-B` (incluindo os `8.700` ensaios determinísticos dos 4 oráculos de força bruta) = `146` sem `torch` e `194` acumulados.
