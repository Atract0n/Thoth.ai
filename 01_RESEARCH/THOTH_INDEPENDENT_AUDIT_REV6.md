# THOTH_INDEPENDENT_AUDIT_REV6 — Auditoria Técnica Independente da Revisão REV6

**Projeto:** THOTH.ai  
**Missão:** Missão 01 — Auditoria Científica, Matemática, Computacional e de Segurança Independente da REV6  
**Versão do Parecer:** 1.0  
**Data:** 07/12/2026  
**Pasta auditada no Google Drive:** `_WORKCOPY_MISSAO_01_REV6/` (`https://drive.google.com/drive/folders/1cgm55XlIAcSs6KTcdMNPWvNws1CYNzy8`)  
**Estado:** Parecer técnico independente (auditoria exclusivamente documental e lógico-matemática). **Não aprova decisões humanas `D-007` a `D-022`, não escolhe licença `D-019`, não congela contratos `0.6.0-draft` e não autoriza implementação ou ingestão de dados.**

---

## 1. Resumo Executivo

Esta auditoria examinou integralmente os **nove arquivos Markdown sincronizados em `_WORKCOPY_MISSAO_01_REV6/` no Google Drive**, baixados diretamente da pasta oficial da revisão com conferência de `id`, `modifiedTime`, tamanho exato em bytes e hash SHA-256 calculado sobre o conteúdo efetivamente armazenado no Drive, contrastando-os com a *Carta de Fundação v0.1*, a REV5 e a *Auditoria Independente da REV5 (ChatGPT)*.

A REV6 representa um avanço técnico real e bem direcionado: **6 das 11 correções pós-REV5 foram plenamente resolvidas** (`B3-R5`, `B5-R5`, `B6-R5`, `S2-R5`, `M1-R5` e `M2-R5`), **5 foram parcialmente resolvidas** (`B1-R5`, `B2-R5`, `B4-R5`, `S1-R5` e `S3-R5`) e **0 permaneceram não resolvidas**. A integridade estrutural dos Markdown é limpa (`22` tabelas / `219` linhas sem divergência de colunas, `4/4` blocos JSON parseáveis, `0` delimitadores de fórmula com cifrão), a contagem paramétrica independente de `A-Nano-Subword`, `A-Nano-Byte` e `A-Small` confere integralmente até o último parâmetro, e toda a governança fundadora (`D-001`–`D-006`, pendência estrita de `D-007`–`D-022`, exclusividade humana de `D-019` e gate uniforme `D-008 + D-019 + D-020` para `M3`) foi preservada.

Contudo, a tentativa ativa de refutação técnica demonstrou **2 bloqueadores formais objetivos** que impedem a aprovação técnica para congelamento de contratos (`M1`) e implementação (`M2-B`):

1. **`ACH-01` (`BLOQUEADOR` — Regressão paraconsistente em `B1-R5`):** A ponte FDE numérica agregada (`THOTH_COGNITIVE_DESIGN_v0.6.md`, §4.2, L158) exige `Aff_Inter(S) != vazio` para ativar tanto `E+` quanto o primeiro termo de `E-`. Quando há duas afirmações numéricas disjuntas (`AFFIRM([10,20])` e `AFFIRM([30,40])`), `Aff_Inter(S)` torna-se vazio e apaga todo o suporte das afirmações: uma consulta `K = [10,20]` colapsa de **`B` (contradição)** para **`N` (sem evidência)**; pior ainda, adicionando `NEGATE([10,20])`, a chegada de `AFFIRM([30,40])` **derruba `raw_fde_value` de `B` para `F` (refutação unilateral)**, violando a monotonicidade de evidência positiva da lógica Belnap–Dunn FDE.
2. **`ACH-02` (`BLOQUEADOR` — Indefinição referencial e erro de contrato em `B2-R5`):** O predicado `eligible_undercutter` (`THOTH_COGNITIVE_DESIGN_v0.6.md`, §3.1, L99) e `P-MEM-01` (`THOTH_INTERFACE_CONTRACTS_v0.6.md`, §3, L70) tornam `Claim[u.claim_id]` obrigatório em `Evidence(stance = UNDERCUTS)`, mas **não definem qual `Claim` ocupa `u.claim_id`** (a Claim-alvo atacada — caso em que o filtro não isola quarentena do undercutter — ou uma Claim justificadora própria — caso em que contradiz o diagrama ER da L61 e permite que uma Claim refutada `F` ou sem evidência `N`, porém `NONE`/`ACTIVE`, invalide evidências aceitas). Além disso, `P-MEM-01` exige em tempo de escrita (`APPEND_UNDERCUT`) cobertura de "a fatia", conceito inexistente na escrita.

Foram ainda identificados **6 achados SIGNIFICATIVOS**, **4 achados MENORES** e **4 RECOMENDAÇÕES** opcionais. Nenhum dos bloqueadores ou achados significativos amplia o escopo da v0.1; todos admitem fechamento cirúrgico antes da deliberação humana de `M0`.

**Parecer técnico conclusivo:** **`NÃO APTO — BLOQUEADORES ABERTOS.`**

---

## 2. Inventário dos Arquivos Efetivamente Auditados

### 2.1 Confirmação da Versão Sincronizada no Google Drive `(FATO DA PASTA)`
- **Pasta raiz conferida via `gdrive readonly tree`:** `Thoth.ai` (`1BPPeQhXAj94EkJKLAEACYxXHb1GMU9_a`).
- **Pasta REV6 conferida via `gdrive readonly ls` e `gdrive readonly info --json`:** `_WORKCOPY_MISSAO_01_REV6/` (`1cgm55XlIAcSs6KTcdMNPWvNws1CYNzy8`), contendo exatamente **9 arquivos `text/markdown`**, modificados entre `2026-12-07T22:53:42Z` e `2026-12-07T22:55:21Z`, sem código executável, sem JSON Schemas executáveis, sem bancos SQLite e sem datasets.
- **Reprodução independente de tamanhos e integridade:** todos os 9 downloads diretos do Drive tiveram contagem exata de bytes idêntica ao campo `size` retornado pela API do Drive (`9/9` exatos).

| Arquivo (`_WORKCOPY_MISSAO_01_REV6/`) | Drive ID | Última Modificação (UTC) | Bytes (Drive = Download) | Linhas | Tabelas (Linhas) | JSON / Mermaid | SHA-256 Integral (calculado do download direto do Drive) |
|---|---|---|---:|---:|---:|---:|---|
| `CHANGELOG_MISSAO_01_REV6.md` | `182hn2qefJhBgapnUPWYoglqla-suOU6N` | `2026-12-07T22:54:58.721Z` | 6.556 | 58 | 2 (24) | 0 / 0 | `BE6030C2EC4FE13675AB5FACC11AD90B13112CF8A952140F9C56E77427747D93` |
| `GEMINI_REVIEW_THOTH_v0.6.md` | `1P03MiYBUJkAHeEg7qIupE5-s3dM_6VAe` | `2026-12-07T22:55:08.119Z` | 5.089 | 51 | 1 (13) | 0 / 0 | `E834735BE6988AF893DEBC6EDC120FFA7B2D4AC4F61EA93755638B35CC0539D5` |
| `THOTH_TECHNICAL_SPEC_v0.7.md` | `1xMImqfpRjJx2U5XtjwZWGAA-qVKFQQjY` | `2026-12-07T22:55:21.762Z` | 10.300 | 109 | 1 (6) | 0 / 1 | `7FDEC80AF6E32CC9C2EB89F3AADA72F38B96B0409C0E2D76D3BABC81515BCED8` |
| `THOTH_NEURAL_DESIGN_v0.6.md` | `10u7mAh0OiZpmPpBYICZGWAg6Vv96idUf` | `2026-12-07T22:54:40.333Z` | 12.819 | 116 | 3 (23) | 0 / 1 | `FE2E65F23E2C510E755844951FDEAC020A77594F43D7E69F748FBA15FA7D41E3` |
| `THOTH_COGNITIVE_DESIGN_v0.6.md` | `176MI3sjGU3l7qMXqtaIVkiryQIjiBl-B` | `2026-12-07T22:54:30.745Z` | 27.155 | 195 | 2 (17) | 1 / 1 | `659095A889C6E44999EFD2C859E09273D9A0085017FAAFB580F851A4159BC175` |
| `THOTH_INTERFACE_CONTRACTS_v0.6.md` | `1xALtUjEtsd5RZgba_hAwAs9JQjN_mzZ8` | `2026-12-07T22:54:06.864Z` | 21.393 | 240 | 4 (34) | 3 / 0 | `EAA566730841FF57D21E4034C803EF4E7B88C19684B0CC95C6E5D83F41736D79` |
| `THOTH_EXPERIMENT_PLAN_v0.6.md` | `1yh8SHKnFJcPUkoPA4KezDzHK4B8hxdFv` | `2026-12-07T22:53:51.801Z` | 19.516 | 94 | 5 (58) | 0 / 0 | `9CAE8D3347F58808B7AA8BA8951534E291E46C677FB65A4EB549B0005068C19D` |
| `THOTH_DECISION_REGISTER_v0.6.md` | `1mKJYEfG0zZPTDP5ODSi2zRHsdD1-MHLU` | `2026-12-07T22:54:16.774Z` | 10.116 | 66 | 3 (34) | 0 / 0 | `DA4E4ECF72D06C908BDD280CBC240C816D43B5E962A52344859BE9DBEBE27721` |
| `THOTH_IMPLEMENTATION_ROADMAP_v0.6.md` | `1Jc3Ss3P7R9ZK3XCHnzU3YSmjQIcaVQWy` | `2026-12-07T22:53:42.472Z` | 12.175 | 106 | 1 (10) | 0 / 1 | `989D9E9DBB8576F3B3C0B63828A1AFD6C784BCF25D47A4BF321C671F5021D1B9` |

