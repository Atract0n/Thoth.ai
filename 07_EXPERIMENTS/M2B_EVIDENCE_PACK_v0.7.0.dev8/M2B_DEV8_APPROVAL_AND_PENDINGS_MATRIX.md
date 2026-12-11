# THOTH.ai — Matriz de Aprovação, Portão `G-M2B-DEV8` e Pendências (`0.7.0.dev8`)

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`, `D-020`)  
**Estado atual:** **DEV8 — CANDIDATO CORRETIVO LOCAL SUBMETIDO À REAUDITORIA INDEPENDENTE DO CHATGPT — M2-B AINDA NÃO ENCERRADO.**

---

## 1. Critérios do Portão `G-M2B-DEV8` (Missão 05.1 §10)

| Critério | Estado Local | Evidência Verificada |
| :--- | :---: | :--- |
| `DEV7-B01` (`APPEND_CONFLICT` strict binding) | **PASS** | `AUTH-01..AUTH-10` aprovados antes/depois + E2E real `MemoryWritePolicyEngine` |
| `DEV7-B02` (Validador estrutural completo) | **PASS** | `STR-01..STR-10` + matriz finita `1.728` tuplas + conflitos positivos `F/T/N` |
| `DEV7-B03` (Imutabilidade profunda, integridade e tx) | **PASS** | `SNAP-01..SNAP-12` aprovados (autocommit rejeitado, tx externa preservada) |
| `DEV7-B04` (Caminho completo `W+` por heaps e `B`) | **PASS** | `WPLUS-FAST/PAIR/NONE/BOUNDARY`, `n=10..10.000`, `B=16..1.024`, heaps/células reais `> 0` |
| `C-01` (`len(open_conflict_ids) in {0,1,2,5}`) | **PASS** | `144 x 4 = 576` classes verificadas sem exceções |
| `C-02` (`INF-T08` ordens distintas + DAG completo) | **PASS** | `3/3` ordens reais distintas em `INF-T08` + `6/6` em `test_dev8_c02` vs oráculo |
| `C-03` (Inventário e oráculo independente) | **PASS** | `independent_interval_ref.py` sem imports `thoth_*`; `2.500 + 500` ensaios, `0` divergências |
| `C-04` (Medição honesta de RSS `ctypes` Win/Linux) | **PASS** | `59.914 -> 71.578 MiB` (`Peak 71.867 MiB`), nunca `0.0` |
| `C-05` (Rastreabilidade DEV7 & qualificação) | **PASS** | Wheel DEV7 `145 passed, 1 skipped, 50 warnings`, 17 arquivos Drive, `O(1)` qualificado |
| `C-06` (`0` novas deps runtime; `hypothesis` só dev) | **PASS** | `METADATA` do wheel validado com `5` deps `M1.2` e `rfc8785==0.1.4` real |
| Regressões `4` ambientes CPU + `0` divergências oráculo | **PASS** | Win `156/156`, Linux Alpine `156/156`, Ubuntu `[neural]` `204/204`, Wheel `154 passed / 2 skips esperados`; `11.200` ensaios oráculo `0` div. |
| Baselines protegidos, zero GPU, zero alteração contratual, zero sync Drive | **PASS** | `49/49` M1.2, `60/60` DEV6, `17/17` DEV7, `0` `.py` raiz, `0.7.0-draft` preservado |

## 2. Pendências Formais e Restrições Mantidas

1. **Reauditoria independente pelo ChatGPT:** aprovação definitiva de `M2-B` e autorização de eventual sincronização de `DEV8` para o Google Drive permanecem pendentes de parecer independente.
2. **`EXP-C7c` (resiliência a crash com WAL):** mantido explicitamente adiado por contrato/escopo conforme Matriz de Experimentos v0.1.1.
3. **Ganhos integrados neurais-cognitivos (`M5` `thoth_adapter`), corpus real (`M3`), `M4`, `M6`, `REV8` e congelamento `0.7.0`:** bloqueados até aprovação expressa do responsável.
4. **Medição de memória:** `process_rss_*_mib` medido nativamente no processo Windows via `GetProcessMemoryInfo`; nos ambientes Linux WSL foram executadas as baterias completas pytest e smoke/instalação do wheel fora do checkout (com `tracemalloc` ativo nos testes de código).
