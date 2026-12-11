# THOTH_COGNITIVE_DESIGN_v0.2 — Especificação Formal Revisada do Núcleo Cognitivo e Memória

**Projeto:** THOTH.ai  
**Componente:** Pilar B — `THOTH COGNITIVE` + Camada `MEMORY`  
**Versão:** 0.2 (Proposta revisada pós-Parecer Independente v0.1 — **não aprovada; sem código implementado**)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV2/THOTH_COGNITIVE_DESIGN_v0.2.md`  
**Preserva sem alteração:** `_WORKCOPY_MISSAO_01/THOTH_COGNITIVE_DESIGN_v0.1.md` `(FATO DA PASTA)`

> **Esclarecimento científico obrigatório (§4.7 do Parecer):** a arquitetura aqui descrita é uma **composição de engenharia baseada em formalismos já estabelecidos na literatura** (lógica de 4 valores de Belnap–Dunn, grafos de justificativas inspirados em TMS, e extensões futuras de revisão de crenças / argumentação). Ela **não** constitui uma nova lógica matemática nem alega descoberta teórica ou inteligência geral `(PROPOSTA)`.

---

## 1. Registro de Alterações (`v0.1` → `v0.2`)

| Item do Parecer | Mudança Realizada em `v0.2` | Justificativa |
|---|---|---|
| **§4.1** | Separados estritamente `raw_fde_value` (`T\|F\|B\|N`), `evidence_state`, `quarantine_state` (`NONE\|UNVERIFIED_PROPOSAL`), `preferred_hypothesis` (null em v0.1), `decision_status` e `revision_event_id`. Removido `N_Q` como pseudo-5º valor lógico e proibido sobrescrever `B` por preferência. | Preservar pureza semântica de Belnap–Dunn FDE: `raw_fde_value` só sai de `B` mediante invalidação/retratação formal da evidência contrária. |
| **§4.2** | Adicionados os campos normativos `target_evidence_id` e `target_justification_id` à entidade `Evidence`, com semântica e regras de validação para `stance = UNDERCUTS`. | Tornar o derrotador `UNDERCUTS` (ex.: E5 atacando E2) executável e auditável. |
| **§4.3** | Removido `ABSTAINED_UNIDENTIFIABLE` de `Conflict.status` (agora restrito a `OPEN \| RESOLVED_BY_INVALIDATION`). Abstenção reside exclusivamente em `QueryDecision`. | Conflito não identificável permanece aberto (`OPEN`); abster-se é decisão de consulta/ação, não resolução do conflito. |
| **§4.4** | Removidas premissas `OUT` (regras derrotáveis) do escopo do protótipo inicial `M2-B (v0.1)`. O núcleo inicial opera estritamente com **regras positivas explícitas**. | Evitar violação implícita da Hipótese de Mundo Aberto (tratar `N` = desconhecido como falso). Regras derrotáveis ficam adiadas para v0.2 formal. |
| **§4.5 & §4.7** | Removida equiparação entre JTMS fundamentado, semântica de Dung e $O(|V|+|E|)$. Especificado algoritmo exato de ponto fixo mínimo sobre grafo **estritamente positivo** (complexidade $O(|V|+|E|)$ delimitada **apenas** a esse subconjunto positivo). | Rigor algorítmico: garantias de algoritmos positivos não se estendem automaticamente a negação/derrotadores/revisão. |
| **§4.6** | Rebaixada a estabilidade de nós ortogonais de "garantia matemática geral" para **propriedade condicional testável** dependente da completude do grafo de dependências (incluindo arestas `Source → Evidence → Claim`). | Mudanças de fonte, restrições funcionais, escopo temporal ou regras globais criam dependências fora de subgrafos locais de `Claim`. |
| **§7** | Especificadas regras de backup SQLite sob WAL (`Connection.backup()` ou `wal_checkpoint(TRUNCATE)` + fechamento limpo), proibição de SQLite ativo em Drive FUSE, limites do modelo de ameaça da cadeia SHA-256, semântica formal de rollback por intervalo anulado e exigência de política LGPD antes de persistir conversas reais na Memória Episódica. | Fechar riscos reais de perda de transações WAL, integridade, rollback com eventos futuros e privacidade. |

---

## 2. Escopo Escalonado: Núcleo Mínimo v0.1 (`M2-B`) vs. Extensões Futuras (`v0.2+`)

Seguindo a recomendação das Seções 4.4, 11 e 13 do Parecer, o desenvolvimento cognitivo é rigorosamente dividido em **duas camadas evolutivas** `(PROPOSTA)`:

| Dimensão | **Iteração 1 — Núcleo Cognitivo Mínimo (`M2-B`, v0.1 em CPU)** | **Iteração 2 — Extensões Formais Futuras (`v0.2+`, ADIADAS)** |
|---|---|---|
| **Semântica de Evidências** | Belnap–Dunn FDE estrito: `raw_fde_value ∈ {T, F, B, N}` + `quarantine_state` ortogonal. | Bilattices graduados / calibração evidencial (somente após validação estatística). |
| **Regras de Inferência** | **Exclusivamente regras positivas explícitas** (`in_premises` apenas, disparando somente se toda premissa tiver `raw_fde_value == T`, sem quarentena e sem conflito aberto). | Regras derrotáveis com `OUT-premises` sob declaração formal de completude local ou lógica de defaults (Reiter, 1980). |
| **Conflitos e Invalidação** | Preservação de conflitos (`Conflict.status = OPEN`), não explosão, invalidação explícita (`UNDERCUTS` com alvo validado e `RETRACTION_NOTICE`) que remove evidência do conjunto ativo. | Política de preferência operacional (`preferred_hypothesis` separada de `raw_fde_value`), revisão de base estilo Hansson (1999) / AGM (1985) e semântica fundamentada de Dung (1995) formalmente especificada. |
| **Justificativas e Ciclos** | Grafo **positivo** de justificativas com ponto fixo mínimo bottom-up ($O(|V|+|E|)$ delimitado a regras positivas) bloqueando auto-sustentação circular. | Verificação de ciclos com negação/derrotadores e análise de complexidade própria para o algoritmo escolhido. |
| **Abstenção e Proveniência** | Abstenção obrigatória em conflitos abertos ou falta de evidência (`QueryDecision.decision_status = ABSTAINED_UNIDENTIFIABLE`) + proveniência completa até `Source`. | Abstenção seletiva calibrada acoplada a limiares empíricos (Geifman & El-Yaniv, 2017). |

---

## 3. Comparação Formal dos Formalismos de Referência (Papéis Ortogonais)

| Abordagem `(FONTE EXTERNA)` | O que Resolve | O que NÃO Resolve Sozinha | Uso no THOTH.ai `(PROPOSTA)` |
|---|---|---|---|
| **Belnap–Dunn FDE ($\mathcal{FOUR}$)** (Dunn, 1976; Belnap, 1977) | Distingue $\mathbf{N}$ (sem evidência), $\mathbf{T}$ (suporte), $\mathbf{F}$ (contestação) e $\mathbf{B}$ (conflito ativo) bloqueando *ex falso quodlibet*. | Não rastreia derivações nem define como invalidar evidências ou priorizar hipóteses. | **Adotada no v0.1 (`M2-B`)** exclusivamente como `raw_fde_value`. |
| **Grafo Positivo de Justificativas** (inspirado no núcleo positivo de Doyle, 1979) | Rastreia quais premissas base sustentam cada conclusão derivada e impede auto-sustentação em ciclos positivos ($A \to B \to A$). | Não cobre regras com premissas `OUT`/derrotáveis nem garante estabilidade se houver dependências fora do grafo. | **Adotado no v0.1 (`M2-B`)** para regras estritamente positivas. |
| **Revisão de Base (Hansson, 1999 / AGM, 1985)** | Dinâmica racional de mudança mínima quando nova informação impõe revisão. | AGM clássico opera sobre conjuntos fechados e exige restauração imediata de consistência. | **Adiada para `v0.2+`** após formalização separada da camada FDE. |
| **Argumentação Abstrata (Dung, 1995) & Derrotadores (Pollock, 1987)** | Distingue *rebutting* (`CONTESTS`) de *undercutting* (`UNDERCUTS`); define extensão fundamentada (`UNDECIDED` sob ataque mútuo). | Exige definição formal completa do grafo de argumentos e ataques $(A, R)$, distinta de um JTMS positivo. | Distinção *rebutting/undercutting* adotada no esquema v0.1; framework completo de Dung **adiado para `v0.2+`**. |

---

## 4. Modelo Canônico de Entidades (7 Entidades — Esquema Corrigido)

```mermaid
erDiagram
    SOURCE ||--o{ CLAIM : "origina"
    SOURCE ||--o{ EVIDENCE : "fundamenta"
    CLAIM ||--o{ EVIDENCE : "recebe (SUPPORTS/CONTESTS)"
    EVIDENCE ||--o{ EVIDENCE : "undercuts (target_evidence_id)"
    JUSTIFICATION ||--o{ EVIDENCE : "undercut_by (target_justification_id)"
    CLAIM ||--o{ JUSTIFICATION : "conclui"
    INFERENCE ||--|| JUSTIFICATION : "produz"
    CLAIM }o--o{ CONFLICT : "participa"
    EVIDENCE ||--o{ REVISION_EVENT : "dispara"
    REVISION_EVENT }o--o{ CLAIM : "afeta"
```

### 4.1 Definição Normativa das 7 Entidades `(PROPOSTA)`

1. **`Source`:** `source_id`, `source_type` (`PRIMARY_DOCUMENT | PEER_REVIEWED | OFFICIAL_RECORD | HUMAN_OPERATOR | SENSOR_TEST | NEURAL_PROPOSAL | EXTERNAL_WEB`), `name`, `author_or_org`, `uri_or_location`, `acquired_at_utc`, `license_spdx`, `content_sha256`, `independence_group_id`, `reliability_tier` (`TIER_1_VERIFIED_PRIMARY | TIER_2_CORROBORATED | TIER_3_UNVERIFIED_EXTERNAL | TIER_0_PROPOSAL_QUARANTINE`), `status` (`ACTIVE | COMPROMISED | REVOKED`).
2. **`Claim` (campos estritamente separados conforme §4.1):**
   - Identificação e proposição: `claim_id`, `proposition_key` (`subject_id :: predicate_id :: scope_hash`), `subject_id`, `predicate_id`, `object_value`, `value_domain_type` (`BOOLEAN | EXCLUSIVE_ENUM | NUMERIC_INTERVAL | FREE_TEXT`), `polarity` (`AFFIRM | NEGATE`), `scope` (`{domain, valid_from, valid_to, qualifiers}`), `origin_source_id`, `origin_type` (`ASSERTED_SOURCE | DERIVED_INFERENCE | NEURAL_PROPOSAL`).
   - **Camada 1 — Semântica FDE pura:** `raw_fde_value` (`T | F | B | N`) e `evidence_state` (`NO_EVIDENCE | SUPPORTED_ONLY | CONTESTED_ONLY | BOTH_ACTIVE | ALL_INVALIDATED`).
   - **Camada 2 — Quarentena ortogonal:** `quarantine_state` (`NONE | UNVERIFIED_PROPOSAL`).
   - **Camada 3 — Decisão e revisão (separadas do FDE):** `decision_status` (`SUSTAINED | CONTESTED | CONFLICT_OPEN | INDETERMINATE | QUARANTINED_PROPOSAL`), `preferred_hypothesis` (`null` no v0.1; reservado para política de preferência explícita em v0.2+), `lifecycle_status` (`ACTIVE | SUPERSEDED | RETRACTED`), `revision_event_id` (nullable), `event_seq_created`, `event_seq_updated`.
3. **`Evidence` (corrigida com alvo explícito de `UNDERCUTS` conforme §4.2 e §8.2):**
   - `evidence_id`, `source_id`, `stance` (`SUPPORTS | CONTESTS | UNDERCUTS`), `claim_id` *(obrigatório se `SUPPORTS` ou `CONTESTS`; opcional/referencial se `UNDERCUTS`)*, **`target_evidence_id` (`UUID | null`)**, **`target_justification_id` (`UUID | null`)**, `evidence_kind` (`DIRECT_OBSERVATION | PRIMARY_CITATION | FORMAL_TEST | EXPERT_ATTESTATION | RETRACTION_NOTICE | CONTRADICTING_MEASUREMENT | DIAGNOSTIC_INVALIDATION`), `strength_class` (`HIGH_PRIMARY | MEDIUM_CORROBORATED | LOW_PRELIMINARY`), `scope`, `method`, `excerpt_or_payload_hash`, `rationale`, `status` (`ACTIVE | UNDERCUT | RETRACTED`), `created_at_utc`.
   - **Restrições normativas de integridade para `UNDERCUTS`:**
     - Se `stance == UNDERCUTS`: **exatamente um** entre `target_evidence_id` e `target_justification_id` deve ser não nulo; o alvo deve existir no estado atual, estar no mesmo escopo compatível, não ser a própria evidência (proibido auto-undercut) e atender às condições formais de derrota da regra de invalidação (ex.: `RETRACTION_NOTICE` da mesma fonte original ou `DIAGNOSTIC_INVALIDATION` de fonte `TIER_1_VERIFIED_PRIMARY` independente).
     - Se `stance ∈ {SUPPORTS, CONTESTS}`: `target_evidence_id == null` **e** `target_justification_id == null`.
     - **Semântica operacional:** `target_evidence_id` altera `target.status` de `ACTIVE` para `UNDERCUT` (sem apagar o registro), removendo-a de $E^+/E^-$; `target_justification_id` marca `target.is_undercut = true` (`is_valid = false`), bloqueando aquela derivação específica sem afirmar a negação da conclusão.
4. **`Inference`:** `inference_id`, `rule_id`, `rule_version`, `input_claim_ids[]` *(somente `in_premises` positivos no v0.1)*, `output_claim_id`, `executed_at_utc`, `request_id`, `status` (`APPLIED | BLOCKED_CONFLICT | BLOCKED_CYCLE | BLOCKED_INSUFFICIENT | BLOCKED_QUARANTINE | INVALIDATED`).
5. **`Justification`:** `justification_id`, `target_claim_id`, `inference_id`, `in_premises[]`, `evidence_ids[]`, `rule_id`, `rule_version`, `is_grounded` (bool), `is_undercut` (bool), `is_valid` (bool).
6. **`Conflict` (corrigida conforme §4.3):** `conflict_id`, `proposition_key`, `conflicting_claim_ids[]` ($\ge 2$), `conflict_type` (`DIRECT_POLARITY | EXCLUSIVE_VALUE_MISMATCH`), `compatibility_condition`, **`status` (`OPEN | RESOLVED_BY_INVALIDATION`)** *(jamais `ABSTAINED_UNIDENTIFIABLE`!)*, `opened_at_event_seq`, `resolved_at_event_seq` (nullable), `resolution_revision_event_id` (nullable).
7. **`RevisionEvent`:** `revision_id`, `event_seq`, `epoch_id`, `event_type` (`EVIDENCE_ADDED | EVIDENCE_UNDERCUT | EVIDENCE_RETRACTED | SOURCE_STATUS_CHANGED | CONFLICT_OPENED | CONFLICT_RESOLVED | BELIEF_RECOMPUTED | ROLLBACK_COMPENSATING`), `trigger_evidence_id`, `annulled_seq_range` (`[start, end] | null`, usado em rollback), `policy_id`, `policy_version`, `affected_claim_ids[]`, `before_snapshot_json`, `after_snapshot_json`, `rationale`, `actor`, `request_id`, `timestamp_utc`, `prev_event_sha256`, `event_sha256`.

*(Objeto de saída de consulta — não entidade de conflito)* **`QueryDecision`:** `query_id`, `proposition_key`, `raw_fde_value`, `quarantine_state`, **`decision_status`** (`SUSTAINED | CONTESTED | ABSTAINED_UNIDENTIFIABLE | ABSTAINED_INSUFFICIENT_EVIDENCE | QUARANTINED_PROPOSAL`), `open_conflict_ids[]`, `supporting_justifications[]`, `missing_discriminating_evidence[]`.

---

## 5. Semântica FDE Pura, Algoritmo Positivo v0.1 e Propriedade Condicional de Estabilidade

### 5.1 Função de Valoração Pura Belnap–Dunn (`raw_fde_value`) vs. Estados Derivados `(PROPOSTA)`

Para uma proposição canônica $(p, c)$, definam-se exclusivamente a partir de **fontes ativas não-quarentenadas (`reliability_tier != TIER_0_PROPOSAL_QUARANTINE` e `Source.status == ACTIVE`)**:
- $E^+(p, c)$: evidências `ACTIVE` com `stance = SUPPORTS` para $+p$ **ou** justificativas positivas fundamentadas válidas (`is_grounded = true, is_undercut = false`) concluindo $+p$.
- $E^-(p, c)$: evidências `ACTIVE` com `stance = CONTESTS` para $+p$ (ou `SUPPORTS` para $-p$ / valor exclusivo alternativo no mesmo `proposition_key`) **ou** justificativas positivas fundamentadas válidas concluindo $-p$.

| Condição sobre Evidências Independentes Ativas | `raw_fde_value` | `evidence_state` | `quarantine_state` | `Conflict.status` | `QueryDecision.decision_status` |
|---|---|---|---|---|---|
| $E^+ \neq \emptyset, E^- = \emptyset$ | **`T`** | `SUPPORTED_ONLY` | `NONE` | — | **`SUSTAINED`** |
| $E^+ = \emptyset, E^- \neq \emptyset$ | **`F`** | `CONTESTED_ONLY` | `NONE` | — | **`CONTESTED`** |
| $E^+ \neq \emptyset, E^- \neq \emptyset$ | **`B`** | `BOTH_ACTIVE` | `NONE` | **`OPEN`** | **`ABSTAINED_UNIDENTIFIABLE`** *(conflito permanece `OPEN`!)* |
| $E^+ = \emptyset, E^- = \emptyset$, sem proposta em quarentena | **`N`** | `NO_EVIDENCE` (ou `ALL_INVALIDATED`) | `NONE` | — | **`ABSTAINED_INSUFFICIENT_EVIDENCE`** |
| $E^+ = \emptyset, E^- = \emptyset$, com proposta neural recebida | **`N`** | `NO_EVIDENCE` | **`UNVERIFIED_PROPOSAL`** | — | **`QUARANTINED_PROPOSAL`** *(nunca gravado como fato)* |

> **Regra de ouro (§4.1):** **nenhuma preferência heurística altera `raw_fde_value = B` para `T` ou `F`.** No núcleo v0.1, um conflito `B` só se resolve para `T` ou `F` quando a evidência do lado oposto é formalmente invalidada (`UNDERCUT` por alvo explícito) ou retirada (`RETRACTED`), esvaziando $E^-$ ou $E^+$.

### 5.2 Regras Positivas Explícitas e Algoritmo de Ponto Fixo Mínimo (Escopo v0.1) `(PROPOSTA)`
1. **Regra Positiva Guardada (`R1_POSITIVE_GUARDED_MP`):** dada uma regra positiva $p_1 \land \dots \land p_k \Rightarrow q$ registrada na Memória Procedural (`rules_v0.1.yaml`), ela dispara **somente se** $\forall i \in \{1..k\}$: `raw_fde_value(p_i) == T`, `quarantine_state(p_i) == NONE` e não há `Conflict(OPEN)` sobre $p_i$. **Não há `OUT-premises` no v0.1.**
2. **Algoritmo Positivo de Fundamentação e Bloqueio de Ciclos (v0.1):**
   - Entrada: grafo bipartido de nós `Claim` e hiperarestas positivas `Justification(in_premises -> target_claim)` com `is_undercut == False`.
   - Passo 1 (Semente base): inicializa fila $Q$ com todas as `Claims` que possuem **evidência direta ativa independente** (`raw_fde_value == T` por folha externa, não apenas derivada). Marca-as como `is_grounded = True`.
   - Passo 2 (Propagação por contagem de premissas — estilo Dowling–Gallier / Kahn): para cada `Justification` $j$, mantém contador `remaining[j] = len(j.in_premises)`. Ao remover $u$ de $Q$, decrementa `remaining[j]` de cada justificativa $j$ que depende de $u$; quando `remaining[j] == 0` e nenhuma premissa de $j$ está em `Conflict(OPEN)`, marca `j.is_valid = True` e, se `j.target_claim` ainda não estava fundamentado e não está em conflito, marca-o `is_grounded = True` e enfileira-o em $Q$.
   - Passo 3 (Fecho): nós não alcançados ao esvaziar $Q$ recebem `is_grounded = False` (bloqueando automaticamente qualquer ciclo positivo $A \to B \to A$ sem folha externa, bem como ciclos cujo único suporte externo foi revogado!).
   - **Complexidade delimitada (§4.5):** este algoritmo específico tem complexidade $O(|V| + |E|)$ **exclusivamente para o subconjunto de regras positivas monotônicas do v0.1**. Essa garantia **não** se aplica automaticamente a futuras regras com premissas `OUT`, ciclos de `UNDERCUTS` ou argumentação de Dung (`v0.2+`).

### 5.3 Estabilidade de Nós Ortogonais — Propriedade Condicional Testável (§4.6) `(PROPOSTA)`
A atualização incremental restrita ao fecho de dependentes $\text{Reach}_{\text{out}}(S)$ preserva inalterados os nós fora desse fecho **condicionalmente** — isto é, **se e somente se** todas as dependências semânticas relevantes estiverem materializadas no grafo de dependências. Para evitar violações ocultas no v0.1:
- Toda mudança em `Source.status` propaga obrigatoriamente pelas arestas explícitas `Source → Evidence → Claim → Justification`.
- Toda inserção em `proposition_key` com `value_domain_type == EXCLUSIVE_ENUM` consulta explicitamente o índice de escopo/predicado funcional para detectar conflitos cruzados.
- `EXP-C5` testa tanto a preservação de subgrafos desconectados quanto a **completude do grafo de dependências** frente a mudanças de fonte e restrições exclusivas.

---

## 6. Exemplos Passo a Passo Atualizados (Esquema `v0.2`)

1. **Preservação e Não Explosão (`EXP-C1`, `EXP-C2`):** `S1` apoia `C1: temperatura_alta(Reator_1) [AFFIRM]` (`E1`); `S2` apoia `C2: temperatura_alta(Reator_1) [NEGATE]` (`E2`). Estado resultante: `C1` e `C2` **ambas preservadas**; `raw_fde_value = B`; `evidence_state = BOTH_ACTIVE`; `Conflict K1(status = OPEN)`; derivação dependente `C_der` perde validade (`J1.is_valid = False`, `raw_fde_value = N`); proposição arbitrária $q$ não pode ser derivada.
2. **Invalidação Explícita com `UNDERCUTS` Alvo (`EXP-C4`):** `S4` (`TIER_1_VERIFIED_PRIMARY`) registra `E5(stance = UNDERCUTS, target_evidence_id = "ev-E2", target_justification_id = null, kind = DIAGNOSTIC_INVALIDATION)`.
   - Validação de alvo: `"ev-E2"` existe, pertence ao mesmo escopo e é elegível à invalidação → `E2.status` passa a `UNDERCUT` (registro preservado!).
   - Recálculo FDE sobre `Reator_1::temperatura_alta`: $E^+ = \{E1\}, E^- = \emptyset \implies$ agora `raw_fde_value` transita legitimamente de `B` para **`T`**; `Conflict K1.status` passa a `RESOLVED_BY_INVALIDATION` apontando para `REV-04`; `C2` fica `CONTESTED` / `SUPERSEDED` no histórico; `C_ort` (nó desconectado sem dependência cruzada de `S2`/`S4`) permanece intacto (`EXP-C5`).
3. **Caso Não Identificável e Abstenção (`EXP-C6`):** `S_A` e `S_B` (ambas ativas, sem `UNDERCUTS`) afirmam autores incompatíveis para `Doc_X`. Resultado: `raw_fde_value = B`, **`Conflict K2.status = OPEN`**, e **`QueryDecision.decision_status = ABSTAINED_UNIDENTIFIABLE`** listando `missing_discriminating_evidence = ["Evidência primária ou invalidação formal de E_A ou E_B"]`.
4. **Ciclo Positivo e Revogação de Suporte Raiz (`EXP-C7`):** regras `A => B` e `B => A`. Sem evidência base, $Q = \emptyset$ → ambos `is_grounded = False`, `raw_fde_value = N`. Se `A` recebe evidência externa `E_base`, ambos ficam `T`; ao revogar `E_base` (`RETRACTED`), novo ponto fixo parte de $Q = \emptyset$ e derruba imediatamente tanto `A` quanto `B`!
5. **Rollback Formal com Eventos Futuros (`EXP-C8`):** detalhado na Seção 7.3 abaixo.

---

## 7. Memória (4 Camadas), SQLite WAL Seguro, Integridade e Privacidade (§7)

### 7.1 Localização do Banco e Backup Seguro sob Modo WAL `(PROPOSTA)`
- **Banco ativo exclusivamente em disco local** (`/content/thoth_mem.db` no Colab ou disco local em CPU). **É proibido** abrir SQLite com escrita concorrente diretamente sobre montagem Google Drive FUSE.
- **Backup seguro obrigatório (proibido copiar `.db` cru sob WAL):** com `PRAGMA journal_mode = WAL`, transações confirmadas podem residir no arquivo `-wal`. Todo snapshot persistido no Drive deve usar:
  1. **`sqlite3.Connection.backup(target_conn)`** para um arquivo de snapshot local fechado, **OU** `PRAGMA wal_checkpoint(TRUNCATE)` seguido de **fechamento limpo da conexão** antes da cópia;
  2. Cálculo de SHA-256 local → upload para `12_BACKUPS/` ou `04_MEMORY/` no Drive → confirmação de SHA-256 → **teste automatizado de abertura e consulta de restauração** no ambiente Colab (`EXP-C8b`).

### 7.2 Modelo de Ameaça Honesto da Cadeia SHA-256 `(INFERÊNCIA)` `(PROPOSTA)`
- A cadeia `prev_event_sha256 → event_sha256` no `event_log` detecta **corrupção acidental** (*bit-rot*, escrita truncada, alteração parcial) quando comparada a um hash âncora conhecido.
- **Limitação explícita (§7):** uma cadeia SHA-256 puramente local **não impede** que um ator malicioso com permissão de escrita no arquivo SQLite reescreva eventos e recalcule toda a cadeia. Caso o modelo de ameaça futuro exija prova contra adulteração deliberada (*tamper-evidence* adversarial), será necessário combinar controle de acesso com **ancoragem externa do hash** (assinatura digital com chave fora do runtime ou serviço externo de *timestamping*).

### 7.3 Semântica Formal de Rollback e Comportamento de Eventos Futuros `(PROPOSTA)`
Para eliminar qualquer ambiguidade sobre "voltar ao `event_seq = k` mantendo eventos `k+1..m-1` no log":
- Cada evento no `event_log` possui `event_seq` monotônico global ($1, 2, \dots$) e `epoch_id`.
- Um rollback para `target_event_seq = k` grava um novo evento imutável `seq = m` (`event_type = ROLLBACK_COMPENSATING`, `annulled_seq_range = [k+1, m-1]`, `new_epoch_id = prev_epoch + 1`).
- **Função determinística de projeção $\Pi(S)$ para qualquer instante $S \ge m$:**
  1. Coleta o conjunto de índices anulados $A(S) = \bigcup \{[a, b] \mid \text{evento } r \le S \text{ é } \texttt{ROLLBACK\_COMPENSATING} \text{ com } \text{annulled\_seq\_range}=[a,b]\}$.
  2. Reproduz estritamente em ordem crescente todos os eventos $e \in \{1..S\} \setminus A(S)$ (ou parte de um snapshot verificado anterior ao menor rollback ativo + replay dos eventos não anulados subsequentes).
- **Resultado inequívoco:** em $S = m$, o estado projetado é idêntico ao de $k$; novos eventos $m+1, m+2, \dots$ são aplicados **sobre o estado restaurado de $k$** sem nunca ressuscitar os eventos anulados `[k+1, m-1]`, e 100% do histórico permanece auditável!

### 7.4 Política de Privacidade da Memória Episódica (LGPD) `(PROPOSTA)` `(PENDENTE DE VALIDAÇÃO)`
Em conformidade com §7 do Parecer, **a Memória Episódica não deve persistir conversas reais de usuários** até que uma política formal aprovada (`P-EPI-01`) especifique:
1. **Minimização:** gravar apenas metadados estruturados, hashes e identificadores de protocolo por padrão; evitar armazenar texto livre com PII desnecessário.
2. **Redaction de PII e controle de acesso:** camada de sanitização pré-persistência e controle de leitura restrito ao operador autorizado.
3. **Retenção, exportação e exclusão:** prazo máximo de retenção (TTL/expurgo programado) e mecanismo formal de anonimização/exclusão compatível com a LGPD (mantendo separada a auditoria técnica sem PII da camada episódica de conteúdo).

---

## 8. Referências Verificadas `(FONTE EXTERNA)`

1. Dunn, J. M. (1976). *Intuitive semantics for first-degree entailments and 'coupled trees'*. Philosophical Studies, 29(3), 149–168. [DOI:10.1007/bf00373152](https://doi.org/10.1007/bf00373152)
2. Belnap, N. D. (1977). *A Useful Four-Valued Logic*. Reidel/Springer. [DOI:10.1007/978-94-010-1161-7_2](https://doi.org/10.1007/978-94-010-1161-7_2)
3. Doyle, J. (1979). *A Truth Maintenance System*. Artificial Intelligence, 12(3), 231–272. [DOI:10.1016/0004-3702(79)90008-0](https://doi.org/10.1016/0004-3702(79)90008-0)
4. Pollock, J. L. (1987). *Defeasible Reasoning*. Cognitive Science, 11(4), 481–518. [DOI:10.1207/s15516709cog1104_4](https://doi.org/10.1207/s15516709cog1104_4)
5. Alchourrón, C. E., Gärdenfors, P., & Makinson, D. (1985). *On the Logic of Theory Change*. Journal of Symbolic Logic, 50(2), 510–530. [DOI:10.2307/2274239](https://doi.org/10.2307/2274239)
6. Hansson, S. O. (1999). *A Textbook of Belief Dynamics*. Kluwer. ISBN `978-0-7923-5324-9`.
7. Dung, P. M. (1995). *On the Acceptability of Arguments*. Artificial Intelligence, 77(2), 321–357. [DOI:10.1016/0004-3702(94)00041-X](https://doi.org/10.1016/0004-3702(94)00041-X)
8. Reiter, R. (1980). *A Logic for Default Reasoning*. Artificial Intelligence, 13(1–2), 81–132. [DOI:10.1016/0004-3702(80)90014-4](https://doi.org/10.1016/0004-3702(80)90014-4)
9. Tulving, E. (1972) *Episodic and semantic memory*; Laird, J. E. (2012) *The Soar Cognitive Architecture* [DOI:10.7551/mitpress/7688.001.0001](https://doi.org/10.7551/mitpress/7688.001.0001); W3C (2013) *PROV-DM* [w3.org/TR/2013/REC-prov-dm-20130430/](http://www.w3.org/TR/2013/REC-prov-dm-20130430/).
