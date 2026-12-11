# THOTH_IMPLEMENTATION_ROADMAP_v0.2 — Plano de Implementação Revisado (Alinhado às Seções 11 e 13 do Parecer)

**Projeto:** THOTH.ai  
**Versão:** 0.2 (Proposta revisada pós-Parecer Independente v0.1 — **nenhum código implementado nesta etapa; aguarda nova auditoria independente**)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV2/THOTH_IMPLEMENTATION_ROADMAP_v0.2.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/THOTH_IMPLEMENTATION_ROADMAP_v0.1.md` `(FATO DA PASTA)`

---

## 1. Registro de Alterações (`v0.1` → `v0.2`)

- **Sequência de marcos alinhada integralmente às Seções 11 e 13 do Parecer:** `M2-B` reduzido ao núcleo cognitivo positivo mínimo em CPU (adiando revisão derrotável/AGM/Dung para v0.2); `M2-A` desacoplado de dados reais (smoke sintético `A-Nano` + profiling T4); `M3` dedicado ao piloto curto de **1M–5M tokens** somente após `D-008`/`D-019`; `M4` decide se `A-Small` é justificável com base nas medições reais de `M3`.
- **Adaptador Estruturado promovido a pacote/módulo próprio (`thoth_adapter`)** dentro de `09_INTEGRATION_RUNTIME/src/thoth_adapter/`, removendo-o de `02_NEURAL_MODEL` (§8.5).
- **Adicionados módulos de conformidade exigidos pelo Parecer:** teste automatizado de contagem de parâmetros (`02_NEURAL_MODEL/tests/`), teste de elegibilidade `SDPA` (`06_TRAINING/scripts/`), backup seguro SQLite WAL (`04_MEMORY/src/thoth_memory/backup_wal.py`), *property-based testing* (`03_COGNITIVE_ARCHITECTURE/tests/test_properties.py`) e verificação autenticada na `MemoryWritePolicy` (`04_MEMORY/src/thoth_memory/write_policy.py`).
- **Removido qualquer código executável** desta revisão (regra 7: não implementar código nesta etapa; aguardar nova auditoria independente).

---

## 2. Sequência de Marcos Revisada (`M0` a `M6` — Seção 11 do Parecer) `(PROPOSTA)`

```mermaid
flowchart LR
    M0["M0: Nova Auditoria + Aprovação Escopo/Decisões (Zero Download)"]
    M1["M1: Repo Limpo + Deps Fixadas + Contratos 0.2.0 + Testes Unitários"]
    M2B["M2-B (CPU): Núcleo Cognitivo Positivo Mínimo + SQLite WAL (EXP-C1..C9)"]
    M2A["M2-A (T4/CPU): A-Nano Sintético + Count Test + Overfit + Profiling SDPA/T4"]
    M3["M3 (Pós D-008/D-019): Corpus por Item + Piloto 1M-5M Tokens + Medições Reais"]
    M4["M4: Decisão Empírica de Escala (A-Small?) + Ablação Mesmo Backbone (EXP-N8)"]
    M5["M5: Integração c/ Adaptador Separado + Quarentena + Replay EXP-I5a/I5b"]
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

### 2.1 Detalhamento dos Marcos e Portões de Aprovação

