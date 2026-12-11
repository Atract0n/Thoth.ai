# THOTH_RESEARCH_INVENTORY_v0.1 — Inventário Científico e Frente de Eficiência do Projeto THOTH.ai

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`)  
**Missão:** Missão 04 — Preparação documental de M2-B (Motor Cognitivo Próprio)  
**Escopo do levantamento:** **Exclusivamente interno ao projeto `Thoth.ai`** *(zero mistura com outros projetos, pastas ou bibliotecas externas)*  
**Versão:** `v0.1` *(documento de preparação — sujeito à validação independente do ChatGPT e deliberação do responsável)*  
**Versão contratual vigente:** `0.7.0-draft` *(preservada sem congelamento automático)*  
**Data:** 08/12/2026  
**Localização oficial:** `11_DOCUMENTATION/THOTH_RESEARCH_INVENTORY_v0.1.md`

---

## 1. Escopo, Isolamento de Corpus e Critério Epistêmico

### 1.1 Fronteira Estrita do Levantamento (`D-019` / Restrição §8)

Este inventário examinou **exclusivamente** os documentos científicos, arquiteturais, matemáticos e de auditoria pertencentes à árvore oficial do projeto `Thoth.ai`:

- `00_FOUNDATION/` — *Carta de Fundação e Plano de Construção v0.1*, *Especificação Técnica Inicial v0.1*, *Prompt Mestre da Missão 01* e *Ata de Aprovação M0 e Autorização de M1 v1.0*.
- `01_RESEARCH/` — `THOTH_REV7.1_FORMAL_INFERENCE_ADDENDUM.md`, `THOTH_INDEPENDENT_AUDIT_REV6.md` e registro histórico das auditorias independentes REV1–REV5, M1 e M1.1.
- `_WORKCOPY_MISSAO_01_REV7.1/` — os 11 documentos oficiais da revisão REV7.1, incluindo `THOTH_COGNITIVE_DESIGN_v0.7.md`, `THOTH_INTERFACE_CONTRACTS_v0.7.md`, `THOTH_EXPERIMENT_PLAN_v0.7.md`, `THOTH_IMPLEMENTATION_ROADMAP_v0.7.md`, `THOTH_TECHNICAL_SPEC_v0.8.md`, `THOTH_DECISION_REGISTER_v0.7.md`, `THOTH_NEURAL_DESIGN_v0.7.md` e `REV7.1_INDEPENDENT_VALIDATION.md`.
- `11_DOCUMENTATION/` e `07_EXPERIMENTS/` — registros de encerramento e pacotes de evidência de M1 (`0.7.0.dev3`) e M2-A (`0.7.0.dev6`).

**Declaração de isolamento:** nenhum documento, algoritmo, nota de pesquisa ou pasta externa ao projeto `Thoth.ai` foi consultado, referenciado ou mesclado neste levantamento.

### 1.2 Taxonomia Epistêmica Obrigatória (Quatro Classes Fechadas)

Cada formulação científica ou técnica avaliada neste documento é classificada estritamente em uma (ou na transição explícita entre duas) das quatro categorias normativas da Missão 04 (§5):

| Classificação | Definição Operacional | Autorização no Baseline M2-B v0.1 |
|---|---|---|
| **Técnica conhecida** | Método clássico e consolidado de lógica matemática, teoria de grafos, geometria computacional ou engenharia de sistemas, aplicado ao problema do THOTH.ai. | Permitida quando prevista em REV7.1 / Adendo Formal. |
| **Resultado demonstrado** | Propriedade com prova analítica registrada nos documentos internos de `Thoth.ai` (REV7.1 / Adendo Formal) e/ou corroboração empírica contra oráculos exatos de força bruta (`T1`–`T5`) ou suítes validadas de M1.2 (`104/104`). | Permitido como parte do núcleo especificado de M2-B v0.1, sujeito à verificação funcional de software em `EXP-C1a`–`C9` e `INF-T01`–`T10`. |
| **Hipótese experimental** | Formulação coerente cujo ganho de eficiência, escalabilidade ou capacidade cognitiva por parâmetro/token ainda depende de medição controlada frente a baselines. | **NÃO entra como afirmação validada**; exige experimento comparativo formal (CPU em M2-B ou integrado em M5) antes de qualquer reivindicação. |
| **Proposta ainda não validada** | Ideia promissora, otimização futura ou extensão pós-v0.1 sem demonstração completa nem experimento comparativo. | **PROIBIDA no baseline M2-B v0.1**; mantida em trilha separada de pesquisa controlada até evidência comparativa e autorização expressa. |

---

## 2. Inventário das Fontes Científicas e Matemáticas Internas de `Thoth.ai`

| ID | Documento Interno (`Thoth.ai`) | Natureza | Principais Formulações Científicas e Matemáticas | Status Normativo |
|---|---|---|---|---|
| **DOC-F01** | `00_FOUNDATION/Carta de Fundação e Plano de Construção v0.1` | Fundador | Tese central da arquitetura híbrida desacoplada (motor neural leve + motor cognitivo simbólico próprio + memória persistente em 4 camadas); rejeição de aumento ingênuo de escala; decisões `D-001`–`D-006`. | Vigente (imutável) |
| **DOC-F02** | `00_FOUNDATION/Ata de Aprovação M0 e Autorização de M1 v1.0` | Governança | Aprovação de `D-007`–`D-022`; `D-019` privado e proprietário; prevalência formal do Adendo sobre §3.4 antiga; exigência de propagação de fronteiras temporais de ancestrais e canonicalização de IDs de conflito. | Vigente (vinculante) |
| **DOC-R01** | `01_RESEARCH/THOTH_REV7.1_FORMAL_INFERENCE_ADDENDUM.md` | Formal / Prova | Substituição do operador iterativo não-monotônico `T_S` pelo **DAG finito acíclico de slots `G_slot` (`INV-INF-01`)**; algoritmo topológico de 3 fases; **Teoremas 1 e 2** (terminação, unicidade do ponto fixo `X*`, invariância à permutação); separação honesta de complexidades (§4); protocolos **`INF-T01`–`INF-T10`**. | Vigente (prevalece sobre §3.4 REV7.1) |
| **DOC-R02** | `_WORKCOPY_MISSAO_01_REV7.1/THOTH_COGNITIVE_DESIGN_v0.7.md` | Especificação Formal | Lógica paraconsistente Belnap–Dunn FDE; `propkey-v1`; 4 domínios + 9 estados de `slot_consistency_status`; ponte FDE numérica por testemunhas consistentes (`1 <= len(W+) <= 2`, Helly 1D); algoritmo celular 1D sem `epsilon` com *lazy min-heaps* (`O(n log n)`); cobertura gulosa mínima sem `epsilon` (`O(m log m)`); `UNDERCUTS` 1-nível; `DecisionMaterialTuple` vs. `ProvenanceTuple`; identificabilidade finita canônica. | Vigente (baseline M2-B) |
| **DOC-R03** | `_WORKCOPY_MISSAO_01_REV7.1/REV7.1_INDEPENDENT_VALIDATION.md` | Validação Matemática Auxiliar | Verificação exaustiva `T1`–`T5` (`15.010` ensaios + `8.000` checagens de permutação, `0` divergências) dos algoritmos 1D `O(n log n)` e `O(m log m)` contra oráculos exatos de força bruta `O(2^n)` e `O(2^m)` em aritmética `Fraction` sem `epsilon`. | Corroboração matemática auxiliar *(não substitui testes M2-B)* |
| **DOC-R04** | `01_RESEARCH/THOTH_INDEPENDENT_AUDIT_REV6.md` | Auditoria / Contraexemplos | Descoberta e prova por contraexemplo de `ACH-01` (colapso `B -> N`, `B -> F`, `F -> N` em `Aff_Inter == vazio`), `ACH-02` (ambiguidade referencial de `u.claim_id` em `UNDERCUTS`), `ACH-03`–`ACH-12`; origem direta dos casos adversariais de `EXP-C1b`, `EXP-C1c`, `EXP-C4b` e `EXP-C6c`. | Registro histórico de refutação e regressão |
| **DOC-R05** | `_WORKCOPY_MISSAO_01_REV7.1/THOTH_INTERFACE_CONTRACTS_v0.7.md` & `THOTH_TECHNICAL_SPEC_v0.8.md` | Contratos | Contratos `0.7.0-draft`, taxonomia de erros `THOTH-ERR-*`, `P-MEM-01`, HMAC-SHA256 com `observed_head`, Ed25519 rollback, serialização canônica de racionais e RFC 8785 JCS, invariantes `INV-01`–`INV-10`. | Vigente (`0.7.0-draft`) |
| **DOC-R06** | `_WORKCOPY_MISSAO_01_REV7.1/THOTH_EXPERIMENT_PLAN_v0.7.md` & `THOTH_IMPLEMENTATION_ROADMAP_v0.7.md` | Experimentos / Arquitetura | Protocolos `EXP-C1a`–`EXP-C9`, baselines comparativos (`B1a`, `B1b`, `B2`, `B3`), arquitetura modular em 14 módulos de `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/` e fronteiras de desacoplamento. | Vigente (baseline M2-B) |
| **DOC-R07** | `07_EXPERIMENTS/M1_2_EVIDENCE_PACK_v0.7.0-draft/` & `M2A_EVIDENCE_PACK_v0.7.0.dev6/` | Evidência Executada | Implementação validada da persistência SQLite (`schema.sql`), `thoth_norm_v1`, `rfc8785_jcs`, `slot_dependency_validator` (gate DAG de escrita e propagação de fronteiras ancestrais), `attestation`, `write_policy` (`104/104` sem PyTorch) e baseline neural `A-Nano` (`152/152`, `8/8` T4). | Executado e encerrado |

---

## 3. Análise Estruturada da Frente Científica de Eficiência (§5)

O objetivo científico do THOTH.ai (§9) é investigar **como aumentar a capacidade cognitiva (preservação de conhecimento, detecção de contradições, inferência justificada, revisão não-monotônica e abstenção fundamentada) sem aumentar proporcionalmente parâmetros neurais, comprimento em tokens e recursos computacionais**. Abaixo, todas as formulações internas são classificadas nas 7 frentes exigidas pela Missão 04.

### 3.1 Matriz Síntese por Dimensão de Eficiência

| # | Frente de Eficiência (§5) | Formulação / Mecanismo Interno (`Thoth.ai`) | Classificação Epistêmica | Origem Interna | Status no Baseline M2-B v0.1 |
|---:|---|---|---|---|---|
| **E-01** | Redução da complexidade computacional | **Redução 1D para 2 testemunhas (`1 <= len(W+) <= 2`) + decomposição celular sem `epsilon` com *lazy min-heaps* (`H_L`, `H_R`) em `O(n log n)`** (substituindo busca exponencial `O(2^n)` sobre subconjuntos de `A_set`). | **Técnica conhecida** *(Helly 1D / sweep-line)* + **Resultado demonstrado** *(prova em `COGNITIVE v0.7` §4.2 + `T1`–`T4` 0 divergências)* | `DOC-R02`, `DOC-R03` | **Incluído no baseline v0.1** *(validar em `EXP-C1b` e `EXP-C9`)* |
| **E-02** | Redução da complexidade computacional | **Cobertura gulosa mínima sem `epsilon` para `K ⊆ N_union` em `O(m log m)`** (substituindo busca combinatória `O(2^m)` para `W-` de cardinalidade mínima). | **Técnica conhecida** *(interval covering)* + **Resultado demonstrado** *(prova em `COGNITIVE v0.7` §4.2 + `T5` 0 divergências)* | `DOC-R02`, `DOC-R03` | **Incluído no baseline v0.1** *(validar em `EXP-C1b` e `EXP-C9`)* |
| **E-03** | Redução da complexidade computacional | **Avaliação topológica em passagem única sobre `G_slot` via Kahn com *min-heap* (`O(card(V_slot) log card(V_slot) + card(E_slot))` estrutural)**, eliminando iterações de ponto fixo multi-passo e prevenindo loops infinitos. | **Técnica conhecida** *(Kahn)* + **Resultado demonstrado** *(Teoremas 1 e 2 do Adendo Formal)* | `DOC-R01` | **Incluído no baseline v0.1** *(validar em `INF-T01`–`INF-T10` e `EXP-C9`)* |
| **E-04** | Redução da complexidade computacional | **Gate incremental de aciclicidade na escrita via BFS em `O(card(V_slot) + card(E_slot))`** (`check_incremental_justification_acyclic`), evitando reconstrução global repetida por aresta. | **Técnica conhecida** *(BFS reachability)* + **Resultado demonstrado** *(implementado e testado em M1.2)* | `DOC-R01`, `DOC-R07` | **Reutilizado diretamente de M1.2** |
| **E-05** | Redução da complexidade computacional | **Parada antecipada existencial na identificabilidade finita** (`len(Ans) >= 2` encerra imediatamente com `ABSTAINED_UNIDENTIFIABLE` + testemunhas, sem enumerar todo `H_admissible`). | **Resultado demonstrado** *(correção formal em `COGNITIVE v0.7` §5)* | `DOC-R02`, `DOC-R04` | **Incluído no baseline v0.1** *(validar em `EXP-C6c`)* |
| **E-06** | Redução da complexidade computacional | **Manutenção incremental do grafo/decisões após mutação pontual** (recomputação apenas do cone de descendentes afetados no DAG). | **Proposta ainda não validada** | Derivada de `DOC-R01` §4 | **EXCLUÍDA do baseline v0.1** *(exige estudo + teste comparativo pós-v0.1)* |
| **E-07** | Recuperação seletiva de conhecimento | **Extração do subgrafo ancestral relevante `G_slot(S) = {p_alvo} ∪ Anc(p_alvo)`** e coleta de fronteiras temporais restrita a esses slots (`collect_ancestor_temporal_boundaries`), ignorando componentes desconexos da base. | **Técnica conhecida** *(alcançabilidade reversa)* + **Hipótese experimental** *(ganho real de latência/fatias em bases grandes)* | `DOC-F02`, `DOC-R01`, `DOC-R07` | **Incluído estruturalmente** *(ganho quantitativo a medir em `EXP-C9`)* |
| **E-08** | Recuperação seletiva de conhecimento | **Acesso indexado por `proposition_key` (`pk1:<sha256>`) com normalização `thoth-norm-v1` + recorte temporal `[valid_from, valid_to)` + exclusão imediata de quarentena (`TIER_0` / `UNVERIFIED_PROPOSAL`)**. | **Técnica conhecida** *(indexação canônica relacional)* | `DOC-R02`, `DOC-R05`, `DOC-R07` | **Incluído no baseline v0.1** *(sobre SQLite M1.2)* |
| **E-09** | Recuperação seletiva de conhecimento | **Recuperação seletiva guiada por saliência neural ou pré-filtragem aproximada de slots**. | **Proposta ainda não validada** | Fora do núcleo simbólico v0.1 | **EXCLUÍDA do baseline v0.1** *(risco de violar completude/determinismo; eventual avaliação apenas em M5)* |
| **E-10** | Compressão de representações cognitivas | **Coalescência ortogonal de fatias temporais adjacentes** quando `DecisionMaterialTuple` e `ProvenanceTuple` são simultaneamente idênticas. | **Resultado demonstrado** *(correção semântica REV7.1 §4.3)* + **Hipótese experimental** *(fator prático de compressão de fatias)* | `DOC-R02`, `DOC-R04` | **Incluído no baseline v0.1** *(validar em `EXP-C1c`)* |
| **E-11** | Compressão de representações cognitivas | **Representação simbólica fechada de subconjuntos infinitos de `Q` via união canônica de intervalos racionais (`feasible_region_exact`) e testemunhas mínimas (`<= 2` positivos, cobertura mínima negativa)**, evitando discretização ou amostragem densa. | **Técnica conhecida** + **Resultado demonstrado** *(bijeção canônica + `T1`–`T5`)* | `DOC-R02`, `DOC-R03` | **Incluído no baseline v0.1** |
| **E-12** | Compressão de representações cognitivas | **Compressão com perdas (sumarização) de cadeias antigas de proveniência ou compactação destrutiva de `event_log`**. | **Proposta ainda não validada** | Contraste com `INV-07` | **PROIBIDA no baseline v0.1** *(viola rastreabilidade total e replay bit-a-bit)* |
| **E-13** | Redução da dependência de tokens | **Externalização do estado epistêmico para memória semântica persistente + núcleo FDE/DAG**, permitindo que fatos, intervalos, contradições e escopos temporais sejam consultados sem ocupar janela de contexto nem exigir memorização paramétrica. | **Hipótese experimental** *(tese científica central da Carta de Fundação)* | `DOC-F01`, `DOC-R02`, `DOC-R06` | **Avaliada por protocolo comparativo** *(baselines `B1a`/`B1b`/`B2`/`B3` em M2-B e medição integrada em M5)* |
| **E-14** | Inferência sem geração textual intermediária | **Inferência dedutiva positiva em DAG, revisão não-monotônica por `UNDERCUTS`, preservação de conflitos e prova de não-identificabilidade executadas 100% em estruturas tipadas de CPU (zero tokens gerados, zero chamadas a LLM/PyTorch)**. | **Resultado demonstrado** *(determinismo, sem EFQ, auditabilidade)* + **Hipótese experimental** *(eficiência cognitiva por FLOP/Watt vs. raciocínio textual)* | `DOC-F01`, `DOC-R01`, `DOC-R02` | **Arquitetura mandatória de M2-B** *(ganho comparativo a medir em M2-B/M5)* |
| **E-15** | Memória persistente eficiente | **Event-sourcing SQLite (`event_log` com gênese `0`, linhagem e cadeia global) + projeções materializadas `ActivePath(head)` com `BEGIN IMMEDIATE`, `WAL` e tabelas de controle imunes a rollback**. | **Técnica conhecida** + **Resultado demonstrado** *(validado em M1.2 com `104/104` testes)* | `DOC-R05`, `DOC-R07` | **Reutilizado integralmente de M1.2** |
| **E-16** | Memória persistente eficiente | **Índices SQLite compostos adicionais (ex.: `(proposition_key, lifecycle_status, valid_from, valid_to)`) ou cache em memória para leituras repetidas em bases `> 10^5` registros**. | **Proposta ainda não validada** | Análise operacional de `schema.sql` | **EXCLUÍDA do baseline v0.1** *(somente se `EXP-C9` demonstrar necessidade e sem alterar `schema.sql` imutável de M1.2)* |
| **E-17** | Reutilização de resultados matemáticos | **Memoização determinística intra-consulta por `(proposition_key, target_query_spec_hash, slice_interval)`** na mesma execução sobre um `head_event_seq` fixo (evita recomputação redundante em DAGs diamante mantendo saída bit-a-bit idêntica). | **Técnica conhecida** *(programação dinâmica em DAG)* + **Hipótese experimental** *(speedup real em DAGs diamante/densos)* | `DOC-R01` §4 (`G_slot` acíclico) | **Permitida somente se validada com paridade bit-a-bit 100% contra execução sem memoização em `EXP-C9`** |
| **E-18** | Reutilização de resultados matemáticos | **Cache persistente entre consultas distintas (cross-query) com invalidação seletiva por ancestrais e `head_event_seq`**. | **Proposta ainda não validada** | Extensão futura | **EXCLUÍDA do baseline v0.1** *(risco de estado obsoleto; requer prova formal e benchmark comparativo futuro)* |
| **E-19** | Reutilização de resultados matemáticos | **Reuso direto das bibliotecas matemáticas e criptográficas já verificadas em M1.2** (`thoth_norm_v1`, `rfc8785_jcs`, `slot_dependency_validator`, `attestation`, `models_pydantic`). | **Técnica conhecida** + **Resultado demonstrado** *(M1.2 `104/104`)* | `DOC-R07` | **Obrigatório no baseline v0.1** *(zero duplicação de lógica normativa)* |
| **E-20** | Extensões formais pós-v0.1 (`D-015`) | **WFS (Well-Founded Semantics), ASP, Dung, AGM, `OUT-premises`, `UNDERCUTS` aninhados, `P-REV-01`, `InstantQuery`, provas mecanizadas em Lean 4 e intervalos multidimensionais (`d >= 2`)**. | **Proposta ainda não validada** *(no contexto integrado do THOTH.ai)* | `DOC-F02` (`D-015`), `DOC-R01` §5, `DOC-R03` §7 | **EXPLICITAMENTE FORA DO ESCOPO v0.1 (`D-015`)** |

---

## 4. Lacunas Científicas Abertas e Fronteira de Experimentação Comparativa

Para preservar rigor científico absoluto e impedir afirmações não comprovadas:

1. **Separação entre complexidade assintótica e tempo real em CPU:** embora `O(n log n + m log m)` (intervalos 1D) e `O(|V_slot| log |V_slot| + |E_slot|)` (ordenação do DAG) estejam analiticamente demonstrados, os tempos efetivos em CPU pura para escalas realistas (`n, m` de `10^2` a `10^4`, profundidade de DAG até dezenas de camadas, múltiplas fatias temporais) **ainda não foram medidos** e são objeto direto de **`EXP-C9`**.
2. **Aritmética racional exata (`Fraction`) sob cadeias longas:** no núcleo cognitivo v0.1, as operações sobre `NUMERIC_INTERVAL` são exclusivamente comparações, interseções e subtrações de extremos existentes (sem multiplicação ou adição iterada de frações em loop); portanto, o crescimento de denominadores (*coefficient swell*) não ocorre nas operações de intervalo 1D. Qualquer regra futura que introduza aritmética algébrica derivada sobre racionais deverá monitorar explicitamente o tamanho de numeradores/denominadores.
3. **Semântica 1D vs. multidimensional:** o Teorema da Redução para `<= 2` testemunhas depende essencialmente do Teorema de Helly em dimensão `d = 1`. Generalizações para `d >= 2` (exigindo até `d + 1` testemunhas e decomposição celular de maior complexidade) permanecem fora da v0.1.
4. **Capacidade cognitiva vs. escala neural (`§9`):** o marco M2-B mede rigorosamente a correção lógica, paraconsistência, revisão, identificabilidade, escalabilidade em CPU e superioridade frente a baselines simbólicos simplificados (`B1a`, `B1b`, `B2`, `B3`). A medição definitiva de ganho cognitivo por parâmetro/token do sistema híbrido completo (`THOTH NEURAL + thoth.adapter + THOTH COGNITIVE`) pertence a **`M5`**, após conclusão independente de M2-B e M4.

---

## 5. Política Vinculante de Incorporação de Hipóteses ao Baseline

Em estrito cumprimento ao §5 da Missão 04:

1. **Nenhuma formulação classificada como `Hipótese experimental` (além da arquitetura já aprovada em REV7.1/Adendo) ou `Proposta ainda não validada` pode ser incorporada ao baseline v0.1 de M2-B.**
2. Qualquer futura proposta de otimização (ex.: `E-06`, `E-16`, `E-18`) somente poderá ser considerada após:
   - conclusão integral e aprovação independente do baseline M2-B v0.1;
   - experimento comparativo controlado em CPU demonstrando **paridade semântica bit-a-bit 100%** contra o baseline (incluindo `QueryDecision`, `ProvenanceTuple`, `fde_witnesses` e `IdentifiabilityDecision`) e ganho estatisticamente mensurável em tempo/memória;
   - parecer independente do ChatGPT e autorização expressa do responsável humano.
