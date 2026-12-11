# THOTH.ai — Relatório de Testes e Experimentos Sintéticos M2-A (`0.7.0.dev5`)

**Documento:** `M2A_DEV5_TEST_AND_EXPERIMENT_REPORT.md`  
**Data:** 08/12/2026  
**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`)  
**Classificação formal:** **`CANDIDATO DEV5 PARA REAUDITORIA INDEPENDENTE`**  
**Versão técnica:** `0.7.0.dev5` | **Versão contratual:** `0.7.0-draft` (IMUTÁVEL)  
**Dados utilizados:** Exclusivamente sintéticos (`100%` sintéticos, zero corpus real, zero PII, zero pesos pré-treinados externos).

---

## 1. Resumo Consolidado das Execuções de Testes (`0.7.0.dev5`)

Todos os **134 testes anteriores** (`104` M1.2 + `30` M2-A `dev4`) foram preservados sem alteração de código ou relaxamento de critérios. Foram adicionados **8 novos testes** (`1` de overfit sintético `A-Nano-Subword` para `F-07` + `7` de regressão em `test_m2a_dev5_regressions.py` para `F-01`–`F-06` e `F-08`), totalizando **142 testes automatizados**.

| Execução | Ambiente | PyTorch | Resultado | Duração | Log Bruto no Pacote |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Suíte completa M1.2 + M2-A + `dev5` | Windows x86_64, `Python 3.15.1`, `pytest 9.2.0` | `2.15.0+cpu` | **`142 passed`** (`0 failed`, `0 skipped`, `0 warnings`) | `265.16s` (`0:04:25`) | `cpu_logs/M2A_DEV5_PYTEST_WINDOWS_PY315.log` |
| Suíte completa M1.2 + M2-A + `dev5` | Linux x86_64 (`Ubuntu 24.04.5 LTS`, `glibc 2.39`), `Python 3.12.3`, `pytest 9.2.0` | `2.15.0+cpu` | **`142 passed`** (`0 failed`, `0 skipped`, `0 warnings`) | `252.53s` (`0:04:12`) | `cpu_logs/M2A_DEV5_PYTEST_LINUX_PY312.log` |
| Regressão M1.2 pura (sem PyTorch) | Linux x86_64 (`Alpine 3.20.10`, `musl`), `Python 3.12.13`, `pytest 9.2.0` | **Ausente** (`find_spec('torch') is None`) | **`104 passed`** (`0 failed`, `0 skipped`) | `24.26s` | `cpu_logs/M2A_DEV5_M1_REGRESSION_LINUX_PY312_NO_TORCH.log` |
| Wheel canônica fora do checkout deletado | Linux x86_64 (`Alpine 3.20.10`), `Python 3.12.13` + cross-check Windows `Python 3.15.1` | **Ausente** (em ambos os SOs) | **Smoke OK + `103 passed, 1 skipped`** (esperado fora do checkout para teste de lockfiles na raiz) + cross-check Windows OK | `24.18s` | `cpu_logs/M2A_DEV5_WHEEL_OUTSIDE_CHECKOUT_NO_TORCH_LOG.txt` |

### 1.1 Decomposição da suíte completa (`142` testes)

| Camada / Módulo | Quantidade | Status (`Windows` & `Linux`) | Observação |
| :--- | :---: | :---: | :--- |
| `04_MEMORY/tests` (M1.2 imutável) | `93` | `PASSED` (`93/93`) | Preservados byte-a-byte de `M1.2` (`0.7.0.dev3`). |
| `09_INTEGRATION_RUNTIME/tests` (M1.2 imutável) | `11` | `PASSED` (`11/11`) | Preservados byte-a-byte de `M1.2` (`0.7.0.dev3`). |
| `02_NEURAL_MODEL/tests` (M2-A `dev4` preservados) | `30` | `PASSED` (`30/30`) | Todos preservados intactos sem enfraquecimento. |
| `02_NEURAL_MODEL/tests/test_synthetic_overfit.py` (`F-07`) | `1` | `PASSED` (`1/1`) | Novo `test_exp_n2_synthetic_overfit_cpu_subword_meets_all_preregistered_criteria`. |
| `02_NEURAL_MODEL/tests/test_m2a_dev5_regressions.py` (`F-01`–`F-08`) | `7` | `PASSED` (`7/7`) | Cobertura direta de `F-01`, `F-02`, `F-03`, `F-04`, `F-05`, `F-06` e `F-08`. |
| **Total** | **`142`** | **`PASSED` (`142/142`)** | **Zero falhas, zero skips, zero warnings.** |

---

## 2. Reexecução dos Experimentos Sintéticos Oficiais em CPU (`0.7.0.dev5`)

Todos os experimentos CPU oficiais foram reexecutados integralmente sobre o código final `0.7.0.dev5` em **Linux x86_64 (`Ubuntu 24.04.5 LTS`, `glibc 2.39`, `Python 3.12.3`, `torch 2.15.0+cpu`, 8 vCPUs lógicas, `3.7008 GiB` RAM total)**, conforme probe `cpu_logs/linux_cpu_env_probe.json`.

### 2.1 `EXP-N1` — Contagem Paramétrica Exata, Inicialização e Determinismo

| Métrica / Critério Pré-Registrado | `A-Nano-Subword` (`V = 8192`) | `A-Nano-Byte` (`V = 260`) | Critério / Alvo | Status |
| :--- | :--- | :--- | :--- | :---: |
| `N_total` (exato, tied embeddings) | `13.767.552` | `10.721.664` | Igualdade exata | `PASS` |
| `N_emb` | `3.145.728` | `99.840` | `V * d_model` | `PASS` |
| `N_non_emb` | `10.621.824` | `10.621.824` | Igual nas duas variantes | `PASS` |
| `N_matmul_total` | `13.762.560` | `10.716.672` | `N_total - N_rmsnorm` | `PASS` |
| `N_rmsnorm` / `bias_param_count` / `non_trainable` | `4.992` / `0` / `0` | `4.992` / `0` / `0` | `4992` / `0` / `0` | `PASS` |
| `tied_embeddings_verified` & `reconciled` | `True` / `True` | `True` / `True` | `True` | `PASS` |
| `L0` (nats) vs `ln(V)` | `9.095014` vs `9.010913` (`abs diff = 0.084100`) | `5.667564` vs `5.560682` (`abs diff = 0.106883`) | `abs(L0 - ln(V)) <= 0.50` | `PASS` |
| `emb_std` | `0.019999` | `0.020118` | Próximo de `0.02` | `PASS` |
| `resid_std` `[min, max]` | `[0.005751, 0.005787]` | `[0.005765, 0.005796]` | Escala residual `0.02 / sqrt(2*6)` | `PASS` |
| `rmsnorm_max_abs_dev_from_one` | `0.0` | `0.0` | `== 0.0` | `PASS` |
| `l2_same_seed` (`seed=42` vs `42`) | `0.0` | `0.0` | `== 0.0` | `PASS` |
| `l2_diff_seed` (`seed=42` vs `1337`) | `92.954953` | `78.731936` | `> 1.0` | `PASS` |
| `logits_max_abs` / `zero_nan_inf` | `3.320374` / `True` | `3.176836` / `True` | Finito e não degenerado | `PASS` |
| `batch_raw_seq_sha256` | `153AAA899818D439...0744ED2C` | `8A6DAA04211CAB72...F5D609B3` | Auditável | `PASS` |
| Arquivo de evidência | `cpu_logs/exp_n1_linux_cpu_a_nano_subword.json` | `cpu_logs/exp_n1_linux_cpu_a_nano_byte.json` | `passed = True` | **`PASS`** |

### 2.2 `EXP-N2` — Causalidade Estrita (Forward + Backward) e Overfit Sintético (FP32 CPU)

| Subexperimento / Métrica | `A-Nano-Subword` | `A-Nano-Byte` | Critério Pré-Registrado | Status |
| :--- | :--- | :--- | :--- | :---: |
| Causalidade — cortes testados (`cut_t`) | `0, 1, 32, 62` | `0, 1, 32, 62` | 4 cortes obrigatórios | `PASS` |
| `fwd_prefix_max_abs_diff` (todos os 4 cortes) | `0.0` em todos os 4 cortes | `0.0` em todos os 4 cortes | `== 0.0` | `PASS` |
| `bwd_future_emb_act_max_abs_grad` (todos os 4 cortes) | `0.0` em todos os 4 cortes | `0.0` em todos os 4 cortes | `== 0.0` | `PASS` |
| `fwd_future_max_abs_diff` `[min, max]` | `[2.526812, 3.065312]` | `[2.274823, 3.214173]` | `> 0.0` (perturbação efetiva) | `PASS` |
| `bwd_present_emb_act_max_abs_grad` `[min, max]` | `[0.792825, 1.946444]` | `[0.793899, 1.968658]` | `> 0.0` (gradiente presente ativo) | `PASS` |
| Overfit — `prefix_conflict_count` | `0` | `0` | `== 0` | `PASS` |
| Overfit — `steps_executed` | `92` | `51` | `<= 300` | `PASS` |
| Overfit — `initial_loss_l0` -> `final_loss` | `9.086132` -> `0.030801` | `5.650204` -> `0.024623` | `final_loss <= 0.10` | `PASS` |
| Overfit — `loss_reduction_ratio` | `99.66%` (`0.996610`) | `99.56%` (`0.995642`) | `>= 95.0%` | `PASS` |
| Overfit — `final_next_token_accuracy` | `99.71%` (`1021/1024`) | `99.61%` (`1020/1024`) | `>= 99.0%` | `PASS` |
| Overfit — `grad_health` (passos 0 e 10) & `zero_nan_inf` | `True` / `True` | `True` / `True` | Finito e não-nulo, `0 NaN/Inf` | `PASS` |
| Overfit — `wall_time_seconds` / `tokens/s` | `107.84 s` / `873.56 tok/s` | `46.83 s` / `1115.27 tok/s` | Telemetria real | `PASS` |
| Arquivo de evidência | `cpu_logs/exp_n2_linux_cpu_a_nano_subword.json` | `cpu_logs/exp_n2_linux_cpu_a_nano_byte.json` | `passed = True` | **`PASS`** |

### 2.3 `EXP-N7` CPU Smoke — Pipeline de Profiling e Guardrail Estrito de RAM

> **Nota obrigatória:** Esta execução valida exclusivamente o pipeline de profiling, contadores de throughput, fórmula reconciliada de FLOPs, recusa explícita de `EFFICIENT_ATTENTION` sem fallback silencioso e guardrail conservador de RAM em CPU (`reserve_gb = 1.5 GiB`, modo padrão **sem relaxamento**). **Não substitui** o profiling real em GPU NVIDIA T4 (`sm_75`).

| Métrica (`batch_micro=2, seq_len=128, warmup=2, measure=10`) | `A-Nano-Subword` | `A-Nano-Byte` | Critério / Observação | Status |
| :--- | :--- | :--- | :--- | :---: |
| `sdpa_backend_forced` / `sdpa_probe.fp32.math_available` | `math` / `True` | `math` / `True` | Backend explícito | `PASS` |
| `sdpa_probe.fp32.efficient_available` | `False` (motivo explícito registrado) | `False` (motivo explícito registrado) | Zero fallback silencioso | `PASS` |
| `ram_precheck_status` / `ram_safety.passed` | **`PASSED`** / **`True`** | **`PASSED`** / **`True`** | Reserva estrita `1.5 GiB` | `PASS` |
| `ram_used_peak_gb` / `max_allowed_used_gb` / `ram_total_gb` | `1.0293` / `2.2008` / `3.7008 GiB` | `1.0866` / `2.2008` / `3.7008 GiB` | `used_peak <= total - 1.5 GiB` | `PASS` |
| `ram_delta_peak_gb` / `max_allowed_delta_gb` | `0.0` / `1.1715 GiB` | `0.0` / `1.1142 GiB` | `delta_peak <= avail - 1.5 GiB` | `PASS` |
| `proc_rss_peak_gb` (`delta`) | `0.7307 GiB` (`+0.0026 GiB`) | `0.8401 GiB` (`+0.00001 GiB`) | Estável | `PASS` |
| `wall_ms_per_step` (`p50` / `mean` / `p90` / `max`) | `388.05` / `379.44` / `406.65` / `485.26 ms` | `331.38` / `315.65` / `352.77` / `377.32 ms` | 10 passos medidos | `PASS` |
| `median_compute_tokens_per_sec` / `mean` | `659.71` / `674.67 tok/s` | `772.54` / `811.03 tok/s` | `effective_update_ratio = 1.0` | `PASS` |
| `flops_step_total_useful` (`parametric_reconciled`) | `21.592.276.992` (`True`) | `16.913.793.024` (`True`) | Convenção causal `6x` | `PASS` |
| `oom_events` / `mfu_approx` (CPU) | `0` / `null` (sem GPU T4) | `0` / `null` (sem GPU T4) | Sem fabricação de métrica GPU | `PASS` |
| Arquivo de evidência | `cpu_logs/exp_n7_linux_cpu_smoke_a_nano_subword.json` | `cpu_logs/exp_n7_linux_cpu_smoke_a_nano_byte.json` | `passed = True` | **`PASS`** |

---

## 3. Experimentos GPU T4 (`EXP-N6a` e `EXP-N7` T4) — Estado Atual

| Experimento | Estado em `0.7.0.dev5` | Verificação de Guardrails Realizada em CPU (`dev5`) | Execução Definitiva |
| :--- | :--- | :--- | :--- |
| **`EXP-N6a`** (Estabilidade numérica FP16 AMP + GradScaler vs FP32 em 50 passos) | **`PENDENTE (ETAPA C — NVIDIA T4 sm_75)`** | Recusa emulação em CPU (`test_exp_n6a_refuses_cpu_emulation_without_real_cuda`); regra de divergência absoluta pós-warmup `abs(loss_fp16 - loss_fp32) <= 0.50` verificada em ambos os sinais (`test_f01`); validação simultânea T4 + `sm_75` verificada (`test_f08`). | Aguardando reauditoria independente de `dev5` e posterior autorização expressa do owner para Google Colab Pro T4. |
| **`EXP-N7` T4** (Paridade SDPA `MATH` vs `EFFICIENT_ATTENTION` em FP32/FP16 + Throughput + VRAM + `MFU_approx`) | **`PENDENTE (ETAPA C — NVIDIA T4 sm_75)`** | Portão fail-closed `evaluate_exp_n7_t4_gate()` com bloqueio explícito `BLOCKED_BACKEND_UNAVAILABLE` verificado (`test_f02`); persistência de JSON bruto antes da parada fail-closed e portão agregado no notebook verificados (`test_f03`); validação simultânea T4 + `sm_75` verificada (`test_f08`). | Aguardando reauditoria independente de `dev5` e posterior autorização expressa do owner para Google Colab Pro T4. |

---

## 4. Conclusão Técnica

O candidato **`0.7.0.dev5`** passa `142/142` testes em Windows (`Python 3.15.1`) e Linux (`Python 3.12.3`), `104/104` testes M1.2 sem PyTorch em Linux (`Python 3.12.13`), valida a wheel canônica fora do checkout deletado em Linux e Windows sem PyTorch, aprova todos os experimentos sintéticos CPU sob o guardrail estrito padrão de RAM e demonstra por testes de regressão automatizados o fechamento técnico dos achados `F-01` a `F-08`. O pacote está pronto para ser submetido como **`CANDIDATO DEV5 PARA REAUDITORIA INDEPENDENTE`**.
