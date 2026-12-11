# THOTH.ai — Relatório Experimental e de Profiling em CPU Pura de M2-B (`0.7.0.dev7`)

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`)  
**Marco:** **M2-B** — Motor Cognitivo Próprio (`EXP-C1a`–`EXP-C9` e `INF-T01`–`INF-T10`)  
**Versão técnica:** **`0.7.0.dev7`** | **Versão contratual:** **`0.7.0-draft`** *(preservada sem congelamento automático)*  
**Regime de execução:** **100% CPU local pura (ZERO PyTorch no núcleo cognitivo, ZERO GPU, ZERO créditos Colab Pro, ZERO corpus real, ZERO pesos externos)**  
**Artefatos brutos de suporte:** `oracle_results_m2b.json`, `cpu_profiling_metrics_m2b.json`, `regression_logs/`  
**Data:** 08/12/2026

> **Separação Estrita `M2-B` vs. `M5`:** Todas as medições abaixo referem-se exclusivamente ao motor simbólico puro de `M2-B` em CPU. Nenhuma métrica ou alegação de economia de tokens, latência integrada ou ganho neural-cognitivo é declarada neste marco; a avaliação híbrida (`THOTH NEURAL + thoth.adapter + THOTH COGNITIVE`) pertence exclusivamente ao marco futuro **`M5`**.

---

## 1. Cobertura Integral dos 25 Protocolos (`EXP-C1a`–`EXP-C9` e `INF-T01`–`INF-T10`)

### 1.1 Protocolos Cognitivos `EXP-C1a` a `EXP-C9` (`15/15` Aprovados)

| Protocolo | Controle / Baseline Comparado | Principais Resultados Empíricos Observados | Status |
| :--- | :--- | :--- | :--- |
| **`EXP-C1a`** | `B1a` (rejeição clássica), `B2` (LWW) | Preservação simultânea `100%` de `(+p, -p)` com `raw_fde == B` e `Conflict(DIRECT_POLARITY)` `cf1:`; `B1a` descartou a 2a afirmação e `B2` quebrou invariância à permutação (`F` vs `T`). `propkey-v1` com `100%` paridade com `M1.2` (`"Rio"` != `"rio"`, resistência a delimitador, `400` em `MISSING_CANONICAL_TEXT`, `UNEXPECTED_CANONICAL_TEXT` e colisão de `qualifiers`). | **APROVADO** |
| **`EXP-C1b`** | `CTRL-REV6`, oráculos 1D (`W+`/`W-`) | Partição exata `4/4/5/6` (união `9`), `144/144` classes da Tabela §4.4, validador estrutural `500`, `stance x polarity` completo (`400` em `CONTESTS+NEGATE` para `EXCLUSIVE_ENUM`/`NUMERIC_INTERVAL`), `[15,15] -> CONSISTENT_FEASIBLE_REGION`, esgotamentos normativos, rejeição `400` de racionais não-canônicos. `CTRL-REV6` reproduziu colapsos `B -> N` e `F -> N`, contrastando com `0` colapsos no THOTH.ai. | **APROVADO** |
| **`EXP-C1c`** | `oracle_brute_temporal_ref` | Todos os 6 cenários temporais validados (rejeição `400` de `[t,t]` e *naive*, segmentação de decisão, variação de quarentena sob `N`, troca de fonte mantendo `SUSTAINED` com `PROVENANCE_SEGMENTED`, transição `REV7.1-N2` `u1 -> u2` em 2 fatias, e coalescência em 1 fatia sob conflito constante com fronteira inerte). `100%` validado pelo JSON Schema Draft 2020-12. | **APROVADO** |
| **`EXP-C2`** | `B1b` (*Ex Falso Quodlibet*) | Conflito `B` restrito a `[18:30, 19:00)` bloqueou `r` apenas nessa fatia e produziu **`0%` (`0/10`)** de derivações arbitrárias em `q_1..q_10`, contrastando com **`100%` (`10/10`)** de explosão em `B1b`. | **APROVADO** |
| **`EXP-C3`** | `B3` (FDE sem justificativas), `PREM-01`–`08` | **`30/30`** cadeias dedutivas positivas (profundidades `1..5`, 4 domínios, cadeias lineares, árvores `AND`, diamantes e premissas `AFFIRM`/`NEGATE`) derivadas com proveniência completa até `Source` raiz (`B3`: `0/30`). **`8/8`** controles `PREM-01`–`PREM-08` aprovados (incluindo falha obrigatória de `PREM-03`: `NEGATE` sobre `FDE N`). | **APROVADO** |
| **`EXP-C4a`** | Controles negativos pré-mutação | Política específica por operação validada ponta a ponta com `MemoryWritePolicyEngine` (`M1.2`): `APPEND_UNDERCUT` e `APPEND_CONFLICT` aceitos sem exigir `SUSTAINED`; `7/7` controles negativos sob consulta paralela `SUSTAINED` (quarentena, `TIER_0`, `PROCEDURAL`, `claim_id != null`, `RETRACTED_BY_SOURCE`, undercut aninhado, escopo disjunto) negados com **`0` mutações** em `event_log`, `idempotency_ledger` e `used_attestation_nonces`. | **APROVADO** |
| **`EXP-C4b`** | `B3`, ataques `TIER_0`/escopo | Undercuts parciais e múltiplos, segregação de `undercutter_records[]`, reativação somente após retratação de todos os undercutters ativos, ataque `TIER_0` registrado como `QUARANTINED_INELEGIBLE` sem derrotar alvo, `NOT_IN_SCOPE` por domínio divergente, `OR` lógico e colapso de premissa `NEGATE` sob undercut (`F -> N`). | **APROVADO** |
| **`EXP-C5`** | Controle pré/pós JCS SHA-256 | **`50/50`** proposições ortogonais mantiveram JCS SHA-256 `100%` bit a bit idêntico após revogação global de `Source.status = REVOKED` no subgrafo dependente e colisão `EXCLUSIVE_ENUM`, enquanto dependentes propagaram a mutação `100%`. | **APROVADO** |
| **`EXP-C6a`** | `B1a`, `B2`, controle quarentena | **`15/15`** cenários de conflito nos 4 domínios (incluindo Sybil `10x1` sob mesmo `independence_group_id`) resultaram em `ABSTAINED_UNRESOLVED_CONFLICT` com `open_conflict_ids` `cf1:`; conflito com proposta concorrente em quarentena preservou `ABSTAINED_UNRESOLVED_CONFLICT` (nunca ocultado por `QUARANTINED_PROPOSAL`). | **APROVADO** |
| **`EXP-C6b`** | Controle Precedência 1 | **`10/10`** cenários `N + NONE` retornaram `ABSTAINED_INSUFFICIENT_EVIDENCE`; **`5/5`** controles limpos `N + UNVERIFIED_PROPOSAL` retornaram `QUARANTINED_PROPOSAL`. | **APROVADO** |
| **`EXP-C6c`** | Schema `IdentifiabilityDecision` | Modelo 1a (`evaluated=17`, `observed=2/2`, `total_*=null`, testemunhas `(1,9)`/`(2,8)`), Modelo 1b (`SUSTAINED`, `total=9/1`), Modelo 1c (`CONFLICT`, `total=0/0`), Modelo 2 truncado (`IDENTIFIABILITY_UNPROVEN`, `total_*=null`), Modelo 3 infinito (`400 UNBOUNDED_HYPOTHESIS_DOMAIN_UNSUPPORTED_IN_V01`) e `max_hypotheses <= 0` (`400`), todos validados via `ThothSchemaRegistry`. | **APROVADO** |
| **`EXP-C7`** | Fixture cíclica corrompida | `C7a` (`A => B => A`) bloqueado fail-closed (`422 BLOCKED_CYCLE`); `C7b` colapsou cadeia `A -> B -> C` para `N` após revogação da folha; `C7c` registrado formalmente como adiado para `v0.2` (`D-015`). | **APROVADO** |
| **`EXP-C8a`** | Escritor WAL concorrente + DML RO | Snapshot transacional RO (`BEGIN DEFERRED` + `PRAGMA query_only = ON`) isolado atomicamente no `head=3` durante commit concorrente `head=4`, rejeitou `DELETE` com `OperationalError` e sincronizou imediatamente após rollback Ed25519 `4 -> 3` (`8 -> 4` em B4). | **APROVADO** |
| **`EXP-C8b`** | Banco de origem SQLite | Backup online real `Connection.backup()` + `PRAGMA wal_checkpoint(TRUNCATE)` -> `PRAGMA integrity_check == ok` e paridade `100%` de JCS SHA-256 em `QueryDecision`. | **APROVADO** |
| **`EXP-C9`** | 4 oráculos + `Hypothesis` + sem-memo | `8.700` ensaios em oráculos de força bruta + `250` exemplos `Hypothesis` com shrinking + `200` comparações `use_memoization=True/False`: **`0` divergências**, **`0` violações de invariantes** e paridade `100%` JCS SHA-256. | **APROVADO** |

### 1.2 Protocolos do Adendo Formal `INF-T01` a `INF-T10` (`10/10` Aprovados)

| Protocolo | Verificação Executada | Resultado |
| :--- | :--- | :--- |
| **`INF-T01`** | Ciclo reflexivo `p_cor(red => blue)` rejeitado `422` na escrita (`0` mutação de ledger) e `422 BLOCKED_CYCLE` defensivo na consulta; controle DAG válido `q -> p_cor` aceito consolidando conflito. | **APROVADO** |
| **`INF-T02`** | Auto-dependência `p -> p` rejeitada `422 REFLEXIVE_SLOT_DEPENDENCY_FORBIDDEN` na escrita e `422 BLOCKED_CYCLE` na consulta em `BOOLEAN`, `FREE_TEXT` e `NUMERIC_INTERVAL`. | **APROVADO** |
| **`INF-T03`** | Cadeia acíclica `p1 -> p2 -> p3 -> p4` aceita (avalia `N` sem folha); arestas de fechamento `k=2` (`p2 -> p1`) e `k=4` (`p4 -> p1`) rejeitadas `422 CYCLIC_SLOT_DEPENDENCY_FORBIDDEN` (`0` mutação). | **APROVADO** |
| **`INF-T04`** | Derrota mútua: `j1: p => NEGATE(q)` aceita, `j2: q => NEGATE(p)` rejeitada `422`; `oracle_brute_fixed_point_dag` provou exatamente `1` ponto fixo único (`{j1}`), `p == SUSTAINED`, `q == ABSTAINED_UNRESOLVED_CONFLICT`. | **APROVADO** |
| **`INF-T05`** | Conflito derivado em `q -> p -> r` bloqueou premissas `AFFIRM` e `NEGATE`; controle limpo sem conflito (`CONTESTED`) derivou `r_neg == SUSTAINED` (contrastado com `B3` que não deriva). | **APROVADO** |
| **`INF-T06`** | Diamante convergente validou (a) `EXCLUSIVE_VALUE_MISMATCH`, (b) `EXCLUSIVE_DOMAIN_EXHAUSTED` derivado, (c) `INTERVAL_NEGATION_CONTRADICTION` derivado e (d) controle positivo concordante (`OR` sustenta `r`). | **APROVADO** |
| **`INF-T07`** | Guarda `Audit-1B` derivada bloqueou premissa `NEGATE([50,60])` apesar de `raw_fde == F` sob `CONFLICTING_AFFIRM_INTERVALS`; controle limpo `PREM-02` (sem conflito -> `CONTESTED`) derivou `r == SUSTAINED`. | **APROVADO** |
| **`INF-T08`** | `25` DAGs aleatórios multidomínio (`AFFIRM`/`NEGATE` + `UNDERCUTS`) x `5` ordens topológicas x `10` permutações: `100%` igualdade bit a bit em JCS SHA-256 e `100%` concordância com `oracle_brute_fixed_point_dag`. | **APROVADO** |
| **`INF-T09`** | Undercut parcial em `A` (`[18:30, 19:00)`) segmentou `C` em `3` fatias (`SUSTAINED / N / SUSTAINED`); retratação global colapsou `C` globalmente; subgrafo desconexo `D -> E` permaneceu `100%` invariante. | **APROVADO** |
| **`INF-T10`** | Boot de `ThothCognitiveEngine` rejeitou fail-closed bundles com `out_premises` (`400`), `in_premises == []` (`400`) e esquema cíclico (`422 CYCLIC_RULE_SCHEMA_FORBIDDEN`); controle acíclico válido inicializou normalmente. | **APROVADO** |

---

## 2. Resultados dos 4 Oráculos Independentes de Força Bruta (`oracle_results_m2b.json`)

Executado em CPU pura (`torch_imported = false`, Windows x86_64, Intel64 8 CPUs, Python `3.15.1`):

| Oráculo Independente (`tests/oracles/`) | Seed | Ensaios | Domínio / Escala | Pontos Fixos Não-Únicos | Divergências | Tempo (ms) | Status |
| :--- | ---: | ---: | :--- | ---: | ---: | ---: | :--- |
| `oracle_brute_subsets_1d` | `20260707` | `5.000` | `n in 0..7` (`2^n - 1`) | N/A | **`0`** | `4.735,97` | **PASS** |
| `oracle_brute_neg_cover_1d` | `20260708` | `3.000` | `m in 0..6` (`C(m, r)`) | N/A | **`0`** | `808,12` | **PASS** |
| `oracle_brute_fixed_point_dag` | `20260909` | `500` | `card(J) in 1..7` (multidomínio + `AFFIRM`/`NEGATE` + `UNDERCUTS`) | **`0`** | **`0`** | `33.142,27` | **PASS** |
| `oracle_brute_temporal_ref` | `20261010` | `200` | `1..10` intervalos/undercuts por DAG | N/A | **`0`** | `3.756,22` | **PASS** |
| **Total Acumulado** | — | **`8.700`** | **4 oráculos independentes** | **`0`** | **`0`** | **`42.442,58`** | **PASS** |

Adicionalmente, o teste `Hypothesis` (`test_exp_c9_hypothesis_1d_witness_cover_and_permutation_invariance`, `hypothesis 6.170.34`, `max_examples=250`) executou `250` instâncias com shrinking automático sobre `W+`, `W-` e invariância à reversão de ordem, com **`0` falhas**.

---

## 3. Profiling de Desempenho e Memória em CPU Pura (`cpu_profiling_metrics_m2b.json`, 8 Métricas §7)

Ambiente medido: `Windows-11-10.0.26300-SP0`, `Intel64 Family 6 Model 126 Stepping 5`, `8` CPUs lógicas, Python `3.15.1`, `torch_loaded = false`.  
*Nota técnica transparente sobre memória:* o pico de alocação do heap Python foi medido com exatidão via `tracemalloc` (`peak_tracemalloc_kib`); o contador auxiliar `rss_start_mib`/`rss_end_mib` via `ctypes` (`psapi.GetProcessMemoryInfo`) retornou `0.0` no Python `3.15.1` 64-bit por assinatura de ponteiro de retorno padrão de `GetCurrentProcess`, sendo registrado sem alteração no JSON bruto para integridade auditável.

### 3.1 Métricas 1 e 2 — Tempo de Inferência e Consumo de RAM (`tracemalloc`, `100` iterações)

| Carga Simbólica | Média (ms) | p50 (ms) | p95 (ms) | Máx (ms) | Pico RAM `tracemalloc` (KiB) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Slot único `BOOLEAN` | `2,1453` | `1,7811` | `3,5998` | `4,4457` | `32,17` |
| Cadeia positiva DAG (profundidade 5) | `10,7714` | `9,6106` | `18,2624` | `23,7167` | `38,44` |
| Consulta temporal (`20` fatias / `10` undercutters) | `144,2595` | `140,5175` | `188,1941` | `216,5545` | `507,33` |
| Identificabilidade finita (`81` hipóteses) | `3,5883` | `3,3904` | `4,1957` | `5,3089` | `5,16` |

### 3.2 Métricas 3 e 4 — Escalabilidade por Número de Intervalos `n, m` (`B = 16` bits)

| `n = m` | `W+` Tempo (ms) | `W+` Comp. Racionais | `W+` `ops / (n log2 n)` | `W+` Pico RAM (KiB) | `W-` Tempo (ms) | `W-` Comp. Racionais | `W-` Passos Gulosos | `W-` `ops / (m log2 m)` | `W-` Pico RAM (KiB) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `10` | `0,137` | `20` | `0,602` | `0,40` | `0,154` | `57` | `5` | `1,866` | `0,58` |
| `100` | `1,027` | `200` | `0,301` | `1,12` | `2,214` | `693` | `49` | `1,117` | `9,40` |
| `1.000` | `4,018` | `2.000` | `0,201` | `8,87` | `18,205` | `8.490` | `499` | `0,902` | `133,11` |
| `5.000` | `24,693` | `10.000` | `0,163` | `41,12` | `97,357` | `50.603` | `2.543` | `0,865` | `633,95` |
| `10.000` | `47,656` | `20.000` | `0,151` | `83,40` | `185,674` | `107.581` | `5.172` | `0,849` | `1.230,29` |

Observa-se comportamento empírico estritamente compatível com `O(n log n)` / `O(m log m)` operações (razão `ops / (m log2 m)` convergindo de `1,866` para `0,849`, com consumo de pico inferior a `1,25 MiB` mesmo para `10.000` intervalos exatos).

### 3.3 Métrica 5 — Escalabilidade por Comprimento em Bits `B` de `Fraction` (`n = m = 500`)

| `B` Alvo (bits) | `max_rational_bit_length` Observado | `W+` Tempo (ms) | `W+` Comp. Racionais | `W-` Tempo (ms) | `W-` Comp. Racionais |
| ---: | ---: | ---: | ---: | ---: | ---: |
| `16` | `20` | `3,249` | `1.000` | `7,633` | `4.042` |
| `64` | `68` | `3,351` | `1.000` | `4,906` | `4.021` |
| `256` | `260` | `1,923` | `1.000` | `4,570` | `4.361` |
| `1.024` | `1.028` | `2,081` | `1.000` | `7,090` | `3.911` |

A contagem de comparações racionais permanece constante em `n, m` (`1.000` em `W+`, ~`4.000` em `W-`) independentemente de `B`, mantendo tempo de parede na casa de milissegundos mesmo com denominadores racionais exatos de `1.028` bits.

### 3.4 Métrica 6 — Custo de Recuperação SQLite vs. Avaliação em Memória e Subgrafo Ancestral Seletivo

| Proposições na Base SQLite | Tamanho SQLite (KiB) | Carga Snapshot RO Média (ms) | Carga Snapshot RO p95 (ms) | Avaliação em Memória Média (ms) | Avaliação em Memória p95 (ms) | Slots Ancestrais Visitados / Consulta |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `25` | `204,0` | `8,409` | `10,584` | `1,2477` | `2,1971` | **`3`** |
| `100` | `508,0` | `18,043` | `20,518` | `1,2218` | `2,0121` | **`3`** |
| `250` | `1.128,0` | `50,057` | `62,095` | `1,2466` | `2,5595` | **`3`** |

**Achado empírico relevante:** a avaliação em memória visita estritamente o subgrafo ancestral `G_slot` (`3` slots constantes, `~1,22–1,25 ms`) independentemente do crescimento `10x` de proposições não relacionadas na base, enquanto o custo linear dominante (`8,41 ms -> 50,06 ms`) reside na carga integral do snapshot transacional SQLite — evidência quantitativa útil para otimização futura opcional (leitura indexada seletiva de subgrafo em SQLite sem quebra de atomicidade, fora do escopo mínimo de `v0.7.0.dev7`).

### 3.5 Métrica 7 — Comparação com vs. sem Memoização Intra-Consulta em DAG Diamante (`40` claims numéricos no nó raiz compartilhado)

| Fanout Compartilhado | Paridade JCS SHA-256 Bit-a-Bit | Com Memo Média (ms) | Sem Memo Média (ms) | Razão (`Sem / Com`) | `memo_hits` / Consulta | `memo_misses` (Com vs. Sem) |
| ---: | :---: | ---: | ---: | ---: | ---: | :--- |
| `4` | **`TRUE`** | `6,4360` | `15,0395` | **`2,337x`** | `3` | `6` vs. `9` |
| `12` | **`TRUE`** | `8,3055` | `40,1222` | **`4,831x`** | `11` | `14` vs. `25` |
| `24` | **`TRUE`** | `18,2984` | `111,1252` | **`6,073x`** | `23` | `26` vs. `49` |

A memoização intra-consulta (`use_memoization=True`) reduziu a latência em até **`6,073x`** no cenário de fanout `24` mantendo **`100%` de identidade bit a bit em JCS SHA-256** em todos os cenários.
