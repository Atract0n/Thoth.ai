# THOTH_COGNITIVE_DESIGN_v0.4 — Especificação Formal Fechada do Núcleo Cognitivo e Memória (Resolução de B1-R3 a B5-R3 e S5)

**Projeto:** THOTH.ai  
**Componente:** Pilar B — `THOTH COGNITIVE` + Camada `MEMORY`  
**Versão:** 0.4 (Revisão REV4 pós-Auditoria Independente da REV3 — **não aprovada; zero código implementado**)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV4/THOTH_COGNITIVE_DESIGN_v0.4.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/` (v0.1), `_WORKCOPY_MISSAO_01_REV2/` (v0.2) e `_WORKCOPY_MISSAO_01_REV3/` (v0.3) `(FATO DA PASTA)`

> **Esclarecimento científico:** composição modular de engenharia sobre formalismos estabelecidos (Belnap–Dunn FDE, teoria elementar de intervalos, grafos positivos de justificativas e log append-only com DAG de linhagem). Não constitui nova lógica matemática nem alega inteligência geral `(PROPOSTA)`.

---

## 1. Registro de Alterações (`v0.3` → `v0.4` / REV4 — Fechamento Integral dos 6 Bloqueadores da REV3)

| Bloqueador REV3 | Solução Formal Aplicada em `v0.4` | Justificativa |
|---|---|---|
| **B1-R3 (FDE temporal)** | Removido o campo escalar global `raw_fde_value` de `Proposition`. `Proposition` passa a ser identidade estrutural atemporal (`timeless_scope = {domain, qualifiers}`), enquanto toda avaliação FDE é projetada por fatia temporal elementar em **`PropositionSlice(proposition_key, target_query_spec, segment_start_utc, segment_end_utc)`**. Consultas cujo resultado varia dentro de `query_interval` retornam `TEMPORALLY_SEGMENTED` com todas as fatias `slices[]`. Cache opcional indexado por `(proposition_key, target_spec_hash, seg_start, seg_end, head_event_seq)`. | Um único valor global não pode representar uma proposição que é `T` antes do overlap, `B` durante o overlap e `T` depois. |
| **B4-R3 (Ponte FDE por tipo funcional e negação parcial)** | Definida a avaliação Belnap–Dunn `{T, F, B, N}` estritamente sobre **proposições-alvo concretas** (`BOOLEAN`, `slot == v_target` em `EXCLUSIVE_ENUM`, `value_in(K)` em `NUMERIC_INTERVAL`, `text_equals` em `FREE_TEXT`), mais uma projeção separada de **consistência de slot (`slot_consistency_status`)** e a região factível exata `Feasible(S) = Intersecao(I_a) \ Uniao(J_b)` para `AFFIRM(I)` vs. `NEGATE(J)` com interseção parcial. | Formalizar `T, F, B, N` em slots funcionais e intervalos parcialmente negados sem misturar conceitos. |
| **B4-R3a (Caminho canônico de escopo)** | Unificado um único tipo **`Scope`** (`{domain, qualifiers, valid_from, valid_to}`) usado identicamente em `Claim.scope`, `Evidence.scope` e `ClaimCandidate.scope`, e `Proposition.timeless_scope` (`{domain, qualifiers}`) sem acessos a campos inexistentes. | Eliminar inconsistência entre `valid_from`/`valid_to` soltos e `c1.scope.domain`. |
| **B2-R3 (`ABSTAINED_UNIDENTIFIABLE` vinculado à consulta)** | Definido formalmente `M = (model_id, model_version, H_admissible, O_space, f_obs, g_query)`. `ABSTAINED_UNIDENTIFIABLE` só é emitido quando existem `h1, h2 in H_admissible` tais que `f_obs(h1) == f_obs(h2) == O_obs` **e `g_query(h1) != g_query(h2)`** sobre o exato `query_target` solicitado. Registrados `query_target`, `admissibility_basis`, `observation_model_version` e `observation_set_sha256`. | Evitar abstenção falsa quando apenas parâmetros irrelevantes (*nuisance*) não são identificáveis, mas a resposta consultada é única. |
| **B3/B4-R3 & S5 (`UNDERCUTS` temporal + justificativas alternativas)** | Removido `effective_status` escalar de `Evidence`. Definida a projeção temporal segmentada **`effective_status(e, S)`** pela interseção `e.scope`, `u.scope` e `query_interval`, garantindo que um undercutter em `[18:30, 19:00)` afeta apenas `[18:30, 19:00)`. Explicitado que invalidar uma justificativa `J1` preserva integralmente justificativas alternativas independentes `J2` para a mesma conclusão (`S5`). | Impedir que undercutters parciais no tempo destruam períodos válidos adjacentes ou apaguem rotas independentes de justificação. |
| **B5-R3 (Linhagem vs. hash global, canonicalização e concorrência)** | Separados **`parent_event_seq`** (FK `event_log(event_seq)`, com registro gênese `event_seq = 0`, linhagem de estado) e **`prev_global_event_sha256`** (cadeia global estrita apontando sempre para `event_seq - 1`), com serialização canônica **RFC 8785 (JCS)** antes do SHA-256 e escrita serializada em transação atômica **`BEGIN IMMEDIATE`** + guarda otimista opcional `expected_head_event_seq`. | Eliminar ambiguidade entre hash global e pai de estado em rollbacks e impedir condições de corrida em escrita concorrente. |

---

## 2. Esquema Canônico Unificado (`Scope`, `Proposition`, `PropositionSlice` e 7 Entidades) (`B1-R3`, `B4-R3a`)

### 2.1 Tipo Reutilizável Único `Scope` (Idêntico em Todos os Documentos e Contratos)
```json
{
  "domain": "planta_piloto",
  "qualifiers": {},
  "valid_from": "2026-12-07T18:00:00.000Z",
  "valid_to": "2026-12-07T20:00:00.000Z"
}
```
- `valid_to = null` representa `+infinito` (intervalo semiaberto `[valid_from, valid_to)`, ou instante pontual `[t, t]` quando `valid_from == valid_to`).
- Todos os timestamps são UTC ISO-8601 com precisão de milissegundos e sufixo `Z`.

### 2.2 Entidades Persistentes vs. Projeções Temporais

```mermaid
erDiagram
    PROPOSITION ||--o{ CLAIM : "agrupa_slot_ou_proposicao"
    PROPOSITION ||--o{ PROPOSITION_SLICE : "projeta_por_fatia_temporal"
    PROPOSITION ||--o{ CONFLICT : "registra_overlap_interval"
    SOURCE ||--o{ CLAIM : "origina"
    SOURCE ||--o{ EVIDENCE : "fundamenta"
    CLAIM ||--o{ EVIDENCE : "SUPPORTS_ou_CONTESTS"
    EVIDENCE ||--o{ EVIDENCE : "UNDERCUTS_1_nivel_segmentado"
    JUSTIFICATION ||--o{ EVIDENCE : "undercut_segmentado"
    CLAIM ||--o{ JUSTIFICATION : "conclui"
    INFERENCE ||--|| JUSTIFICATION : "produz"
```

1. **`Proposition` (identidade estrutural ATEMPORAL — SEM `raw_fde_value` global — `B1-R3`):**
   - `proposition_key` (PK — construção definida na Seção 3), `subject_id`, `predicate_id`, `value_domain_type` (`BOOLEAN`, `EXCLUSIVE_ENUM`, `NUMERIC_INTERVAL`, `FREE_TEXT`), `timeless_scope` (`{domain, qualifiers}`).
2. **`PropositionSlice` (projeção temporal por fatia elementar `S = [seg_start, seg_end)` — `B1-R3`):**
   - Chave de projeção/cache: `(proposition_key, target_query_spec_hash, segment_start_utc, segment_end_utc, head_event_seq)`.
   - Campos projetados: `target_query_spec` (proposição-alvo concreta consultada), `raw_fde_value` em `{T, F, B, N}`, `evidence_state` (`NO_EVIDENCE`, `SUPPORTED_ONLY`, `CONTESTED_ONLY`, `BOTH_ACTIVE`, `ALL_INVALIDATED`), `quarantine_state` (`NONE`, `UNVERIFIED_PROPOSAL`), `slot_consistency_status` (para slots funcionais), `feasible_region_json` (para `NUMERIC_INTERVAL`), `open_conflict_ids[]`, `active_claim_ids[]`, `preferred_hypothesis` (sempre `null` em v0.1).
   - **Regra de cache:** `PropositionSlice` é calculada sob demanda a partir de `ActivePath(head_event_seq)`; qualquer cache materializado é indexado por `head_event_seq` e invalidado imediatamente quando `head_event_seq` muda ou quando um evento altera `proposition_key` ou qualquer `Source` associada.
3. **`Source`:** `source_id`, `source_type`, `name`, `author_or_org`, `uri_or_location`, `acquired_at_utc`, `license_spdx`, `content_sha256`, `independence_group_id`, `reliability_tier`, `status` (`ACTIVE`, `COMPROMISED`, `REVOKED`).
4. **`Claim` (usa `Claim.scope` canônico — `B4-R3a`):** `claim_id`, `proposition_key`, `polarity` (`AFFIRM` ou `NEGATE`), `object_value`, `normalized_value_json`, **`scope` (`Scope` completo: `domain`, `qualifiers`, `valid_from`, `valid_to`)**, `origin_source_id`, `origin_type`, `quarantine_state`, `lifecycle_status`, `event_seq_created`, `event_seq_updated`. *(Nota: `claim_support_status` também é projetado por fatia temporal `S`.)*
5. **`Evidence` (usa `Evidence.scope` canônico e SEM `effective_status` escalar — `B3/B4-R3`):** `evidence_id`, `source_id`, `stance` (`SUPPORTS`, `CONTESTS`, `UNDERCUTS`), `claim_id`, `target_evidence_id` (nullable), `target_justification_id` (nullable), `evidence_kind`, `strength_class`, **`scope` (`Scope` completo)**, `method`, `excerpt_or_payload_hash`, `rationale`, **`intrinsic_status`** (`ASSERTED_ACTIVE` ou `RETRACTED_BY_SOURCE`), `created_at_utc`.
6. **`Inference`:** `inference_id`, `rule_id`, `rule_version`, `input_premises[]` (lista de `{proposition_key, target_query_spec, required_polarity}`), `derived_validity_interval` (`{start_utc, end_utc}` = interseção das fatias válidas das premissas), `output_claim_id`, `executed_at_utc`, `request_id`, `status`.
7. **`Justification`:** `justification_id`, `target_claim_id`, `target_proposition_key`, `inference_id`, `in_premises[]`, `validity_interval` (`{start_utc, end_utc}`), `evidence_ids[]`, `rule_id`, `rule_version`. *(Validade e undercut de `Justification` são avaliados por fatia temporal `S`; múltiplas justificativas independentes para a mesma conclusão combinam-se por disjunção — `S5`: basta 1 justificativa válida e não-undercut na fatia `S` para sustentar a conclusão!)*
8. **`Conflict`:** `conflict_id`, `proposition_key`, `conflicting_claim_ids[]`, `conflict_type` (`DIRECT_POLARITY`, `EXCLUSIVE_VALUE_MISMATCH`, `DISJOINT_NUMERIC_INTERVAL`, `INTERVAL_NEGATION_CONTRADICTION`), `overlap_interval` (`{start_utc, end_utc}`), `status` (`OPEN` ou `RESOLVED_BY_INVALIDATION`), `opened_at_event_seq`, `resolved_at_event_seq`, `resolution_revision_event_id`.
9. **`RevisionEvent` (no `event_log` — `B5-R3`):** detalhado na Seção 6.

---

## 3. Particionamento Temporal e `UNDERCUTS` Segmentado por Tempo (`B1-R3`, `B3/B4-R3`, `S5`)

### 3.1 Construção das Fatias Temporais Elementares `S_1, ..., S_m`
Dada uma consulta `(proposition_key, target_query_spec, query_interval = [q_start, q_end))`:
1. Coleta-se o conjunto `B` de todos os marcos temporais relevantes: `{q_start, q_end}` unido com `{c.scope.valid_from, c.scope.valid_to}` de todas as `Claims` ligadas a `proposition_key` (com `timeless_scope` idêntico) e `{e.scope.valid_from, e.scope.valid_to}` de todas as evidências e undercutters ligados a elas (restringidos ao interior de `[q_start, q_end)`).
2. Ordena-se `B` removendo duplicatas: `t_0 < t_1 < ... < t_m`. Cada fatia elementar é `S_i = [t_{i-1}, t_i)`.
3. Em cada fatia `S_i`, a cobertura temporal `covers(scope, S_i)` é constante (`scope.valid_from <= t_{i-1}` e `(scope.valid_to == null ou t_i <= scope.valid_to)`).

### 3.2 Projeção Temporal `effective_status(e, S)` para `Evidence` e `Justification` (`B3/B4-R3`)
Para uma evidência `e` e uma fatia elementar `S`:
- Se `not covers(e.scope, S)` -> `NOT_IN_SCOPE`.
- Senão, se `e.intrinsic_status == RETRACTED_BY_SOURCE` -> `RETRACTED`.
- Senão, se `Source[e.source_id].status != ACTIVE` -> `SOURCE_INVALIDATED`.
- Senão, calcula-se o conjunto de undercutters ativos **na fatia `S`**:
  `U(e, S) = { u | u.stance == UNDERCUTS, u.target_evidence_id == e.evidence_id, u.intrinsic_status == ASSERTED_ACTIVE, Source[u.source_id].status == ACTIVE, u.scope.domain == e.scope.domain, u.scope.qualifiers == e.scope.qualifiers, covers(u.scope, S) }`.
  *(Em v0.1, `UNDERCUTS` sobre `UNDERCUTS` continua proibido com `THOTH-ERR-SCHEMA-400` / `NESTED_UNDERCUT_UNSUPPORTED_IN_V01`.)*
- Se `U(e, S)` não é vazio -> `EFFECTIVE_UNDERCUT` (somente na fatia `S`!).
- Senão (`U(e, S)` vazio) -> **`EFFECTIVE_ACTIVE`** (na fatia `S`!).

**Exemplo temporal exato:** `E2` tem `scope = [18:00, 20:00)`. Undercutter `E5` tem `scope = [18:30, 19:00)` e `target_evidence_id = E2`. Consulta em `[18:00, 20:00)` gera 3 fatias:
- `S1 = [18:00, 18:30)`: `U(E2, S1) = vazio` -> `E2` é **`EFFECTIVE_ACTIVE`**.
- `S2 = [18:30, 19:00)`: `U(E2, S2) = {E5}` -> `E2` é **`EFFECTIVE_UNDERCUT`**.
- `S3 = [19:00, 20:00)`: `U(E2, S3) = vazio` -> `E2` é **`EFFECTIVE_ACTIVE`**.
Se `E5` for posteriormente retratada (`RETRACTED_BY_SOURCE`), `E2` reativa **exatamente** em `S2 = [18:30, 19:00)`, sem nunca ter sido alterada em `S1` ou `S3`.

**Justificativas alternativas (`S5`):** para uma conclusão `C_der` na fatia `S`, se existirem duas justificativas positivas independentes `J1` e `J2` cobrindo `S`, um undercutter `u(target_justification_id = J1)` invalida apenas `J1` na fatia `S`; como `J2` permanece válida e fundamentada em `S`, `C_der` mantém suporte ativo em `S` por meio de `J2`.

---

## 4. Ponte Formal Completa entre Tipos de Domínio e FDE `{T, F, B, N}` (`B4-R3`)

**Princípio fundamental (`B4-R3`):** todo valor Belnap–Dunn `raw_fde_value in {T, F, B, N}` em uma fatia `S` é calculado estritamente sobre uma **proposição-alvo booleana concreta `Q_target`**, a partir dos conjuntos `E+(Q_target, S)` e `E-(Q_target, S)` de evidências `EFFECTIVE_ACTIVE` (e justificativas positivas válidas) de fontes não-quarentenadas (`reliability_tier != TIER_0_PROPOSAL_QUARANTINE`):
- `E+ != vazio` e `E- == vazio` -> **`T`**
- `E+ == vazio` e `E- != vazio` -> **`F`**
- `E+ != vazio` e `E- != vazio` -> **`B`**
- `E+ == vazio` e `E- == vazio` -> **`N`**

### 4.1 Regras Exatas de Preenchimento de `E+` e `E-` por `value_domain_type`

| `value_domain_type` | Forma da Proposição-Alvo `Q_target` | Contribuição para `E+(Q_target, S)` | Contribuição para `E-(Q_target, S)` | Consistência de Slot (`slot_consistency_status`) e Conflitos |
|---|---|---|---|---|
| **`BOOLEAN`** | `pred(subj) == true` (chave `proposition_key` inclui `subject, predicate, timeless_scope`) | Qualquer `AFFIRM(true)` ativo na fatia `S`. | Qualquer `NEGATE(true)` ativo na fatia `S` *(onde `AFFIRM(false)` é normalizado para `NEGATE(true)` na entrada)*. | `Conflict(DIRECT_POLARITY)` quando `E+ != vazio` e `E- != vazio`. |
| **`EXCLUSIVE_ENUM`** | **`slot == v_target`** para um valor concreto `v_target in D_pred` | Qualquer `AFFIRM(v_target)` ativo em `S`. | (1) Qualquer `NEGATE(v_target)` ativo em `S`; **E** (2) qualquer `AFFIRM(v_other)` ativo em `S` com `v_other != v_target` *(axioma funcional de exclusividade: `slot == v_other` implica `slot != v_target`)*. *(Nota: `NEGATE(v_other)` não entra em `E+` nem `E-` para `v_target` no modo aberto conservador v0.1.)* | Visão separada do slot: `UNASSIGNED` (0 `AFFIRM`), `REFUTED_ONLY` (só `NEGATE`), `CONSISTENT_UNIQUE` (exatamente 1 valor `v` com `Q(v)==T`), ou `CONFLICTING_VALUES` (>=2 valores distintos afirmados -> `Conflict(EXCLUSIVE_VALUE_MISMATCH)`). |
| **`NUMERIC_INTERVAL`** *(unidade SI canônica; dimensões incompatíveis rejeitadas com `400`)* | **`value_in(K)`** para um intervalo-alvo `K = [k_min, k_max]` em `unit_si` | Qualquer `AFFIRM(I)` ativo em `S` tal que **`I` é subconjunto de `K`** (`I_min >= k_min` e `I_max <= k_max`). | (1) Qualquer `AFFIRM(I)` ativo em `S` tal que **`I` é disjunto de `K`** (`max(I_min, k_min) > min(I_max, k_max)`); **E** (2) qualquer `NEGATE(J)` ativo em `S` tal que **`K` é subconjunto de `J`** (`J_min <= k_min` e `J_max >= k_max`). *(Se `I` ou `J` apenas intersectam parcialmente `K` sem inclusão nem disjunção, não entram em `E+` nem em `E-` para `value_in(K)`.)* | Região factível exata na fatia `S`: **`Feasible(S) = Intersecao(todos I_a de AFFIRM ativos) \ Uniao(todos J_b de NEGATE ativos)`**. Se há `AFFIRM` e `Feasible(S) != vazio` -> **`CONSISTENT_FEASIBLE_REGION`** (ex.: `AFFIRM([10, 20])` + `NEGATE([15, 25])` gera `Feasible(S) = [10, 15)`, **sem conflito!**). Se `Intersecao(I_a) == vazio` -> `Conflict(DISJOINT_NUMERIC_INTERVAL)`. Se `Intersecao(I_a) != vazio` mas `Feasible(S) == vazio` (i.e., `Intersecao(I_a)` coberta por `Uniao(J_b)`) -> **`Conflict(INTERVAL_NEGATION_CONTRADICTION)`**. |
| **`FREE_TEXT`** *(conservador v0.1)* | `text_equals(canonical_text)` (`NFC` + casefold + espaços colapsados) | `AFFIRM(canonical_text)` ativo em `S`. | `NEGATE(canonical_text)` ativo em `S`. | Textos normalizados distintos têm `proposition_key` distintos em v0.1 (sem NLI automática); conflito apenas por `DIRECT_POLARITY` no texto idêntico. |

### 4.2 Resumo de Consulta Multi-Fatia e Regras Positivas
- Se todas as fatias elementares `S_1..S_m` dentro de `query_interval` têm o mesmo `raw_fde_value` e mesma decisão, `QueryDecision` retorna estado uniforme (`SUSTAINED`, `CONTESTED`, `ABSTAINED_UNRESOLVED_CONFLICT`, `ABSTAINED_INSUFFICIENT_EVIDENCE`, `ABSTAINED_UNIDENTIFIABLE` ou `QUARANTINED_PROPOSAL`) + `slices[]`.
- Se `raw_fde_value` varia entre fatias dentro de `query_interval`, `QueryDecision` retorna **`decision_status = TEMPORALLY_SEGMENTED`** contendo o array ordenado `slices[]` (cada fatia com seu próprio `raw_fde_value`, `decision_status` e `open_conflict_ids`).
- Regras positivas `[(prop_1, target_1, pol_1), ..., (prop_k, target_k, pol_k)] => (prop_out, target_out, pol_out)` disparam **exclusivamente** sobre os segmentos temporais de interseção onde todas as premissas possuem `raw_fde_value == required_truth` (`T` para `AFFIRM`, `F` para `NEGATE`), `quarantine_state == NONE` e nenhum conflito aberto. Sobre esse núcleo positivo em cada fatia, o ponto fixo mínimo bottom-up permanece `O(V + E)`.

---

## 5. Definição Formal de `ABSTAINED_UNIDENTIFIABLE` Vinculada à Resposta Consultada (`B2-R3`)

Um modelo formal de observação é especificado pela tupla `M = (model_id, model_version, H_admissible, admissibility_basis, O_space, f_obs, g_query)`, onde:
- `H_admissible`: conjunto explícito de hipóteses admissíveis sob `admissibility_basis`;
- `O_obs`: conjunto completo das observações verificadas disponíveis (com `observation_set_sha256`);
- `f_obs: H_admissible -> O_space`: mapa observacional completo;
- `g_query: H_admissible -> AnswerSpace`: projeção específica para o **`query_target`** consultado.

**Condição necessária e suficiente para `ABSTAINED_UNIDENTIFIABLE`:** existem pelo menos duas hipóteses `h1, h2 in H_admissible` tais que:
1. `f_obs(h1) == O_obs` **e** `f_obs(h2) == O_obs` (ambas compatíveis com todas as observações disponíveis); **E**
2. **`g_query(h1) != g_query(h2)`** (as duas hipóteses divergem especificamente na resposta solicitada pelo `query_target`).

**Caso de controle obrigatório (parâmetro irrelevante não identificável, mas consulta identificável):** se `O_obs = {x + y = 10}` e `H_admissible` contém `h1 = (x=4, y=6, z=1)` e `h2 = (x=5, y=5, z=1)`:
- Para `query_target = "x"`: `g_query(h1) = 4 != 5 = g_query(h2)` -> **`ABSTAINED_UNIDENTIFIABLE`**.
- Para `query_target = "2*(x + y)"` ou `"z"`: `g_query(h)` é constante (`20` ou `1`) sobre todos os `h in H_admissible` compatíveis com `O_obs` -> **IDENTIFICÁVEL (`SUSTAINED` sob modelo `M`, NÃO `ABSTAINED_UNIDENTIFIABLE`)**!

---

## 6. Linhagem de Estado vs. Cadeia Global, Canonicalização RFC 8785 e Concorrência SQLite (`B5-R3`)

### 6.1 Separação Formal dos Dois Vínculos no `event_log`
Para eliminar qualquer confusão entre linhagem de rollback e ordem global append-only:
1. **Registro Gênese obrigatório (`event_seq = 0`):** inserido atomicamente na inicialização do banco com `parent_event_seq = NULL`, `epoch_id = 0`, `event_type = 'GENESIS'`, `prev_global_event_sha256 = 'GENESIS_ZERO_ANCHOR'`, `event_sha256 = sha256(JCS(genesis_struct))`.
2. **Vínculo 1 — Linhagem de Estado (`parent_event_seq`):**
   - Coluna SQLite: `parent_event_seq INTEGER REFERENCES event_log(event_seq)` com restrições `CHECK ((event_seq = 0 AND parent_event_seq IS NULL) OR (event_seq > 0 AND parent_event_seq IS NOT NULL AND parent_event_seq < event_seq))`.
   - Em evento normal `n`: `parent_event_seq = head_pointer.head_event_seq`.
   - Em rollback `m` para alvo `k` (`0 <= k < m`): `parent_event_seq = k` (com `target_event_seq = k`, `epoch_id = current_epoch_id + 1`).
   - `ActivePath(h)` segue exclusivamente `parent_event_seq` até `0` (ignorando nós `GENESIS` e `ROLLBACK_CHECKPOINT_SWITCH`).
3. **Vínculo 2 — Cadeia Global de Auditoria (`prev_global_event_sha256`):**
   - Para todo `event_seq = n >= 1`, `prev_global_event_sha256` aponta **SEMPRE** para o `event_sha256` da linha global imediatamente anterior `event_seq = n - 1` (ordem física de inserção, **nunca** `parent_event_seq`!).
   - Adicionalmente, `parent_state_event_sha256` armazena o `event_sha256` da linha `parent_event_seq`, mantendo ambos os grafos explicitamente verificáveis de forma independente!

### 6.2 Serialização Canônica Determinística Antes do SHA-256 (RFC 8785 / JCS)
- **Codificação:** UTF-8 sem BOM; todas as strings normalizadas em **Unicode NFC**.
- **Objetos JSON:** chaves ordenadas lexicograficamente (`sort_keys=True`), sem espaços supérfluos (`separators=(",", ":")`), `ensure_ascii=False`.
- **Números e Nulls:** inteiros sem casa decimal; `NaN`/`Infinity` proibidos (`allow_nan=False`); floats em campos de hash formatados segundo RFC 8785 (ou representados como strings decimais canônicas exatas); campos nulos incluídos explicitamente como `null` na estrutura canônica fixa.
- **Timestamps:** UTC ISO-8601 com milissegundos e `Z` (`YYYY-MM-DDTHH:MM:SS.mmmZ`).
- **Estrutura exata coberta por `event_sha256`:** `{event_seq, parent_event_seq, epoch_id, event_type, target_event_seq, timestamp_utc, actor, request_id, idempotency_key, prev_global_event_sha256, parent_state_event_sha256, payload_canonical}`.

### 6.3 Transação Atômica e Serialização Concorrente no SQLite Local
- **Configuração obrigatória da conexão:** banco ativo apenas em disco local (jamais escrita concorrente em Google Drive FUSE), `PRAGMA journal_mode = WAL`, `PRAGMA foreign_keys = ON`, `PRAGMA synchronous = FULL`, `PRAGMA busy_timeout = 5000`.
- **Protocolo de escrita atômica (escritor único serializado + CAS opcional):**
  1. Abrir transação com **`BEGIN IMMEDIATE`** (adquire lock `RESERVED` antes de ler `MAX(event_seq)` e `head_pointer`, prevenindo condições de corrida TOCTOU).
  2. Se o chamador forneceu `expected_head_event_seq` e `expected_head_event_seq != head_pointer.head_event_seq`, abortar com `ROLLBACK` e retornar `THOTH-ERR-CONFLICT-409` (para retry controlado).
  3. Validar idempotência (`idempotency_ledger`) e nonce anti-replay (`used_attestation_nonces`) dentro da mesma transação.
  4. Calcular `event_seq = last_seq + 1`, `prev_global_event_sha256`, `parent_state_event_sha256` e `event_sha256` sobre JCS.
  5. Inserir em `event_log`, atualizar `head_pointer` e `idempotency_ledger`, e executar **`COMMIT`** atomicamente.
- **Backup WAL e Privacidade Episódica:** backups ao Drive usam obrigatoriamente `sqlite3.Connection.backup()` ou `PRAGMA wal_checkpoint(TRUNCATE)` + fechamento limpo com teste real de restauração (`EXP-C8b`); cadeia SHA-256 local detecta corrupção acidental (não substitui assinatura/ancoragem externa contra adulteração deliberada por ator com permissão de escrita); persistência de conversas reais na Memória Episódica permanece bloqueada até aprovação de `P-EPI-01` (LGPD).
