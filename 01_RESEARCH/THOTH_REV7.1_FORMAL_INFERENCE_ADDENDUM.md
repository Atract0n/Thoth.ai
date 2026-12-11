# THOTH_REV7.1_FORMAL_INFERENCE_ADDENDUM — Adendo Técnico Final da REV7.1: Correção Formal da Semântica de Inferência (Seção 3.4 de `THOTH_COGNITIVE_DESIGN_v0.7.md`)

**Projeto:** THOTH.ai  
**Natureza do Documento:** Adendo técnico normativo complementar à revisão **REV7.1** *(não cria REV8 e não modifica nenhum arquivo da REV7.1 nem versões anteriores)*  
**Estado:** **`(PROPOSTA)`** normativa — **sujeita à validação independente e à aprovação humana expressa em `M0`**  
**Data:** 07/12/2026  
**Localização:** `01_RESEARCH/THOTH_REV7.1_FORMAL_INFERENCE_ADDENDUM.md`  
**Alvo Exclusivo:** Seção 3.4 (`effective_justification_status`, `premises_satisfied` e combinação `OR`) de `_WORKCOPY_MISSAO_01_REV7.1/THOTH_COGNITIVE_DESIGN_v0.7.md`, com repercussões normativas propostas para `P-MEM-01` (`APPEND_JUSTIFICATION`), `ThothError` (`THOTH-ERR-CYCLE-422`) e protocolos de teste planejados (`EXP-C2`, `EXP-C5`, `EXP-C7`, `EXP-C9`, `EXP-I5a`).

> **Registro de Governança e Estado de Sincronização `(FATO DA PASTA)`:**
> 1. **Preservação integral:** todos os 11 arquivos de `_WORKCOPY_MISSAO_01_REV7.1/`, todas as revisões anteriores (`REV1`–`REV7`), os 3 documentos fundadores em `00_FOUNDATION/`, `01_RESEARCH/THOTH_INDEPENDENT_AUDIT_REV6.md` e as 11 pastas oficiais `02_NEURAL_MODEL/`–`12_BACKUPS/` permanecem **100% imutáveis**. Nenhuma REV8 foi criada.
> 2. **Sincronização da REV7.1 posterior ao Snapshot S5:** a sincronização dos 11 arquivos de `_WORKCOPY_MISSAO_01_REV7.1/` para o Google Drive oficial (`https://drive.google.com/drive/folders/17-tG_HRF3fLl_RrIBkkfRTM80i9Psvdn`, sob a raiz `1BPPeQhXAj94EkJKLAEACYxXHb1GMU9_a`) foi concluída **posteriormente ao Snapshot S5 (`2026-12-07T23:43:15Z`)**, em `2026-12-08T00:04:44Z–00:06:35Z`, com `11/11` hashes SHA-256 conferidos byte-a-byte por re-download, **sem qualquer modificação no conteúdo dos 11 arquivos da REV7.1**.
> 3. **Limites de governança mantidos:** contratos permanecem em **`0.7.0-draft`** (não congelados); todas as **16 decisões `D-007` a `D-022`** permanecem estritamente **`PENDENTES`** (`D-019` escolha exclusiva do responsável; gate de dados `M3` mantido uniforme em `D-008 + D-019 + D-020`); **zero código executável, zero schemas executáveis, zero download de dados e zero treinamento**.

---

## 1. Diagnóstico Formal da Inconsistência na Seção 3.4 (`REV7.1`)

### 1.1 Trecho Auditado (`THOTH_COGNITIVE_DESIGN_v0.7.md`, §3.4, linhas 120–126)
Na Seção 3.4 de `THOTH_COGNITIVE_DESIGN_v0.7.md` (REV7.1), definem-se:
- **`premises_satisfied(j, S)`:** `TRUE` sse `len(j.in_premises) >= 1` **E**, para toda premissa `(prop_i, target_i, pol_i)` em `j.in_premises`, a fatia `PropositionSlice(prop_i, target_i, S)` está fundamentada *(folha base ou justificativa válida em iteração anterior do ponto fixo)*, possui `quarantine_state == NONE`, **`open_conflict_ids == []`** e **`raw_fde_value == (T se pol_i == AFFIRM; F se pol_i == NEGATE)`**.
- **Combinação `OR`:** alega-se que a atribuição de suporte derivado às `Claim` concluídas por `Justification` válidas define um **"ponto fixo mínimo positivo `O(V + E)`"**.

### 1.2 Por que o Operador de Consequência Imediata `T_S` NÃO é Monotônico `(INFERÊNCIA)`
Fixada uma fatia elementar `S = [t_{i-1}, t_i)` e o conjunto finito `J_S` das justificativas intrinsecamente elegíveis em `S` (`covers(j.scope, S) == TRUE`, `j.intrinsic_status == ASSERTED_ACTIVE`, `U_just(j, S) == vazio` e `Claim` alvo elegível), seja `Base_S` o conjunto das asserções efetivas produzidas pelas evidências diretas (`SUPPORTS`/`CONTESTS` com `effective_status(e, S) == EFFECTIVE_ACTIVE`).

Para qualquer subconjunto candidato `X ⊆ J_S` de justificativas consideradas válidas, seja `State(Base_S, X)` o estado de todas as fatias `PropositionSlice(p, q, S)` calculado a partir de `Base_S` unido às conclusões `{ target_claim(j) : j in X }`. Define-se o operador de consequência imediata:

`T_S : P(J_S) -> P(J_S)`, onde `T_S(X) = { j in J_S : premises_satisfied(j, S) é TRUE em State(Base_S, X) }`.

