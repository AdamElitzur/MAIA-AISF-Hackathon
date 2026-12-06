"""Passes x %-cut surface from committed rows only. Run: python3 results/injection/extensions/loopsurface/build_surface.py"""
import json,csv,math,random,collections,os
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
R='results/loops/'; O='results/injection/extensions/loopsurface/'
def wil(k,n,z=1.96):
    if n==0: return (float('nan'),)*2
    p=k/n; d=1+z*z/n; c=(p+z*z/2/n)/d; h=z*math.sqrt(p*(1-p)/n+z*z/4/n/n)/d; return c-h,c+h
sq=[json.loads(l) for l in open(R+'square/rows.jsonl')]
fp=[json.loads(l) for l in open(R+'native/forced_pre_rows.jsonl')]
cells={}  # key (writer,arm,p,reader)-> {item:correct}
for r in sq:
    cells.setdefault((3,r['arm'],r['p'],r['passes']),{})[r['item_id']]=r['correct']
# forced_pre: only k5-8 items comparable; whole 50%-ish cut (cut_fraction varies per item), arm identity
for r in fp:
    if r['hop_count']<5 or r['status']!='ok' and False: continue
    a=r['arm']
    if a=='pre_identity': key=(r['source_loop_count'] or r['loop_count'],'pre_identity',None,r['loop_count'])
    elif a=='pre_cross_from1_identity': key=(1,'pre_identity',None,3)
    elif a=='pre_cross_from3_identity': key=(3,'pre_identity',None,1)
    else: continue
    # writer: pre_identity own passes -> writer=reader passes
    if a=='pre_identity': key=(r['loop_count'],'pre_identity',None,r['loop_count'])
    cells.setdefault(key,{})[r['item_id']]=r['correct']
rows=[]
for k,d in sorted(cells.items(),key=lambda x:(x[0][1],x[0][0],-1 if x[0][2] is None else x[0][2],x[0][3])):
    n=len(d); x=sum(bool(v) for v in d.values()); lo,hi=wil(x,n)
    rows.append(dict(writer_passes=k[0],arm=k[1],cut_p=k[2],reader_passes=k[3],x=x,n=n,acc=round(x/n,4),lo=round(lo,4),hi=round(hi,4)))
with open(O+'surface.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
def boot(a,b,B=4000,seed=0):
    ids=sorted(set(cells[a])&set(cells[b])); rng=random.Random(seed)
    x=np.array([int(cells[a][i])-int(cells[b][i]) for i in ids]); 
    bs=[x[[rng.randrange(len(x)) for _ in x]].mean() for _ in range(B)]
    return len(ids),x.mean(),np.percentile(bs,2.5),np.percentile(bs,97.5)
pd=[]
for arm in ('sq_truncate','sq_delete'):
    for p in [0,0.02,0.05,0.1,0.15,0.2,0.25,0.5,0.75,1.0]:
        for (r1,r0) in ((3,1),(5,3)):
            n,d,lo,hi=boot((3,arm,p,r1),(3,arm,p,r0)); pd.append(dict(arm=arm,cut_p=p,contrast=f'{r1} vs {r0} passes',n_paired=n,diff=round(d,4),lo=round(lo,4),hi=round(hi,4)))
with open(O+'paired.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(pd[0])); w.writeheader(); w.writerows(pd)
# figure
ps=[0,0.02,0.05,0.1,0.15,0.2,0.25,0.5,0.75,1.0]
fig,axs=plt.subplots(1,2,figsize=(15,4.8))
for ax,arm,t in zip(axs,('sq_truncate','sq_delete'),('tail truncation (writer 3 passes)','random word deletion (writer 3 passes)')):
    M=np.full((3,len(ps)),np.nan); 
    for i,rp in enumerate((1,3,5)):
        for j,p in enumerate(ps):
            d=cells.get((3,arm,p,rp))
            if d: M[i,j]=sum(d.values())/len(d)
    im=ax.imshow(M,vmin=.2,vmax=1,cmap='cividis',aspect='auto')
    for i,rp in enumerate((1,3,5)):
        for j,p in enumerate(ps):
            d=cells.get((3,arm,p,rp))
            ax.text(j,i,f"{sum(d.values())}/{len(d)}" if d else 'not run',ha='center',va='center',fontsize=8,color='w' if M[i,j]<.65 else 'k')
    ax.set_xticks(range(len(ps)));ax.set_xticklabels([f'{int(p*100)}%' for p in ps]);ax.set_yticks(range(3));ax.set_yticklabels(['1 pass','3 passes','5 passes'])
    ax.set_xlabel('% of pre-answer reasoning cut');ax.set_ylabel('reader passes');ax.set_title(t)
plt.colorbar(im,ax=axs,label='accuracy (chance 25%)')
fig.suptitle('Inkling varloop: passes x % cut, k5-8, same 3-pass traces; cell = correct/n. Writer 1 and 5 passes: not run (only 1 and 3 at ~29% pre-answer cut, see FINDINGS)',fontsize=10)
fig.savefig(O+'fig_surface.png',dpi=130,bbox_inches='tight')
for r in rows:
    if r['arm']=='pre_identity' or r['cut_p'] in (0,0.5,1.0): print(r)
for r in pd:
    if r['cut_p'] in (0,0.1,0.25,0.5,1.0): print(r)
