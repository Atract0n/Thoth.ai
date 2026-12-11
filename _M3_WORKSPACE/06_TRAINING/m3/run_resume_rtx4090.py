"""Synthetic RTX 4090 checkpoint and deterministic replay over synthetic tokens."""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import gc
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import traceback
import uuid

os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')

import numpy as np
import torch
from torch.nn.functional import cross_entropy

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'02_NEURAL_MODEL/src'), str(ROOT/'06_TRAINING/scripts')]
from cpu_checkpoint import read_checkpoint, restore_checkpoint, save_checkpoint
from token_shard import Cursor, TokenShard, write_shard
from thoth_neural.config import a_nano_byte_config
from thoth_neural.model import ThothGPTModern
from metrics import RamMonitor

STEPS, CUT, BATCH, WIDTH, MICRO = 100, 50, 32, 512, 8
LOSS_ATOL, LOSS_RTOL = 1e-5, 1e-4
STATE_ATOL, STATE_RTOL = 1e-6, 1e-4


class TeeStream:
    """Mirror training output to the terminal and a durable UTF-8 log."""
    def __init__(self, console, log):
        self.console = console
        self.log = log

    def write(self, text):
        self.console.write(text)
        self.log.write(text)
        self.log.flush()
        return len(text)

    def flush(self):
        self.console.flush()
        self.log.flush()

    def isatty(self):
        return self.console.isatty()


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def inventory(root):
    return {p.relative_to(root).as_posix(): digest(p) for p in sorted(root.rglob('*')) if p.is_file()}


def setup():
    model = ThothGPTModern(a_nano_byte_config(seed=42)).cuda().train()
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-4, foreach=False)
    return dict(model=model, optimizer=optimizer,
                scheduler=torch.optim.lr_scheduler.StepLR(optimizer, step_size=20, gamma=.9),
                scaler=torch.amp.GradScaler('cuda', init_scale=32, growth_interval=32))


