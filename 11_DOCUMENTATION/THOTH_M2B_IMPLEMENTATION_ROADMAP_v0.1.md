# THOTH_M2B_IMPLEMENTATION_ROADMAP_v0.1 — Roteiro Faseado de Implementação de M2-B

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`)  
**Marco:** **M2-B** — Motor Cognitivo Próprio (`03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/`)  
**Baseline de partida:** **`0.7.0.dev6`** *(M2-A encerrado e aprovado)* + núcleo imutável **M1.2 (`40/40` arquivos)**  
**Versão técnica alvo da futura implementação:** **`0.7.0.dev7`** *(exclusivamente linha M2-B em workspace Git isolado `_M2B_WORKSPACE/`; versão contratual **`0.7.0-draft`** preservada sem congelamento automático)*  
**Regime de execução:** **100% CPU pura (zero consumo de créditos GPU)**  
**Status:** **PLANEJADO — IMPLEMENTAÇÃO BLOQUEADA ATÉ VALIDAÇÃO INDEPENDENTE DO CHATGPT E AUTORIZAÇÃO EXPRESSA DO RESPONSÁVEL**  
**Data:** 08/12/2026  
**Localização oficial:** `11_DOCUMENTATION/THOTH_M2B_IMPLEMENTATION_ROADMAP_v0.1.md`

---

## 1. Pré-Condições Obrigatórias Antes do Início da Implementação (`Gate G-M2B`)

Nenhuma linha de código de M2-B poderá ser escrita enquanto **todas** as condições abaixo não estiverem cumpridas:

1. **Validação independente pelo ChatGPT** dos 6 documentos de preparação da Missão 04 + manifesto SHA-256 (`THOTH_M2B_PREP_SHA256_MANIFEST_v0.1.md`).
2. **Autorização expressa do responsável humano** liberando a implementação de M2-B sobre o planejamento aprovado (ou revisão cirúrgica solicitada pela auditoria).
3. **Preservação verificada dos baselines históricos:** conferência prévia por SHA-256 do pacote `07_EXPERIMENTS/M2A_EVIDENCE_PACK_v0.7.0.dev6/thoth_ai_m2a_v0.7.0.dev6.zip` (`DA04FB05...`) e do núcleo M1.2 (`40/40` arquivos), criando um novo workspace Git isolado `_M2B_WORKSPACE/` sem alterar `_M2A_DEV6_WORKSPACE/` nem qualquer baseline anterior.

---

## 2. Fases Executivas de Implementação de M2-B (`Fase B0` a `Fase B6`)

```mermaid
flowchart LR
    B0["Fase B0: Setup Isolado e Contrato RO"] --> B1["Fase B1: Fundacoes Exatas e Intervalos 1D"]
    B1 --> B2["Fase B2: Dominios, Conflitos e Tabela Total"]
    B2 --> B3["Fase B3: Undercuts, DAG G_slot e Fatias Temporais"]
    B3 --> B4["Fase B4: Identificabilidade, Snapshot M1.2 e Engine"]
    B4 --> B5["Fase B5: Baselines, Oraculos, EXP-C1a-C9 e INF-T01-T10"]
    B5 --> B6["Fase B6: Empacotamento, Regressao Sem PyTorch e Auditoria"]
