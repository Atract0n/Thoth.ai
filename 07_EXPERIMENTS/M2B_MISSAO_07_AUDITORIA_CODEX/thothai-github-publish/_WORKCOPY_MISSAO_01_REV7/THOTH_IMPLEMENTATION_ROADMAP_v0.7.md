# THOTH_IMPLEMENTATION_ROADMAP_v0.7 — Plano de Implementação Revisado (REV7)

**Projeto:** THOTH.ai  
**Versão:** 0.7 (Revisão corretiva REV7 pós-`THOTH_INDEPENDENT_AUDIT_REV6.md` — **zero código, zero schemas executáveis, zero datasets e zero treinamento; aguarda validação independente pelo ChatGPT e decisão expressa do responsável em `M0`**)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV7/THOTH_IMPLEMENTATION_ROADMAP_v0.7.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/` (v0.1), `_WORKCOPY_MISSAO_01_REV2/` (v0.2), `_WORKCOPY_MISSAO_01_REV3/` (v0.3), `_WORKCOPY_MISSAO_01_REV4/` (v0.4), `_WORKCOPY_MISSAO_01_REV5/` (v0.5) e `_WORKCOPY_MISSAO_01_REV6/` (v0.6) `(FATO DA PASTA)`

---

## 1. Registro de Alterações REV7 (`v0.6` → `v0.7`)

- **Contratos e congelamento em `M1` atualizados para `0.7.0` (`ACH-03`, `ACH-05`, `ACH-08`, `ACH-09`, `ACH-10`, `ACH-11`):** schemas executáveis `0.7.0`, testes produtor/consumidor `0.7.1 -> 0.7.0`, anti-colisão `QUALIFIER_KEY_COLLISION_AFTER_NORM`, `NON_CANONICAL_RATIONAL`, `semantic_write_permitted == true` e `target_layer` antes do ledger, `used_owner_nonces` explícito, igualdade de todos os campos espelhados no Ed25519, `CROSS_BRANCH_RESTORE_FORBIDDEN`, `0 <= target_event_seq < head_event_seq` e RFC 3339 UTC estrito.
- **Módulos de `M2-B` atualizados para `ACH-01`, `ACH-02`, `ACH-04`, `ACH-06`, `ACH-07`:** `witness_fde_1d.py` (equivalência em até 2 testemunhas, `sweep-line O(n log n + m log m)`, `fde_witnesses`), `undercut_projection.py` (`claim_id = null` + `Evidence.quarantine_state`), `material_aggregation.py` (`DecisionMaterialTuple + ProvenanceTuple`, `PROVENANCE_UNIFORM`/`PROVENANCE_SEGMENTED`, tabela total `decision_status`) e `identifiability.py` (enumeração canônica determinística + contadores observados vs. totais).
- **Mapa de diretórios atualizado (`ACH-09`, `REC-04`):** `01_RESEARCH/` reflete o estado real do Drive (6 pareceres/auditorias no Snapshot S4: 5 Google Docs do ChatGPT + `THOTH_INDEPENDENT_AUDIT_REV6.md`) e `09_INTEGRATION_RUNTIME/schemas/v0.7.0/`.
- **Dependências `M0`–`M6` preservadas integralmente (`M2-R5` validado):** `M2-A` e `M2-B` em paralelo após `M1`; `M3` depende somente de `M2-A + D-008 + D-019 + D-020`; `M5` depende estritamente de `M2-B + M4` (com `EXP-I1` cobrindo 21 cenários).

---

## 2. Sequência de Marcos (`M0` a `M6`) `(PROPOSTA)`

```mermaid
flowchart LR
    M0["M0: Auditoria REV7 + Decisões Expressas D-007..D-022 (Zero Código / Zero Dados)"]
    M1["M1: Repo + JSON Schemas 0.7.0 + RFC 8785 Vetores + HMAC/Ed25519 + P-MEM-01 -> Congelar Contratos"]
    M2B["M2-B (CPU): Núcleo Positivo Temporal (ACH-01..ACH-12, Testemunhas 1D O(n log n + m log m), SQLite WAL, EXP-C1a..C9)"]
    M2A["M2-A (T4/CPU): A-Nano Sintético + Count Test + Teste Causal Direto + EXP-N6a + EXP-N7 (RAM Conservadora + MFU N_matmul_total)"]
    M3["M3 (BLOQUEADO até D-008 + D-019 + D-020): Corpus por Item + Piloto 1M-5M Tokens (EXP-N3, N4, N6b)"]
    M4["M4: Decisão Empírica (A-Small?) + EXP-N8 (Quantis Bytes) + Teste Congelado EXP-N5"]
    M5["M5: Integração com thoth_adapter + EXP-I1 (21 cenários adversariais/de replay) + Replay EXP-I5a/I5b"]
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

**Dependências normativas de `D-018` (`M2-R5`):** `M0` e `M1` concluídos; `M2-A` e `M2-B` executam em paralelo; `M3` depende somente de `M2-A` e da aprovação conjunta `D-008 + D-019 + D-020`; `M2-B` não bloqueia `M3`, mas é obrigatório para `M5`; `M5` depende exclusivamente de `M2-B + M4`.