**Inconsistência estrutural:** para aplicar o Teorema do Ponto Fixo de Knaster–Tarski sobre o reticulado completo `(P(J_S), ⊆)` — e garantir existência e unicidade de um **ponto fixo mínimo `lfp(T_S)`** atingível por iteração crescente a partir de `X_0 = vazio` — é **condição necessária** que `T_S` seja **monotônico** (`X ⊆ Y => T_S(X) ⊆ T_S(Y)`). Contudo, `T_S` **não é monotônico**:

1. **Guarda negativa implícita em `raw_fde_value == T` (ou `== F`):** sob a ordem de informação de Belnap–Dunn (`N <_i T <_i B` e `N <_i F <_i B`), a adição de asserções a um slot é monotônica em `E+` e `E-`, porém o predicado `raw_fde_value == T` significa `(E+ != vazio) AND (E- == vazio)` (e `== F` significa `(E- != vazio) AND (E+ == vazio)`). O termo `E- == vazio` (ou `E+ == vazio`) é **anti-monotônico**: adicionar uma justificativa em `Y \ X` pode introduzir `E-` (ou `E+`), fazendo `raw_fde_value` transitar de `T` (ou `F`) para `B` e **falsificando** uma premissa antes satisfeita.
2. **Guarda negativa implícita em `open_conflict_ids == []` (e consistência do slot):** a ausência de conflito aberto no slot `prop_i` é equivalente a uma cláusula negativa `NOT(conflict_open(prop_i))` sobre **todo o slot `prop_i`** (não apenas sobre um único `claim_id`). Adicionar uma conclusão em `prop_i` pode abrir um `Conflict` (`DIRECT_POLARITY`, `EXCLUSIVE_VALUE_MISMATCH`, `EXCLUSIVE_DOMAIN_EXHAUSTED`, `DISJOINT_NUMERIC_INTERVAL`, `INTERVAL_NEGATION_CONTRADICTION`), invalidando premissas que dependem de `prop_i`.
3. **Consequência direta:** mesmo sem `OUT-premises` sintáticas explícitas, a combinação de `raw_fde_value == T/F` com `open_conflict_ids == []` introduz **negação estratificável implícita por conflito**. Logo, em grafos arbitrários (com laços reflexivos ou ciclos), `T_S` **pode não possuir nenhum ponto fixo**, **pode possuir múltiplos pontos fixos concorrentes** e **pode oscilar indefinidamente**.

---

## 2. Verificação Formal do Contraexemplo e Generalizações

### 2.1 Verificação Formal do Contraexemplo Proposto (`EXCLUSIVE_ENUM`: `vermelho -> azul`)
Considere uma fatia elementar `S = [t_0, t_1)` (`t_0 < t_1`) e um único slot cognitivo `p_cor` (`Proposition` identificada por `proposition_key = p_cor`) de domínio `EXCLUSIVE_ENUM` com conjunto finito declarado `D_pred = {"vermelho", "azul"}` (ou qualquer `D_pred` finito contendo `"vermelho"` e `"azul"`):

- **Camada base (`Base_S`):**
  - `Claim c_red`: `proposition_key = p_cor`, `polarity = AFFIRM`, `object_value = "vermelho"`, `quarantine_state = NONE`, `lifecycle_status = ACTIVE`, `covers(c_red.scope, S) == TRUE`.
  - `Evidence e_1`: `stance = SUPPORTS`, `claim_id = c_red`, elegível e `effective_status(e_1, S) == EFFECTIVE_ACTIVE`.
  - Nenhuma outra evidência direta sobre `p_cor` em `S`.
- **Regra / Justificativa (`J_S = {j_1}`):**
  - `Claim c_blue`: `proposition_key = p_cor`, `polarity = AFFIRM`, `object_value = "azul"`, `quarantine_state = NONE`, `lifecycle_status = ACTIVE`, `covers(c_blue.scope, S) == TRUE`.
  - `Justification j_1`: `target_claim_id = c_blue`, `target_proposition_key = p_cor`, `in_premises = [(p_cor, Q_target("slot == vermelho"), AFFIRM)]`, `covers(j_1.scope, S) == TRUE`, `intrinsic_status = ASSERTED_ACTIVE`, `U_just(j_1, S) == vazio`.

**Avaliação exaustiva de `T_S` sobre todos os elementos de `P(J_S) = { vazio, {j_1} }`:**

| Estado Candidato `X` | Asserções Efetivas em `p_cor` | `slot_consistency_status` e `open_conflict_ids` | `raw_fde_value(p_cor, "vermelho")` | `premises_satisfied(j_1, S)` | Imagem `T_S(X)` | Ponto Fixo (`T_S(X) == X`)? |
|---|---|---|---|---|---|---|
| `X = vazio` | `A_enum = {"vermelho"}`, `N_enum = vazio` | `CONSISTENT_UNIQUE`, `open_conflict_ids = []` | `E+ = {c_red}`, `E- = vazio` -> **`T`** | **`TRUE`** | **`{j_1}`** | **NÃO** (`{j_1} != vazio`) |
| `X = {j_1}` | `A_enum = {"vermelho", "azul"}`, `N_enum = vazio` | `CONFLICTING_VALUES`, `Conflict(EXCLUSIVE_VALUE_MISMATCH)` (`open_conflict_ids != []`) | `E+ = {c_red}`, `E- = {c_blue}` -> **`B`** | **`FALSE`** (falham `open_conflict_ids == []` e `raw_fde_value == T`) | **`vazio`** | **NÃO** (`vazio != {j_1}`) |