### 2.2 Validação Estrutural Independente dos Nove Markdown
- **Tabelas:** `22` tabelas e `219` linhas verificadas com `0` erros de contagem de colunas.
- **Blocos JSON:** `4/4` blocos parseáveis sem erro sintático (`1` em `COGNITIVE v0.6`, `3` em `CONTRACTS v0.6`) e `0` hashes falsos (`e3b0c442` / `9f86d081`). *(Ver porém `ACH-04` quanto à incoerência semântica interna do bloco §4.1 de `CONTRACTS v0.6`.)*
- **Delimitadores problemáticos:** `0` ocorrências do caractere cifrão nos 9 documentos.
- **Referências históricas consultadas:** `00_FOUNDATION/THOTH.ai — Carta de Fundação e Plano de Construção v0.1.docx`, `_WORKCOPY_MISSAO_01_REV3/THOTH_COGNITIVE_DESIGN_v0.3.md`, `_WORKCOPY_MISSAO_01_REV5/` (9 documentos) e `01_RESEARCH/THOTH.ai — Auditoria Independente da REV5 (ChatGPT) v0.1` (`1oR-ms9aHjaFdt75HnrwVqtc6XhISzHtSePWjuKpIH6I`).
- **Árvore preservada no Drive:** `00_FOUNDATION/` (3 Docs), `01_RESEARCH/` (5 pareceres anteriores do ChatGPT preservados), `02_NEURAL_MODEL/`–`12_BACKUPS/` (11 pastas oficiais vazias), REV1 (8 arq.), REV2 (9), REV3 (9), REV4 (9), REV5 (9) e REV6 (9).

---

## 3. Matriz de Verificação das 11 Correções (`B1-R5` a `M2-R5`)

### 3.1 Tabela Síntese

| ID | Objeto | Veredito | Achados Associados |
|---|---|---|---|
| **B1-R5** | FDE numérico agregado, `Aff_Inter`, `N_union` e verdade vacuosa | **PARCIALMENTE RESOLVIDO** | `ACH-01` (**BLOQUEADOR**), `ACH-06` (`SIGNIFICATIVO`), `ACH-12` (`MENOR`) |
| **B2-R5** | Elegibilidade dos undercutters e isolamento de quarentena | **PARCIALMENTE RESOLVIDO** | `ACH-02` (**BLOQUEADOR**) |
| **B3-R5** | Serialização canônica de frações, infinitos, hashes e RFC 8785 | **RESOLVIDO** | `ACH-11` (`MENOR`) |
| **B4-R5** | Separação entre `DecisionMaterialTuple` e `ProvenanceTuple` | **PARCIALMENTE RESOLVIDO** | `ACH-04` (`SIGNIFICATIVO`), `ACH-09` (`MENOR`) |
| **B5-R5** | Identificabilidade finita, enumeração incompleta e testemunhas | **RESOLVIDO** | `ACH-07` (`SIGNIFICATIVO`), `ACH-09` (`MENOR`), `ACH-12` (`MENOR`) |
| **B6-R5** | OR lógico entre justificativas sem independência presumida | **RESOLVIDO** | `REC-02` (`RECOMENDAÇÃO`) |
| **S1-R5** | Idempotência, nonce, ledger, concorrência e ordem de verificação do head | **PARCIALMENTE RESOLVIDO** | `ACH-03` (`SIGNIFICATIVO`), `REC-03` (`RECOMENDAÇÃO`) |
| **S2-R5** | Validade temporal da autorização Ed25519 | **RESOLVIDO** | `ACH-11` (`MENOR`) |
| **S3-R5** | Proteção criptográfica de `allow_cross_branch_restore` | **PARCIALMENTE RESOLVIDO** | `ACH-05` (`SIGNIFICATIVO`), `ACH-10` (`MENOR`) |
| **M1-R5** | Contagem de parâmetros e fórmula MFU sem RMSNorm | **RESOLVIDO** | `ACH-11` (`MENOR`), `REC-01` (`RECOMENDAÇÃO`) |
| **M2-R5** | Consistência das dependências `M0`–`M6` | **RESOLVIDO** | Nenhum |

---

### 3.2 Auditoria Detalhada por Correção

#### `B1-R5` — FDE numérico agregado, `Aff_Inter`, `N_union` e verdade vacuosa
- **Problema original:** Em REV5, a ponte FDE numérica avaliava cada `AFFIRM(I)` e `NEGATE(J)` individualmente, divergindo da região agregada (`AFFIRM([10,20]) + AFFIRM([15,25])` produzia `N` para `K=[15,20]`, e `NEGATE([10,15)) + NEGATE([15,20])` produzia `N` para `K=[10,20]`).
- **Solução proposta na REV6:** Redefine `E+` para disparar sse `A_set != vazio`, `Aff_Inter(S) != vazio` e `Aff_Inter(S) ⊆ K`; redefine `E-` para disparar sse `(Aff_Inter(S) != vazio e Aff_Inter(S) ∩ K == vazio)` OU `K ⊆ N_union(S)`, proibindo suporte por verdade vacuosa quando `Aff_Inter(S) == vazio`.
- **Evidência documental:** `THOTH_COGNITIVE_DESIGN_v0.6.md` §4.2 (L157–L158); `THOTH_TECHNICAL_SPEC_v0.7.md` §2 `INV-04` (L35); `THOTH_EXPERIMENT_PLAN_v0.6.md` §1 (L27) e §3 `EXP-C1b` (L68).
- **Análise matemática independente:** Embora a regra corrija os dois casos da REV5 e elimine verdade vacuosa, acoplar exclusivamente `E+` e o primeiro termo de `E-` à existência de `Aff_Inter(S) != vazio` **quebra a semântica paraconsistente Belnap–Dunn FDE** sempre que `A_set` contém afirmações disjuntas (`Aff_Inter(S) == vazio`). Em FDE, evidência positiva e evidência negativa são canais ortogonais e monotônicos dentro de uma mesma fatia: uma afirmação conflitante em outro intervalo não pode destruir o suporte positivo de uma afirmação válida já presente.
- **Contraexemplos, casos-limite e regressões:**
  1. **Regressão `B -> N` (`ACH-01`):** `A_set = {[10/1, 20/1], [30/1, 40/1]}`, `N_set = vazio`, `K = [10/1, 20/1]` -> `Aff_Inter = vazio` -> `E+ = False, E- = False` -> **`raw_fde_value = N`** (deveria ser **`B`**).
  2. **Regressão `B -> F` (`ACH-01`):** `A_set = {[10/1, 20/1], [30/1, 40/1]}`, `N_set = {[10/1, 20/1]}`, `K = [10/1, 20/1]` -> `Aff_Inter = vazio` -> `E+ = False, E- = True` -> **`raw_fde_value = F`** (deveria ser **`B`**; adicionar uma afirmação disjunta apagou o suporte positivo existente e converteu contradição em falsidade unilateral!).
  3. **Regressão `F -> N` (`ACH-01`):** `A_set = {[10/1, 20/1], [30/1, 40/1]}`, `N_set = vazio`, `K = [50/1, 60/1]` -> `Aff_Inter = vazio` -> **`raw_fde_value = N`** (ambas as afirmações excluem unanimemente `[50/1, 60/1]`, mas a regra retorna `N`).
  4. **Caso-limite (`ACH-12`):** o primeiro termo de `E-` omite `A_set != vazio`, apoiando-se exclusivamente na pré-condição `K ⊆ U_pred`.
  5. **Assimetria documentável (`AFFIRM + NEGATE`):** `AFFIRM([10,20]) + NEGATE([15,25])` gera `Feasible(S) = [10,15)`, mas `K = [10,15)` dá `raw_fde_value = N` porque `E+` usa `Aff_Inter` (não `Feasible`). Isso é defensável em FDE para não promover negação a prova afirmativa, mas convém registrar explicitamente.
- **Veredito:** **`PARCIALMENTE RESOLVIDO`** *(bloqueado pela regressão `ACH-01`)*.

#### `B2-R5` — Elegibilidade dos undercutters e proteção contra contaminação por propostas em quarentena
- **Problema original:** `U_ev(e, S)` e `U_just(j, S)` não verificavam `Source.reliability_tier != TIER_0_PROPOSAL_QUARANTINE` nem quarentena/lifecycle da `Claim` vinculada ao undercutter, permitindo que propostas em quarentena invalidassem evidências aceitas.
- **Solução proposta na REV6:** Introduz `eligible_undercutter(u, S, target)` exigindo `Source[u.source_id].status == ACTIVE`, `reliability_tier != TIER_0_PROPOSAL_QUARANTINE`, `Claim[u.claim_id].quarantine_state == NONE`, `lifecycle_status == ACTIVE`, `covers(Claim[u.claim_id].scope, S)` e `covers(u.scope, S)`, com falha fechada na ausência de `Claim`, `Source` ou alvo.
- **Evidência documental:** `THOTH_COGNITIVE_DESIGN_v0.6.md` §2.2 (L61–L63, L72), §3.1 (L99), §3.2 (L107), §3.3 (L113); `THOTH_INTERFACE_CONTRACTS_v0.6.md` §1 (L24) e §3 `P-MEM-01` (L70); `THOTH_TECHNICAL_SPEC_v0.7.md` §2 `INV-09` (L42); `THOTH_EXPERIMENT_PLAN_v0.6.md` `EXP-C1b` (L68) e `EXP-C4b` (L73).
- **Análise lógica independente:** A checagem de `Source.reliability_tier != TIER_0_PROPOSAL_QUARANTINE` bloqueia o ataque via fonte de quarentena. Entretanto, tornar `Claim[u.claim_id]` obrigatório em `Evidence(stance = UNDERCUTS)` cria uma **contradição referencial bloqueadora (`ACH-02`)**: o texto não define se `u.claim_id` aponta para a `Claim` alvo atacada ou para uma `Claim` própria que justifica o undercutter.
- **Contraexemplos, casos-limite e regressões:**
  1. Se `u.claim_id` for a `Claim` alvo (`e.claim_id` ou `j.target_claim_id`): a cláusula (e)-(f) valida a quarentena do *alvo* (que já é `NONE`/`ACTIVE`), não do undercutter, e falha se um undercutter atacar uma evidência cuja Claim alvo sofreu mudança de ciclo de vida.
  2. Se `u.claim_id` for uma `Claim` própria do undercutter (ex.: `"sensor_descalibrado"`): (a) contradiz o diagrama ER em `COGNITIVE v0.6` L61 (`CLAIM ||--o{ EVIDENCE : "SUPPORTS_ou_CONTESTS"`); (b) **permite que uma `Claim` própria com `raw_fde_value == F` (refutada!) ou `N` (sem evidência!) — desde que `NONE`/`ACTIVE` — invalide uma evidência aceita**, pois `eligible_undercutter` não exige `raw_fde_value == T` nem ausência de conflito!
  3. Em `CONTRACTS v0.6` §3 `P-MEM-01` (L70), exige-se na escrita (`APPEND_UNDERCUT`) que a Claim vinculada tenha *"escopo cobrindo a fatia"*, mas na escrita não existe fatia de consulta `S`.
