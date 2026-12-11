# THOTH.ai — Reprodução Antes (`DEV7`) e Depois (`DEV8`) dos Defeitos Auditados

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`)  
**Script de reprodução:** `03_COGNITIVE_ARCHITECTURE/tests/test_dev8_corrective_regressions.py` + `scripts/profile_m2b_cpu.py`

---

## 1. Resumo Comparativo Antes vs Depois

| Defeito / Requisito | Comportamento Observado em `DEV7` (Antes) | Comportamento Observado em `DEV8` (Depois) |
| :--- | :--- | :--- |
| `DEV7-B01` (`AUTH-02..06`) | `AUTH-02-wrong-prop` retornou `semantic_write_permitted=True, reason='APPEND_CONFLICT_POLICY_OK'` | `AUTH-02..AUTH-07`, `AUTH-08-bad` negados (`semantic_write_permitted=False`) com `0` mutações SQLite; `AUTH-01`/`AUTH-08-ok` aceitos E2E; `AUTH-09`/`AUTH-10` rejeitados `403`/`409` |
| `DEV7-B02` (`STR-01..STR-10`) | `STR-01`, `STR-02`, `STR-03`, `STR-04`, `STR-05`, `STR-10` retornaram `ACCEPTED_BUG` (não levantaram `ThothError`); matriz finita falhou em impossíveis aceitos | `10/10` (`STR-01..STR-10`) e `100%` dos estados impossíveis da matriz de `1.728` combinações levantam `THOTH-ERR-INTEGRITY-500:INCONSISTENT_SLICE_STATE`; `100%` dos controles positivos válidos preservados |
| `DEV7-B03` Imutabilidade (`SNAP-01..04, 12`) | Mutação em `vals.append('green')` alterou `snap.propositions[pk].domain_config['allowed_values']` para `['red', 'blue', 'green']` | `tuple`/`MappingProxyType`/`frozenset` desacoplados em `__post_init__`; lista no snapshot permanece `('red', 'blue')`, tentativa de mutação rejeitada com `TypeError` |
| `DEV7-B03` Integridade & Tx (`SNAP-05..11`) | `load_snapshot_from_readonly_connection(conn, start_transaction=False)` em autocommit NÃO levantou `ThothError` | Rejeita autocommit com `MISSING_ACTIVE_READ_TRANSACTION`; aceita tx ativa sem fechá-la; rejeita duplicatas e referências inválidas; WAL/Ed25519/backup preservados |
| `DEV7-B04` Profiling `W+` | JSON DEV7 (`n=10..10.000`): `heap_operations = 0`, `cell_evaluations = 0`, comparações estimadas (`20..20.000`) | `WPLUS-PAIR` e `WPLUS-NONE`: `heap_operations > 0` (até `11.647`), `cell_evaluations > 0` (até `40.001`), comparações reais via `_CountingSortKey`; `B=1024` com `B_obs=1040` bits |
| `C-02` `INF-T08` | Lista declarava 5 ordens mas continha apenas 3 distintas repetidas; comparava apenas `{j5, j6}` em `p5` | Enumera exatamente as `3` ordens distintas em `INF-T08` + `6` em teste dedicado `C-02`; compara todo o DAG (`p0..p5`, todas as justificativas ativas `fp`) vs oráculo |
| `C-03` Independência de Oráculos | `brute_force_1d.py` compartilhava `RationalIntervalExact` com produção | Adicionado `independent_interval_ref.py` (`0` imports `thoth_*`); `2.500` ensaios extras + `500` em pytest com `0` divergências |
| `C-04` RSS Windows `ctypes` | `_get_rss_bytes()` retornava `None` (handle 64-bit truncado) e JSON DEV7 gravou `rss_start_mib = 0.0`, `rss_end_mib = 0.0` | Assinatura `c_void_p` corrigida: `rss_start_mib = 59.914`, `rss_end_mib = 71.578`, `peak_rss_mib = 71.867`; `null + unavailable_reason` se indisponível |

---

## 2. Log Bruto de Reprodução Antes (`DEV7` Não Modificado)

Arquivo preservado em `regression_logs/M2B_DEV7_BEFORE_DEFECT_REPRODUCTION.log` (`7 failed, 2 passed in 3.79s`):

```text
============================= test session starts =============================
platform win32 -- Python 3.15.1, pytest-9.2.0, pluggy-1.7.0 -- C:\Users\llipper.ink\.gemini\antigravity\brain\60fb6755-f720-4960-9ab9-65818ffdbcba\scratch\m1_venv\Scripts\python.exe
cachedir: .pytest_cache
hypothesis profile 'default'
rootdir: c:\Users\llipper.ink\Desktop\Thoth.ai\Thoth.ai\_M2B_DEV8_WORKSPACE
configfile: pyproject.toml
plugins: hypothesis-6.170.34
collecting ... collected 9 items

