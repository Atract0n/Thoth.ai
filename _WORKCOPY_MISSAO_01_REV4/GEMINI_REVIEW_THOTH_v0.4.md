# GEMINI_REVIEW_THOTH_v0.4 — Auditoria Documental, Inventário Multi-Snapshot e Fechamento Formal REV4

**Projeto:** THOTH.ai  
**Missão:** Missão 01 — Revisão Corretiva REV4 (incorporando a *Auditoria Independente da REV3* de 07/12/2026)  
**Versão:** 0.4 (Proposta documental revisada — **não aprovada; sem código, sem schemas executáveis, sem datasets e sem implementação**)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV4/GEMINI_REVIEW_THOTH_v0.4.md`  
**Preserva integralmente sem alteração:**
- Os 3 documentos fundadores em `00_FOUNDATION/` (export local S0 e Google Docs nativos no Drive) `(FATO DA PASTA)`
- As cópias de trabalho `_WORKCOPY_MISSAO_01/` (v0.1), `_WORKCOPY_MISSAO_01_REV2/` (REV2) e `_WORKCOPY_MISSAO_01_REV3/` (REV3) `(FATO DA PASTA)`

> **Legenda epistêmica:** `(FATO DA PASTA)` = verificado no export local ou via `gdrive readonly` no Drive; `(FONTE EXTERNA)` = literatura/documentação oficial verificada; `(INFERÊNCIA)` = dedução técnica; `(PROPOSTA)` = recomendação não aprovada; `(PENDENTE DE VALIDAÇÃO)` = exige aprovação explícita do responsável ou medição empírica.

---

## 1. Registro de Alterações (`v0.3` → `v0.4` / REV4)

Esta revisão fecha integralmente todos os 6 bloqueadores formais (`B1-R3`, `B4-R3`, `B4-R3a`, `B2-R3`, `B3/B4-R3`, `B5-R3`), os 5 itens de segurança e metodologia (`S1`–`S5`) e o mapeamento completo de `M0` (`D-007` a `D-022`) apontados na **Auditoria Independente da REV3 (ChatGPT, v0.1, 07/12/2026)**:

| Item da Auditoria REV3 | Alteração Aplicada em REV4 | Justificativa |
|---|---|---|
| **B1-R3 (FDE temporal)** | Removido `raw_fde_value` escalar global de `Proposition`; `Proposition` passa a ser registro estrutural atemporal e toda avaliação FDE ocorre via projeção segmentada **`PropositionSlice`** sobre fatias temporais elementares (`proposition_key + target_query_spec + segment`), com cache opcional invalidado por `head_event_seq`. | Uma proposição que varia no tempo (`T` antes do overlap, `B` no overlap, `T` depois) não pode ter um único `raw_fde_value` global. |
| **B4-R3 (Ponte FDE por tipo funcional e negação parcial)** | Definida avaliação FDE estritamente sobre proposições-alvo concretas (`BOOLEAN`, `slot == v_target` em `EXCLUSIVE_ENUM`, `value_in(K)` em `NUMERIC_INTERVAL`, `text_equals` em `FREE_TEXT`), mais visão separada de consistência de slot (`slot_consistency_status`) e região factível exata `Feasible(S) = Intersecao(I_a) \ Uniao(J_b)` para `AFFIRM(I)` vs. `NEGATE(J)`. | Formalizar o significado exato de `T, F, B, N` em slots funcionais e intervalos parcialmente negados. |
| **B4-R3a (Caminho canônico de escopo)** | Unificado um único objeto **`Scope`** (`domain`, `qualifiers`, `valid_from`, `valid_to`) em `Claim.scope`, `Evidence.scope` e `ClaimCandidate.scope`, e `Proposition.timeless_scope` (`domain`, `qualifiers`) sem acessos inconsistentes. | Eliminar divergência de campos entre Seção 3.2, Seção 4.1 e contratos. |
| **B2-R3 (Não-identificabilidade vinculada à resposta)** | Exigido em `ABSTAINED_UNIDENTIFIABLE` que `h1, h2` sejam admissíveis (`H_admissible`), compatíveis com todas as observações (`f_obs(h1) == f_obs(h2) == O_obs`) e **divirjam especificamente na resposta consultada (`g_query(h1) != g_query(h2)`)**, com registro de `query_target`, `admissibility_basis`, `observation_model_version` e controle negativo em `EXP-C6c`. | Parâmetros irrelevantes não identificáveis não tornam a resposta consultada não-identificável. |
| **B3/B4-R3 & S5 (`UNDERCUTS` temporal + justificativas alternativas)** | Removido `effective_status` escalar de `Evidence`; definida projeção temporal segmentada `effective_status(e, S)` por interseção `e.scope`, `u.scope` e `query_interval`, mais testes de undercut parcial no tempo e preservação de justificativas alternativas independentes em `EXP-C4b`. | Um undercutter restrito a `[18:30, 19:00)` não pode invalidar `[18:00, 18:30)` nem `[19:00, 20:00)`. |
| **B5-R3 (Cadeia global vs. linhagem + canonicalização + concorrência)** | Separados `parent_event_seq` (FK para `event_log(event_seq)` com linha gênese `event_seq = 0`, linhagem de estado) e `prev_global_event_sha256` (cadeia global de `event_seq - 1`), com serialização canônica RFC 8785 (JCS) e transação atômica `BEGIN IMMEDIATE` + guarda opcional `expected_head_event_seq`. | Eliminar ambiguidade entre cadeia global de auditoria e linhagem de rollback e prevenir condições de corrida. |
| **S1 (`decision_attestation` + `P-MEM-01`)** | Especificados protocolo operacional completo de `decision_attestation` (HMAC-SHA256, `key_id`/rotação/revogação, JCS assinado, `audience`, vínculo a `request_id`/`idempotency_key`, `nonce` anti-replay, TTL, fail-closed) e especificação operacional completa da política **`P-MEM-01`** para as 4 camadas de memória. | Tornar autenticação de escrita e `P-MEM-01` especificações operacionais completas antes de `M1`. |
| **S2, S3, S4 (Metodologia neural)** | `EXP-N8` qualificado como contexto médio esperado em bytes com relato obrigatório de quantis (`p10`, `mediana`, `p90`) e opção de trechos UTF-8 alinhados; `EXP-N2` exige **teste causal direto** (invariância de logits ao mutar tokens futuros + gradiente nulo de posições futuras); `EXP-N7` usa teto dinâmico derivado da RAM real alocada (`<= 80% ram_total_gb`), removendo valor fixo `12,67 GB`. | Eliminar falhas metodológicas e dependências de constantes fixas de sessão Colab. |
| **Governança M0 (§6)** | Mapeadas explicitamente **todas as 16 decisões `D-007` a `D-022`** na matriz de decisão `M0` (sem nenhuma decisão implícita), mantendo todas estritamente **PENDENTES** (inclusive `D-019` exclusiva do responsável). | Fechar lacuna de cobertura na matriz M0. |

---

## 2. Inventário Verificado por Snapshot (S0 Local vs. S2 Google Drive) `(FATO DA PASTA)`

### 2.1 Snapshot S0 — Export Local Baixado (`07/12/2026 11:40`)
- `00_FOUNDATION/`: 3 arquivos `.docx` exportados localmente (hashes SHA-256 vinculados **exclusivamente** a esses `.docx` exportados em S0 — não revalidados sobre objetos Google Docs nativos do Drive):
  - `THOTH.ai — Carta de Fundação e Plano de Construção v0.1.docx` (`12.059 B`, `EFB8D108...012C9`)
  - `THOTH.ai — Especificação Técnica Inicial v0.1.docx` (`12.429 B`, `AAA9B6AE...BA109`)
  - `THOTH.ai — Prompt Mestre para Gemini _ Missão 01.docx` (`16.152 B`, `C66C6E88...2794B`)
- `01_RESEARCH/` até `12_BACKUPS/`: 12 pastas oficiais vazias no export local S0.

### 2.2 Snapshot S2 — Google Drive Vivo (`1BPPeQhXAj94EkJKLAEACYxXHb1GMU9_a`, conferido via `gdrive readonly tree` em `07/12/2026 18:25`)

| Pasta na Raiz `Thoth.ai` (Drive) | Qtd. Itens | Conteúdo Observado em `07/12/2026 18:25` |
|---|---:|---|
| `00_FOUNDATION/` | 3 | 3 Google Docs nativos fundadores (Carta v0.1, Spec v0.1, Prompt Mestre Missão 01). |
| `01_RESEARCH/` | 3 | 3 Google Docs nativos: Parecer v0.1 (ChatGPT), Auditoria da REV2 (ChatGPT) e Auditoria da REV3 (ChatGPT). |
| `02_NEURAL_MODEL/` até `12_BACKUPS/` | 0 | **11 pastas oficiais vazias** no Drive. |
| `_WORKCOPY_MISSAO_01/` | 8 | 8 arquivos `text/markdown` da proposta v0.1 (intactos). |
| `_WORKCOPY_MISSAO_01_REV2/` | 9 | 9 arquivos `text/markdown` da proposta REV2 (intactos). |
| `_WORKCOPY_MISSAO_01_REV3/` | 9 | 9 arquivos `text/markdown` da proposta REV3 (intactos). |
| `_WORKCOPY_MISSAO_01_REV4/` | 9 | 9 arquivos `text/markdown` desta revisão REV4 (a sincronizar no Drive). |

- **Nota de quota (`D-005`):** a consulta `gdrive readonly quota` realizada em `07/12/2026 17:23` registrou `5.120,0 GB` de limite e `2,0 GB` em uso na conta conectada (`fep.ink2023@gmail.com`); permanece atribuída a esse registro datado e não foi reconsultada nesta auditoria.
- **Estado de implementação:** zero código executável, zero JSON Schemas executáveis, zero datasets, zero tokenizadores, zero bancos SQLite e zero experimentos executados `(FATO DA PASTA)`.

---

## 3. Próximo Passo

Submeter `_WORKCOPY_MISSAO_01_REV4/` a nova auditoria independente e aguardar decisão formal do responsável em `M0` sobre a matriz completa de `D-007` a `D-022` antes de iniciar `M1`, `M2-B`, `M2-A` ou desbloquear `M3`.