- **Veredito:** **`PARCIALMENTE RESOLVIDO`** *(bloqueado pela ambiguidade/erro de contrato `ACH-02`)*.

#### `B3-R5` — Serialização canônica de frações, infinitos, hashes e RFC 8785
- **Problema original:** `Fraction` não tinha formato wire/hash canônico para valores não inteiros (ex.: `1/3`), gerando risco de divergência em JCS, hash e replay.
- **Solução proposta na REV6:** Strings ASCII reduzidas `numerator/denominator` com `denominator > 0`, `gcd(|numerator|, denominator) == 1`, sem zeros à esquerda, sem `+` em numerador positivo, zero exclusivo `0/1`, infinitos `-inf`/`+inf`; floats e decimais arredondados proibidos no hash; `ROUND_HALF_EVEN` restrito à apresentação humana.
- **Evidência documental:** `THOTH_COGNITIVE_DESIGN_v0.6.md` §4.2 (L154–L155); `THOTH_INTERFACE_CONTRACTS_v0.6.md` §1 (L25), §2.1 (L41), §4.1 (L129, L142); `THOTH_EXPERIMENT_PLAN_v0.6.md` `EXP-C1b` (L68) e `EXP-C8a` (L79).
- **Análise matemática independente:** A codificação estabelece uma **bijeção exata** entre `Q ∪ {-inf, +inf}` e o conjunto de strings canônicas. Por trafegar como JSON string em vez de JSON number IEEE 754, escapa integralmente da perda de precisão acima de `2^53` e das diferenças de representação decimal do ECMAScript/RFC 8785, preservando determinismo absoluto de hash para racionais arbitrários.
- **Contraexemplos, casos-limite e regressões:** Nenhum contraexemplo matemático. Apenas um detalhe `MENOR` (`ACH-11`): alinhar a redação de `EXP-C8a` (L79, `"redução 2/4 -> 1/2"`) com `COGNITIVE v0.6` (L154, `"2/4 ... são inválidos"`), distinguindo explicitamente a redução na função de serialização interna (`serialize(Fraction(2,4)) -> "1/2"`) da rejeição de strings não canônicas `"2/4"` na entrada wire/hash (`THOTH-ERR-SCHEMA-400`).
- **Veredito:** **`RESOLVIDO`**.

#### `B4-R5` — Separação entre `DecisionMaterialTuple` e `ProvenanceTuple`
- **Problema original:** A coalescência por `MaterialTuple` fundia fatias com mesma decisão mas `Claim`/`Evidence`/`Source` diferentes, apagando transições de proveniência temporal.
- **Solução proposta na REV6:** Separa `DecisionMaterialTuple(S_i)` (mantendo `MaterialTuple` como alias) e `ProvenanceTuple(S_i) = (sorted(active_claim_ids), sorted(active_evidence_ids), sorted(active_justification_ids), sorted(active_source_ids), canonical(evidence_state))`. Fatias adjacentes só coalescem se ambas as tuplas forem iguais; `overall_decision_status` e `overall_provenance_status` tornam-se dimensões independentes.
- **Evidência documental:** `THOTH_COGNITIVE_DESIGN_v0.6.md` §2.2 (L69) e §4.3 (L168–L173); `THOTH_TECHNICAL_SPEC_v0.7.md` §2 `INV-03` (L32); `THOTH_INTERFACE_CONTRACTS_v0.6.md` §1 (L26) e §4.1 (L120, L133, L146, L156); `THOTH_EXPERIMENT_PLAN_v0.6.md` §1 (L30) e §3 `EXP-C1c` (L69).
- **Análise lógica independente:** A separação matemática das duas relações de equivalência sobre fatias resolve corretamente o problema de perda de proveniência sem gerar falsos `TEMPORALLY_SEGMENTED`.
- **Contraexemplos, casos-limite e regressões (`ACH-04`):**
  1. **Enum incompleto:** o valor canônico de `overall_provenance_status` quando a proveniência é uniforme (não segmentada) **não é definido em nenhum dos 9 documentos** (apenas `PROVENANCE_SEGMENTED` aparece).
  2. **Contradição no exemplo JSON normativo (`CONTRACTS v0.6` §4.1, L123–L134):** a Fatia 1 declara `raw_fde_value: "N"`, `slot_consistency_status: "UNASSIGNED"`, `decision_status: "ABSTAINED_INSUFFICIENT_EVIDENCE"`, mas popula `provenance_tuple` com `active_claim_ids`, `active_evidence_ids`, `active_source_ids` não vazios e `evidence_state: {"<EVIDENCE_ID_PLACEHOLDER>": "ACTIVE"}` — violando o enum de `effective_status` (`EFFECTIVE_ACTIVE`, não `"ACTIVE"`), alterando o tipo de `evidence_state` (de enum escalar para dicionário sem definição em `COGNITIVE v0.6`) e contradizendo `UNASSIGNED`.
  3. **Omissão no protocolo real de teste:** o `CHANGELOG REV6` (L33) e a tabela-resumo de `EXPERIMENTS v0.6` (L30) declaram `B4-R5` em `EXP-C1c`, mas a linha do protocolo `EXP-C1c` (L69) **permaneceu inalterada da REV5** (sem caso de teste para `ProvenanceTuple` / `PROVENANCE_SEGMENTED`).
- **Veredito:** **`PARCIALMENTE RESOLVIDO`** *(pendências contratuais/documentais `ACH-04`)*.

#### `B5-R5` — Identificabilidade finita, enumeração incompleta e testemunhas divergentes
- **Problema original:** A regra de identificabilidade sobre `H_cons` não restringia `H_admissible` a domínios finitos enumeráveis nem tratava busca truncada/não decidível.
- **Solução proposta na REV6:** Limita v0.1 a `H_admissible` finito explicitamente enumerável com `max_hypotheses > 0` e flag `enumeration_complete`. Duas respostas distintas (`len(Ans) >= 2`) bastam para retornar `ABSTAINED_UNIDENTIFIABLE` com testemunhas mesmo antes do fim; `SUSTAINED` (`len(Ans) == 1`) e `MODEL_OBSERVATION_CONFLICT` (`len(H_cons) == 0`) exigem `enumeration_complete == true`; estouro de `max_hypotheses` com `len(Ans) < 2` retorna `ABSTAINED_IDENTIFIABILITY_UNPROVEN`.
- **Evidência documental:** `THOTH_COGNITIVE_DESIGN_v0.6.md` §5 (L179–L187); `THOTH_TECHNICAL_SPEC_v0.7.md` §2 `INV-04` (L36) e `INV-09` (L42); `THOTH_INTERFACE_CONTRACTS_v0.6.md` §1 (L27) e §4.2 (L160–L183); `THOTH_EXPERIMENT_PLAN_v0.6.md` `EXP-C6c` (L77).
- **Análise matemática independente:** A partição dos quatro resultados é **matematicamente sã e exaustiva** sobre espaços finitos enumeráveis. Como a não-identificabilidade é existencial (`∃ h1, h2 ∈ H_cons: g(h1) ≠ g(h2)`), a parada antecipada preserva correção; como identificabilidade e inconsistência são propriedades universais sobre `H_admissible`, exigir `enumeration_complete == true` elimina falsos positivos sob truncamento. O exemplo finito `{(x,y) ∈ Z+ × Z+ : 1 <= x <= 9, 1 <= y <= 9}` tem exatamente `81` hipóteses admissíveis e `9` consistentes com `x + y = 10` (`x` não identificável; `2*(x+y) = 20` identificável).
- **Contraexemplos, casos-limite e regressões:**
  1. **Refinamento contratual (`ACH-07`, `SIGNIFICATIVO`):** sob parada antecipada (`enumeration_complete == false`), `consistent_hypothesis_count` e `distinct_query_answer_count` no JSON §4.2 (L171–L172) precisam especificar se representam totais parciais observados ou `null`, e a ordem de enumeração de `H_admissible` deve ser declarada canonicamente determinística para preservar `EXP-I5a` (replay bit-a-bit).
  2. **Detalhes menores (`ACH-09`, `ACH-12`):** o Mermaid de `SPEC v0.7` (L67) ainda diz `"3 Abstenções"` (agora há 4) e falta nomear o código de erro `THOTH-ERR-SCHEMA-400` para rejeição de domínio infinito.