_M2B_DEV8_WORKSPACE\03_COGNITIVE_ARCHITECTURE\tests\test_dev8_corrective_regressions.py::test_dev8_b01_auth_01_to_auth_10_append_conflict_binding FAILED [ 11%]
_M2B_DEV8_WORKSPACE\03_COGNITIVE_ARCHITECTURE\tests\test_dev8_corrective_regressions.py::test_dev8_b02_str_01_to_str_10_impossible_states_rejected FAILED [ 22%]
_M2B_DEV8_WORKSPACE\03_COGNITIVE_ARCHITECTURE\tests\test_dev8_corrective_regressions.py::test_dev8_b02_exhaustive_finite_matrix_and_positive_non_b_conflict_controls FAILED [ 33%]
_M2B_DEV8_WORKSPACE\03_COGNITIVE_ARCHITECTURE\tests\test_dev8_corrective_regressions.py::test_dev8_c01_conflict_multiplicity_0_1_2_5_across_all_144_classes PASSED [ 44%]
_M2B_DEV8_WORKSPACE\03_COGNITIVE_ARCHITECTURE\tests\test_dev8_corrective_regressions.py::test_dev8_b03_snap_01_to_snap_06_deep_immutability_and_entity_integrity FAILED [ 55%]
_M2B_DEV8_WORKSPACE\03_COGNITIVE_ARCHITECTURE\tests\test_dev8_corrective_regressions.py::test_dev8_b03_snap_07_to_snap_12_transactional_snapshot_wal_rollback_and_attestation FAILED [ 66%]
_M2B_DEV8_WORKSPACE\03_COGNITIVE_ARCHITECTURE\tests\test_dev8_corrective_regressions.py::test_dev8_b04_wplus_full_path_heaps_and_c03_independent_interval_oracle FAILED [ 77%]
_M2B_DEV8_WORKSPACE\03_COGNITIVE_ARCHITECTURE\tests\test_dev8_corrective_regressions.py::test_dev8_c02_distinct_topological_orders_and_full_dag_oracle_equivalence PASSED [ 88%]
_M2B_DEV8_WORKSPACE\03_COGNITIVE_ARCHITECTURE\tests\test_dev8_corrective_regressions.py::test_dev8_c04_honest_rss_measurement_never_fake_zero FAILED [100%]

================================== FAILURES ===================================
__________ test_dev8_b01_auth_01_to_auth_10_append_conflict_binding ___________
_M2B_DEV8_WORKSPACE\03_COGNITIVE_ARCHITECTURE\tests\test_dev8_corrective_regressions.py:250: in test_dev8_b01_auth_01_to_auth_10_append_conflict_binding
    assert auth.semantic_write_permitted is False, f"{tag} MUST be denied, got {auth}"
E   AssertionError: AUTH-02-wrong-prop MUST be denied, got AuthorizationEvaluation(semantic_write_permitted=True, reason='APPEND_CONFLICT_POLICY_OK')
E   assert True is False
E    +  where True = AuthorizationEvaluation(semantic_write_permitted=True, reason='APPEND_CONFLICT_POLICY_OK').semantic_write_permitted
__________ test_dev8_b02_str_01_to_str_10_impossible_states_rejected __________
_M2B_DEV8_WORKSPACE\03_COGNITIVE_ARCHITECTURE\tests\test_dev8_corrective_regressions.py:362: in test_dev8_b02_str_01_to_str_10_impossible_states_rejected
    with pytest.raises(ThothError, match="INCONSISTENT_SLICE_STATE") as exc:
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ThothError
_ test_dev8_b02_exhaustive_finite_matrix_and_positive_non_b_conflict_controls _
_M2B_DEV8_WORKSPACE\03_COGNITIVE_ARCHITECTURE\tests\test_dev8_corrective_regressions.py:433: in test_dev8_b02_exhaustive_finite_matrix_and_positive_non_b_conflict_controls
    with pytest.raises(ThothError) as exc:
         ^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ThothError
___ test_dev8_b03_snap_01_to_snap_06_deep_immutability_and_entity_integrity ___
_M2B_DEV8_WORKSPACE\03_COGNITIVE_ARCHITECTURE\tests\test_dev8_corrective_regressions.py:533: in test_dev8_b03_snap_01_to_snap_06_deep_immutability_and_entity_integrity
    assert snap.propositions[p_enum.proposition_key].domain_config["allowed_values"] == ("red", "blue")
