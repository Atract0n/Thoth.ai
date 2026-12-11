# THOTH.ai — Errata Complementar Consolidada DEV9 (`0.7.0.dev9` — Missão 05.3: `E-01` a `E-06`)

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`)  
**Baseline técnico preservado:** `0.7.0.dev9` (`15/15` artefatos canônicos intactos, sem modificação nem criação de `DEV10`)  
**Versão contratual:** `0.7.0-draft` — **IMUTÁVEL**  
**Errata original preservada sem modificação:** `M2B_DEV9_ERRATA_E01_SKIP_IDENTITY.md` (SHA-256 `5300472226B1B5D43FB43D2BA1C6FF63279012600E3BF42A4670DE35A09EF855`)

---

## E-01 — Identidade Correta dos Dois Testes Ignorados (`SKIP`) na Suíte Wheel Fora do Checkout

- Na matriz canônica `M2B_DEV9_FINAL_APPROVAL_MATRIX.md` (preservada sem alteração), a linha da Suíte 4 identificou incorretamente os dois skips esperados como `test_f06_readme` e `test_m12_sqlite_schema_file`.
- Conforme registrado no log bruto canônico `M2B_DEV9_LINUX_WHEEL_OUTSIDE_CHECKOUT_NO_TORCH.log`, os dois testes efetivamente ignorados são:
  1. `test_m1_1_regressions.py::test_m1_r02_lockfiles_are_strict_utf8_without_bom` — motivo registrado: lockfiles são artefatos da raiz do repositório, fora do `site-packages` do wheel instalado.
  2. `test_dev8_corrective_regressions.py::test_dev8_c04_honest_rss_measurement_never_fake_zero` — motivo registrado: diretório `scripts` fora do `site-packages` do wheel instalado.
- A contagem (`172` coletados, `170 passed`, `2 skipped`, `53 warnings`) permanece exatamente correta; ambos os testes são executados e aprovados nas três suítes com checkout completo (`172` Windows, `172` Linux Alpine, `220` Ubuntu 24.04.5).

---

## E-02 — Ausência de `setuptools` no Lockfile Histórico e Correção Externa do Ambiente

- Na reprodução em venv limpo (`M2B_DEV9_INDEPENDENT_REPRO_UBUNTU24_PY312_CLEAN_VENV.log`, preservado integralmente), `python -m pip check` reportou: `torch 2.15.0+cpu requires setuptools, which is not installed.`
- Causa: o gerador histórico do lockfile `requirements-m2b-dev8-full-cpu-linux-ubuntu24-py312.lock` exclui deliberadamente `pip`, `setuptools` e `wheel`. O lockfile histórico **não foi alterado retrospectivamente** (`797` bytes, SHA-256 `B1DB559B8AC4226C6A93906C7A1D2B7B52160703FAAD909A337AF7E67FB25EDA`).
- **Complemento externo de reprodução aplicado no mesmo venv (`Ubuntu 24.04.5 / Python 3.12.3`):**
  - Requisito declarado por `torch 2.15.0+cpu`: `setuptools>=77.0.3`.
  - Artefato baixado da PyPI e instalado offline (`--no-index --find-links`): `setuptools-84.2.1-py3-none-any.whl` (`876.263` bytes, licença `MIT`, procedência `PyPI / https://github.com/pypa/setuptools`, SHA-256 `CA140B45D5325A9478F880E351484F62FEF15F336462E449CA0C03C873D589C2`).
  - Resultado após instalação:
    - `pip check`: `No broken requirements found.` (`PIP_CHECK_EXIT=0`, registrado em `M2B_DEV9_PIP_CHECK_AFTER_SETUPTOOLS.log`).
    - `pip freeze --all`: registrado integralmente em `M2B_DEV9_PIP_FREEZE_ALL.txt`.
    - 16 testes corretivos focalizados (`test_dev9_b03r_snapshot_indices.py`): **`16 passed in 1.77s`** (`EXIT_16=0`, registrado em `M2B_DEV9_16_TESTS_AFTER_SETUPTOOLS.log`).

---

## E-03 — Erro de Aspas no Diagnóstico CUDA Anterior e Correção Posterior