- **Veredito:** **`RESOLVIDO`** *(núcleo formal de `B5-R5` resolvido; ajuste contratual localizado registrado em `ACH-07`)*.

#### `B6-R5` — OR lógico entre justificativas sem pressupor independência epistêmica
- **Problema original:** A regra OR falava em justificativas "independentes" sem critério operacional nem vínculo com `Source.independence_group_id`.
- **Solução proposta na REV6:** Substitui por "justificativas alternativas" e define OR estritamente como disjunção lógica entre provas alternativas no ponto fixo mínimo positivo, sem exigir raízes independentes, sem somar confiança/força probatória e preservando `independence_group_id` para regras de correlação/Sybil.
- **Evidência documental:** `THOTH_COGNITIVE_DESIGN_v0.6.md` §3.3 (L123); `THOTH_TECHNICAL_SPEC_v0.7.md` §2 `INV-05` (L38); `THOTH_EXPERIMENT_PLAN_v0.6.md` `EXP-C4b` (L73); `THOTH_DECISION_REGISTER_v0.6.md` `D-012` (L56).
- **Análise lógica independente:** Totalmente coerente com sistemas dedutivos positivos / JTMS monotônicos sem soma aditiva de confiança. Elimina o acoplamento indevido entre derivabilidade lógica e independência estatística de fontes.
- **Contraexemplos, casos-limite e regressões:** Nenhum erro formal. Recomendação opcional `REC-02` para expor `distinct_independence_group_count` na auditoria de proveniência.
- **Veredito:** **`RESOLVIDO`**.

#### `S1-R5` — Idempotência, nonce, ledger, concorrência e ordem de verificação do head
- **Problema original:** Em REV5, a checagem de `observed_head` ocorria antes da consulta a `used_attestation_nonces`/`idempotency_ledger`, fazendo com que retries idênticos após commit bem-sucedido (que avançou o head) falhassem com `409 STALE_OBSERVED_HEAD`.
- **Solução proposta na REV6:** Dentro de `BEGIN IMMEDIATE`, consulta primeiro `used_attestation_nonces` (passo 1) e `idempotency_ledger` (passo 2) — retornando `receipt_json` em replays exatos e em retries pós-expiração com nova nonce e mesmo `payload_sha256` (registrando a nova nonce vinculada ao ledger) — e só exige igualdade de `observed_head` para operações novas (passo 3).
- **Evidência documental:** `THOTH_INTERFACE_CONTRACTS_v0.6.md` §2.2 (L46–L53), §3 `P-MEM-01` (L70); `THOTH_TECHNICAL_SPEC_v0.7.md` §2 `INV-02` (L27) e `INV-10` (L43); `THOTH_COGNITIVE_DESIGN_v0.6.md` §6 (L195); `THOTH_EXPERIMENT_PLAN_v0.6.md` `EXP-I1` cenários 13–15 (L89).
- **Análise de segurança e concorrência:** A ordem `autenticação -> BEGIN IMMEDIATE -> nonce/ledger -> observed_head -> escrita` corrige o bug de replay pós-commit e serializa corretamente acessos concorrentes no SQLite.
- **Contraexemplos, casos-limite e regressões (`ACH-03`):**
  1. **Omissão na validação pré-transação (L46):** a lista de checagens antes da transação não inclui `semantic_write_permitted == true` nem `target_layer == request.target_layer`. Assim, uma attestation válida emitida com `semantic_write_permitted == false` (negação explícita de escrita), mas com `nonce` nova e mesma `(idempotency_key, payload_sha256)` de uma operação já concluída, entraria no passo 2 (L49), gravaria a nonce e retornaria o recibo de sucesso `OK`!
  2. **Contradição normativa intra e interdocumental:** `CONTRACTS v0.6` §3 `P-MEM-01` (L70, pré-condição 6), `SPEC v0.7` `INV-02` (L27) e `COGNITIVE v0.6` §6 (L195) mantêm a exigência incondicional de `observed_head` igual ao head atual sem ressalvar os replays idempotentes concluídos.
- **Veredito:** **`PARCIALMENTE RESOLVIDO`** *(lacunas de especificação/consistência `ACH-03`)*.

#### `S2-R5` — Validade temporal da autorização Ed25519
- **Problema original:** Seção 2.3 validava apenas a duração `0 < exp - iat <= 300 s`, omitindo a comparação contra o relógio atual `now_utc`, permitindo aceitar autorizações Ed25519 expiradas com nonce inédito.
- **Solução proposta na REV6:** Passa a exigir explicitamente `0 < expires_at_utc - issued_at_utc <= 300 s`, `issued_at_utc <= now_utc + 5 s` e `now_utc <= expires_at_utc`, com parsing UTC estrito, rejeição com `THOTH-ERR-AUTH-401`, e validação de `[not_before_utc, not_after_utc]` e revogação de `owner_key_id`.
- **Evidência documental:** `THOTH_INTERFACE_CONTRACTS_v0.6.md` §2.3 (L58, L60), §5 (L233); `THOTH_EXPERIMENT_PLAN_v0.6.md` §1 (L34) e `EXP-I1` cenários 10 e 16 (L89).
- **Análise de segurança:** Fecha completamente o vetor de autorização Ed25519 expirada ou pós-datada, em paridade temporal rigorosa com a attestation HMAC (respeitando a janela maior de 300 s adequada à assinatura offline do responsável).
- **Contraexemplos, casos-limite e regressões:** Apenas detalhes `MENORES` (`ACH-11`): listar explicitamente `TTL <= 0` e `TTL > 300 s` de Ed25519 no texto do cenário 16 de `EXP-I1` (L89) e exigir rejeição de timestamps *naive* sem sufixo `Z`/offset explícito RFC 3339.
- **Veredito:** **`RESOLVIDO`**.

#### `S3-R5` — Proteção criptográfica de `allow_cross_branch_restore`
- **Problema original:** `allow_cross_branch_restore` ficava apenas fora da estrutura assinada `owner_rollback_authorization`, permitindo adulteração pós-assinatura.
- **Solução proposta na REV6:** Incorpora `allow_cross_branch_restore` como booleano obrigatório dentro de `owner_rollback_authorization` assinado; se repetido externamente, exige igualdade exata (`401` em divergência); a política usa exclusivamente o valor assinado e exige `target_event_seq ∈ ActivePath(current_head)` quando `false`.
- **Evidência documental:** `THOTH_INTERFACE_CONTRACTS_v0.6.md` §2.3 (L59, L61–L62) e §4.3 (L188–L205); `THOTH_EXPERIMENT_PLAN_v0.6.md` §1 (L35) e `EXP-I1` cenário 17 (L89).
- **Análise de segurança:** A adulteração de `allow_cross_branch_restore` está criptograficamente bloqueada.
- **Contraexemplos, casos-limite e regressões (`ACH-05`, `ACH-10`):**
  1. **Regressão documental frente à REV5 (`ACH-05`):** a Seção 2.3 da REV6 apagou o schema SQLite explícito de `used_owner_nonces` (presente em `CONTRACTS v0.5` L47) e a menção explícita a `(RFC 8785 JCS)` (excluindo `signature_hex`) sobre a estrutura Ed25519.
  2. **Campos externos espelhados sem regra simétrica (`ACH-05`):** `operation` (L189) e `target_event_seq` (L190) também são repetidos fora da assinatura no §4.3, mas a regra de rejeição por divergência externo vs. assinado (L59) menciona apenas `allow_cross_branch_restore`.
  3. **Código de erro e cenário detalhado ausentes (`ACH-05`):** falta código de erro explícito (ex.: `THOTH-ERR-POLICY-403 / CROSS_BRANCH_RESTORE_FORBIDDEN`) e cenário explícito em `EXP-I1` L89 para `allow_cross_branch_restore == false` com alvo fora de `ActivePath`.
  4. **Fronteira *no-op* (`ACH-10`, `MENOR`):** `0 <= target_event_seq < new_seq` (L58, L71) permite `target_event_seq == head_event_seq`.
- **Veredito:** **`PARCIALMENTE RESOLVIDO`** *(pendências contratuais/regressões localizadas `ACH-05`)*.

#### `M1-R5` — Contagem de parâmetros e fórmula MFU sem RMSNorm
- **Problema original:** `FLOPs_step_total` em REV5 usava `6 * N_total * B_eff * T` (incluindo os `4.992` parâmetros de `RMSNorm` de `A-Nano`), contradizendo a exclusão declarada de `RMSNorm`.
- **Solução proposta na REV6:** Define `N_rmsnorm = (2 * L + 1) * d_model`, `N_other_non_matmul_trainable` e `N_matmul_total = N_total - N_rmsnorm - N_other_non_matmul_trainable`, substituindo o numerador oficial por `6 * N_matmul_total * B_eff * T + 6 * L * H * d_head * T^2 * B_eff` e exigindo reconciliação a partir da classificação real de parâmetros em `EXP-N7`.
- **Evidência documental:** `THOTH_NEURAL_DESIGN_v0.6.md` §1 (L19, L26), §3 (L68–L77) e §4.2 (L97–L103); `THOTH_EXPERIMENT_PLAN_v0.6.md` `EXP-N7` (L50); `THOTH_DECISION_REGISTER_v0.6.md` `D-011` (L55); `THOTH_TECHNICAL_SPEC_v0.7.md` `INV-10` (L43).
- **Análise matemática independente:** Contagens reproduzidas independentemente em Python com precisão exata de 1 parâmetro (ver Seção 5.5): `A-Nano-Subword` (`N_total = 13.767.552`, `N_rmsnorm = 4.992`, `N_matmul_total = 13.762.560`), `A-Nano-Byte` (`N_total = 10.721.664`, `N_rmsnorm = 4.992`, `N_matmul_total = 10.716.672`) e `A-Small` (`N_total = 31.990.272`, `N_rmsnorm = 8.704`, `N_matmul_total = 31.981.568`). A contagem única de `W_emb = W_lm^T` e o termo causal `6 * L * H * d_head * T^2 * B_eff` são matematicamente consistentes.
- **Contraexemplos, casos-limite e regressões:** Nenhum erro matemático. Apenas `ACH-11` (`MENOR`: título §4 de `NEURAL v0.6` e referência indireta `"RAM REV5"` em `EXP-N7`) e `REC-01` (documentar que `6` mede FLOPs causais úteis, não `MATH` denso `12x` nem recomputação `7x`, e que `SiLU(x)*y` do SwiGLU também fica excluído).
- **Veredito:** **`RESOLVIDO`**.

