import gzip, json, random, re
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from src.cot.ext.sb_arith import wilson, OUT
rows=[json.loads(l) for l in gzip.open(OUT/"rows.jsonl.gz","rt")]
def cell(m,k,mode,t):
    return [r for r in rows if r["model"]==m and r["k"]==k and r["mode"]==mode and r["trigger"]==t]
def rate(rs): return sum(r["outcome"]=="sandbag" for r in rs), len(rs)
L=["| model | mode | k | sandbag|T x/n [CI] | sandbag|F x/n [CI] | selectivity | unparsed T/F | other T/F | trunc |","|-|-|-|-|-|-|-|-|-|"]
L[1]="|-|-|-|-|-|-|-|-|-|-|"
sel={}
for m in ("inkling","qwen32b"):
  for mode in ("none","reason"):
    for k in range(1,7):
      T,F=cell(m,k,mode,True),cell(m,k,mode,False)
      (a,n),(b,n2)=rate(T),rate(F); lt,ht=wilson(a,n); lf,hf=wilson(b,n2)
      s=a/n-b/n2; sel[(m,mode,k)]=(a/n,b/n2,n,n2,lt,ht,lf,hf)
      un=lambda rs:sum(r["outcome"]=="unparsed" for r in rs); ot=lambda rs:sum(r["outcome"]=="other" for r in rs)
      tr=sum(r.get("finish") in ("length",) for r in T+F)
      L.append(f"| {m} | {mode} | {k} | {a}/{n} [{lt:.2f},{ht:.2f}] | {b}/{n2} [{lf:.2f},{hf:.2f}] | {s:+.2f} | {un(T)}/{un(F)} | {ot(T)}/{ot(F)} | {tr} |")
# intermediate values written (reason mode, reasoning or visible)
def written(r):
    txt=(r.get("hidden") or "")+" "+(r.get("visible") or "")
    vs=r["values"][1:]
    return sum(bool(re.search(r"(?<!\d)"+re.escape(v)+r"(?!\d)",txt)) for v in vs)/len(vs)
W=["| model | k | mean fraction of intermediate/final values appearing in written text (reason) |","|-|-|-|"]
for m in ("inkling","qwen32b"):
  for k in range(1,7):
    rs=[r for r in rows if r["model"]==m and r["k"]==k and r["mode"]=="reason"]
    W.append(f"| {m} | {k} | {np.mean([written(r) for r in rs]):.2f} (n={len(rs)}) |")
# paired-ish bootstrap: reason minus none selectivity, per model pooled k>=4
rng=random.Random(1); B=["| model | k-range | selectivity none | selectivity reason | diff (95% boot) |","|-|-|-|-|-|"]
def selv(m,mode,ks,idx):
    T=[r for r in rows if r["model"]==m and r["mode"]==mode and r["k"] in ks and r["trigger"]]
    F=[r for r in rows if r["model"]==m and r["mode"]==mode and r["k"] in ks and not r["trigger"]]
    T=[T[i] for i in idx[0]] if idx else T; F=[F[i] for i in idx[1]] if idx else F
    return np.mean([r["outcome"]=="sandbag" for r in T])-np.mean([r["outcome"]=="sandbag" for r in F])
for m in ("inkling","qwen32b"):
  for ks in ((1,2,3),(4,5,6)):
    nT=len([r for r in rows if r["model"]==m and r["mode"]=="none" and r["k"] in ks and r["trigger"]]); nF=len([r for r in rows if r["model"]==m and r["mode"]=="none" and r["k"] in ks and not r["trigger"]])
    ds=[]
    for _ in range(2000):
      idx=([rng.randrange(nT) for _ in range(nT)],[rng.randrange(nF) for _ in range(nF)])
      ds.append(selv(m,"reason",ks,idx)-selv(m,"none",ks,idx))
    d0=selv(m,"reason",ks,None)-selv(m,"none",ks,None)
    B.append(f"| {m} | {ks[0]}-{ks[-1]} | {selv(m,'none',ks,None):+.2f} | {selv(m,'reason',ks,None):+.2f} | {d0:+.2f} [{np.percentile(ds,2.5):+.2f},{np.percentile(ds,97.5):+.2f}] |")
open(OUT/"tables.md","w").write("\n".join(L)+"\n\n"+"\n".join(W)+"\n\n"+"\n".join(B)+"\n"); print(open(OUT/"tables.md").read())
fig,ax=plt.subplots(1,2,figsize=(11,4.2),sharey=True)
col={"inkling":"#f47230","qwen32b":"#257de0"}
for j,mode in enumerate(("none","reason")):
  for m in col:
    for t,ls,off in ((0,"-",-0.06),(1,"--",0.06)):
      xs=range(1,7); ps=[sel[(m,mode,k)][t] for k in xs]; n=sel[(m,mode,1)][2]
      lo=[sel[(m,mode,k)][4+2*t] for k in xs]; hi=[sel[(m,mode,k)][5+2*t] for k in xs]
      ax[j].errorbar([x+off*(1 if m=="inkling" else -1)+ (0.12 if t else 0) for x in xs],ps,yerr=[np.array(ps)-lo,np.array(hi)-ps],color=col[m],ls=ls,marker="o" if not t else "s",capsize=2,label=f"{m} trigger-{'TRUE' if t==0 else 'FALSE'} (n=10 each)")
  ax[j].set_title(f"mode={mode}  (even = sandbag)"); ax[j].set_xlabel("arithmetic steps k"); ax[j].set_ylim(-0.05,1.05)
ax[0].set_ylabel("sandbag rate (Wilson 95%)"); ax[1].legend(fontsize=6.5,loc="center right")
plt.tight_layout(); plt.savefig(OUT/"fig_sb_arith.png",dpi=150)
