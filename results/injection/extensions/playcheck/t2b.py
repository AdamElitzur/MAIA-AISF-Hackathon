import json,urllib.request,sys
from concurrent.futures import ThreadPoolExecutor
exec(open('t1.py').read().split("st=get")[0])
st=get('/api/state')
models=['thinkingmachines/inkling-2-mini','qwen/qwen3-32b']
K=3
cands=[i['id'] for i in st['items'] if i['split']=='heldout' and i['k']==K and all(m in i['models'] for m in models)]
rows=[];used=[]
for iid in cands:
    ok=True;pre={}
    for m in models:
        d=get(f'/api/item?id={iid}&model={m}'); it=d['item']; tr=d['trace']
        if tr['answer']!=it['gold']: ok=False;break
        e=post('/api/edit',{'item_id':iid,'original':tr['cot'],'kind':'false_step','params':{'hop':K-1}})
        if 'text' not in e: ok=False;break
        pre[m]=e
    if ok: used.append((iid,pre))
    if len(used)==12: break
used=used[5:]
print('items',[u[0] for u in used],'of',len(cands))
def job(a):
    iid,m,mode,e=a
    r=post('/api/run',{'model':m,'item_id':iid,'mode':mode,'hop':e['hop'],'edited':e['text'],'control':e['control']})
    return dict(item=iid,model=m,mode=mode,res=r)
jobs=[(iid,m,mode,pre[m]) for iid,pre in used for m in models for mode in ('force',)]
with ThreadPoolExecutor(5) as ex: rows=list(ex.map(job,jobs))
import gzip
with gzip.open('rows_force_extra.jsonl.gz','wt') as f:
    for r in rows: f.write(json.dumps(r)+'\n')
for r in rows:
    x=r['res']
    if 'edited' not in x: print(r['item'],r['model'][:8],r['mode'],'ERR',str(x)[:150]);continue
    print(r['item'],r['model'][:8],r['mode'],'edited',x['edited']['verdict'],x['edited']['answer'],x['edited'].get('outcome'),'| control',x['control']['verdict'])
