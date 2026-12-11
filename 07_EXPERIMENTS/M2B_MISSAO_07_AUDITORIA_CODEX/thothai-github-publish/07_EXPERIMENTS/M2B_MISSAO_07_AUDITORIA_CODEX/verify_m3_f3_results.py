"""Recompute acceptance metrics from the downloaded, hash-pinned T4 samples."""
import hashlib
import json
import math
from pathlib import Path

root = Path(__file__).resolve().parent
raw = (root / 'm3-integrated-io-t4-raw.json').read_bytes()
assert hashlib.sha256(raw).hexdigest() == '44a69683afe3587d55eb612807149df8d95d198e25223114769c91e1485cc47b'
report = json.loads(raw)
assert report['device'] == 'Tesla T4' and report['cpu_smoke'] is False
assert (report['batch'], report['width'], report['steps'], report['warmup']) == (32, 512, 100, 5)
assert report['backend'] == 'efficient'
assert report['input_hashes_equal'] and len(report['input_hashes']) == 105
assert set(report['workers']) == {'0', '1', '2'}
for worker, result in report['workers'].items():
    rows = result['rows']
    assert len(rows) == 100
    for row in rows:
        assert all(math.isfinite(row[key]) and row[key] >= 0 for key in
                   ('step_ms', 'data_ms', 'h2d_ms', 'fwd_bwd_ms', 'opt_ms', 'loss'))
        assert row['step_ms'] > 0 and row['skipped'] == 0
    elapsed = sum(row['step_ms'] for row in rows) / 1000
    fraction = sum(row['data_ms'] for row in rows) / (elapsed * 1000)
    throughput = 100 * 32 * 512 / elapsed
    assert math.isclose(result['data_fraction'], fraction, rel_tol=1e-12)
    assert fraction < .15
    assert math.isclose(result['tokens_per_second'], throughput, rel_tol=1e-12)
    assert math.isclose(result['logical_shard_bytes_per_second'], throughput * 2, rel_tol=1e-12)
    ram = result['ram']
    assert ram['passed'] and not ram['violation_detected'] and ram['first_violation'] is None
    assert ram['ram_delta_peak_gb'] <= ram['max_allowed_delta_gb']
    assert ram['ram_used_peak_gb'] <= ram['max_allowed_used_gb']
    f = result['flops_mfu']
    assert f['parametric_reconciled']
    assert f['n_total'] == f['n_matmul_total'] + f['n_rmsnorm'] + f['n_other_non_matmul_trainable']
    flops = 6 * f['n_matmul_total'] * 32 * 512 + 6 * f['n_layers'] * f['n_heads'] * f['d_head'] * 512**2 * 32
    assert f['flops_step_total_useful'] == flops
    assert math.isclose(f['mfu_approx'], flops / (elapsed / 100) / 65e12, rel_tol=1e-12)
    print(f'PASS workers={worker}: 100 samples, data_fraction={fraction:.8f}, tokens/s={throughput:.3f}, F-09 passed')
print('PASS: hash, 300 measured samples, metrics and acceptance thresholds independently verified')
