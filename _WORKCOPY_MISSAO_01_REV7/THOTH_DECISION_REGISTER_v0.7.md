# THOTH_DECISION_REGISTER_v0.7 — Registro de Decisões Fundadoras e Matriz Completa M0 (`D-007` a `D-022`)

**Projeto:** THOTH.ai  
**Versão:** 0.7 (Revisão corretiva REV7 pós-`THOTH_INDEPENDENT_AUDIT_REV6.md` — **TODAS as 16 decisões `D-007` a `D-022` permanecem estritamente PENDENTES de decisão explícita do responsável**)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV7/THOTH_DECISION_REGISTER_v0.7.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/` (v0.1), `_WORKCOPY_MISSAO_01_REV2/` (v0.2), `_WORKCOPY_MISSAO_01_REV3/` (v0.3), `_WORKCOPY_MISSAO_01_REV4/` (v0.4), `_WORKCOPY_MISSAO_01_REV5/` (v0.5) e `_WORKCOPY_MISSAO_01_REV6/` (v0.6) `(FATO DA PASTA)`

> **Regras de Governança:**  
> 1. Somente `D-001` a `D-006` constam como decisões registradas na `Carta de Fundação v0.1`.  
> 2. **Todas as 16 propostas `D-007` a `D-022` permanecem estritamente `PENDENTES`.** Nenhum parecer técnico ou revisão documental aprova decisões nem escolhe **`D-019` (licença própria do THOTH.ai — escolha exclusiva do responsável)**.  
> 3. **Gate uniforme `M3` (`M1-R4`):** nenhum corpus pode ser baixado ou ingerido antes da aprovação formal conjunta de **`D-008 + D-019 + D-020`**.  
> 4. **Portão `M0` integral:** `M1`, `M2-A` (sintético), `M2-B` e `M3` permanecem não iniciados até validação independente sem bloqueadores e decisão expressa do responsável.

**Nota REV7:** os fechamentos técnicos `ACH-01` a `ACH-12` e a avaliação das recomendações `REC-01`–`REC-04` atualizam propostas e critérios de verificação planejados; **não** aprovam nenhuma decisão `D-007`–`D-022` nem congelam contratos `0.7.0-draft`.

---

## 1. Decisões Fundadoras Já Registradas (`D-001` a `D-006`) `(FATO DA PASTA)`

| ID | Tema | Registro Original (`Carta de Fundação v0.1`, §11) | Status Formal |
|---|---|---|---|
| **D-001** | Identidade | Projeto independente, raiz própria `Thoth.ai`. | Registrada em v0.1 |
| **D-002** | Objetivo | Modelo neural próprio e arquitetura cognitiva própria integrados. | Registrada em v0.1 |
| **D-003** | Treinamento | Pesos inicializados aleatoriamente; sem pesos pré-treinados externos. | Registrada em v0.1 |
| **D-004** | Proveniência | Nenhum artefato ou resultado de outro projeto incorporado sem revisão e decisão explícitas. | Registrada em v0.1 |
| **D-005** | Infraestrutura | T4 reportada para testes; A100 possibilidade futura; 5 TB no Drive informados *(consulta datada `gdrive readonly quota` em `07/12/2026 17:23` registrou `5.120,0 GB` limite e `2,0 GB` em uso; não reconsultada nas rodadas posteriores; alocação Colab varia por sessão)*. | Registrada em v0.1 |
| **D-006** | Estado científico | Objetivos e especificações iniciais; sem alegação de implementação ou validação executada. | Registrada em v0.1 |

---

## 2. Matriz Completa de Decisões M0 — Cobertura 100% Explícita (`16/16` IDs, TODOS PENDENTES) `(PROPOSTA)`

| Grupo M0 | IDs Explicitamente Mapeados | Marco que Desbloqueia / Bloqueia | Status Formal |
|---|---|---|---|
| **G1 — Licenciamento Próprio** | **`D-019`** | Bloqueia ingestão de corpus (`M3`, em conjunto com `D-008 + D-020`) | **PENDENTE (ESCOLHA EXCLUSIVA DO RESPONSÁVEL)** |
| **G2 — Corpus, Licenças por Item e LGPD** | **`D-008`**, **`D-020`** | Bloqueia `M3` (junto com `D-019`) e conversas reais em `EPISODIC` (`P-EPI-01`) | **PENDENTE (BLOQUEANTE)** |
| **G3 — Núcleo Cognitivo Temporal, Entidades e Memória** | **`D-012`**, **`D-013`**, **`D-014`**, **`D-015`** | Desbloqueia `M2-B` (após validação independente da REV7: `ACH-01`, `ACH-02`, `ACH-04`, `ACH-06`, `ACH-07`, `ACH-08`) | **PENDENTE (REV7 REVISADA; NÃO APROVADA)** |
| **G4 — Contratos Executáveis, `decision_attestation`, Ed25519 e Adaptador** | **`D-016`**, **`D-017`** | Desbloqueia `M1` (schemas `0.7.0` + vetores RFC 8785 + `P-MEM-01`) e `M5` | **PENDENTE (NÃO CONGELADO)** |
| **G5 — Escopo Neural, `A-Nano` Sintético, Tokenização e Profiling T4** | **`D-007`**, **`D-009`**, **`D-010`**, **`D-011`** | Desbloqueia `M2-A` sintético (após `M0` + `M1`) e `EXP-N8` em `M4` (`D-010`) | **PENDENTE (REV7 REVISADA; NÃO APROVADA)** |
| **G6 — Execução Paralela, Checkpoints e Protocolos Experimentais** | **`D-018`**, **`D-021`**, **`D-022`** | Rege sequência `M1`–`M6`, checkpoints Drive e protocolos `EXP-N`/`C`/`I` | **PENDENTE (REV7 REVISADA; NÃO APROVADA)** |

*Verificação de completude (16/16 IDs presentes):* `D-007` (G5), `D-008` (G2), `D-009` (G5), `D-010` (G5), `D-011` (G5), `D-012` (G3), `D-013` (G3), `D-014` (G3), `D-015` (G3), `D-016` (G4), `D-017` (G4), `D-018` (G6), `D-019` (G1), `D-020` (G2), `D-021` (G6), `D-022` (G6). **Zero decisões omitidas.**

---

## 3. Ficha Individual de Decisão do Responsável (`D-007` a `D-022` — TODAS PENDENTES) `(PENDENTE DE VALIDAÇÃO)`

| ID | Grupo M0 | Resumo Consolidado (REV7) | Decisão Expressa do Responsável |
|---|---|---|---|
| **D-007** | G5 | Escopo linguístico PT-BR e tarefa causal pura em `THOTH NEURAL` (sem extração estruturada acoplada). | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-008** | G2 | Bloqueio de download até aprovação conjunta **`D-008 + D-019 + D-020`** (`M1-R4`), verificação de licença por item (`ODC-By`, Carolina `CC BY-NC-SA`, Wikipédia em quarentena, SciELO por artigo, Lei 9.610/98 vs. LGPD) e manifesto aprovado. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-009** | G5 | `Thoth-GPT-Modern`: iniciar apenas com `A-Nano` (`13,77M`, pendente de `test_param_counts`) em dados sintéticos (`M2-A`, após `M0` + `M1`); `A-Small` (`31,99M`) condicionada às medições do piloto `M3` (`M4`). | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-010** | G5 | Comparação controlada de sistemas de tokenização (`EXP-N8`, `M4`): mesmo backbone (`10,62M` não-emb), contexto médio esperado em bytes (`T_byte = round(r * T_sub)`), quantis `min/p10/p50/média/p90/max` e trechos UTF-8 brutos alinhados. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-011** | G5 | Precisão FP16 AMP + `GradScaler` na T4 (`sm_75`), teste forçado de `SDPA`, RAM dinâmica conservadora (`M3-R4`), `MFU_approx` com `N_matmul_total` excluindo `RMSNorm` e `SiLU(x)*y` (`M1-R5`, `REC-01`), convenção causal `6x` documentada e `EXP-N6a`/`N6b` separados. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-012** | G3 | Núcleo Cognitivo Mínimo `M2-B`: `Scope` positivo (`valid_from < valid_to`); **FDE numérico paraconsistente por testemunhas consistentes** (equivalência provada em `<= 2` testemunhas para `E+` e `1` para `E-` afirmativo, `O(n log n + m log m)`, monotonicidade de suportes brutos distinta de revisão — `ACH-01`); **`UNDERCUTS` simplificado** com `claim_id = null` e `Evidence.quarantine_state` (`ACH-02`); racionais canônicos `n/d` com rejeição wire `NON_CANONICAL_RATIONAL` (`B3-R5`, `ACH-11`); `DecisionMaterialTuple` + `ProvenanceTuple` (`PROVENANCE_UNIFORM`/`PROVENANCE_SEGMENTED`, `evidence_state`, `fde_witnesses` — `ACH-04`); **tabela total de precedência de `decision_status`** (`ACH-06`); identificabilidade finita com ordem canônica determinística e contadores observados vs. totais (`ACH-07`); `OR` lógico sem independência presumida (`B6-R5`; `REC-02` adiada p/ v0.2). | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-013** | G3 | Memória 4 camadas em SQLite local (`BEGIN IMMEDIATE`), gênese `0`, `parent_event_seq` FK separado de `prev_global_event_sha256`, `thoth-norm-v1` NFC com anti-colisão de `qualifiers` (`ACH-08`) separado de RFC 8785 JCS conforme com Apêndice B (`S1-R4`), `observed_head` aplicado apenas a operações novas (`ACH-03`), backup WAL testado (`Connection.backup()` / `wal_checkpoint(TRUNCATE)`) e bloqueio de conversas reais em `EPISODIC` até `P-EPI-01`. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-014** | G3 | Modelo canônico: `propkey-v1` sobre JCS estruturado com `QUALIFIER_KEY_COLLISION_AFTER_NORM` (`ACH-08`), retroatividade global de `Source.status` e `RETRACTED_BY_SOURCE` no v0.1, `Scope` único (`valid_from < valid_to`), `Evidence(UNDERCUTS)` com `claim_id = null` e `quarantine_state` próprio (`ACH-02`), e `Evidence`/`Justification` sem `effective_status` escalar. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-015** | G3 | Política de preferência/revisão `P-REV-01` **adiada para iteração v0.2 formal** (junto com `OUT-premises`, `UNDERCUTS` aninhado, `InstantQuery`, `REC-02`, AGM e Dung). | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-016** | G4 | Contratos textuais **`0.7.0-draft`** (não congelados até `M1` + vetores RFC 8785): `semantic_write_permitted == true` e `target_layer` checados antes do ledger (`ACH-03`); replay idempotente com `idempotent_replay=true` antes do head e limpeza de nonces pós-`exp + 5 s` (`REC-03`); TTL HMAC `<= 60 s` e Ed25519 `<= 300 s` em RFC 3339 UTC estrito (`ACH-11`); `used_owner_nonces` restaurado + RFC 8785 JCS + igualdade de todos os campos espelhados + `CROSS_BRANCH_RESTORE_FORBIDDEN` (`ACH-05`); `0 <= target_event_seq < head_event_seq` (`ACH-10`); `P-MEM-01`. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-017** | G4 | Adaptador Estruturado independente (`thoth.adapter`) com contrato, versão, código e testes próprios, completamente separado do `THOTH NEURAL`. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-018** | G6 | Execução sequencial-paralela (`M2-R5`): `M0 -> M1 -> (M2-A e M2-B em paralelo)`. `M3` depende exclusivamente de `M2-A + D-008 + D-019 + D-020`, não de `M2-B`; `M2-B` é pré-requisito de `M5`, que depende também de `M4`. `M0` deve estar concluído antes de `M1` ou de qualquer `M2`. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-019** | G1 | **Licença própria do projeto THOTH.ai (ESCOLHA EXCLUSIVA DO RESPONSÁVEL — BLOQUEANTE PARA `M3` junto com `D-008 + D-020`).** | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` *(especificar licença)* |
| **D-020** | G2 | Governança LGPD/segurança: gate obrigatório de `M3` (junto com `D-008 + D-019`), regex PII apenas camada auxiliar, `P-EPI-01` obrigatória para conversas reais, `write_autonomy_enabled = false` e `PROCEDURAL = READ_ONLY` em v0.1 (`P-MEM-01`). | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-021** | G6 | Governança de checkpoints: salvamento atômico local, cópia verificada por SHA-256 ao Drive, teste de restauração e promoção a `releases/` apenas após auditoria `M6`. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-022** | G6 | Protocolos experimentais calibrados: baselines `B1a/B1b/B2/B3`, teste causal direto (`EXP-N2`), RAM dinâmica explícita + `N_matmul_total` no `EXP-N7` (`ACH-11`, `REC-01`), quantis de bytes (`EXP-N8`), regressões `EXP-C1b`/`C1c`/`C4a`/`C4b`/`C6c`/`C8a`/`C8b`/`C9` cobrindo `ACH-01`–`ACH-12`, `EXP-I1` (**21 cenários adversariais/de replay**), `EXP-I3` (`0.7.1 -> 0.7.0`) e `EXP-I5a`/`I5b`. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
