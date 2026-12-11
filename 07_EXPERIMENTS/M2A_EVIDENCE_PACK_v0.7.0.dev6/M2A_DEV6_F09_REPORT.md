# THOTH.ai — Relatório Técnico Focalizado `F-09` (`M2-A` `0.7.0.dev6`)

**Documento:** `M2A_DEV6_F09_REPORT.md`  
**Data:** 08/12/2026  
**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`, sem licença pública concedida)  
**Classificação formal:** **`PATCH FOCALIZADO F-09 (0.7.0.dev6) — AGUARDANDO CONCLUSÃO DE EXP-N7 NA T4 E AUDITORIA FINAL`**  
**Versão técnica:** `0.7.0.dev6` | **Versão contratual:** `0.7.0-draft` (**IMUTÁVEL**, sem congelamento automático)  
**Baseline de origem:** `0.7.0.dev5` (`thoth_ai_m2a_v0.7.0.dev5.zip`, SHA-256 `E434C519132520F6A12D13CC51D1C70C8206A49360746702A1DB1657CCB7F978`, preservado integralmente)

---

## 1. Escopo Estrito da Correção (`F-09`)

O patch `0.7.0.dev6` foi criado no workspace Git isolado `_M2A_DEV6_WORKSPACE/` exclusivamente para resolver o achado **`F-09` (guardrail ativo e cooperativo de RAM durante o profiling de `EXP-N7`)**, sem alterar arquitetura neural, contratos `0.7.0-draft`, baseline `M1.2` ou protocolos `EXP-N1`, `EXP-N2` e `EXP-N6a`.

### 1.1 Mecanismo implementado (`metrics.py` e `profile_t4.py`)

Desigualdades normativas preservadas sem relaxamento:
- `reserve = max(1.5, 0.15 * RAM_total)`
- `RAM_delta_peak <= RAM_available_start - reserve`
- `RAM_used_peak <= min(0.80 * RAM_total, RAM_total - reserve)`

Controles implementados:
1. **Validação dupla antes da construção de modelo e otimizador (`RamMonitor.precheck()`):**
   - Rejeita RAM livre inicial `<= reserve` com `RuntimeInsufficientFreeRamError` (`RUNTIME_INSUFFICIENT_FREE_RAM`).
   - Rejeita RAM utilizada inicial `> min(0.80 * RAM_total, RAM_total - reserve)` com `RamGuardrailViolationError` (`ABORTED_RAM_GUARDRAIL`, `passed = False`, `model_built = False`, zero passos iniciados).
2. **Monitoramento contínuo thread-safe (`250 ms` + pontos de controle por passo):**
   - A thread de fundo (`_poll_loop`, `4 Hz`) chama `sample_now(source="background_250ms_sampler")` **sem** levantar exceção na thread secundária.
   - Na primeira violação de qualquer das duas desigualdades, `RamMonitor` registra de forma imutável e persistente (`_first_violation` sob `_lock`) um objeto `RamViolationEvent` (`code = "ABORTED_RAM_GUARDRAIL"`) e aciona `threading.Event` (`_abort_event`).
   - Quedas posteriores no consumo de RAM **nunca** apagam `_first_violation` nem limpam `_abort_event`.
3. **Interrupção cooperativa no primeiro ponto seguro da thread principal (`check_cooperative_abort`):**
   - Verificado após build do modelo/otimizador, antes de cada passo (`before_step`), antes de cada micro-lote (`before_microbatch`), antes da atualização do otimizador (`before_optimizer_step`) e ao final do passo (`after_step`).
   - Nenhum novo passo, micro-lote ou atualização do otimizador ocorre após detecção da violação.
   - Nota honesta de execução: a interrupção ocorre cooperativamente no primeiro ponto seguro após detecção, sem alegar preempção instantânea de um kernel CUDA já em execução na GPU.
4. **Preservação de telemetria, limpeza e bloqueio fail-closed:**
   - O bloco `finally` sempre encerra a thread de monitoramento (`monitor.stop_background()`), verifica `monitor_thread_stopped`, libera modelo/otimizador/scaler (`gc.collect()` + `torch.cuda.empty_cache()` em CUDA) e preserva todas as métricas parciais coletadas até a interrupção (`steps_completed_before_abort`, `optimizer_updates_before_abort`, `ram_violation`, `ram_safety`, `vram`, `throughput_counters`).
   - `run_exp_n7_t4_real()` interrompe imediatamente sem lançar janelas subsequentes (`run2`, `dur2`, backend seguinte ou `fp32_math_reference`), e `evaluate_exp_n7_t4_gate()` retorna `status = "ABORTED_RAM_GUARDRAIL"`, `overall_passed = False` e `passed = False`, bloqueando aprovação e checkpoints finais.
   - O modo diagnóstico de CPU em host restrito (`allow_constrained_dev_host_smoke=True`) retorna sempre `passed = False` e `normative_exp_n7_approval = False`, jamais podendo contar como aprovação normativa de `EXP-N7`.

---

## 2. Cobertura Determinística de Regressões (`152/152` Testes)

Todos os **142 testes anteriores** (`104` M1.2 + `38` M2-A/dev5) foram preservados, somados aos **10 novos testes determinísticos** em `02_NEURAL_MODEL/tests/test_m2a_dev6_f09_ram_guardrail.py` (usando amostras sintéticas de `psutil.virtual_memory()`, sem pressão real sobre a RAM):

| # | Cenário Obrigatório (Seção 4) | Teste em `test_m2a_dev6_f09_ram_guardrail.py` | Resultado |
| :-: | :--- | :--- | :---: |
| 1 | RAM inicial insuficiente | `test_f09_01_initial_insufficient_free_ram_aborts_before_model_and_optimizer_build` | `PASS` |
| 2 | RAM utilizada acima do limite antes do passo 0 | `test_f09_02_initial_used_ram_above_limit_aborts_before_first_step` | `PASS` |
| 3 | Violação de RAM utilizada durante execução | `test_f09_03_used_ram_violation_during_profiling_aborts_cooperatively` | `PASS` |
| 4 | Violação do delta de RAM durante execução | `test_f09_04_delta_ram_violation_during_profiling_aborts_cooperatively` | `PASS` |
| 5 | Detecção pelo sampler de `250 ms` | `test_f09_05_background_250ms_sampler_detects_violation_without_thread_crash` | `PASS` |
| 6 | Propagação da violação ao fluxo principal | `test_f09_06_background_violation_propagates_to_main_thread_and_aborts` | `PASS` |
| 7 | Queda posterior sem apagar a violação | `test_f09_07_ram_drop_after_spike_never_erases_recorded_violation` | `PASS` |
| 8 | Zero novos passos ou updates após detecção | `test_f09_08_zero_new_steps_or_optimizer_updates_after_violation_at_safe_point` | `PASS` |
| 9 | Limpeza de recursos e bloqueio do gate T4 | `test_f09_09_cleanup_after_abort_and_exp_n7_t4_gate_blocks_progression` | `PASS` |
| 10 | Execução normal + modo diagnóstico CPU bloqueado | `test_f09_10_normal_execution_passes_and_diagnostic_cpu_never_counts_as_normative_approval` | `PASS` |

### 2.1 Resultados da Suíte Integral

- **Windows x86_64 (`Python 3.15.1`, `torch 2.15.0+cpu`):** **`152 passed in 412.39s`** (`0` falhas, `0` skips, `0` warnings) — `regression_logs/M2A_DEV6_PYTEST_WINDOWS_PY315.log`.
- **Linux x86_64 (`Ubuntu 24.04.5 LTS`, `glibc 2.39`, `Python 3.12.3`, `torch 2.15.0+cpu`):** **`152 passed in 401.72s`** (`0` falhas, `0` skips, `0` warnings) — `regression_logs/M2A_DEV6_PYTEST_LINUX_PY312.log`.
- **Linux x86_64 sem PyTorch (`Alpine 3.20.10`, `Python 3.12.13`):** **`104 passed`** no checkout (`M2A_DEV6_M1_REGRESSION_LINUX_PY312_NO_TORCH.log`) + smoke da wheel canônica fora do checkout deletado (`103 passed, 1 skipped` + cross-check Windows sem PyTorch).

---

## 3. Validade das Evidências `0.7.0.dev5` para `EXP-N1`, `EXP-N2` e `EXP-N6a`

Conforme comprovado integralmente em `DEV5_VS_DEV6_FILE_COMPARISON.md`, `71/80` arquivos de `0.7.0.dev5` permanecem idênticos byte-a-byte em `0.7.0.dev6` — incluindo todos os `6` módulos funcionais de `thoth_neural`, `train.py`, `checkpoint_io.py`, `exp_n1.yaml`, `exp_n2.yaml`, `exp_n6a.yaml`, dependências/licenças e todos os `40` arquivos núcleo imutáveis de `M1.2`. Assim, as evidências `0.7.0.dev5` na Tesla T4 (`m2a_t4_run_v0.7.0.dev5_pre_n7/`) permanecem válidas, preservadas sem mistura de versões e explicitamente atribuídas ao baseline `0.7.0.dev5`.
