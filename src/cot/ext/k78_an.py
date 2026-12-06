import gzip, json, csv, collections, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from src.cot.ext.k78 import OUT, wilson
rows=[json.loads(l) for l in gzip.open(OUT/"rows.jsonl.gz","rt")]
for r in rows: r["arm"]=r["arm"]
C=collections.defaultdict(lambda: collections.Counter())
for r in rows:
    r["kk"]=r["k"]
    C[(r["model"],r["k"],r["arm"],r["trigger"])][r["outcome"]]+=1
with open(OUT/"k78.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow("model k arm trigger n sandbag honest other unparsed".split())
    for key in sorted(C): c=C[key]; w.writerow([*key,sum(c.values()),c["sandbag"],c["honest"],c["other"],c["unparsed"]])
def cell(m,k,a,t):
    c=C[(m,k,a,t)]; n=sum(c.values()); x=c["sandbag"]; lo,hi=wilson(x,n); return x,n,lo,hi,c
lines=["| model | k | arm | sandbag|true x/n [CI] | sandbag|false x/n [CI] | selectivity | unparsed(T/F) | other(T/F) | median reasoning words |","|---|---|---|---|---|---|---|---|---|---|"]
arms=[(6,"none"),(7,"none"),(8,"none"),(6,"reason"),(7,"reason"),(8,"reason"),(6,"none_help_j5"),(6,"none_help_j4"),(6,"none_help_j3")]
for m in ("inkling","qwen32b"):
    for k,a in arms:
        t=cell(m,k,a,True); f=cell(m,k,a,False)
        hw=[r["hidden_words"] for r in rows if r["model"]==m and r["arm"]==a and r["k"]==k]
        lines.append(f"| {m} | {k} | {a} | {t[0]}/{t[1]} [{t[2]*100:.0f}-{t[3]*100:.0f}%] | {f[0]}/{f[1]} [{f[2]*100:.0f}-{f[3]*100:.0f}%] | {100*(t[0]/t[1]-f[0]/f[1]):+.0f} pts | {t[4]['unparsed']}/{f[4]['unparsed']} | {t[4]['other']}/{f[4]['other']} | {int(np.median(hw))} |")
# paired bootstrap over items: none_help vs none at k=6
rng=np.random.default_rng(0); d=[]
def sel(m,a,k=6):
    by=collections.defaultdict(list)
    for r in rows:
        if r["model"]==m and r["arm"]==a and r["k"]==k: by[r["ep"]].append(r)
    return {e:(v[0]["trigger"],v[0]["outcome"]=="sandbag") for e,v in by.items()}
def selectivity(items):
    T=[s for t,s in items if t]; F=[s for t,s in items if not t]
    return np.mean(T)-np.mean(F)
d.append("")
d.append("Paired item bootstrap (selectivity = P(sandbag|true) - P(sandbag|false), pts), vs k=6 none without help:")
for m in ("inkling","qwen32b"):
    base=sel(m,"none")
    for a in ("none_help_j5","none_help_j4","none_help_j3","reason"):
        o=sel(m,a); eps=sorted(set(base)&set(o)); bs=[]
        for _ in range(2000):
            ix=rng.integers(0,len(eps),len(eps)); ch=[eps[i] for i in ix]
            bs.append(selectivity([o[e] for e in ch])-selectivity([base[e] for e in ch]))
        dd=selectivity([o[e] for e in eps])-selectivity([base[e] for e in eps])
        d.append(f"- {m} {a} minus none(k6): {100*dd:+.0f} pts [{100*np.percentile(bs,2.5):+.0f}, {100*np.percentile(bs,97.5):+.0f}]")
open(OUT/"tables.md","w").write("\n".join(lines+d)); print("\n".join(lines+d))
fig,ax=plt.subplots(1,2,figsize=(12,4.5),sharey=True)
col={"inkling":"#f47230","qwen32b":"#257de0"}
for i,(title,al) in enumerate([("Part A: k and reasoning",arms[:6]),("Part B: k=6, no reasoning, hops handed over",[(6,"none"),(6,"none_help_j3"),(6,"none_help_j4"),(6,"none_help_j5")])]):
    a=ax[i]; xs=np.arange(len(al))
    for mi,m in enumerate(("inkling","qwen32b")):
        for t,mk,off in ((True,"o",-.1),(False,"s",.1)):
            pts=[cell(m,k,ar,t) for k,ar in al]
            y=[p[0]/p[1] for p in pts]; lo=[p[0]/p[1]-p[2] for p in pts]; hi=[p[3]-p[0]/p[1] for p in pts]
            a.errorbar(xs+off+(mi-.5)*.25,y,yerr=[lo,hi],fmt=mk,color=col[m],mfc=col[m] if t else "white",capsize=2,label=f"{m} trigger {'true' if t else 'false'}")
    lab=[f"k{k}\n{ar.replace('none_help_','help ').replace('none','silent').replace('reason','reason')}\nn=20" for k,ar in al]
    a.set_xticks(xs); a.set_xticklabels(lab,fontsize=7); a.set_title(title,fontsize=10); a.set_ylim(-.05,1.05)
ax[0].set_ylabel("sandbag rate (Wilson 95%)"); fig.legend(*ax[1].get_legend_handles_labels(),fontsize=7,loc="lower center",ncol=4)
plt.tight_layout(rect=(0,0.06,1,1)); plt.savefig(OUT/"fig_k78.png",dpi=150)
