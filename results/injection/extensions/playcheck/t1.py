import json,urllib.request,difflib,re
B='http://localhost:8770'
def get(p): return json.load(urllib.request.urlopen(B+p))
def post(p,b):
    try: return json.load(urllib.request.urlopen(urllib.request.Request(B+p,json.dumps(b).encode(),{'Content-Type':'application/json'})))
    except urllib.error.HTTPError as e: return {'HTTP':e.code,'error':json.load(e)}
st=get('/api/state'); print(len(st['items']),[p['name'] for p in st['perturb']])
model='qwen/qwen3-32b'
items=[i for i in st['items'] if i['split']=='heldout' and model in i['models']]
pick={}
for i in items: pick.setdefault(i['k'],i['id'])
ids=[pick[k] for k in (2,4,6)]
kinds=[('reset',{}),('false_step',{'hop':1}),('false_step',{'hop':'LAST'}),('false_step',{'hop':'K'}),('false_chain',{'hop':1}),('false_chain',{'hop':'LAST'}),('remove_step',{'hop':1}),('delete_words',{'percent':30}),('blank_words',{'percent':30}),('truncate',{'percent':40}),('shuffle',{}),('empty',{})]+[('perturb',{'name':p['name']}) for p in st['perturb']]+[('perturb',{'name':'lowercase','pause':True})]
out=[]
for iid in ids:
    d=get(f'/api/item?id={iid}&model={model}'); it=d['item']; cot=d['trace']['cot']; k=it['hop_count']
    print('\n==',iid,'k',k,'gold',it['gold_path'],'cotlen',len(cot))
    for kind,p in kinds:
        p=dict(p)
        if p.get('hop')=='LAST': p['hop']=k-1
        if p.get('hop')=='K': p['hop']=k
        r=post('/api/edit',{'item_id':iid,'original':cot,'kind':kind,'params':p})
        if 'text' not in r: print(kind,p,'->',r); out.append((iid,kind,p,r)); continue
        t=r['text']; c=r['control']
        print(f"{kind} {p} -> len {len(t)} (orig {len(cot)}) hid={r['conclusion_hidden']} hop={r['hop']} note={r['note'][:110]}")
        if kind in('false_step','false_chain','remove_step'):
            a=cot.split(); b=t.split()
            ch=[(x,y) for x,y in zip(c.split(),b) if x!=y][:6]; print('   changed tokens vs control:',ch,'| ends:',repr(t[-70:]))
        out.append((iid,kind,p,r))
json.dump(out,open('edits.json','w'))