### 2.1 Critérios de Conclusão e Portões por Marco

| Marco | Entregas Planejadas (NÃO Implementadas Ainda) | Pré-Requisitos | Critério Objetivo de Conclusão | Portão Humano |
|---|---|---|---|---|
| **M0 — Auditoria REV7 e Matriz `D-007`–`D-022`** | Submeter `_WORKCOPY_MISSAO_01_REV7/` a auditoria independente; registrar decisão expressa do responsável sobre todos os 16 IDs `D-007` a `D-022` (`G1`–`G6`). **Zero código; zero dados.** | REV7 sincronizada no Drive | Parecer sem bloqueadores formais abertos + ata `D-007`–`D-022` aprovada pelo responsável. | **Obrigatório (`D-019` exclusiva do responsável)** |
| **M1 — Base de Código, Vetores RFC 8785 e Contratos Executáveis** | Criar `pyproject.toml` (`package-dir` preservando as 13 pastas oficiais), lock de deps, `THIRD_PARTY_LICENSES.md`, **JSON Schemas executáveis `0.7.0`**, Pydantic v2, `thoth_norm_v1.py` (NFC + anti-colisão `qualifiers`), biblioteca **RFC 8785 (JCS)** conforme + `test_jcs_rfc8785_vectors.py`, `attestation.py` (HMAC-SHA256 + `semantic_write_permitted` pré-ledger + `0 < TTL <= 60s` + ledger antes do head + `idempotency_ledger`/`used_attestation_nonces`), `owner_auth_ed25519.py` + `used_owner_nonces` + `owner_public_keys.json` (todos os campos espelhados + `0 <= target < head`), `write_policy_v0.1.yaml` (`P-MEM-01`) e testes produtor/consumidor (`0.7.1 -> 0.7.0`). | `M0` (`G4`, `G6`) | 100% vetores RFC 8785 Apêndice B, testes de contrato/compatibilidade e testes de segurança verdes — **somente aqui `0.7.0` é congelado**. | Congelamento formal de `0.7.0` |
| **M2-B — Núcleo Cognitivo Positivo Temporal (CPU)** | Implementar `Scope`, `propkey-v1` (anti-colisão `qualifiers`), `PropositionSlice`, `DecisionMaterialTuple` + `ProvenanceTuple` (`PROVENANCE_UNIFORM`/`PROVENANCE_SEGMENTED`), `witness_fde_1d` (`<= 2` testemunhas, `O(n log n + m log m)`, tabela total `decision_status`), `UNDERCUTS` simplificado (`claim_id=null` + `Evidence.quarantine_state`), `Fraction` canônico `n/d`, `U_ev`/`U_just` (`AND`/`OR` lógico), identificabilidade finita canônica (contadores observados vs. totais), SQLite local `BEGIN IMMEDIATE`, backup WAL e `EXP-C1a`–`EXP-C9`. | `M1` + `M0` (`G3`) | 100% aprovação em `EXP-C1a`–`EXP-C9` em CPU pura. | **Portão `Cognitive v0.1`** |
| **M2-A — Smoke Sintético `A-Nano` e Profiling T4** | Implementar `ThothGPTModern` (`A-Nano-Subword`/`A-Nano-Byte` puros), `test_param_counts()`, `EXP-N1`, `EXP-N2`, `EXP-N6a` e `EXP-N7` com `N_rmsnorm`, `N_other_non_matmul_trainable`, `N_matmul_total`, RAM dinâmica conservadora e convenção `MFU_approx` (`REC-01`). **Zero corpus real.** | `M1` + `M0` (`G5`) | Contagem exata, máscara causal provada diretamente, overfit sintético, 0 `NaN`, profiling T4 real salvo. | **Validação empírica T4 antes de dados reais** |
| **M3 — Corpus Licenciado e Piloto 1M–5M Tokens** | **BLOQUEADO até `M2-A` + aprovação conjunta `D-008 + D-019 + D-020`:** licenças por item, protocolo LGPD, deduplicação, split congelado por documento, tokenizador no `train` split, piloto 1M–5M tokens (`EXP-N3`, `EXP-N4`, `EXP-N6b`) e validação em 2ª duração. | `M2-A` + **Aprovação `D-008 + D-019 + D-020`** | Manifesto por item aprovado; 0% vazamento documental; validação supera unigrama; retomada Drive verificada; estabilidade FP16 confirmada. | **Portão jurídico/dados (`D-008 + D-019 + D-020`)** |
| **M4 — Decisão de Escala e `EXP-N8`** | Decidir empiricamente se `A-Small` (`31,99M`) é justificável; executar `EXP-N8` (quantis de bytes + trechos UTF-8 alinhados + 3 seeds) e avaliação única `EXP-N5` no teste congelado. | `M3` | Decisão empírica documentada; `EXP-N5` e `EXP-N8` concluídos sem tuning pós-teste. | Aprovação de escala e checkpoint candidato |
| **M5 — Integração Controlada** | Implementar `thoth_adapter` separado, `Orchestrator` e integração completa com `P-MEM-01`; executar `EXP-I1` (**21 cenários adversariais/de replay**), `EXP-I2`–`EXP-I4`, `EXP-I5a` e `EXP-I5b`. | `M2-B` + `M4` | 0% bypass de quarentena/attestation/Ed25519; 100% replay cognitivo bit-a-bit (`EXP-I5a`); hardware neural registrado (`EXP-I5b`). | **Portão `Integrated v0.1`** |
| **M6 — Auditoria Independente Pré-Release** | Auditoria independente completa de código, testes, licenças, hashes, logs e limites antes de qualquer promoção para `10_CHECKPOINTS_RELEASES/releases/`. | `M5` | Parecer sem bloqueadores abertos + aprovação explícita do responsável. | **Obrigatório pré-release** |

