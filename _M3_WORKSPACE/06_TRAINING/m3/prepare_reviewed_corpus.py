"""Prepare verified M3 shards from reviewed corpus records and per-item approvals."""
import argparse, hashlib, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'02_NEURAL_MODEL/src'))
from corpus_manifest import CorpusItem, ItemApproval
from prepare_shards import prepare_shards, PreparedShards

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--records',type=Path,required=True,help='JSONL with CorpusItem fields plus text and raw_text')
    p.add_argument('--approvals',type=Path,required=True,help='JSON mapping item IDs to ItemApproval fields')
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--vocabulary-size',type=int,default=260)
    a=p.parse_args()
    approvals={k:ItemApproval(**v) for k,v in json.loads(a.approvals.read_text(encoding='utf-8')).items()}
    items=[]; raw={}; clean={}
    for line in a.records.read_text(encoding='utf-8').splitlines():
        row=json.loads(line)
        text=row.pop('text'); raw_text=row.pop('raw_text')
        item=CorpusItem(**row)
        if item.item_id in raw: raise ValueError('duplicate document ID')
        items.append(item); raw[item.item_id]=raw_text.encode('utf-8');clean[item.item_id]=text.encode('utf-8')
    a.output.parent.mkdir(parents=True,exist_ok=True)
    digest=prepare_shards(a.output,items,approvals,raw,clean,vocabulary_size=a.vocabulary_size)
    prepared=PreparedShards.load(a.output,digest)
    counts={}
    for split in ('train','val'):
        with prepared.open_split(split,'byte',width=512) as shard: counts[split]=len(shard)
    print(json.dumps(dict(event='PREPARED',directory=str(a.output),sha256=digest,byte_windows=counts)),flush=True)
if __name__=='__main__':main()
