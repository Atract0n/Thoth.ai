# THOTH_DECISION_REGISTER_v0.5 — Registro de Decisões Fundadoras e Matriz Completa M0 (`D-007` a `D-022`)

**Projeto:** THOTH.ai  
**Versão:** 0.5 (Revisão REV5 pós-Auditoria Independente da REV4 — **TODAS as 16 decisões `D-007` a `D-022` permanecem estritamente PENDENTES de decisão explícita do responsável**)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV5/THOTH_DECISION_REGISTER_v0.5.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/` (v0.1), `_WORKCOPY_MISSAO_01_REV2/` (v0.2), `_WORKCOPY_MISSAO_01_REV3/` (v0.3) e `_WORKCOPY_MISSAO_01_REV4/` (v0.4) `(FATO DA PASTA)`

> **Regras de Governança (§7 da Auditoria REV4):**  
> 1. Somente `D-001` a `D-006` constam como decisões registradas na `Carta de Fundação v0.1`.  
> 2. **Todas as 16 propostas `D-007` a `D-022` permanecem estritamente `PENDENTES`.** Nenhum parecer técnico aprova decisões nem escolhe **`D-019` (licença própria do THOTH.ai — escolha exclusiva do responsável)**.  
> 3. **Gate uniforme `M3` (`M1-R4`):** nenhum corpus pode ser baixado ou ingerido antes da aprovação formal conjunta de **`D-008 + D-019 + D-020`**.  
> 4. **Portão `M0` integral:** `M1`, `M2-A` (sintético), `M2-B` e `M3` permanecem não iniciados até parecer sem bloqueadores formais e decisão expressa do responsável.

---

## 1. Decisões Fundadoras Já Registradas (`D-001` a `D-006`) `(FATO DA PASTA)`

| ID | Tema | Registro Original (`Carta de Fundação v0.1`, §11) | Status Formal |
|---|---|---|---|
| **D-001** | Identidade | Projeto independente, raiz própria `Thoth.ai`. | Registrada em v0.1 |
| **D-002** | Objetivo | Modelo neural próprio e arquitetura cognitiva própria integrados. | Registrada em v0.1 |
| **D-003** | Treinamento | Pesos inicializados aleatoriamente; sem pesos pré-treinados externos. | Registrada em v0.1 |
| **D-004** | Proveniência | Nenhum artefato ou resultado de outro projeto incorporado sem revisão e decisão explícitas. | Registrada em v0.1 |
| **D-005** | Infraestrutura | T4 reportada para testes; A100 possibilidade futura; 5 TB no Drive informados *(consulta datada `gdrive readonly quota` em `07/12/2026 17:23` registrou `5.120,0 GB` limite e `2,0 GB` em uso; não reconsultada nas auditorias REV3/REV4; alocação Colab varia por sessão)*. | Registrada em v0.1 |
| **D-006** | Estado científico | Objetivos e especificações iniciais; sem alegação de implementação ou validação executada. | Registrada em v0.1 |

---

## 2. Matriz Completa de Decisões M0 — Cobertura 100% Explícita (`16/16` IDs, TODOS PENDENTES) `(PROPOSTA)`

| Grupo M0 | IDs Explicitamente Mapeados | Marco que Desbloqueia / Bloqueia | Status Formal |
|---|---|---|---|
| **G1 — Licenciamento Próprio** | **`D-019`** | Bloqueia ingestão de corpus (`M3`, em conjunto com `D-008 + D-020`) | **PENDENTE (ESCOLHA EXCLUSIVA DO RESPONSÁVEL)** |
| **G2 — Corpus, Licenças por Item e LGPD** | **`D-008`**, **`D-020`** | Bloqueia `M3` (junto com `D-019`) e conversas reais em `EPISODIC` (`P-EPI-01`) | **PENDENTE (BLOQUEANTE)** |
| **G3 — Núcleo Cognitivo Temporal, Entidades e Memória** | **`D-012`**, **`D-013`**, **`D-014`**, **`D-015`** | Desbloqueia `M2-B` (após auditoria REV5 de `B1-R4`..`B7-R4` e `S1-R4`) | **PENDENTE (REVISADO REV5)** |
| **G4 — Contratos Executáveis, `decision_attestation`, Ed25519 e Adaptador** | **`D-016`**, **`D-017`** | Desbloqueia `M1` (schemas + vetores RFC 8785 + `P-MEM-01`) e `M5` | **PENDENTE (NÃO CONGELADO)** |
| **G5 — Escopo Neural, `A-Nano` Sintético, Tokenização e Profiling T4** | **`D-007`**, **`D-009`**, **`D-010`**, **`D-011`** | Desbloqueia `M2-A` sintético (após `M0` + `M1`) e `EXP-N8` em `M4` (`D-010`) | **PENDENTE (REVISADO REV5)** |
| **G6 — Execução Paralela, Checkpoints e Protocolos Experimentais** | **`D-018`**, **`D-021`**, **`D-022`** | Rege sequência `M1`–`M6`, checkpoints Drive e protocolos `EXP-N`/`C`/`I` | **PENDENTE (REVISADO REV5)** |

*Verificação de completude (16/16 IDs presentes):* `D-007` (G5), `D-008` (G2), `D-009` (G5), `D-010` (G5), `D-011` (G5), `D-012` (G3), `D-013` (G3), `D-014` (G3), `D-015` (G3), `D-016` (G4), `D-017` (G4), `D-018` (G6), `D-019` (G1), `D-020` (G2), `D-021` (G6), `D-022` (G6). **Zero decisões omitidas.**

---

## 3. Ficha Individual de Decisão do Responsável (`D-007` a `D-022` — TODAS PENDENTES) `(PENDENTE DE VALIDAÇÃO)`

| ID | Grupo M0 | Resumo Consolidado (REV5) | Decisão Expressa do Responsável |
|---|---|---|---|
| **D-007** | G5 | Escopo linguístico PT-BR e tarefa causal pura em `THOTH NEURAL` (sem extração estruturada acoplada). | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-008** | G2 | Bloqueio de download até aprovação conjunta **`D-008 + D-019 + D-020`** (`M1-R4`), verificação de licença por item (`ODC-By`, Carolina `CC BY-NC-SA`, Wikipédia em quarentena, SciELO por artigo, Lei 9.610/98 vs. LGPD) e manifesto aprovado. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-009** | G5 | `Thoth-GPT-Modern`: iniciar apenas com `A-Nano` (`13,77M`, pendente de `test_param_counts`) em dados sintéticos (`M2-A`, após `M0` + `M1`); `A-Small` (`31,99M`) condicionada às medições do piloto `M3` (`M4`). | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-010** | G5 | Comparação controlada de sistemas de tokenização (`EXP-N8`, `M4`): mesmo backbone (`10,62M` não-emb), contexto médio esperado em bytes (`T_byte = round(r * T_sub)`), quantis `min/p10/p50/média/p90/max` e trechos UTF-8 brutos alinhados. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-011** | G5 | Precisão FP16 AMP + `GradScaler` na T4 (`sm_75`), teste forçado de `SDPA`, RAM dinâmica conservadora usando `ram_available_start_gb - reserve_gb` (`M3-R4`), `EXP-N6a`/`N6b` separados e numerador único `FLOPs_step_total` para `MFU_approx` (`M2-R4`). | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-012** | G3 | Núcleo Cognitivo Mínimo `M2-B`: `Scope` estritamente positivo (`valid_from < valid_to`, `B1-R4`), `PropositionSlice` temporal com agregação `MaterialTuple` (`B6-R4`), projeções `U_ev(e,S)` e `U_just(j,S)` com AND/OR (`B3-R4`), tabela normativa `stance x polarity` + `Claim.quarantine_state == NONE` (`B4-R4`), `Feasible(S)` exato em `Fraction` com universo `U_pred` e 6 estados (`B7-R4`), identificabilidade sobre `H_cons` completo (`B2-R4`) e regras estritamente positivas em mundo aberto. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-013** | G3 | Memória 4 camadas em SQLite local (`BEGIN IMMEDIATE`), gênese `0`, `parent_event_seq` FK separado de `prev_global_event_sha256`, **pré-normalização `thoth-norm-v1` NFC separada de RFC 8785 JCS conforme com vetores Apêndice B (`S1-R4`)**, backup WAL testado (`Connection.backup()` / `wal_checkpoint(TRUNCATE)`) e bloqueio de conversas reais em `EPISODIC` até `P-EPI-01`. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-014** | G3 | Modelo canônico: `propkey-v1` sobre JCS estruturado (`B5-R4`), retroatividade global de `Source.status` e `RETRACTED_BY_SOURCE` no v0.1, objeto único `Scope` (`valid_from < valid_to`) em `Claim`, `Evidence`, `Justification` e `ClaimCandidate`, e `Evidence`/`Justification` sem `effective_status` escalar. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-015** | G3 | Política de preferência/revisão `P-REV-01` **adiada para iteração v0.2 formal** (junto com `OUT-premises`, `UNDERCUTS` aninhado, `InstantQuery`, AGM e Dung). | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-016** | G4 | Contratos textuais `0.5.0-draft` (não congelados até `M1` + vetores RFC 8785), protocolo `decision_attestation` com `0 < exp - iat <= 60s`, esquema `idempotency_ledger` + `used_attestation_nonces` com `payload_sha256`, **`observed_head_event_seq` obrigatório e assinado (`409` se obsoleto)**, **Ed25519 offline para `human.owner` rollback** (`S2-R4`, `S3-R4`) e política operacional `P-MEM-01`. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-017** | G4 | Adaptador Estruturado independente (`thoth.adapter`) com contrato, versão, código e testes próprios, completamente separado do `THOTH NEURAL`. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-018** | G6 | Execução sequencial-paralela rigorosa: `M0 -> M1 -> (M2-B em CPU e M2-A sintético na T4 em paralelo) -> M3 -> M4 -> M5 -> M6`, sem iniciar `M1` ou `M2-A` antes de `M0` concluído. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-019** | G1 | **Licença própria do projeto THOTH.ai (ESCOLHA EXCLUSIVA DO RESPONSÁVEL — BLOQUEANTE PARA `M3` junto com `D-008 + D-020`).** | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` *(especificar licença)* |
| **D-020** | G2 | Governança LGPD/segurança: gate obrigatório de `M3` (junto com `D-008 + D-019`), regex PII apenas camada auxiliar, `P-EPI-01` obrigatória para conversas reais, `write_autonomy_enabled = false` e `PROCEDURAL = READ_ONLY` em v0.1 (`P-MEM-01`). | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-021** | G6 | Governança de checkpoints: salvamento atômico local, cópia verificada por SHA-256 ao Drive, teste de restauração e promoção a `releases/` apenas após auditoria `M6`. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-022** | G6 | Protocolos experimentais calibrados: baselines `B1a/B1b/B2/B3`, teste causal direto (`EXP-N2`), RAM dinâmica conservadora + `FLOPs_step_total` único (`EXP-N7`), quantis de bytes (`EXP-N8`), `EXP-C1b`/`C1c`/`C4b`/`C6c`/`C8a`/`C8b`/`C9`, `EXP-I1` (12 cenários) e `EXP-I5a`/`I5b`. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