**Conclusão formal (Contraexemplo Confirmado):**
1. **Inexistência de ponto fixo:** `{ X ⊆ {j_1} : T_S(X) = X } = vazio`. Não existe ponto fixo mínimo (nem qualquer ponto fixo) de `T_S`.
2. **Oscilação infinita de período 2:** a iteração `X_{k+1} = T_S(X_k)` a partir de `X_0 = vazio` produz `vazio -> {j_1} -> vazio -> {j_1} -> ...`, nunca convergindo.
3. **Observação estrutural decisiva (granularidade de slot vs. `Claim`):** no grafo de `Claim`s individuais, a aresta `c_red -> c_blue` é **acíclica** (pois `c_red != c_blue` e `"vermelho" != "azul"`). O ciclo que gera a oscilação existe exclusivamente no **grafo de slots cognitivos (`proposition_key`)**, onde `j_1` induz a dependência reflexiva `p_cor -> p_cor`, porque a semântica de conflito e de `E-` em `EXCLUSIVE_ENUM` (e `NUMERIC_INTERVAL`) acopla todas as `Claim`s do mesmo `proposition_key`.

### 2.2 Generalização da Falha (Todos os Domínios e Ciclos Indiretos)
O mesmo mecanismo ocorre fora de `EXCLUSIVE_ENUM` e em ciclos de comprimento `k >= 2`:

| Classe de Contraexemplo | Construção Mínima | Comportamento de `T_S` sob §3.4 |
|---|---|---|
| **Laço reflexivo `BOOLEAN` / `FREE_TEXT`** | Base `AFFIRM(p)`; regra `j_1: (p, AFFIRM) => NEGATE(p)`. | `T_S(vazio) = {j_1}`, `T_S({j_1}) = vazio` (`DIRECT_POLARITY`, `T -> B`): **0 pontos fixos**, oscilação de período 2. |
| **Laço reflexivo `NUMERIC_INTERVAL`** | Base `AFFIRM([10, 20])`; regra `j_1: (p in [10,20], AFFIRM) => AFFIRM([30, 40])`. | `T_S(vazio) = {j_1}`, `T_S({j_1}) = vazio` (`CONFLICTING_AFFIRM_INTERVALS`, `T -> B`): **0 pontos fixos**, oscilação de período 2. |
| **Ciclo indireto (`k = 2`) sem ponto fixo** | Base `AFFIRM(p)`; `j_1: (p, AFFIRM) => AFFIRM(q)`; `j_2: (q, AFFIRM) => NEGATE(p)`. | Sobre todos os 4 subconjuntos de `P({j_1, j_2})`: `vazio -> {j_1} -> {j_1, j_2} -> {j_2} -> vazio`: **0 pontos fixos**, oscilação de período 4. |
| **Ciclo de derrota mútua (`k = 2`) com não-determinismo** | Base `AFFIRM(p)` e `AFFIRM(q)`; `j_1: (p, AFFIRM) => NEGATE(q)`; `j_2: (q, AFFIRM) => NEGATE(p)`. | **2 pontos fixos concorrentes** (`{j_1}` com `p=T, q=B`; `{j_2}` com `p=B, q=T`), **nenhum mínimo**; iteração síncrona oscila `vazio <-> {j_1, j_2}` e avaliação sequencial depende arbitrariamente da ordem das regras. |

---

## 3. Solução Normativa Preferencial para v0.1 (`PROPOSTA`): DAG Finito de Slots com Consolidação Topológica

Para eliminar definitivamente a inconsistência da Seção 3.4 sem abandonar a semântica FDE paraconsistente nem a abstenção sob conflito, propõe-se substituir a alegação de "ponto fixo mínimo positivo" pelo **Fragmento Acíclico Estratificado por Slots Cognitivos (`v0.1`)**, especificado integralmente nos 8 itens obrigatórios abaixo.

### 3.1 Grafo Finito e Acíclico de Dependências entre Slots Cognitivos (`G_slot`)
Define-se o **Grafo Direcionado de Dependências entre Slots Cognitivos** sobre o `ActivePath` da Memória Semântica:

- **Vértices (`V_slot`):** conjunto finito de `proposition_key` (slots cognitivos `Proposition` identificados por `propkey-v1`) presentes no `ActivePath` (ou no subgrafo relevante à consulta).
- **Arestas direcionadas (`E_slot`):** para cada `Justification j` com `j.intrinsic_status == ASSERTED_ACTIVE` no `ActivePath` e cada premissa `(prop_i, target_i, pol_i)` em `j.in_premises`, existe a aresta direcionada:
  `prop_i -> j.target_proposition_key`.
  *(A aresta representa que a avaliação de `j` para contribuir ao slot `target_proposition_key` depende do estado consolidado do slot `prop_i`.)*
- **Separação com `UNDERCUTS`:** como `Evidence(stance = UNDERCUTS)` possui `claim_id = null`, ataca somente `Evidence` diretas ou `Justification`s existentes e proíbe aninhamento (`allow_nested_undercuts_v01 = false`), as projeções `U_ev(e, S)` e `U_just(j, S)` dependem exclusivamente da camada base de evidências/fontes/escopos — **nunca** de conclusões derivadas — e são computadas inteiramente **antes** da avaliação sobre `G_slot`, não introduzindo arestas em `E_slot`.

