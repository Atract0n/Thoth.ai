"""Synthetic TokenShard training benchmark; run as a script for spawn workers."""
import argparse
from contextlib import nullcontext
from dataclasses import asdict
import gc
import hashlib
import json
from pathlib import Path
import statistics
import sys
import tempfile
import time

import numpy as np
import torch
from torch.utils.data import DataLoader, IterableDataset, get_worker_info
from token_shard import TokenShard, write_shard

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / '02_NEURAL_MODEL/src'), str(ROOT / '06_TRAINING/scripts')]


class ShardBatches(IterableDataset):
    def __init__(self, directory, digest, width, batch, count):
        self.args = (str(directory), digest, width, batch, count)

    def __iter__(self):
        directory, digest, width, batch, count = self.args
        worker = get_worker_info()
        first, stride = (0, 1) if worker is None else (worker.id, worker.num_workers)
        with TokenShard(directory, digest, width=width) as shard:
            for index in range(first, count, stride):
                window, cursor = next(shard.batches_from(shard.cursor(index * batch), batch_size=batch))
                yield (index, torch.from_numpy(window.inputs), torch.from_numpy(window.labels),
                       torch.from_numpy(window.loss_mask), cursor.next_window)


def run(cpu_smoke, destination):
    from thoth_neural.config import a_nano_byte_config
    from thoth_neural.model import ThothGPTModern
    from metrics import RamMonitor, compute_flops_and_mfu
    if not cpu_smoke and (not torch.cuda.is_available() or 'T4' not in torch.cuda.get_device_name(0)):
        raise RuntimeError('Tesla T4 required')
    torch.set_num_threads(2)
    device = 'cpu' if cpu_smoke else 'cuda'
    batch, width, warmup, steps, micro = (2, 8, 1, 3, 1) if cpu_smoke else (32, 512, 5, 100, 8)
    backend = 'math' if cpu_smoke else 'efficient'
    cfg = a_nano_byte_config(seed=42)
    result = {'cpu_smoke': cpu_smoke, 'torch': str(torch.__version__), 'cuda': torch.version.cuda,
              'device': device if cpu_smoke else torch.cuda.get_device_name(0), 'batch': batch,
              'width': width, 'warmup': warmup, 'steps': steps, 'microbatch': micro,
              'backend': backend, 'cache': 'warm; full shard verified on opening', 'workers': {}}
    with tempfile.TemporaryDirectory(prefix='thoth-integrated-') as tmp:
        directory = Path(tmp) / 'shard'
        rng = np.random.default_rng(20261210)
        digest = write_shard(directory, [rng.integers(4, 260, batch*width*(steps+warmup), dtype=np.int64)], vocabulary_size=260)
        result['manifest_sha256'] = digest
        input_hashes = []
        for workers in (0, 1, 2):
            gc.collect()
            if not cpu_smoke:
                torch.cuda.empty_cache()
            monitor = RamMonitor()
            monitor.precheck()
            monitor.start_background()
            try:
                torch.manual_seed(42)
                model = ThothGPTModern(cfg).to(device).train()
                audit = model.parameter_audit()
                optimizer = torch.optim.AdamW(model.parameters(), lr=1e-4)
                scaler = torch.amp.GradScaler(device, enabled=not cpu_smoke)
                kwargs = {'multiprocessing_context': 'spawn', 'prefetch_factor': 2} if workers else {}
                loader = DataLoader(ShardBatches(directory, digest, width, batch, warmup+steps),
                                    batch_size=None, num_workers=workers, pin_memory=not cpu_smoke, **kwargs)
                startup = time.perf_counter()
                iterator = iter(loader)
                rows, hashes = [], []
                if not cpu_smoke:
                    torch.cuda.reset_peak_memory_stats()
                for step in range(warmup+steps):
                    monitor.check_cooperative_abort(checkpoint='before_step', step_index=step)
                    if not cpu_smoke:
                        torch.cuda.synchronize()
                    start = time.perf_counter()
                    index, x, y, mask, cursor = next(iterator)
                    assert index == step and cursor == (step+1)*batch
                    assert mask.all()
                    fetched = time.perf_counter()
                    if step == 0:
                        startup_ms = (fetched-startup)*1000
                    events = [torch.cuda.Event(enable_timing=True) for _ in range(4)] if not cpu_smoke else None
                    if events:
                        events[0].record()
                    x, y = x.to(device, non_blocking=True), y.to(device, non_blocking=True)
                    if events:
                        events[1].record()
                    optimizer.zero_grad(set_to_none=True)
                    scale = scaler.get_scale()
                    losses = []
                    for offset in range(0, batch, micro):
                        monitor.check_cooperative_abort(checkpoint='before_micro', step_index=step, micro_index=offset//micro)
                        with (nullcontext() if cpu_smoke else torch.autocast('cuda', dtype=torch.float16)):
                            logits, _ = model(x[offset:offset+micro], sdpa_backend=backend)
                            loss = torch.nn.functional.cross_entropy(logits.reshape(-1,260), y[offset:offset+micro].reshape(-1))/(batch//micro)
                        scaler.scale(loss).backward()
                        losses.append(loss.detach())
                    if events:
                        events[2].record()
                    monitor.check_cooperative_abort(checkpoint='before_optimizer', step_index=step)
                    scaler.step(optimizer)
                    scaler.update()
                    if events:
                        events[3].record()
                        torch.cuda.synchronize()
                    end = time.perf_counter()
                    value = sum(t.item() for t in losses)
                    assert np.isfinite(value)
                    hashes.append(hashlib.sha256(x.cpu().numpy().astype('<i8').tobytes()+y.cpu().numpy().astype('<i8').tobytes()).hexdigest())
                    monitor.check_cooperative_abort(checkpoint='after_step', step_index=step)
                    if step >= warmup:
                        rows.append({'step_ms':1000*(end-start), 'data_ms':1000*(fetched-start),
                                     'h2d_ms':events[0].elapsed_time(events[1]) if events else None,
                                     'fwd_bwd_ms':events[1].elapsed_time(events[2]) if events else None,
                                     'opt_ms':events[2].elapsed_time(events[3]) if events else None,
                                     'loss':value, 'skipped':int(scaler.get_scale()<scale)})
                assert next(iterator, None) is None
                assert all(p.isfinite().all().item() for p in model.parameters())
                if input_hashes:
                    assert hashes == input_hashes
                input_hashes = hashes
                mean_s = sum(r['step_ms'] for r in rows)/steps/1000
                flops = compute_flops_and_mfu(n_total=audit.n_total, n_rmsnorm=audit.n_rmsnorm,
                    n_other_non_matmul_trainable=audit.n_other_non_matmul_trainable, n_matmul_total=audit.n_matmul_total,
                    b_eff=batch, seq_len=width, n_layers=cfg.n_layers, n_heads=cfg.n_heads, d_head=cfg.d_head,
                    sdpa_backend_executed=backend, step_time_seconds=mean_s, peak_tflops_ref=None if cpu_smoke else 65.0)
                result['workers'][str(workers)] = {'rows':rows, 'startup_ms':startup_ms,
                    'median_step_ms':statistics.median(r['step_ms'] for r in rows),
                    'data_fraction':sum(r['data_ms'] for r in rows)/sum(r['step_ms'] for r in rows),
                    'tokens_per_second':batch*width/mean_s, 'logical_shard_bytes_per_second':batch*width*2/mean_s,
                    'flops_mfu':asdict(flops), 'peak_vram_bytes':None if cpu_smoke else torch.cuda.max_memory_allocated()}
                del iterator, loader, model, optimizer, scaler, logits, loss, losses, x, y
            finally:
                monitor.stop_background()
            safety = asdict(monitor.evaluate())
            assert safety['passed']
            result['workers'][str(workers)]['ram'] = safety
            print('WORKERS_DONE', workers, flush=True)
    result['input_hashes_equal'] = True
    result['input_hashes'] = input_hashes
    destination.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print('RESULT', destination, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cpu-smoke', action='store_true')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    run(args.cpu_smoke, args.output)
