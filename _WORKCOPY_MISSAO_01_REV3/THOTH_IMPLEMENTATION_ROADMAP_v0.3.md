# THOTH_IMPLEMENTATION_ROADMAP_v0.3 — Plano de Implementação Revisado (REV3)

**Projeto:** THOTH.ai  
**Versão:** 0.3 (Revisão REV3 pós-Auditoria Independente da REV2 — **nenhum código, schema executável, dataset ou treino implementado; aguarda nova auditoria independente**)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV3/THOTH_IMPLEMENTATION_ROADMAP_v0.3.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/THOTH_IMPLEMENTATION_ROADMAP_v0.1.md` e `_WORKCOPY_MISSAO_01_REV2/THOTH_IMPLEMENTATION_ROADMAP_v0.2.md` `(FATO DA PASTA)`

---

## 1. Registro de Alterações (`v0.2` → `v0.3` / REV3)

- **Alinhamento a `M6`:** explicitado no Marco `M1` que os contratos `0.3.0-draft` são atualmente **especificações textuais** e só serão considerados **congelados** após a implementação dos JSON Schemas executáveis, modelos Pydantic v2 e passagem dos testes automatizados produtor/consumidor.
- **Alinhamento a `B1`–`B5` no Marco `M2-B`:** adicionados os módulos planejados `proposition_registry.py` (`B1`), `domain_conflicts.py` (`B4`: `BOOLEAN`, `EXCLUSIVE_ENUM`, `NUMERIC_INTERVAL` SI, `FREE_TEXT`, `overlap_interval`), `undercut_projection.py` (`B3`: projeção reativável 1 nível) e `dag_rollback.py` (`B5`: `parent_event_seq < event_seq`).
- **Alinhamento a `M1`, `M2` e `M8` em `M2-A`/`M3`/`M4`:** `EXP-N6a` fixado em `M2-A` (sintético), `EXP-N6b` fixado em `M3` (piloto pós `D-008`/`D-019`), `EXP-N7` com fórmula explícita de `MFU_approx` e `EXP-N8` com janela efetiva em bytes equalizada.

---

## 2. Sequência de Marcos (`M0` a `M6`) `(PROPOSTA)`

```mermaid
flowchart LR
    M0["M0: Nova Auditoria REV3 + Decisões Explícitas (Zero Código / Zero Dados)"]
    M1["M1: Repo + Deps Fixadas + JSON Schemas Executáveis + Testes Produtor/Consumidor -> Congelar Contratos"]
    M2B["M2-B (CPU): Núcleo Positivo Mínimo (Proposition, B1-B5, SQLite WAL, EXP-C1..C9)"]
    M2A["M2-A (T4/CPU): A-Nano Sintético + Count Test + Overfit + EXP-N6a + Profiling SDPA/MFU (EXP-N7)"]
    M3["M3 (Pós D-008 e D-019): Corpus por Item + Piloto 1M-5M Tokens (EXP-N3, N4, N6b)"]
    M4["M4: Decisão Empírica de Escala (A-Small?) + EXP-N8 (Janela Bytes) + Teste Congelado EXP-N5"]
    M5["M5: Integração com thoth_adapter Separado + Quarentena Autenticada + EXP-I1..I5a/I5b"]
    M6["M6: Auditoria Independente Pré-Release"]

    M0 --> M1
    M1 --> M2B
    M1 --> M2A
    M2A --> M3
    M3 --> M4
    M2B --> M5
    M4 --> M5
    M5 --> M6
