# CHANGELOG_MISSAO_01_REV7.1 — Rastreabilidade Integral (Auditoria Pós-REV7 → Revisão Cirúrgica REV7.1)

**Projeto:** THOTH.ai  
**Versão:** Revisão cirúrgica **REV7.1** *(evolui `_WORKCOPY_MISSAO_01_REV7/` preservando REV1–REV7 imutáveis; contratos permanecem **`0.7.0-draft`** não congelados)*  
**Estado:** Preparação documental **exclusivamente local** — **NÃO aprovada, NÃO congelada e NÃO sincronizada com o Google Drive** (aguardando autorização expressa conforme §10 da missão)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV7.1/CHANGELOG_MISSAO_01_REV7.1.md`

> **Legenda epistêmica:** `(FATO DA PASTA)` = verificado diretamente no disco local ou via consulta somente leitura do Drive; `(INFERÊNCIA)` = dedução lógico-matemática verificada; `(PROPOSTA)` = regra documental ainda não aprovada; `(PENDENTE DE VALIDAÇÃO)` = sujeito a auditoria independente, deliberação humana em `M0` ou verificação funcional futura em `M1`–`M5`.

---

## 1. Escopo da Revisão Cirúrgica REV7.1 e Preservação `(FATO DA PASTA)`

- **Objetivo exclusivo:** corrigir cirurgicamente os seis pontos (`REV7.1-N1` a `REV7.1-N6`) identificados na auditoria independente da REV7, sem redesenhar a arquitetura, sem ampliar escopo, sem congelar `0.7.0-draft` e sem antecipar decisões pendentes.
- **Preservação integral:** `00_FOUNDATION/` (3 fundadores `.docx`), `01_RESEARCH/` (`THOTH_INDEPENDENT_AUDIT_REV6.md` local + 5 Google Docs no Drive), `02_NEURAL_MODEL/`–`12_BACKUPS/` (11 pastas oficiais vazias) e todas as cópias de trabalho `_WORKCOPY_MISSAO_01/` até `_WORKCOPY_MISSAO_01_REV7/` (REV1–REV7) permanecem **100% imutáveis**.
- **Propagação cirúrgica:** somente os documentos efetivamente afetados por `REV7.1-N1`–`N6` foram editados. **`THOTH_NEURAL_DESIGN_v0.7.md`** não foi afetado por nenhum dos seis achados e foi preservado **idêntico byte-a-byte à REV7** (SHA-256 `4EE9F3795C44AFB0BF201071AF5A1AEC129DB33618A552E636A8BA75BF680500`).
- **Escopo documental estrito:** zero código executável do THOTH.ai, zero JSON Schemas executáveis, zero bancos SQLite, zero scripts adicionados ao repositório, zero dependências instaladas, zero download/ingestão de datasets e zero treinamento.
- **Proibição de sincronização respeitada:** nenhuma operação de escrita foi executada no Google Drive; `_WORKCOPY_MISSAO_01_REV7.1/` existe apenas em disco local até autorização expressa.

---

## 2. Mapa de Arquivos (`REV7` → `REV7.1`)

| Arquivo em `_WORKCOPY_MISSAO_01_REV7/` (Preservado Imutável) | Arquivo em `_WORKCOPY_MISSAO_01_REV7.1/` | Ação na REV7.1 | Itens Aplicados |
|---|---|---|---|
| `THOTH_TECHNICAL_SPEC_v0.8.md` | `THOTH_TECHNICAL_SPEC_v0.8.md` | Atualizado cirurgicamente | `REV7.1-N1`, `N2`, `N3`, `N4`, lista de irmãos §4 |
| `THOTH_NEURAL_DESIGN_v0.7.md` | `THOTH_NEURAL_DESIGN_v0.7.md` | **Inalterado (idêntico byte-a-byte à REV7)** | Nenhum (não afetado) |
| `THOTH_COGNITIVE_DESIGN_v0.7.md` | `THOTH_COGNITIVE_DESIGN_v0.7.md` | Atualizado cirurgicamente | `REV7.1-N1`, `N2`, `N3`, `N4` |
| `THOTH_INTERFACE_CONTRACTS_v0.7.md` | `THOTH_INTERFACE_CONTRACTS_v0.7.md` | Atualizado cirurgicamente (mantém `0.7.0-draft`) | `REV7.1-N1`, `N2`, `N3`, `N4` |
| `THOTH_EXPERIMENT_PLAN_v0.7.md` | `THOTH_EXPERIMENT_PLAN_v0.7.md` | Atualizado cirurgicamente | `REV7.1-N1`, `N2`, `N3`, `N4`, `N6` |
| `THOTH_DECISION_REGISTER_v0.7.md` | `THOTH_DECISION_REGISTER_v0.7.md` | Atualizado cirurgicamente (`D-007`–`D-022` `PENDENTES`) | `REV7.1-N1`–`N6` |
| `THOTH_IMPLEMENTATION_ROADMAP_v0.7.md` | `THOTH_IMPLEMENTATION_ROADMAP_v0.7.md` | Atualizado cirurgicamente | `REV7.1-N1`–`N6` e Snapshot S5 |
| `GEMINI_REVIEW_THOTH_v0.7.md` | `GEMINI_REVIEW_THOTH_v0.7.md` | Atualizado cirurgicamente | `REV7.1-N5`, `N6` e resumo `N1`–`N6` |
| `CHANGELOG_MISSAO_01_REV7.md` *(preservado na REV7)* | `CHANGELOG_MISSAO_01_REV7.1.md` | Novo arquivo REV7.1 | Rastreabilidade `REV7.1-N1`–`N6` |
| *(não existia na REV7)* | `REV7.1_INDEPENDENT_VALIDATION.md` | Novo arquivo REV7.1 | `REV7.1-N6` (manifesto documental de validação matemática) |
| *(não existia na REV7)* | `REV7.1_INTEGRITY_MANIFEST.md` | Novo arquivo REV7.1 | `REV7.1-N5` + hashes SHA-256 + diff REV7 → REV7.1 + matriz de governança |

*(O relatório quantitativo completo de bytes, linhas e SHA-256 REV7 → REV7.1 consta em `REV7.1_INTEGRITY_MANIFEST.md`.)*

---

## 3. Matriz 1-para-1 de Fechamento dos Seis Achados (`REV7.1-N1`–`N6`)

| Código | Achado Pós-Auditoria REV7 | Verificação Contra REV7 | Documentos Atualizados na REV7.1 | Solução Aplicada na REV7.1 |
|---|---|---|---|---|
| **REV7.1-N1** | Completar a formalização de `slot_consistency_status` para `BOOLEAN`, `FREE_TEXT` e `EXCLUSIVE_ENUM` (incluindo esgotamento de domínio por negações em `EXCLUSIVE_ENUM`) sem estados redundantes e preservando a função total `decision_status` (§4.4). | Confirmado em `COGNITIVE v0.7` §4.1/§4.4 e `CONTRACTS v0.7` §4.1: o enum de `slot_consistency_status` estava detalhado para `NUMERIC_INTERVAL` (6 estados) e apenas implícito para os outros 3 domínios, faltando o caso `N_enum == D_pred` em `EXCLUSIVE_ENUM`. | `COGNITIVE v0.7`, `CONTRACTS v0.7`, `SPEC v0.8`, `EXPERIMENTS v0.7`, `DECISIONS v0.7`, `ROADMAP v0.7` | Definido o conjunto fechado mínimo de **9 estados** de `slot_consistency_status` (5 não conflitantes: `UNASSIGNED`, `REFUTED_ONLY`, `NEGATIONS_ONLY`, `CONSISTENT_UNIQUE`, `CONSISTENT_FEASIBLE_REGION`; 4 conflitantes: `CONFLICTING_VALUES`, `DOMAIN_EXHAUSTED_BY_NEGATIONS`, `CONFLICTING_AFFIRM_INTERVALS`, `CONFLICTING_INTERVAL_NEGATION`), particionando exaustivamente `BOOLEAN` (4 estados), `FREE_TEXT` (4 estados), `EXCLUSIVE_ENUM` (5 estados, com `N_enum == D_pred` gerando `DOMAIN_EXHAUSTED_BY_NEGATIONS` e `Conflict(EXCLUSIVE_DOMAIN_EXHAUSTED)`) e `NUMERIC_INTERVAL` (6 estados inalterados). Função total §4.4 verificada sem alteração da semântica FDE; casos adicionados em `EXP-C1b`. |
| **REV7.1-N2** | Formalizar proveniência dedicada dos undercutters em `PropositionSlice` / `ProvenanceTuple` separada das evidências diretas (`active_evidence_ids`/`evidence_state`), mantendo proibição de aninhamento (`allow_nested_undercuts_v01 = false`). | Confirmado em `COGNITIVE v0.7` §4.1 e `CONTRACTS v0.7` §4.1/§4.1b: `Evidence(stance=UNDERCUTS)` possui `claim_id = null` e não é evidência direta da proposição, logo não podia ser misturado em `active_evidence_ids`/`evidence_state` nem omitido da proveniência da fatia. | `COGNITIVE v0.7`, `CONTRACTS v0.7`, `SPEC v0.8`, `EXPERIMENTS v0.7`, `DECISIONS v0.7`, `ROADMAP v0.7` | Adicionados em `ProvenanceTuple` os campos dedicados `active_undercutter_ids[]` e `undercutter_records[]` (`{undercutter_id, undercutter_status, target_evidence_id, target_justification_id, source_id, scope, quarantine_state}`) com enum fechado de 5 estados de `undercutter_status` (`NOT_IN_SCOPE`, `QUARANTINED_INELEGIBLE`, `RETRACTED`, `SOURCE_INVALIDATED`, `EFFECTIVE_ACTIVE_UNDERCUT`). Mantida separação estrita face a `active_evidence_ids`/`evidence_state` e proibição de undercut aninhado. Incluído exemplo JSON completo §4.1c em `CONTRACTS v0.7` e casos em `EXP-C1c`/`EXP-C4b`. |
| **REV7.1-N3** | Separar formalmente as pré-condições de escrita `P-MEM-01` por operação individual (`APPEND_CLAIM`, `APPEND_EVIDENCE`, `APPEND_UNDERCUT`) nas 5 dimensões (Autenticação, Autorização, Validade Temporal/Schema, Quarentena/`intrinsic_status == ASSERTED_ACTIVE`, Integridade Referencial) antes de qualquer mutação do ledger. | Confirmado em `CONTRACTS v0.7` §2.2/§3: embora as regras globais existissem, `APPEND_CLAIM`, `APPEND_EVIDENCE` e `APPEND_UNDERCUT` estavam misturadas e não explicitavam individualmente `intrinsic_status == ASSERTED_ACTIVE` nem o erro específico de estado intrínseco inicial inválido. | `CONTRACTS v0.7`, `COGNITIVE v0.7`, `SPEC v0.8`, `EXPERIMENTS v0.7`, `DECISIONS v0.7`, `ROADMAP v0.7` | Criada a **Seção 3.1 em `CONTRACTS v0.7`** com matriz normativa separada por operação (`APPEND_CLAIM`, `APPEND_EVIDENCE`, `APPEND_UNDERCUT`) cobrindo as 5 dimensões estritamente antes de qualquer mutação em `event_log`, `idempotency_ledger` ou `used_attestation_nonces`. Formalizado `THOTH-ERR-SCHEMA-400:INVALID_INITIAL_INTRINSIC_STATUS` e adicionados os cenários (22)–(23) em `EXP-I1` (total 23 cenários). |
| **REV7.1-N4** | Eliminar dependência de `epsilon` arbitrário na varredura 1D de `NUMERIC_INTERVAL` e provar que a complexidade `O(n log n + m log m)` cobre integralmente decisão, seleção determinística canônica e materialização dos testemunhos (`W+`, `W-`). | Confirmado em `COGNITIVE v0.7` §4.2: o texto REV7 mencionava vizinhança `(x, x + eps)` e demonstrava `O(n log n)` para decisão de `E+`, sem demonstrar a seleção lexicográfica mínima global de `W+` nem o avanço sem `epsilon` na cobertura gulosa mínima de `K ⊆ N_union`. | `COGNITIVE v0.7`, `CONTRACTS v0.7`, `SPEC v0.8`, `EXPERIMENTS v0.7`, `DECISIONS v0.7`, `ROADMAP v0.7` | Substituída integralmente qualquer referência a `epsilon` por **decomposição celular 1D exata** `(-inf, c_0), {c_0}, (c_0, c_1), ..., {c_{k-1}}, (c_{k-1}, +inf)`. Demonstrado que, após cheque `O(n)` de testemunho unitário (`S_L` e `S_R` disjuntos), *min-heaps* de remoção *lazy* `H_L`, `H_R` selecionam o par lexicográfico mínimo global `(u, v)` e materializam `W+` em **`O(n log n)`** invariante à permutação; demonstrado algoritmo guloso exato sem `epsilon` com chaves `(lo_key, hi_key)` e desempate por `claim_id` que decide `K ⊆ N_union` e materializa a cobertura mínima canônica em **`O(m log m)`**. Complexidade total provada: **`O(n log n + m log m)`**. |
| **REV7.1-N5** | Atualizar o inventário do Google Drive para refletir `_WORKCOPY_MISSAO_01_REV7/` sincronizado (novo **Snapshot S5**), preservando intacto o Snapshot S4 histórico e distinguindo metadados ao vivo dos hashes verificados por re-download. | Confirmado em `GEMINI_REVIEW v0.7` §2: a REV7 ainda registrava apenas Snapshot S4 (`20:19 -03:00`, pré-envio da REV7). | `GEMINI_REVIEW v0.7`, `REV7.1_INTEGRITY_MANIFEST.md`, `ROADMAP v0.7` | Capturado **Snapshot S5** em `2026-12-07T20:43:15-03:00` (`23:43:15Z`) via `gdrive readonly ls` (zero escritas no Drive), preservando S4 como histórico pré-REV7 e distinguindo explicitamente a conferência de metadados S5 (`23:43:15Z`) da verificação byte-a-byte SHA-256 por re-download pós-upload (`23:28:46Z–23:29:36Z`, `modifiedTime` inalterado `23:28:11Z–23:28:33Z`). |
| **REV7.1-N6** | Tornar a validação matemática auxiliar integralmente auditável e reprodutível em formato puramente documental, sem incluir scripts executáveis no repositório. | Confirmado na REV7: os testes exaustivos auxiliares de `ACH-01` foram resumidos em texto sem registro documental completo de universo de entrada, gerador, seeds, contraexemplos e limitações. | `REV7.1_INDEPENDENT_VALIDATION.md`, `GEMINI_REVIEW v0.7`, `EXPERIMENTS v0.7`, `DECISIONS v0.7` | Criado o manifesto documental **`REV7.1_INDEPENDENT_VALIDATION.md`** cobrindo as 5 suítes matemáticas (`T1`–`T5`), especificando objetivos, universo de entrada (`Fraction`, `None`, abertos/fechados, pontos degenerados), gerador, quantidades exatas (`5.000`/`2.000`/`10`/`5.000`/`3.000`), seeds (`20261207`, `202612071`), contraexemplos, comparação com força bruta, resultados efetivos (`100%`) e limites epistêmicos claros (não é teste funcional do software THOTH.ai). |

---

## 4. Matriz de Preservação e Governança (REV7.1)

| Requisito de Governança / Preservação | Estado na REV7.1 | Evidência |
|---|---|---|
| `00_FOUNDATION/` (3 `.docx` fundadores) inalterados | **CUMPRIDO** `(FATO DA PASTA)` | SHA-256 idênticos aos originais (`REV7.1_INTEGRITY_MANIFEST.md` §4). |
| `01_RESEARCH/` e `02_NEURAL_MODEL/`–`12_BACKUPS/` inalterados | **CUMPRIDO** `(FATO DA PASTA)` | `THOTH_INDEPENDENT_AUDIT_REV6.md` inalterado; 11 pastas oficiais vazias intactas. |
| Cópias históricas REV1–REV7 inalteradas (REV1–REV5 + REV7 locais; REV6 no Drive) | **CUMPRIDO** `(FATO DA PASTA)` | Todos os 53 arquivos locais de REV1–REV5 e REV7 verificados byte-a-byte contra SHA-256 oficiais; REV6 preservada intacta no Google Drive (zero escritas no Drive). |
| `THOTH_NEURAL_DESIGN_v0.7.md` não editado desnecessariamente | **CUMPRIDO** `(FATO DA PASTA)` | Idêntico byte-a-byte à REV7 (`0 B` de diferença). |
| Versão dos contratos mantida em `0.7.0-draft` (não congelada) | **CUMPRIDO** | Confirmado em todos os documentos e exemplos JSON §4.1–§4.3. |
| Todas as 16 decisões `D-007`–`D-022` mantidas estritamente `PENDENTES` | **CUMPRIDO** | `THOTH_DECISION_REGISTER_v0.7.md` (`[ ] Aceitar` sem promoção automática). |
| `D-019` (licenciamento) mantida sem escolha automática | **CUMPRIDO** | Escolha exclusiva do responsável do projeto preservada. |
| Gate de dados `M3` mantido uniforme em `D-008 + D-019 + D-020` | **CUMPRIDO** | Zero menções discrepantes `D-008 + D-019` sem `D-020`. |
| Zero código executável, JSON Schemas executáveis, SQLite, scripts, datasets ou treinamento | **CUMPRIDO** `(FATO DA PASTA)` | Apenas arquivos `.docx` (em `00_FOUNDATION/`) e `.md` em todo o workspace. |
| Google Drive oficial NÃO modificado e REV7.1 NÃO sincronizada | **CUMPRIDO** `(FATO DA PASTA)` | Apenas leitura `gdrive readonly ls` para Snapshot S5; zero `gdrive mutate`. |

---

## 5. Pendências Mantidas Após REV7.1

1. **Autorização expressa do responsável** para eventual sincronização de `_WORKCOPY_MISSAO_01_REV7.1/` com a pasta oficial do Google Drive.
2. **Auditoria independente da REV7.1** antes de qualquer congelamento contratual (`M1`) ou implementação de software.
3. **Deliberação humana explícita (`M0`)** sobre as 16 propostas `D-007`–`D-022`, em especial **`D-019`** (licenciamento) e o gate uniforme de dados **`D-008 + D-019 + D-020`**.
4. **Execução futura (`M1`–`M5`):** vetores JCS, compilação de JSON Schemas, implementação do núcleo `M2-B`, protótipo neural `M2-A` e bateria funcional completa `EXP-N1`–`N8`, `EXP-C1a`–`C9` e `EXP-I1`–`I5b`.
