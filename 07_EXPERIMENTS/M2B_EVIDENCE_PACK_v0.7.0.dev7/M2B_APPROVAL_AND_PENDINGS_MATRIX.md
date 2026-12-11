# THOTH.ai — Matriz de Aprovação, Portões de Validação e Pendências de M2-B (`0.7.0.dev7`)

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`)  
**Versão técnica:** **`0.7.0.dev7`** | **Versão contratual:** **`0.7.0-draft`** *(sem congelamento automático)*  
**Estado formal do marco M2-B:** **IMPLEMENTADO E EMPACOTADO LOCALMENTE — AGUARDANDO AUDITORIA INDEPENDENTE DO CHATGPT E DELIBERAÇÃO EXPRESSA DO RESPONSÁVEL**  
**Data:** 08/12/2026

---

## 1. Portões Obrigatórios da Missão 05 (§8)

| Critério Obrigatório (Missão 05 §8) | Evidência Verificada | Status |
| :--- | :--- | :---: |
| `104/104` regressões `M1.2` sem PyTorch | Confirmado em Windows (`147/147`) e Linux checkout/wheel fora do checkout (`146/146`). | **CUMPRIDO** |
| `152/152` regressões acumuladas `M1.2 + M2-A` em CPU neural opcional | Confirmado em `M2B_DEV7_FULL_CPU_LINUX_PY312.log` (`194/194`: `104` M1.2 + `48` M2-A + `42` M2-B em Ubuntu 24.04.5 CPU). | **CUMPRIDO** |
| `144/144` classes normativas da Tabela §4.4 + validador estrutural `500` | Verificado em `test_b2_fde_domains_and_decision_table.py` e `EXP-C1b`. | **CUMPRIDO** |
| `8/8` controles `PREM-01`–`PREM-08` | Verificado em `test_b3_dag_undercuts_premises_and_temporal.py` e `EXP-C3`/`INF-T05`/`INF-T07`. | **CUMPRIDO** |
| `25/25` protocolos (`EXP-C1a`–`EXP-C9` + `INF-T01`–`INF-T10`) | `15/15` `EXP-C` + `10/10` `INF-T` aprovados em `test_b5_*`. | **CUMPRIDO** |
| `0` divergências contra oráculos de força bruta independentes | `8.700` ensaios nos 4 oráculos (`oracle_results_m2b.json`) + `250` `Hypothesis`: **`0` divergências**. | **CUMPRIDO** |
| `0` violações de invariantes (`INV-01..09`, `INV-INF-01`) | `0` violações em toda a suíte, oráculos e validações de schema Draft 2020-12. | **CUMPRIDO** |
| Instalação e execução do wheel cognitivo fora do checkout em Linux sem PyTorch | Verificado em `M2B_DEV7_LINUX_WHEEL_OUTSIDE_CHECKOUT_NO_TORCH.log`: checkout `/tmp/thoth_m2b_src` deletado, `torch` ausente, `thoth_cognitive`/`thoth_memory`/`thoth_runtime` em `site-packages`, smoke E2E + `146/146` testes aprovados. | **CUMPRIDO** |
| Zero consumo de créditos Colab Pro / GPU | `100%` CPU local pura; `0` sessões Colab/GPU iniciadas. | **CUMPRIDO** |
| Preservação integral de `DEV6`, `M1.2`, contratos `0.7.0-draft` e baselines históricos | `49/49` `M1.2` e `60/60` `DEV6` protegidos idênticos byte a byte; raiz oficial `03_COGNITIVE_ARCHITECTURE/` intocada. | **CUMPRIDO** |

---

## 2. Itens Explicitamente Pendentes / Aguardando Autorização Expressa

| Item / Pendência | Estado Atual | Ação Necessária |
| :--- | :--- | :--- |
| Auditoria independente do ChatGPT sobre `M2B_EVIDENCE_PACK_v0.7.0.dev7/` | **PENDENTE** | Submeter este pacote local ao auditor independente antes de encerrar `M2-B`. |
| Sincronização de `M2B_EVIDENCE_PACK_v0.7.0.dev7/` no Google Drive oficial | **BLOQUEADA ATÉ AUTORIZAÇÃO EXPRESSA (§9)** | Nenhum envio ao Drive foi realizado nesta missão. |
| Depósito de `THOTH_M2A_FINAL_INDEPENDENT_ACCEPTANCE_DEV6.md` em `11_DOCUMENTATION/` | **AGUARDANDO FORNECIMENTO PELO RESPONSÁVEL (não sintetizado)** | Fornecer arquivo original pelo responsável para depósito intacto local e no Drive (sem recriação/modificação). |
| Depósito de `THOTH_M2B_PLANNING_FINAL_INDEPENDENT_ACCEPTANCE_v0.1.1.md` em `11_DOCUMENTATION/` | **AGUARDANDO FORNECIMENTO PELO RESPONSÁVEL (não sintetizado)** | Fornecer arquivo original pelo responsável para depósito intacto local e no Drive (sem recriação/modificação). |
| Decisão sobre congelamento contratual (`0.7.0-draft` -> `0.7.0` ou `REV8`) | **ADIADO / NÃO AUTORIZADO** | Mantido `0.7.0-draft` integralmente; congelamento só mediante deliberação expressa futura. |
| Protocolo `EXP-C7c` (ciclos negativos não-monotônicos) | **ADIADO (`v0.2` / `D-015`)** | Fora do fragmento `POSITIVE_ACYCLIC_SLOT_DAG_V01`. |
| Marcos `M3` (corpus real + treino linguístico), `M4`, `M5` (`thoth_adapter`), `M6` | **BLOQUEADOS** | Não iniciados; dependem de gates futuros (`D-008 + D-019 + D-020` e encerramento de `M2-B`). |
| Otimização opcional futura de leitura seletiva SQLite por subgrafo | **OBSERVAÇÃO TÉCNICA (NÃO BLOQUEADORA)** | `cpu_profiling_metrics_m2b.json` mostrou avaliação em memória `O(1)` (`3` slots, `~1,25 ms`) independente do tamanho da base, enquanto carga total do snapshot cresce linearmente (`8,4 -> 50,1 ms` em `25 -> 250` proposições). |
| Medição auxiliar de RSS Windows via `psapi` em `profile_m2b_cpu.py` | **OBSERVAÇÃO TÉCNICA MENOR** | `tracemalloc` mediu pico de heap exato (`5,16`–`1.230,29 KiB`); `rss_start_mib`/`rss_end_mib` registrou `0.0` em Windows Python `3.15` 64-bit por tipagem `ctypes` de `GetCurrentProcess` (`c_void_p`). |
