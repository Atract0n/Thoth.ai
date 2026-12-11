"""Continuous CUDA training on verified prepared byte shards; resume automatically."""
import argparse, json, signal, sys, time, shutil, math
from pathlib import Path
from dataclasses import asdict
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'02_NEURAL_MODEL/src'),str(ROOT/'06_TRAINING/scripts')]
import torch
from prepare_shards import PreparedShards
from cpu_checkpoint import save_checkpoint, restore_checkpoint, read_checkpoint, POINTER
from thoth_neural.config import a_nano_byte_config
from thoth_neural.model import ThothGPTModern
from token_shard import Cursor, TokenShard
from metrics import RamMonitor
from remote_backup import backup_checkpoint


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--experimental-byte-corpus',action='store_true',help='Use a provenance-recorded corpus with limited automated screening')
    p.add_argument('--backup-every-seconds',type=int,default=1800,help='Off-instance backup interval; initial and clean-stop backups are mandatory')
    p.add_argument('--backup-remote',required=True,help='Configured rclone remote folder outside GPU')
    p.add_argument('--continue-from',type=Path,help='Explicitly transfer existing weights and optimizer to a new corpus in a new run directory')
    p.add_argument('--dataset',type=Path,required=True)
    p.add_argument('--dataset-sha256',required=True)
    p.add_argument('--run-dir',type=Path,required=True)
    p.add_argument('--checkpoint-every',type=int,default=100)
    p.add_argument('--validation-batches',type=int,default=0,help='0 evaluates the full validation split')
    p.add_argument('--eval-every',type=int,default=100)
    p.add_argument('--max-steps',type=int,default=0,help='0 continues until stopped')
    a=p.parse_args()
    if a.checkpoint_every<1 or a.eval_every<1 or a.max_steps<0 or a.validation_batches<0 or a.backup_every_seconds<1: p.error('invalid step count')
    if a.experimental_byte_corpus:
        import hashlib
        payload=(a.dataset/'experimental.json').read_bytes()
        if hashlib.sha256(payload).hexdigest()!=a.dataset_sha256: raise ValueError('dataset hash mismatch')
        manifest=json.loads(payload)
        if manifest['format']!='thoth.experimental.byte.v1': raise ValueError('invalid dataset format')
        class ByteCorpus:
            def open_split(self,split,variant,*,width):
                if variant!='byte' or split not in {'train','val'}: raise ValueError('invalid split')
                return TokenShard(a.dataset/split,manifest['shards'][split],width=width)
        prepared=ByteCorpus()
    else:
        prepared=PreparedShards.load(a.dataset,a.dataset_sha256)
    if not torch.cuda.is_available(): raise RuntimeError('CUDA required')
    import subprocess
    subprocess.run(['rclone','lsf',a.backup_remote],check=True,timeout=60,stdout=subprocess.DEVNULL)
    if a.continue_from and (a.run_dir/'checkpoints'/POINTER).exists():
        raise ValueError('continue-from requires a new run directory; resume existing runs without it')
    a.run_dir.mkdir(parents=True,exist_ok=True)
    import fcntl
    lock=(a.run_dir/'train.lock').open('w')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    log=(a.run_dir/'train.jsonl').open('a',buffering=1)
    def emit(event,**fields):
        row=json.dumps(dict(time_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),event=event,**fields))
        log.write(row+'\n'); print(row,flush=True)
    stop=False
    def request_stop(*_):
        nonlocal stop
        stop=True
    signal.signal(signal.SIGTERM,request_stop); signal.signal(signal.SIGINT,request_stop)
    monitor=RamMonitor()
    monitor.precheck()
    monitor.start_background()
    torch.manual_seed(42)
    try:
        model=ThothGPTModern(a_nano_byte_config(seed=42)).cuda()
        optimizer=torch.optim.AdamW(model.parameters(),lr=3e-4)
        scheduler=torch.optim.lr_scheduler.LambdaLR(optimizer,lambda _:1.0)
        scaler=torch.amp.GradScaler('cuda')
        parts=dict(model=model,optimizer=optimizer,scheduler=scheduler,scaler=scaler)
        checkpoints=a.run_dir/'checkpoints'
        last_remote_backup=None
        def checkpoint(progress,force_remote=False):
            nonlocal last_remote_backup
            save_checkpoint(checkpoints,**parts,cursor=progress)
            if force_remote or last_remote_backup is None or time.monotonic()-last_remote_backup>=a.backup_every_seconds:
                emit('REMOTE_BACKUP_START',step=progress['step'])
                emit('REMOTE_BACKUP_VERIFIED',step=progress['step'],**backup_checkpoint(checkpoints,a.backup_remote))
                last_remote_backup=time.monotonic()
            current=json.loads((checkpoints/POINTER).read_text())['generation']
            generations=sorted(checkpoints.glob('generation-*'),key=lambda p:p.stat().st_mtime,reverse=True)
            keep={current,*(p.name for p in generations[:2])}
            if (checkpoints/'BEST.json').exists():
                keep.add(json.loads((checkpoints/'BEST.json').read_text())['generation'])
            for generation in generations:
                if generation.name not in keep and generation.is_dir() and not generation.is_symlink():
                    shutil.rmtree(generation)
    
        def evaluate():
            model.eval()
            total=0.0; tokens=0; byte_count=0
            with prepared.open_split('val','byte',width=512) as val, torch.no_grad():
                for index,(batch,_) in enumerate(val.batches_from(val.cursor(),batch_size=8)):
                    if a.validation_batches and index>=a.validation_batches: break
                    monitor.check_cooperative_abort(checkpoint='before_batch')
                    x=torch.from_numpy(batch.inputs).cuda(); y=torch.from_numpy(batch.labels).cuda()
                    mask=torch.from_numpy(batch.loss_mask).cuda()
                    with torch.autocast('cuda',dtype=torch.float16):
                        logits,_=model(x,sdpa_backend='efficient')
                        loss=torch.nn.functional.cross_entropy(logits[mask],y[mask],reduction='sum')
                    total+=loss.item(); tokens+=int(mask.sum()); byte_count+=int((mask & (y>=4)).sum())
            if not tokens: raise ValueError('empty validation split')
            emit('VALIDATION',step=progress['step'],loss=total/tokens,bpb=total/byte_count/math.log(2) if byte_count else None,tokens=tokens,bytes=byte_count,full_split=a.validation_batches==0)
            score=total/tokens
            if not math.isfinite(score): raise RuntimeError('nonfinite validation loss')
            if a.validation_batches==0 and score<progress.get('best_validation_loss',float('inf')):
                progress['best_validation_loss']=score
                progress['best_validation_step']=progress['step']
                generation=save_checkpoint(checkpoints,**parts,cursor=progress)
                best=dict(generation=generation,step=progress['step'],loss=score,dataset=a.dataset_sha256)
                pending=checkpoints/'BEST.pending.json'
                pending.write_text(json.dumps(best),encoding='utf-8')
                pending.replace(checkpoints/'BEST.json')
                emit('BEST_CHECKPOINT',**best)
            model.train()
    
        with prepared.open_split('train','byte',width=512) as reader:
            if not len(reader): raise ValueError('empty training shard')
            progress=dict(step=0,epoch=0,window=asdict(reader.cursor()),dataset=a.dataset_sha256)
            if (checkpoints/POINTER).exists():
                saved=read_checkpoint(checkpoints)
                if saved['cursor']['dataset']!=a.dataset_sha256: raise ValueError('resume dataset differs')
                del saved
                progress=restore_checkpoint(checkpoints,**parts)
            if a.continue_from:
                previous=restore_checkpoint(a.continue_from,**parts)
                progress.update(step=previous['step'],epoch=0,window=asdict(reader.cursor()),
                    previous_dataset=previous.get('dataset'),previous_step=previous['step'])
                emit('CORPUS_TRANSITION',from_checkpoint=str(a.continue_from),
                     previous_dataset=previous.get('dataset'),dataset=a.dataset_sha256,
                     preserved_optimizer=True,step=progress['step'])
            cursor=Cursor(**progress['window'])
            if not (checkpoints/POINTER).exists(): checkpoint(progress)
            emit('START',experimental_byte_corpus=a.experimental_byte_corpus,step=progress['step'],dataset=a.dataset_sha256,gpu=torch.cuda.get_device_name(0))
            try:
                while not stop and (not a.max_steps or progress['step']<a.max_steps):
                    if cursor.next_window==len(reader):
                        cursor=reader.cursor(); progress['epoch']+=1
                    batch,after=next(reader.batches_from(cursor,batch_size=8))
                    monitor.check_cooperative_abort(checkpoint='before_batch')
                    x=torch.from_numpy(batch.inputs).cuda(); y=torch.from_numpy(batch.labels).cuda()
                    mask=torch.from_numpy(batch.loss_mask).cuda()
                    optimizer.zero_grad(set_to_none=True)
                    model.train()
                    with torch.autocast('cuda',dtype=torch.float16):
                        logits,_=model(x,sdpa_backend='efficient')
                        loss=torch.nn.functional.cross_entropy(logits[mask],y[mask])
                    if not torch.isfinite(loss): raise RuntimeError('nonfinite loss')
                    scaler.scale(loss).backward(); scaler.unscale_(optimizer)
                    torch.nn.utils.clip_grad_norm_(model.parameters(),1.0,error_if_nonfinite=True)
                    monitor.check_cooperative_abort(checkpoint='before_optimizer')
                    scale_before=scaler.get_scale()
                    scaler.step(optimizer); scaler.update()
                    skipped=scaler.get_scale()<scale_before
                    if not skipped: scheduler.step()
                    cursor=after; progress.update(step=progress['step']+1,window=asdict(cursor))
                    emit('TRAIN_STEP',step=progress['step'],epoch=progress['epoch'],loss=loss.item(),bpb=loss.item()*int(mask.sum())/max(1,int((mask & (y>=4)).sum()))/math.log(2),optimizer_step_applied=not skipped,lr=optimizer.param_groups[0]['lr'],grad_scale=scaler.get_scale())
                    if progress['step']%a.eval_every==0:
                        evaluate()
                    if progress['step']%a.checkpoint_every==0:
                        checkpoint(progress)
                        emit('CHECKPOINT',step=progress['step'])
                checkpoint(progress,force_remote=True)
                emit('STOP',step=progress['step'])
            except BaseException as exc:
                emit('FAIL',error=repr(exc)); raise
    finally:
        monitor.stop_background()
        emit('RAM_REPORT',**asdict(monitor.evaluate()))

if __name__=='__main__': main()
