# THOTH.ai — Matriz Final de Aprovação e Pendências (`M2-B` `0.7.0.dev9`)

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`, `D-020`)  
**Candidato:** `0.7.0.dev9` (Git HEAD `d80297d5324d9a7beafe91eb56537e539d60a75c`)  
**Versão contratual:** `0.7.0-draft` (inalterada, não congelada)  

---

## 1. Matriz de Critérios da Missão 05.2

| Requisito / Portão | Evidência Verificada | Status Local |
| :--- | :--- | :--- |
| `DEV8-B03-R` — Integridade exata dos 5 índices secundários | `_derive_canonical_indices` + validação fail-closed em `_validate_snapshot_integrity()` (`THOTH-ERR-INTEGRITY-500:CORRUPT_SNAPSHOT_INDEX`) | **PASS** |
| Reprodução ANTES em `0.7.0.dev8` não modificado | `13 failed (DID NOT RAISE ThothError), 3 passed` em `M2B_DEV8_BEFORE_DEV8_B03_R_REPRODUCTION.log` | **PASS** |
| Controles corretivos `IDX-01`..`IDX-15` + `E2E-HIDE` em `0.7.0.dev9` | `16 passed, 0 failed` em todos os 4 ambientes + sonda direta no wheel fora do checkout | **PASS** |
| Suíte 1 — Windows CPU sem PyTorch (`Python 3.15.1`) | `172` coletados: **`172` passed**, `0` failed, `0` skipped, `0` warnings | **PASS** |
| Suíte 2 — Linux Alpine CPU sem PyTorch (`Python 3.12`) | `172` coletados: **`172` passed**, `0` failed, `0` skipped, `0` warnings | **PASS** |
| Suíte 3 — Linux Ubuntu 24.04.5 CPU acumulado `[neural]` | `220` coletados: **`220` passed**, `0` failed, `0` skipped, `0` warnings | **PASS** |
| Suíte 4 — Linux Wheel fora do checkout deletado (sem PyTorch) | `172` coletados: **`170` passed**, `0` failed, `2` skipped (esperados: `test_f06_readme` + `test_m12_sqlite_schema_file`), `53` warnings | **PASS** |
| Paridade byte-a-byte Wheel vs ZIP | `54/54` módulos empacotados (`17/17` módulos cognitivos) | **PASS** |
| Concordância de oráculos (`oracle_results_m2b_dev9.json`) | `0` divergências em todos os ensaios de força bruta | **PASS** |
| Benchmark snapshot/SQLite (`snapshot_integrity_benchmark_dev9.json`) | Medido para `KB in {25, 100, 250}` em memória e SQLite `mode=ro` + referências `DEV8` preservadas | **PASS** |
| Correção documental §7 (multiplicidade) | Registrada exatamente como `4 × 2 × 9 × 4 = 288` combinações distintas (preservando as `144` classes originais) | **PASS** |
| Preservação de baselines (`M1.2`, `DEV6`, `DEV7`, `DEV8`, root `03_COGNITIVE_ARCHITECTURE/`) | `49/49` `M1.2`, `60/60` `DEV6`, `17/17` `DEV7`, `22/22` `DEV8`, `0` `.py` na raiz oficial | **PASS** |
| Governança (`D-019`, `D-020`, zero GPU, zero Drive sync) | `0` créditos GPU/Colab, `0` uploads Drive, `0` alterações em `0.7.0-draft`, `write_autonomy_enabled = False` | **PASS** |

---

## 2. Pendências e Fronteira de Aceite

- **Auditoria independente do `0.7.0.dev9`:** pendente de verificação pelo auditor independente (ChatGPT).
- **Sincronização do pacote `DEV9` no Google Drive:** **NÃO executada** nesta missão (aguardando autorização expressa posterior).
- **Congelamento de `0.7.0-draft` e início de `M3`–`M6`:** **BLOQUEADOS** até aceite independente de `M2-B` e deliberação expressa do responsável.

**DEV9 — CANDIDATO FINAL M2-B COM CORREÇÃO RESIDUAL DE INTEGRIDADE DOS SNAPSHOTS — AGUARDANDO ACEITE INDEPENDENTE.**
