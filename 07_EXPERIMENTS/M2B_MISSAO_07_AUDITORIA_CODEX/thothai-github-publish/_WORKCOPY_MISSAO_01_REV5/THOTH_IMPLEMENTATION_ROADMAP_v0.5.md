# THOTH_IMPLEMENTATION_ROADMAP_v0.5 — Plano de Implementação Revisado (REV5)

**Projeto:** THOTH.ai  
**Versão:** 0.5 (Revisão REV5 pós-Auditoria Independente da REV4 — **zero código, zero schemas executáveis, zero datasets e zero treinamento; aguarda nova auditoria independente e aprovação formal de `M0`**)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV5/THOTH_IMPLEMENTATION_ROADMAP_v0.5.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/` (v0.1), `_WORKCOPY_MISSAO_01_REV2/` (v0.2), `_WORKCOPY_MISSAO_01_REV3/` (v0.3) e `_WORKCOPY_MISSAO_01_REV4/` (v0.4) `(FATO DA PASTA)`

---

## 1. Registro de Alterações (`v0.4` → `v0.5` / REV5)

- **Portão `M1` reforçado (`S1-R4`, `S2-R4`, `S3-R4`):** congelamento de `0.5.0` condicionado à aprovação de **vetores oficiais RFC 8785 Apêndice B + independentes** (`test_jcs_rfc8785_vectors.py`), testes de `0 < TTL <= 60s`, `observed_head_event_seq` obrigatório (`409`), assinatura Ed25519 offline (`owner_public_keys.json`), `idempotency_ledger` + `used_attestation_nonces` e testes produtor/consumidor de JSON Schemas executáveis.
- **Portão `M2-A` estrito (§7 da Auditoria REV4):** explicitado que `M2-A` sintético depende de `M0` concluído, `M1` aprovado e autorização expressa `G5` — não inicia antes da auditoria REV5.
- **Portão `M3` unificado (`M1-R4`):** gate uniforme **`D-008 + D-019 + D-020`** idêntico em todos os documentos irmãos.
- **Módulos de `M2-B` atualizados para `B1-R4`–`B7-R4`:** incluídos `propkey_v1.py`, `rational_intervals.py` (`fractions.Fraction` + `U_pred` + 6 estados), `justification_projection.py` (`U_just(j, S)` + AND/OR), `material_aggregation.py` (`MaterialTuple`), e `owner_auth_ed25519.py`.

---

## 2. Sequência de Marcos (`M0` a `M6`) `(PROPOSTA)`

```mermaid
flowchart LR
    M0["M0: Auditoria REV5 + Decisões Expressas D-007..D-022 (Zero Código / Zero Dados)"]
    M1["M1: Repo + JSON Schemas 0.5.0 + RFC 8785 Vetores + HMAC/Ed25519 + P-MEM-01 -> Congelar Contratos"]
    M2B["M2-B (CPU): Núcleo Positivo Temporal (B1-R4..B7-R4, SQLite BEGIN IMMEDIATE + WAL, EXP-C1a..C9)"]
    M2A["M2-A (T4/CPU): A-Nano Sintético + Count Test + Teste Causal Direto + EXP-N6a + EXP-N7 (RAM Conservadora + FLOPs Único)"]
    M3["M3 (BLOQUEADO até D-008 + D-019 + D-020): Corpus por Item + Piloto 1M-5M Tokens (EXP-N3, N4, N6b)"]
    M4["M4: Decisão Empírica (A-Small?) + EXP-N8 (Quantis Bytes) + Teste Congelado EXP-N5"]
    M5["M5: Integração com thoth_adapter + EXP-I1 (12 cenários S1/S2/S3) + Replay EXP-I5a/I5b"]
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
| **M0 — Auditoria REV5 e Matriz `D-007`–`D-022`** | Submeter `_WORKCOPY_MISSAO_01_REV5/` a nova auditoria independente; registrar decisão expressa do responsável sobre todos os 16 IDs `D-007` a `D-022` (`G1`–`G6`). **Zero código; zero dados.** | REV5 sincronizada no Drive | Parecer sem bloqueadores formais abertos + ata `D-007`–`D-022` aprovada pelo responsável. | **Obrigatório (`D-019` exclusiva do responsável)** |
| **M1 — Base de Código, Vetores RFC 8785 e Contratos Executáveis** | Criar `pyproject.toml` (`package-dir` preservando as 13 pastas oficiais), lock de deps, `THIRD_PARTY_LICENSES.md`, **JSON Schemas executáveis `0.5.0`**, Pydantic v2, `thoth_norm_v1.py` (NFC separado), biblioteca **RFC 8785 (JCS)** conforme + **`test_jcs_rfc8785_vectors.py`**, `attestation.py` (HMAC-SHA256 + `0 < TTL <= 60s` + `observed_head` + `idempotency_ledger`/`used_attestation_nonces`), `owner_auth_ed25519.py` + `owner_public_keys.json`, `write_policy_v0.1.yaml` (`P-MEM-01`) e testes produtor/consumidor (`0.5.1 -> 0.5.0`). | M0 (`G4`, `G6`) | 100% vetores RFC 8785 Apêndice B, testes de contrato/compatibilidade e testes de segurança verdes — **somente aqui `0.5.0` é congelado**. | Congelamento formal de `0.5.0` |
| **M2-B — Núcleo Cognitivo Positivo Temporal (CPU)** | Implementar `Scope` (`valid_from < valid_to`), `propkey-v1`, `PropositionSlice`, `MaterialTuple`, `U_ev(e, S)` e `U_just(j, S)` (AND/OR), tabela `stance x polarity` + quarentena de `Claim`, `Feasible(S)` exato em `Fraction` com `U_pred` e 6 estados, identificabilidade sobre `H_cons` completo, SQLite local `BEGIN IMMEDIATE` (gênese `0`, `parent_event_seq` FK, `prev_global_event_sha256`), backup WAL e `EXP-C1a`–`EXP-C9`. | M1 + M0 (`G3`) | 100% aprovação em `EXP-C1a`–`EXP-C9` em CPU pura. | **Portão `Cognitive v0.1`** |
| **M2-A — Smoke Sintético `A-Nano` e Profiling T4** | Implementar `ThothGPTModern` (`A-Nano-Subword`/`A-Nano-Byte` puros), `test_param_counts()`, `EXP-N1`, `EXP-N2` (teste causal direto forward+backward + overfit), `EXP-N6a` (sintético) e `EXP-N7` (`SDPA` forçado, VRAM, RAM dinâmica conservadora usando `ram_available_start_gb - reserve_gb` e `MFU_approx` com `FLOPs_step_total` único). **Zero corpus real.** | M1 + M0 (`G5`) | Contagem exata, máscara causal provada diretamente, overfit sintético, 0 `NaN`, profiling T4 real salvo. | **Validação empírica T4 antes de dados reais** |
| **M3 — Corpus Licenciado e Piloto 1M–5M Tokens** | **BLOQUEADO até aprovação conjunta `D-008 + D-019 + D-020` (`M1-R4`):** licenças por item, protocolo LGPD, deduplicação, split congelado por documento, tokenizador no `train` split, piloto 1M–5M tokens (`EXP-N3`, `EXP-N4`, `EXP-N6b`) e validação em 2ª duração. | M2-A + **Aprovação `D-008 + D-019 + D-020`** | Manifesto por item aprovado; 0% vazamento documental; validação supera unigrama; retomada Drive verificada; estabilidade FP16 confirmada. | **Portão jurídico/dados (`D-008 + D-019 + D-020`)** |
| **M4 — Decisão de Escala e `EXP-N8`** | Decidir empiricamente se `A-Small` (`31,99M`) é justificável; executar `EXP-N8` (quantis de bytes + trechos UTF-8 alinhados + 3 seeds) e avaliação única `EXP-N5` no teste congelado. | M3 | Decisão empírica documentada; `EXP-N5` e `EXP-N8` concluídos sem tuning pós-teste. | Aprovação de escala e checkpoint candidato |
| **M5 — Integração Controlada** | Implementar `thoth_adapter` separado, `Orchestrator` e integração completa com `P-MEM-01`; executar `EXP-I1` (12 cenários de segurança), `EXP-I2`–`EXP-I4`, **`EXP-I5a`** e **`EXP-I5b`**. | M2-B + M4 *(ou M2-B + M2-A preliminar)* | 0% bypass de quarentena/attestation/Ed25519; 100% replay cognitivo bit-a-bit (`EXP-I5a`); hardware neural registrado (`EXP-I5b`). | **Portão `Integrated v0.1`** |
| **M6 — Auditoria Independente Pré-Release** | Auditoria independente completa de código, testes, licenças, hashes, logs e limites antes de qualquer promoção para `10_CHECKPOINTS_RELEASES/releases/`. | M5 | Parecer sem bloqueadores abertos + aprovação explícita do responsável. | **Obrigatório pré-release** |

