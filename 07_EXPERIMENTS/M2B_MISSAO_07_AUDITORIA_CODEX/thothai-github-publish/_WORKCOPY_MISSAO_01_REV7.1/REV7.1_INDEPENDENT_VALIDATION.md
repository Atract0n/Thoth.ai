# REV7.1_INDEPENDENT_VALIDATION — Manifesto Documental de Validação Matemática Auxiliar (`REV7.1-N6`)

**Projeto:** THOTH.ai  
**Versão:** Revisão cirúrgica **REV7.1** *(documentação de reprodutibilidade para `ACH-01` e `REV7.1-N4`)*  
**Estado:** Registro metodológico puramente documental — **zero scripts executáveis incluídos no repositório; NÃO constitui validação funcional do software THOTH.ai**  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV7.1/REV7.1_INDEPENDENT_VALIDATION.md`

> **Declaração Epistêmica Obrigatória `(FATO DA PASTA)`:**
> 1. Este manifesto documenta **exclusivamente verificações matemáticas auxiliares em ambiente isolado de rascunho** sobre o modelo algébrico 1D da ponte `Evidence -> FDE` para `NUMERIC_INTERVAL` (`THOTH_COGNITIVE_DESIGN_v0.7.md` §4.2, `ACH-01` e `REV7.1-N4`).
> 2. **Nenhum arquivo `.py`, binário, JSON Schema executável, banco SQLite ou código-fonte do THOTH.ai foi adicionado ao workspace** `Thoth.ai/` nem sincronizado com o Google Drive.
> 3. **Nenhum teste funcional do software THOTH.ai** (`EXP-N1`–`N8`, `EXP-C1a`–`C9`, `EXP-I1`–`I5b`) foi executado nesta etapa. Os resultados abaixo corroboram empiricamente propriedades algébricas em instâncias finitas sobre grade racional — não substituem prova formal mecanizada (ex.: Lean/Coq) nem testes de implementação em `M2-B`.

---

## 1. Objetivo das Suítes de Verificação Matemática (`T1`–`T5`)

As cinco suítes (`T1`–`T5`) foram projetadas para tentar refutar empiricamente, por comparação exaustiva contra algoritmos de força bruta, os teoremas e algoritmos especificados em `THOTH_COGNITIVE_DESIGN_v0.7.md` §4.2:

| Suíte | Execução / Alvo | Propriedade Verificada | Referência em `COGNITIVE v0.7` |
|---|---|---|---|
| **T1** | Rodada 1 (`ACH-01`) | Equivalência exata entre: **(a)** definição por força bruta sobre todos os `2^n - 1` subconjuntos não vazios de `A_set`, **(b)** caracterização de 2 testemunhas via `S_L` e `S_R`, e **(c)** algoritmo de varredura `O(n log n)` para `(E+, E-_afirmativo)`. | §4.2 (Teorema da Redução 1D `1 <= len(W+) <= 2`) |
| **T2** | Rodada 1 (`ACH-01`) | Monotonicidade dos suportes brutos `E+` e `E-` sob adição de qualquer intervalo afirmativo elegível extra (distinta da não-monotonicidade de revisões/undercuts/retratações). | §4.2 (Invariante de monotonicidade de suportes brutos) |
| **T3** | Rodada 1 (`ACH-01`) | Casos determinísticos críticos e contraexemplos de auditoria (`REV5-Pos`, `REV5-Neg`, conflito direto, `Audit-1A`, `Audit-1B`, `Audit-1C`, subconjunto de 3 intervalos com conflito, conjuntos vazios sem verdade vacuosa, interseção pontual `[15, 15]` e toque aberto disjunto `[10, 15)` vs. `(15, 20]`). | §4.2 e `EXP-C1b` / `EXP-C9` |
| **T4** | Rodada 2 (`REV7.1-N4`) | Equivalência exata da **decomposição celular 1D sem `epsilon`** + *min-heaps* de remoção *lazy* (`H_L`, `H_R`) em `O(n log n)` contra força bruta na **seleção canônica lexicográfica mínima global** de `W+` (`len == 1` antes de `len == 2`, desempate por `(id_a, id_b)` ascendente), mais **invariância à permutação** da ordem de entrada de `A_set`. | §4.2 (Algoritmo Canônico sem `epsilon` para `W+`) |
| **T5** | Rodada 2 (`REV7.1-N4`) | Equivalência exata da **cobertura gulosa mínima sem `epsilon`** em `O(m log m)` (chaves ordenadas `lo_key`/`hi_key` + desempate por `claim_id`) contra subtração exata de intervalos (decisão booleana `K ⊆ N_union`) e busca exaustiva de **cardinalidade mínima** (`min len(W-)`), mais **invariância à permutação** da ordem de entrada de `N_set`. | §4.2 (Algoritmo Canônico sem `epsilon` para `K ⊆ N_union`) |

---

## 2. Universo de Entrada, Aritmética Exata e Gerador de Instâncias

### 2.1 Representação Algébrica dos Intervalos
- Todos os extremos finitos foram representados em aritmética racional exata (`fractions.Fraction` da biblioteca padrão do Python — zero aritmética de ponto flutuante `float` e zero constante `epsilon`).
- Extremos infinitos foram representados por `None` (no extremo esquerdo significa `-inf` com `lo_closed = False`; no extremo direito significa `+inf` com `hi_closed = False`).
- Um intervalo `(lo, lo_c, hi, hi_c)` é vazio se e somente se `lo` e `hi` são finitos e (`lo > hi` ou (`lo == hi` e `not (lo_c and hi_c)`)). Assim, pontos fechados degenerados `[c, c]` (`lo == hi`, `lo_c = True`, `hi_c = True`) são gerados naturalmente e testados explicitamente.

### 2.2 Parâmetros Exatos por Rodada

| Parâmetro | Rodada 1 (`T1`, `T2`, `T3`) | Rodada 2 (`T4`, `T5`) |
|---|---|---|
| **Runtime / Aritmética** | Python 3 padrão (`fractions.Fraction`, `itertools`, `random`) | Python 3 padrão (`fractions.Fraction`, `itertools`, `heapq`, `random`) |
| **PRNG e Seed Exata** | `random.Random(20261207)` | `random.Random(202612071)` |
| **Universo de Extremos Esquerdos (`a`)** | `[None, 0, 1/3, 1, 2, 3, 4]` | `[None, -1, 0, 1/3, 1, 2, 3, 4]` |
| **Universo de Extremos Direitos (`b`)** | `[0, 1/3, 1, 2, 3, 4, None]` | `[-1, 0, 1/3, 1, 2, 3, 4, None]` |
| **Flags de Borda (`ac`, `bc`)** | Escolha uniforme independente em `[True, False]` (forçada a `False` quando extremo é `None`) | Escolha uniforme independente em `[True, False]` (forçada a `False` quando extremo é `None`) |
| **Método de Geração** | Amostragem uniforme por rejeição até `not iv.is_empty()` | Amostragem uniforme por rejeição até `not iv.is_empty()`, atribuindo IDs canônicos `c-00..c-(n-1)` / `n-00..n-(m-1)` |
| **Tamanhos de Conjunto Testados** | `T1`: `n = rng.randint(0, 7)` (5.000 ensaios); `T2`: `n = rng.randint(0, 6)` + 1 intervalo extra (2.000 ensaios); `T3`: 10 casos fixos | `T4`: `n = rng.randint(0, 7)` (5.000 ensaios + permutação aleatória por ensaio); `T5`: `m = rng.randint(0, 6)` (3.000 ensaios + permutação aleatória por ensaio) |

---

## 3. Método de Comparação com Força Bruta (Oráculos de Referência)

Para evitar circularidade, os algoritmos `O(n log n)` e `O(m log m)` foram confrontados contra oráculos independentes diretos da definição matemática:

1. **Oráculo de `T1` (`brute_force_subsets`):** enumera explicitamente todas as combinações `r = 1 .. n` de `A_set` (`sum_{r=1}^n C(n, r) = 2^n - 1`, até 127 subconjuntos por ensaio), calcula a interseção exata de cada subconjunto e verifica diretamente `inter ⊆ K` (`E+`) e `inter ∩ K == vazio` (`E-_afirmativo`). Comparado com a saída de `two_witness_sl_sr` (pares em `S_L x S_R`) e `sweepline_nlogn`.
2. **Oráculo de `T2` (monotonicidade):** para cada `(A_set, K)` e qualquer intervalo adicional `extra`, verifica `assert (not ep1 or ep2) and (not em1 or em2)`.
3. **Oráculo de `T4` (`brute_canonical_pos_witness`):**
   - Passo 1: coleta todos os `iv in A_set` com `iv ⊆ K`; se não vazio, retorna `[min(claim_id)]`.
   - Passo 2: enumera todos os `C(n, 2)` pares `(a, b)` de `A_set`; retém aqueles com `a ∩ b != vazio` e `a ∩ b ⊆ K`; retorna `list(min(tuple(sorted((a.cid, b.cid)))))`.
   - Confrontado contra `canonical_pos_witness_nlogn` (decomposição celular 1D `(-inf, c_0), {c_0}, (c_0, c_1), ..., {c_{k-1}}, (c_{k-1}, +inf)` com *min-heaps* de remoção *lazy* `H_L`, `H_R` após descarte `O(n)` de testemunhos unitários garantindo `S_L ∩ S_R == vazio`). Adicionalmente, embaralha `A_set` com `rng.shuffle` e exige igualdade exata da lista de IDs retornada.
4. **Oráculo de `T5` (`brute_neg_cover_check`):**
   - Decisão exata: inicia lista de intervalos remanescentes `rem = [K]` e subtrai exatamente cada `n_iv in N_set` (gerando 0, 1 ou 2 fragmentos complementares exatos sem `epsilon`); coberto sse `len(rem) == 0`.
   - Cardinalidade mínima exata: quando coberto, testa `r = 1 .. m` sobre todas as combinações `itertools.combinations(N_set, r)` e retorna o menor `r` cuja subtração zera `K`.
   - Confrontado contra `greedy_neg_cover_mlogm` (recorte `n_iv ∩ K`, ordenação por `(lo_key, claim_id)`, escolha gulosa do maior `hi_key` com desempate pelo menor `claim_id`, avanço exato sem `epsilon` para `(1, best.hi, 1 if best.hi_c else 0)`). Exige igualdade booleana, igualdade exata de cardinalidade `len(w_g) == min_r`, e invariância exata da lista ordenada de IDs após `rng.shuffle(N_set)`.

---

## 4. Contraexemplos e Casos Determinísticos (`T3` — 10 Casos)

Todos os 10 casos críticos da auditoria independente da REV6 e das fronteiras topológicas 1D foram verificados contra `brute_force_subsets`, `two_witness_sl_sr`, `sweepline_nlogn` e subtração exata de `N_set`:

| # | Rótulo do Caso | `A_set` | `N_set` | Consulta `K` | `E+` | `E-` | FDE Esperado e Observado | Propriedade Validada |
|---:|---|---|---|---|---|---|---|----|
| 1 | `REV5-Pos` | `[10, 20], [15, 25]` | `[]` | `[15, 20]` | `True` | `False` | `T` | Interseção consistente de 2 intervalos implica `K`. |
| 2 | `REV5-Neg` | `[]` | `[10, 15), [15, 20]` | `[10, 20]` | `False` | `True` | `F` | Cobertura exata de `K` por partição semi-aberta/fechada sem lacuna no ponto `15`. |
| 3 | `Direct conflict` | `[10, 20]` | `[10, 20]` | `[10, 20]` | `True` | `True` | `B` | Contradição paraconsistente direta `A` vs. `N`. |
| 4 | `Audit-1A` | `[10, 20], [30, 40]` | `[]` | `[10, 20]` | `True` | `True` | `B` | Corrige falha `B -> N` da REV6: `[10, 20]` dá `E+`, `[30, 40]` disjunto dá `E-`. |
| 5 | `Audit-1B` | `[10, 20], [30, 40]` | `[]` | `[50, 60]` | `False` | `True` | `F` | Corrige falha `F -> N` da REV6: ambos os afirmativos excluem `[50, 60]`. |
| 6 | `Audit-1C` | `[10, 20], [30, 40]` | `[10, 20]` | `[10, 20]` | `True` | `True` | `B` | Corrige falha `B -> F` da REV6: preserva suporte positivo `[10, 20]` junto da refutação. |
| 7 | `3-interval subset + conflict` | `[10, 20], [15, 25], [30, 40]` | `[]` | `[15, 20]` | `True` | `True` | `B` | Presença de intervalo conflitante `[30, 40]` não apaga o par testemunho `[10, 20] ∩ [15, 25] ⊆ K`. |
| 8 | `Empty A_set & N_set` | `[]` | `[]` | `[0, +inf)` | `False` | `False` | `N` | Ausência de verdade vacuosa quando não há claims elegíveis. |
| 9 | `Point intersection` | `[10, 15], [15, 20]` | `[]` | `[15, 15]` | `True` | `False` | `T` | Célula pontual `{15}` detecta interseção degenerada fechada `[15, 15]` sem `epsilon`. |
| 10 | `Open touch (disjoint)` | `[10, 15), (15, 20]` | `[]` | `[15, 15]` | `False` | `True` | `F` | Ordem de eventos `(-1) open-end` antes de `{15}` e `(+2) open-start` após `{15}` evita falso positivo em toque aberto. |

---

## 5. Resultados Efetivos Observados

| Suíte | Seed | Total de Ensaios / Casos | Checagens Executadas | Divergências | Resultado Efetivo |
|---|---|---:|---|---:|---|
| **T1** (Equivalência `2^n - 1` vs. 2 testemunhas vs. `O(n log n)`) | `20261207` | 5.000 | `bf == tw == sw` em 100% dos ensaios | 0 | **PASS (5.000 / 5.000)** |
| **T2** (Monotonicidade de `E+` e `E-` brutos) | `20261207` | 2.000 | `(not ep1 or ep2) and (not em1 or em2)` em 100% | 0 | **PASS (2.000 / 2.000)** |
| **T3** (Contraexemplos de auditoria + bordas topológicas) | Determinístico | 10 | `bf == tw == sw` + `N_set` exato + FDE esperado | 0 | **PASS (10 / 10)** |
| **T4** (Células 1D sem `epsilon` + *lazy heaps* `H_L`/`H_R` para `W+` lex-min + permutação) | `202612071` | 5.000 (+ 5.000 permutações) | `bf == fast` e `fast(shuffled) == fast` em 100% | 0 | **PASS (5.000 / 5.000)** |
| **T5** (Cobertura gulosa mínima sem `epsilon` para `K ⊆ N_union` + permutação) | `202612071` | 3.000 (+ 3.000 permutações) | `ok_bf == ok_g`, `len(w_g) == min_r`, `w_g(shuffled) == w_g` em 100% | 0 | **PASS (3.000 / 3.000)** |
| **Total Consolidado** | `20261207` / `202612071` | **15.010 ensaios + 8.000 checagens de permutação** | Comparação direta contra oráculos exatos | **0** | **100% de concordância nas 5 suítes** |

---

## 6. Instruções de Reprodução Independente (Sem Scripts no Repositório)

Qualquer auditor independente pode reproduzir integralmente `T1`–`T5` em um ambiente Python 3 externo (fora da pasta `Thoth.ai/`) implementando em menos de 300 linhas com a biblioteca padrão (`fractions.Fraction`, `itertools`, `heapq`, `random`):

1. **Intervalo exato:** `Interval(lo, lo_c, hi, hi_c)` usando `Fraction` ou `None`, com `is_empty()`, `intersect()`, `subset_of()`, `lo_ge()` e `hi_le()`.
2. **Suítes `T1`–`T3`:** inicializar `rng = random.Random(20261207)`, amostrar intervalos não vazios sobre `a in [None, 0, 1/3, 1, 2, 3, 4]` e `b in [0, 1/3, 1, 2, 3, 4, None]` com flags booleanas uniformes, executar 5.000 ensaios (`n in 0..7`), 2.000 ensaios de monotonicidade (`n in 0..6`) e os 10 casos da tabela da Seção 4.
3. **Suítes `T4`–`T5`:** inicializar `rng = random.Random(202612071)`, amostrar sobre `coords = [None, -1, 0, 1/3, 1, 2, 3, 4, None]`, implementar o algoritmo celular 1D com eventos `(-1: open-end, 0: closed-start, +1: closed-end, +2: open-start)` e *lazy min-heaps* `H_L`/`H_R` após passo `O(n)` de testemunho unitário, e o algoritmo guloso com chaves `lo_key`/`hi_key` e avanço exato `(1, best.hi, 1 if best.hi_c else 0)`, executando 5.000 ensaios (`n in 0..7`) para `T4` e 3.000 ensaios (`m in 0..6`) para `T5` com checagem de permutação `rng.shuffle` em cada ensaio.

---

## 7. Limitações Explícitas `(PENDENTE DE VALIDAÇÃO)`

1. **Não é validação funcional de software:** os ensaios acima validam apenas propriedades matemáticas abstratas do núcleo de intervalos 1D. Não testam SQLite WAL, RFC 8785 JCS, HMAC-SHA256, Ed25519, `P-MEM-01`, `thoth.adapter`, `THOTH NEURAL` ou o particionador temporal completo — todos esses permanecem planejados para `M1`–`M5` (`THOTH_EXPERIMENT_PLAN_v0.7.md`).
2. **Cobertura finita e baixa cardinalidade no oráculo de força bruta:** porque a força bruta tem custo `O(2^n)` e `O(2^m)`, os ensaios com oráculo cobrem `n <= 7` e `m <= 6` sobre grade racional discreta. A validade para `n, m` arbitrários em `Q` decorre da **demonstração analítica** em `THOTH_COGNITIVE_DESIGN_v0.7.md` §4.2, não apenas dos ensaios empíricos.
3. **Ausência de benchmark de desempenho real:** a complexidade `O(n log n + m log m)` está demonstrada analiticamente, mas tempos reais em CPU para `n, m = 10^4`–`10^5` só poderão ser medidos após implementação do núcleo `M2-B` em `EXP-C9`.
4. **Ausência de prova mecanizada:** nenhuma prova formal em assistente de provas (Lean, Coq ou Isabelle) foi produzida na Missão 01.
5. **Escopo restrito a 1D (`NUMERIC_INTERVAL`):** a equivalência `1 <= len(W+) <= 2` depende do teorema de Helly em dimensão 1 (intervalos reais/racionais); generalizações multidimensionais estão explicitamente fora do escopo da v0.1.