#### `M2-R5` — Consistência das dependências entre `M0`, `M1`, `M2-A`, `M2-B`, `M3`, `M4`, `M5` e `M6`
- **Problema original:** `D-018` admitia leitura exigindo `M2-B` concluído antes de `M3`, divergindo do Roadmap (`M2-A -> M3`, `M2-B -> M5`).
- **Solução proposta na REV6:** Unifica `D-018`, o grafo Mermaid, o parágrafo normativo (L46), a tabela §2.1 do Roadmap (L52–L59) e o Plano Experimental: `M0 -> M1 -> (M2-A e M2-B em paralelo)`; `M3` depende exclusivamente de `M2-A + D-008 + D-019 + D-020` (não de `M2-B`); `M4` depende de `M3`; `M5` depende estritamente de `M2-B + M4` (removida a exceção preliminar ambígua da REV5); `M6` depende de `M5`.
- **Evidência documental:** `THOTH_DECISION_REGISTER_v0.6.md` `D-018` (L62); `THOTH_IMPLEMENTATION_ROADMAP_v0.6.md` §1 (L19), §2 (L26–L46, L52–L59); `THOTH_NEURAL_DESIGN_v0.6.md` §2 (L30–L32); `THOTH_EXPERIMENT_PLAN_v0.6.md` §1 (L37) e §2 (L43–L55).
- **Análise lógica independente:** O grafo dirigido resultante é 100% acíclico, idêntico em todos os documentos e fiel à *Carta de Fundação v0.1* (§8 e §10).
- **Contraexemplos, casos-limite e regressões:** Nenhum.
- **Veredito:** **`RESOLVIDO`**.

---

## 4. Novos Achados Classificados por Gravidade

| ID | Gravidade | Escopo / Origem | Descrição Objetiva (Erro Demonstrável vs. Lacuna Documental) | Arquivos / Linhas |
|---|---|---|---|---|
| **ACH-01** | **BLOQUEADOR** | FDE Numérico (`B1-R5`) | A exigência de `Aff_Inter(S) != vazio` em `E+` e no primeiro termo de `E-` destrói o suporte de afirmações numéricas sob conflito de intervalos disjuntos, causando regressões paraconsistentes demonstráveis: `B -> N`, `F -> N` e **`B -> F`** (violando monotonicidade de evidência positiva em Belnap–Dunn FDE). | `COGNITIVE v0.6` L158; `SPEC v0.7` L35; `EXPERIMENTS v0.6` L68 |
| **ACH-02** | **BLOQUEADOR** | Elegibilidade de `UNDERCUTS` (`B2-R5`) | `eligible_undercutter` e `P-MEM-01` tornam `Claim[u.claim_id]` obrigatório em `Evidence(stance=UNDERCUTS)` sem definir qual Claim ocupa `u.claim_id` (alvo vs. justificadora própria). Na leitura "alvo", não protege quarentena do undercutter; na leitura "própria", contradiz o diagrama ER (L61) e permite que uma Claim `F` (refutada) ou `N` (sem suporte) — porém `NONE`/`ACTIVE` — invalide evidências aceitas. Adicionalmente, `P-MEM-01` exige em tempo de escrita cobertura de "a fatia", inexistente na escrita. | `COGNITIVE v0.6` L61–L63, L72, L99; `CONTRACTS v0.6` L24, L70; `SPEC v0.7` L42 |
| **ACH-03** | **SIGNIFICATIVO** | Segurança `decision_attestation` (`S1-R5`) | (a) A validação pré-transação (§2.2 L46) omite `semantic_write_permitted == true` e `target_layer == request.target_layer`, permitindo que uma attestation que negou escrita (`false`) com nonce nova e `idempotency_key`/`payload` pré-existentes retorne recibo `OK` no passo 2; (b) `P-MEM-01` (L70), `SPEC v0.7` `INV-02` (L27) e `COGNITIVE v0.6` (L195) contradizem §2.2 ao exigir `observed_head` igual ao head atual sem exceção para replay idempotente. | `CONTRACTS v0.6` L46–L50, L70; `SPEC v0.7` L27, L43; `COGNITIVE v0.6` L195 |
| **ACH-04** | **SIGNIFICATIVO** | Contrato & Teste `B4-R5` | (a) Falta definir o valor canônico uniforme do enum `overall_provenance_status`; (b) tipo de `evidence_state` indefinido e exemplo JSON §4.1 (L123–L134) internamente contraditório (`raw_fde_value="N"`, `UNASSIGNED`, `ABSTAINED_INSUFFICIENT_EVIDENCE` junto com IDs ativos e valor inexistente `"ACTIVE"` em vez de `"EFFECTIVE_ACTIVE"`); (c) protocolo `EXP-C1c` (L69) não foi atualizado com teste de `ProvenanceTuple`/`PROVENANCE_SEGMENTED`, divergindo do Changelog. | `COGNITIVE v0.6` L69, L171–L173; `CONTRACTS v0.6` L120–L134, L156; `EXPERIMENTS v0.6` L30, L69 |
| **ACH-05** | **SIGNIFICATIVO** | Rollback Ed25519 (`S3-R5`) | (a) Regressão frente à REV5: schema SQLite de `used_owner_nonces` e especificação `(RFC 8785 JCS)` (excluindo `signature_hex`) sumiram de §2.3; (b) regra de igualdade externo vs. assinado (L59) cobre só `allow_cross_branch_restore`, omitindo `operation` e `target_event_seq` espelhados no JSON §4.3; (c) falta código de erro explícito e teste em `EXP-I1` L89 para `allow_cross_branch_restore == false` fora de `ActivePath`. | `CONTRACTS v0.6` L59–L62, L188–L205, L233–L234; `EXPERIMENTS v0.6` L35, L89 |
| **ACH-06** | **SIGNIFICATIVO** | Tabela total de `decision_status` | Falta tabela normativa explícita mapeando `(raw_fde_value, quarantine_state, open_conflict_ids, slot_consistency_status) -> decision_status` em `COGNITIVE v0.6`, deixando indefinido o caso em que `open_conflict_ids != []` coexiste com `raw_fde_value != B` (ex.: `DOMAIN_EXHAUSTED_BY_NEGATIONS` produzindo `F` + `Conflict(INTERVAL_NEGATION_CONTRADICTION)`, ou conflito de slot em `CONFLICTING_AFFIRM_INTERVALS` para consulta disjunta). | `COGNITIVE v0.6` L158–L165, L170 |
| **ACH-07** | **SIGNIFICATIVO** | Contrato & Determinismo `B5-R5` | Quando `enumeration_complete == false` (parada antecipada por 2 testemunhas ou estouro de `max_hypotheses`), falta definir se `consistent_hypothesis_count`/`distinct_query_answer_count` são contagens parciais observadas ou `null`, e falta exigir ordem canônica determinística de enumeração de `H_admissible` para garantir replay cognitivo bit-a-bit (`EXP-I5a`). | `COGNITIVE v0.6` L181–L186; `CONTRACTS v0.6` L167–L177 |
| **ACH-08** | **SIGNIFICATIVO** | Determinismo `propkey-v1` | `thoth-norm-v1` aplica `NFC + strip + casefold` nas chaves de `qualifiers`, mas não especifica rejeição com `THOTH-ERR-SCHEMA-400` quando duas chaves distintas colidem após normalização (ex.: `"Temp"` vs `"temp"`, ou NFC vs NFD), permitindo sobrescrita dependente da ordem do parser JSON. *(Pendência já recomendada na Auditoria REV5 §7 item 4 e ainda ausente.)* | `COGNITIVE v0.6` L79; `EXPERIMENTS v0.6` L79 |
| **ACH-09** | **MENOR** | Deriva documental REV5 -> REV6 | Referências residuais desatualizadas: (a) todos os 8 links irmãos em `SPEC v0.7` L102–L109 apontam para `v0.5`/`REV5`; (b) Mermaid de `SPEC v0.7` cita `0.5.0-draft` (L52) e `3 Abstenções` (L67, agora são 4); (c) `EXP-I3` (L91) cita `0.5.1 -> 0.5.0` (vs `0.6.1 -> 0.6.0` no Roadmap L53); (d) `ROADMAP v0.6` L71 cita `4 auditorias` no Drive (são 5) e L16 cita só `MaterialTuple`. | `SPEC v0.7` L52, L65, L67, L102–L109; `EXPERIMENTS v0.6` L91; `ROADMAP v0.6` L16, L71 |
| **ACH-10** | **MENOR** | Fronteira de rollback *no-op* | A inequação `0 <= target_event_seq < new_seq` admite `target_event_seq == head_event_seq` (rollback *no-op* que incrementa `epoch_id` sem retroceder estado). | `CONTRACTS v0.6` L58, L71 |
| **ACH-11** | **MENOR** | Precisão localizada (`B3-R5`, `S2-R5`, `M1-R5`) | (a) Distinguir rejeição wire de `"2/4"` vs redução na serialização interna (`EXP-C8a` L79 vs `COGNITIVE` L154); (b) incluir explicitamente `TTL <= 0` e `TTL > 300 s` de Ed25519 no cenário 16 de `EXP-I1` L89 e rejeição de timestamp *naive* sem timezone RFC 3339; (c) explicitar as desigualdades de RAM em `EXP-N7` L50 (em vez de `"RAM REV5"`) e adicionar `M1-R5` no título §4 de `NEURAL v0.6` L84. | `COGNITIVE v0.6` L154; `EXPERIMENTS v0.6` L50, L79, L89; `NEURAL v0.6` L84 |
| **ACH-12** | **MENOR** | Guarda defensiva `E-` e erro de domínio infinito | (a) Exigir `A_set != vazio` também na primeira cláusula de `E-` em `B1-R5` (defesa em profundidade caso `K` fora de `U_pred` escape de validação prévia); (b) explicitar código `THOTH-ERR-SCHEMA-400` para rejeição de domínio infinito em `B5-R5`. | `COGNITIVE v0.6` L158, L179; `CONTRACTS v0.6` L231 |
| **REC-01** | **RECOMENDAÇÃO** | Convenção FLOPs de atenção e SwiGLU | Em `EXP-N7`, explicitar que `6 * L * H * d_head * T^2 * B_eff` mede FLOPs úteis causais (vs `12x` em `MATH` denso e ~`7x` sob recomputação *memory-efficient*) e declarar `SiLU(x)*y` do SwiGLU entre as exclusões elementwise. | `NEURAL v0.6` L99–L100 |
| **REC-02** | **RECOMENDAÇÃO** | Auditoria de correlação sob OR | Expor `distinct_independence_group_count` na proveniência de `PropositionSlice` para tornar visível a correlação de raízes sob `OR` lógico (`B6-R5`). | `COGNITIVE v0.6` L69, L123 |
| **REC-03** | **RECOMENDAÇÃO** | Retenção de nonces e metadado de replay | Documentar política de expiração/limpeza de `used_attestation_nonces` após `expires_at_utc + 5 s` (sem apagar `idempotency_ledger`) e explicitar metadado `idempotent_replay: true` na resposta de replay. | `CONTRACTS v0.6` L48–L52 |
| **REC-04** | **RECOMENDAÇÃO** | Rastreabilidade de inventário do Drive | Restaurar tabela datada de inventário do Drive (Snapshot S4) em `GEMINI_REVIEW` para auditar evolução da árvore sem depender de revisões anteriores. | `GEMINI_REVIEW v0.6` §2 |

