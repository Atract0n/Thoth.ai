# THOTH_COGNITIVE_DESIGN_v0.1 — Arquitetura Formal do Núcleo Cognitivo e Memória

**Projeto:** THOTH.ai  
**Componente:** Pilar B — `THOTH COGNITIVE` + Camada `MEMORY`  
**Versão:** 0.1 (Proposta formal — pendente de revisão e aprovação)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01/THOTH_COGNITIVE_DESIGN_v0.1.md`  
**Destino sugerido pós-aprovação:** `03_COGNITIVE_ARCHITECTURE/docs/THOTH_COGNITIVE_DESIGN_v0.1.md` `(PROPOSTA)`

> **Escopo e honestidade científica:** este documento especifica um **núcleo cognitivo simbólico-evidencial mínimo, determinístico, implementável em CPU pura e rigorosamente testável** para representação de afirmações, preservação de conflitos, inferência controlada, manutenção de justificativas, revisão auditável e abstenção. Ele **não** alega inteligência geral, compreensão semântica universal ou raciocínio de senso comum aberto `(FATO DA PASTA: Carta §1, §9; Prompt §8)`.

---

## 1. Comparação Formal de Abordagens (Papéis Não Intercambiáveis)

Um erro comum em arquiteturas cognitivas é tratar lógica paraconsistente, revisão de crenças e sistemas de manutenção de justificativas (TMS) como alternativas mutuamente exclusivas. Cientificamente, **eles resolvem subproblemas ortogonais** `(FONTE EXTERNA)` `(INFERÊNCIA)`. A tabela abaixo compara quatro famílias formais verificadas:

| Dimensão | **1. Lógica Paraconsistente / 4 Valores (Belnap–Dunn FDE & Bilattices)** | **2. Revisão de Crenças (AGM / Belief Base Revision de Hansson)** | **3. Manutenção de Justificativas (Doyle JTMS / de Kleer ATMS)** | **4. Argumentação Abstrata (Dung — Semântica Fundamentada)** |
|---|---|---|---|---|
| **Referências Primárias `(FONTE EXTERNA)`** | Dunn (1976) [DOI:10.1007/bf00373152](https://doi.org/10.1007/bf00373152); Belnap (1977) [DOI:10.1007/978-94-010-1161-7_2](https://doi.org/10.1007/978-94-010-1161-7_2); Ginsberg (1988) [DOI:10.1111/j.1467-8640.1988.tb00278.x](https://doi.org/10.1111/j.1467-8640.1988.tb00278.x); da Costa (1974) [DOI:10.1305/ndjfl/1093891487](https://doi.org/10.1305/ndjfl/1093891487); Priest (1979) [DOI:10.1007/BF00258428](https://doi.org/10.1007/BF00258428) | Alchourrón, Gärdenfors & Makinson (1985) [DOI:10.2307/2274239](https://doi.org/10.2307/2274239); Hansson (1999) ISBN `978-0-7923-5324-9` | Doyle (1979) [DOI:10.1016/0004-3702(79)90008-0](https://doi.org/10.1016/0004-3702(79)90008-0); de Kleer (1986) [DOI:10.1016/0004-3702(86)90080-9](https://doi.org/10.1016/0004-3702(86)90080-9) | Dung (1995) [DOI:10.1016/0004-3702(94)00041-X](https://doi.org/10.1016/0004-3702(94)00041-X); Pollock (1987) [DOI:10.1207/s15516709cog1104_4](https://doi.org/10.1207/s15516709cog1104_4) |
| **Problema Central que Resolve** | **Semântica de estado sob conflito e lacuna:** distingue $\mathbf{N}$ (sem evidência), $\mathbf{T}$ (suporte), $\mathbf{F}$ (contestação) e $\mathbf{B}$ (conflito) sem explosão (*ex falso quodlibet*). | **Dinâmica racional de mudança:** define como incorporar nova evidência que contradiz crenças prévias com **mudança mínima** (*minimal change*) em bases finitas. | **Rastreabilidade causal e propagação localizada:** mantém o grafo explícito `(IN-list, OUT-list) -> conclusão`, bloqueia ciclos e atualiza apenas nós dependentes. | **Derrotabilidade e abstenção cética:** modela ataques mútuos e derrotadores (*rebutting* vs. *undercutting*); semântica fundamentada marca empates como `UNDECIDED`. |
| **O que NÃO Resolve Sozinha** | Não rastreia quem depende de quem, não revoga inferências derivadas, não decide qual lado prevalece diante de evidência superior. | AGM clássico exige consistência imediata (não preserva conflito aberto) e fecha teorias dedutivamente (intratável). | JTMS original usa apenas `IN`/`OUT` e tenta eliminar contradições por backtracking; ATMS pode explodir exponencialmente em ambientes. | Não especifica armazenamento versionado, rollback temporal ou lógica interna de proposições compostas. |
| **Complexidade Operacional** | $O(1)$ por proposição (muito leve). | Polinomial em bases finitas com política de prioridade explícita. | Linear no subgrafo afetado $O(|V_{\text{af}}| + |E_{\text{af}}|)$ para JTMS fundamentado. | Polinomial para semântica fundamentada (ponto fixo mínimo). |
| **Papel na Arquitetura Combinada `FDE-JTMS-BR` `(PROPOSTA)`** | **Camada 1 — Semântica Epistêmica** (valores $\mathbf{T}, \mathbf{F}, \mathbf{B}, \mathbf{N}$ + quarentena `NAO_VERIFICADA`). | **Camada 3 — Política de Revisão de Base** (mudança mínima, preservação histórica, resolução auditável). | **Camada 2 — Grafo de Justificativas e Propagação** (proveniência, invariância de nós não afetados, anti-ciclo). | **Camada 3b — Critério de Abstenção Cética** (empate ou ataque mútuo não resolvido → abstenção obrigatória). |

**Nota sobre alternativas paraconsistentes descartadas para v0.1 `(PROPOSTA)`:**
- **Lógica $C_n$ de da Costa (1974):** poderosa para lógicas de inconsistência formal (LFIs) com operador de consistência $\circ A$, mas adiciona complexidade sintática desnecessária para um núcleo v0.1 focado em evidências e conflitos localizados `(INFERÊNCIA)`.
- **LP de Priest (1979):** possui apenas 3 valores ($\mathbf{T}, \mathbf{F}, \mathbf{B}$), **não** distinguindo ausência de evidência ($\mathbf{N}$) — indispensável no THOTH.ai para separar ignorância/abstenção de conflito ativo `(INFERÊNCIA)`.
- **ATMS de de Kleer (1986):** descartado para v0.1 pelo risco de explosão combinatória de *labels* de suposições; JTMS fundamentado cobre 100% dos requisitos v0.1 com complexidade previsível `(INFERÊNCIA)`.

---

## 2. Modelo Canônico de Entidades e Relações (7 Entidades)

Atendendo à resolução `CONF-02` e à decisão proposta `D-014`, o núcleo cognitivo formaliza exatamente **7 entidades** interligadas por chaves imutáveis:

```mermaid
erDiagram
    SOURCE ||--o{ CLAIM : "origina"
    SOURCE ||--o{ EVIDENCE : "fundamenta"
    CLAIM ||--o{ EVIDENCE : "recebe"
    CLAIM ||--o{ JUSTIFICATION : "conclui"
    INFERENCE ||--|| JUSTIFICATION : "produz"
    CLAIM }o--o{ CONFLICT : "participa"
    EVIDENCE ||--o{ REVISION_EVENT : "dispara"
    REVISION_EVENT }o--o{ CLAIM : "afeta"
    REVISION_EVENT }o--o{ CONFLICT : "abre_ou_atualiza"
```

### 2.1 Definição Formal das 7 Entidades `(PROPOSTA)`

1. **`Source`** (Fonte de informação — alinhada a `prov:Agent`/`prov:Entity` do W3C PROV-DM):
   - `source_id` (UUID/URN), `source_type` (`PRIMARY_DOCUMENT | PEER_REVIEWED | OFFICIAL_RECORD | HUMAN_OPERATOR | SENSOR_TEST | NEURAL_PROPOSAL | EXTERNAL_WEB`), `name`, `author_or_org`, `uri_or_location`, `acquired_at_utc`, `license_spdx`, `content_sha256`, `independence_group_id` *(usado para defesa anti-Sybil: fontes que derivam da mesma origem compartilham grupo)*, `reliability_tier` (`TIER_1_VERIFIED_PRIMARY | TIER_2_CORROBORATED | TIER_3_UNVERIFIED_EXTERNAL | TIER_0_PROPOSAL_QUARANTINE`), `metadata_json`.
2. **`Claim`** (Afirmação canônica):
   - `claim_id`, `proposition_key` (chave normalizada `subject_id :: predicate_id :: scope_hash`), `subject_id`, `predicate_id`, `object_value`, `value_domain_type` (`BOOLEAN | EXCLUSIVE_ENUM | NUMERIC_INTERVAL | FREE_TEXT`), `polarity` (`AFFIRM | NEGATE`), `scope` (`{domain, valid_from, valid_to, qualifiers}`), `origin_source_id`, `origin_type` (`ASSERTED_SOURCE | DERIVED_INFERENCE | NEURAL_PROPOSAL`), `created_at_utc`, `epistemic_status` (`SUSTENTADA | CONTESTADA | CONFLITANTE | INDETERMINADA | NAO_VERIFICADA`), `lifecycle_status` (`ACTIVE | SUPERSEDED | RETRACTED`), `fde_value` (`T | F | B | N`), `event_seq_created`, `event_seq_updated`.
3. **`Evidence`** (Evidência explícita ligada a uma afirmação):
   - `evidence_id`, `claim_id`, `source_id`, `stance` (`SUPPORTS | CONTESTS | UNDERCUTS`), `evidence_kind` (`DIRECT_OBSERVATION | PRIMARY_CITATION | FORMAL_TEST | EXPERT_ATTESTATION | RETRACTION_NOTICE | CONTRADICTING_MEASUREMENT`), `strength_class` (`HIGH_PRIMARY | MEDIUM_CORROBORATED | LOW_PRELIMINARY`), `method`, `excerpt_or_payload_hash`, `rationale`, `status` (`ACTIVE | UNDERCUT | RETRACTED`), `created_at_utc`.
   - *Nota de Pollock (1987) `(FONTE EXTERNA)`:* `CONTESTS` é um derrotador de refutação (*rebutting* — ataca a conclusão $p$ oferecendo evidência para $\neg p$); `UNDERCUTS` é um derrotador de enfraquecimento (*undercutting* — invalida a ligação inferencial ou a confiabilidade de outra evidência específica sem afirmar $\neg p$).
4. **`Inference`** (Registro de execução de uma regra em um instante):
   - `inference_id`, `rule_id`, `rule_version`, `input_claim_ids[]`, `out_premise_claim_ids[]` *(premissas que devem estar ausentes/não-sustentadas em regras derrotáveis)*, `output_claim_id`, `executed_at_utc`, `request_id`, `status` (`APPLIED | BLOCKED_CONFLICT | BLOCKED_CYCLE | BLOCKED_INSUFFICIENT | INVALIDATED`).
5. **`Justification`** (Aresta estrutural persistente no grafo JTMS):
   - `justification_id`, `target_claim_id`, `inference_id`, `in_premises[]` (`claim_ids` que devem estar `SUSTENTADA`), `out_premises[]` (`claim_ids` que não podem estar `SUSTENTADA` nem `CONFLITANTE`), `evidence_ids[]`, `rule_id`, `rule_version`, `is_grounded` (bool — falso se depender de ciclo), `is_valid` (bool — projetado dinamicamente pelo JTMS).
6. **`Conflict`** (Registro explícito de incompatibilidade preservada):
   - `conflict_id`, `proposition_key`, `conflicting_claim_ids[]` (≥ 2 afirmações incompatíveis), `conflict_type` (`DIRECT_POLARITY | EXCLUSIVE_VALUE_MISMATCH`), `compatibility_condition` (descrição formal do escopo compartilhado), `status` (`OPEN | RESOLVED_BY_EVIDENCE | ABSTAINED_UNIDENTIFIABLE`), `opened_at_event_seq`, `resolved_at_event_seq` (nullable), `resolution_revision_event_id` (nullable).
7. **`RevisionEvent`** (Evento auditável imutável de alteração de estado):
   - `revision_id`, `event_seq` (monotônico global), `event_type` (`EVIDENCE_ADDED | EVIDENCE_UNDERCUT | CONFLICT_OPENED | CONFLICT_RESOLVED | BELIEF_REVISED | ABSTENTION_RECORDED | ROLLBACK_COMPENSATING`), `trigger_evidence_id` (nullable), `policy_id`, `policy_version`, `affected_claim_ids[]`, `unaffected_count_verified` (opcional em auditoria), `before_snapshot_json`, `after_snapshot_json`, `decision_summary`, `rationale`, `actor`, `request_id`, `timestamp_utc`, `prev_event_sha256`, `event_sha256`.

---

## 3. Representação Formal, Semântica 4-Valores e Regras de Inferência

### 3.1 Representação de Afirmações Positivas, Negativas e Incompatibilidade `(PROPOSTA)`

Para cada proposição canônica $p = (\text{subject}, \text{predicate}, \text{value}, \text{scope})$, definem-se duas polaridades explícitas:
- **Afirmação positiva:** $+p \equiv \text{Claim}(p, \text{polarity}=\texttt{AFFIRM})$.
- **Afirmação negativa:** $-p \equiv \text{Claim}(p, \text{polarity}=\texttt{NEGATE})$.
- **Incompatibilidade de domínio exclusivo:** se `predicate` é funcional/exclusivo no mesmo `scope` (ex.: `capital_de(Brasil, v)` ou `status_teste(X, v)`), então $\text{Claim}(s, r, v_1, c, \texttt{AFFIRM})$ e $\text{Claim}(s, r, v_2, c, \texttt{AFFIRM})$ com $v_1 \neq v_2$ implicam incompatibilidade mútua explícita (cada qual atua como evidência contestadora indireta ou par em `Conflict` para a outra).

### 3.2 Semântica Belnap–Dunn Estendida com Quarentena (`FDE + Q`) `(PROPOSTA)`

Para uma proposição canônica $p$ em um escopo $c$, sejam:
- $E^+(p, c)$: conjunto de evidências **ativas e não-undercut** com `stance = SUPPORTS` (excluindo `TIER_0_PROPOSAL_QUARANTINE`) ou justificativas JTMS **válidas e fundamentadas** para $+p$.
- $E^-(p, c)$: conjunto de evidências **ativas e não-undercut** com `stance = CONTESTS` (ou `SUPPORTS` para $-p$ / valor exclusivo alternativo) ou justificativas JTMS válidas e fundamentadas para $-p$.
- $Q(p, c)$: indicador booleano de existência de proposta em quarentena (`NEURAL_PROPOSAL` sem evidência independente).

A função de valoração epistêmica $v(p, c)$ mapeia $(E^+, E^-, Q)$ para o estado canônico de `Claim`:

| Condição sobre Evidências Independentes Ativas | Valor Belnap–Dunn ($\mathcal{FOUR}$) | `epistemic_status` (Spec v0.1/v0.2) | Ação Permitida pelo Orquestrador |
|---|---|---|---|
| $E^+ \neq \emptyset$ e $E^- = \emptyset$ (ou $E^+$ domina estritamente $E^-$ sob política explícita `P-REV-01`) | $\mathbf{T} = \{1\}$ | **`SUSTENTADA`** | Pode apresentar como conclusão sustentada **com trilha de fontes/justificativas**. |
| $E^+ = \emptyset$ e $E^- \neq \emptyset$ (ou $E^-$ domina estritamente $E^+$ sob `P-REV-01`) | $\mathbf{F} = \{0\}$ | **`CONTESTADA`** | Apresentar como contestada com evidências contrárias. |
| $E^+ \neq \emptyset$ e $E^- \neq \emptyset$ e **nenhum lado domina estritamente** sob `P-REV-01` | $\mathbf{B} = \{1, 0\}$ | **`CONFLITANTE`** | Preservar **ambas** as afirmações em `Conflict`; **bloquear inferências arbitrárias**; **abster-se** de escolher vencedora. |
| $E^+ = \emptyset$ e $E^- = \emptyset$ e $Q(p,c) = \text{False}$ | $\mathbf{N} = \emptyset$ | **`INDETERMINADA`** | Declarar evidência insuficiente; **abster-se**. |
| $E^+ = \emptyset$ e $E^- = \emptyset$ e $Q(p,c) = \text{True}$ | $\mathbf{N}_Q$ (quarentena) | **`NAO_VERIFICADA`** | Exibir apenas como **hipótese/proposta não verificada**; **vedar gravação como fato** na Memória Semântica. |

### 3.3 Por que Contradições NÃO Causam Explosão Lógica `(INFERÊNCIA)`

Na lógica clássica, a presença de $p$ e $\neg p$ implica $q$ para qualquer $q$ arbitrário ($p, \neg p \models_{\text{CL}} q$). Na semântica Belnap–Dunn FDE `(FONTE EXTERNA: Belnap, 1977; Dunn, 1976)`:
- Atribuindo $v(p) = \mathbf{B}$ e $v(q) = \mathbf{N}$ (ou $\mathbf{F}$), tanto $p$ quanto $\neg p$ contêm $1$ ($1 \in v(p)$ e $1 \in v(\neg p)$), porém $1 \notin v(q)$. Logo **$p, \neg p \not\models_{\text{FDE}} q$**.
- Ademais, no motor `THOTH COGNITIVE`, todas as regras de inferência seguem **Guarda Anti-Conflito e Anti-Explosão**:

### 3.4 Regras de Inferência, Condições de Aplicação e Tratamento de Ciclos `(PROPOSTA)`

Todas as regras residem versionadas na **Memória Procedural** (`04_MEMORY/procedural/rules_v0.1.yaml`). Regras canônicas de v0.1:

1. **R1 — Modus Ponens Derrotável Guardado (`GUARDED_DEFEASIBLE_MP`):**
   - Forma: $\text{se } \forall i \in \text{IN}: \text{status}(p_i) = \texttt{SUSTENTADA} \;\land\; \forall j \in \text{OUT}: \text{status}(o_j) \notin \{\texttt{SUSTENTADA}, \texttt{CONFLITANTE}\}$, então derivar $q$ criando `Inference` + `Justification(in=IN, out=OUT)`.
   - **Guarda crucial:** se qualquer premissa $p_i$ tiver status `CONFLITANTE` ($\mathbf{B}$), `INDETERMINADA` ($\mathbf{N}$), `CONTESTADA` ($\mathbf{F}$) ou `NAO_VERIFICADA`, a regra **NÃO dispara** (`status = BLOCKED_CONFLICT` ou `BLOCKED_INSUFFICIENT`). O conflito fica estritamente confinado à proposição conflitante!
2. **R2 — Detecção Automática de Conflito (`CONFLICT_DETECTOR`):**
   - Sempre que $+p$ e $-p$ (ou dois valores exclusivos $v_1 \neq v_2$ no mesmo `proposition_key`) possuírem evidências ativas independentes, cria-se ou atualiza-se um registro `Conflict` vinculando ambas as `Claims`, sem remover nenhuma delas.
3. **R3 — Verificação de Fundamentação e Bloqueio de Ciclos (`WELL_FOUNDED_JTMS`):**
   - Uma afirmação derivada $q$ só é **fundamentada (`is_grounded = True`)** se existir ao menos uma `Justification` válida cuja cadeia de premissas `IN` termine em **evidências base externas ativas** (folhas sem dependência circular), verificada por cálculo de ponto fixo mínimo (propagação *bottom-up* a partir de nós com evidência direta ativa — algoritmo linear $O(|V|+|E|)$ equivalente à fundamentação bem-formada de Doyle/Dung) `(FONTE EXTERNA)` `(INFERÊNCIA)`.
   - **Consequência:** se $A$ só é justificado por $B$ e $B$ só é justificado por $A$ ($A \leftrightarrow B$), nenhum dos dois é alcançável a partir de evidência base no ponto fixo mínimo; ambos recebem `is_grounded = False`, status `INDETERMINADA`, e a tentativa de fechamento de ciclo gera evento `BLOCKED_CYCLE`.
4. **R4 — Política de Revisão Evidencial Explícita (`P-REV-01`, Versão `0.1.0`) `(PROPOSTA)`:**
   - **Proibição de "voto por contagem bruta" (defesa anti-Sybil):** 10 cópias da mesma notícia ou 10 fontes no mesmo `independence_group_id` contam como **1 única fonte independente**.
   - **Critério de dominância estrita (sem pesos numéricos opacos em v0.1):**
     1. Se uma evidência de retratação (`RETRACTION_NOTICE`) da própria fonte original ou um derrotador `UNDERCUTS` de nível `HIGH_PRIMARY` desativa todas as evidências de um dos lados → o lado remanescente passa a dominar estritamente.
     2. Caso contrário, compara-se o conjunto de **grupos independentes ativos** em cada lado pela hierarquia ordinal explícita de classe de evidência (`HIGH_PRIMARY` > `MEDIUM_CORROBORATED` > `LOW_PRELIMINARY`):
        - Um lado **domina estritamente** apenas se: (a) possui evidência de classe estritamente superior à máxima classe do lado oposto (ex.: `HIGH_PRIMARY` verificado contra `LOW_PRELIMINARY` não corroborado), **OU** (b) na mesma classe, possui corroboração de $\ge 2$ grupos independentes contra apenas 1 grupo do lado oposto **e** a regra do domínio autoriza desempate por corroboração independente (`allow_corroboration_tiebreak = True`).
     3. Em **qualquer outro caso** (empate de classe e independência, evidências incomparáveis, ou ausência de evidência discriminante) → **nenhum lado domina**: o estado permanece `CONFLITANTE` ($\mathbf{B}$) e a consulta retorna **ABSTENÇÃO JUSTIFICADA (`ABSTAINED_UNIDENTIFIABLE`)**.
5. **R5 — Propagação Localizada (Garantia de Estabilidade de Conclusões Não Afetadas):**
   - Ao ocorrer um `RevisionEvent` sobre um conjunto $S$ de `Claims`, o algoritmo JTMS percorre exclusivamente o fecho transitivo dos **dependentes diretos e indiretos** de $S$ no grafo de justificativas ($\text{Reach}_{\text{out}}(S)$). Qualquer afirmação $u \notin \text{Reach}_{\text{out}}(S)$ **nem sequer é reavaliada nem tocada**, garantindo matematicamente estabilidade 100% de conclusões ortogonais (`EXP-C5` / Teste D) `(INFERÊNCIA)`.

---

## 4. Exemplos Passo a Passo de Execução

### Exemplo 1 — Conflito Preservado Sem Explosão (`EXP-C1` e `EXP-C2`)
1. **Estado inicial (`event_seq = 0`):** base vazia. Regra na Memória Procedural: `R_alerta: temperatura_alta(Reator_1) => ativar_resfriamento(Reator_1)`.
2. **Entrada 1 (`event_seq = 1`):** Fonte `S1` (`Sensor_A`, `MEDIUM_CORROBORATED`, grupo `G1`) registra `Claim C1: temperatura_alta(Reator_1) [AFFIRM]` com `Evidence E1 (SUPPORTS)`.
   - Avaliação: $E^+ = \{E1\}, E^- = \emptyset \implies v = \mathbf{T}$ (`SUSTENTADA`).
   - `R_alerta` dispara → cria `Claim C_der: ativar_resfriamento(Reator_1)` com `Justification J1(IN=[C1], rule=R_alerta)` → `C_der` fica `SUSTENTADA`.
3. **Entrada 2 (`event_seq = 2`):** Fonte independente `S2` (`Sensor_B`, `MEDIUM_CORROBORATED`, grupo `G2`) registra `Claim C2: temperatura_alta(Reator_1) [NEGATE]` com `Evidence E2 (SUPPORTS C2 / CONTESTS C1)`.
   - Avaliação sobre `proposition_key = (Reator_1, temperatura_alta, t0)`: $E^+ = \{E1\text{ (G1, MED)}\}$, $E^- = \{E2\text{ (G2, MED)}\}$. Empate entre grupos independentes de mesma classe!
   - **Preservação:** `C1` e `C2` permanecem **ambas armazenadas** com suas fontes `S1` e `S2`; abre-se `Conflict K1(claims=[C1, C2], status=OPEN)`; ambas assumem `fde_value = B`, `epistemic_status = CONFLITANTE`.
   - **Propagação localizada & não explosão:** o JTMS visita apenas dependentes de `C1` → encontra `J1` → como `C1` não é mais `SUSTENTADA`, `J1.is_valid = False` e `C_der` transita de `SUSTENTADA` para `INDETERMINADA` (ou suspensa por conflito na premissa). Nenhuma proposição arbitrária $q$ (ex.: `pressao_critica(Reator_1)`) pode ser derivada!

### Exemplo 2 — Evidência Discriminante, Revisão Mínima e Preservação de Conclusões Ortogonais (`EXP-C4` e `EXP-C5`)
1. **Contexto adicional ortogonal (`event_seq = 3`):** Fonte `S3` afirma `Claim C_ort: energia_rede_estavel(Planta_1) [AFFIRM]` com `Evidence E3` → `C_ort` está `SUSTENTADA` (desconectada do subgrafo de `Reator_1`).
2. **Nova evidência discriminante (`event_seq = 4`):** Fonte `S4` (`Calibracao_Primaria_Certificada`, `HIGH_PRIMARY`, grupo `G4`) emite `Evidence E4 (SUPPORTS C1)` **e** `Evidence E5 (UNDERCUTS E2, motivo="Sensor_B apresentou falha de calibração no log de diagnóstico")`.
3. **Revisão (`RevisionEvent REV-04`):**
   - `E2` passa a `status = UNDERCUT` (preservada no histórico, não apagada!).
   - Reavaliação de `temperatura_alta(Reator_1)`: $E^+ = \{E1, E4\}$ vs. $E^- = \emptyset \implies v = \mathbf{T}$ (`SUSTENTADA`).
   - `C1` volta a `SUSTENTADA` (`lifecycle=ACTIVE`); `C2` transita para `CONTESTADA` (`lifecycle=SUPERSEDED`, mantida integralmente para auditoria); `Conflict K1` passa a `RESOLVED_BY_EVIDENCE` apontando para `REV-04`.
   - Propagação JTMS: reativa `J1` → `C_der` retorna a `SUSTENTADA`.
   - **Invariância:** `C_ort` (`energia_rede_estavel`) não pertence a $\text{Reach}_{\text{out}}(\{C1, C2\})$ → seu `event_seq_updated` permanece inalterado (`= 3`), provando mudança mínima!

### Exemplo 3 — Caso Não Identificável e Abstenção Obrigatória (`EXP-C6`)
- Duas fontes independentes de mesma classe (`S_A` e `S_B`, ambas `MEDIUM_CORROBORATED`) afirmam valores mutuamente exclusivos sobre `autor_documento(Doc_X)`: `"Autor_1"` vs. `"Autor_2"`, sem evidência primária discriminante.
- Resultado: `Conflict K2(status=ABSTAINED_UNIDENTIFIABLE)`; consulta sobre `autor_documento(Doc_X)` retorna `decision_type = ABSTAIN`, listando ambas as hipóteses, suas fontes e exatamente qual tipo de evidência discriminante seria necessária para decidir.

### Exemplo 4 — Bloqueio de Ciclo de Justificativa (`EXP-C7`)
- Base contém regras `R_ab: A => B` e `R_ba: B => A`, sem evidência externa para `A` nem para `B`.
- Execução do algoritmo de ponto fixo mínimo (*well-founded grounding*): conjunto inicial de nós fundamentados $G_0 = \emptyset$ (nenhuma evidência base). Iteração $G_1 = \emptyset$ (ponto fixo alcançado). Logo `A` e `B` permanecem `INDETERMINADA` (`is_grounded = False`); tentativas de usar `A` para justificar `B` e vice-versa são rejeitadas com `status = BLOCKED_CYCLE`.

### Exemplo 5 — Auditoria Temporal e Rollback Determinístico (`EXP-C8`)
- A qualquer momento após `event_seq = 4`, um operador autorizado solicita `rollback_to(target_event_seq = 2, reason = "Auditoria identificou erro no certificado de S4")`.
- O sistema **não apaga** os eventos 3 e 4 do `event_log`. Em vez disso:
  1. Grava um novo evento imutável `event_seq = 5` (`event_type = ROLLBACK_COMPENSATING`, `target_seq = 2`, vinculado por `prev_event_sha256` ao evento 4).
  2. Reprojeta deterministicamente as tabelas de estado ativo a partir do replay dos eventos `1..2` (ou restaura snapshot verificado de `event_seq = 2` e confirma igualdade de hash de estado).
  3. O estado ativo volta exatamente ao instante 2 (`K1 = OPEN`, `C1/C2 = CONFLITANTE`, `C_der = INDETERMINADA`), mantendo a trilha histórica integral de 1 a 5 auditável para sempre!

---

## 5. Arquitetura de Memória (4 Camadas) e Persistência SQLite

Alinhada à `THOTH_TECHNICAL_SPEC_v0.2.md` (`D-013`) e à taxonomia de Tulving (1972) / Soar (Laird, 2012) `(FONTE EXTERNA)`:

```mermaid
flowchart LR
    subgraph W["1. Memória de Trabalho (RAM / TTL)"]
        WM["Contexto da requisição atual, hipóteses temporárias, expira ao fim da sessão"]
    end
    subgraph E["2. Memória Episódica (SQLite: episodic_events)"]
        EM["Log append-only de requisições, propostas neurais, validações e decisões"]
    end
    subgraph S["3. Memória Semântica (SQLite: event_log + projeções)"]
        SM["event_log (SHA-256 chain) -> projeções de Sources, Claims, Evidences, Justifications, Conflicts"]
    end
    subgraph P["4. Memória Procedural (YAML/JSON versionado por Git/SHA-256)"]
        PM["Regras de inferência (R1-R5), Política de Revisão (P-REV-01), Política de Escrita (P-MEM-01)"]
    end

    POL["MemoryWritePolicy (Portão Obrigatório)"]
    WM -->|"Solicitação de registro"| POL
    PM -.->|"Regras somente leitura em v0.1"| POL
    POL -->|"Toda interação"| EM
    POL -->|"Somente após ValidationDecision aprovada"| SM
```

### 5.1 Esquema Físico Inicial (`04_MEMORY` — SQLite WAL) `(PROPOSTA)`
- **Por que SQLite (modo WAL + `FOREIGN KEYS = ON`) em v0.1:** biblioteca nativa do Python (zero servidor externo, zero dependência paga, 100% compatível com Colab e armazenamento persistente por cópia atômica + SHA-256 no Google Drive), transações ACID, excelente desempenho para centenas de milhares de afirmações/justificativas `(INFERÊNCIA)`.
- **Política de Escrita (`P-MEM-01`):**
  - **Memória de Trabalho:** escrita livre com escopo de `session_id` e expiração (`ttl_seconds`).
  - **Memória Episódica:** escrita *append-only* de todo evento de requisição, proposta neural, erro e decisão (incluindo abstenções), sem alterar conhecimento semântico.
  - **Memória Semântica:** escrita **estritamente bloqueada** se: (a) faltar `validation_decision_id` emitido por `THOTH COGNITIVE`; (b) a origem for exclusivamente `NEURAL_PROPOSAL` sem evidência independente (`status == NAO_VERIFICADA`); ou (c) `write_autonomy_enabled == False` para ações de promoção automática (padrão de v0.1: promoção automática de saída neural desabilitada conforme Carta §5).
  - **Memória Procedural:** **somente leitura em runtime no v0.1**; alterações de regras/políticas exigem revisão humana, incremento de versão semântica e novo hash registrado.

---

## 6. Referências Verificadas `(FONTE EXTERNA)`

1. Dunn, J. M. (1976). *Intuitive semantics for first-degree entailments and 'coupled trees'*. Philosophical Studies, 29(3), 149–168. DOI: [10.1007/bf00373152](https://doi.org/10.1007/bf00373152)
2. Belnap, N. D. (1977). *A Useful Four-Valued Logic*. In Modern Uses of Multiple-Valued Logic, Reidel/Springer. DOI: [10.1007/978-94-010-1161-7_2](https://doi.org/10.1007/978-94-010-1161-7_2)
3. Ginsberg, M. L. (1988). *Multivalued logics: a uniform approach to reasoning in artificial intelligence*. Computational Intelligence, 4(3), 265–316. DOI: [10.1111/j.1467-8640.1988.tb00278.x](https://doi.org/10.1111/j.1467-8640.1988.tb00278.x)
4. da Costa, N. C. A. (1974). *On the Theory of Inconsistent Formal Systems*. Notre Dame Journal of Formal Logic, 15(4), 497–510. DOI: [10.1305/ndjfl/1093891487](https://doi.org/10.1305/ndjfl/1093891487)
5. Priest, G. (1979). *The Logic of Paradox*. Journal of Philosophical Logic, 8(1), 219–241. DOI: [10.1007/BF00258428](https://doi.org/10.1007/BF00258428)
6. Alchourrón, C. E., Gärdenfors, P., & Makinson, D. (1985). *On the Logic of Theory Change: Partial Meet Contraction and Revision Functions*. Journal of Symbolic Logic, 50(2), 510–530. DOI: [10.2307/2274239](https://doi.org/10.2307/2274239)
7. Hansson, S. O. (1999). *A Textbook of Belief Dynamics: Theory Change and Database Updating*. Kluwer Academic Publishers. ISBN `978-0-7923-5324-9`.
8. Doyle, J. (1979). *A Truth Maintenance System*. Artificial Intelligence, 12(3), 231–272. DOI: [10.1016/0004-3702(79)90008-0](https://doi.org/10.1016/0004-3702(79)90008-0)
9. de Kleer, J. (1986). *An Assumption-based TMS*. Artificial Intelligence, 28(2), 127–162. DOI: [10.1016/0004-3702(86)90080-9](https://doi.org/10.1016/0004-3702(86)90080-9)
10. Reiter, R. (1980). *A Logic for Default Reasoning*. Artificial Intelligence, 13(1–2), 81–132. DOI: [10.1016/0004-3702(80)90014-4](https://doi.org/10.1016/0004-3702(80)90014-4)
11. Pollock, J. L. (1987). *Defeasible Reasoning*. Cognitive Science, 11(4), 481–518. DOI: [10.1207/s15516709cog1104_4](https://doi.org/10.1207/s15516709cog1104_4)
12. Dung, P. M. (1995). *On the Acceptability of Arguments and its Fundamental Role in Nonmonotonic Reasoning, Logic Programming and n-Person Games*. Artificial Intelligence, 77(2), 321–357. DOI: [10.1016/0004-3702(94)00041-X](https://doi.org/10.1016/0004-3702(94)00041-X)
13. Tulving, E. (1972). *Episodic and semantic memory*. In E. Tulving & W. Donaldson (Eds.), Organization of Memory (pp. 381–403). Academic Press.
14. Laird, J. E. (2012). *The Soar Cognitive Architecture*. MIT Press. DOI: [10.7551/mitpress/7688.001.0001](https://doi.org/10.7551/mitpress/7688.001.0001)
15. W3C (2013). *PROV-DM: The PROV Data Model*. W3C Recommendation 30 April 2013. [http://www.w3.org/TR/2013/REC-prov-dm-20130430/](http://www.w3.org/TR/2013/REC-prov-dm-20130430/)
