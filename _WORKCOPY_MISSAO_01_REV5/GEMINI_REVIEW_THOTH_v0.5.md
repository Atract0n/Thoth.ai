# GEMINI_REVIEW_THOTH_v0.5 — Auditoria Documental, Inventário Snapshot S3 e Fechamento REV5

**Projeto:** THOTH.ai  
**Missão:** Missão 01 — Revisão Corretiva REV5 (incorporando integralmente a *Auditoria Independente da REV4* de 07/12/2026)  
**Versão:** 0.5 (Proposta documental revisada — **não aprovada; zero código, zero schemas executáveis, zero datasets e zero implementação**)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV5/GEMINI_REVIEW_THOTH_v0.5.md`  
**Preserva integralmente sem alteração:**
- Os 3 documentos fundadores em `00_FOUNDATION/` (export local S0 e Google Docs nativos no Drive) `(FATO DA PASTA)`
- As cópias de trabalho `_WORKCOPY_MISSAO_01/` (8 arq.), `_WORKCOPY_MISSAO_01_REV2/` (9 arq.), `_WORKCOPY_MISSAO_01_REV3/` (9 arq.) e `_WORKCOPY_MISSAO_01_REV4/` (9 arq.) `(FATO DA PASTA)`

> **Legenda epistêmica:** `(FATO DA PASTA)` = verificado no export local S0 ou via `gdrive readonly` no Drive S3; `(FONTE EXTERNA)` = literatura/documentação oficial verificada; `(INFERÊNCIA)` = dedução técnica; `(PROPOSTA)` = recomendação não aprovada; `(PENDENTE DE VALIDAÇÃO)` = exige aprovação explícita do responsável ou medição empírica.

---

## 1. Registro de Alterações (`v0.4` → `v0.5` / REV5 — Fechamento de B1-R4..B7-R4, S1-R4..S3-R4 e M1-R4..M3-R4)

| Código da Auditoria REV4 | Correção Aplicada em REV5 | Documentos Afetados |
|---|---|---|
| **B1-R4 (Intervalos pontuais `[t,t]`)** | Adotada regra única **Opção A**: proibidos escopos e `query_interval` de duração zero no v0.1; exigido estritamente `valid_from < valid_to` e `start_utc < end_utc` (`THOTH-ERR-SCHEMA-400` / `INVALID_TEMPORAL_INTERVAL`). `InstantQuery` explicitamente fora de v0.1. | `COGNITIVE v0.5`, `SPEC v0.6`, `CONTRACTS v0.5`, `EXPERIMENTS v0.5` |
| **B2-R4 (Controle negativo `EXP-C6c`)** | Removida variável `z` não restringida do exemplo `x + y = 10`; formalizada regra exata sobre o conjunto completo `H_cons = { h in H_admissible : f_obs(h) == O_obs }` e `Ans = { g_query(h) : h in H_cons }` (`len(Ans) == 1` identificável; `len(Ans) >= 2` -> `ABSTAINED_UNIDENTIFIABLE`). Controle negativo usa `g_query = 2*(x + y)` (constante `20` em todas as 9 hipóteses de `H_cons`) e caso separado com `z = 1` explicitamente em `O_obs`. | `COGNITIVE v0.5`, `CONTRACTS v0.5`, `EXPERIMENTS v0.5` |
| **B3-R4 (`UNDERCUTS` em `Justification`)** | Formalizadas `U_just(j, S)`, `premises_satisfied(j, S)` (`AND` interno entre premissas) e `effective_justification_status(j, S)` (incluindo reativação temporal, múltiplos undercutters, invalidação de fonte e combinação `OR` entre justificativas alternativas independentes). | `COGNITIVE v0.5`, `SPEC v0.6`, `EXPERIMENTS v0.5` |
| **B4-R4 (`stance x polarity` + elegibilidade)** | Adicionada tabela normativa completa `Evidence.stance x Claim.polarity -> E+ / E-` (com distinção rigorosa para `CONTESTS + NEGATE` em domínios bivalentes vs. multivalorados) e pré-filtro explícito exigindo `Claim.quarantine_state == NONE` e `Claim.lifecycle_status == ACTIVE` além da checagem de `Source`. | `COGNITIVE v0.5`, `SPEC v0.6`, `EXPERIMENTS v0.5` |
| **B5-R4 (`proposition_key` + temporalidade de status)** | Especificado algoritmo canônico versionado `propkey-v1` (`pk1:` + SHA-256 sobre JCS estruturado, eliminando colisão por delimitador), corrigida a referência de seção (Seção 2.3) e definido explicitamente que `Source.status` e `RETRACTED_BY_SOURCE` são invalidações globais retroativas no v0.1 (sem fronteira temporal oculta fora do conjunto `B`). | `COGNITIVE v0.5`, `CONTRACTS v0.5` |
| **B6-R4 (Agregação `TEMPORALLY_SEGMENTED`)** | Definido `MaterialTuple(S_i) = (raw_fde_value, decision_status, quarantine_state, slot_consistency_status, sorted(open_conflict_ids), canonical(feasible_region_exact))`; variação de **qualquer** campo material aciona `TEMPORALLY_SEGMENTED` (nunca colapsa diferenças mesmo com FDE constante). | `COGNITIVE v0.5`, `SPEC v0.6`, `EXPERIMENTS v0.5` |
| **B7-R4 (`Feasible(S)` exato e casos-limite)** | Especificada aritmética racional exata (`fractions.Fraction`, zero erro de ponto flutuante binário), universo de domínio `U_pred` por predicado, álgebra de extremos fechados/abertos `(low, low_closed, high, high_closed)`, identidades de interseção/união vazias (`Intersecao(vazio) = U_pred`, `Uniao(vazio) = vazio`) e enumeração exaustiva de 6 estados de `slot_consistency_status`. | `COGNITIVE v0.5`, `CONTRACTS v0.5`, `EXPERIMENTS v0.5` |
| **S1-R4 (RFC 8785 verdadeiro + NFC separado)** | Separadas explicitamente a pré-normalização `thoth-norm-v1` (Unicode NFC) da canonicalização **RFC 8785 (JCS)** conforme (ordenação UTF-16 de chaves e serialização numérica ECMAScript — vedando `json.dumps(sort_keys=True)` isolado), condicionada à aprovação nos vetores oficiais RFC 8785 Apêndice B em `M1`. | `COGNITIVE v0.5`, `CONTRACTS v0.5`, `EXPERIMENTS v0.5`, `ROADMAP v0.5` |
| **S2-R4 & S3-R4 (`decision_attestation` + `observed_head` + `human.owner`)** | Exigido `0 < (expires_at_utc - issued_at_utc) <= 60s`; especificado esquema SQLite completo de `idempotency_ledger` + `used_attestation_nonces` com `payload_sha256`; tornados obrigatórios e assinados `observed_head_event_seq` e `observed_head_event_sha256` (falhando com `409` se o head divergir); definido mecanismo criptográfico concreto para `human.owner` via assinatura Ed25519 offline (`owner_public_keys.json` somente leitura). | `CONTRACTS v0.5`, `COGNITIVE v0.5`, `SPEC v0.6`, `EXPERIMENTS v0.5` |
| **M1-R4 (Gate uniforme de `M3`)** | Uniformizado o gate **`D-008 + D-019 + D-020`** em 100% dos documentos (`SPEC v0.6`, `NEURAL v0.5`, `EXPERIMENTS v0.5`, `DECISIONS v0.5`, `ROADMAP v0.5`). | Todos os documentos de gate M3 |
| **M2-R4 (`MFU_approx` numerador único)** | Definida fórmula única e inequívoca `FLOPs_step_total = 6 * N_total * B_eff * T + 6 * L * H * d_head * T^2 * B_eff` (matriz compartilhada contada exatamente 1 vez na projeção LM head; gather de entrada = 0 FLOPs matmul; exclusões declaradas). | `NEURAL v0.5`, `EXPERIMENTS v0.5` |
| **M3-R4 (RAM dinâmica com `ram_available_start_gb`)** | Teto dinâmico conservador atualizado para considerar memória disponível no início: `reserve_gb = max(1.5, 0.15 * ram_total_gb)`, exigindo `ram_delta_peak_gb <= ram_available_start_gb - reserve_gb` e `ram_used_peak_gb <= min(0.80 * ram_total_gb, ram_total_gb - reserve_gb)` + `0 OOM`. | `NEURAL v0.5`, `EXPERIMENTS v0.5`, `DECISIONS v0.5` |

---

## 2. Inventário Verificado por Snapshot (S0 Local vs. S3 Google Drive) `(FATO DA PASTA)`

- **Snapshot S0 (Export local `.docx`, `07/12/2026 11:40`):** `00_FOUNDATION/` com 3 arquivos `.docx` exportados (origem exclusiva dos SHA-256 `.docx`: `EFB8D108...`, `AAA9B6AE...`, `C66C6E88...`) e 12 pastas oficiais vazias.
- **Snapshot S3 (Google Drive vivo `1BPPeQhXAj94EkJKLAEACYxXHb1GMU9_a`, conferido via `gdrive readonly tree` em `07/12/2026 18:44`):**

| Pasta na Raiz `Thoth.ai` (Drive S3) | Qtd. Itens | Conteúdo Observado em `07/12/2026 18:44` |
|---|---:|---|
| `00_FOUNDATION/` | 3 | 3 Google Docs nativos fundadores (Carta v0.1, Spec v0.1, Prompt Mestre Missão 01). |
| `01_RESEARCH/` | 4 | 4 Google Docs nativos: Parecer v0.1 + Auditorias da REV2, REV3 e REV4 (ChatGPT). |
| `02_NEURAL_MODEL/` até `12_BACKUPS/` | 0 | **11 pastas oficiais vazias** no Drive. |
| `_WORKCOPY_MISSAO_01/` | 8 | 8 arquivos `text/markdown` v0.1 (reconfirmados intactos em S3). |
| `_WORKCOPY_MISSAO_01_REV2/` | 9 | 9 arquivos `text/markdown` REV2 (intactos). |
| `_WORKCOPY_MISSAO_01_REV3/` | 9 | 9 arquivos `text/markdown` REV3 (intactos). |
| `_WORKCOPY_MISSAO_01_REV4/` | 9 | 9 arquivos `text/markdown` REV4 (intactos). |
| `_WORKCOPY_MISSAO_01_REV5/` | 9 | 9 arquivos `text/markdown` desta revisão REV5 (a sincronizar no Drive). |

- **Quota (`D-005`):** atribuída à consulta datada `gdrive readonly quota` em `07/12/2026 17:23` (`5.120,0 GB` limite, `2,0 GB` em uso); não reconsultada nesta rodada.
- **Implementação real:** zero código executável, zero JSON Schemas executáveis, zero datasets, zero bancos e zero experimentos executados `(FATO DA PASTA)`.

---

## 3. Próximo Passo

Submeter `_WORKCOPY_MISSAO_01_REV5/` a nova auditoria independente. Somente após parecer sem bloqueadores formais **e** decisão expressa do responsável sobre os 16 itens `D-007` a `D-022` em `M0` poderá ser considerado o início de `M1`.