### 3.2 Proibição de Dependências Reflexivas e Ciclos Diretos ou Indiretos
**Invariante Normativo `INV-INF-01` (Aciclicidade Estrita de `G_slot` em v0.1):**
O grafo `G_slot = (V_slot, E_slot)` sobre o `ActivePath` **deve ser um Grafo Acíclico Direcionado (DAG) finito**:
1. **Proibição de dependência reflexiva (auto-laço):** para toda `Justification j` e toda premissa `(prop_i, target_i, pol_i) in j.in_premises`, exige-se estritamente **`prop_i != j.target_proposition_key`** (`(p, p) ∉ E_slot`). Isso bloqueia na origem o contraexemplo `p_cor("vermelho") -> p_cor("azul")` e todos os laços reflexivos nos 4 domínios.
2. **Proibição de ciclos diretos e indiretos:** não pode existir sequência finita `p_0 -> p_1 -> ... -> p_k` em `E_slot` com `k >= 1` e `p_0 == p_k`. Equivalentemente, existe função estrita de posto (estrato) `rank : V_slot -> {0, 1, ..., len(V_slot) - 1}` tal que `(u, v) in E_slot => rank(u) < rank(v)`.
3. **Política conservadora sobre `ActivePath`:** a aciclicidade é exigida globalmente sobre todas as `Justification` com `intrinsic_status == ASSERTED_ACTIVE` no `ActivePath` (independentemente de seus subescopos temporais). Como todo subgrafo induzido `G_slot(S)` de um DAG global é necessariamente um DAG, essa política conservadora garante aciclicidade automática em **todas** as fatias elementares `S_1, ..., S_m` de qualquer consulta.

### 3.3 Avaliação Determinística em Ordem Topológica e Consolidação Integral por Slot
Em cada fatia elementar `S = [t_{i-1}, t_i)` gerada pelo particionador temporal (§3.1 de `COGNITIVE v0.7`), a avaliação executa exatamente em **3 fases determinísticas** (sem iteração cíclica):

- **Fase 1 — Projeção Temporal Pré-Inferência (Camada Base e `UNDERCUTS`):**
  1. Projetar `effective_status(e, S)` via `U_ev(e, S)` para todas as evidências diretas (`SUPPORTS`/`CONTESTS`) e construir `undercutter_records[]` / `active_undercutter_ids[]` (`REV7.1-N2`).
  2. Para cada `Justification j`, avaliar as condições pré-premissa em ordem estrita:
     - `not covers(j.scope, S)` -> `NOT_IN_SCOPE`;
     - `j.intrinsic_status != ASSERTED_ACTIVE` -> `RETRACTED`;
     - `U_just(j, S) != vazio` -> `EFFECTIVE_UNDERCUT`.
     As demais justificativas compõem o conjunto candidato `J_cand(S)`.

- **Fase 2 — Verificação Defensiva e Ordenação Topológica de `G_slot(S)`:**
  1. Construir o subgrafo finito relevante `G_slot(S) = (V_slot(S), E_slot(S))` contendo o slot consultado e todos os seus ancestrais alcançáveis por arestas reversas de `J_cand(S)`.
  2. Executar o **algoritmo de Kahn** com fila de prioridade (*min-heap*) ordenada por `proposition_key` (ASCII ascendente) para obter a ordem topológica canônica única `pi = (p_1, p_2, ..., p_r)`.
  3. **Guarda fail-closed:** se `len(pi) < len(V_slot(S))`, existe ciclo estrutural violando `INV-INF-01` -> abortar fail-closed com **`THOTH-ERR-CYCLE-422` (`BLOCKED_CYCLE`)** sem emitir derivação parcial.

- **Fase 3 — Consolidação Integral por Slot na Ordem Topológica `p_1, p_2, ..., p_r`:**
  Para cada `idx = 1 .. r`, ao visitar o slot `p = p_idx`:
  1. **Garantia de consolidação prévia:** toda premissa `(prop_i, target_i, pol_i)` de toda justificativa `j in J_cand(S)` com `j.target_proposition_key == p` satisfaz `prop_i in {p_1, ..., p_{idx-1}}`, estando portanto **100% consolidada e congelada** em `S`.
  2. **Avaliação de `premises_satisfied(j, S)` (definição revisada proposta para §3.4):**
     `premises_satisfied(j, S)` é `TRUE` sse `len(j.in_premises) >= 1` **E**, para toda premissa `(prop_i, target_i, pol_i) in j.in_premises`, o slice consolidado `sl = ConsolidatedSlice(prop_i, target_i, S)` (memoizado por `(prop_i, target_query_spec_hash, S)`) satisfaz simultaneamente:
     - `sl.quarantine_state == NONE`;
     - `sl.open_conflict_ids == []`;
     - `sl.slot_consistency_status not in {CONFLICTING_VALUES, DOMAIN_EXHAUSTED_BY_NEGATIONS, CONFLICTING_AFFIRM_INTERVALS, CONFLICTING_INTERVAL_NEGATION}`;
     - `sl.raw_fde_value == (T se pol_i == AFFIRM; F se pol_i == NEGATE)`.
     *(Equivalência exata pela Tabela Total §4.4: equivale a `sl.quarantine_state == NONE` e `sl.decision_status == (SUSTAINED se pol_i == AFFIRM; CONTESTED se pol_i == NEGATE)`.)*
  3. **Classificação das justificativas de `p` e combinação `OR`:**
     - Se `premises_satisfied(j, S)` é `FALSE` -> `effective_justification_status(j, S) = PREMISES_UNSATISFIED`.
     - Se `premises_satisfied(j, S)` é `TRUE` -> `effective_justification_status(j, S) = EFFECTIVE_VALID`.
     - Toda `Claim` elegível `c` de `p` (`c.quarantine_state == NONE`, `c.lifecycle_status == ACTIVE`, `covers(c.scope, S)`) que possua ao menos uma `Justification j` com `effective_justification_status(j, S) == EFFECTIVE_VALID` entra como asserção derivada efetiva (`SUPPORTS` sobre `c`, `OR` lógico preservado).
  4. **Consolidação única e definitiva do slot `p` em `S`:**
     Agregam-se **simultaneamente** todas as asserções diretas elegíveis (`Evidence` `EFFECTIVE_ACTIVE`) **e** todas as asserções derivadas efetivas de `p` em `S`, computando-se uma única vez:
     - `slot_consistency_status` (4 domínios, 9 estados fechados de §4.2.1);
     - `open_conflict_ids` (incluindo conflitos envolvendo claims derivadas);
     - `feasible_region_exact` (em `NUMERIC_INTERVAL`);
     - `raw_fde_value`, `fde_witnesses` e `decision_status` (§4.2.2 e §4.4) para cada consulta `(p, target_query_spec)` requerida por premissas downstream ou pela consulta final do usuário;
     - `DecisionMaterialTuple` e `ProvenanceTuple` (incluindo `active_justification_ids`, `active_undercutter_ids` e `undercutter_records`).
  5. **Congelamento irreversível de `p` na fatia `S`:** como nenhuma aresta `(p_s, p)` existe para `s >= idx`, nenhuma avaliação posterior pode adicionar asserções ou conflitos a `p`.