| Marco | Escopo Exato (Alinhado ao Parecer §11 e §13) | Pré-Requisitos | Critério Objetivo de Conclusão | Bloqueio / Aprovação |
|---|---|---|---|---|
| **M0 — Auditoria e Decisões** | Submeter `_WORKCOPY_MISSAO_01_REV2/` a nova auditoria independente; registrar aprovação/rejeição formal do responsável sobre `D-007`–`D-022`; verificar quota real do Drive. **Zero download de dados; zero código.** | Revisão v0.2 entregue | Ata de decisões `M0` assinada pelo responsável; escopo de `M1`/`M2` aprovado. | **Obrigatório (inclui `D-019` antes de `M3`)** |
| **M1 — Fundação de Repositório e Contratos `0.2.0`** | Configurar `pyproject.toml` (mapeando `package-dir` às 13 pastas oficiais intactas), dependências com versões fixadas (`lock`), `THIRD_PARTY_LICENSES.md`, schemas `0.2.0` (com placeholders proibidos em produção, `UNDERCUTS` alvo, `extensions` testado) e testes unitários de contrato. | M0 | `pytest` de contratos 100% verde, incluindo teste cruzado produtor `0.2.1` → consumidor `0.2.0` (`extensions`). | Revisão de schemas `0.2.0` |
| **M2-B — Núcleo Cognitivo Mínimo (CPU)** | Implementar `Source`, `Claim` (`raw_fde_value`/`quarantine_state`/`decision_status` separados), `Evidence` (`target_evidence_id`/`target_justification_id`), `Conflict` (`OPEN`/`RESOLVED_BY_INVALIDATION`), **regras positivas explícitas**, algoritmo positivo de ponto fixo, proveniência, abstenção, SQLite local com backup WAL testado (`Connection.backup()`), baselines `B1a/B1b/B2/B3` e `EXP-C1`–`EXP-C9` (incluindo *property-based testing*). **Adiar `OUT-premises`, `P-REV-01`, AGM e Dung para v0.2 formal.** | M1 | 100% aprovação em `EXP-C1`–`EXP-C9` (incluindo `EXP-C8b` restauração WAL e `EXP-C9` Hypothesis) em CPU pura. | **Portão `Cognitive v0.1` (mínimo positivo)** |
| **M2-A — Smoke Neural `A-Nano` Sintético e Profiling T4** | Implementar `ThothGPTModern` (`A-Nano-Subword` / `A-Nano-Byte`), `test_param_counts()`, `EXP-N1` (init aleatório), `EXP-N2` (overfit sintético), `EXP-N6` (FP16 vs. FP32) e `EXP-N7` (**teste forçado de `SDPA` na T4** + medição real de VRAM, CPU RAM e `tokens/s` em 100–500 passos). **Nenhum corpus real ingerido.** | M1 | Contagem exata validada por teste; 0 `NaN`; overfit sintético aprovado; relatório real de `SDPA`/VRAM/RAM/throughput na T4 salvo. | **Validação empírica da T4 antes de dados reais** |
| **M3 — Corpus Licenciado e Piloto Curto (1M–5M Tokens)** | **Somente após aprovação formal de `D-008` e `D-019`:** registrar licenças por item, protocolo LGPD, deduplicação, split congelado por documento, tokenizador no `train` split e executar piloto curto de **1M–5M tokens** (`EXP-N3`, `EXP-N4`), validando extrapolação de tempo em uma 2ª duração. | M2-A + **Aprovação `D-008` e `D-019`** | Manifesto por item aprovado; 0% vazamento documental; validação supera unigrama; retomada de checkpoint no Drive verificada; tempo real medido. | **Portão jurídico/dados (`D-008` + `D-019`)** |
| **M4 — Decisão de Escala (`A-Small`?) e Ablação Justa** | Com base nas medições de `M3`, decidir se `A-Small` (31,99M) é justificável; rodar ablação de mesmo backbone (`EXP-N8`: `A-Nano-Subword` vs. `A-Nano-Byte`, ambos 10,62M não-emb) e avaliação única no split de teste congelado (`EXP-N5`). | M3 | Decisão documentada sobre escala; `EXP-N5` e `EXP-N8` concluídos sem reajuste pós-teste. | **Aprovação de escala e checkpoint candidato** |
| **M5 — Integração Controlada com Adaptador Separado** | Implementar `thoth_adapter` (componente separado, versão e testes próprios), `Orchestrator` e `MemoryWritePolicy` autenticada; executar `EXP-I1` (quarentena + anti-spoofing), `EXP-I2`, `EXP-I3`, `EXP-I4`, **`EXP-I5a` (replay cognitivo)** e **`EXP-I5b` (reprodução neural)**. | M2-B + M4 *(ou M2-B + M2-A para teste de integração preliminar sem corpus)* | 0% bypass de quarentena/autenticação; 100% replay cognitivo determinístico (`EXP-I5a`); hardware neural documentado (`EXP-I5b`). | **Portão `Integrated v0.1`** |
| **M6 — Auditoria Independente Pré-Release** | Auditoria externa/independente completa de código, hashes, licenças, testes, limitações e relatórios antes de qualquer promoção para `10_CHECKPOINTS_RELEASES/releases/`. | M5 | Parecer de auditoria sem bloqueadores abertos; aprovação explícita do responsável. | **Obrigatório antes de qualquer release** |