```

### 2.1 Detalhamento das Fases, Entregáveis e Portões de Saída

| Fase | Módulos / Artefatos Alvo | Testes & Verificações Obrigatórias (CPU Pura) | Critério de Saída da Fase |
|---|---|---|---|
| **Fase B0 — Setup do Workspace Isolado e Regressão Base** | Criação de `_M2B_WORKSPACE/` (Git independente a partir de `0.7.0.dev6`, registro de commit de origem); atualização de versão técnica para `0.7.0.dev7` (preservando `0.7.0-draft`); estruturação de `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/` e `03_COGNITIVE_ARCHITECTURE/tests/` (incl. `tests/oracles/`). | Execução imediata de regressão `104/104` M1.2 sem PyTorch + conferência `40/40` hashes imutáveis M1.2. | Workspace limpo, isolado, com `0` modificações em `04_MEMORY`, `09_INTEGRATION_RUNTIME`, `02_NEURAL_MODEL` e `06_TRAINING`. |
| **Fase B1 — Fundações Exatas: `Scope`, `propkey-v1`, Entidades e Álgebra 1D sem `epsilon`** | `scope.py`, `propkey_v1.py`, `entities.py`, `rational_intervals.py`, `witness_fde_1d.py` + oráculos `oracle_brute_subsets_1d` e `oracle_brute_neg_cover_1d`. | Testes unitários exaustivos + `T1`–`T5` integrados em `pytest` (`>= 5.000` ensaios `W+`, `>= 3.000` ensaios `W-`, 10 contraexemplos `T3`, permutações, `Fraction` canônico e wire fail-closed). | `0` divergências contra oráculos de força bruta; `100%` invariância à permutação; `0` uso de `float` ou `epsilon`. |
| **Fase B2 — Ponte dos 4 Domínios, Conflitos Canônicos e Tabela Total de Decisão** | `domain_fde_bridge.py`, `decision_status_table.py`, `material_aggregation.py`. | Verificação das `72` células `4 x 2 x 9` da tabela total (incl. guarda `THOTH-ERR-INTEGRITY-500`), `EXP-C1a`, `EXP-C1b`, `EXP-C6a`, `EXP-C6b` e validação contra `query_decision.schema.json`. | `100%` cobertura dos 4 domínios, 5 `conflict_type`, 9 `slot_consistency_status`, `cf1:` canônico e `0` lacunas na tabela total. |
| **Fase B3 — `UNDERCUTS` 1-Nível, DAG de Slots `G_slot` e Particionamento Temporal** | `undercut_projection.py`, `justification_projection.py`, `positive_graph.py`, `temporal_slicer.py` + oráculo `oracle_brute_fixed_point_dag` e `oracle_brute_temporal_ref`. | `EXP-C1c`, `EXP-C2`, `EXP-C3`, `EXP-C4b`, `EXP-C5`, `EXP-C7` + `INF-T01`–`INF-T09` (incluindo propagação de fronteiras ancestrais, coalescência ortogonal e paridade `use_memoization=True/False`). | `100%` concordância com ponto fixo único `X*` (`card(J) <= 8`), `0` EFQ, `100%` segregação de `undercutter_records`, `100%` rejeição `422` de ciclos. |
| **Fase B4 — Identificabilidade Finita, Leitura RO de M1.2 e Fachada `ThothCognitiveEngine`** | `identifiability.py`, `memory_snapshot.py`, `engine.py`. | `EXP-C6c`, `EXP-C4a`, `EXP-C8a`, `EXP-C8b`, `INF-T10`, verificação `PRAGMA query_only = ON` (proibição de DML), emissão de `ValidationDecisionResponseModel` com HMAC-SHA256 integrada ao `MemoryWritePolicyEngine.execute_semantic_write` e teste de `timeout_ms` (`408`). | `100%` validação JSON Schema Draft 2020-12 em todas as respostas; `0` mutações SQL diretas; `100%` sincronização após rollback e WAL restore. |
| **Fase B5 — Baselines Comparativos (`B1a`–`B3`), `Hypothesis` (`EXP-C9`) e Benchmarks CPU** | `baselines.py` + suíte integral `EXP-C1a`–`EXP-C9` + `INF-T01`–`INF-T10` + script reprodutível de benchmark CPU (`n, m ∈ {100, 1.000, 10.000}`, DAGs `10..500` nós, comparação com/sem memoização). | Execução completa em Windows + Linux limpo (sem PyTorch) + `Hypothesis` com perfis determinísticos e seeds registrados. | `100%` de `EXP-C1a`–`C9` e `INF-T01`–`T10` aprovados; `0` violações de invariantes; métricas reais de latência e RAM em CPU documentadas. |
| **Fase B6 — Empacotamento, Regressão Cruzada, Licenças e Evidências para Auditoria** | Empacotamento ZIP + `wheel` leve sem PyTorch (`07_EXPERIMENTS/M2B_EVIDENCE_PACK_v0.7.0.dev7/`), teste de instalação do `wheel` fora do checkout em Linux sem `torch`, regressão completa `152` (M1.2+M2-A) + nova suíte M2-B, `THIRD_PARTY_LICENSES_M2B.md`, locks CPU e `M2B_SHA256_MANIFEST.md`. | Conferência SHA-256 integral, verificação `40/40` M1.2 intactos e `0` acoplamento com `torch`. | Pacote completo pronto para entrega à auditoria independente do ChatGPT (sem sincronização no Drive antes de autorização expressa). |

---

## 3. Separação entre Linha Baseline M2-B e Trilha de Pesquisa de Eficiência

Para proteger a integridade científica definida no §5 e no §9 da Missão 04:

1. **Trilha A — Baseline Normativo M2-B (`Fases B0–B6`, obrigatório):** implementa fielmente os 10 componentes de REV7.1 + Adendo Formal com `use_memoization` intra-consulta validada por paridade bit-a-bit contra `use_memoization=False`. Nenhuma otimização não validada entra aqui.
2. **Trilha B — Experimentos Comparativos de Eficiência (Opcional, somente pós-aceite da Trilha A):** somente após a Trilha A estar 100% aprovada e auditada pelo ChatGPT é que poderão ser propostos estudos comparativos controlados (em branches/experimentos separados, nunca silenciosamente no baseline) para hipóteses hoje classificadas como `Proposta ainda não validada` em `THOTH_RESEARCH_INVENTORY_v0.1.md` (ex.: manutenção incremental do DAG `E-06`, índices compostos `E-16`, cache cross-query com invalidação por ancestrais `E-18`).

---

## 4. Registro de Riscos Técnicos de M2-B e Mitigações Planejadas

| ID | Risco Identificado | Impacto | Mitigação Objetiva em M2-B |
|---|---|---|---|
| **R-M2B-01** | Divergência sutil entre a especificação 1D sem `epsilon` e casos-limite topológicos (pontos `[c, c]`, infinitos `-inf`/`+inf`, toques abertos `[a, c)` vs. `(c, b]`). | Alto (quebra de paraconsistência ou witnesses incorretos) | Confronto obrigatório com `oracle_brute_subsets_1d` e `oracle_brute_neg_cover_1d` + `Hypothesis` em `EXP-C9` + 10 contraexemplos `T3` desde a Fase B1. |
| **R-M2B-02** | Perda de fronteiras temporais de ancestrais quando um undercutter ou evidência muda de estado em slot `A` e o usuário consulta o descendente `C`. | Alto (decisão incorreta em fatia) | Uso mandatório de `collect_ancestor_temporal_boundaries` (M1.2) sobre `{p_alvo} ∪ Anc(p_alvo)` + protocolo `INF-T09`. |
| **R-M2B-03** | Contaminação de `evidence_state` / `active_evidence_ids` por registros `UNDERCUTS` ou perda de segmentação quando `u1` sucede `u2`. | Alto (violação de contrato `0.7.0-draft` e `REV7.1-N2`) | Separação tipada na Fase 1 (`undercut_projection.py`) + validação estrita contra `query_decision.schema.json` + teste `EXP-C1c` caso 5 e `EXP-C4b`. |
| **R-M2B-04** | Acoplamento acidental a `torch`/`thoth_neural` ou mutação inadvertida do núcleo M1.2 (`40/40` arquivos). | Alto (quebra de isolamento arquitetural) | Teste obrigatório em Linux Alpine sem `torch` + teste de `wheel` fora do checkout + verificação automatizada de hashes SHA-256 dos `40/40` arquivos M1.2 na Fase B6. |
| **R-M2B-05** | Não determinismo por ordem de iteração de `set`/`dict` ou linhas SQLite em consultas complexas. | Médio/Alto (falha em `EXP-I5a` / `INF-T08`) | `ORDER BY` explícito em todas as queries de `memory_snapshot.py`, ordenação lexicográfica total em `material_aggregation.py` e testes de permutação aleatória em `EXP-C9` e `INF-T08`. |
| **R-M2B-06** | Dependência de `hypothesis` (MPL-2.0) vazar para o runtime proprietário (`D-019`). | Médio (governança de licenças) | Isolar `hypothesis` estritamente em extra opcional `dev-cognitive`, zero importação em `src/thoth_cognitive/`, registro explícito em `THIRD_PARTY_LICENSES_M2B.md` e fallback por sementes determinísticas stdlib. |
| **R-M2B-07** | Confusão entre `observed_*` e `total_*` na parada antecipada ou truncamento da identificabilidade finita. | Médio (violação de `ACH-07` / `query_decision.schema.json`) | Invariante validada tanto no código (`identifiability.py`) quanto pelo `if/then/else` do JSON Schema Draft 2020-12 em `EXP-C6c`. |

---

## 5. Sequência de Governança Pós-Missão 04

1. **Entrega local da Missão 04 (etapa atual):** todos os 7 documentos locais prontos em `11_DOCUMENTATION/`, com integridade SHA-256 verificada e zero sincronização automática no Google Drive.
2. **Validação independente pelo ChatGPT:** revisão crítica independente do encerramento de M2-A e do pacote documental de preparação de M2-B.
3. **Deliberação do responsável humano:** aprovação (ou ajustes cirúrgicos) do planejamento de M2-B, eventual autorização de sincronização documental no Drive e eventual autorização expressa de início da **Fase B0** de M2-B.
4. **Marcos bloqueados permanecem bloqueados:** `M3`–`M6`, corpus real, treinamento linguístico, `A-Small`, congelamento de `0.7.0-draft` e publicação permanecem estritamente fora de escopo até deliberações próprias futuras.