---

## 3. Mapa de Módulos Planejado (Compatível com as 13 Pastas Oficiais — ZERO Código Criado Nesta Etapa)

```text
Thoth.ai/                                      # (Nenhum código ou schema executável criado nesta etapa)
├── pyproject.toml                             # [M1] package-dir preservando as 13 pastas oficiais intactas
├── LICENSE                                    # [M0/M3] Somente após decisão exclusiva D-019
├── THIRD_PARTY_LICENSES.md                    # [M1] Inclui lib RFC 8785 e cryptography/Ed25519 com licenças
├── 00_FOUNDATION/                             # [INTACTA] 3 documentos fundadores
├── 01_RESEARCH/                               # [INTACTA] 6 pareceres/auditorias independentes no Drive S4
├── 02_NEURAL_MODEL/
│   ├── src/thoth_neural/                      # [M2-A] config.py, layers.py, model.py, tokenizer.py, inference.py (PURO)
│   └── tests/                                 # [M2-A] test_param_counts.py, test_init_audit.py, test_causal_mask.py, test_sdpa.py
├── 03_COGNITIVE_ARCHITECTURE/
│   ├── src/thoth_cognitive/                   # [M2-B] scope.py, propkey_v1.py, entities.py, rational_intervals.py,
│   │                                          #        witness_fde_1d.py, temporal_slicer.py, domain_fde_bridge.py,
│   │                                          #        undercut_projection.py, justification_projection.py,
│   │                                          #        material_aggregation.py (DecisionMaterialTuple + ProvenanceTuple),
│   │                                          #        decision_status_table.py, identifiability.py, positive_graph.py, baselines.py
│   └── tests/                                 # [M2-B] test_exp_c1_c8.py, test_properties.py (EXP-C9 Hypothesis)
├── 04_MEMORY/
│   ├── procedural/                            # [M1/M2-B] positive_rules_v0.1.yaml, write_policy_v0.1.yaml (P-MEM-01),
│   │                                          #           owner_public_keys.json (Ed25519 READ_ONLY), episodic_privacy_policy.yaml
│   ├── src/thoth_memory/                      # [M1/M2-B] schema.sql (genesis 0, FK, idempotency + attestation/owner nonces),
│   │                                          #           thoth_norm_v1.py, rfc8785_jcs.py, attestation.py, owner_auth_ed25519.py,
│   │                                          #           write_policy.py, dag_rollback.py, backup_wal.py,
│   │                                          #           working_memory.py, episodic_store.py, semantic_store.py
│   └── tests/                                 # [M1/M2-B] test_jcs_rfc8785_vectors.py, test_attestation_security.py,
│                                              #           test_owner_ed25519.py, test_dag_concurrency.py, test_wal_backup.py
├── 05_DATASETS/                               # [BLOQUEADA até M3 pós M2-A + D-008 + D-019 + D-020]
├── 06_TRAINING/                               # [M2-A/M3] configs/, scripts/ (train.py, profile_t4.py, checkpoint_io.py)
├── 07_EXPERIMENTS/                            # Protocolos e logs imutáveis por run
├── 08_EVALUATION/                             # Avaliação congelada e relatórios comparativos
├── 09_INTEGRATION_RUNTIME/
│   ├── schemas/v0.7.0/                        # [M1] JSON Schemas executáveis (congelamento só pós-testes)
│   ├── src/thoth_adapter/                     # [M5] Componente independente do neural + testes próprios
│   └── src/thoth_runtime/                     # [M1/M5] models_pydantic.py, errors.py, orchestrator.py, audit_logger.py, replay.py
├── 10_CHECKPOINTS_RELEASES/                   # staging/ e releases/ (promoção somente pós-M6)
├── 11_DOCUMENTATION/                          # Roadmaps e manuais
└── 12_BACKUPS/                                # Backups SQLite WAL testados + manifestos SHA-256
```

---

## 4. Próxima Ação Obrigatória

Submeter `_WORKCOPY_MISSAO_01_REV7/` à validação independente pelo ChatGPT. Somente após parecer sem bloqueadores formais **e** decisão expressa do responsável sobre todos os 16 itens `D-007` a `D-022` em `M0` poderá ser considerado o início de `M1`.