### 3.4 Demonstrações Formais (Terminação, Unicidade do Ponto Fixo, Determinismo e Invariância)

- **Teorema 1 (Terminação Incondicional, Existência e Unicidade do Ponto Fixo `X*`, Ausência de Oscilação):**
  *Seja `G_slot(S) = (V_slot(S), E_slot(S))` um DAG finito e `X* ⊆ J_cand(S)` o conjunto de justificativas marcadas `EFFECTIVE_VALID` pela Fase 3 em ordem topológica `pi`.*
  *Demonstração:*
  1. **Terminação:** `V_slot(S)` e `J_cand(S)` são finitos; cada vértice `p in V_slot(S)` é visitado exatamente uma vez e cada justificativa `j in J_cand(S)` é avaliada exatamente uma vez. Logo o algoritmo termina sempre em número finito de passos sem iteração cíclica nem oscilação.
  2. **Ponto fixo (`T_S(X*) == X*`):** tome qualquer `j in J_cand(S)` com alvo `p = p_idx`. No momento em que `j` é avaliada na Fase 3, todas as suas premissas `prop_i` possuem `pos(prop_i) < idx`; como nenhuma justificativa visitada em posições `>= idx` tem alvo em `{p_1, ..., p_{idx-1}}` (pela propriedade da ordem topológica), o estado consolidado de cada `prop_i` no momento da avaliação de `j` é **idêntico** ao estado final `State(Base_S, X*)`. Portanto `j in X* <=> premises_satisfied(j, S) é TRUE em State(Base_S, X*) <=> j in T_S(X*)`. Logo **`T_S(X*) = X*`**.
  3. **Unicidade:** seja `Y ⊆ J_cand(S)` qualquer ponto fixo arbitrário de `T_S` (`T_S(Y) = Y`). Definindo o posto (estrato) `rank(p) = 0` se `in_degree(p) == 0` e `rank(p) = 1 + max_{(u, p) in E_slot(S)} rank(u)` caso contrário, provamos por indução forte sobre `d = rank(p)` que `Y` e `X*` coincidem em todas as justificativas com alvo de posto `<= d` e induzem o mesmo estado de slot em todos os slots de posto `<= d`:
     - *Base (`d = 0`):* slots de posto `0` não possuem justificativas de entrada, logo `State_Y(p) = State_{X*}(p) = State(Base_S, vazio)`.
     - *Passo indutivo (`d > 0`):* para qualquer `j` cujo alvo `p` tem `rank(p) = d`, toda premissa `prop_i` de `j` satisfaz `rank(prop_i) < d`. Pela hipótese indutiva, `State_Y(prop_i) = State_{X*}(prop_i)` para toda premissa `prop_i`. Como `Y = T_S(Y)` e `X* = T_S(X*)`, temos `j in Y <=> j in T_S(Y) <=> j in T_S(X*) <=> j in X*`. Consequentemente `State_Y(p) = State_{X*}(p)`.
     Logo **`Y = X*`**: `X*` é o **único** ponto fixo de `T_S` sobre `P(J_cand(S))`. `Q.E.D.`

- **Teorema 2 (Determinismo, Invariância à Ordem Topológica e Invariância à Permutação de Entrada):**
  *Para quaisquer duas ordens topológicas válidas `pi_1` e `pi_2` de `G_slot(S)` e qualquer permutação das listas de entrada (`Claim`, `Evidence`, `Justification`, `UNDERCUTS`), o estado consolidado (`DecisionMaterialTuple` e `ProvenanceTuple`) de todo slot `p in V_slot(S)` é 100% idêntico.*
  *Demonstração:*
  Pelo Teorema 1, tanto `pi_1` quanto `pi_2` produzem um ponto fixo de `T_S`. Como `T_S` possui ponto fixo **único** `X*`, ambos produzem exatamente o mesmo conjunto `X*` de justificativas `EFFECTIVE_VALID`. Ademais, dentro de cada slot `p`, as operações de agregação (`A_enum`/`N_enum`, `E+`/`E-`, `slot_consistency_status`, `open_conflict_ids`, decomposição celular 1D sem `epsilon` com desempate lexicográfico `claim_id` de `REV7.1-N4`, e listas ordenadas de proveniência) são todas funções puras sobre conjuntos (invariantes à ordem de entrada). Logo `DecisionMaterialTuple` e `ProvenanceTuple` são 100% invariantes à escolha da ordem topológica e à permutação dos dados de entrada. *(O uso do min-heap por `proposition_key` em Kahn fixa adicionalmente uma ordem canônica única para logs e traces de auditoria `EXP-I5a`.)* `Q.E.D.`

