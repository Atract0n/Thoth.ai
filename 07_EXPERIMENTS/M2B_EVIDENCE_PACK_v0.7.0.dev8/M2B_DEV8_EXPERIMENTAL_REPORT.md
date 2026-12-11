# THOTH.ai — Relatório Experimental em CPU Pura (`M2-B` `0.7.0.dev8`)

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`)  
**Escopo:** Avaliação simbólica pura em CPU local (`torch_loaded=False`, `0` GPU, `0` créditos Colab Pro). Estritamente separada da futura avaliação neural-cognitiva integrada `M5`.

---

## 1. Ambiente e Medição Honesta de Memória (`C-04`)

| Parâmetro | Valor Medido |
| :--- | :--- |
| Plataforma / CPU | `Windows-11-10.0.26300-SP0` / `Intel64 Family 6 Model 126 Stepping 5, GenuineIntel` (8 cores) |
| Python / PyTorch | `3.15.1` / `torch_loaded = False` |
| Método RSS do Processo (`C-04`) | `win32.psapi.GetProcessMemoryInfo` (`unavailable_reason = None`) |
| Process RSS Início / Fim / Delta | `59.914 MiB` / `71.578 MiB` / `+11.664 MiB` |
| Process Peak RSS (`PeakWorkingSetSize`) | `71.867 MiB` |

Nota (`C-04`): RSS do processo, variação de RSS, pico de RSS do SO e pico de alocações Python via `tracemalloc` são reportados em campos estritamente separados.

---

## 2. Novas Métricas do Algoritmo `W+` (`DEV7-B04`): Caminho Rápido vs Caminho Completo por Heaps

### 2.1 Escalabilidade por Cardinalidade (`n in {10, 100, 1.000, 5.000, 10.000}`, `B=16`)

#### Bateria `WPLUS-FAST`

| `n` | `s_l` / `s_r` | Unitary? | Coords Distintas | Comparações Racionais | Operações Heap | Avaliações Célula | `ops / (n log2 n)` | Resultado `E+` | Tempo (ms) | Pico `tracemalloc` (KiB) | `B_obs` (bits) |
| ---: | :--- | :---: | ---: | ---: | ---: | ---: | ---: | :---: | ---: | ---: | ---: |
| 10 | `5` / `2` | `True` | 0 | 20 | **0** | **0** | 0.6021 | `True` | 0.1217 | 0.43 | 21 |
| 100 | `50` / `25` | `True` | 0 | 200 | **0** | **0** | 0.301 | `True` | 0.7249 | 1.24 | 21 |
| 1000 | `500` / `250` | `True` | 0 | 2000 | **0** | **0** | 0.2007 | `True` | 10.0513 | 8.59 | 21 |
| 5000 | `2500` / `1250` | `True` | 0 | 10000 | **0** | **0** | 0.1628 | `True` | 38.4879 | 42.27 | 21 |
| 10000 | `5000` / `2500` | `True` | 0 | 20000 | **0** | **0** | 0.1505 | `True` | 65.5465 | 81.18 | 22 |

#### Bateria `WPLUS-PAIR`

| `n` | `s_l` / `s_r` | Unitary? | Coords Distintas | Comparações Racionais | Operações Heap | Avaliações Célula | `ops / (n log2 n)` | Resultado `E+` | Tempo (ms) | Pico `tracemalloc` (KiB) | `B_obs` (bits) |
| ---: | :--- | :---: | ---: | ---: | ---: | ---: | ---: | :---: | ---: | ---: | ---: |
| 10 | `5` / `5` | `False` | 20 | 85 | **12** | **41** | 4.1542 | `True` | 0.9547 | 9.91 | 32 |
| 100 | `50` / `50` | `False` | 200 | 1489 | **125** | **401** | 3.0329 | `True` | 10.9384 | 87.24 | 32 |
| 1000 | `500` / `500` | `False` | 2000 | 21298 | **1095** | **4001** | 2.6485 | `True` | 139.4368 | 887.81 | 32 |
| 5000 | `2500` / `2500` | `False` | 10000 | 130078 | **5713** | **20001** | 2.5357 | `True` | 900.5248 | 4408.97 | 32 |
| 10000 | `5000` / `5000` | `False` | 20000 | 280156 | **11647** | **40001** | 2.4971 | `True` | 2346.9763 | 8162.83 | 33 |

#### Bateria `WPLUS-NONE`

| `n` | `s_l` / `s_r` | Unitary? | Coords Distintas | Comparações Racionais | Operações Heap | Avaliações Célula | `ops / (n log2 n)` | Resultado `E+` | Tempo (ms) | Pico `tracemalloc` (KiB) | `B_obs` (bits) |
| ---: | :--- | :---: | ---: | ---: | ---: | ---: | ---: | :---: | ---: | ---: | ---: |
| 10 | `5` / `5` | `False` | 20 | 84 | **10** | **41** | 4.0639 | `False` | 1.4863 | 8.67 | 32 |
| 100 | `50` / `50` | `False` | 200 | 1480 | **100** | **401** | 2.9817 | `False` | 11.6401 | 55.54 | 32 |
| 1000 | `500` / `500` | `False` | 2000 | 21315 | **1000** | **4001** | 2.6406 | `False` | 152.708 | 587.47 | 32 |
| 5000 | `2500` / `2500` | `False` | 10000 | 130097 | **5000** | **20001** | 2.5244 | `False` | 830.192 | 2719.76 | 32 |
| 10000 | `5000` / `5000` | `False` | 20000 | 280145 | **10000** | **40001** | 2.4846 | `False` | 1930.5397 | 7616.74 | 33 |

#### Bateria `WPLUS-BOUNDARY`

| `n` | `s_l` / `s_r` | Unitary? | Coords Distintas | Comparações Racionais | Operações Heap | Avaliações Célula | `ops / (n log2 n)` | Resultado `E+` | Tempo (ms) | Pico `tracemalloc` (KiB) | `B_obs` (bits) |
| ---: | :--- | :---: | ---: | ---: | ---: | ---: | ---: | :---: | ---: | ---: | ---: |
| 10 | `5` / `5` | `False` | 13 | 55 | **10** | **27** | 2.7695 | `True` | 0.9233 | 7.04 | 32 |
| 100 | `50` / `50` | `False` | 145 | 1055 | **100** | **291** | 2.1764 | `True` | 9.9982 | 43.08 | 32 |
| 1000 | `500` / `500` | `False` | 1483 | 15739 | **1000** | **2967** | 1.9774 | `True` | 115.3204 | 491.03 | 32 |
| 5000 | `2500` / `2500` | `False` | 7425 | 95778 | **5000** | **14851** | 1.882 | `True` | 579.6932 | 3515.33 | 32 |
| 10000 | `5000` / `5000` | `False` | 14855 | 206489 | **10000** | **29711** | 1.8528 | `True` | 1136.6153 | 4113.85 | 33 |

### 2.2 Casos Canônicos `WPLUS-BOUNDARY` + Exemplo Elementar Missão 05.1 §6

| Caso | `n` | Testemunha `W+` | Heap Ops | Avaliações Célula | Coords | Comparações | Oráculo & 5x Permutação |
| :--- | ---: | :--- | ---: | ---: | ---: | ---: | :---: |
| `MISSION_05_1_ELEMENTARY_PAIR` | 2 | `['A', 'B']` | 2 | 9 | 4 | 11 | `PASS` (True) |
| `DEGENERATE_CLOSED_POINT_TOUCH` | 2 | `['c_hi', 'c_lo']` | 2 | 7 | 3 | 8 | `PASS` (True) |
| `OPEN_CLOSED_MISS_AT_BOUNDARY` | 2 | `[]` | 2 | 7 | 3 | 8 | `PASS` (True) |
| `UNBOUNDED_INF_CLOSED_POINT_WITNESS` | 2 | `['u_left', 'u_right']` | 2 | 3 | 1 | 4 | `PASS` (True) |
| `LEXICOGRAPHICAL_GLOBAL_TIE_BREAKER` | 4 | `['a_l', 'b_r']` | 5 | 13 | 6 | 20 | `PASS` (True) |
| `DEGENERATE_QUERY_K_POINT_WITNESS` | 2 | `['p_l', 'p_r']` | 2 | 7 | 3 | 10 | `PASS` (True) |

### 2.3 Escalabilidade por Comprimento Racional em Bits (`B in {16, 64, 256, 1.024}`, `n=500`)

| Bateria | `B` Alvo (bits) | `B_obs` Efetivo (bits) | Comparações Racionais | Operações Heap | Avaliações Célula | Tempo (ms) | Pico `tracemalloc` (KiB) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `WPLUS-FAST` | 16 | **21** | 1000 | 0 | 0 | 3.6434 | 4.43 |
| `WPLUS-FAST` | 64 | **69** | 1000 | 0 | 0 | 4.9408 | 4.46 |
| `WPLUS-FAST` | 256 | **261** | 1000 | 0 | 0 | 4.1862 | 4.55 |
| `WPLUS-FAST` | 1024 | **1029** | 1000 | 0 | 0 | 9.1434 | 4.96 |
| `WPLUS-PAIR` | 16 | **32** | 9655 | 639 | 2001 | 64.1529 | 263.66 |
| `WPLUS-PAIR` | 64 | **80** | 9685 | 602 | 2001 | 62.8609 | 263.96 |
| `WPLUS-PAIR` | 256 | **272** | 9649 | 620 | 2001 | 73.4725 | 263.99 |
| `WPLUS-PAIR` | 1024 | **1040** | 9633 | 527 | 2001 | 147.3377 | 264.29 |
| `WPLUS-NONE` | 16 | **32** | 9650 | 500 | 2001 | 83.9896 | 263.7 |
| `WPLUS-NONE` | 64 | **80** | 9654 | 500 | 2001 | 71.5026 | 263.8 |
| `WPLUS-NONE` | 256 | **272** | 9659 | 500 | 2001 | 78.5879 | 263.95 |
| `WPLUS-NONE` | 1024 | **1040** | 9675 | 500 | 2001 | 157.6187 | 266.48 |
| `WPLUS-BOUNDARY` | 16 | **32** | 7120 | 500 | 1483 | 41.0986 | 205.09 |
| `WPLUS-BOUNDARY` | 64 | **80** | 7122 | 500 | 1483 | 49.0414 | 217.39 |
| `WPLUS-BOUNDARY` | 256 | **272** | 7096 | 500 | 1483 | 53.5456 | 217.52 |
| `WPLUS-BOUNDARY` | 1024 | **1040** | 7130 | 500 | 1483 | 112.5456 | 218.01 |

---

## 3. Demais Métricas CPU (`W-` Greedy Cover, Latência, SQLite Seletivo e Memoização)

### 3.1 Latência de Inferência e Pico `tracemalloc` (`100` iterações por workload)

| Workload | Média (ms) | p50 (ms) | p95 (ms) | Máx (ms) | Pico `tracemalloc` (KiB) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `depth5_chain_dag` | 9.3707 | 9.1016 | 12.3222 | 16.1159 | 44.64 |
| `finite_identifiability_81_hyps` | 5.9728 | 5.33 | 10.2605 | 13.7082 | 5.16 |
| `single_boolean_slot` | 2.3157 | 2.1819 | 3.773 | 5.2417 | 34.0 |
| `temporal_20_slices_undercuts` | 132.7462 | 128.3304 | 157.5843 | 259.0281 | 502.17 |

### 3.2 Recuperação SQLite vs Avaliação Seletiva em Memória (`C-05` qualificado)

> Measures ancestor-subgraph selectivity on a fixed 3-node causal chain embedded inside KBs of 25, 100, and 250 propositions (unrelated background slots excluded by backward BFS). Visiting 3 fixed ancestor slots demonstrates selective pruning on this topology and does NOT prove global O(1) complexity for arbitrary DAGs (whose worst-case ancestor traversal is O(|V| + |E|)).

| Proposições na KB | Slots Ancestrais Visitados / Consulta | SQLite (KiB) | Carga Snapshot Média (ms) | Avaliação em Memória Média (ms) |
| ---: | ---: | ---: | ---: | ---: |
| 25 | 3 | 204.0 | 7.592 | 1.0702 |
| 100 | 3 | 508.0 | 22.428 | 1.2104 |
| 250 | 3 | 1128.0 | 34.107 | 0.8621 |

### 3.3 Memoização Intra-Consulta ON vs OFF (Paridade Bit a Bit JCS SHA-256)

| Fanout em Diamante | Paridade SHA-256 | Sem Memo Média (ms) | Com Memo Média (ms) | Speedup (`OFF/ON`) | Cache Hits / Misses |
| ---: | :---: | ---: | ---: | ---: | :--- |
| 4 | `True` | 12.335 | 5.2931 | **2.33x** | 3 hits / 6 misses |
| 12 | `True` | 34.2318 | 7.4173 | **4.615x** | 11 hits / 14 misses |
| 24 | `True` | 67.1541 | 11.332 | **5.926x** | 23 hits / 26 misses |