E   AssertionError: assert ['red', 'blue', 'green'] == ('red', 'blue')
E     
E     Left contains one more item: 'green'
E     
E     Full diff: (-: missing in left side, +: extra in left side)
E     - (
E     + [
E           'red',
E           'blue',
E     - )
E     +     'green',
E     + ]
_ test_dev8_b03_snap_07_to_snap_12_transactional_snapshot_wal_rollback_and_attestation _
_M2B_DEV8_WORKSPACE\03_COGNITIVE_ARCHITECTURE\tests\test_dev8_corrective_regressions.py:585: in test_dev8_b03_snap_07_to_snap_12_transactional_snapshot_wal_rollback_and_attestation
    with pytest.raises(ThothError) as exc_auto:
         ^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ThothError
___ test_dev8_b04_wplus_full_path_heaps_and_c03_independent_interval_oracle ___
_M2B_DEV8_WORKSPACE\03_COGNITIVE_ARCHITECTURE\tests\test_dev8_corrective_regressions.py:673: in test_dev8_b04_wplus_full_path_heaps_and_c03_independent_interval_oracle
    assert tel_el.s_l_count == 1 and tel_el.s_r_count == 1
           ^^^^^^^^^^^^^^^^
E   AttributeError: 'OperationTelemetry' object has no attribute 's_l_count'
____________ test_dev8_c04_honest_rss_measurement_never_fake_zero _____________
_M2B_DEV8_WORKSPACE\03_COGNITIVE_ARCHITECTURE\tests\test_dev8_corrective_regressions.py:832: in test_dev8_c04_honest_rss_measurement_never_fake_zero
    assert rss is not None and rss > 0, f"Expected real positive RSS bytes on {sys.platform}, got {rss!r}"
E   AssertionError: Expected real positive RSS bytes on win32, got None
E   assert (None is not None)
=========================== short test summary info ===========================
FAILED _M2B_DEV8_WORKSPACE\03_COGNITIVE_ARCHITECTURE\tests\test_dev8_corrective_regressions.py::test_dev8_b01_auth_01_to_auth_10_append_conflict_binding - AssertionError: AUTH-02-wrong-prop MUST be denied, got AuthorizationEvaluation(semantic_write_permitted=True, reason='APPEND_CONFLICT_POLICY_OK')
assert True is False
 +  where True = AuthorizationEvaluation(semantic_write_permitted=True, reason='APPEND_CONFLICT_POLICY_OK').semantic_write_permitted
FAILED _M2B_DEV8_WORKSPACE\03_COGNITIVE_ARCHITECTURE\tests\test_dev8_corrective_regressions.py::test_dev8_b02_str_01_to_str_10_impossible_states_rejected - Failed: DID NOT RAISE ThothError
FAILED _M2B_DEV8_WORKSPACE\03_COGNITIVE_ARCHITECTURE\tests\test_dev8_corrective_regressions.py::test_dev8_b02_exhaustive_finite_matrix_and_positive_non_b_conflict_controls - Failed: DID NOT RAISE ThothError
FAILED _M2B_DEV8_WORKSPACE\03_COGNITIVE_ARCHITECTURE\tests\test_dev8_corrective_regressions.py::test_dev8_b03_snap_01_to_snap_06_deep_immutability_and_entity_integrity - AssertionError: assert ['red', 'blue', 'green'] == ('red', 'blue')
  
  Left contains one more item: 'green'
  
  Full diff: (-: missing in left side, +: extra in left side)
  - (
  + [
        'red',
        'blue',
  - )
  +     'green',
  + ]
