"""Synchronous off-instance checkpoint backup, verified by downloading the archive."""
import hashlib,json,subprocess,tempfile,zipfile
from pathlib import Path

def backup_checkpoint(root,remote):
    root=Path(root)
    pointer=json.loads((root/'LATEST.json').read_text())
    generation=pointer['generation']
    directory=(root/generation).resolve()
    if directory.parent!=root.resolve() or not generation.startswith('generation-'): raise ValueError('invalid generation')
    def sha(p):
        with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
    manifest=directory/'manifest.json'
    if sha(manifest)!=pointer['manifest_sha256']: raise ValueError('invalid manifest')
    for name,digest in json.loads(manifest.read_text())['files'].items():
        if name not in {'state.json','state.safetensors'} or sha(directory/name)!=digest:raise ValueError('checkpoint hash mismatch')
    with tempfile.TemporaryDirectory() as temp:
        temp=Path(temp);archive=temp/(generation+'.zip')
        with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_STORED) as z:
            z.writestr('LATEST.json',json.dumps(pointer))
            for name in ('manifest.json','state.json','state.safetensors'):z.write(directory/name,generation+'/'+name)
        digest=sha(archive); destination=remote.rstrip('/')+'/'+archive.name
        def copy(src,dst):subprocess.run(['rclone','copyto',str(src),str(dst),'--retries','3','--contimeout','20s','--timeout','120s'],check=True,timeout=900)
        copy(archive,destination)
        downloaded=temp/'verified.zip';copy(destination,downloaded)
        if sha(downloaded)!=digest:raise RuntimeError('remote backup verification failed')
        receipt=dict(generation=generation,archive=destination,sha256=digest,verified_by='remote download SHA256')
        record=temp/'LATEST_BACKUP.json';record.write_text(json.dumps(receipt),encoding='utf-8')
        copy(record,remote.rstrip('/')+'/LATEST_BACKUP.json')
        return receipt
