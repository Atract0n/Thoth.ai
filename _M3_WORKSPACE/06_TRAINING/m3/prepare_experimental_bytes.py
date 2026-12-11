"""Build experimental byte shards with provenance and limited automated screening."""
import argparse,hashlib,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'02_NEURAL_MODEL/src'))
from token_shard import write_shard,TokenShard
from thoth_neural.tokenizer import ByteTokenizer
from corpus_manifest import _validate_split_isolation
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
a=p.parse_args()
acquisition=json.loads((a.source/'acquisition.json').read_text())
rows=[json.loads(x) for x in (a.source/'documents.jsonl').read_text(encoding='utf-8').splitlines()]
kept=[];excluded=[];seen=set()
for row in rows:
    text=row['text'];digest=hashlib.sha256(text.encode()).hexdigest()
    if digest!=row['sha256']: raise ValueError('document hash mismatch')
    normalized=hashlib.sha256(' '.join(text.split()).encode()).hexdigest()
    flagged=re.search(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|\b\d{3}\.\d{3}\.\d{3}-\d{2}\b|\+55\s*\(?\d{2}\)?\s*\d{4,5}[- ]?\d{4}',text)
    if flagged or normalized in seen: excluded.append(row['item_id']);continue
    seen.add(normalized);kept.append(row)
_validate_split_isolation([dict(item_id=x['item_id'],split=x['split']) for x in kept],{x['item_id']:x['text'].encode() for x in kept})
a.output.mkdir(parents=True,exist_ok=False)
t=ByteTokenizer();shards={}
for split in ('train','val'):
    docs=[x for x in kept if x['split']==split]
    if not docs: raise ValueError('empty split')
    shards[split]=write_shard(a.output/split,([1,*t.encode(x['text'])] for x in docs),vocabulary_size=260)
    with TokenShard(a.output/split,shards[split],width=512) as reader:
        print(json.dumps(dict(event='SHARD',split=split,documents=len(docs),windows=len(reader))),flush=True)
manifest=dict(format='thoth.experimental.byte.v1',shards=shards,source=acquisition,excluded=excluded,
    review_scope='Automated email/CPF/phone screening and exact cross-split 5gram similarity checks; not comprehensive manual content review',
    attribution=[dict(id=x['item_id'],title=x['title'],url=x['url'],split=x['split']) for x in kept],
    license_evidence='https://huggingface.co/datasets/wikimedia/wikipedia/blob/b04c8d1ceb2f5cd4588862100d08de323dccfbaa/README.md')
payload=json.dumps(manifest,ensure_ascii=False,sort_keys=True).encode()
(a.output/'experimental.json').write_bytes(payload)
print(json.dumps(dict(event='READY',sha256=hashlib.sha256(payload).hexdigest())),flush=True)
