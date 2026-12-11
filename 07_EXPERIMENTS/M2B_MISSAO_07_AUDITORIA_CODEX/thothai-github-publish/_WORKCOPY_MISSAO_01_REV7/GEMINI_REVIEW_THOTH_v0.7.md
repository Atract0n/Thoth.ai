# GEMINI_REVIEW_THOTH_v0.7 — Revisão Documental REV7, Inventário Snapshot S4 e Rastreabilidade `ACH-01`–`ACH-12`

**Projeto:** THOTH.ai  
**Missão:** Missão 01 — Revisão Corretiva REV7 (fechamento dos 12 achados `ACH-01`–`ACH-12` e avaliação de `REC-01`–`REC-04` de `THOTH_INDEPENDENT_AUDIT_REV6.md`)  
**Versão:** 0.7 (Proposta documental revisada — **NÃO aprovada; zero código, zero schemas executáveis, zero bancos SQLite, zero datasets e zero treinamento**)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV7/GEMINI_REVIEW_THOTH_v0.7.md`  
**Preserva sem alteração:** `00_FOUNDATION/`, `01_RESEARCH/` (6 pareceres/auditorias), `02_NEURAL_MODEL/`–`12_BACKUPS/` (11 pastas vazias) e todas as cópias `_WORKCOPY_MISSAO_01/` até `_WORKCOPY_MISSAO_01_REV6/` `(FATO DA PASTA)`

> **Legenda epistêmica:** `(FATO DA PASTA)` = verificado no Drive vivo (Snapshot S4) ou no export local S0; `(FONTE EXTERNA)` = documentação/literatura oficial verificada; `(INFERÊNCIA)` = dedução lógico-matemática; `(PROPOSTA)` = regra documental ainda não aprovada; `(PENDENTE DE VALIDAÇÃO)` = requer validação independente, teste de implementação futura ou decisão expressa do responsável.

---

## 1. Resumo do Fechamento REV7 (`ACH-01`–`ACH-12` e Avaliação `REC-01`–`REC-04`)

| Código | Gravidade na Auditoria REV6 | Fechamento Aplicado na REV7 | Documentos Atualizados |
|---|---|---|---|
| **ACH-01** | **BLOQUEADOR** | Semântica FDE numérica baseada em testemunhas consistentes, com prova matemática da equivalência 1D em `<= 2` testemunhas para `E+` (`O(n log n)` sweep-line) e `1` testemunha para `E-` afirmativo (`O(n)`), mais `K ⊆ N_union` (`O(m log m)`). Eliminada enumeração `2^n`, preservadas monotonicidade bruta (distinta de revisões), não explosão, ausência de verdade vacuosa, `fde_witnesses` e regressões 1A/1B/1C. | `COGNITIVE v0.7`, `SPEC v0.8`, `EXPERIMENTS v0.7`, `DECISIONS v0.7`, `ROADMAP v0.7` |
| **ACH-02** | **BLOQUEADOR** | Adotada solução simplificada da Seção 6: `Evidence(stance=UNDERCUTS)` possui `claim_id = null`, `quarantine_state` próprio, identidade/proveniência próprias, fonte elegível (`ACTIVE`, fora de `TIER_0`) e alvo válido não-undercut. Separadas validação de escrita (`APPEND_UNDERCUT`, sobreposição temporal com alvo) e projeção de consulta (`eligible_undercutter`). Diagrama ER atualizado. | `COGNITIVE v0.7`, `CONTRACTS v0.7`, `SPEC v0.8`, `EXPERIMENTS v0.7`, `DECISIONS v0.7` |
| **ACH-03** | **SIGNIFICATIVO** | Incluídas validação de `target_layer == request.target_layer` (`401`) e `semantic_write_permitted == true` (`403`) antes do ledger em `CONTRACTS` §2.2; alinhada exceção de replay para `observed_head` em `P-MEM-01`, `SPEC INV-02` e `COGNITIVE` §6. | `CONTRACTS v0.7`, `SPEC v0.8`, `COGNITIVE v0.7`, `EXPERIMENTS v0.7` |
| **ACH-04** | **SIGNIFICATIVO** | Definido `overall_provenance_status in {PROVENANCE_UNIFORM, PROVENANCE_SEGMENTED}`, formalizado `evidence_state` como mapa `{evidence_id: effective_status}` restrito ao enum de `effective_status`, incluído `fde_witnesses`, corrigido exemplo JSON §4.1, adicionado §4.1b e atualizado efetivamente `EXP-C1c`. | `COGNITIVE v0.7`, `CONTRACTS v0.7`, `SPEC v0.8`, `EXPERIMENTS v0.7` |
| **ACH-05** | **SIGNIFICATIVO** | Restaurados em `CONTRACTS` §2.3 o schema SQLite de `used_owner_nonces` e `(RFC 8785 JCS, excluindo signature_hex)`; estendida igualdade externo vs. assinado (`401 UNSIGNED_FIELD_MISMATCH`) para `operation`, `target_event_seq` e `allow_cross_branch_restore`; definido `403 CROSS_BRANCH_RESTORE_FORBIDDEN` + cenário em `EXP-I1`. | `CONTRACTS v0.7`, `SPEC v0.8`, `EXPERIMENTS v0.7`, `ROADMAP v0.7` |
| **ACH-06** | **SIGNIFICATIVO** | Adicionada tabela normativa total de precedência de `decision_status` (`COGNITIVE` §4.4), garantindo que conflitos abertos de slot (`DOMAIN_EXHAUSTED_BY_NEGATIONS`, `CONFLICTING_AFFIRM_INTERVALS`, etc.) sempre prevaleçam como `ABSTAINED_UNRESOLVED_CONFLICT`. | `COGNITIVE v0.7`, `SPEC v0.8`, `EXPERIMENTS v0.7`, `DECISIONS v0.7` |
| **ACH-07** | **SIGNIFICATIVO** | Exigida ordem canônica determinística de enumeração de `H_admissible` (`lexicographic_tuple_asc`); separados contadores observados (`evaluated_*`, `observed_*`) de totais completos (`total_* == null` quando `enumeration_complete == false`). | `COGNITIVE v0.7`, `CONTRACTS v0.7`, `SPEC v0.8`, `EXPERIMENTS v0.7` |
| **ACH-08** | **SIGNIFICATIVO** | Exigida rejeição `400 QUALIFIER_KEY_COLLISION_AFTER_NORM` para chaves de `qualifiers` que colidam após `strip + NFC + casefold`, proibindo sobrescrita silenciosa (`propkey-v1` + `EXP-C8a`). | `COGNITIVE v0.7`, `CONTRACTS v0.7`, `SPEC v0.8`, `EXPERIMENTS v0.7` |
| **ACH-09** | **MENOR** | Corrigidos todos os 8 links irmãos em `SPEC v0.8` §4 para `v0.7`/`REV7`; atualizados Mermaid (`0.7.0-draft`, `4 Abstenções`), `EXP-I3` (`0.7.1 -> 0.7.0`) e `ROADMAP v0.7` (`6` auditorias em `01_RESEARCH/` + `DecisionMaterialTuple + ProvenanceTuple`). | `SPEC v0.8`, `EXPERIMENTS v0.7`, `ROADMAP v0.7` |
| **ACH-10** | **MENOR** | Fronteira de rollback ajustada para `0 <= target_event_seq < head_event_seq` (`400 INVALID_ROLLBACK_TARGET`), bloqueando rollbacks *no-op*. | `CONTRACTS v0.7`, `SPEC v0.8`, `EXPERIMENTS v0.7` |
| **ACH-11** | **MENOR** | Distinguida serialização interna `Fraction(2,4) -> "1/2"` da rejeição wire `400 NON_CANONICAL_RATIONAL`; explicitados RFC 3339 UTC estrito e `TTL <= 0`/`> 300 s` em `EXP-I1` (16); explicitadas desigualdades de RAM em `EXP-N7` e `M1-R5` em `NEURAL v0.7` §4. | `COGNITIVE v0.7`, `CONTRACTS v0.7`, `NEURAL v0.7`, `EXPERIMENTS v0.7` |
| **ACH-12** | **MENOR** | Ramo afirmativo de `E-` em `ACH-01` exige intrinsecamente existência de `I in A_set` (`A_set != vazio`); especificado `400 UNBOUNDED_HYPOTHESIS_DOMAIN_UNSUPPORTED_IN_V01` para domínios infinitos em `B5-R5`. | `COGNITIVE v0.7`, `CONTRACTS v0.7`, `EXPERIMENTS v0.7` |

### Disposição Individual das Recomendações (`REC-01`–`REC-04`)

| Código | Decisão na REV7 | Justificativa Objetiva |
|---|---|---|
| **REC-01** | **ADOTADA** | Esclarecimento metodológico de 1 parágrafo em `NEURAL v0.7` §4.2 e `EXP-N7` sobre convenção causal `6x` (vs. `MATH` denso `12x` / recomputação ~`7x`) e exclusão de `SiLU(x)*y` do SwiGLU. Zero complexidade adicional; evita má leitura de MFU na T4. |
| **REC-02** | **ADIADA (v0.2)** | Expor `distinct_independence_group_count` como campo derivado em `PropositionSlice` ampliaria a superfície do contrato `0.7.0-draft` sem necessidade imediata, pois `active_source_ids` já preserva integralmente as fontes ativas e seus `independence_group_id` auditáveis em `EXP-C6a`. |
| **REC-03** | **ADOTADA** | Formaliza em `CONTRACTS v0.7` §2.2 a limpeza segura de `used_attestation_nonces` após `expires_at_utc + 5 s` (sem apagar `idempotency_ledger`) e o metadado externo `idempotent_replay = true`, fechando detalhe operacional sem expandir escopo v0.1. |
| **REC-04** | **ADOTADA** | Restaura abaixo a tabela datada de inventário do Google Drive (**Snapshot S4**) para rastreabilidade auditável direta sem custo de complexidade. |

---

## 2. Inventário Verificado por Snapshot (S0 Local vs. S4 Google Drive — `REC-04`) `(FATO DA PASTA)`

- **Snapshot S0 (Export local `.docx`, `07/12/2026 11:40`):** `00_FOUNDATION/` com 3 arquivos `.docx` fundadores intactos (SHA-256 `EFB8D108...`, `AAA9B6AE...`, `C66C6E88...`).
- **Snapshot S4 (Google Drive vivo `1BPPeQhXAj94EkJKLAEACYxXHb1GMU9_a`, conferido via `gdrive readonly tree` em `07/12/2026 20:19`):**

| Pasta na Raiz `Thoth.ai` (Drive S4) | Qtd. Itens | Conteúdo Observado em `07/12/2026 20:19` |
|---|---:|---|
| `00_FOUNDATION/` | 3 | 3 Google Docs nativos fundadores (Carta v0.1, Spec v0.1, Prompt Mestre Missão 01). |
| `01_RESEARCH/` | 6 | 5 Google Docs do ChatGPT (Parecer v0.1 + Auditorias REV2, REV3, REV4, REV5) + `THOTH_INDEPENDENT_AUDIT_REV6.md` (`18YTjPOU-zuvfNWNmXuYdo1O8yjFk9tpT`). |
| `02_NEURAL_MODEL/` até `12_BACKUPS/` | 0 | **11 pastas oficiais vazias** no Drive (zero código, schemas, DBs ou datasets). |
| `_WORKCOPY_MISSAO_01/` | 8 | 8 arquivos `text/markdown` v0.1 (intactos). |
| `_WORKCOPY_MISSAO_01_REV2/` até `_WORKCOPY_MISSAO_01_REV6/` | 9 cada | 5 revisões históricas preservadas integralmente (45 arquivos `text/markdown` intactos). |
| `_WORKCOPY_MISSAO_01_REV7/` | 9 | 9 arquivos `text/markdown` desta revisão REV7 (a sincronizar e conferir pós-envio no Drive). |

---

## 3. Separação entre Verificação Documental/Matemática e Testes Funcionais Futuros

- **Verificações realizadas nesta etapa documental:** prova matemática da equivalência 1D em até 2 testemunhas de `ACH-01` (conferida por script auxiliar independente contra enumeração de força bruta de subconjuntos e testes de monotonicidade bruta), conferência estrutural de tabelas/JSON/versões/referências cruzadas e conferência de hashes SHA-256 locais e sincronizados no Google Drive.
- **Testes funcionais e empíricos NÃO executados (adiados aos marcos próprios):** geração de JSON Schemas executáveis `0.7.0` e vetores RFC 8785 em biblioteca alvo (`M1`), suítes `EXP-C1a`–`EXP-C9` em CPU (`M2-B`), profiling real em NVIDIA T4 `EXP-N1`/`N2`/`N6a`/`N7` (`M2-A`), piloto PT-BR `M3` (bloqueado até `D-008 + D-019 + D-020`), escala/tokenização `M4` e integração `M5`.

---

## 4. Próximo Passo Obrigatório

Encerrar a revisão corretiva REV7 após sincronização e verificação pós-envio no Google Drive, submetendo `_WORKCOPY_MISSAO_01_REV7/` à validação independente pelo ChatGPT antes de qualquer deliberação de `M0` ou início de implementação.
