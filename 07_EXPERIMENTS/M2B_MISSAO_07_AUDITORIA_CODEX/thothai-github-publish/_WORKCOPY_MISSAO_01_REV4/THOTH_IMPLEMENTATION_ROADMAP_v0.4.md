# THOTH_IMPLEMENTATION_ROADMAP_v0.4 — Plano de Implementação Revisado (REV4)

**Projeto:** THOTH.ai  
**Versão:** 0.4 (Revisão REV4 pós-Auditoria Independente da REV3 — **nenhum código, schema executável, dataset ou treinamento implementado; aguarda nova auditoria independente e aprovação formal em `M0`**)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV4/THOTH_IMPLEMENTATION_ROADMAP_v0.4.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/` (v0.1), `_WORKCOPY_MISSAO_01_REV2/` (v0.2) e `_WORKCOPY_MISSAO_01_REV3/` (v0.3) `(FATO DA PASTA)`

---

## 1. Registro de Alterações (`v0.3` → `v0.4` / REV4)

- **Portão `M0` alinhado à matriz completa de `D-007` a `D-022` (grupos `G1`–`G6`):** nenhuma decisão fica implicitamente coberta; explicitado (conforme §7 da Auditoria REV3) que, caso o responsável aprove expressamente `G5` (`D-007, D-009, D-011`) em `M0`, a fase sintética `M2-A` pode ser planejada separadamente sem desbloquear `M3` nem pular a auditoria final de `M2-B`.
- **Módulos de `M1` e `M2-B` atualizados para `B1-R3`–`B5-R3` e `S1`:** adicionados `jcs_canonical.py` (RFC 8785), `attestation.py` (HMAC-SHA256, rotação/revogação de chaves, nonces anti-replay), `temporal_slicer.py` (`PropositionSlice`), `domain_fde_bridge.py` (`EXCLUSIVE_ENUM` alvo e `Feasible(S)` para `NUMERIC_INTERVAL`), e `write_policy_v0.1.yaml` (`P-MEM-01` completa).
- **Módulos de `M2-A` atualizados para `S3` e `S4`:** `test_causal_mask.py` exige teste forward de invariância + teste backward de gradiente futuro zero; `profile_t4.py` valida RAM dinamicamente (`<= 80% ram_total_gb`).

---

## 2. Sequência de Marcos (`M0` a `M6`) `(PROPOSTA)`

```mermaid
flowchart LR
    M0["M0: Auditoria REV4 + Matriz Completa D-007..D-022 (Zero Código / Zero Dados)"]
    M1["M1: Repo + Deps + JSON Schemas 0.4.0 + attestation + P-MEM-01 + Testes -> Congelar Contratos"]
    M2B["M2-B (CPU): Núcleo Positivo Temporal (PropositionSlice, B1-R3..B5-R3, SQLite BEGIN IMMEDIATE + WAL, EXP-C1a..C9)"]
    M2A["M2-A (T4/CPU): A-Nano Sintético + Count Test + Teste Causal Direto (S3) + EXP-N6a + Profiling SDPA/RAM Dinâmica (EXP-N7)"]
    M3["M3 (BLOQUEADO até D-008 e D-019): Corpus por Item + Piloto 1M-5M Tokens (EXP-N3, N4, N6b)"]
    M4["M4: Decisão Empírica (A-Small?) + EXP-N8 (Quantis Bytes S2) + Teste Congelado EXP-N5"]
    M5["M5: Integração com thoth_adapter + P-MEM-01/Attestation (EXP-I1) + Replay EXP-I5a/I5b"]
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
| **M0 — Auditoria REV4 e Matriz `D-007`–`D-022`** | Submeter `_WORKCOPY_MISSAO_01_REV4/` a nova auditoria independente; registrar decisão explícita do responsável para cada ID `D-007` a `D-022` (grupos `G1`–`G6`). **Zero código; zero dados.** | REV4 entregue e sincronizada no Drive | Parecer sem bloqueadores formais abertos + ata completa `D-007`–`D-022` assinada pelo responsável. | **Obrigatório (`D-019` exclusiva do responsável)** |
| **M1 — Base de Código, Contratos Executáveis e `S1`** | Criar `pyproject.toml` (mapeando `package-dir` às 13 pastas oficiais intactas), lock de dependências, `THIRD_PARTY_LICENSES.md`, **JSON Schemas executáveis `0.4.0`**, modelos Pydantic v2, `jcs_canonical.py` (RFC 8785), `attestation.py` (HMAC-SHA256 + rotação/revogação/nonces), `write_policy_v0.1.yaml` (`P-MEM-01`) e testes produtor/consumidor (`0.4.1 -> 0.4.0`). | M0 (`G4`, `G6`) | 100% testes de schema, compatibilidade `extensions` e `decision_attestation` verdes — **somente aqui `0.4.0` é congelado**. | Congelamento formal de `0.4.0` |
| **M2-B — Núcleo Cognitivo Positivo Temporal (CPU)** | Implementar `Proposition`, `PropositionSlice` temporal (`B1-R3`), `Scope` unificado (`B4-R3a`), ponte FDE por proposição-alvo + `Feasible(S)` (`B4-R3`), 3 abstenções com `g_query` (`B2-R3`), `UNDERCUTS` segmentado temporalmente + justificativas alternativas (`B3/B4-R3`, `S5`), SQLite local `BEGIN IMMEDIATE` com gênese `0`, `parent_event_seq` FK e `prev_global_event_sha256` (`B5-R3`), backup WAL e `EXP-C1a`–`EXP-C9`. | M1 + M0 (`G3`) | 100% aprovação em `EXP-C1a`–`EXP-C9` (incluindo `EXP-C1c`, `EXP-C4b`, `EXP-C6c` controle negativo, `EXP-C8a` concorrência, `EXP-C8b` WAL e `EXP-C9` Hypothesis). | **Portão `Cognitive v0.1`** |
| **M2-A — Smoke Sintético `A-Nano` e Profiling T4** | Implementar `ThothGPTModern` (`A-Nano-Subword`/`A-Nano-Byte` puros), `test_param_counts()`, `EXP-N1`, `EXP-N2` (**teste causal direto forward+backward — `S3`**), `EXP-N6a` (sintético) e `EXP-N7` (`SDPA` forçado, VRAM, **RAM dinâmica `<= 80% ram_total_gb` — `S4`** e `MFU_approx`). **Zero corpus real.** | M1 + M0 (`G5`) | Contagem exata, máscara causal provada diretamente, overfit sintético, 0 `NaN`, profiling T4 real salvo. | **Validação empírica T4 antes de dados reais** |
| **M3 — Corpus Licenciado e Piloto 1M–5M Tokens** | **Bloqueado até aprovação de `D-008`, `D-019` e `D-020`:** licenças por item, protocolo LGPD, deduplicação, split congelado por documento, tokenizador no `train` split, piloto 1M–5M tokens (`EXP-N3`, `EXP-N4`, `EXP-N6b`) e validação em 2ª duração. | M2-A + **Aprovação `G1` (`D-019`) e `G2` (`D-008`, `D-020`)** | Manifesto por item aprovado; 0% vazamento documental; validação supera unigrama; retomada Drive verificada; estabilidade FP16 confirmada. | **Portão jurídico/dados (`D-008` + `D-019`)** |
| **M4 — Decisão de Escala e Comparação `EXP-N8`** | Com base em `M3`, decidir se `A-Small` (`31,99M`) é justificável; executar `EXP-N8` (contexto médio esperado em bytes + quantis `p10/p50/p90` + trechos UTF-8 alinhados + 3 seeds — `S2`) e avaliação única `EXP-N5` no teste congelado. | M3 | Decisão empírica documentada; `EXP-N5` e `EXP-N8` concluídos sem tuning pós-teste. | Aprovação de escala e checkpoint candidato |
| **M5 — Integração Controlada** | Implementar `thoth_adapter` separado, `Orchestrator` e integração completa com `P-MEM-01`; executar `EXP-I1` (8 cenários de segurança `S1`), `EXP-I2`–`EXP-I4`, **`EXP-I5a` (replay cognitivo)** e **`EXP-I5b` (reprodução neural)**. | M2-B + M4 *(ou M2-B + M2-A preliminar)* | 0% bypass de quarentena/attestation; 100% replay cognitivo bit-a-bit (`EXP-I5a`); hardware neural registrado (`EXP-I5b`). | **Portão `Integrated v0.1`** |
| **M6 — Auditoria Independente Pré-Release** | Auditoria independente completa de código, testes, licenças, hashes, logs e limites antes de qualquer promoção para `10_CHECKPOINTS_RELEASES/releases/`. | M5 | Parecer sem bloqueadores abertos + aprovação explícita do responsável. | **Obrigatório pré-release** |