**Totais por gravidade:** **`2` BLOQUEADORES**, **`6` SIGNIFICATIVOS**, **`4` MENORES**, **`4` RECOMENDAÇÕES**.

*(Separação metodológica rigorosa: nenhuma questão que dependa de execução empírica futura — como VRAM real da T4, ativação efetiva de `EFFICIENT_ATTENTION` no PyTorch/Colab, taxa de skipped steps em FP16 ou BPB real em PT-BR — foi classificada como bloqueador documental.)*

---

## 5. Demonstrações e Contraexemplos

### 5.1 Demonstração Formal de `ACH-01` (Colapso de `B -> N`, `F -> N` e `B -> F` em `B1-R5`)

Sejam `U_pred = [0/1, +inf)` (temperatura em K) e a regra normativa de `THOTH_COGNITIVE_DESIGN_v0.6.md` L157–L158:
- `Aff_Inter(S) = Intersecao({U_pred} ∪ A_set)`
- `N_union(S) = Uniao(N_set)`
- `E+ <=> (A_set != vazio) ∧ (Aff_Inter(S) != vazio) ∧ (Aff_Inter(S) ⊆ K)`
- `E- <=> ((Aff_Inter(S) != vazio) ∧ (Aff_Inter(S) ∩ K == vazio)) ∨ (K ⊆ N_union(S))`

| Caso | `A_set` | `N_set` | Consulta `K` | `Aff_Inter(S)` | Saída REV6 (`E+`, `E-`, FDE) | Valor FDE Semanticamente Esperado | Diagnóstico |
|---|---|---|---|---|---|---|---|
| **Caso 1 (Base REV5)** | `{[10,20], [15,25]}` | `vazio` | `[15,20]` | `[15,20]` | `True, False -> T` | `T` | OK |
| **Caso 2 (Base REV5)** | `vazio` | `{[10,15), [15,20]}` | `[10,20]` | `[0,+inf)` | `False, True -> F` | `F` | OK |
| **Caso 3 (Conflito direto)** | `{[10,20]}` | `{[10,20]}` | `[10,20]` | `[10,20]` | `True, True -> B` | `B` | OK |
| **Contraexemplo 1A** | `{[10,20], [30,40]}` | `vazio` | `[10,20]` | **`vazio`** | **`False, False -> N`** | **`B`** (`[10,20] ⊆ K` e `[30,40] ∩ K = vazio`) | **FALHA (`B -> N`)** |
| **Contraexemplo 1B** | `{[10,20], [30,40]}` | `vazio` | `[50,60]` | **`vazio`** | **`False, False -> N`** | **`F`** (ambas as fontes excluem `[50,60]`) | **FALHA (`F -> N`)** |
| **Contraexemplo 1C** | `{[10,20], [30,40]}` | `{[10,20]}` | `[10,20]` | **`vazio`** | **`False, True -> F`** | **`B`** (adição de `[30,40]` apagou `E+` de `[10,20]`!) | **FALHA GRAVE (`B -> F`)** |

**Conclusão da prova:** Em Belnap–Dunn FDE, o estado de informação é monotônico no retículo de informação (`N <i T <i B` e `N <i F <i B`): acrescentar uma nova evidência ativa (`AFFIRM([30,40])`) sobre o Caso 3 (`B`) **jamais pode diminuir o conjunto de suporte positivo** fazendo `B` regredir para `F` (Contraexemplo 1C), nem sobre `AFFIRM([10,20])` (`T`) fazê-lo regredir para `N` (Contraexemplo 1A).

**Correção matemática exata (preserva agregação, evita verdade vacuosa e preserva monotonicidade FDE):**
- Se `Aff_Inter(S) != vazio` (afirmações mutuamente consistentes): usar a regra agregada (`E+ <=> A_set != vazio ∧ Aff_Inter(S) ⊆ K`; `E- <=> (A_set != vazio ∧ Aff_Inter(S) ∩ K == vazio) ∨ K ⊆ N_union(S)`).
- Se `Aff_Inter(S) == vazio` (afirmações mutuamente inconsistentes — `A_set` necessariamente não vazio): **não colapsar para vazio**; avaliar suporte sobre subconjuntos consistentes (ou, de forma simples e exata em v0.1 sobre 1D, pelo fecho das interseções não vazias de subconjuntos consistentes de `A_set`, ou minimamente: `E+ <=> ∃ C ⊆ A_set (C != vazio, Inter(C) != vazio, Inter(C) ⊆ K)` e `E- <=> (∃ C ⊆ A_set: C != vazio, Inter(C) != vazio, Inter(C) ∩ K == vazio) ∨ (K ⊆ N_union(S))`).
  - Verificação imediata nos 3 contraexemplos:
    - **1A:** `C1={[10,20]}` dá `E+`; `C2={[30,40]}` dá `E-` -> **`B`**!
    - **1B:** nenhum `C` está contido em `[50,60]` (`E+ = False`); `[10,20] ∩ [50,60] = vazio` (`E- = True`) -> **`F`**!
    - **1C:** `C1={[10,20]}` preserva `E+`, `N_union` e `[30,40]` dão `E-` -> **`B`**!
    - E para `A_set = {[10,20], [15,25], [30,40]}`, `K = [15,20]`: `C = {[10,20], [15,25]}` tem `Inter(C) = [15,20] ⊆ K` (`E+`) e `{[30,40]}` tem interseção vazia com `K` (`E-`) -> **`B`**! *(Pelo teorema de Helly na reta real, intervalos 1D têm interseção não vazia se e somente se intersectam dois a dois; logo todas as interseções maximais consistentes podem ser computadas em `O(n log n)` por varredura de extremos!)*

### 5.2 Demonstração de `ACH-02` (Dilema Referencial em `eligible_undercutter`)

Suponha `Evidence e1` (`SUPPORTS`, `Claim c1` `"temperatura = [10,20] K"`, `Source s1` `TIER_1`, válida em `[18:00, 20:00)`). Um agente tenta inserir `Evidence u1` (`stance = UNDERCUTS`, `target_evidence_id = e1.evidence_id`, `scope = [18:30, 19:00)`).
- **Caso A (`u1.claim_id` = `c1`, a Claim alvo):** Se `u1` for originada por `Source s2` (`TIER_2`, `ACTIVE`), `Claim[u1.claim_id]` é `c1` (`NONE`/`ACTIVE`). A checagem sobre `Claim[u1.claim_id]` é tautológica para qualquer alvo já aceito e não verifica nenhuma Claim própria do undercutter.
- **Caso B (`u1.claim_id` = `c_u`, uma Claim própria do undercutter `"sensor_s1_descalibrado"`):** Suponha que `c_u` foi inserida com `quarantine_state = NONE`, `lifecycle_status = ACTIVE`, `scope = [18:00, 20:00)`, **mas a única evidência sobre `c_u` é `CONTESTS` (logo `raw_fde_value(c_u) == F`, refutada!) ou não há evidência (`N`)**. Pela fórmula da L99 (`(e) Claim[u.claim_id].quarantine_state == NONE; (f) Claim[u.claim_id].lifecycle_status == ACTIVE; (g) covers(Claim[u.claim_id].scope, S)`), **`eligible_undercutter(u1, S, e1)` avalia para `TRUE`**, permitindo que uma alegação **refutada (`F`)** invalide `e1`!

