# THOTH.ai — Benchmark de Snapshot `0.7.0.dev9`, Concordância de Oráculos e Referências Preservadas `0.7.0.dev8`

**Versão avaliada:** `0.7.0.dev9` (`CONTRACT_VERSION = 0.7.0-draft`)  
**Escopo:** Reexecução focalizada das medições afetadas por `DEV8-B03-R` (construção de `CognitiveGraphSnapshot` e carregamento transacional SQLite `mode=ro`) + concordância integral com os oráculos de força bruta (`11.200` ensaios, `0` divergências). Os benchmarks de `W+`/`W-` e profiling geral não afetados permanecem referenciados em sua versão de origem (`0.7.0.dev8`).

## 1. Benchmark de Construção em Memória (`CognitiveGraphSnapshot.build` com validação canônica exata `DEV8-B03-R`)

| Proposições (`KB`) | Claims | Evidências | Latência Média `build()` (ms) | Pico `tracemalloc` (KiB) |
| ---: | ---: | ---: | ---: | ---: |
| `25` | `25` | `25` | `4.3035` | `30.25` |
| `100` | `100` | `100` | `11.6695` | `116.55` |
| `250` | `250` | `250` | `33.8608` | `237.35` |

## 2. Benchmark de Carregamento Transacional SQLite (`load_snapshot_from_readonly_connection`, `mode=ro` + `BEGIN DEFERRED`)

| Proposições (`KB`) | Claims | Evidências | Latência Média SQLite Load (ms) | Pico `tracemalloc` (KiB) |
| ---: | ---: | ---: | ---: | ---: |
| `25` | `25` | `25` | `26.6824` | `172.43` |
| `100` | `100` | `100` | `150.3814` | `596.85` |
| `250` | `250` | `250` | `190.8737` | `1392.2` |

## 3. Concordância com Oráculos de Força Bruta em `0.7.0.dev9` (`oracle_results_m2b_dev9.json`)

- **Total de divergências:** **`0`**
- **Detalhamento por família de oráculo:** `json` integral preservado em `oracle_results_m2b_dev9.json`.

## 4. Evidências `0.7.0.dev8` Preservadas sem Alteração (Origem Explicitamente Declarada)

Como `witness_fde_1d.py`, `rational_intervals.py`, `02_NEURAL_MODEL/`, `04_MEMORY/`, `06_TRAINING/` e `09_INTEGRATION_RUNTIME/` permaneceram **100% inalterados byte a byte** entre `0.7.0.dev8` e `0.7.0.dev9`, as evidências abaixo mantêm plena validade com sua origem `0.7.0.dev8` declarada:

| Artefato `0.7.0.dev8` Preservado | Origem | Bytes | SHA-256 |
| :--- | :--- | ---: | :--- |
| `thoth_ai_m2b_v0.7.0.dev8.zip` | `0.7.0.dev8` | `351154` | `B8E81E01CD44D62C60D41FB78218C5F5EB2BCDDFF69A3FE69019B30460733BBB` |
| `thoth_ai_m1-0.7.0.dev8-py3-none-any.whl` | `0.7.0.dev8` | `170204` | `2314D9902F11FD5C8F476D4E1A61F4585B55017541AD00F4E4798223FBBD9FD6` |
| `wplus_full_path_benchmark_dev8.json` | `0.7.0.dev8` | `27026` | `4C0F262BCB6C39DF210155A7B5DCA33343B06817D87A9114B9AADFE13BE511D1` |
| `cpu_profiling_metrics_m2b_dev8.json` | `0.7.0.dev8` | `28124` | `74998B8D5043DA24A243B03C63C9CA84EACF6C3479110DAE273A7B9F404D7AE3` |
| `oracle_results_m2b_dev8.json` | `0.7.0.dev8` | `2856` | `8689D5BF2E86851101980956AA3BEC34E66A15920A5E6796D9C941E1F86BDFDD` |
| `THIRD_PARTY_LICENSES_M2B_DEV8.md` | `0.7.0.dev8` | `9423` | `FA79D7E3B24EC8136BEFAB6F5BEFED70EBCF0929484EE2236226C578CDCEAF1B` |
| `requirements-m2b-dev8-cpu-windows-py315.lock` | `0.7.0.dev8` | `751` | `676FDE513F98CDBF8A00FDED613AAB9D5AECD7FF244996DABD37C6C3B20EC986` |
| `requirements-m2b-dev8-cpu-linux-py312.lock` | `0.7.0.dev8` | `738` | `CA845129C50A20DD3801766CBB81C2F7BD4CAEFC1BADA042D5B6D58E89181045` |
| `requirements-m2b-dev8-full-cpu-linux-ubuntu24-py312.lock` | `0.7.0.dev8` | `797` | `B1DB559B8AC4226C6A93906C7A1D2B7B52160703FAAD909A337AF7E67FB25EDA` |
| `M2B_DEV8_SHA256_MANIFEST.md` | `0.7.0.dev8` | `25959` | `7D5106B88D0A47CC3B29171A63D089CCC5D3CD4356AC2D997CE09DB6060C630D` |
| `M2B_DEV8_ERRATA_AND_CLARIFICATIONS.md` | `0.7.0.dev8` | `8452` | `9E527D88FD3A0B93304503C45127BD20EA088A3F95A08C83FEC74E3A811FE92F` |