### 3.5 Preservação da Abstenção sob Conflito e da Semântica FDE Paraconsistente
- **Preservação da abstenção sob conflito:**
  1. **Conflito base vs. derivado (em DAG válido `q -> p`):** suponha `p` (`EXCLUSIVE_ENUM`) com evidência base `AFFIRM("vermelho")`, slot distinto `q` com `SUSTAINED`, e justificativa `j: q == T => AFFIRM(p, "azul")`. Na ordem topológica `(q, p)`: `q` consolida `SUSTAINED`; ao consolidar `p`, combinam-se base `"vermelho"` + derivado `"azul"` -> `A_enum = {"vermelho", "azul"}` -> `slot_consistency_status = CONFLICTING_VALUES`, `Conflict(EXCLUSIVE_VALUE_MISMATCH)`, `raw_fde_value(p, "vermelho") = B`, `raw_fde_value(p, "azul") = B`, **`decision_status(p) = ABSTAINED_UNRESOLVED_CONFLICT`**. Nenhum conflito vaza para `q` (`q` permanece estável `SUSTAINED`) e qualquer regra downstream `p -> r` falha em `premises_satisfied` (bloqueio limpo sem oscilação).
  2. **Conflito derivado vs. derivado (diamante convergente `s -> q_1 -> p`, `s -> q_2 -> p`):** `p` recebe simultaneamente conclusões conflitantes de `q_1` e `q_2`, consolida o conflito (inclusive `EXCLUSIVE_DOMAIN_EXHAUSTED` se as derivações negarem todo `D_pred`), abstém-se com `ABSTAINED_UNRESOLVED_CONFLICT` e bloqueia toda derivação downstream `p -> r`.
  3. **Conflito numérico com consulta disjunta (caso `Audit-1B` derivado):** se `p` (`NUMERIC_INTERVAL`) consolida `AFFIRM([10, 20])` + `AFFIRM([30, 40])` (`CONFLICTING_AFFIRM_INTERVALS`), uma premissa downstream `(p, [50, 60], NEGATE)` observa `raw_fde_value == F`, porém é **bloqueada** pela guarda explícita `open_conflict_ids == []` e `slot_consistency_status not in CONFLICTING_SLOT_STATES` (§3.3 Fase 3.2), preservando integralmente a Precedência 1 da Tabela §4.4.
- **Preservação integral da semântica FDE paraconsistente validada na REV7.1:** nenhuma alteração é feita na matriz `stance x polarity` (§4.1), no conjunto fechado de 9 estados de `slot_consistency_status` nos 4 domínios (`REV7.1-N1`, §4.2.1), na álgebra exata de intervalos 1D sem `epsilon` com testemunhas canônicas em `O(n log n + m log m)` (`ACH-01`/`REV7.1-N4`, §4.2.2), na proveniência dedicada de undercutters (`REV7.1-N2`, §4.3) nem na tabela total `decision_status` (`ACH-06`, §4.4).

### 3.6 Rejeição Explícita de Regras Incompatíveis com o Fragmento v0.1
Regras e justificativas fora do fragmento acíclico positivo por slots são **explicitamente rejeitadas fail-closed em 3 pontos de controle** (propostas para incorporação na matriz `P-MEM-01` §3.1 e §5 de Contratos em `M1`):

| Ponto de Controle | Condição Incompatível Detectada | Erro Proposto (`ThothError`) | Ação Fail-Closed |
|---|---|---|---|
| **1. Carregamento estático (`positive_rules_v0.1.yaml`)** | Regra com `OUT-premises` / negação por falha / `len(in_premises) == 0` ou esquema de predicados com dependência reflexiva/cíclica estática (`pred_A ->* pred_A` no mesmo esquema de sujeito). | `THOTH-ERR-SCHEMA-400:UNSUPPORTED_RULE_FRAGMENT_IN_V01` ou `THOTH-ERR-CYCLE-422:CYCLIC_RULE_SCHEMA_FORBIDDEN` | Aborta boot/carga do bundle procedural em modo fail-closed. |
| **2. Escrita na Memória Semântica (`APPEND_JUSTIFICATION` em `BEGIN IMMEDIATE`)** | (a) `∃ prem in j.in_premises : prem.proposition_key == j.target_proposition_key` (reflexiva); ou (b) existe caminho direcionado `j.target_proposition_key ->* prem.proposition_key` em `G_slot(ActivePath)` (ciclo direto ou indireto). | `THOTH-ERR-CYCLE-422:REFLEXIVE_SLOT_DEPENDENCY_FORBIDDEN` ou `THOTH-ERR-CYCLE-422:CYCLIC_SLOT_DEPENDENCY_FORBIDDEN` | Aborta transação `BEGIN IMMEDIATE` **antes de qualquer mutação** em `event_log`, `idempotency_ledger` ou `used_attestation_nonces`. |
| **3. Defesa em profundidade na Consulta (Fase 2 — `G_slot(S)`)** | Grafo de justificativas ativas na fatia `S` viola aciclicidade (`len(pi) < len(V_slot(S))` no algoritmo de Kahn). | `THOTH-ERR-CYCLE-422:BLOCKED_CYCLE` | Aborta avaliação fail-closed sem iteração cíclica e sem emitir derivação parcial; registra incidente de integridade. |

*(Nota sobre alternativas não-acíclicas: abordagens como Stable Models / Answer Set Programming ou Well-Founded Semantics sobre grafos cíclicos são intencionalmente mantidas **fora de v0.1**, pois ASP admite múltiplos modelos estáveis ou zero modelos — quebrando unicidade determinística — e WFS sobre conflitos FDE introduziria uma quinta modalidade epistêmica "indefinida por ciclo" fora da tabela fechada §4.4. Caso sejam estudadas em v0.2+, exigirão especificação formal própria.)*

---

## 4. Separação Rigorosa de Complexidade Computacional

