# THOTH_COGNITIVE_DESIGN_v0.3 — Especificação Formal Revisada do Núcleo Cognitivo e Memória (Resolução de B1–B5)

**Projeto:** THOTH.ai  
**Componente:** Pilar B — `THOTH COGNITIVE` + Camada `MEMORY`  
**Versão:** 0.3 (Revisão REV3 pós-Auditoria Independente da REV2 — **não aprovada; zero código implementado**)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV3/THOTH_COGNITIVE_DESIGN_v0.3.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/THOTH_COGNITIVE_DESIGN_v0.1.md` e `_WORKCOPY_MISSAO_01_REV2/THOTH_COGNITIVE_DESIGN_v0.2.md` `(FATO DA PASTA)`

> **Esclarecimento científico obrigatório:** o desenho cognitivo aqui especificado é uma **composição modular de engenharia baseada em formalismos clássicos conhecidos** (Belnap–Dunn FDE, grafos positivos de justificativas, e extensões futuras de revisão/argumentação). Não constitui nova lógica matemática nem alega inteligência geral `(PROPOSTA)`.

---

## 1. Registro de Alterações (`v0.2` → `v0.3` / REV3 — Resolução Integral de B1–B5, M3, M4 e M7)

| Bloqueador / Item | Mudança Realizada em `v0.3` | Justificativa |
|---|---|---|
| **B1 — Localização do FDE (`Proposition` vs. `Claim`)** | Introduzido o registro canônico sem polaridade **`Proposition`** (chave `proposition_key`) como único detentor de `raw_fde_value in {T, F, B, N}`, `evidence_state` e `open_conflict_ids`. `Claim` assinado (`AFFIRM` ou `NEGATE`) guarda apenas suporte/proveniência próprios (`claim_support_status`). Regras positivas referenciam pares `(proposition_key, required_polarity)` e bloqueiam sempre que `Proposition.raw_fde_value == B`. | Impedir que `Claim(+p)` e `Claim(-p)` aparentem ambos ter status individual `T` e disparem derivações indevidas. |
| **B2 & M4 — Separação de Abstenções** | Separados 3 códigos estritos em `QueryDecision.decision_status`: **`ABSTAINED_UNRESOLVED_CONFLICT`** (para `B`), **`ABSTAINED_INSUFFICIENT_EVIDENCE`** (para `N`) e **`ABSTAINED_UNIDENTIFIABLE`** (reservado exclusivamente a casos com modelo formal de observação `M: H -> O` demonstrando `M(h1) == M(h2) == O_obs`). | Conflito aberto (`B`), falta de evidência (`N`) e não-identificabilidade matemática são condições distintas. |
| **B3 — `UNDERCUTS` Reativável e Limite de Encadeamento** | Separado `intrinsic_status` (persistido: `ASSERTED_ACTIVE`, `RETRACTED_BY_SOURCE`, `SOURCE_REVOKED`) de `effective_status` (projetado dinamicamente do conjunto `U(e)` de undercutters ativos). Se todos os undercutters forem revogados/invalidados, o alvo volta a `EFFECTIVE_ACTIVE` (exceto se `RETRACTED_BY_SOURCE`). **Proibido explicitamente `UNDERCUTS` sobre `UNDERCUTS` no v0.1 (`M2-B`)** — adiado para v0.2+ (Dung). | Impedir destruição permanente de evidência válida quando um undercutter é posteriormente retirado ou comprometido; evitar ciclos de ataques sem framework de Dung. |
| **B4 — Semântica de Conflito por Tipo de Dado e Escopo** | Especificadas regras completas para `BOOLEAN`, `EXCLUSIVE_ENUM`, `NUMERIC_INTERVAL` (conversão de unidade SI, rejeição de dimensões incompatíveis, interseção de intervalos) e `FREE_TEXT` (regra conservadora v0.1), além de sobreposição parcial de escopo temporal (`overlap_interval`) e igualdade de `domain`/`qualifiers`. | Definir deterministicamente quando `proposition_key` coincide e quando abre `Conflict`. |
| **B5 — Rollback Multi-Época Sem Bugs de União de Intervalos** | Substituída a união de `annulled_seq_range` por **árvore/DAG imutável de ponteiro `parent_event_seq`** no `event_log` com restrição `CHECK (parent_event_seq < event_seq)` e caminho ativo único `ActivePath(head_seq)`. | Resolver com rigor rollback aninhado, rollback de rollback e novos eventos após múltiplas restaurações. |
| **M3 & M7** | Substituída alegação forte de prova universal por **"testando completude no escopo modelado"**; todas as fórmulas escritas em notação UTF-8/ASCII inequívoca (zero LaTeX vulnerável à extração do Drive) e zero caracteres pipe dentro de células de tabela. | Rigor metodológico e integridade visual/textual no Drive. |

---

## 2. Escopo Escalonado: M2-B (v0.1 Positivo Mínimo) vs. Iteração Futura v0.2+

- **Em `M2-B` (v0.1 em CPU):** `Proposition` + 7 entidades (`Source`, `Claim`, `Evidence`, `Justification`, `Conflict`, `Inference`, `RevisionEvent`), valoração Belnap–Dunn pura (`raw_fde_value in {T, F, B, N}`), quarentena ortogonal (`quarantine_state`), projeção reativável de `UNDERCUTS` de 1 nível (sem `UNDERCUTS` aninhado), regras **estritamente positivas explícitas** (`in_premises` apenas), algoritmo positivo de ponto fixo (`O(|V| + |E|)` restrito a esse núcleo positivo), 3 códigos de abstenção distintos, SQLite local com DAG de rollback e backup WAL testado.
- **Adiado explicitamente para `v0.2+`:** regras derrotáveis com `OUT-premises`, `UNDERCUTS` aninhado / cadeias de ataque (Dung, 1995), política de preferência operacional `P-REV-01` (sem reescrever `raw_fde_value`), revisão de base estilo Hansson/AGM e calibração estatística.

---

## 3. Modelo Canônico de Dados: `Proposition` + 7 Entidades Operacionais (`B1`, `B3`, `B4`)

```mermaid
erDiagram
    PROPOSITION ||--o{ CLAIM : "agrupa_polaridades"
    PROPOSITION ||--o{ CONFLICT : "registra_incompatibilidade"
    SOURCE ||--o{ CLAIM : "origina"
    SOURCE ||--o{ EVIDENCE : "fundamenta"
    CLAIM ||--o{ EVIDENCE : "recebe_SUPPORTS_ou_CONTESTS"
    EVIDENCE ||--o{ EVIDENCE : "undercuts_1_nivel_v01"
    JUSTIFICATION ||--o{ EVIDENCE : "undercut_by"
    CLAIM ||--o{ JUSTIFICATION : "conclui"
    INFERENCE ||--|| JUSTIFICATION : "produz"
    EVIDENCE ||--o{ REVISION_EVENT : "dispara"
```

### 3.1 Entidade Canônica `Proposition` (Detentora Única de `raw_fde_value` — `B1`) `(PROPOSTA)`
- `proposition_key` (PK — **sem polaridade**; construção exata definida na Seção 4).
- `subject_id`, `predicate_id`, `value_domain_type` (`BOOLEAN`, `EXCLUSIVE_ENUM`, `NUMERIC_INTERVAL`, `FREE_TEXT`), `canonical_scope` (`domain`, `qualifiers`).
- **`raw_fde_value`** em `{T, F, B, N}` — **calculado e armazenado exclusivamente aqui** a partir do conjunto de evidências efetivamente ativas (`effective_status == EFFECTIVE_ACTIVE`) e justificativas válidas sobre todas as `Claims` associadas a esta proposição/escopo.
- `evidence_state` em `{NO_EVIDENCE, SUPPORTED_ONLY, CONTESTED_ONLY, BOTH_ACTIVE, ALL_INVALIDATED}`.
- `quarantine_state` em `{NONE, UNVERIFIED_PROPOSAL}` (ortogonal aos 4 valores FDE).
- `preferred_hypothesis`: sempre `null` em v0.1 (reservado para política explícita em v0.2+).
- `open_conflict_ids[]`, `last_event_seq`.

### 3.2 As 7 Entidades Operacionais (Esquema Corrigido) `(PROPOSTA)`
1. **`Source`:** `source_id`, `source_type`, `name`, `author_or_org`, `uri_or_location`, `acquired_at_utc`, `license_spdx`, `content_sha256`, `independence_group_id`, `reliability_tier` (`TIER_1_VERIFIED_PRIMARY`, `TIER_2_CORROBORATED`, `TIER_3_UNVERIFIED_EXTERNAL`, `TIER_0_PROPOSAL_QUARANTINE`), `status` (`ACTIVE`, `COMPROMISED`, `REVOKED`).
2. **`Claim` (afirmação assinada — NÃO guarda `raw_fde_value`):** `claim_id`, `proposition_key` (FK para `Proposition`), `polarity` (`AFFIRM` ou `NEGATE`), `object_value`, `normalized_value_json`, `valid_from`, `valid_to` (`null` representa `+infinito`), `origin_source_id`, `origin_type` (`ASSERTED_SOURCE`, `DERIVED_INFERENCE`, `NEURAL_PROPOSAL`), **`claim_support_status`** (`DIRECTLY_SUPPORTED`, `DERIVED_SUPPORTED`, `UNSUPPORTED`, `ALL_SUPPORT_UNDERCUT`, `RETRACTED`), `quarantine_state` (`NONE`, `UNVERIFIED_PROPOSAL`), `lifecycle_status` (`ACTIVE`, `SUPERSEDED`, `RETRACTED`), `event_seq_created`, `event_seq_updated`.
3. **`Evidence` (separação `intrinsic_status` vs. `effective_status` — `B3`):**
   - `evidence_id`, `source_id`, `stance` (`SUPPORTS`, `CONTESTS`, `UNDERCUTS`), `claim_id`, `target_evidence_id` (nullable), `target_justification_id` (nullable), `evidence_kind`, `strength_class`, `scope`, `method`, `excerpt_or_payload_hash`, `rationale`, `created_at_utc`.
   - **`intrinsic_status` (persistido no evento):** `ASSERTED_ACTIVE` ou `RETRACTED_BY_SOURCE`.
   - **`effective_status` (projetado dinamicamente):** `EFFECTIVE_ACTIVE`, `EFFECTIVE_UNDERCUT`, `RETRACTED` ou `SOURCE_INVALIDATED`.
   - **Restrições normativas de `UNDERCUTS` em v0.1 (`M2-B`):**
     - Exatamente um entre `target_evidence_id` e `target_justification_id` deve ser não nulo quando `stance == UNDERCUTS` (ambos `null` em `SUPPORTS`/`CONTESTS`).
     - O alvo deve existir no estado ativo (`ActivePath`), estar em escopo compatível, não ser a própria evidência (proibido auto-undercut) e atender às regras de elegibilidade de invalidação (`RETRACTION_NOTICE` da fonte dona ou `DIAGNOSTIC_INVALIDATION` de fonte `TIER_1_VERIFIED_PRIMARY` independente).
     - **Política de encadeamento em v0.1 (`allow_nested_undercuts_v01 = false`):** é **explicitamente proibido** criar `Evidence(stance = UNDERCUTS)` cujo `target_evidence_id` aponte para outra evidência com `stance == UNDERCUTS` (rejeitado com `THOTH-ERR-SCHEMA-400` / `NESTED_UNDERCUT_UNSUPPORTED_IN_V01`). Um undercutter em v0.1 é invalidado apenas por `RETRACTION_NOTICE` de sua fonte ou por `Source.status in {COMPROMISED, REVOKED}` — garantindo aciclicidade estrita da projeção de undercutters em v0.1. Ataques em cadeia (`UNDERCUTS` sobre `UNDERCUTS`) exigem framework formal de Dung e ficam adiados para v0.2+.
   - **Semântica exata de reativação (`B3`):** seja `U(e)` o conjunto de evidências `u` com `u.stance == UNDERCUTS`, `u.target_evidence_id == e.evidence_id`, `u.intrinsic_status == ASSERTED_ACTIVE` e `Source[u.source_id].status == ACTIVE`. Então:
     - Se `e.intrinsic_status == RETRACTED_BY_SOURCE` -> `e.effective_status = RETRACTED` (nunca reativa por remoção de undercutter).
     - Senão, se `Source[e.source_id].status != ACTIVE` -> `e.effective_status = SOURCE_INVALIDATED`.
     - Senão, se `U(e)` não está vazio -> `e.effective_status = EFFECTIVE_UNDERCUT`.
     - Senão (`U(e)` vazio) -> **`e.effective_status = EFFECTIVE_ACTIVE`** (reativação automática quando todos os undercutters válidos são retirados ou suas fontes são comprometidas/revogadas!).
     - A mesma regra aplica-se a `Justification.is_undercut`: é `true` se e somente se existir ao menos um undercutter efetivamente ativo apontando para `target_justification_id`.
4. **`Inference`:** `inference_id`, `rule_id`, `rule_version`, `input_premises[]` (lista de pares `{proposition_key, required_polarity}`), `output_claim_id`, `executed_at_utc`, `request_id`, `status` (`APPLIED`, `BLOCKED_CONFLICT`, `BLOCKED_CYCLE`, `BLOCKED_INSUFFICIENT`, `BLOCKED_QUARANTINE`, `INVALIDATED`).
5. **`Justification`:** `justification_id`, `target_claim_id`, `target_proposition_key`, `inference_id`, `in_premises[]` (pares `{proposition_key, required_polarity}` — somente positivos no v0.1), `evidence_ids[]`, `rule_id`, `rule_version`, `is_grounded` (bool), `is_undercut` (bool projetado), `is_valid` (bool).
6. **`Conflict`:** `conflict_id`, `proposition_key`, `conflicting_claim_ids[]` (2 ou mais), `conflict_type` (`DIRECT_POLARITY`, `EXCLUSIVE_VALUE_MISMATCH`, `DISJOINT_NUMERIC_INTERVAL`), `overlap_interval` (`{start_utc, end_utc}`, capturando interseção temporal exata), `status` (`OPEN` ou `RESOLVED_BY_INVALIDATION` — nunca abstenção), `opened_at_event_seq`, `resolved_at_event_seq` (nullable), `resolution_revision_event_id` (nullable).
7. **`RevisionEvent` (no `event_log` DAG — `B5`):** `event_seq` (PK monotônica), `parent_event_seq` (`CHECK (parent_event_seq < event_seq)`), `epoch_id`, `event_type` (`EVIDENCE_ADDED`, `EVIDENCE_RETRACTED`, `UNDERCUT_ADDED`, `SOURCE_STATUS_CHANGED`, `CONFLICT_OPENED`, `CONFLICT_RESOLVED`, `ROLLBACK_CHECKPOINT_SWITCH`), `target_event_seq` (nullable, somente em rollback), `trigger_evidence_id`, `affected_proposition_keys[]`, `rationale`, `actor`, `request_id`, `timestamp_utc`, `prev_audit_sha256`, `event_sha256`.

---

## 4. Semântica Completa de Conflito por Tipo de Dado e Escopo Temporal (`B4`) `(PROPOSTA)`

### 4.1 Regras de Igualdade de `proposition_key` e Sobreposição de Escopo
1. **Escopo compatível (pré-condição obrigatória para conflito):** duas `Claims` `c1` e `c2` sobre `(subject_id, predicate_id)` possuem escopo sobreposto se e somente se:
   - `c1.scope.domain == c2.scope.domain` (normalizado em minúsculas/NFC);
   - `c1.scope.qualifiers == c2.scope.qualifiers` (dicionário canônico ordenado; qualificadores distintos não conflitam em v0.1 salvo regra de equivalência explícita);
   - Interseção temporal não vazia: dados `[s1, e1)` e `[s2, e2)` (com `valid_to = null` interpretado como `+infinito`), exige-se `max(s1, s2) < min(e1, e2)` (ou `s1 == s2` para eventos pontuais instantâneos).
2. **Sobreposição temporal parcial:** se `c1` vale em `[2025-01, 2026-06)` e `c2` incompatível vale em `[2026-01, 2027-01)`, abre-se `Conflict` com `overlap_interval = [2026-01, 2026-06)`. Consultas restritas a `[2025-01, 2026-01)` veem apenas `c1` (`T`), consultas em `[2026-06, 2027-01)` veem apenas `c2` (`T`), e consultas que intersectam `[2026-01, 2026-06)` veem conflito `B` (`OPEN`).
3. **Construção de `proposition_key`:**
   - Para `BOOLEAN` e `FREE_TEXT`: `proposition_key = sha256(subject_id | predicate_id | canonical_value | domain | sorted_qualifiers)` (chave inclui o valor canônico; polaridade `AFFIRM`/`NEGATE` fica de fora).
   - Para slots funcionais (`EXCLUSIVE_ENUM` e `NUMERIC_INTERVAL`): `proposition_key = sha256(subject_id | predicate_id | domain | sorted_qualifiers)` (chave funcional sem o valor, pois valores incompatíveis para o mesmo slot competem entre si).

### 4.2 Tabela de Igualdade e Incompatibilidade por `value_domain_type`

| `value_domain_type` | Normalização Canônica | Condição de Compatibilidade | Condição de Conflito (`Conflict` aberto + `raw_fde_value = B`) |
|---|---|---|---|
| **`BOOLEAN`** | Valor normalizado para `true`; `AFFIRM(false)` é normalizado para `(value=true, polarity=NEGATE)`. | Mesma polaridade efetiva no escopo sobreposto. | Evidência efetivamente ativa para `AFFIRM(true)` **e** para `NEGATE(true)` no mesmo `proposition_key` e intervalo sobreposto (`DIRECT_POLARITY`). |
| **`EXCLUSIVE_ENUM`** | Token pertencente ao conjunto finito declarado `D_pred` do predicado (casefold/NFC). | Mesmo valor `v1 == v2` com mesma polaridade, ou `NEGATE(v1)` junto com `AFFIRM(v2)` para `v1 != v2`. | `AFFIRM(v1)` e `AFFIRM(v2)` com `v1 != v2` (`EXCLUSIVE_VALUE_MISMATCH`), **ou** `AFFIRM(v1)` e `NEGATE(v1)` (`DIRECT_POLARITY`). |
| **`NUMERIC_INTERVAL`** | Representado como `{min_si, max_si, unit_si}` após conversão determinística para unidade SI canônica do predicado (`x +/- tol` vira `[x - tol, x + tol]`). **Dimensões físicas incompatíveis (ex.: `K` vs. `m`) são rejeitadas na entrada com `THOTH-ERR-SCHEMA-400`.** | Dois `AFFIRM` `[a1, b1]` e `[a2, b2]` com **interseção não vazia** (`max(a1, a2) <= min(b1, b2)`): são compatíveis (refinamento consistente; sobreposição parcial `[10, 20]` e `[15, 25]` não abre contradição estrita). | Dois `AFFIRM` com **interseção vazia** (`max(a1, a2) > min(b1, b2)` -> `DISJOINT_NUMERIC_INTERVAL`), **ou** `AFFIRM(I)` e `NEGATE(I)` sobre o mesmo intervalo. |
| **`FREE_TEXT`** *(conservador em v0.1)* | Unicode `NFC` + casefold + colapso de espaços múltiplos. | Textos normalizados diferentes em v0.1 **não** são julgados contraditórios automaticamente (geram `proposition_key` distintos — evita inferência semântica/NLI não suportada no v0.1). | Apenas textos normalizados **idênticos** com polaridades opostas (`AFFIRM` vs. `NEGATE` -> `DIRECT_POLARITY`). |

---

## 5. Valoração FDE Pura, 3 Códigos de Abstenção (`B2`) e Algoritmo Positivo v0.1

### 5.1 Tabela de Valoração em `Proposition` e Saída em `QueryDecision` (`B1` e `B2`)

Para uma consulta sobre `(proposition_key, query_interval)` considerando apenas evidências com `effective_status == EFFECTIVE_ACTIVE` de fontes com `reliability_tier != TIER_0_PROPOSAL_QUARANTINE`:

| Condição sobre Evidências Efetivamente Ativas (no intervalo consultado) | `Proposition.raw_fde_value` | `quarantine_state` | `Conflict.status` | `QueryDecision.decision_status` |
|---|---|---|---|---|
| Suporte ativo apenas para o lado positivo (`E+ != vazio, E- == vazio`) | **`T`** | `NONE` | — | **`SUSTAINED`** |
| Evidência ativa apenas contrária (`E+ == vazio, E- != vazio`) | **`F`** | `NONE` | — | **`CONTESTED`** |
| Evidência ativa incompatível nos dois lados (`E+ != vazio` e `E- != vazio`, ou valores/intervalos disjuntos) | **`B`** | `NONE` | **`OPEN`** | **`ABSTAINED_UNRESOLVED_CONFLICT`** |
| Nenhuma evidência ativa independente e sem proposta em quarentena | **`N`** | `NONE` | — | **`ABSTAINED_INSUFFICIENT_EVIDENCE`** |
| Nenhuma evidência ativa independente, porém há proposta neural/adaptada em quarentena | **`N`** | **`UNVERIFIED_PROPOSAL`** | — | **`QUARANTINED_PROPOSAL`** |
| **Modelo formal de observação `M: H -> O` anexado à consulta demonstra `M(h1) == M(h2) == O_obs` para `h1 != h2` (equivalência observacional)** | (`N` ou múltiplas hipóteses consistentes) | `NONE` | — *(ou `OPEN` se conflitarem)* | **`ABSTAINED_UNIDENTIFIABLE`** *(listando a observação discriminante ausente)* |

### 5.2 Regras Positivas Explícitas e Algoritmo de Ponto Fixo (`B1` e `M3`)
- Cada regra positiva `R` na Memória Procedural tem formato `[(prop_key_1, pol_1), ..., (prop_key_k, pol_k)] => (prop_key_out, pol_out)`.
- **Guarda anti-conflito no nível de `Proposition` (`B1`):** uma premissa `(k, AFFIRM)` só é satisfeita se `Proposition[k].raw_fde_value == T`, `quarantine_state == NONE` e `open_conflict_ids == []`; uma premissa `(k, NEGATE)` só é satisfeita se `Proposition[k].raw_fde_value == F`, `quarantine_state == NONE` e `open_conflict_ids == []`. Se `Proposition[k].raw_fde_value == B`, **nenhuma das duas polaridades dispara**!
- **Complexidade delimitada:** sobre esse subconjunto estritamente positivo (sem `OUT-premises` e sem `UNDERCUTS` aninhado), o cálculo de ponto fixo mínimo bottom-up por contagem de premissas tem complexidade `O(|V| + |E|)`. Essa garantia vale exclusivamente para esse algoritmo positivo de v0.1.
- **Estabilidade condicional (`M3`):** a propagação incremental preserva nós fora do fecho de dependentes condicionalmente à presença de todas as dependências relevantes no grafo (arestas `Source -> Evidence -> Claim -> Proposition -> Justification` e índices de escopo/valor exclusivo); `EXP-C5` **testa a completude no escopo modelado** (não alega prova matemática universal fora do escopo modelado).

---

## 6. Rollback Formal Multi-Época por DAG Imutável (`B5`) e SQLite WAL Seguro

### 6.1 Modelo de Linhagem `parent_event_seq < event_seq` (Zero Bugs de União de Intervalos) `(PROPOSTA)`
No lugar de unir intervalos anulados (que falha em rollbacks aninhados ou rollback de rollback), o `event_log` no SQLite forma uma **árvore/DAG append-only com ponteiro para o pai**:
- Restrição física SQLite: `CHECK (parent_event_seq >= 0 AND parent_event_seq < event_seq)`.
- Ponteiro de cabeça atual armazenado em tabela `head_pointer(head_event_seq, current_epoch_id)`.
- **Evento normal `seq = n`:** grava `parent_event_seq = head_event_seq`, mantém `epoch_id = current_epoch_id`, atualiza `head_event_seq = n`.
- **Evento de rollback `seq = m` (`event_type = ROLLBACK_CHECKPOINT_SWITCH`, `target_event_seq = k`):**
  - Valida que `0 <= k < m` e que `k` existe no `event_log`.
  - **Política explícita de ramos (`allow_cross_branch_restore = true` para operador autenticado):** permite restaurar qualquer snapshot histórico `k` (inclusive desfazer um rollback anterior apontando para um evento de ramo prévio!).
  - Grava evento imutável `seq = m` com **`parent_event_seq = k`**, `epoch_id = current_epoch_id + 1`, atualiza `head_event_seq = m`.
- **Caminho Ativo Único `ActivePath(h)`:** inicia em `cur = h`; enquanto `cur > 0`, coleta `cur` e segue `cur = event[cur].parent_event_seq`; inverte a lista e filtra nós de metadado `ROLLBACK_CHECKPOINT_SWITCH`.
- **Provas imediatas de correção sobre os casos de `B5`:**
  1. *Rollback simples (`1->2->3->4`, rollback `5` p/ `2`):* `parent(5)=2` -> `ActivePath(5) = [1, 2]`.
  2. *Novos eventos pós-rollback (`6, 7` após `5`):* `parent(6)=5, parent(7)=6` -> `ActivePath(7) = [1, 2, 6, 7]` (`3` e `4` preservados no histórico, nunca ressuscitados).
  3. *Rollback de rollback (`8` restaura `4`!):* `parent(8)=4` -> `ActivePath(8) = [1, 2, 3, 4]` (nenhuma interferência do rollback `5`!).
  4. *Rollbacks aninhados (`9` restaura `6`, `10` restaura `1`):* `ActivePath(9) = [1, 2, 6]`; `ActivePath(10) = [1]`. Projeção `Pi(h)` é sempre única, determinística e livre de ciclos!

### 6.2 Backup SQLite WAL, Limites SHA-256 e Privacidade Episódica
- **SQLite ativo exclusivamente em disco local** (nunca escrita concorrente em Google Drive FUSE).
- **Backup WAL obrigatório:** usar `sqlite3.Connection.backup()` para arquivo de snapshot fechado **ou** `PRAGMA wal_checkpoint(TRUNCATE)` seguido de fechamento limpo da conexão + confirmação SHA-256 + teste real de restauração (`EXP-C8b`).
- **Limite da cadeia SHA-256 (`prev_audit_sha256 -> event_sha256`):** detecta corrupção acidental frente a hash âncora conhecido; **não** impede reescrita maliciosa por ator com permissão de escrita no arquivo sem assinatura externa/timestamping + controle de acesso.
- **Memória Episódica (LGPD):** proibida persistência de conversas reais de usuários até aprovação de política formal `P-EPI-01` cobrindo minimização, retenção/TTL, redaction de PII, controle de acesso, exportação e exclusão.
