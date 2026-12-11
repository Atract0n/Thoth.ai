# THOTH_M2B_IMPLEMENTATION_ROADMAP_v0.1.1 — Roteiro Faseado de Implementação de M2-B (Revisão Corretiva Focalizada)

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`)  
**Marco:** **M2-B** — Motor Cognitivo Próprio (`03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/`)  
**Baseline de partida:** **`0.7.0.dev6`** *(M2-A encerrado e aprovado)* + núcleo imutável **M1.2 (`40/40` arquivos)**  
**Versão técnica alvo da futura implementação:** **`0.7.0.dev7`** *(exclusivamente linha M2-B em workspace Git isolado `_M2B_WORKSPACE/`; versão contratual **`0.7.0-draft`** preservada sem congelamento automático)*  
**Regime de execução:** **100% CPU pura (zero consumo de créditos GPU)**  
**Versão:** **`v0.1.1`** *(revisão corretiva focalizada da Missão 04.1 fechando `M2B-B01`–`M2B-B05` e requisitos complementares; preserva integralmente `THOTH_M2B_IMPLEMENTATION_ROADMAP_v0.1.md`; implementação BLOQUEADA até reauditoria independente do ChatGPT e liberação expressa do responsável)*  
**Data:** 08/12/2026  
**Localização oficial:** `11_DOCUMENTATION/THOTH_M2B_IMPLEMENTATION_ROADMAP_v0.1.1.md`

---

## 1. Pré-Condições Obrigatórias Antes da Fase B0 (`Gate G-M2B`)

Nenhuma linha de código de M2-B poderá ser escrita enquanto **todas** as pré-condições abaixo não forem satisfeitas:

1. **Reauditoria independente pelo ChatGPT** confirmando o fechamento integral dos 5 achados **`M2B-B01`–`M2B-B05`** e dos requisitos complementares nos documentos `v0.1.1`, no relatório de fechamento (`THOTH_M2B_CORRECTION_CLOSURE_REPORT_v0.1.1.md`) e no manifesto SHA-256 (`THOTH_M2B_PREP_SHA256_MANIFEST_v0.1.1.md`).
2. **Autorização expressa do responsável humano** liberando o início da implementação de M2-B (`Fases B0–B6`).
3. **Integridade prévia verificada:** conferência SHA-256 de `07_EXPERIMENTS/M2A_EVIDENCE_PACK_v0.7.0.dev6/thoth_ai_m2a_v0.7.0.dev6.zip` (`DA04FB05...`) e dos `40/40` arquivos imutáveis de M1.2 antes da criação de `_M2B_WORKSPACE/`.

---

## 2. Fases Executivas de Implementação de M2-B (`Fase B0` a `Fase B6`)

```mermaid
flowchart LR
    B0["Fase B0: Setup Isolado e Regressao M1.2"] --> B1["Fase B1: propkey-v1 M1.2 e Intervalos 1D"]
    B1 --> B2["Fase B2: 4 Dominios 4/4/5/6 e Tabela Total §4.4"]
    B2 --> B3["Fase B3: Undercuts, Premissas AFFIRM/NEGATE e DAG"]
    B3 --> B4["Fase B4: Snapshot Transacional, Policy e Engine"]
    B4 --> B5["Fase B5: Baselines, Oraculos, EXP-C1a-C9 e INF-T01-T10"]
    B5 --> B6["Fase B6: Empacotamento Sem PyTorch e Auditoria"]
