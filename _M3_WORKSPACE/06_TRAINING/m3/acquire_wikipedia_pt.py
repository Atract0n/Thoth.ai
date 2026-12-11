"""Acquire pinned Portuguese Wikipedia shards; document cap is opt-in."""
import argparse,hashlib,json,unicodedata,urllib.request
from datetime import datetime,timezone
from pathlib import Path
REVISION='b04c8d1ceb2f5cd4588862100d08de323dccfbaa'

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--output',type=Path,required=True)
 p.add_argument('--documents',type=int,default=0,help='0 reads all selected source shards; positive value is an explicit sample cap')
 p.add_argument('--shards',type=int,default=6,choices=range(1,7))
 a=p.parse_args()
 if a.documents<0:p.error('documents must be nonnegative')
 a.output.mkdir(parents=True,exist_ok=False)
 import pyarrow.parquet as pq
 seen=set();count=0;counts=dict(train=0,val=0,test=0);sources=[]
 with (a.output/'documents.jsonl').open('x',encoding='utf-8') as output:
  for index in range(a.shards):
   filename=f'20231101.pt/train-{index:05d}-of-00006.parquet'
   url=f'https://huggingface.co/datasets/wikimedia/wikipedia/resolve/{REVISION}/{filename}'
   source=a.output/f'source-{index:05d}.parquet';digest=hashlib.sha256()
   print(json.dumps(dict(event='DOWNLOAD_START',source=url)),flush=True)
   with urllib.request.urlopen(url,timeout=120) as response,source.open('xb') as out:
    while block:=response.read(1024*1024):out.write(block);digest.update(block)
   sources.append(dict(url=url,sha256=digest.hexdigest()))
   for batch in pq.ParquetFile(source).iter_batches(batch_size=256):
    for row in batch.to_pylist():
     text=unicodedata.normalize('NFC',row['text']).strip()
     if len(text)<1024:continue
     sha=hashlib.sha256(text.encode()).hexdigest()
     if sha in seen:continue
     seen.add(sha)
     bucket=int(hashlib.sha256(str(row['id']).encode()).hexdigest(),16)%100
     split='test' if bucket<5 else 'val' if bucket<10 else 'train';counts[split]+=1
     record=dict(item_id=str(row['id']),title=row['title'],url=row['url'],text=text,sha256=sha,split=split,pii_audit_status='PENDING',license_review='PENDING')
     output.write(json.dumps(record,ensure_ascii=False)+'\n');count+=1
     if a.documents and count>=a.documents:break
    if a.documents and count>=a.documents:break
   print(json.dumps(dict(event='SHARD_ACQUIRED',source_index=index,documents=count)),flush=True)
   if a.documents and count>=a.documents:break
 manifest=dict(revision=REVISION,sources=sources,source_url=sources[0]['url'],source_sha256=sources[0]['sha256'],acquired_utc=datetime.now(timezone.utc).isoformat(),documents=count,splits=counts,document_cap=a.documents,source_shards_requested=a.shards,dataset_card=f'https://huggingface.co/datasets/wikimedia/wikipedia/blob/{REVISION}/README.md',status='STAGED_FOR_REVIEW_NOT_APPROVED_FOR_TRAINING')
 (a.output/'acquisition.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
 print(json.dumps(manifest),flush=True)
if __name__=='__main__':main()
