"""Acquire a fixed Portuguese Wikipedia source shard for corpus review."""
import argparse, hashlib, json, unicodedata, urllib.request
from datetime import datetime, timezone
from pathlib import Path
REVISION='b04c8d1ceb2f5cd4588862100d08de323dccfbaa'
FILE='20231101.pt/train-00000-of-00006.parquet'
URL=f'https://huggingface.co/datasets/wikimedia/wikipedia/resolve/{REVISION}/{FILE}'

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--documents',type=int,default=2000)
    a=p.parse_args()
    if a.documents<30: p.error('at least 30 documents required')
    a.output.mkdir(parents=True,exist_ok=False)
    import pyarrow.parquet as pq
    source=a.output/'source.parquet'
    digest=hashlib.sha256()
    with urllib.request.urlopen(URL,timeout=120) as response, source.open('xb') as out:
        while block:=response.read(1024*1024):
            out.write(block); digest.update(block)
    seen=set(); count=0; counts=dict(train=0,val=0,test=0)
    with (a.output/'documents.jsonl').open('x',encoding='utf-8') as output:
        for batch in pq.ParquetFile(source).iter_batches(batch_size=256):
            for row in batch.to_pylist():
                text=unicodedata.normalize('NFC',row['text']).strip()
                if len(text)<1024: continue
                sha=hashlib.sha256(text.encode()).hexdigest()
                if sha in seen: continue
                seen.add(sha)
                bucket=int(hashlib.sha256(str(row['id']).encode()).hexdigest(),16)%100
                split='test' if bucket<5 else 'val' if bucket<10 else 'train'
                counts[split]+=1
                record=dict(item_id=str(row['id']),title=row['title'],url=row['url'],text=text,
                            sha256=sha,split=split,pii_audit_status='PENDING',license_review='PENDING')
                output.write(json.dumps(record,ensure_ascii=False)+'\n'); count+=1
                if count>=a.documents: break
            if count>=a.documents: break
    manifest=dict(source_url=URL,revision=REVISION,source_sha256=digest.hexdigest(),
        acquired_utc=datetime.now(timezone.utc).isoformat(),documents=count,splits=counts,
        dataset_card=f'https://huggingface.co/datasets/wikimedia/wikipedia/blob/{REVISION}/README.md',
        status='STAGED_FOR_REVIEW_NOT_APPROVED_FOR_TRAINING')
    (a.output/'acquisition.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print(json.dumps(manifest),flush=True)
if __name__=='__main__': main()
