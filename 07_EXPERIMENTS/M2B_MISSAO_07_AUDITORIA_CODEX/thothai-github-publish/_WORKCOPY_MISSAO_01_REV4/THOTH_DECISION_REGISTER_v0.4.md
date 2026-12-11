# THOTH_DECISION_REGISTER_v0.4 — Registro de Decisões Fundadoras e Matriz Completa M0 (`D-007` a `D-022`)

**Projeto:** THOTH.ai  
**Versão:** 0.4 (Revisão REV4 pós-Auditoria Independente da REV3 — **TODAS as decisões `D-007` a `D-022` permanecem estritamente PENDENTES de decisão explícita do responsável**)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV4/THOTH_DECISION_REGISTER_v0.4.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/` (v0.1), `_WORKCOPY_MISSAO_01_REV2/` (v0.2) e `_WORKCOPY_MISSAO_01_REV3/` (v0.3) `(FATO DA PASTA)`

> **Regras de Governança (§6 da Auditoria REV3):**  
> 1. Somente `D-001` a `D-006` estão registradas na `Carta de Fundação v0.1`.  
> 2. **Todas as 16 propostas `D-007` a `D-022` permanecem `PENDENTES`.** Nenhum parecer técnico (Gemini, Antigravity ou ChatGPT) aprova decisões nem escolhe **`D-019` (licença própria do THOTH.ai — decisão exclusiva do responsável)**.  
> 3. **Cobertura integral M0 (§6):** cada uma das 16 decisões `D-007` a `D-022` está explicitamente mapeada em um grupo M0 **e** possui linha individual de decisão abaixo (zero decisões implícitas ou omitidas).

---

## 1. Decisões Fundadoras Já Registradas (`D-001` a `D-006`) `(FATO DA PASTA)`

| ID | Tema | Registro Original (`Carta de Fundação v0.1`, §11) | Status Formal |
|---|---|---|---|
| **D-001** | Identidade | Projeto independente, raiz própria `Thoth.ai`. | Registrada em v0.1 |
| **D-002** | Objetivo | Modelo neural próprio e arquitetura cognitiva própria integrados. | Registrada em v0.1 |
| **D-003** | Treinamento | Pesos inicializados aleatoriamente; sem pesos pré-treinados externos. | Registrada em v0.1 |
| **D-004** | Proveniência | Nenhum artefato ou resultado de outro projeto incorporado sem revisão e decisão explícitas. | Registrada em v0.1 |
| **D-005** | Infraestrutura | T4 reportada para testes; A100 possibilidade futura; armazenamento informado de 5 TB no Drive *(nota: consulta `gdrive readonly quota` em `07/12/2026 17:23` registrou `5.120,0 GB` limite e `2,0 GB` em uso; não reconsultada na Auditoria REV3; alocação Colab varia por sessão)*. | Registrada em v0.1 |
| **D-006** | Estado científico | Objetivos e especificações iniciais; sem alegação de implementação ou validação executada. | Registrada em v0.1 |

---

## 2. Matriz Completa de Decisões M0 — Cobertura 100% Explícita (`D-007` a `D-022`, TODAS PENDENTES) `(PROPOSTA)`

| Grupo M0 | IDs Explicitamente Mapeados | Marco que Desbloqueia / Bloqueia | Parecer Técnico REV3 (NÃO é aprovação) | Status Formal |
|---|---|---|---|---|
| **G1 — Licenciamento Próprio** | **`D-019`** | Bloqueia ingestão de qualquer corpus (`M3`) | Escolha exclusiva do responsável | **PENDENTE (BLOQUEANTE)** |
| **G2 — Corpus, LGPD e Privacidade Episódica** | **`D-008`**, **`D-020`** | Bloqueia `M3` e persistência de conversas reais em `EPISODIC` | Manter bloqueado até política por item, LGPD e `D-019` | **PENDENTE (BLOQUEANTE)** |
| **G3 — Núcleo Cognitivo, Entidades, Memória e Política Adiada** | **`D-012`**, **`D-013`**, **`D-014`**, **`D-015`** | Desbloqueia `M2-B` (após auditoria REV4 de `B1-R3`..`B5-R3`) | Revisado em REV4; aguarda nova auditoria | **PENDENTE (REVISADO REV4)** |
| **G4 — Contratos, Autenticação `P-MEM-01` e Adaptador Separado** | **`D-016`**, **`D-017`** | Desbloqueia `M1` (schemas executáveis + testes para congelar `0.4.0`) e `M5` | Revisado em REV4 (`S1`); aguarda nova auditoria | **PENDENTE (NÃO CONGELADO)** |
| **G5 — Escopo Neural, `A-Nano` Sintético, Tokenização e Profiling T4** | **`D-007`**, **`D-009`**, **`D-010`**, **`D-011`** | Desbloqueia `M2-A` sintético (`D-007, D-009, D-011`) e `EXP-N8` em `M4` (`D-010`) | `D-009`+`D-011` recomendados para testar em escopo sintético após autorização em `M0` | **PENDENTE** |
| **G6 — Execução Paralela, Checkpoints e Protocolos Experimentais** | **`D-018`**, **`D-021`**, **`D-022`** | Rege governança de execução `M1`–`M6`, checkpoints Drive e protocolos `EXP-N`/`C`/`I` | Revisados em REV4 (`S2`–`S5`); aguarda aprovação | **PENDENTE** |

*Verificação de completude do mapeamento M0 (16/16 IDs presentes):* `D-007` (G5), `D-008` (G2), `D-009` (G5), `D-010` (G5), `D-011` (G5), `D-012` (G3), `D-013` (G3), `D-014` (G3), `D-015` (G3), `D-016` (G4), `D-017` (G4), `D-018` (G6), `D-019` (G1), `D-020` (G2), `D-021` (G6), `D-022` (G6). **Zero decisões implícitas ou omitidas.**

---

## 3. Ficha Individual de Decisão do Responsável (`D-007` a `D-022` — TODAS PENDENTES) `(PENDENTE DE VALIDAÇÃO)`

| ID | Grupo M0 | Resumo Consolidado (REV4) | Decisão Expressa do Responsável |
|---|---|---|---|
| **D-007** | G5 | Escopo linguístico PT-BR e tarefa causal pura em `THOTH NEURAL` (sem extração estruturada interna). | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-008** | G2 | Bloqueio de download até política de fontes, verificação de licença por item (`ODC-By`, Carolina `CC BY-NC-SA`, Wikipédia quarentena, SciELO por artigo, Lei 9.610/98 vs. LGPD) e manifesto aprovado. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-009** | G5 | `Thoth-GPT-Modern`: iniciar apenas com `A-Nano` (`13,77M`, pendente de `test_param_counts`) em dados sintéticos (`M2-A`); `A-Small` (`31,99M`) condicionada às medições reais do piloto `M3` (`M4`). | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-010** | G5 | Comparação controlada de sistemas de tokenização (`EXP-N8`, `M4`): mesmo backbone (`10,62M` não-emb), contexto médio esperado em bytes (`T_byte = round(r * T_sub)`), quantis `p10/p50/p90` de bytes e avaliação sobre trechos UTF-8 alinhados (`S2`). | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-011** | G5 | Precisão FP16 AMP + `GradScaler` na T4 (`sm_75`), teste forçado de `SDPA`, RAM dinâmica (`<= 80% ram_total_gb`, `S4`), `EXP-N6a`/`N6b` separados e fórmula explícita de `MFU_approx` (`65,0 TFLOPS` FP16). | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-012** | G3 | Núcleo Cognitivo Mínimo `M2-B`: `Proposition` atemporal + **`PropositionSlice` temporal (`B1-R3`)**, ponte FDE por proposição-alvo concreta + `Feasible(S)` (`B4-R3`), 3 abstenções com `g_query(h1) != g_query(h2)` (`B2-R3`), `UNDERCUTS` segmentado temporalmente sem aninhamento (`B3/B4-R3`), justificativas alternativas (`S5`) e regras estritamente positivas em mundo aberto. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-013** | G3 | Memória 4 camadas em SQLite local (`BEGIN IMMEDIATE` + guarda `expected_head_event_seq`), separação entre linhagem `parent_event_seq` (FK com gênese `0`) e cadeia global `prev_global_event_sha256` sobre RFC 8785 JCS (`B5-R3`), backup WAL via `Connection.backup()` ou `wal_checkpoint(TRUNCATE)` e bloqueio de conversas reais em `EPISODIC` até `P-EPI-01`. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-014** | G3 | Modelo canônico unificado (`B4-R3a`): objeto único `Scope` (`domain`, `qualifiers`, `valid_from`, `valid_to`) em `Claim.scope`, `Evidence.scope` e `ClaimCandidate.scope`; `Proposition.timeless_scope`; `Evidence.intrinsic_status` sem `effective_status` escalar. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-015** | G3 | Política de preferência/revisão `P-REV-01` **adiada para iteração v0.2 formal** (junto com `OUT-premises`, `UNDERCUTS` aninhado, AGM e Dung); em `M2-B`, `B` só muda por invalidação/retratação formal. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-016** | G4 | Contratos textuais `0.4.0-draft` (não congelados até `M1`), protocolo operacional **`decision_attestation`** (HMAC-SHA256 JCS, `key_id`/rotação/revogação, `audience`, `nonce` anti-replay, TTL) e especificação completa **`P-MEM-01`** (`S1`). | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-017** | G4 | Adaptador Estruturado independente (`thoth.adapter`) com contrato, versão, código e testes próprios, completamente separado do `THOTH NEURAL`. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-018** | G6 | Execução paralela pós-`M0`/`M1`: `M2-B` (núcleo cognitivo positivo em CPU) e `M2-A` (`A-Nano` sintético e profiling T4) em paralelo, com possibilidade de autorizar `M2-A` sintético separadamente após decisão expressa em `M0`. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-019** | G1 | **Licença própria do projeto THOTH.ai (ESCOLHA EXCLUSIVA DO RESPONSÁVEL — BLOQUEANTE PARA `M3`).** | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` *(especificar licença)* |
| **D-020** | G2 | Governança LGPD/segurança: regex PII apenas camada auxiliar; política `P-EPI-01` obrigatória antes de gravar conversas reais; `write_autonomy_enabled = false` e `PROCEDURAL = READ_ONLY` em v0.1 (`P-MEM-01`). | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-021** | G6 | Governança de checkpoints: salvamento atômico local, cópia verificada por SHA-256 ao Drive, teste de restauração e promoção a `releases/` apenas após auditoria `M6`. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
| **D-022** | G6 | Protocolos experimentais calibrados: baselines `B1a/B1b/B2/B3`, teste causal direto (`EXP-N2`, `S3`), RAM dinâmica (`EXP-N7`, `S4`), quantis de bytes (`EXP-N8`, `S2`), `EXP-C1c`, `EXP-C4b` temporal+alternativas (`S5`), `EXP-C6c` controle negativo (`B2-R3`), `EXP-C9` Hypothesis e separação `EXP-I5a`/`EXP-I5b`. | `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` |