FAILED _M2B_DEV8_WORKSPACE\03_COGNITIVE_ARCHITECTURE\tests\test_dev8_corrective_regressions.py::test_dev8_b03_snap_07_to_snap_12_transactional_snapshot_wal_rollback_and_attestation - Failed: DID NOT RAISE ThothError
FAILED _M2B_DEV8_WORKSPACE\03_COGNITIVE_ARCHITECTURE\tests\test_dev8_corrective_regressions.py::test_dev8_b04_wplus_full_path_heaps_and_c03_independent_interval_oracle - AttributeError: 'OperationTelemetry' object has no attribute 's_l_count'
FAILED _M2B_DEV8_WORKSPACE\03_COGNITIVE_ARCHITECTURE\tests\test_dev8_corrective_regressions.py::test_dev8_c04_honest_rss_measurement_never_fake_zero - AssertionError: Expected real positive RSS bytes on win32, got None
assert (None is not None)
========================= 7 failed, 2 passed in 3.79s =========================
```

### Evidência Estruturada `STR-01..STR-10`, `SNAP-01`, `W+` e `RSS` no `DEV7`

| Caso | Resultado em `DEV7` (Antes) | Resultado em `DEV8` (Depois) |
| :--- | :--- | :--- |
| `STR-01` | `ACCEPTED_BUG` | `REJECTED:THOTH-ERR-INTEGRITY-500:INCONSISTENT_SLICE_STATE` |
| `STR-02` | `ACCEPTED_BUG` | `REJECTED:THOTH-ERR-INTEGRITY-500:INCONSISTENT_SLICE_STATE` |
| `STR-03` | `ACCEPTED_BUG` | `REJECTED:THOTH-ERR-INTEGRITY-500:INCONSISTENT_SLICE_STATE` |
| `STR-04` | `ACCEPTED_BUG` | `REJECTED:THOTH-ERR-INTEGRITY-500:INCONSISTENT_SLICE_STATE` |
| `STR-05` | `ACCEPTED_BUG` | `REJECTED:THOTH-ERR-INTEGRITY-500:INCONSISTENT_SLICE_STATE` |
| `STR-06` | `REJECTED:INCONSISTENT_SLICE_STATE` | `REJECTED:THOTH-ERR-INTEGRITY-500:INCONSISTENT_SLICE_STATE` |
| `STR-07` | `REJECTED:INCONSISTENT_SLICE_STATE` | `REJECTED:THOTH-ERR-INTEGRITY-500:INCONSISTENT_SLICE_STATE` |
| `STR-08` | `REJECTED:INCONSISTENT_SLICE_STATE` | `REJECTED:THOTH-ERR-INTEGRITY-500:INCONSISTENT_SLICE_STATE` |
| `STR-09` | `REJECTED:INCONSISTENT_SLICE_STATE` | `REJECTED:THOTH-ERR-INTEGRITY-500:INCONSISTENT_SLICE_STATE` |
| `STR-10` | `ACCEPTED_BUG` | `REJECTED:THOTH-ERR-INTEGRITY-500:INCONSISTENT_SLICE_STATE` |
| `SNAP-01` (`allowed_values`) | `['red', 'blue', 'green']` *(mutação vazou)* | `('red', 'blue')` *(imutável e isolado)* |
| `C-04` `_get_rss_bytes()` live Win32 | `None` (e JSON DEV7 `0.0 MiB`) | `> 0` real (`71.578 MiB`, pico `71.867 MiB`) |

---

## 3. Resultados Reais Depois (`DEV8`) nos 4 Ambientes Exigidos

| Ambiente | Coletados | Aprovados | Falhos | Ignorados | `xfail` | Warnings | Tempo | Log Bruto |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- | :--- |
| 1. Windows CPU sem PyTorch (`Python 3.15.1`) | 156 | **156** | 0 | 0 | 0 | 0 | `83.16s` | `regression_logs/M2B_DEV8_NO_TORCH_WINDOWS_PY315.log` |
| 2. Linux Alpine CPU sem PyTorch (`Python 3.12.13`) | 156 | **156** | 0 | 0 | 0 | 0 | `73.56s` | `regression_logs/M2B_DEV8_LINUX_NO_TORCH.log` |
| 3. Linux Ubuntu 24.04 CPU `[neural]` acumulado (`Python 3.12.3`) | 204 | **204** | 0 | 0 | 0 | 0 | `258.72s` | `regression_logs/M2B_DEV8_FULL_CPU_LINUX_PY312.log` |
| 4. Linux Alpine Wheel fora do checkout sem PyTorch | 156 | **154** | 0 | 2 *(1)* | 0 | 52 *(2)* | `75.94s` | `regression_logs/M2B_DEV8_LINUX_WHEEL_OUTSIDE_CHECKOUT_NO_TORCH.log` |

*(1)* Os 2 skips no Ambiente 4 ocorrem exclusivamente em `test_m1_r02_lockfiles_are_strict_utf8_without_bom` (verifica lockfiles no checkout) e `test_dev8_c04_honest_rss_measurement_never_fake_zero` (verifica script CLI fora de `site-packages`), pois o checkout `/tmp/thoth_dev8_src` foi deliberadamente removido antes da execução do wheel.  
*(2)* Os 52 warnings são todos `PytestUnknownMarkWarning` porque `pyproject.toml` também não existe fora do checkout removido.