- O log original dos 220 testes (`M2B_DEV9_INDEPENDENT_REPRO_UBUNTU24_PY312_CLEAN_VENV.log`, preservado integralmente) contém a linha `NameError: name 'cuda_available' is not defined`, produzida por erro de escape de aspas na linha auxiliar de diagnóstico do shell script de execução (sem qualquer relação com o código `DEV9` ou com a suíte `pytest`).
- O diagnóstico corrigido executado no mesmo venv (`M2B_DEV9_TORCH_CPU_CHECK.log`) confirma explicitamente execução 100% CPU sem GPU:
  - `torch 2.15.0+cpu cuda_available False cuda_build None py 3.12.3`
  - `ASSERT_CPU_ONLY_OK` (`torch.cuda.is_available() == False` e `'+cpu' in torch.__version__`).

---

## E-04 — Localização do Terceiro Lockfile Completo Ubuntu (`requirements-m2b-dev8-full-cpu-linux-ubuntu24-py312.lock`)

- O arquivo `requirements-m2b-dev8-full-cpu-linux-ubuntu24-py312.lock` (`797` bytes, SHA-256 `B1DB559B8AC4226C6A93906C7A1D2B7B52160703FAAD909A337AF7E67FB25EDA`) está preservado no pacote oficial `M2B_EVIDENCE_PACK_v0.7.0.dev8/` (Google Drive ID `1PcNbXtKV1qJ2Oag0w9mLsLgpP2gvMv-w`), e **não** está empacotado dentro de `thoth_ai_m2b_v0.7.0.dev9.zip`.
- O ZIP `thoth_ai_m2b_v0.7.0.dev9.zip` contém os dois lockfiles CPU sem PyTorch (`requirements-m2b-dev8-cpu-windows-py315.lock` e `requirements-m2b-dev8-cpu-linux-py312.lock`), preservando a separação estrita entre núcleo cognitivo sem PyTorch e ambiente neural acumulado opcional.

---

## E-05 — Contagem e Independência dos Oráculos Matemáticos (Sem Dupla Contagem de Reexecuções)

- Preservam-se distintas as duas classes de validação por oráculo executadas em `M2-B`:
  1. **`8.700` ensaios com independência algorítmica:** comparação das implementações de produção (`witness_fde_1d.py`, `positive_graph.py`, `decision_status_table.py`, `identifiability.py`) contra os 4 oráculos de força bruta originais (`brute_force_1d.py`, `brute_force_dag.py`, etc.), que compartilham primitivas de representação de intervalos.
  2. **`2.500` ensaios com independência integral de implementação:** comparação contra `oracles/independent_interval_ref.py`, implementado diretamente sobre tuplas cruas de `fractions.Fraction` sem importar `RationalIntervalExact` nem qualquer módulo de produção (além de `500` ensaios permutados e `250` exemplos Hypothesis por execução).
- A reexecução completa dos oráculos em `0.7.0.dev9` (`oracle_results_m2b_dev9.json`, `0` divergências) constitui verificação de regressão sobre o mesmo conjunto de ensaios determinísticos, e **não** deve ser somada às execuções de `0.7.0.dev8` como se representasse experimentos inéditos adicionais.

---

## E-06 — Distinção Entre Reprodução em Ambiente Limpo (Antigravity) e Execução Independente (ChatGPT)

- A reprodução registrada em `M2B_DEV9_INDEPENDENT_REPRO_UBUNTU24_PY312_CLEAN_VENV.log` (`16 passed` + `220 passed`) e a complementação `setuptools` (`M2B_DEV9_PIP_CHECK_AFTER_SETUPTOOLS.log`, `M2B_DEV9_16_TESTS_AFTER_SETUPTOOLS.log`) foram executadas pelo agente **Antigravity** em ambiente virtual criado do zero sobre Ubuntu 24.04.5 LTS / Python 3.12.3, a partir do ZIP `0.7.0.dev9` rebaixado do Google Drive e do lockfile oficial verificado por SHA-256.
- Essa execução comprova reprodutibilidade limpa no ambiente local/WSL do projeto, mas **não substitui** a execução nem o julgamento independente conduzidos pelo auditor externo (**ChatGPT**).
- Para viabilizar a execução direta pelo ChatGPT em Linux `x86_64` / `Python 3.13.5` sem PyTorch e sem mocks, disponibiliza-se separadamente o wheelhouse mínimo auxiliar `wheelhouse_linux_x86_64_py313/` (`rfc8785==0.1.4`, `hypothesis==6.170.35`, `sortedcontainers==2.4.0`), com manifesto SHA-256 e inventário de licenças próprios.
