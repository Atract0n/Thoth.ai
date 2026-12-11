# THOTH.ai — Relatório de Validação Matemática M2-B (`0.7.0.dev8`)

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`)  
**Baseline:** `0.7.0.dev8` / Contratos `0.7.0-draft`

---

## 1. Domínios, Tabela Total §4.4 e Matriz Estrutural (`DEV7-B02` + `C-01`)

- **Partição exata dos domínios (REV7.1 §4.2.1):** `BOOLEAN = 4`, `FREE_TEXT = 4`, `EXCLUSIVE_ENUM = 5`, `NUMERIC_INTERVAL = 6`; união global = `9` estados (`ALLOWED_SLOT_STATES_BY_DOMAIN`).
- **Função normativa total `compute_decision_status()`:** testada nas `144` classes x `4` multiplicidades de conflito `len(open_conflict_ids) in {0, 1, 2, 5}` (`576` combinações, `100%` conforme precedência §4.4: conflito > `T` > `F` > `N+quarentena` > `N`).
- **Validador estrutural separado `validate_slice_structural_invariants()`:** exaustivamente exercitado nas `4 x 9 x 4 x 2 x 2 x 3 = 1.728` tuplas `(domain, slot_status, raw_fde, quarantine, has_conflict, feasible_region_class)`, além de controles semânticos positivos completos confirmando conflitos legítimos com `FDE != B` (`F` em `EXCLUSIVE_ENUM`, `F`/`T`/`N` em `NUMERIC_INTERVAL`).

## 2. Protocolos `PREM-01..08`, `EXP-C1a..C9` e `INF-T01..T10`

- `PREM-01..PREM-08`: `8/8` aprovados (`AFFIRM->T`, `NEGATE->F`, `FDE N` jamais satisfaz `NEGATE`, bloqueio sob conflito/quarentena, `AND` interno + `OR` lógico).
- `EXP-C1a..EXP-C9` e `INF-T01..INF-T10`: `25/25` protocolos executáveis aprovados em CPU pura, preservando explicitamente o adiamento contratual de `EXP-C7c`.
- `C-02` (`INF-T08`): validação em DAGs multi-domínio aleatórios sobre TODAS as ordens topológicas estritamente distintas (`3/3` em `INF-T08` + `6/6` em `test_dev8_c02`) e paridade integral do conjunto global de justificativas ativas e estados de todos os slots contra o oráculo de ponto fixo `2^|J|`.
- **Property-based (`Hypothesis`):** `250` exemplos gerados com zero falhas em Windows e Linux (`hypothesis==6.170.34`, zero epsilon, invariância a permutações).

## 3. Resultados Completos dos Oráculos (`11.200` Ensaios, `0` Divergências)

| Oráculo | Nível de Independência (`C-03`) | Semente | Ensaios | Divergências | Tempo (ms) | Estado |
| :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| `independent_interval_ref_neg_cover` | `full_implementation_zero_shared_primitives` | `20261302` | 1000 | **0** | 248.62 | `PASS` |
| `independent_interval_ref_pos_and_neg_aff` | `full_implementation_zero_shared_primitives` | `20261301` | 1500 | **0** | 864.12 | `PASS` |
| `oracle_brute_fixed_point_dag` | `algorithmic` | `20260909` | 500 | **0** | 36383.25 | `PASS` |
| `oracle_brute_neg_cover_1d` | `algorithmic` | `20260708` | 3000 | **0** | 729.56 | `PASS` |
| `oracle_brute_subsets_1d` | `algorithmic` | `20260707` | 5000 | **0** | 3356.93 | `PASS` |
| `oracle_brute_temporal_ref` | `algorithmic` | `20261010` | 200 | **0** | 3971.86 | `PASS` |
| **Total Script Perfil/Oráculo (`profile_m2b_cpu.py`)** | — | — | **11200** | **0** | — | **`PASS`** |

Nota: adicionalmente aos `11.200` ensaios de `oracle_results_m2b_dev8.json`, a suíte pytest executa oráculos dedicados em `test_b1` (`2.000` ensaios), `test_b5_exp_c9` (`2.000` + `500` + `200` + `250` Hypothesis) e `test_dev8_b04` (`500` ensaios independentes permutados) com `0` divergências.

## 4. Separação Rigorosa entre Prova Matemática e Evidência Experimental

- Os oráculos por força bruta (`2^n` / `2^m` / `2^|J|`) e testes de propriedades fornecem **corroboração empírica extensiva** em instâncias pequenas e casos de fronteira (`OPEN/CLOSED`, pontos `[c,c]`, `+/-inf`, empates lexicográficos).
- A corretude em cardinalidades arbitrárias e os limites assintóticos (`O(n log n)` / `O(m log m)` em número de operações aritméticas, multiplicado pelo custo por bit dos racionais exatos `fractions.Fraction`) derivam da especificação matemática formal (REV7.1 §4.2.2 e `THOTH_M2B_MATHEMATICAL_FOUNDATIONS_v0.1.1.md`), não de interpolação em benchmarks finitos.
