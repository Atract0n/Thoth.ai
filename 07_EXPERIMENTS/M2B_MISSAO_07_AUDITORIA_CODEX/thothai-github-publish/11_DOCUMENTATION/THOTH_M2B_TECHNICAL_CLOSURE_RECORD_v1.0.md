# THOTH_M2B_TECHNICAL_CLOSURE_RECORD_v1.0 — Registro Formal de Encerramento Técnico do Marco M2-B

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`)  
**Marco encerrado:** **M2-B** — Motor Cognitivo Próprio (`thoth_cognitive`, lógica paraconsistente Belnap–Dunn FDE, DAG de slots, aritmética racional exata, intervalos 1D sem `epsilon`, `UNDERCUTS`, identificabilidade finita e snapshot transacional SQLite em CPU pura)  
**Baseline técnico aceito:** **`0.7.0.dev9`**  
**Versão contratual vigente:** **`0.7.0-draft`** *(preservada integralmente, sem congelamento automático)*  
**Status do marco:** **ENCERRADO E APROVADO TECNICAMENTE** *(por deliberação expressa do responsável humano na Missão 06, com base no Parecer Final de Aceite Independente do ChatGPT)*  
**Data do registro:** 09/12/2026  
**Localização oficial:** `11_DOCUMENTATION/THOTH_M2B_TECHNICAL_CLOSURE_RECORD_v1.0.md`

---

## 1. Deliberação Formal do Responsável e Decisão de Encerramento

Em conformidade com a **Ordem da Missão 06** emitida pelo responsável humano do projeto THOTH.ai e apoiada no parecer independente do ChatGPT (`THOTH_M2B_FINAL_INDEPENDENT_ACCEPTANCE_DEV9.md` + `THOTH_M2B_DEV9_CHATGPT_FOCUSED_PYTEST.log`):

> *"O ChatGPT concluiu a auditoria final independente de M2-B e emitiu parecer favorável ao aceite técnico definitivo. Aprovo expressamente o encerramento formal de M2-B e autorizo exclusivamente a preparação documental e científica de M3."*

### 1.1 Determinações Vinculantes do Encerramento

1. **Baseline técnico congelado de M2-B:** `0.7.0.dev9` é o baseline técnico aceito do motor cognitivo próprio (`thoth_cognitive`), preservando integralmente `M1.2` (`0.7.0.dev3`), `M2-A` (`0.7.0.dev6`) e os pacotes históricos `0.7.0.dev7` e `0.7.0.dev8`.
2. **Proibição de `DEV10`:** não está autorizada a criação de `0.7.0.dev10` nem a reabertura de `M2-A` ou `M2-B` sem evidência concreta de defeito.
3. **Preservação contratual:** `0.7.0-draft` permanece preservada sem congelamento automático nesta etapa.
4. **Arquivamento dos documentos originais do ChatGPT:** `THOTH_M2B_FINAL_INDEPENDENT_ACCEPTANCE_DEV9.md` (destino `11_DOCUMENTATION/`) e `THOTH_M2B_DEV9_CHATGPT_FOCUSED_PYTEST.log` (destino `07_EXPERIMENTS/M2B_DEV9_INDEPENDENT_REPRODUCTION/`) **não** foram recriados nem sintetizados pelo agente; encontram-se com slots reservados para arquivamento íntegro e conferência SHA-256 assim que depositados pelo responsável.
5. **Escopo da transição:** o encerramento de M2-B libera exclusivamente a **preparação documental e científica de M3** (zero download de corpus real, zero treinamento, zero consumo de créditos Colab Pro, zero início de `M4`–`M6`).

---

## 2. Linha de Evolução Auditada de M2-B (`0.7.0.dev7` → `0.7.0.dev8` → `0.7.0.dev9`)

| Versão Técnica | Workspace Git Isolado | Git HEAD | Escopo e Achados Fechados | Estado Final |
|---|---|---|---|---|
| `0.7.0.dev7` | `_M2B_WORKSPACE/` | `d705d9da7f681010c4e6695143c88433aa349255` | Implementação inicial completa de `M2-B` (fases B0–B6, 17 módulos em `thoth_cognitive`, 25 protocolos `EXP-C` / `INF-T`, 4 oráculos). Auditoria independente identificou 4 bloqueadores (`DEV7-B01`..`DEV7-B04`) e 6 requisitos complementares (`C-01`..`C-06`). | Histórico preservado (`17/17` Drive) |
| `0.7.0.dev8` | `_M2B_DEV8_WORKSPACE/` | `4e92c2104d29446cf9719bac4235321636414e28` | Fechamento integral de `DEV7-B01` (vinculação estrita de `APPEND_CONFLICT`, `AUTH-01`..`AUTH-10`), `DEV7-B02` (validador estrutural `STR-01`..`STR-10` + `1.728` combinações), `DEV7-B03` (imutabilidade profunda + transação ativa `SNAP-01`..`SNAP-12`), `DEV7-B04` (profiling completo de heaps/células `WPLUS-FAST`/`PAIR`/`NONE`/`BOUNDARY`), `C-01`..`C-06` (`288` combinações de multiplicidade, `independent_interval_ref.py`). Auditoria apontou único residual `DEV8-B03-R`. | Histórico preservado (`22/22` Drive) |
| **`0.7.0.dev9`** | **`_M2B_DEV9_WORKSPACE/`** | **`d80297d5324d9a7beafe91eb56537e539d60a75c`** | Correção residual focalizada **`DEV8-B03-R`** em `entities.py` (`_derive_canonical_indices` + validação fail-closed exata de completude, unicidade, ordenação canônica e identidade de objeto `is` nos 5 índices secundários de `CognitiveGraphSnapshot`, bloqueando manipulação por construção direta e `dataclasses.replace` com `THOTH-ERR-INTEGRITY-500:CORRUPT_SNAPSHOT_INDEX`). Cobertura `IDX-01`..`IDX-15` + controle E2E de ocultação de evidências. | **ACEITO E ENCERRADO (`15/15` Drive + `14/14` complementares)** |

---

## 3. Resultados Consolidados de Verificação (`0.7.0.dev9` e Missão 05.3)

### 3.1 Suítes Automatizadas Multiplataforma (CPU Pura — Zero GPU)

| Ambiente / Bateria | Runtime | Resultado Verificado | Evidência |
|---|---|---|---|
| **Windows x86_64 sem PyTorch** | Python `3.15.1`, `rfc8785 0.1.4`, `hypothesis 6.170.34` | **`172 passed`** (`0` failed, `0` skipped) | `M2B_DEV9_NO_TORCH_WINDOWS_PY315.log` |
| **Linux Alpine sem PyTorch** | Python `3.12`, `rfc8785 0.1.4`, `hypothesis 6.170.35` | **`172 passed`** (`0` failed, `0` skipped) | `M2B_DEV9_LINUX_NO_TORCH.log` |
| **Linux Wheel fora do checkout deletado** | Python `3.12` sem PyTorch (`site-packages` puro) | **`170 passed, 2 skipped, 53 warnings`** *(skips reais: `test_m1_r02_lockfiles_are_strict_utf8_without_bom` e `test_dev8_c04_honest_rss_measurement_never_fake_zero`, esclarecidos em `E-01`)* | `M2B_DEV9_LINUX_WHEEL_OUTSIDE_CHECKOUT_NO_TORCH.log` |
| **Linux Ubuntu 24.04.5 acumulado `[neural]` CPU** | Python `3.12.3`, `torch 2.15.0+cpu`, `rfc8785 0.1.4`, `hypothesis 6.170.35` | **`220 passed`** (`0` failed, `0` skipped) | `M2B_DEV9_FULL_CPU_LINUX_PY312.log` |
| **Reprodução limpa em venv novo (Ubuntu 24.04.5 / Py3.12.3)** | Venv limpo + ZIP Drive + lockfile verificado + `setuptools 84.2.1` externo (`pip check` exit `0`, `cuda_available=False`) | **`16 passed`** (focalizado) + **`220 passed`** (acumulado) + **`16 passed`** (pós-`setuptools`) | `M2B_DEV9_INDEPENDENT_REPRODUCTION/` (`14/14` Drive) |
| **Auditoria Final Independente (ChatGPT)** | Revisão estática + integridade `15/15`, ZIP `117/117`, Wheel `59/59`, paridade `54/54` (`17/17` cognitivos), execução focalizada | **Parecer favorável ao aceite técnico definitivo** | `THOTH_M2B_FINAL_INDEPENDENT_ACCEPTANCE_DEV9.md` + `THOTH_M2B_DEV9_CHATGPT_FOCUSED_PYTEST.log` *(slots reservados)* |

### 3.2 Validação Matemática, Oráculos e Benchmarks (CPU)

- **Oráculos matemáticos (`oracle_results_m2b_dev9.json`):** `0` divergências em todas as famílias (distinguindo rigorosamente os `8.700` ensaios com independência algorítmica dos `2.500` ensaios com independência integral de implementação em `independent_interval_ref.py`, conforme errata `E-05`).
- **Profiling completo de `W+` (`0.7.0.dev8`, preservado sem alteração em `wplus_full_path_benchmark_dev8.json`):** `WPLUS-FAST`, `WPLUS-PAIR`, `WPLUS-NONE` e `WPLUS-BOUNDARY` exercitando operações reais de heap e avaliações de células para `n in {10, 100, 1.000, 5.000, 10.000}` e comprimentos `B in {16, 64, 256, 1.024}` bits.
- **Benchmark de integridade e carga de snapshot (`0.7.0.dev9`, `snapshot_integrity_benchmark_dev9.json`):**
  - Construção em memória `CognitiveGraphSnapshot.build()` (`KB = 25 / 100 / 250`): `4,30 ms` (`30,25 KiB`) / `11,67 ms` (`116,55 KiB`) / `33,86 ms` (`237,35 KiB`).
  - Carregamento transacional SQLite `mode=ro` + `BEGIN DEFERRED` (`KB = 25 / 100 / 250`): `26,68 ms` (`172,43 KiB`) / `150,38 ms` (`596,85 KiB`) / `190,87 ms` (`1.392,20 KiB`).
- **Segurança e governança preservadas:** `write_autonomy_enabled = False` (`D-020`), zero DML SQL direto no motor cognitivo, HMAC-SHA256 + Ed25519 + `observed_head` + RFC 8785 JCS preservados integralmente de `M1.2` (`49/49` arquivos protegidos intactos; `60/60` arquivos `DEV6` intactos).

---

## 4. Raízes Criptográficas SHA-256 Oficiais (`0.7.0.dev9` e Evidências Complementares)

### 4.1 Pacote Canônico `07_EXPERIMENTS/M2B_EVIDENCE_PACK_v0.7.0.dev9/` (15 Arquivos — Drive `1lHuvxe91J5kEo0w98dyl6FdaybXFCLQt`)

| Artefato Canônico `DEV9` | Bytes | SHA-256 Verificado (Local = Drive) |
|---|---:|---|
| `thoth_ai_m2b_v0.7.0.dev9.zip` (`117` membros) | `358.935` | `4256759CC6DD3C14CAB0DB1BFBD6FB4462BEC5EC71E5F5BBDFCC14C6D10486F3` |
| `thoth_ai_m1-0.7.0.dev9-py3-none-any.whl` (`59` membros, `54/54` paridade, `17/17` cognitivos) | `170.759` | `D006FC99F115AF67A094D6225119ADC7874A10097F2B1A33A7424E77B18D095F` |
| `M2B_DEV9_SHA256_MANIFEST.md` | `25.893` | `CF3C9611B705A24B1AD746097DBC3FC9310E4544C1B31AF6658BF9A34C70ABDB` |
| `M2B_DEV9_B03R_CORRECTION_REPORT.md` | `5.292` | `55732E1FCA08968567A7ACAB28FF76069E7513F627C905F7307292A03A5D33EC` |
| `M2B_DEV9_REPRODUCTION_BEFORE_AFTER.md` | `4.319` | `148BF4D74ACB39565B90893E89AAADEED393B96F1CC8BEB52A0FBFA749EA537C` |
| `DEV8_VS_DEV9_FILE_COMPARISON.md` | `2.751` | `61626204B57896F4E87EB139184AFD03AEEE27C0A077D84CBBEC54991AC6D82A` |
| `M2B_DEV9_FINAL_APPROVAL_MATRIX.md` | `3.224` | `AC22674D1ADFB27073CEFAAE81B696C1613E35FF835026942534EE29D9F16FBA` |
| `M2B_DEV9_SNAPSHOT_BENCHMARK_AND_DEV8_REFS.md` | `3.647` | `D170B6ED64ED704EF0F93A77C413E54CCBD9E8EEC93E119C598E703A1E09898F` |
| `snapshot_integrity_benchmark_dev9.json` | `1.267` | `BB831B914687F2D0AA0BF7112A62B204C85AA0F0EB7931C17C3B0773A7D11192` |
| `oracle_results_m2b_dev9.json` | `2.777` | `D94635C1D09F7289F4A39FE6204F31112BDED55BF55A0EA01B8498A0A814431C` |

### 4.2 Evidências Complementares `07_EXPERIMENTS/M2B_DEV9_INDEPENDENT_REPRODUCTION/` (14 Arquivos — Drive `1hfclT5pn9fDlHMwzi4JeNblU4iKQJ6pz`)

- **Manifesto complementar (`M2B_DEV9_COMPLEMENTARY_SHA256_MANIFEST.md`):** `2.701` bytes, SHA-256 `AEA1678AAB6A339D67520A0906FEA202ED43A9A1C7746050F83B3BB39FF84C1A`.
- **Errata consolidada (`M2B_DEV9_COMPLEMENTARY_ERRATA_E01_TO_E06.md`):** `6.984` bytes, SHA-256 `2D6538CD1F852B98E41BD1A6715D41A4D8A0D5EEDFD94DAE8DDC2B52C6D48FF5`.
- **Wheelhouse Python 3.13.5 (`1FppHDoLKMnAW4Dunly8Sw3LreEz6JCUR`):** `rfc8785 0.1.4` + `hypothesis 6.170.35` + `sortedcontainers 2.4.0` + inventário + manifesto SHA-256 (`14/14` verificados byte a byte).

---

## 5. Limitações Conhecidas e Fronteira M2-B vs. M3–M5

1. **Avaliação puramente simbólica em CPU:** M2-B não utiliza modelos neurais nem mede fluência linguística ou economia de tokens em texto natural; essas avaliações pertencem respectivamente a **M3/M4** (motor neural em PT-BR) e **M5** (integração `THOTH NEURAL + thoth_adapter + THOTH COGNITIVE`).
2. **Extensões formalmente adiadas (`D-015`):** ciclos negativos não monotônicos (`EXP-C7c`), `OUT-premises`, `UNDERCUTS` aninhados, `P-REV-01`, `InstantQuery` e intervalos multidimensionais permanecem fora do escopo v0.1.
3. **Frentes de pesquisa futuras preservadas fora do baseline:** recuperação seletiva em escalas `> 10^5`, índices autenticados e manutenção incremental de snapshots permanecem registradas apenas como hipóteses de pesquisa futura.

---

## 6. Estado Global do Roadmap THOTH.ai Após Encerramento de M2-B

- **M0 (Governança e Arquitetura REV7.1 + Adendo Formal):** APROVADO E PRESERVADO.
- **M1 / M1.1 / M1.2 (`0.7.0.dev3`):** ENCERRADO E APROVADO.
- **M2-A (`0.7.0.dev6` — Motor Neural Base Sintético em T4):** ENCERRADO E APROVADO.
- **M2-B (`0.7.0.dev9` — Motor Cognitivo Próprio em CPU Pura):** **ENCERRADO E APROVADO TECNICAMENTE.**
- **M3 (Corpus PT-BR Licenciado, Tokenizador Próprio e Piloto 1M–5M Tokens):** **EM PREPARAÇÃO DOCUMENTAL E CIENTÍFICA (MISSÃO 06)** — download de corpus e treinamento **BLOQUEADOS** até auditoria independente do planejamento M3, aprovação formal do gate **`D-008 + D-019 + D-020`** e autorização expressa do responsável.
- **M4–M6:** **BLOQUEADOS.**