---

## 3. Mapa de Módulos Planejado (Compatível com as 13 Pastas Oficiais — ZERO Código Criado Nesta Etapa)

```text
Thoth.ai/                                      # (Nenhum código ou schema executável criado nesta etapa)
├── pyproject.toml                             # [M1] package-dir preservando as 13 pastas oficiais intactas
├── LICENSE                                    # [M0/M3] Somente após decisão exclusiva D-019
├── THIRD_PARTY_LICENSES.md                    # [M1] Inclui lib RFC 8785 e cryptography/Ed25519 com licenças
├── 00_FOUNDATION/                             # [INTACTA]
├── 01_RESEARCH/                               # [INTACTA] 4 auditorias independentes no Drive S3
├── 02_NEURAL_MODEL/
│   ├── src/thoth_neural/                      # [M2-A] config.py, layers.py, model.py, tokenizer.py, inference.py (PURO)
│   └── tests/                                 # [M2-A] test_param_counts.py, test_init_audit.py, test_causal_mask.py, test_sdpa.py
├── 03_COGNITIVE_ARCHITECTURE/
│   ├── src/thoth_cognitive/                   # [M2-B] scope.py, propkey_v1.py, entities.py, rational_intervals.py,
│   │                                          #        temporal_slicer.py, domain_fde_bridge.py, undercut_projection.py,
│   │                                          #        justification_projection.py, material_aggregation.py,
│   │                                          #        identifiability.py, positive_graph.py, baselines.py
│   └── tests/                                 # [M2-B] test_exp_c1_c8.py, test_properties.py (EXP-C9 Hypothesis)
├── 04_MEMORY/
│   ├── procedural/                            # [M1/M2-B] positive_rules_v0.1.yaml, write_policy_v0.1.yaml (P-MEM-01),
│   │                                          #           owner_public_keys.json (Ed25519 READ_ONLY), episodic_privacy_policy.yaml
│   ├── src/thoth_memory/                      # [M1/M2-B] schema.sql (genesis 0, FK, idempotency+nonce ledgers), thoth_norm_v1.py,
│   │                                          #           rfc8785_jcs.py, attestation.py, owner_auth_ed25519.py, write_policy.py,
│   │                                          #           dag_rollback.py, backup_wal.py, working_memory.py, episodic_store.py, semantic_store.py
│   └── tests/                                 # [M1/M2-B] test_jcs_rfc8785_vectors.py, test_attestation_security.py, test_owner_ed25519.py,
│                                              #           test_dag_concurrency.py, test_wal_backup.py
├── 05_DATASETS/                               # [BLOQUEADA até M3 pós D-008 + D-019 + D-020]
├── 06_TRAINING/                               # [M2-A/M3] configs/, scripts/ (train.py, profile_t4.py, checkpoint_io.py)
├── 07_EXPERIMENTS/                            # Protocolos e logs imutáveis por run
├── 08_EVALUATION/                             # Avaliação congelada e relatórios comparativos
├── 09_INTEGRATION_RUNTIME/
│   ├── schemas/v0.5.0/                        # [M1] JSON Schemas executáveis (congelamento só pós-testes)
│   ├── src/thoth_adapter/                     # [M5] Componente independente do neural + testes próprios
│   └── src/thoth_runtime/                     # [M1/M5] models_pydantic.py, errors.py, orchestrator.py, audit_logger.py, replay.py
├── 10_CHECKPOINTS_RELEASES/                   # staging/ e releases/ (promoção somente pós-M6)
├── 11_DOCUMENTATION/                          # Roadmaps e manuais
└── 12_BACKUPS/                                # Backups SQLite WAL testados + manifestos SHA-256
```

---

## 4. Próxima Ação Obrigatória

Aguardar a **nova auditoria independente** sobre `_WORKCOPY_MISSAO_01_REV5/`. Somente após parecer sem bloqueadores formais **e** decisão expressa do responsável sobre todos os 16 itens `D-007` a `D-022` em `M0` poderá ser considerado o início de `M1`.