A afirmação simplificada "ponto fixo mínimo positivo `O(V + E)`" da Seção 3.4 de `THOTH_COGNITIVE_DESIGN_v0.7.md` confunde o custo estrutural do grafo com o custo das operações cognitivas internas. Propõe-se a seguinte decomposição exata de complexidade:

| Etapa | Escopo | Complexidade Demonstrada | Observações Técnicas |
|---|---|---|---|
| **1. Validação de aciclicidade na escrita (`APPEND_JUSTIFICATION`)** | `G_slot(ActivePath)` | `O(card(V_slot) + card(E_slot))` por operação | Busca DFS/BFS a partir de `target_proposition_key` verificando inalcançabilidade de todos os `prem.proposition_key` (após cheque `O(len(in_premises))` de auto-laço). |
| **2. Ordenação topológica / detecção de ciclos na consulta (Fase 2)** | `G_slot(S)` por fatia `S` | `O(card(V_slot) + card(E_slot))` (Kahn FIFO) ou `O(card(V_slot) log card(V_slot) + card(E_slot))` (Kahn *min-heap* canônico) | Pelo Teorema 2, o resultado semântico é idêntico em qualquer ordem topológica; o fator `log card(V_slot)` existe apenas se fixada ordem canônica de trace. |
| **3. Projeção temporal de evidências diretas e undercutters (Fase 1)** | Por fatia `S` | `O(card(Ev_S) log card(Ev_S) + card(U_S) log card(U_S) + card(J_S))` | Inclui `covers(scope, S)`, projeção `U_ev`/`U_just` e ordenação canônica das listas em `ProvenanceTuple`. |
| **4. Operações cognitivas internas por slot `p` (Fase 3)** | Por slot `p in V_slot(S)` e consulta distinta `(p, q)` | `BOOLEAN` / `FREE_TEXT`: `O(k_p log k_p)`; `EXCLUSIVE_ENUM`: `O(k_p log k_p)` (com contagem incremental contra `card(D_pred)`); **`NUMERIC_INTERVAL`: `O(n_p log n_p + m_p log m_p)` por `(p, K)` distinto** (`REV7.1-N4`) | Com memoização por `(p, target_query_spec_hash, S)`, cada par `(p, q)` distinto é avaliado exatamente uma vez, mesmo quando compartilhado por múltiplas premissas downstream. |
| **5. Verificação de premissas e combinação `OR` (Fase 3)** | Sobre `J_cand(S)` | `O(P_tot)` lookups `O(1)` no cache memoizado (onde `P_tot = sum len(j.in_premises)`) | Custo estritamente aditivo ao custo interno de domínio da Etapa 4. |
| **6. Custo total sobre `query_interval` (`M_slices` fatias elementares)** | Toda a consulta temporal | `O(M_slices log M_slices + sum_{i=1}^{M_slices} T_slice(S_i))` | `M_slices <= 2 * (card(Claims) + card(Ev) + card(Just)) + 1`; evidencia que `O(V + E)` é apenas uma parcela aditiva de `T_slice(S_i)`, nunca o custo global. |

---

## 5. Casos de Teste Normativos Propostos (`INF-T01` a `INF-T10`, Planejados para `M2-B` / `M5`) `(PROPOSTA)`

Nenhum dos testes abaixo foi executado nesta etapa (escopo estritamente documental). Propõe-se incorporá-los como extensão normativa de `EXP-C2`, `EXP-C5`, `EXP-C7`, `EXP-C9` e `EXP-I5a` após aprovação em `M0`:

| ID | Categoria | Cenário de Teste Planejado | Resultado Normativo Esperado |
|---|---|---|---|
| **INF-T01** | **Ciclo reflexivo (Contraexemplo original)** | Slot `p_cor` (`EXCLUSIVE_ENUM`, `D_pred = {vermelho, azul}`) com base `AFFIRM(vermelho)` + tentativa de `APPEND_JUSTIFICATION` com premissa `(p_cor, vermelho, AFFIRM)` e conclusão `AFFIRM(p_cor, azul)`. | Rejeição imediata com `THOTH-ERR-CYCLE-422:REFLEXIVE_SLOT_DEPENDENCY_FORBIDDEN` sem mutação no ledger; `p_cor` permanece `SUSTAINED(vermelho)`. Em fixture defensiva de consulta direta: `THOTH-ERR-CYCLE-422:BLOCKED_CYCLE`. |
| **INF-T02** | **Ciclo reflexivo nos demais domínios** | Auto-dependência `p -> p` em `BOOLEAN` (`p => NEGATE(p)`), `FREE_TEXT` (`txt => NEGATE(txt)`) e `NUMERIC_INTERVAL` (`[10,20] => [30,40]` e `[10,20] => NEGATE([10,20])`). | 100% rejeitados com `THOTH-ERR-CYCLE-422:REFLEXIVE_SLOT_DEPENDENCY_FORBIDDEN` sem mutação no ledger. |
| **INF-T03** | **Ciclos diretos e indiretos (`k >= 2`)** | (a) `A -> B -> A` (`EXP-C7a`); (b) ciclo indireto `p -> q -> NEGATE(p)` (oscilação de período 4 sem ponto fixo); (c) ciclo de comprimento 4 (`p1 -> p2 -> p3 -> p4 -> p1`). | A justificativa que fecharia o ciclo é rejeitada com `THOTH-ERR-CYCLE-422:CYCLIC_SLOT_DEPENDENCY_FORBIDDEN` sem mutação; `A` e `B` sem folha base permanecem `N`. |
| **INF-T04** | **Ciclo de derrota mútua (múltiplos pontos fixos)** | Base `AFFIRM(p)` e `AFFIRM(q)`; gravar `j_1: p => NEGATE(q)` (aceita — DAG `p -> q`); tentar gravar `j_2: q => NEGATE(p)` (fecha ciclo). | `j_1` aceita; `j_2` rejeitada com `CYCLIC_SLOT_DEPENDENCY_FORBIDDEN`. Resultado único determinístico: `p = SUSTAINED`, `q = ABSTAINED_UNRESOLVED_CONFLICT`. |
| **INF-T05** | **Conflito derivado em DAG válido (base + derivado)** | DAG `q -> p -> r`: `q` tem base `AFFIRM(true)`; `p` (`EXCLUSIVE_ENUM`) tem base `AFFIRM(vermelho)`; `j_1: q => AFFIRM(p, azul)`; `j_2: (p == vermelho) => AFFIRM(r)`. | `q = SUSTAINED`; `p` consolida `CONFLICTING_VALUES` (`Conflict(EXCLUSIVE_VALUE_MISMATCH)`, `raw_fde_value = B`, `ABSTAINED_UNRESOLVED_CONFLICT`); `j_2` falha (`PREMISES_UNSATISFIED`); `r = N` (`ABSTAINED_INSUFFICIENT_EVIDENCE`). |
| **INF-T06** | **Conflito derivado em diamante convergente e esgotamento** | (a) `s -> q1 -> AFFIRM(p, vermelho)` e `s -> q2 -> AFFIRM(p, azul)` com `p -> r`; (b) `q1 -> NEGATE(p, vermelho)` e `q2 -> NEGATE(p, azul)` esgotando `D_pred = {vermelho, azul}` (`EXCLUSIVE_DOMAIN_EXHAUSTED`). | Em ambos os casos, `p` consolida conflito (`ABSTAINED_UNRESOLVED_CONFLICT`), `r` bloqueado (`N`), ancestrais `s, q1, q2` permanecem `SUSTAINED` sem retroalimentação. |
| **INF-T07** | **Conflito numérico derivado + consulta disjunta (`Audit-1B`)** | DAG `q -> p -> r`: `p` (`NUMERIC_INTERVAL`) tem base `[10, 20]`, `j_1: q => AFFIRM(p, [30, 40])`, `j_2: (p in [50, 60], NEGATE) => AFFIRM(r)`. | `p` consolida `CONFLICTING_AFFIRM_INTERVALS` (`open_conflict_ids != []`); apesar de `raw_fde_value(p, [50, 60]) == F`, `j_2` é bloqueada (`PREMISES_UNSATISFIED`) e `r = N`. |
| **INF-T08** | **Invariância à ordem topológica e à permutação de entrada** | DAGs aleatórios multidomínio (`BOOLEAN`, `FREE_TEXT`, `EXCLUSIVE_ENUM`, `NUMERIC_INTERVAL`, `EXP-C9`), executados sob ordens topológicas distintas de Kahn e permutações aleatórias de `Claim`, `Evidence`, `Justification` e `UNDERCUTS`. | 100% igualdade bit-a-bit de `DecisionMaterialTuple`, `ProvenanceTuple` e `state_projection_sha256` (`EXP-I5a`), e concordância 100% com o ponto fixo único `X*` de `T_S` obtido por oráculo exaustivo para `card(J) <= 8`. |
| **INF-T09** | **Estabilidade condicional e colapso temporal (`EXP-C5` / `EXP-C7b`)** | Cadeia acíclica `A -> B -> C` com subgrafo ortogonal `D -> E`; aplicar (a) `UNDERCUTS` temporal parcial sobre a evidência base de `A` em `[18:30, 19:00)` e (b) retratação global da evidência base de `A`. | Em (a), `A`, `B` e `C` colapsam para `N` exclusivamente em `[18:30, 19:00)` (permanecendo `SUSTAINED` fora da fatia); em (b), colapsam globalmente para `N`; `D` e `E` permanecem 100% invariantes em ambos os casos. |
| **INF-T10** | **Rejeição estática de regras fora do fragmento v0.1** | Carregar `positive_rules_v0.1.yaml` contendo `OUT-premises`, `len(in_premises) == 0` ou esquema cíclico de predicados. | Boot/carregamento abortado fail-closed com `THOTH-ERR-SCHEMA-400:UNSUPPORTED_RULE_FRAGMENT_IN_V01` ou `THOTH-ERR-CYCLE-422:CYCLIC_RULE_SCHEMA_FORBIDDEN`. |

---

## 6. Impacto Documental Futuro (Caso Aprovado em `M0` — Não Aplicado Agora)

Nenhuma alteração foi aplicada aos documentos da REV7.1 nesta etapa. Caso este adendo seja validado independentemente e aprovado pelo responsável em `M0`, sua incorporação na baseline contratual de `M1` limitará os ajustes textuais a:
1. `THOTH_COGNITIVE_DESIGN` §3.4 (substituir a frase "ponto fixo mínimo positivo `O(V + E)`" pela especificação das Seções 3 e 4 deste adendo).
2. `THOTH_INTERFACE_CONTRACTS` §3.1 e §5 (adicionar `APPEND_JUSTIFICATION` na matriz §3.1 com verificação de aciclicidade de `G_slot(ActivePath)` e subcódigos de `THOTH-ERR-CYCLE-422`).
3. `THOTH_EXPERIMENT_PLAN` (incorporar `INF-T01`–`INF-T10` em `EXP-C2`, `EXP-C5`, `EXP-C7`, `EXP-C9` e `EXP-I5a`).
4. `THOTH_DECISION_REGISTER` (vincular a adoção do fragmento acíclico de slots à deliberação humana em `M0`, mantendo `D-007`–`D-022` sob aprovação explícita do responsável).