def run(parts, reader, cursor, start, stop, monitor, phase):
    rows = []
    for step in range(start, stop):
        monitor.check_cooperative_abort(checkpoint='before_step', step_index=step)
        window, after = next(reader.batches_from(cursor, batch_size=BATCH))
        assert window.loss_mask.all()
        x = torch.from_numpy(window.inputs).pin_memory().cuda(non_blocking=True)
        y = torch.from_numpy(window.labels).pin_memory().cuda(non_blocking=True)
        # Explicit random probes exercise CPU and CUDA RNG restoration even with dropout=0.
        cpu_probe = torch.rand(4).tolist()
        cuda_probe = torch.rand(4, device='cuda').cpu().tolist()
        opt, scaler = parts['optimizer'], parts['scaler']
        opt.zero_grad(set_to_none=True)
        scale = scaler.get_scale()
        lr = parts['scheduler'].get_last_lr()
        values = []
        for offset in range(0, BATCH, MICRO):
            monitor.check_cooperative_abort(checkpoint='before_micro', step_index=step, micro_index=offset//MICRO)
            with torch.autocast('cuda', dtype=torch.float16):
                logits, _ = parts['model'](x[offset:offset+MICRO], sdpa_backend='efficient')
                loss = cross_entropy(logits.reshape(-1,260), y[offset:offset+MICRO].reshape(-1))/(BATCH//MICRO)
            scaler.scale(loss).backward()
            values.append(loss.detach())
        monitor.check_cooperative_abort(checkpoint='before_optimizer', step_index=step)
        scaler.step(opt)
        scaler.update()
        skipped = scaler.get_scale() < scale
        if not skipped:
            parts['scheduler'].step()
        torch.cuda.synchronize()
        value = sum(v.item() for v in values)
        assert np.isfinite(value)
        row = dict(step=step, cursor_before=cursor.next_window, cursor_after=after.next_window,
                   loss=value, lr=lr, grad_scale=scale, skipped=skipped,
                   cpu_probe=cpu_probe, cuda_probe=cuda_probe)
        rows.append(row)
        print('TRAIN_STEP '+json.dumps({'phase':phase,**row},sort_keys=True),flush=True)
        cursor = after
        monitor.check_cooperative_abort(checkpoint='after_step', step_index=step)
    return rows, cursor


def compare(expected, actual, path='', stats=None):
    if stats is None:
        stats = dict(tensors=0, max_abs_error=0.0)
    if isinstance(expected, torch.Tensor):
        actual = actual.detach().cpu()
        expected = expected.detach().cpu()
        assert expected.shape == actual.shape and expected.dtype == actual.dtype, path
        if expected.is_floating_point():
            assert torch.isfinite(expected).all() and torch.isfinite(actual).all(), path
            if not torch.allclose(expected, actual, atol=STATE_ATOL, rtol=STATE_RTOL):
                delta = (expected-actual).abs()
                raise AssertionError(f'{path}: max_abs={delta.max().item()}, failures={(delta > STATE_ATOL + STATE_RTOL*actual.abs()).sum().item()}')
            if expected.numel():
                stats['max_abs_error'] = max(stats['max_abs_error'], (expected-actual).abs().max().item())
        else:
            assert torch.equal(expected, actual), path
        stats['tensors'] += 1
    elif isinstance(expected, dict):
        assert expected.keys() == actual.keys(), path
        for key in expected:
            compare(expected[key], actual[key], f'{path}/{key}', stats)
    elif isinstance(expected, (list, tuple)):
        assert type(expected) is type(actual) and len(expected) == len(actual), path
        for i, (left, right) in enumerate(zip(expected, actual)):
            compare(left, right, f'{path}/{i}', stats)
    else:
        assert expected == actual, path
    return stats


def main(roundtrip_root, output):
    assert torch.cuda.is_available(), 'CUDA device required'
    assert 'RTX 4090' in torch.cuda.get_device_name(0), torch.cuda.get_device_name(0)
    assert torch.cuda.get_device_capability(0) >= (7,0)
    roundtrip_root.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(42)
    monitor = RamMonitor()
    monitor.precheck()
    monitor.start_background()
    try:
        with tempfile.TemporaryDirectory(prefix='thoth-n4-') as temp:
            root = Path(temp)
            shard = root/'shard'
            rng = np.random.default_rng(20261210)
            shard_hash = write_shard(shard, [rng.integers(4,260,STEPS*BATCH*WIDTH,dtype=np.int64)], vocabulary_size=260)
            with TokenShard(shard, shard_hash, width=WIDTH) as reader:
                parts = setup()
                torch.cuda.reset_peak_memory_stats()
                prefix, cursor = run(parts, reader, reader.cursor(), 0, CUT, monitor, 'prefix')
                local = root/'checkpoint'
                save_checkpoint(local, **parts, cursor=dict(next_step=CUT, window=asdict(cursor)))
                local_hashes = inventory(local)
                remote = roundtrip_root/('rtx4090-synthetic-'+uuid.uuid4().hex)
                shutil.copytree(local, remote)
                assert inventory(remote) == local_hashes
                downloaded = root/'downloaded'
                shutil.copytree(remote, downloaded)
                assert inventory(downloaded) == local_hashes
                print('FILESYSTEM_ROUNDTRIP_VERIFIED',remote,flush=True)
                continuous, final_cursor = run(parts, reader, cursor, CUT, STEPS, monitor, 'continuous')
                final_root = root/'continuous-final'
                save_checkpoint(final_root, **parts, cursor=dict(next_step=STEPS, window=asdict(final_cursor)))
                del parts
                gc.collect()
                torch.cuda.empty_cache()
                resumed = setup()
                restored_cursor = restore_checkpoint(downloaded, **resumed)
                assert restored_cursor == dict(next_step=CUT, window=asdict(cursor))
                restored_state = read_checkpoint(downloaded)
                for key in resumed:
                    diagnostic = compare(restored_state[key], resumed[key].state_dict(), 'at_restore/'+key)
                    assert diagnostic['max_abs_error'] == 0, key
                assert torch.equal(restored_state['rng_cpu'], torch.get_rng_state())
                assert all(torch.equal(device_state[0],runtime_state) for device_state,runtime_state in zip(restored_state['rng_cuda'],torch.cuda.get_rng_state_all()))
                del restored_state
                print('RESTORE_STATE_EXACT',flush=True)
                torch.cuda.reset_peak_memory_stats()
                replay, replay_cursor = run(resumed, reader, Cursor(**restored_cursor['window']), CUT, STEPS, monitor, 'replay')
                for left, right in zip(continuous,replay):
                    assert all(left[k] == right[k] for k in left if k != 'loss')
                    assert np.isclose(left['loss'],right['loss'],atol=LOSS_ATOL,rtol=LOSS_RTOL)
                assert final_cursor == replay_cursor
                final = read_checkpoint(final_root)
                checks = {key:compare(final[key], resumed[key].state_dict(), key) for key in resumed}
                assert torch.equal(final['rng_cpu'],torch.get_rng_state())
                assert all(torch.equal(left[0],right) for left,right in zip(final['rng_cuda'],torch.cuda.get_rng_state_all()))
                assert resumed['model'].tok_emb.weight is resumed['model'].lm_head.weight
                result = dict(status='PASS',scope='synthetic CUDA checkpoint and local filesystem round-trip, no real corpus',
                    gpu=torch.cuda.get_device_name(0), torch=str(torch.__version__), cuda=torch.version.cuda,
                    batch=BATCH,context=WIDTH,microbatch=MICRO,steps=STEPS,checkpoint_after=CUT,
                    backend='efficient',precision='fp16_amp',
                    deterministic_algorithms=True,cublas_workspace_config=os.environ['CUBLAS_WORKSPACE_CONFIG'],
                    tolerances=dict(loss_atol=LOSS_ATOL,loss_rtol=LOSS_RTOL,state_atol=STATE_ATOL,state_rtol=STATE_RTOL),
                    shard_sha256=shard_hash,roundtrip_directory=str(remote),checkpoint_files=local_hashes,
                    roundtrip_hashes_equal=True,final_state_checks=checks,
                    cpu_cuda_rng_exact=True,tied_weights_preserved=True,
                    max_loss_abs_error=max(abs(a['loss']-b['loss']) for a,b in zip(continuous,replay)),
                    skipped_steps=sum(row['skipped'] for row in prefix+continuous),
                    prefix=prefix,continuous=continuous,replayed=replay,
                    peak_vram_resume_bytes=torch.cuda.max_memory_allocated())
    finally:
        monitor.stop_background()
    result['ram'] = asdict(monitor.evaluate())
    assert result['ram']['passed']
    output.write_text(json.dumps(result,indent=2),encoding='utf-8')
    shutil.copy2(output,remote/'resume-result.json')
    assert digest(output) == digest(remote/'resume-result.json')
    print('RTX4090_SYNTHETIC_PASS',json.dumps({k:v for k,v in result.items() if k not in {'prefix','continuous','replayed'}},indent=2),flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--roundtrip-root',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--log-file',type=Path,required=True,
                        help='New file for a timestamped full stdout/stderr training log.')
    args = parser.parse_args()
    args.log_file.parent.mkdir(parents=True,exist_ok=True)
    original_stdout, original_stderr = sys.stdout, sys.stderr
    with args.log_file.open('x',encoding='utf-8',buffering=1) as log:
        sys.stdout, sys.stderr = TeeStream(original_stdout,log), TeeStream(original_stderr,log)
        started = datetime.now(timezone.utc)
        status = 'FAIL'
        print('RUN_START '+json.dumps({
            'started_utc':started.isoformat(), 'argv':sys.argv,
            'python':sys.version, 'torch':torch.__version__,
            'cuda_runtime':torch.version.cuda,
            'cuda_available':torch.cuda.is_available(),
            'gpu':torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
            'gpu_capability':torch.cuda.get_device_capability(0) if torch.cuda.is_available() else None,
            'steps':STEPS,'checkpoint_cut':CUT,'batch':BATCH,
            'context':WIDTH,'microbatch':MICRO,'data':'synthetic only',
            'output':str(args.output),'roundtrip_root':str(args.roundtrip_root),
            'log_file':str(args.log_file)},default=str,sort_keys=True),flush=True)
        try:
            if args.output.exists():
                raise FileExistsError(args.output)
            main(args.roundtrip_root,args.output)
            status = 'PASS'
        except BaseException:
            traceback.print_exc()
            raise
        finally:
            ended = datetime.now(timezone.utc)
            print('RUN_END '+json.dumps({'status':status,'ended_utc':ended.isoformat(),
                  'duration_seconds':(ended-started).total_seconds()},sort_keys=True),flush=True)
            sys.stdout, sys.stderr = original_stdout, original_stderr
