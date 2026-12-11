#!/usr/bin/env bash
# Run on the GPU host: bash .../restart_continuous.sh
set -euo pipefail
REPO="$HOME/thoth-ai"
RUN="$HOME/thoth-continuous"
DATA="$HOME/thoth-corpus-byte"
PY=/home/ubuntu/venvs/thoth-m3-4090/bin/python
: "${THOTH_BACKUP_REMOTE:?Configure THOTH_BACKUP_REMOTE to an rclone remote folder first}"
rclone lsf "$THOTH_BACKUP_REMOTE" >/dev/null
mkdir -p "$RUN"
exec > >(tee -a "$RUN/restart-$(date -u +%Y%m%dT%H%M%SZ).log") 2>&1
# Hold a distinct administration lock while stopping and starting the trainer.
exec 9>"$RUN/restart.lock"
flock -n 9 || { echo 'Another restart is active'; exit 1; }
"$PY" - "$RUN" <<'PY'
import pathlib,sys,os,signal,time
run=sys.argv[1]; matches=[]
for proc in pathlib.Path('/proc').iterdir():
    if not proc.name.isdigit(): continue
    try: args=(proc/'cmdline').read_bytes().split(b'\0')
    except (OSError,PermissionError): continue
    if not any(a.endswith(b'/train_continuous.py') or a==b'train_continuous.py' for a in args): continue
    if b'--run-dir' not in args: continue
    index=args.index(b'--run-dir')
    if index+1<len(args) and os.fsdecode(args[index+1])==run: matches.append(int(proc.name))
if len(matches)>1: raise RuntimeError('Multiple matching trainers: refusing automatic restart')
for pid in matches:
    print('Requesting checkpoint and stop:',pid,flush=True); os.kill(pid,signal.SIGTERM)
    for _ in range(240):
        try: os.kill(pid,0)
        except ProcessLookupError: break
        time.sleep(.5)
    else: raise RuntimeError('Trainer did not exit; not forcing termination')
PY
if [ -f "$RUN/checkpoints/LATEST.json" ]; then
  BACKUP="$RUN/checkpoint-backup-$(date -u +%Y%m%dT%H%M%SZ)"
  mkdir "$BACKUP"
  cp -a "$RUN/checkpoints/." "$BACKUP/"
  echo "Checkpoint backup: $BACKUP"
fi
cd "$REPO"
git pull --ff-only origin main
SHA=$(sha256sum "$DATA/experimental.json" | cut -d ' ' -f1)
cd _M3_WORKSPACE
nohup "$PY" -u 06_TRAINING/m3/train_continuous.py \
  --backup-every-seconds 1800 --backup-remote "$THOTH_BACKUP_REMOTE" --experimental-byte-corpus --dataset "$DATA" --dataset-sha256 "$SHA" \
  --run-dir "$RUN" --checkpoint-every 100 --eval-every 100 --max-steps 0 \
  >> "$RUN/console.log" 2>&1 < /dev/null 9>&- &
PID=$!
echo "$PID" > "$RUN/pid"
sleep 3
kill -0 "$PID" || { tail -n 40 "$RUN/console.log"; exit 1; }
echo "Trainer process alive: $PID; verify advancing TRAIN_STEP in $RUN/train.jsonl"
tail -n 5 "$RUN/console.log"
