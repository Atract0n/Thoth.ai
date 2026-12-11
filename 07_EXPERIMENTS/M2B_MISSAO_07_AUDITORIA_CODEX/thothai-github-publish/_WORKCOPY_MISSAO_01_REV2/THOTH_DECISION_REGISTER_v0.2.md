# THOTH_DECISION_REGISTER_v0.2 — Registro de Decisões Fundadoras e Propostas Pendentes (Pós-Parecer)

**Projeto:** THOTH.ai  
**Versão:** 0.2 (Proposta revisada pós-Parecer Independente v0.1 — **NENHUMA decisão D-007 a D-022 foi promovida ou aprovada automaticamente**)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV2/THOTH_DECISION_REGISTER_v0.2.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/THOTH_DECISION_REGISTER_v0.1.md` `(FATO DA PASTA)`

> **Regras de Governança Obrigatórias `(FATO DA PASTA)`:**  
> 1. Somente `D-001` a `D-006` constam como decisões já registradas na `Carta de Fundação v0.1`.  
> 2. **Todas as entradas `D-007` a `D-022` (em especial `D-019` — licenciamento) permanecem explicitamente `PENDENTES DE APROVAÇÃO DO RESPONSÁVEL`.**  
> 3. A coluna *"Classificação no Parecer v0.1"* registra o parecer técnico independente como insumo de revisão — **não** equivale à aprovação final pelo responsável.

---

## 1. Registro de Alterações (`v0.1` → `v0.2`)

- Incorporada a matriz de classificação do Parecer (§10: `ACEITAR COMO PRINCÍPIO`, `REVISAR`, `BLOQUEAR`, `TESTAR EMPIRICAMENTE`) mantendo o status formal **PENDENTE** para todas as `D-007`–`D-022`.
- Revisadas `D-008` (bloqueio total + detalhes jurídicos `ODC-By`/Carolina/Wikipédia/SciELO/LGPD), `D-009` (`A-Small` condicionada ao piloto `M3`), `D-010` (ablação de mesmo backbone), `D-011` (`SDPA` testado, não presumido), `D-012` (recorte positivo mínimo em `M2-B`, separando FDE de quarentena/preferência), `D-013` (backup SQLite WAL + rollback formal + política LGPD episódica), `D-014` (`target_evidence_id`/`target_justification_id` em `Evidence`; `Conflict.status` sem abstenção), `D-015` (política `P-REV-01` **adiada para v0.2 formal**), `D-016` (autenticação na `MemoryWritePolicy` + negociação de versão + placeholders), `D-017` (`thoth.adapter@0.2.0` como componente separado), `D-019` (mantida **PENDENTE e bloqueante**), `D-022` (limiares calibrados + separação `EXP-I5a`/`EXP-I5b`).

---

## 2. Decisões Fundadoras Já Registradas (`D-001` a `D-006`) `(FATO DA PASTA)`

| ID | Tema | Texto da `Carta de Fundação v0.1` (§11) | Status Formal |
|---|---|---|---|
| **D-001** | Identidade | Projeto independente, raiz própria `Thoth.ai`. | Registrada em v0.1 |
| **D-002** | Objetivo | Modelo neural próprio + arquitetura cognitiva própria integrados. | Registrada em v0.1 |
| **D-003** | Treinamento | Pesos inicializados aleatoriamente; sem pesos pré-treinados externos. | Registrada em v0.1 |
| **D-004** | Proveniência | Nenhum artefato/resultado de outro projeto incorporado sem revisão e aprovação explícita. | Registrada em v0.1 |
| **D-005** | Infraestrutura | T4 reportada; A100 futura; 5 TB Drive informados *(quota não verificada)*. | Registrada em v0.1 *(verificar quota)* |
| **D-006** | Estado científico | Objetivos/especificações iniciais; sem alegação de implementação ou validação. | Registrada em v0.1 |

---

## 3. Quadro-Resumo das Propostas `D-007` a `D-022` (TODAS PENDENTES) `(PROPOSTA)` `(PENDENTE DE VALIDAÇÃO)`

| ID | Tema | Classificação no Parecer v0.1 | Alteração na Revisão v0.2 | Status Formal |
|---|---|---|---|---|
| **D-007** | Escopo linguístico (PT-BR) e tarefa causal pura do Neural | Aceitar como princípio (com limites claros) | Reforçada separação de extração estruturada (saiu do Neural). | **PENDENTE** |
| **D-008** | Corpus PT-BR, licenças por item e protocolo LGPD | **BLOQUEAR ATÉ APROVAÇÃO** | Proibido qualquer download; detalhados limites `ODC-By`, Carolina `CC BY-NC-SA`, Wikipédia em quarentena, SciELO por artigo, Lei 9.610/98 vs. LGPD. | **PENDENTE (BLOQUEANTE)** |
| **D-009** | Arquitetura `Thoth-GPT-Modern` (`A-Nano` smoke; `A-Small` pós-piloto) | Aceitar princípio + **TESTAR EMPIRICAMENTE** | `A-Nano` testada em dados sintéticos (`M2-A`); `A-Small` condicionada às medições do piloto `M3` (`M4`); removidas promessas de MFU/horas/Chinchilla rígido. | **PENDENTE** |
| **D-010** | Tokenização Subword vs. Byte-Level | **REVISAR + TESTAR EMPIRICAMENTE** | Corrigido `EXP-N8` para ablação de **mesmo backbone** (`A-Nano-Subword 13,77M` vs. `A-Nano-Byte 10,72M`, ambos 10,62M não-emb). | **PENDENTE** |
| **D-011** | Precisão FP16 AMP e backend `SDPA` na T4 (`sm_75`) | Aceitar FP16 como hipótese + **TESTAR SDPA** | Removida presunção de CUTLASS; exigido teste forçado de elegibilidade/fallback de `SDPA` em `EXP-N7`. | **PENDENTE** |
| **D-012** | Formalismo Cognitivo (`M2-B` positivo mínimo vs. `v0.2+`) | **REVISAR ANTES DE IMPLEMENTAR** | Separados `raw_fde_value`, `quarantine_state`, `decision_status`; removidos `OUT-premises` no v0.1; algoritmo positivo $O(V+E)$ delimitado; retirado rótulo de "nova lógica"; AGM/Dung adiados para v0.2. | **PENDENTE (REVISADO p/ NOVA AUDITORIA)** |
| **D-013** | Memória 4 camadas, SQLite local, WAL backup, rollback e LGPD episódica | Aceitar SQLite local + **REVISAR WAL/rollback/privacidade** | SQLite ativo só em disco local; backup via `Connection.backup()`/`wal_checkpoint(TRUNCATE)`; limites do SHA-256; rollback formal `annulled_seq_range`; política LGPD antes de conversas reais. | **PENDENTE (REVISADO)** |
| **D-014** | 7 entidades canônicas + `UNDERCUTS` alvo + `Conflict.status` | **REVISAR ANTES DE IMPLEMENTAR** | Adicionados `target_evidence_id` e `target_justification_id` em `Evidence`; removido `ABSTAINED_UNIDENTIFIABLE` de `Conflict.status` (movido para `QueryDecision`). | **PENDENTE (REVISADO)** |
| **D-015** | Política de preferência/revisão `P-REV-01` | **REVISAR / ADIAR P/ v0.2 FORMAL** | **Adiada para iteração v0.2**; no núcleo `M2-B` v0.1, conflito `B` só sai de `B` por invalidação explícita (`UNDERCUTS`/`RETRACTION_NOTICE`), sem preferência reescrevendo FDE. | **PENDENTE (ADIADA p/ v0.2)** |
| **D-016** | Contratos `0.2.0`, SemVer, placeholders e autenticação `MemoryWritePolicy` | **REVISAR ANTES DE IMPLEMENTAR** | Placeholders inválidos para hashes; negociação por versão + bloco `extensions` testado; autenticação/verificação independente (`decision_attestation`) na `MemoryWritePolicy`. | **PENDENTE (REVISADO)** |
| **D-017** | Adaptador Estruturado independente (`thoth.adapter@0.2.0`) | Aceitar princípio + **SEPARAR DO CONTRATO NEURAL** | Desacoplado integralmente em componente, contrato (`AdapterRequest`/`AdapterExtractionResult`), versão e testes próprios. | **PENDENTE (REVISADO)** |
| **D-018** | Desenvolvimento paralelo (`M2-B` CPU + `M2-A` sintético T4) | Aceitar como princípio (após contratos) | Alinhado à sequência `M0 → M1 → M2-B || M2-A → M3 → M4 → M5 → M6`. | **PENDENTE** |
| **D-019** | **Licença própria do projeto THOTH.ai** | **BLOQUEAR ATÉ APROVAÇÃO** | **Mantida integralmente PENDENTE** (nenhuma licença escolhida automaticamente; bloqueia ingestão de qualquer corpus, especialmente `CC BY-SA` / `CC BY-NC-SA`). | **PENDENTE (BLOQUEANTE)** |
| **D-020** | Segurança, LGPD (corpus + episódica) e bloqueio de escrita autônoma | **BLOQUEAR escrita autônoma + REVISAR LGPD** | Explicitado que regex PII é só camada técnica auxiliar; política de retenção/redaction/exclusão obrigatória para Memória Episódica; bloqueio de escrita automática mantido. | **PENDENTE** |
| **D-021** | Governança de checkpoints, cota do Drive e promoção | **BLOQUEAR promoção + TESTAR retomada** | Exigido backup seguro, verificação SHA-256, teste real de restauração e promoção somente após auditoria independente `M6`. | **PENDENTE** |
| **D-022** | Protocolos experimentais calibrados, baselines reais e replay separado | **REVISAR CRITÉRIOS N1–N8, C1–C9 e I5** | Removidos limiares arbitrários; baselines `B1a/B1b/B2/B3`; adicionado `EXP-C9` (*property-based*); separado `EXP-I5a` (replay cognitivo) de `EXP-I5b` (reprodução neural). | **PENDENTE (REVISADO)** |

---

## 4. Detalhamento das 5 Decisões Bloqueantes Mais Urgentes para `M0` `(PENDENTE DE VALIDAÇÃO)`

1. **`D-019` — Licença Própria do THOTH.ai:** decisão exclusiva do responsável (Apache-2.0 / MIT / copyleft / proprietária). Bloqueia qualquer avaliação jurídica final de `CC BY-SA 4.0` (Wikipédia) e `CC BY-NC-SA 4.0` (Carolina).
   - *Classificação do responsável:* `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` *(especificar licença)*
2. **`D-008` — Política de Corpus, Licenças por Item e LGPD:** define quais fontes (se alguma, ex.: normas gerais federais sem PII / artigos SciELO verificados individualmente como `CC BY 4.0`) poderão ser auditadas para o piloto de 1M–5M tokens no Marco `M3`. Mantém **zero download** em `M0`–`M2`.
   - *Classificação do responsável:* `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar`
3. **`D-012` + `D-014` — Recorte do Núcleo Cognitivo Mínimo (`M2-B`):** aprovar o núcleo mínimo em CPU com FDE 4-valores puro (`raw_fde_value` separado de `quarantine_state`/`decision_status`), `Evidence` com alvo explícito de `UNDERCUTS`, `Conflict.status = OPEN`, **regras estritamente positivas** e abstenção — adiando `OUT-premises`, `P-REV-01`, AGM e Dung para v0.2 formal.
   - *Classificação do responsável:* `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar`
4. **`D-016` + `D-017` — Contratos `0.2.0` com Adaptador Separado e `MemoryWritePolicy` Autenticada:** aprovar o congelamento dos contratos revisados antes de iniciar `M1`/`M2-B`/`M2-A`.
   - *Classificação do responsável:* `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar`
5. **`D-009` + `D-011` — Smoke Sintético `A-Nano` e Profiling Real na T4 (`M2-A`):** aprovar execução inicial apenas de `A-Nano` (pesos aleatórios, dados sintéticos, teste de contagem de parâmetros, overfit sintético e profiling real de `SDPA`/VRAM/RAM na T4) sem prometer `A-Small` nem prazos antes do piloto `M3`.
   - *Classificação do responsável:* `[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar`
