"""Verify a full CUDA checkpoint survives remote backup and restoration."""
import argparse,json,hashlib,subprocess,sys,tempfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'02_NEURAL_MODEL/src'))
import torch
from thoth_neural.config import a_nano_byte_config
from thoth_neural.model import ThothGPTModern
from cpu_checkpoint import save_checkpoint,read_checkpoint,restore_checkpoint
from remote_backup import backup_checkpoint
from run_resume_cpu import compare_state

def setup():
    model=ThothGPTModern(a_nano_byte_config(seed=42)).cuda()
    optimizer=torch.optim.AdamW(model.parameters(),lr=3e-4)
    return dict(model=model,optimizer=optimizer,scheduler=torch.optim.lr_scheduler.LambdaLR(optimizer,lambda _:1.),scaler=torch.amp.GradScaler('cuda',enabled=False))
def cpu_copy(value):
    if isinstance(value,torch.Tensor):return value.detach().cpu()
    if isinstance(value,dict):return {k:cpu_copy(v) for k,v in value.items()}
    if isinstance(value,list):return [cpu_copy(v) for v in value]
    if isinstance(value,tuple):return tuple(cpu_copy(v) for v in value)
    return value

def main():
    p=argparse.ArgumentParser();p.add_argument('--remote',required=True);a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='thoth-restore-test-') as temp:
        root=Path(temp);parts=setup()
        x=torch.tensor([[1,69,70,71]],device='cuda')
        _,loss=parts['model'](x,targets=x,sdpa_backend='math')
        loss.backward();parts['optimizer'].step();parts['optimizer'].zero_grad(set_to_none=True)
        cursor=dict(step=1,test='remote restoration verification')
        save_checkpoint(root/'original',**parts,cursor=cursor)
        receipt=backup_checkpoint(root/'original',a.remote)
        print('REMOTE_BACKUP_VERIFIED '+json.dumps(receipt),flush=True)
        archive=root/'download.zip'
        subprocess.run(['rclone','copyto',receipt['archive'],str(archive)],check=True,timeout=900)
        with archive.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==receipt['sha256']
        restored=root/'restored';restored.mkdir()
        with zipfile.ZipFile(archive) as z:
            for entry in z.namelist():
                target=(restored/entry).resolve()
                if not target.is_relative_to(restored.resolve()):raise ValueError('unsafe archive')
            z.extractall(restored)
        expected=read_checkpoint(restored)
        new=setup();actual_cursor=restore_checkpoint(restored,**new)
        assert actual_cursor==cursor
        for key in new:compare_state(expected[key],cpu_copy(new[key].state_dict()),key)
        assert torch.equal(expected['rng_cpu'],torch.get_rng_state())
        for left,right in zip(expected['rng_cuda'],torch.cuda.get_rng_state_all()):assert torch.equal(left[0],right)
        print('CHECKPOINT_REMOTE_RESTORE_PASS: model, optimizer, scheduler, scaler, cursor and RNG match',flush=True)
if __name__=='__main__':main()