---

## 3. Mapa de Módulos Planejado (Compatível com as 13 Pastas Oficiais — ZERO Código Criado Nesta Etapa)

```text
Thoth.ai/                                      # (Nenhum código criado nesta etapa documental)
├── pyproject.toml                             # [M1] package-dir preservando as 13 pastas oficiais intactas
├── LICENSE                                    # [M0/M3] Somente após decisão exclusiva D-019
├── THIRD_PARTY_LICENSES.md                    # [M1]
├── 00_FOUNDATION/                             # [INTACTA]
├── 01_RESEARCH/                               # [INTACTA] Auditorias independentes e literatura
├── 02_NEURAL_MODEL/
│   ├── src/thoth_neural/                      # [M2-A] config.py, layers.py, model.py, tokenizer.py, inference.py (PURO)
│   └── tests/                                 # [M2-A] test_param_counts.py, test_init_audit.py, test_causal_mask.py (S3), test_sdpa.py
├── 03_COGNITIVE_ARCHITECTURE/
│   ├── src/thoth_cognitive/                   # [M2-B] scope.py, entities.py, temporal_slicer.py (B1-R3), domain_fde_bridge.py (B4-R3),
│   │                                          #        undercut_temporal.py (B3/B4-R3), positive_rules.py, positive_graph.py,
│   │                                          #        identifiability.py (B2-R3), query_decision.py, baselines.py
│   └── tests/                                 # [M2-B] test_exp_c1_c8.py, test_properties.py (EXP-C9 Hypothesis)
├── 04_MEMORY/
│   ├── procedural/                            # [M1/M2-B] positive_rules_v0.1.yaml, write_policy_v0.1.yaml (P-MEM-01), episodic_privacy_policy.yaml
│   ├── src/thoth_memory/                      # [M1/M2-B] schema.sql (genesis 0 + FK + BEGIN IMMEDIATE), jcs_canonical.py (RFC 8785),
│   │                                          #           attestation.py (HMAC-SHA256 + key_ring + nonces), write_policy.py,
│   │                                          #           dag_rollback.py (B5-R3), backup_wal.py, working_memory.py, episodic_store.py, semantic_store.py
│   └── tests/                                 # [M1/M2-B] test_jcs_hashes.py, test_attestation_security.py, test_dag_concurrency.py, test_wal_backup.py
├── 05_DATASETS/                               # [BLOQUEADA até M3 pós D-008, D-019, D-020]
├── 06_TRAINING/                               # [M2-A/M3] configs/, scripts/ (train.py, profile_t4.py com RAM dinâmica S4, checkpoint_io.py)
├── 07_EXPERIMENTS/                            # Protocolos e logs imutáveis por run
├── 08_EVALUATION/                             # Avaliação congelada e relatórios comparativos
├── 09_INTEGRATION_RUNTIME/
│   ├── schemas/v0.4.0/                        # [M1] JSON Schemas executáveis (congelamento só pós-testes)
│   ├── src/thoth_adapter/                     # [M5] Componente independente do neural + testes próprios
│   └── src/thoth_runtime/                     # [M1/M5] models_pydantic.py, errors.py, orchestrator.py, audit_logger.py, replay.py
├── 10_CHECKPOINTS_RELEASES/                   # staging/ e releases/ (promoção somente pós-M6)
├── 11_DOCUMENTATION/                          # Roadmaps e manuais
└── 12_BACKUPS/                                # Backups SQLite WAL testados + manifestos SHA-256
```

---

## 4. Próxima Ação Obrigatória

Aguardar a **nova auditoria independente** sobre `_WORKCOPY_MISSAO_01_REV4/` e a **aprovação formal da matriz `M0` (`D-007` a `D-022`)** pelo responsável antes de iniciar `M1`, `M2-B`, `M2-A` ou desbloquear `M3`.