```

### 2.1 Critérios de Conclusão e Portões por Marco

| Marco | Entregas Planejadas (NÃO Implementadas Ainda) | Pré-Requisitos | Critério Objetivo de Conclusão | Portão Humano |
|---|---|---|---|---|
| **M0 — Auditoria REV3 e Decisões** | Submeter `_WORKCOPY_MISSAO_01_REV3/` a nova auditoria independente; registrar aprovação/rejeição explícita do responsável para `D-007`–`D-022`. **Zero código; zero download de dados.** | REV3 entregue e sincronizada no Drive | Parecer sem bloqueadores formais abertos + registro formal das decisões do responsável. | **Obrigatório (`D-019` bloqueante p/ `M3`)** |
| **M1 — Base de Código e Contratos Executáveis (`M6`)** | Criar `pyproject.toml` (`package-dir` preservando as 13 pastas oficiais intactas), lock de dependências, `THIRD_PARTY_LICENSES.md`, **arquivos JSON Schema executáveis**, modelos Pydantic v2 e testes automatizados (incluindo produtor `0.3.1` → consumidor `0.3.0` em `extensions`). | M0 | 100% testes de schema/compatibilidade verdes em `pytest` — **somente aqui os contratos são congelados**. | Aprovação de congelamento de contrato |
| **M2-B — Núcleo Cognitivo Positivo Mínimo (CPU)** | Implementar `Proposition`, 7 entidades, projeção reativável de `UNDERCUTS` 1 nível (`B3`), conflitos por tipo/unidade SI/escopo (`B4`), 3 códigos de abstenção (`B2`), regras positivas explícitas, ponto fixo `O(V + E)`, DAG rollback `parent_event_seq < event_seq` (`B5`), SQLite local + backup WAL, baselines `B1a/B1b/B2/B3` e `EXP-C1a`–`EXP-C9`. **Adiar `OUT-premises`, `UNDERCUTS` aninhado, `P-REV-01`, AGM e Dung para v0.2.** | M1 | 100% aprovação em `EXP-C1a`–`EXP-C9` (incluindo reativação, rollback de rollback, restauração WAL e Hypothesis) em CPU pura. | **Portão `Cognitive v0.1` (mínimo positivo)** |
| **M2-A — Smoke Sintético `A-Nano` e Profiling T4** | Implementar `ThothGPTModern` (`A-Nano-Subword` / `A-Nano-Byte` puros, sem adaptador), `test_param_counts()`, `EXP-N1`, `EXP-N2`, **`EXP-N6a` (sintético)** e **`EXP-N7`** (teste forçado de `SDPA`, VRAM, CPU RAM, `tokens/s`, `ms/step` e `MFU_approx` com fórmula explícita). **Zero corpus real.** | M1 | Contagem validada em teste; overfit sintético aprovado; 0 `NaN`; relatório real de T4/`SDPA` salvo. | **Validação empírica T4 antes de dados reais** |
| **M3 — Corpus Licenciado e Piloto 1M–5M Tokens** | **Bloqueado até `D-008` e `D-019`:** licenças por item, protocolo LGPD, deduplicação, split congelado por documento, tokenizador no `train` split, piloto 1M–5M tokens (`EXP-N3`, `EXP-N4`, **`EXP-N6b`**) e validação de extrapolação em 2ª duração. | M2-A + **Aprovação `D-008` e `D-019`** | Manifesto por item aprovado; 0% vazamento documental; validação supera unigrama; checkpoint Drive restaurado; estabilidade FP16 confirmada. | **Portão jurídico/dados (`D-008` + `D-019`)** |
| **M4 — Decisão de Escala e Comparação de Tokenização** | Com base em `M3`, decidir se `A-Small` (`31,99M`) é justificável; executar `EXP-N8` (janela efetiva em bytes e batch em bytes equalizados + 3 seeds) e avaliação única `EXP-N5` no teste congelado. | M3 | Decisão empírica de escala documentada; `EXP-N5` e `EXP-N8` concluídos sem tuning pós-teste. | Aprovação de escala e checkpoint candidato |
| **M5 — Integração Controlada** | Implementar `thoth_adapter` (separado), `Orchestrator` e `MemoryWritePolicy` autenticada; executar `EXP-I1`–`EXP-I4`, **`EXP-I5a` (replay cognitivo)** e **`EXP-I5b` (reprodução neural)**. | M2-B + M4 *(ou M2-B + M2-A sintético preliminar)* | 0% bypass de quarentena/autenticação; 100% replay cognitivo determinístico (`EXP-I5a`); hardware neural registrado (`EXP-I5b`). | **Portão `Integrated v0.1`** |
| **M6 — Auditoria Independente Pré-Release** | Auditoria independente completa de código, testes, licenças, hashes, logs e limitações antes de qualquer promoção para `10_CHECKPOINTS_RELEASES/releases/`. | M5 | Parecer sem bloqueadores abertos + aprovação explícita do responsável. | **Obrigatório pré-release** |

---

## 3. Mapa de Módulos Planejado (Compatível com as 13 Pastas Oficiais — ZERO Código Criado Nesta Etapa)

```text
Thoth.ai/                                      # (Nenhum código criado nesta etapa documental)
├── pyproject.toml                             # [M1] Mapeia package-dir preservando as 13 pastas oficiais intactas
├── LICENSE                                    # [M0/M3] Somente após decisão exclusiva D-019
├── THIRD_PARTY_LICENSES.md                    # [M1]
├── 00_FOUNDATION/                             # [INTACTA] Originais + docs aprovados após M0
├── 01_RESEARCH/                               # [INTACTA] Auditorias independentes e literatura
├── 02_NEURAL_MODEL/
│   ├── src/thoth_neural/                      # [M2-A] config.py, layers.py, model.py, tokenizer.py, inference.py (PURO)
│   └── tests/                                 # [M2-A] test_param_counts.py, test_init_audit.py, test_causal_mask.py, test_sdpa.py
├── 03_COGNITIVE_ARCHITECTURE/
│   ├── src/thoth_cognitive/                   # [M2-B] proposition_registry.py, entities.py, domain_conflicts.py,
│   │                                          #        undercut_projection.py, positive_rules.py, positive_graph.py,
│   │                                          #        query_decision.py, baselines.py
│   └── tests/                                 # [M2-B] test_exp_c1_c8.py, test_properties.py (EXP-C9 Hypothesis)
├── 04_MEMORY/
│   ├── procedural/                            # [M2-B] positive_rules_v0.1.yaml, write_policy_v0.1.yaml, episodic_privacy_policy.yaml
│   ├── src/thoth_memory/                      # [M2-B] schema.sql, working_memory.py, episodic_store.py, semantic_store.py,
│   │                                          #        dag_rollback.py, backup_wal.py, write_policy.py
│   └── tests/                                 # [M2-B] test_dag_rollback.py, test_wal_backup.py, test_auth_write_policy.py
├── 05_DATASETS/                               # [BLOQUEADA até M3 pós D-008 e D-019]
├── 06_TRAINING/                               # [M2-A/M3] configs/, scripts/ (train.py, profile_t4.py, checkpoint_io.py), notebooks/
├── 07_EXPERIMENTS/                            # Protocolos e logs imutáveis por run
├── 08_EVALUATION/                             # Avaliação congelada e relatórios comparativos
├── 09_INTEGRATION_RUNTIME/
│   ├── schemas/v0.3.0/                        # [M1] JSON Schemas executáveis (congelamento somente pós-testes)
│   ├── src/thoth_adapter/                     # [M5] Componente independente do neural + testes próprios
│   └── src/thoth_runtime/                     # [M1/M5] models_pydantic.py, errors.py, orchestrator.py, audit_logger.py, replay.py
├── 10_CHECKPOINTS_RELEASES/                   # staging/ e releases/ (promoção somente pós-M6)
├── 11_DOCUMENTATION/                          # Roadmaps e manuais
└── 12_BACKUPS/                                # Backups SQLite WAL testados + manifestos SHA-256
```

---

## 4. Próxima Ação Obrigatória

Aguardar a **nova auditoria independente** sobre `_WORKCOPY_MISSAO_01_REV3/` e a **aprovação formal do responsável em `M0`** antes de congelar contratos (`M1`), criar qualquer arquivo de código ou baixar qualquer dado.