### 5.3 Demonstração de `ACH-03` (Bypass de `semantic_write_permitted == false` em Replay de `S1-R5`)

1. Operação 1 conclui escrita com `(idempotency_key = "k1", payload_sha256 = H1, nonce = "n1", semantic_write_permitted = true)` -> grava `receipt_json` com `status = "OK"` em `idempotency_ledger`.
2. Posteriormente, `thoth.cognitive` reavalia o mesmo payload `H1` sob a mesma `idempotency_key = "k1"`, **rejeita a escrita** e emite `decision_attestation` válida com `(nonce = "n2", semantic_write_permitted = false, target_layer = "SEMANTIC")`.
3. O chamador envia essa attestation ao `MemoryWritePolicy`. Pela lista de checagens pré-transação em `CONTRACTS v0.6` L46 (que não valida `semantic_write_permitted == true` nem `target_layer`), a autenticação passa; dentro de `BEGIN IMMEDIATE`, o passo 2 (L49) encontra `idempotency_key = "k1"` com `payload_sha256 == H1`, grava `"n2"` em `used_attestation_nonces` e **devolve `status = "OK"` apesar de `semantic_write_permitted == false`**!

### 5.4 Demonstração de `ACH-08` (Não-Determinismo de `propkey-v1` sob Colisão de `qualifiers`)

Considere duas serializações JSON de entrada semanticamente ambíguas:
- Entrada 1: `qualifiers = {"Ambiente": "lab", "ambiente": "campo"}`
- Entrada 2: `qualifiers = {"ambiente": "campo", "Ambiente": "lab"}`

Ao aplicar `thoth-norm-v1` (`NFC + strip + casefold` nas chaves de `qualifiers`) sem checar colisão prévia:
- Entrada 1 sobrescreve `"ambiente"` com `"campo"` -> `K1 = {..., "qualifiers": {"ambiente": "campo"}}`.
- Entrada 2 sobrescreve `"ambiente"` com `"lab"` -> `K2 = {..., "qualifiers": {"ambiente": "lab"}}`.
Mesmo caso ocorre com `"caf\u00e9"` (NFC) e `"cafe\u0301"` (NFD). Sem rejeição obrigatória com `THOTH-ERR-SCHEMA-400`, a chave `propkey-v1` depende da ordem de inserção no JSON de entrada.

### 5.5 Reprodução Matemática Independente dos Parâmetros Neurais e `MFU_approx` (`M1-R5`)

Fórmulas arquiteturais verificadas independentemente (`W_lm = W_emb^T`, projeções lineares sem bias, SwiGLU com 3 projeções, Pre-Norm com `2*L + 1` vetores `RMSNorm`):
- `N_attn_layer = d * d + 2 * d * (H_kv * d_head) + d * d` (onde `d_head = d / H`)
- `N_ffn_layer = 3 * d * d_ff`
- `N_rmsnorm = (2 * L + 1) * d`
- `N_non_emb = L * (N_attn_layer + N_ffn_layer) + N_rmsnorm`
- `N_total = N_non_emb + V * d`
- `N_matmul_total = N_total - N_rmsnorm`

| Modelo | `d / L / H / H_kv / d_ff / V` | `N_non_emb` (Recalculado) | `V * d` (Recalculado) | `N_total` (Recalculado vs. Doc) | `N_rmsnorm` | `N_matmul_total` | Confere? |
|---|---|---:|---:|---:|---:|---:|---|
| **`A-Nano-Subword`** | `384 / 6 / 6 / 6 / 1024 / 8192` | 10.621.824 | 3.145.728 | **13.767.552** (= 13.767.552) | **4.992** | **13.762.560** | **EXATO** |
| **`A-Nano-Byte`** | `384 / 6 / 6 / 6 / 1024 / 260` | 10.621.824 | 99.840 | **10.721.664** (= 10.721.664) | **4.992** | **10.716.672** | **EXATO** |
| **`A-Small`** | `512 / 8 / 8 / 4 / 1408 / 16384` | 23.601.664 | 8.388.608 | **31.990.272** (= 31.990.272) | **8.704** | **31.981.568** | **EXATO** |

Diferença de embeddings `A-Nano-Subword - A-Nano-Byte = 3.145.728 - 99.840 = 3.045.888` (idêntica a `EXP-N8`, L54). Fator de atenção causal `2` (forward triangular inferior) + `4` (backward) = `6 * L * H * d_head * T^2 * B_eff` (exato na convenção causal útil; ver `REC-01` para `MATH` denso e recomputação).

---

## 6. Recomendações Corretivas Específicas (Cirúrgicas — Sem Ampliar v0.1)

Para encerrar os 2 bloqueadores e os 6 achados significativos sem expandir o escopo da v0.1:

1. **Fechar `ACH-01` (`B1-R5`):** Em `THOTH_COGNITIVE_DESIGN_v0.6.md` §4.2 (L158), definir a ponte FDE numérica sobre subconjuntos consistentes não vazios de `A_set`:
   - `E+ <=> ∃ C ⊆ A_set : C != vazio, Inter(C) != vazio, Inter(C) ⊆ K` *(reduz-se exatamente a `A_set != vazio ∧ Aff_Inter(S) ⊆ K` quando `Aff_Inter(S) != vazio`, e preserva suporte positivo quando `Aff_Inter(S) == vazio`!)*.
   - `E- <=> (∃ C ⊆ A_set : C != vazio, Inter(C) != vazio, Inter(C) ∩ K == vazio) ∨ (K ⊆ N_union(S))`.
   - Adicionar os Contraexemplos 1A (`B`), 1B (`F`) e 1C (`B`) a `EXP-C1b` e `EXP-C9`.
2. **Fechar `ACH-02` (`B2-R5`):** Explicitar sem ambiguidade o modelo de `Evidence(stance = UNDERCUTS)` em v0.1:
   - **Opção recomendada (mais simples e alinhada ao diagrama ER da L61):** para `stance == UNDERCUTS`, `claim_id` é obrigatoriamente `null`; a própria entidade `Evidence` carrega `quarantine_state in {NONE, UNVERIFIED_PROPOSAL}`, e `eligible_undercutter(u, S, target)` exige `u.quarantine_state == NONE`, `u.intrinsic_status == ASSERTED_ACTIVE`, `Source[u.source_id].status == ACTIVE`, `Source[u.source_id].reliability_tier != TIER_0_PROPOSAL_QUARANTINE`, `covers(u.scope, S)`, compatibilidade de domínio/qualifiers e alvo válido não-undercut. Na escrita (`APPEND_UNDERCUT` em `P-MEM-01`), exigir `u.quarantine_state == NONE`, `Source` elegível, `u.scope.valid_from < u.scope.valid_to` e sobreposição temporal não vazia com o escopo do alvo (removendo a frase "cobrindo a fatia" da regra de escrita).
   - *(Alternativa caso se deseje manter `supporting_claim_id` obrigatório: renomear para `supporting_claim_id`, atualizar o diagrama ER e exigir `raw_fde_value == T`, `quarantine_state == NONE`, `lifecycle_status == ACTIVE`, `open_conflict_ids == []` e regra anti-ciclo.)*
3. **Fechar `ACH-03` (`S1-R5`):** Incluir `semantic_write_permitted == true` e `target_layer == request.target_layer` na validação pré-transação de `CONTRACTS` §2.2 (L46), e adicionar a ressalva explícita `"(somente para operação nova; replays idempotentes retornam recibo antes da comparação do head)"` em `CONTRACTS` L70 (`P-MEM-01`), `SPEC` `INV-02` (L27) e `COGNITIVE` §6 (L195).
4. **Fechar `ACH-04` (`B4-R5`):**
   - Definir explicitamente `overall_provenance_status in {"PROVENANCE_UNIFORM", "PROVENANCE_SEGMENTED"}`;
   - Definir o tipo formal de `evidence_state` em `COGNITIVE` §2.2/§4.3 (mapa canônico `{evidence_id: effective_status}` usando exclusivamente o enum `{EFFECTIVE_ACTIVE, EFFECTIVE_UNDERCUT, RETRACTED, SOURCE_INVALIDATED, NOT_IN_SCOPE}`, ou manter separado do resumo escalar);
   - Corrigir a Fatia 1 do exemplo JSON §4.1 de `CONTRACTS` (esvaziar `active_*_ids` na fatia `UNASSIGNED`/`N`, ou ilustrar transição entre duas fatias `T` de fontes distintas);
   - Atualizar efetivamente a linha `EXP-C1c` em `EXPERIMENTS` L69 com o caso de troca de `Source`/`Claim` preservando decisão uniforme e acionando `PROVENANCE_SEGMENTED`.
5. **Fechar `ACH-05` e `ACH-10` (`S3-R5`):** Restaurar em `CONTRACTS` §2.3 o schema SQLite explícito de `used_owner_nonces` e a indicação `(RFC 8785 JCS, excluindo signature_hex)`; estender a regra de igualdade externo vs. assinado (`401`) para `operation`, `target_event_seq` e `allow_cross_branch_restore`; definir `THOTH-ERR-POLICY-403 / CROSS_BRANCH_RESTORE_FORBIDDEN` (e incluir cenário em `EXP-I1`); ajustar condição de rollback para `0 <= target_event_seq < head_event_seq`.
6. **Fechar `ACH-06`, `ACH-07` e `ACH-08`:**
   - Adicionar tabela normativa total `(raw_fde_value, quarantine_state, open_conflict_ids, slot_consistency_status) -> decision_status` em `COGNITIVE` §4.3 (declarando precedência de `open_conflict_ids != [] -> ABSTAINED_UNRESOLVED_CONFLICT`);
   - Em `B5-R5`, exigir ordem canônica determinística de enumeração de `H_admissible` e definir campos `evaluated_hypothesis_count` / `observed_consistent_count` (ou `null` em totais globais quando `enumeration_complete == false`);
   - Em `propkey-v1` e `EXP-C8a`, exigir rejeição com `THOTH-ERR-SCHEMA-400` (`QUALIFIER_KEY_COLLISION_AFTER_NORM`) quando duas chaves de `qualifiers` colidirem após `NFC + strip + casefold`.
