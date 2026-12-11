# THOTH_IMPLEMENTATION_ROADMAP_v0.7 — Plano de Implementação Revisado (REV7.1)

**Projeto:** THOTH.ai  
**Versão:** 0.7 — revisão cirúrgica **REV7.1** *(evolui `_WORKCOPY_MISSAO_01_REV7/` preservando REV1–REV7 imutáveis; **zero código, zero schemas executáveis, zero datasets, zero treinamento e zero sincronização automática com o Drive**)*  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV7.1/THOTH_IMPLEMENTATION_ROADMAP_v0.7.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/` até `_WORKCOPY_MISSAO_01_REV7/` (REV1–REV7 imutáveis) e todas as 13 pastas oficiais `(FATO DA PASTA)`

---

## 1. Registro de Alterações Cirúrgicas REV7.1 (`REV7` → `REV7.1`)

- **Escopo preservado (`0.7.0-draft`):** nenhuma alteração na arquitetura fundamental, no desenho neural (`THOTH_NEURAL_DESIGN_v0.7.md` preservado byte-a-byte) nem no grafo de dependências `M0`–`M6` (`M2-R5` validado).
- **Ajustes cirúrgicos refletidos em `M1`, `M2-B` e `M5`:** `M1` incorpora `P-MEM-01` §3.1 (`APPEND_CLAIM`, `APPEND_EVIDENCE`, `APPEND_UNDERCUT` com `intrinsic_status == ASSERTED_ACTIVE`, `REV7.1-N3`) e os campos `active_undercutter_ids` / `undercutter_records` (`REV7.1-N2`); `M2-B` incorpora estados fechados de `slot_consistency_status` nos 4 domínios (`REV7.1-N1`) e decomposição celular 1D sem `epsilon` com seleção canônica lexicográfica + cobertura gulosa mínima em `O(n log n + m log m)` (`REV7.1-N4`); `M5` expande `EXP-I1` para 23 cenários; inventário de `01_RESEARCH/` e REV7 sincronizada atualizado para **Snapshot S5** (`REV7.1-N5`).

---

## 2. Sequência de Marcos (`M0` a `M6`) `(PROPOSTA)`

```mermaid
flowchart LR
    M0["M0: Auditoria REV7.1 + Decisões Expressas D-007..D-022 (Zero Código / Zero Dados)"]
    M1["M1: Repo + JSON Schemas 0.7.0 + RFC 8785 Vetores + HMAC/Ed25519 + P-MEM-01 §3.1 -> Congelar Contratos"]
    M2B["M2-B (CPU): Núcleo Positivo Temporal (REV7.1-N1..N4, Células 1D sem epsilon O(n log n + m log m), SQLite WAL, EXP-C1a..C9)"]
    M2A["M2-A (T4/CPU): A-Nano Sintético + Count Test + Teste Causal Direto + EXP-N6a + EXP-N7 (RAM Conservadora + MFU N_matmul_total)"]
    M3["M3 (BLOQUEADO até D-008 + D-019 + D-020): Corpus por Item + Piloto 1M-5M Tokens (EXP-N3, N4, N6b)"]
    M4["M4: Decisão Empírica (A-Small?) + EXP-N8 (Quantis Bytes) + Teste Congelado EXP-N5"]
    M5["M5: Integração com thoth_adapter + EXP-I1 (23 cenários adversariais/de replay) + Replay EXP-I5a/I5b"]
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
| **M0 — Auditoria REV7.1 e Matriz `D-007`–`D-022`** | Após autorização expressa de sincronização de `_WORKCOPY_MISSAO_01_REV7.1/`, submeter à validação independente; registrar decisão expressa do responsável sobre todos os 16 IDs `D-007` a `D-022` (`G1`–`G6`). **Zero código; zero dados.** | REV7.1 revisada e sincronizada após autorização | Parecer sem bloqueadores formais abertos + ata `D-007`–`D-022` aprovada pelo responsável. | **Obrigatório (`D-019` exclusiva do responsável)** |
| **M1 — Base de Código, Vetores RFC 8785 e Contratos Executáveis** | Criar `pyproject.toml`, lock de deps, `THIRD_PARTY_LICENSES.md`, **JSON Schemas executáveis `0.7.0`** (incluindo `active_undercutter_ids` / `undercutter_records`), Pydantic v2, `thoth_norm_v1.py` (NFC + anti-colisão `qualifiers`), biblioteca **RFC 8785 (JCS)** conforme + `test_jcs_rfc8785_vectors.py`, `attestation.py` (HMAC + `semantic_write_permitted` pré-ledger + ledger antes do head), `owner_auth_ed25519.py` + `used_owner_nonces` + `owner_public_keys.json`, `write_policy_v0.1.yaml` (`P-MEM-01` §3.1) e testes produtor/consumidor (`0.7.1 -> 0.7.0`). | `M0` (`G4`, `G6`) | 100% vetores RFC 8785 Apêndice B, testes de contrato/compatibilidade e testes de segurança verdes — **somente aqui `0.7.0` é congelado**. | Congelamento formal de `0.7.0` |
| **M2-B — Núcleo Cognitivo Positivo Temporal (CPU)** | Implementar `Scope`, `propkey-v1`, `PropositionSlice`, `DecisionMaterialTuple` + `ProvenanceTuple` (`active_undercutter_ids`/`undercutter_records`), estados fechados dos 4 domínios (`REV7.1-N1`), `witness_fde_1d` (células 1D sem `epsilon`, heaps `H_L`/`H_R`, cobertura gulosa mínima em `O(n log n + m log m)`, tabela total `decision_status`), `UNDERCUTS` simplificado (`claim_id=null` + `Evidence.quarantine_state`), `Fraction` canônico `n/d`, `U_ev`/`U_just`, identificabilidade finita canônica, SQLite local `BEGIN IMMEDIATE`, backup WAL e `EXP-C1a`–`EXP-C9`. | `M1` + `M0` (`G3`) | 100% aprovação em `EXP-C1a`–`EXP-C9` em CPU pura. | **Portão `Cognitive v0.1`** |
| **M2-A — Smoke Sintético `A-Nano` e Profiling T4** | Implementar `ThothGPTModern` (`A-Nano-Subword`/`A-Nano-Byte` puros), `test_param_counts()`, `EXP-N1`, `EXP-N2`, `EXP-N6a` e `EXP-N7` com `N_rmsnorm`, `N_other_non_matmul_trainable`, `N_matmul_total`, RAM dinâmica conservadora e convenção `MFU_approx` (`REC-01`). **Zero corpus real.** | `M1` + `M0` (`G5`) | Contagem exata, máscara causal provada diretamente, overfit sintético, 0 `NaN`, profiling T4 real salvo. | **Validação empírica T4 antes de dados reais** |
| **M3 — Corpus Licenciado e Piloto 1M–5M Tokens** | **BLOQUEADO até `M2-A` + aprovação conjunta `D-008 + D-019 + D-020`:** licenças por item, protocolo LGPD, deduplicação, split congelado por documento, tokenizador no `train` split, piloto 1M–5M tokens (`EXP-N3`, `EXP-N4`, `EXP-N6b`) e validação em 2ª duração. | `M2-A` + **Aprovação `D-008 + D-019 + D-020`** | Manifesto por item aprovado; 0% vazamento documental; validação supera unigrama; retomada Drive verificada; estabilidade FP16 confirmada. | **Portão jurídico/dados (`D-008 + D-019 + D-020`)** |
| **M4 — Decisão de Escala e `EXP-N8`** | Decidir empiricamente se `A-Small` (`31,99M`) é justificável; executar `EXP-N8` (quantis de bytes + trechos UTF-8 alinhados + 3 seeds) e avaliação única `EXP-N5` no teste congelado. | `M3` | Decisão empírica documentada; `EXP-N5` e `EXP-N8` concluídos sem tuning pós-teste. | Aprovação de escala e checkpoint candidato |
| **M5 — Integração Controlada** | Implementar `thoth_adapter` separado, `Orchestrator` e integração completa com `P-MEM-01` §3.1; executar `EXP-I1` (**23 cenários adversariais/de replay**), `EXP-I2`–`EXP-I4`, `EXP-I5a` e `EXP-I5b`. | `M2-B` + `M4` | 0% bypass de quarentena/attestation/Ed25519; 100% replay cognitivo bit-a-bit (`EXP-I5a`); hardware neural registrado (`EXP-I5b`). | **Portão `Integrated v0.1`** |
| **M6 — Auditoria Independente Pré-Release** | Auditoria independente completa de código, testes, licenças, hashes, logs e limites antes de qualquer promoção para `10_CHECKPOINTS_RELEASES/releases/`. | `M5` | Parecer sem bloqueadores abertos + aprovação explícita do responsável. | **Obrigatório pré-release** |