```

### 2.1 Detalhamento Atualizado das Fases (`v0.1.1`)

| Fase | Módulos / Artefatos Alvo | Testes & Verificações Obrigatórias (CPU Pura) | Critério de Saída da Fase |
|---|---|---|---|
| **Fase B0 — Setup do Workspace Isolado e Regressão Base** | Criação de `_M2B_WORKSPACE/` (Git independente sobre `0.7.0.dev6`, registro de commit de origem); atualização da versão técnica para `0.7.0.dev7` (preservando `0.7.0-draft`); estrutura de `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/` e `03_COGNITIVE_ARCHITECTURE/tests/` (incl. `tests/oracles/`). | Regressão imediata `104/104` M1.2 sem PyTorch + conferência SHA-256 dos `40/40` arquivos M1.2. | Workspace limpo e isolado; `0` alterações em `04_MEMORY`, `09_INTEGRATION_RUNTIME`, `02_NEURAL_MODEL` e `06_TRAINING`. |
| **Fase B1 — Fundações Exatas: `Scope`, Delegação `propkey-v1` (`M2B-B01`) e Álgebra 1D sem `epsilon`** | `scope.py`, `propkey_v1.py` (delegando 100% para `compute_propkey_v1()` de M1.2 com `v=1`, `domain_type`, caixa de `subject_id` e `canonical_text` em `FREE_TEXT`), `entities.py`, `rational_intervals.py`, `witness_fde_1d.py` + oráculos `oracle_brute_subsets_1d` e `oracle_brute_neg_cover_1d`. | Testes unitários + `T1`–`T5` em `pytest` (`>= 5.000` ensaios `W+`, `>= 3.000` ensaios `W-`, 10 contraexemplos `T3`, permutações, `Fraction` canônico e wire fail-closed). | `0` divergências contra oráculos; `100%` paridade com `compute_propkey_v1()` de M1.2; `0` `float` ou `epsilon`. |
| **Fase B2 — Ponte dos 4 Domínios (`4/4/5/6`, `M2B-B02`) e Tabela Total §4.4 Separada do Validador (`M2B-B03`)** | `domain_fde_bridge.py`, `decision_status_table.py` (`compute_decision_status` pura + `validate_slice_structural_invariants` separada), `material_aggregation.py`. | Verificação exaustiva das **`144` classes de entrada** `(FDE [4] x quarentena [2] x open_conflict_ids [vazio/não vazio] x slot_consistency_status [9])` + multiplicidade de conflitos + bateria separada de estados impossíveis (`500`), `EXP-C1a`, `EXP-C1b`, `EXP-C6a`, `EXP-C6b` e validação via `ThothSchemaRegistry`. | `100%` fidelidade à tabela `4/4/5/6` (união `9`), `144/144` classes §4.4 sem ocultação de conflito por quarentena e `100%` cobertura do validador `500`. |
| **Fase B3 — `UNDERCUTS` 1-Nível, Premissas `AFFIRM`/`NEGATE` (`M2B-B04`), DAG `G_slot` e Fatias Temporais** | `undercut_projection.py`, `justification_projection.py` (com controles `PREM-01`–`PREM-08`), `positive_graph.py`, `temporal_slicer.py` + oráculos `oracle_brute_fixed_point_dag` e `oracle_brute_temporal_ref`. | `EXP-C1c`, `EXP-C2`, `EXP-C3`, `EXP-C4b`, `EXP-C5`, `EXP-C7` + `INF-T01`–`INF-T09` (incluindo premissa `NEGATE` satisfeita por `F` e bloqueada em `N`/`B`/quarentena, propagação de fronteiras ancestrais, coalescência ortogonal e paridade `use_memoization=True/False`). | `100%` concordância com ponto fixo único `X*` (`card(J) <= 8`), `8/8` controles `PREM-01`–`08`, `0` EFQ, `100%` rejeição `422` de ciclos. |
| **Fase B4 — Identificabilidade Finita, Snapshot Transacional Consistente e Política de Autorização (`M2B-B05`)** | `identifiability.py`, `memory_snapshot.py` (`BEGIN DEFERRED` + RO para snapshot pontual atômico), `engine.py` (`WriteAuthorizationPolicy` por operação + chamada exata `compute_canonical_write_digest(contract_version="0.7.0-draft", target_layer=..., operation=..., payload=...)` + `sign_decision_attestation`). | `EXP-C6c`, `EXP-C4a`, `EXP-C8a` (com teste de escritor concorrente em WAL verificando ausência de leitura rasgada), `EXP-C8b`, `INF-T10`, testes negativos bloqueando autorização indiscriminada por `SUSTAINED`, teste `timeout_ms` (`408`). | `100%` validação JSON Schema Draft 2020-12; `0` DML direto; `100%` consistência transacional de snapshot; `0%` promoção indevida de quarentena. |
| **Fase B5 — Baselines (`B1a`–`B3`), `Hypothesis` (`EXP-C9`) e Perfil CPU por `(n, m, B)`** | `baselines.py` + suíte integral `EXP-C1a`–`EXP-C9` + `INF-T01`–`INF-T10` + script reprodutível de perfil CPU registrando `(n, m)` **e comprimento em bits `B` de `Fraction`**, com e sem memoização intra-consulta. | Execução integral em Windows + Linux limpo sem PyTorch + `Hypothesis` com perfis determinísticos e seeds registrados. | `25/25` protocolos (`EXP-C` + `INF-T`) aprovados em CPU pura; `0` violações de invariantes; métricas reais reportadas sem extrapolação para `M5`. |
| **Fase B6 — Empacotamento Leve Sem PyTorch, Regressão Cruzada e Evidências para Auditoria** | Empacotamento ZIP + `wheel` sem PyTorch (`07_EXPERIMENTS/M2B_EVIDENCE_PACK_v0.7.0.dev7/`), instalação do `wheel` fora do checkout em Linux sem `torch`, regressão `104/104` M1.2 sem `torch` + `152/152` acumulados em ambiente neural opcional, `THIRD_PARTY_LICENSES_M2B.md`, locks CPU e `M2B_SHA256_MANIFEST.md`. | Conferência SHA-256 integral, verificação `40/40` M1.2 intactos e `0` acoplamento a `torch`. | Pacote completo pronto para auditoria independente do ChatGPT (sem sincronização automática no Drive). |

---

## 3. Separação entre Baseline M2-B, Pesquisa de Eficiência e Integração M5

1. **Trilha A — Baseline Simbólico M2-B (`Fases B0–B6`):** implementa estritamente a arquitetura aprovada de REV7.1 + Adendo Formal em CPU pura. Nenhum ganho de latência, memória ou tokens é presumido antes da medição.
2. **Trilha B — Estudos Comparativos de Eficiência (Opcional pós-aceite da Trilha A):** otimizações não validadas (`E-06`, `E-16`, `E-18`) permanecem fora do baseline v0.1 e só podem ser estudadas em experimentos separados com paridade bit-a-bit e autorização expressa.
3. **Fronteira M2-B vs. M5:** a medição integrada de capacidade cognitiva por parâmetro/token do sistema completo (`THOTH NEURAL + thoth.adapter + THOTH COGNITIVE`) pertence estritamente ao marco **`M5`** após conclusão independente de M2-B e M4.

---

## 4. Registro Atualizado de Riscos de M2-B e Mitigações (`v0.1.1`)

| ID | Risco Identificado | Impacto | Mitigação Objetiva em M2-B |
|---|---|---|---|
| **R-M2B-01** | Divergência sutil nos casos-limite 1D (`[c, c]`, infinitos, toques abertos) ou no crescimento do custo em bits `M(B)` para racionais grandes. | Alto | Confronto obrigatório com oráculos `2^n`/`2^m` + `Hypothesis` + registro explícito de `(n, m, B)` em `EXP-C9`. |
| **R-M2B-02** | Perda de fronteiras temporais ancestrais quando undercut/evidência muda em slot `A` sob consulta em `C`. | Alto | Uso obrigatório de `collect_ancestor_temporal_boundaries` (M1.2) + `INF-T09`. |
| **R-M2B-03** | Leitura rasgada entre `head_pointer` e tabelas de projeção sob concorrência WAL se usado apenas `PRAGMA query_only`. | Alto (`M2B-B05`) | Transação de leitura única explícita `BEGIN DEFERRED` em `memory_snapshot.py` + teste concorrente em `EXP-C8a`. |
| **R-M2B-04** | Autorização indevida de escrita semântica condicionada apenas a `SUSTAINED` (ou bloqueio indevido de `APPEND_CONFLICT`). | Alto (`M2B-B05`) | `WriteAuthorizationPolicy` específica por operação + testes negativos em `EXP-C4a` + defesa em profundidade em `P-MEM-01`. |
| **R-M2B-05** | Aceitação inadvertida de `FDE N` como satisfação de premissa `NEGATE` ou ocultação de conflito por quarentena. | Alto (`M2B-B03`/`B04`) | Bateria exaustiva de `144` classes da tabela §4.4 + controles obrigatórios `PREM-01`–`PREM-08` em `EXP-C3`/`INF-T05`/`INF-T07`. |
| **R-M2B-06** | Acoplamento acidental a `torch`/`thoth_neural` ou vazamento de `hypothesis` (MPL-2.0) para o runtime proprietário (`D-019`). | Médio/Alto | Validação em Linux Alpine sem `torch`, `wheel` fora do checkout, `hypothesis` estritamente em extra opcional `dev-cognitive`. |
| **R-M2B-07** | Divergência de assinatura contra APIs reais de M1.2 (`compute_propkey_v1`, `compute_canonical_write_digest`, `sign_decision_attestation`). | Médio/Alto (`M2B-B01`/`B05`) | Delegação direta sem reimplementação + testes de integração ponta a ponta contra o núcleo imutável M1.2 nas Fases B1 e B4. |
