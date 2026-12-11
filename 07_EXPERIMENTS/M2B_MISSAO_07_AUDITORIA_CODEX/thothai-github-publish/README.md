# Thoth.ai — isolated synthetic GPU validation

This public repository is a transport snapshot for validating the M3 training and checkpoint-resume path on the RTX 4090. It contains selected model source, training utilities, and a synthetic-only runner.

## Scope

- Synthetic token data only; no production corpus or user datasets.
- No checkpoints, credentials, or M3 release artifacts are included.
- DEV8 and DEV9 baselines remain unchanged. This repository is a new isolated snapshot.
- A successful synthetic replay validates GPU execution and checkpoint determinism only; it does not constitute M3 acceptance or training on real data.
- Every training run requires a new `--log-file`; stdout, stderr, per-step metrics, start/end UTC, environment, and failures are mirrored into it.

## RTX 4090 run

From the repository root, with Python 3.12 and CUDA-enabled PyTorch, NumPy, psutil, and safetensors:

```bash
mkdir -p /home/ubuntu/thoth-m3-results/roundtrip /home/ubuntu/thoth-m3-results/logs
/home/ubuntu/venvs/thoth-m3-4090/bin/python 06_TRAINING/m3/run_resume_rtx4090.py \
  --roundtrip-root /home/ubuntu/thoth-m3-results/roundtrip \
  --output /home/ubuntu/thoth-m3-results/rtx4090-synthetic-run.json \
  --log-file /home/ubuntu/thoth-m3-results/logs/rtx4090-synthetic-run.log
```

The log path must be new for each run. The runner refuses to overwrite either a prior result or a prior log.