---

## 3. Mapa de Módulos Planejado (Compatível com as 13 Pastas Oficiais — ZERO Código Criado Nesta Etapa)

```text
Thoth.ai/                                      # (Nenhum código ou schema executável criado nesta etapa)
├── pyproject.toml                             # [M1] package-dir preservando as 13 pastas oficiais intactas
├── LICENSE                                    # [M0/M3] Somente após decisão exclusiva D-019
├── THIRD_PARTY_LICENSES.md                    # [M1] Inclui lib RFC 8785 e cryptography/Ed25519 com licenças
├── 00_FOUNDATION/                             # [INTACTA] 3 documentos fundadores
├── 01_RESEARCH/                               # [INTACTA] 6 pareceres/auditorias independentes no Drive S5
├── 02_NEURAL_MODEL/
│   ├── src/thoth_neural/                      # [M2-A] config.py, layers.py, model.py, tokenizer.py, inference.py (PURO)
│   └── tests/                                 # [M2-A] test_param_counts.py, test_init_audit.py, test_causal_mask.py, test_sdpa.py
├── 03_COGNITIVE_ARCHITECTURE/
│   ├── src/thoth_cognitive/                   # [M2-B] scope.py, propkey_v1.py, entities.py, rational_intervals.py,
│   │                                          #        witness_fde_1d.py (células 1D sem epsilon + heaps H_L/H_R + greedy cover),
│   │                                          #        temporal_slicer.py, domain_fde_bridge.py (4 domínios),
│   │                                          #        undercut_projection.py (claim_id=null + undercutter_records),
│   │                                          #        justification_projection.py, material_aggregation.py,
│   │                                          #        decision_status_table.py, identifiability.py, positive_graph.py, baselines.py
│   └── tests/                                 # [M2-B] test_exp_c1_c8.py, test_properties.py (EXP-C9 Hypothesis)
├── 04_MEMORY/
│   ├── procedural/                            # [M1/M2-B] positive_rules_v0.1.yaml, write_policy_v0.1.yaml (P-MEM-01 §3.1),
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

Aguardar autorização expressa do responsável antes de sincronizar `_WORKCOPY_MISSAO_01_REV7.1/` com o Google Drive ou avançar para auditoria final / deliberação humana de `M0`.
