# THOTH.ai — Errata e Esclarecimentos Documentais Complementares (`M2-B` `0.7.0.dev8` / Missão 05.1)

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`, `D-020`)  
**Pacote de referência:** `07_EXPERIMENTS/M2B_EVIDENCE_PACK_v0.7.0.dev8/`  
**Versão técnica candidata:** `0.7.0.dev8` (Git HEAD `4e92c2104d29446cf9719bac4235321636414e28`)  
**Versão contratual imutável:** `0.7.0-draft`  
**Escopo desta errata:** Esclarecimentos estritos `E-01` a `E-04` sem alterar nenhum dos `21` artefatos originais do pacote `DEV8` nem seus hashes SHA-256 originais (inclusive `M2B_DEV8_SHA256_MANIFEST.md` com SHA-256 `7D5106B88D0A47CC3B29171A63D089CCC5D3CD4356AC2D997CE09DB6060C630D`).

---

## `E-01` — Contagem Programática Exata dos Artefatos do Pacote `DEV8`

Verificação programática direta sobre `07_EXPERIMENTS/M2B_EVIDENCE_PACK_v0.7.0.dev8/` e `M2B_DEV8_SHA256_MANIFEST.md`:

1. **Artefatos originais do pacote `DEV8` (antes desta errata): `21` arquivos reais em disco:**
   - **`20` arquivos listados na Seção 1** da tabela de `M2B_DEV8_SHA256_MANIFEST.md` (linhas 11–30: `1` ZIP, `1` wheel, `6` relatórios Markdown + `1` licença Markdown, `3` JSONs, `3` lockfiles `.lock`, `5` logs em `regression_logs/` — `3` de Windows/Linux/Ubuntu + `1` reprodução antes + `1` wheel fora do checkout).
   - **`+ 1` arquivo correspondente ao próprio manifesto** `M2B_DEV8_SHA256_MANIFEST.md` (não auto-referenciado na tabela da Seção 1 porque seu próprio hash SHA-256 é calculado após sua gravação).
   - Total da entrega original listada no item 9 da resposta local anterior: **`21` linhas na tabela** (`20` artefatos listados em §1 do manifesto `+` `1` manifesto `M2B_DEV8_SHA256_MANIFEST.md` = **`21` arquivos**).
2. **Explicação sobre a menção a `22` entradas:**
   - Ao somar manualmente `21 + 1` (tratando a lista de 21 artefatos da tabela como se não incluísse o manifesto, ou incluindo o cabeçalho/separador da tabela Markdown ao filtrar linhas com `|` no manifesto), aparentava haver 22 entradas. Programaticamente, a tabela de entrega tinha exatamente `21` arquivos (`20` listados em §1 + `1` manifesto).
3. **Contagem efetiva após a inclusão desta Errata complementar autorizada:**
   - **`20`** arquivos listados na Seção 1 de `M2B_DEV8_SHA256_MANIFEST.md`
   - **`+ 1`** `M2B_DEV8_SHA256_MANIFEST.md` (`7D5106B88D0A47CC3B29171A63D089CCC5D3CD4356AC2D997CE09DB6060C630D`)
   - **`+ 1`** esta errata complementar separada `M2B_DEV8_ERRATA_AND_CLARIFICATIONS.md` (com hash SHA-256 próprio registrado separadamente)
   - **`= 22` arquivos totais sincronizados** em `M2B_EVIDENCE_PACK_v0.7.0.dev8/` no Google Drive oficial, sem exclusão ou modificação de qualquer evidência anterior.

---

## `E-02` — Identidade Normativa Correta do Protocolo `EXP-C7c`

Nos documentos normativos originais do projeto (`THOTH_EXPERIMENT_PLAN_v0.7.md` linha 58, `THOTH_M2B_EXPERIMENT_MATRIX_v0.1.1.md` linhas 85–87 e `03_COGNITIVE_ARCHITECTURE/tests/test_b5_exp_c1_to_c8_protocols.py` linhas 1010–1045):

- **`EXP-C7c` (Adiado v0.2 por `D-015`):** corresponde especificamente a **ciclos com negação / ciclos não monotônicos (`OUT-premises`)** (`THOTH_EXPERIMENT_PLAN_v0.7.md` linha 58: *"C7a: ciclos positivos puros (A => B => A); C7b: revogação da folha base; C7c (Adiado v0.2): ciclos com negação"*). Esse adiamento normativo permanece integralmente mantido em v0.1 (`POSITIVE_ACYCLIC_SLOT_DAG_V01`).
- **`EXP-C8b` (Executado e Aprovado):** é o protocolo correspondente a **backup real SQLite WAL (`sqlite3.Connection.backup()` + `wal_checkpoint(TRUNCATE)`) e restauração com paridade bit a bit JCS SHA-256**, coberto por `test_exp_c8a_and_c8b_tx_snapshot_concurrency_rollback_and_wal_backup`.
- **Correção documental:** Na linha 32 de `M2B_DEV8_APPROVAL_AND_PENDINGS_MATRIX.md` e no item 12.1 da resposta resumida anterior, `EXP-C7c` foi erroneamente rotulado como *"crash recovery sob WAL"* em vez de **ciclos negativos não monotônicos adiados pela `D-015`**. Esta errata corrige o rótulo documental sem alterar o arquivo original `M2B_DEV8_APPROVAL_AND_PENDINGS_MATRIX.md` nem seu hash SHA-256 (`E0F076048B86D0ACDCDA645871235EBD07ADD5F848CB7BFE44AA5E11B13EF8D7`), preservando integralmente o adiamento normativo da `D-015` e o código/testes de `EXP-C7` e `EXP-C8b`.

---

## `E-03` — Distinção das Regressões Multiplataforma e dos Dois Skips no Wheel

Os resultados reais permanecem estritamente separados por ambiente e escopo (sem somatórios enganosos):

1. **Windows x86_64 CPU sem PyTorch (`Python 3.15.1`, real `rfc8785==0.1.4`, `hypothesis==6.170.34`):** **`156` coletados, `156 passed`, `0` falhos, `0` ignorados, `0` xfail, `0` warnings** (`104` M1.2 + `43` M2-B + `9` DEV8).
2. **Linux Alpine x86_64 CPU sem PyTorch (`Python 3.12.13`, real `rfc8785==0.1.4`, `hypothesis==6.170.34`):** **`156` coletados, `156 passed`, `0` falhos, `0` ignorados, `0` xfail, `0` warnings** (`104` M1.2 + `43` M2-B + `9` DEV8).
3. **Linux Ubuntu 24.04.5 LTS CPU acumulado (`Python 3.12.3`, `[neural]` `torch 2.15.0+cpu`, real `rfc8785==0.1.4`, `hypothesis==6.170.34`):** **`204` coletados, `204 passed`, `0` falhos, `0` ignorados, `0` xfail, `0` warnings** (`104` M1.2 + `48` M2-A + `43` M2-B + `9` DEV8).
4. **Linux Alpine Wheel canônico instalado fora do checkout deletado (`site-packages`, zero PyTorch):** **`156` coletados, `154 passed`, `0` falhos, `2 skipped`, `0` xfail, `52 warnings`**.
   - **Identificação individual dos exatamente 2 skips esperados:**
     1. `test_m1_r02_lockfiles_are_strict_utf8_without_bom` (`mem_tests/test_m1_1_regressions.py`) — verifica os arquivos `.lock` na raiz do checkout; pula com `SKIPPED` quando o checkout (`/tmp/thoth_dev8_src`) é deliberadamente deletado.
     2. `test_dev8_c04_honest_rss_measurement_never_fake_zero` (`cog_tests/test_dev8_corrective_regressions.py`) — verifica o script CLI dev `03_COGNITIVE_ARCHITECTURE/scripts/profile_m2b_cpu.py`; pula com `SKIPPED ("scripts directory outside installed wheel site-packages.")` porque scripts CLI de profiling não integram o runtime empacotado no wheel.
   - Os **52 warnings** no ambiente 4 são exclusivamente `PytestUnknownMarkWarning` por ausência de `pyproject.toml` no diretório isolado `/tmp/thoth_dev8_outside_cwd`.

---

## `E-04` — Separação Rigorosa dos Ensaios de Oráculos e Propriedades (Sem Soma de Repetições)

Para evitar qualquer impressão de que execuções repetidas com mesma semente ou entre scripts/suítes constituam casos distintos disjuntos, distinguem-se explicitamente os conjuntos executados (todos com **0 divergências** e **0 falhas**):

1. **`8.700` ensaios dos 4 oráculos algorítmicos anteriores** (`oracle_results_m2b_dev8.json` / `profile_m2b_cpu.py` — sementes `20260707`, `20260708`, `20260909`, `20261010`): `5.000` (`oracle_brute_subsets_1d`) + `3.000` (`oracle_brute_neg_cover_1d`) + `500` (`oracle_brute_fixed_point_dag`, agora com comparação completa do DAG em `DEV8`) + `200` (`oracle_brute_temporal_ref`). *(Nota: a suíte `pytest` em `test_b5_exp_c9_property_and_oracles.py` reexecuta essas mesmas `8.700` instâncias com as mesmas sementes para verificação em regressão — não devem ser somadas em dobro como `17.400` casos únicos).*
2. **`2.500` ensaios com a nova referência 100% independente** (`oracle_results_m2b_dev8.json` / `tests/oracles/independent_interval_ref.py` — `0` imports de `thoth_*` — sementes `20261301`, `20261302`): `1.500` ensaios aleatórios permutados para `W+` / `W-_aff` + `1.000` ensaios aleatórios permutados para `W-_cov`.
3. **`500` ensaios adicionais permutados** (`test_dev8_b04_wplus_full_path_heaps_and_c03_independent_interval_oracle` em `test_dev8_corrective_regressions.py` — semente `20260808`, grade ternária com extremos abertos/fechados, pontos degenerados e `+/-inf` contra `independent_interval_ref`).
4. **`250` exemplos baseados em propriedades via `Hypothesis`** (`test_exp_c9_hypothesis_1d_witness_cover_and_permutation_invariance` em `test_b5_exp_c9_property_and_oracles.py`, `@settings(max_examples=250)`), executados e aprovados sem skips em Windows e nos dois ambientes Linux (`[dev-cognitive]`).

*(Adicionalmente, `test_b1_t1_t2_t4_t5_exhaustive_brute_force_oracles_and_permutations` na suíte `pytest` executa seu conjunto próprio de `10.000` ensaios — `5.000 + 2.000 + 3.000`, semente `20260701` — contra os oráculos algorítmicos de Fase B1).*
