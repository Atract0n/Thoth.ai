# THOTH_DECISION_REGISTER_v0.3 — Registro de Decisões Fundadoras e Propostas Pendentes (Revisão REV3)

**Projeto:** THOTH.ai  
**Versão:** 0.3 (Revisão REV3 pós-Auditoria Independente da REV2 — **NENHUMA decisão D-007 a D-022 foi aprovada ou promovida automaticamente**)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV3/THOTH_DECISION_REGISTER_v0.3.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/THOTH_DECISION_REGISTER_v0.1.md` e `_WORKCOPY_MISSAO_01_REV2/THOTH_DECISION_REGISTER_v0.2.md` `(FATO DA PASTA)`

> **Regras de Governança (`§6` da Auditoria REV2):**  
> 1. Somente `D-001` a `D-006` constam como decisões registradas na `Carta de Fundação v0.1`.  
> 2. **Todas as propostas `D-007` a `D-022` (em especial `D-019` licenciamento e `D-008` corpus/LGPD) permanecem estritamente `PENDENTES DE DECISÃO EXPLÍCITA DO RESPONSÁVEL`.**  
> 3. Pareceres técnicos (Gemini, Antigravity ou ChatGPT) **não** equivalem à aprovação do responsável e **não** escolhem `D-019`.

---

## 1. Registro de Alterações (`v0.2` → `v0.3` / REV3)

- **Corrigido `M5` (truncamento em `D-018`):** removidos integralmente pipes (`|` e `||`) de dentro de todas as células de tabela (a causa do truncamento em `M2-B || M2-A` no Markdown da `v0.2`); verificada integridade de colunas em 100% das linhas da tabela.
- **Atualizadas `D-005`, `D-010`, `D-011`, `D-012`, `D-013`, `D-014`, `D-016`, `D-018` e `D-022`:** incorporadas as resoluções de `B1`–`B5` e `M1`–`M8`, mantendo todas as `D-007`–`D-022` pendentes; registrada em `D-005` a verificação independente via `gdrive readonly quota` (5.120,0 GB / 5 TB confirmados em `07/12/2026 17:23`).

---

## 2. Decisões Fundadoras Já Registradas (`D-001` a `D-006`) `(FATO DA PASTA)`

| ID | Tema | Registro Original (`Carta de Fundação v0.1`, §11) | Status Formal |
|---|---|---|---|
| **D-001** | Identidade | Projeto independente, raiz própria `Thoth.ai`. | Registrada em v0.1 |
| **D-002** | Objetivo | Modelo neural próprio e arquitetura cognitiva própria integrados. | Registrada em v0.1 |
| **D-003** | Treinamento | Pesos inicializados aleatoriamente; sem pesos pré-treinados externos. | Registrada em v0.1 |
| **D-004** | Proveniência | Nenhum artefato ou resultado de outro projeto incorporado sem revisão e decisão explícitas. | Registrada em v0.1 |
| **D-005** | Infraestrutura | T4 reportada para testes; A100 possibilidade futura; armazenamento de 5 TB no Drive *(quota efetiva verificada em `07/12/2026 17:23` via `gdrive readonly quota`: 5.120,0 GB limite, 2,0 GB em uso; alocação de GPU/RAM no Colab permanece sujeita a cada sessão)*. | Registrada em v0.1 |
| **D-006** | Estado científico | Objetivos e especificações iniciais; sem alegação de implementação ou validação executada. | Registrada em v0.1 |

---

## 3. Catálogo Consolidado das Propostas `D-007` a `D-022` (TODAS PENDENTES) `(PROPOSTA)` `(PENDENTE DE VALIDAÇÃO)`

| ID | Tema | Evolução Consolidada até REV3 | Status Formal |
|---|---|---|---|
| **D-007** | Escopo linguístico (PT-BR) e tarefa causal pura do Neural | Mantido escopo causal puro de linguagem PT-BR em `THOTH NEURAL`; extração estruturada totalmente separada em `thoth.adapter`. | **PENDENTE** |
| **D-008** | Corpus PT-BR, licenças por item e LGPD | **Bloqueio absoluto de download** até aprovação de `D-008` e `D-019` + manifesto por item; detalhadas restrições de `ODC-By 1.0`, Carolina (`CC BY-NC-SA 4.0`), Wikipédia (`CC BY-SA 4.0` em quarentena), SciELO por artigo e Lei 9.610/98 vs. LGPD. | **PENDENTE (BLOQUEANTE)** |
| **D-009** | Arquitetura `Thoth-GPT-Modern` (`A-Nano` smoke; `A-Small` pós-M3) | `A-Nano` (`13,77M`, pendente de `test_param_counts`) apenas em dados sintéticos no `M2-A`; `A-Small` (`31,99M`) condicionada às medições reais do piloto `M3` no Marco `M4`; removidas promessas de MFU/horas/Chinchilla rígido. | **PENDENTE** |
| **D-010** | Comparação de sistemas de tokenização (`EXP-N8`, `M1`) | Corrigido `EXP-N8` para equalizar **janela efetiva em bytes UTF-8** e **batch efetivo em bytes/passo** com mesmo backbone (`10,62M` não-emb), rotulado honestamente como comparação controlada de sistemas de tokenização. | **PENDENTE** |
| **D-011** | Precisão FP16 AMP, `SDPA` e definição de MFU na T4 (`M2`, `M8`) | `SDPA` CUTLASS testado e não presumido (`EXP-N7`); `EXP-N6a` (M2-A sintético) separado de `EXP-N6b` (M3 piloto); fórmula explícita de `MFU_approx` definida com pico `65,0 TFLOPS` FP16 e `8,1 TFLOPS` FP32. | **PENDENTE** |
| **D-012** | Formalismo Cognitivo (`M2-B` positivo mínimo — `B1`, `B2`, `B3`, `B4`) | `raw_fde_value` em `{T, F, B, N}` localizado na entidade canônica sem polaridade **`Proposition`**; 3 códigos de abstenção distintos (`ABSTAINED_UNRESOLVED_CONFLICT`, `ABSTAINED_INSUFFICIENT_EVIDENCE`, `ABSTAINED_UNIDENTIFIABLE`); `UNDERCUTS` projetado e reativável sem aninhamento no v0.1; regras estritamente positivas em mundo aberto (`O(V + E)` delimitado); semântica de conflito por tipo/unidade/intervalo/escopo. | **PENDENTE (REVISADO REV3)** |
| **D-013** | Memória 4 camadas, SQLite WAL e Rollback DAG (`B5`) | SQLite ativo apenas local; backup via `Connection.backup()` ou `wal_checkpoint(TRUNCATE)` + fechamento limpo (`EXP-C8b`); rollback multi-época por **DAG imutável `parent_event_seq < event_seq`** (`ActivePath` único sob rollback aninhado/de-rollback); limites do SHA-256 declarados; política LGPD obrigatória antes de conversas reais na Memória Episódica. | **PENDENTE (REVISADO REV3)** |
| **D-014** | Modelo canônico (`Proposition` + 7 entidades operacionais — `B1`, `B3`, `B4`) | Adicionado registro `Proposition` sem polaridade; `Evidence` com `target_evidence_id`, `target_justification_id`, `intrinsic_status` e `effective_status`; `Conflict` com `overlap_interval` e status restrito a `OPEN` ou `RESOLVED_BY_INVALIDATION`. | **PENDENTE (REVISADO REV3)** |
| **D-015** | Política de preferência/revisão `P-REV-01` | **Adiada para iteração v0.2 formal** (junto com regras derrotáveis `OUT`, `UNDERCUTS` aninhado, AGM e Dung); no v0.1 mínimo, `raw_fde_value = B` só sai de `B` por invalidação/retratação formal. | **PENDENTE (ADIADA p/ v0.2)** |
| **D-016** | Contratos textuais `0.3.0-draft` e autenticação (`M6`) | Especificação textual atualizada (`Proposition`, 3 abstenções, `UNDERCUTS` reativável, DAG `parent_event_seq`, placeholders inválidos, `decision_attestation`, `extensions`). **Não congelada até criação de JSON Schemas executáveis e testes em `M1`.** | **PENDENTE (NÃO CONGELADO)** |
| **D-017** | Adaptador Estruturado independente (`thoth.adapter`) | Componente, contrato, versão, código e testes completamente separados do `THOTH NEURAL`. | **PENDENTE** |
| **D-018** | Desenvolvimento paralelo pós-contratos (`M5` corrigido) | Alinhado integralmente à sequência `M0 -> M1 -> (M2-B em CPU e M2-A sintético na T4 em paralelo) -> M3 -> M4 -> M5 -> M6`, sem iniciar implementação antes de nova auditoria e aprovação em `M0`. | **PENDENTE** |
| **D-019** | **Licença própria do projeto THOTH.ai** | **Escolha exclusiva do responsável pelo projeto** (não decidida por Gemini, Antigravity ou ChatGPT). Mantida estritamente pendente e bloqueante para ingestão de corpus. | **PENDENTE (BLOQUEANTE)** |
| **D-020** | Segurança, LGPD (corpus e Memória Episódica) e bloqueio de escrita autônoma | Regex PII reconhecido apenas como camada técnica auxiliar; política formal LGPD obrigatória antes de gravar conversas reais; escrita autônoma bloqueada por padrão. | **PENDENTE** |
| **D-021** | Governança de checkpoints, integridade e promoção | Salvamento atômico local, cópia verificada por SHA-256 ao Drive, teste de restauração e promoção a `releases/` apenas pós-auditoria `M6`. | **PENDENTE** |
| **D-022** | Protocolos experimentais calibrados e baselines reais (`M1`–`M4`, `M8`) | Removidos limiares arbitrários; baselines `B1a`, `B1b`, `B2`, `B3`; `EXP-C1b`, `EXP-C4b`, `EXP-C6a/b/c`, `EXP-C8a/b`, `EXP-C9` (*Hypothesis*); `EXP-N6a/b`, `EXP-N7` com `MFU_approx`, `EXP-N8` janela em bytes; `EXP-I5a` separado de `EXP-I5b`. | **PENDENTE (REVISADO REV3)** |

---

## 4. As 5 Decisões Bloqueantes para Aprovação Explícita do Responsável em `M0`

1. **`D-019` — Licença Própria do THOTH.ai:** escolha exclusiva do responsável (`[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar` — especificar licença).
2. **`D-008` — Política de Corpus, Licenças por Item e LGPD:** define quais fontes (se alguma) poderão ser auditadas para o piloto de 1M–5M tokens no Marco `M3` (`[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar`).
3. **`D-012` + `D-013` + `D-014` — Núcleo Cognitivo Mínimo (`M2-B`) e Memória DAG/WAL:** aprovar `Proposition` + 7 entidades, 3 códigos de abstenção, `UNDERCUTS` reativável sem aninhamento, regras positivas explícitas, conflito por tipo/escopo e rollback DAG (`[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar`).
4. **`D-016` + `D-017` — Contratos `0.3.0-draft` e Adaptador Separado (para congelar em `M1`):** autorizar criação dos JSON Schemas executáveis, modelos Pydantic v2 e testes produtor/consumidor no Marco `M1` (`[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar`).
5. **`D-009` + `D-011` — Smoke Sintético `A-Nano` e Profiling Real na T4 (`M2-A`):** autorizar protótipo `A-Nano` sintético sem corpus real para medição empírica de `SDPA`, VRAM, RAM e throughput na T4 (`[ ] Aceitar  [ ] Revisar  [ ] Testar  [ ] Rejeitar`).