---

## 3. Árvore de Diretórios Planejada (Compatível com as 13 Pastas Oficiais — NÃO CRIADA AINDA) `(PROPOSTA)`

Todas as 13 pastas oficiais (`00_FOUNDATION` a `12_BACKUPS`) são preservadas intactas. O mapeamento Python via `pyproject.toml` (`package-dir`) evita erros de import em pastas numeradas, agora separando explicitamente `thoth_adapter`:

```text
Thoth.ai/                                      # (NENHUM arquivo de código criado nesta etapa)
├── pyproject.toml                             # [M1] Mapeia thoth_neural, thoth_cognitive, thoth_memory, thoth_adapter, thoth_runtime
├── LICENSE                                    # [M0/M3] Somente após decisão D-019
├── THIRD_PARTY_LICENSES.md                    # [M1] Registro de bibliotecas e licenças
├── 00_FOUNDATION/                             # [INTACTA] Docs v0.1 originais + specs/decisões após aprovação formal
├── 01_RESEARCH/                               # Auditorias e bibliografia verificada
├── 02_NEURAL_MODEL/
│   └── src/thoth_neural/                      # [M2-A] config.py, layers.py, model.py, tokenizer.py, inference.py (PURO — sem adaptador!)
│   └── tests/                                 # [M2-A] test_param_counts.py, test_init_audit.py, test_causal_mask.py, test_sdpa.py
├── 03_COGNITIVE_ARCHITECTURE/
│   └── src/thoth_cognitive/                   # [M2-B] entities.py, fde_semantics.py, positive_rules.py, positive_graph.py, query_decision.py, baselines.py
│   └── tests/                                 # [M2-B] test_exp_c1_c8.py, test_properties.py (EXP-C9 Hypothesis)
├── 04_MEMORY/
│   ├── procedural/                            # [M2-B] positive_rules_v0.1.yaml, write_policy_v0.1.yaml, episodic_privacy_policy.yaml (read-only)
│   └── src/thoth_memory/                      # [M2-B] schema.sql, working_memory.py, episodic_store.py, semantic_store.py, backup_wal.py, write_policy.py
│   └── tests/                                 # [M2-B] test_wal_backup.py, test_rollback_epochs.py, test_auth_write_policy.py
├── 05_DATASETS/                               # [BLOQUEADA até M3 pós D-008 + D-019] manifests/, scripts/, raw/, processed/, splits/, tokenized/
├── 06_TRAINING/                               # [M2-A/M3] configs/, scripts/ (train.py, profile_t4.py, checkpoint_io.py), notebooks/ (thin runners)
├── 07_EXPERIMENTS/                            # Protocolos e logs imutáveis por run (EXP-N*, EXP-C*, EXP-I*)
├── 08_EVALUATION/                             # Scripts de avaliação congelada e relatórios comparativos
├── 09_INTEGRATION_RUNTIME/
│   ├── src/thoth_adapter/                     # [M5] Componente SEPARADO do neural: parser determinístico + testes próprios (§8.5)
│   └── src/thoth_runtime/                     # [M1/M5] schemas_v020.py, errors.py, orchestrator.py, audit_logger.py, replay.py (EXP-I5a/I5b)
├── 10_CHECKPOINTS_RELEASES/                   # staging/ e releases/ (promoção somente pós-M6)
├── 11_DOCUMENTATION/                          # Roadmaps e manuais operacionais
└── 12_BACKUPS/                                # Backups SQLite WAL verificados (Connection.backup) + manifestos SHA-256
```

---

## 4. Próxima Ação Imediata (Pós-Entrega desta Revisão)

1. **Aguardar nova auditoria independente** sobre `_WORKCOPY_MISSAO_01_REV2/` (nenhum código será implementado e nenhum dado será baixado antes dessa auditoria e da aprovação explícita em `M0`).
2. **Somente após aprovação em `M0`:** iniciar a menor entrega verificável recomendada na Seção 13 do Parecer (`M1` → `M2-B` mínimo positivo em CPU em paralelo com `M2-A` `A-Nano` sintético + profiling T4).