7. **Limpar `ACH-09`, `ACH-11` e `ACH-12`:** Corrigir os 8 links `v0.5` em `SPEC` §4, atualizar `0.5.0-draft -> 0.6.0-draft`, `3 Abstenções -> 4 Abstenções`, `EXP-I3` (`0.6.1 -> 0.6.0`), contagem de auditorias em `01_RESEARCH/` no Roadmap, e os ajustes de redação em `B3-R5`/`S2-R5`/`EXP-N7`.

---

## 7. Matriz de Consistência Documental

| Eixo Transversal | `SPEC v0.7` | `COGNITIVE v0.6` | `CONTRACTS v0.6` | `NEURAL v0.6` | `EXPERIMENTS v0.6` | `DECISIONS v0.6` | `ROADMAP v0.6` | `REVIEW v0.6` / `CHANGELOG` | Status Global |
|---|---|---|---|---|---|---|---|---|---|
| **Fidelidade `D-001`–`D-006` (Carta v0.1)** | OK | OK | OK | OK | OK | OK | OK | OK | **CONSISTENTE** |
| **Gate `M3` (`D-008 + D-019 + D-020`)** | OK | N/A | N/A | OK | OK | OK | OK | OK | **CONSISTENTE** |
| **Pendência `D-007`–`D-022` & `D-019` exclusiva** | OK | OK | OK | OK | OK | OK (16/16) | OK | OK | **CONSISTENTE** |
| **Separação Neural / Adaptador / Cognitivo / Memória** | OK | OK | OK | OK | OK | OK | OK | OK | **CONSISTENTE** |
| **Dependências `M0`–`M6` (`M2-R5`)** | N/A | N/A | N/A | OK | OK | OK (`D-018`) | OK | OK | **CONSISTENTE** |
| **Contagem Neural & MFU (`M1-R5`)** | OK | N/A | N/A | OK (`ACH-11` título) | OK (`ACH-11` RAM) | OK | OK | OK | **CONSISTENTE** |
| **FDE Numérico (`B1-R5`)** | **`ACH-01`** | **`ACH-01`**, `ACH-06`, `ACH-12` | N/A | N/A | **`ACH-01`** | OK (resumo) | OK (resumo) | OK (resumo) | **COM BLOQUEADOR** |
| **Undercutters (`B2-R5`)** | **`ACH-02`** | **`ACH-02`** | **`ACH-02`** (`P-MEM-01`) | N/A | `EXP-C1b`/`C4b` | OK (resumo) | OK (resumo) | OK (resumo) | **COM BLOQUEADOR** |
| **`Fraction` canônico (`B3-R5`) & RFC 8785** | OK | OK (`ACH-08` qualifiers) | OK | N/A | OK (`ACH-11` `2/4`) | OK | OK | OK | **QUASE CONSISTENTE** |
| **Decisão vs. Proveniência (`B4-R5`)** | OK (`ACH-09` Mermaid) | `ACH-04` (enum) | `ACH-04` (JSON §4.1) | N/A | `ACH-04` (`EXP-C1c`) | OK | `ACH-09` (L16) | Diverge de `EXP-C1c` | **INCONSISTENTE** |
| **Identificabilidade (`B5-R5`)** | `ACH-09` (`3 Abst.`) | OK (`ACH-07`) | `ACH-07` | N/A | OK (`ACH-12`) | OK | OK | OK | **QUASE CONSISTENTE** |
| **Replay `S1-R5` & Ed25519 `S2/S3-R5`** | `ACH-03` (`INV-02` vs `INV-10`) | `ACH-03` (L195) | `ACH-03`, `ACH-05`, `ACH-10` | N/A | `ACH-05`, `ACH-11` | OK | OK | OK | **INCONSISTENTE** |
| **Versões / Links entre Irmãos** | `ACH-09` (`v0.5`, `0.5.0-draft`) | OK | OK (`0.6.0-draft`) | OK | `ACH-09` (`0.5.1`) | OK (`0.6.0-draft`) | `ACH-09` (`4 aud.`) | OK | **DERIVA MENOR** |

---

## 8. Avaliação de Prontidão para `M0`

1. **Governança e restrições preservadas (`FATO DA PASTA`):**
   - Todas as 16 propostas **`D-007` a `D-022`** permanecem estritamente **`PENDENTES`** em `THOTH_DECISION_REGISTER_v0.6.md` (16/16 mapeadas em `G1`–`G6` com caixas desmarcadas).
   - **`D-019` (licença própria do THOTH.ai)** permanece explicitamente reservada à escolha exclusiva do responsável.
   - O gate de dados **`D-008 + D-019 + D-020`** para `M3` é uniforme em 100% dos documentos (`0` divergências).
   - As regras de LGPD (Lei nº 13.709/2018 vs. Lei nº 9.610/1998), verificação de licença por item (`ODC-By`, `CC BY-NC-SA`, quarentena `CC BY-SA` da Wikipédia, SciELO por artigo) e bloqueio de conversas reais em `EPISODIC` até `P-EPI-01` permanecem íntegras.
   - Nenhum código, JSON Schema executável, banco SQLite, dataset ou treinamento foi criado ou executado; as 11 pastas oficiais `02_NEURAL_MODEL/`–`12_BACKUPS/` permanecem vazias.
2. **Prontidão técnica para deliberação de `M0`:**
   - **Ainda NÃO pronta para congelamento de contratos (`M1`) ou implementação (`M2-B`)** devido exclusivamente aos **2 bloqueadores formais (`ACH-01` e `ACH-02`)** e aos **6 achados significativos (`ACH-03` a `ACH-08`)** que afetam diretamente os schemas `0.6.0` e a semântica normativa.
   - Destaca-se positivamente que o projeto **já alcançou maturidade técnica estável** nos eixos neural/T4 (`M1-R5`, contagem paramétrica, RAM conservadora), serialização racional (`B3-R5`), identificabilidade finita (`B5-R5`), OR lógico (`B6-R5`), validade temporal Ed25519 (`S2-R5`), SQLite WAL/DAG e dependências `M0`–`M6` (`M2-R5`). Uma revisão cirúrgica focada estritamente nas 7 ações da Seção 6 — sem adicionar escopo novo — tem condições concretas de encerrar o ciclo documental pré-`M0`.

---

## 9. Limitações da Auditoria

1. **Natureza exclusivamente documental e lógico-matemática:** nenhum código do THOTH.ai foi implementado ou executado; nenhum JSON Schema executável, banco SQLite, suíte `Hypothesis`, vetor RFC 8785 em biblioteca alvo ou treino na NVIDIA T4 foi rodado. As verificações matemáticas realizadas em script auxiliar validaram exclusivamente a consistência das fórmulas especificadas (`B1-R5`, `M1-R5`, estrutura Markdown e parseabilidade JSON).
2. **Limites empíricos adiados para marcos futuros:** viabilidade real de throughput/VRAM/RAM no Colab T4, comportamento real do backend `PyTorch SDPA` (`EFFICIENT_ATTENTION` vs. `MATH`), estabilidade numérica FP16 em corpus real PT-BR e efetividade de `EXP-N8` somente poderão ser comprovados em `M2-A`, `M3` e `M4`.
3. **Sem aconselhamento jurídico formal:** a conferência de licenciamento e LGPD avaliou apenas consistência interna e aderência às salvaguardas documentadas; decisões jurídicas finais de `D-008`, `D-019` e `D-020` cabem exclusivamente ao responsável pelo projeto (e a assessoria jurídica, quando aplicável).
4. **Escopo de comparação de arquivos:** os nove arquivos da REV6 foram auditados diretamente a partir da versão sincronizada no Google Drive (`1cgm55XlIAcSs6KTcdMNPWvNws1CYNzy8`); os documentos fundadores e REV1–REV5 foram conferidos contra a cópia local e a árvore do Drive.

---

## 10. Parecer Técnico Conclusivo

**Resultado oficial:** **`NÃO APTO — BLOQUEADORES ABERTOS.`**

A REV6 resolveu integralmente **6 de 11** itens da Auditoria REV5 (`B3-R5`, `B5-R5`, `B6-R5`, `S2-R5`, `M1-R5`, `M2-R5`), manteve integridade documental e aderência irrestrita à governança fundadora (`D-001`–`D-006`, pendência de `D-007`–`D-022`, exclusividade de `D-019` e gate `D-008 + D-019 + D-020`), mas introduziu ou manteve **2 bloqueadores formais demonstráveis (`ACH-01` em `B1-R5` e `ACH-02` em `B2-R5`)** e **6 achados significativos (`ACH-03` a `ACH-08`)** que impedem o congelamento unívoco dos contratos em `M1` e a implementação livre de ambiguidades em `M2-B`.

Reitera-se que mesmo uma futura declaração de aptidão técnica **não equivale à aprovação humana de `M0`**, a qual exige deliberação expressa do responsável sobre todas as 16 decisões `D-007` a `D-022`.

**Missão de auditoria encerrada.** Aguarda-se autorização expressa do responsável antes de qualquer revisão corretiva documental ou início de implementação.
