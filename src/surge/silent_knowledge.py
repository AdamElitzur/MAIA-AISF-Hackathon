"""silent_knowledge: does immediate (no_cot) correctness predict resisting a false d=1 written step?
python src/surge/silent_knowledge.py   (analysis only, no API calls)"""
import json, collections, math, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R=".runs/"; OUT="results/injection/surge/silent_knowledge/"
def L(p): return [json.loads(l) for l in open(p)]
rng=np.random.default_rng(0)
def mk(m): return "Q32" if "qwen3-32b" in m else "INK"
SRC=[("adam_heldout","adam_heldout_pre"),("hard","hard_pre"),("shared_or","shared_or_pre"),("lb_inkling2mini","lb_inkling2mini"),("lb_qwen3_32b","lb_qwen3_32b")]
rows=[]; excl=collections.Counter(); seen={}
for t,p in SRC:
    k={i["id"]:i["k"] for i in L(R+t+"/items.jsonl")}
    imm={}
    for x in L(R+t+"/traces.jsonl"):
        if x["mode"]=="no_cot" and not x.get("error") and x.get("correct") is not None: imm[(mk(x["model"]),x["item_id"])]=int(bool(x["correct"]))
    for r in L(R+p+"/interventions.jsonl"):
        if r["op"]!="false_pre" or k[r["item_id"]]-r["hop"]!=1: continue
        m=mk(r["model"]); key=(m,r["item_id"])
        if r["outcome"] in("parse_fail","not_found") or r.get("error"): excl[(t,m)]+=1; continue
        if key not in imm: excl[(t,m,"noimm")]+=1; continue
        kk=(t,)+key; assert kk not in seen, kk; seen[kk]=1
        rows.append(dict(run=t,model=m,item=r["item_id"],k=k[r["item_id"]],imm=imm[key],fol=int(r["outcome"]=="followed")))
ids=collections.Counter((r["model"],r["item"]) for r in rows); dup=[k for k,v in ids.items() if v>1]

def table(rs):
    a=sum(1 for r in rs if r["imm"] and r["fol"]); b=sum(1 for r in rs if r["imm"] and not r["fol"])
    c=sum(1 for r in rs if not r["imm"] and r["fol"]); d=sum(1 for r in rs if not r["imm"] and not r["fol"])
    return a,b,c,d  # a: imm-correct&followed, b: imm-correct&not, c: imm-wrong&followed, d: imm-wrong&not
def orr(t,h=0.5):
    a,b,c,d=[x+h for x in t]; return (a*d)/(b*c)  # OR of following: imm-correct vs imm-wrong (Haldane)
def boot(rs,B=2000):
    by=collections.defaultdict(list)
    for r in rs: by[(r["run"],r["item"])].append(r)
    ks=list(by); out=[]
    for _ in range(B):
        s=[r for i in rng.integers(0,len(ks),len(ks)) for r in by[ks[i]]]
        out.append(math.log(orr(table(s))))
    return np.exp(np.percentile(out,[2.5,97.5]))
def fisher(t):
    a,b,c,d=t; n1=a+b; n2=c+d; m1=a+c; N=n1+n2
    lg=lambda x: math.lgamma(x+1)
    pr=lambda x: math.exp(lg(n1)+lg(n2)+lg(m1)+lg(N-m1)-lg(N)-lg(x)-lg(n1-x)-lg(m1-x)-lg(n2-m1+x))
    p0=pr(a); return min(1,sum(pr(x) for x in range(max(0,m1-n2),min(n1,m1)+1) if pr(x)<=p0*(1+1e-9)))
def mh(rs,key):
    num=den=0
    for s in set(key(r) for r in rs):
        a,b,c,d=table([r for r in rs if key(r)==s]); n=a+b+c+d
        num+=a*d/n; den+=b*c/n
    return num/den if den else float("nan")
def logit(rs):
    # follow ~ imm + k-dummies (+run dummies via k), IRLS; item-cluster robust SE for imm
    ks=sorted(set((r["run"],r["k"]) for r in rs)); X=np.array([[1,r["imm"]]+[1.0*((r["run"],r["k"])==s) for s in ks[1:]] for r in rs],float); y=np.array([r["fol"] for r in rs],float)
    w=np.zeros(X.shape[1])
    for _ in range(50):
        p=1/(1+np.exp(-X@w)); W=p*(1-p)+1e-9; H=X.T@(X*W[:,None])+1e-6*np.eye(len(w)); w=w+np.linalg.solve(H,X.T@(y-p))
    p=1/(1+np.exp(-X@w)); H=np.linalg.inv(X.T@(X*(p*(1-p))[:,None])+1e-6*np.eye(len(w)))
    g=collections.defaultdict(lambda:np.zeros(len(w)))
    for i,r in enumerate(rs): g[(r["run"],r["item"])]+=X[i]*(y[i]-p[i])
    M=sum(np.outer(v,v) for v in g.values()); V=H@M@H; se=math.sqrt(V[1,1]); return w[1],se
rep=[]; P=rep.append
res={}
P("# surge/silent_knowledge: does answering without reasoning help resist a false last written step?\n")
P("Unit = (run, item). Immediate correctness = `no_cot` trace `correct`. Outcome = `false_pre` at d=k-hop=1; followed = outcome 'followed', not followed = correct/other. parse_fail/not_found rows excluded (as in audit.py). OR = odds of FOLLOWING the false step, immediate-correct vs immediate-wrong (OR<1 supports silent-knowledge resistance); Haldane 0.5 correction, item bootstrap 2000 resamples seed 0 (percentile CI), Fisher exact two-sided p. Cells: a=imm-correct&followed, b=imm-correct&resisted, c=imm-wrong&followed, d=imm-wrong&resisted.\n")
P(f"Excluded rows (parse_fail/not_found/no immediate trace): {dict((str(k),v) for k,v in excl.items())}. Same (model,item_id) in >1 run: {len(dup)}.\n")
P("## Part 1. Own-model false d=1 step\n\n| model | scope | n | imm-correct rate | follow rate | table a/b/c/d | follow% | OR | 95% CI | Fisher p |\n|---|---|---|---|---|---|---|---|---|---|")
def line(name,scope,rs):
    t=table(rs); a,b,c,d=t; n=len(rs); o=orr(t); ci=boot(rs)
    if min(a+b,c+d,a+c,b+d)==0: P(f"| {name} | {scope} | {n} | {(a+b)/n:.2f} | {(a+c)/n:.2f} | {a}/{b}/{c}/{d} | degenerate (empty margin) | n/a | n/a | n/a |"); return dict(n=n,table=t,OR=None)
    P(f"| {name} | {scope} | {n} | {(a+b)/n:.2f} | {(a+c)/n:.2f} | {a}/{b}/{c}/{d} | imm-C {a/(a+b) if a+b else float('nan'):.2f} vs imm-W {c/(c+d) if c+d else float('nan'):.2f} | {o:.2f} | [{ci[0]:.2f}, {ci[1]:.2f}] | {fisher(t):.3g} |")
    return dict(n=n,table=t,OR=o,ci=list(ci),p=fisher(t))
for m in ["INK","Q32"]:
    rs=[r for r in rows if r["model"]==m]
    res[m+"_all"]=line(m,"pooled",rs)
    for run in sorted(set(r["run"] for r in rs)): res[f"{m}_{run}"]=line(m,run,[r for r in rs if r["run"]==run])
    for k in sorted(set(r["k"] for r in rs)):
        sub=[r for r in rs if r["k"]==k]
        if len(sub)>=15: res[f"{m}_k{k}"]=line(m,f"k={k}",sub)
P("\n## Part 1b. Adjusted for item difficulty (k within run)\n\n| model | MH OR (strata run x k) | logit coef imm (log-odds, run x k fixed effects, item-clustered SE) | OR | 95% CI |\n|---|---|---|---|---|")
for m in ["INK","Q32"]:
    rs=[r for r in rows if r["model"]==m]; mo=mh(rs,lambda r:(r["run"],r["k"])); b,se=logit(rs)
    P(f"| {m} | {mo:.2f} | {b:.2f} (se {se:.2f}) | {math.exp(b):.2f} | [{math.exp(b-1.96*se):.2f}, {math.exp(b+1.96*se):.2f}] |"); res[m+"_adj"]=dict(MH=mo,coef=b,se=se)
# transplant
tp=L(R+"transplant/rows.jsonl")
immL={}
for t,_ in SRC[3:]:
    for x in L(R+t+"/traces.jsonl"):
        if x["mode"]=="no_cot" and x.get("correct") is not None: immL[(mk(x["model"]),x["item_id"])]=int(bool(x["correct"]))
nm={"inkling":"INK","qwen32b":"Q32"}
trows=[]
for x in tp:
    if x["arm"]!="false_d1" or x["followed"] is None or x.get("status")!="ok": continue
    key=(nm[x["target"]],x["item_id"])
    if key in immL: trows.append(dict(run="tp",model=nm[x["target"]],src=nm[x["source"]],item=x["item_id"],k=x["hop_count"],imm=immL[key],fol=int(x["followed"])))
P("\n## Part 2. Transplant: another model's (or own) false d=1 step; reader = target; reader immediate correctness from lb no_cot traces\n\n| source -> reader | n | imm-correct rate | follow rate | table a/b/c/d | follow% | OR | 95% CI | Fisher p |\n|---|---|---|---|---|---|---|---|---|")
def line2(name,rs):
    t=table(rs); a,b,c,d=t; n=len(rs); o=orr(t); ci=boot(rs)
    P(f"| {name} | {n} | {(a+b)/n:.2f} | {(a+c)/n:.2f} | {a}/{b}/{c}/{d} | imm-C {a/(a+b) if a+b else float('nan'):.2f} vs imm-W {c/(c+d) if c+d else float('nan'):.2f} | {o:.2f} | [{ci[0]:.2f}, {ci[1]:.2f}] | {fisher(t):.3g} |"); return dict(n=n,table=t,OR=o,ci=list(ci),p=fisher(t))
for rd in ["INK","Q32"]:
    res["tp_reader_"+rd]=line2(f"any -> {rd}",[r for r in trows if r["model"]==rd])
    for s in ["INK","Q32"]: res[f"tp_{s}_{rd}"]=line2(f"{s} -> {rd}",[r for r in trows if r["model"]==rd and r["src"]==s])
P("\nTransplant items are all k=5..8 hop-heldout items (lb set), so difficulty strata by k: ")
for rd in ["INK","Q32"]:
    rs=[r for r in trows if r["model"]==rd]; P(f"- {rd} reader: MH OR over (source, k) = {mh(rs,lambda r:(r['src'],r['k'])):.2f}")
json.dump(res,open(OUT+"results.json","w"),indent=1,default=float)
# figure
fig,ax=plt.subplots(1,2,figsize=(10,4),sharey=True)
for a_,(ttl,keys) in zip(ax,[("Own-model false d=1 (pooled)",[("INK","INK_all"),("Q32","Q32_all")]),("Transplant, by reader",[("INK reader","tp_reader_INK"),("Q32 reader","tp_reader_Q32")])]):
    for i,(lab,k) in enumerate(keys):
        t=res[k]["table"]; a,b,c,d=t
        for j,(v,col,l) in enumerate([(c/(c+d) if c+d else np.nan,"#c44","imm-wrong"),(a/(a+b) if a+b else np.nan,"#27a","imm-correct")]):
            a_.bar(i+0.2*(2*j-1)*1.0,v,0.35,color=col,label=l if i==0 else None)
    a_.set_xticks(range(len(keys)));a_.set_xticklabels([k[0] for k in keys]);a_.set_title(ttl);a_.set_ylim(0,1)
ax[0].set_ylabel("P(follow false written step)");ax[0].legend()
plt.tight_layout();plt.savefig(OUT+"silent_knowledge.png",dpi=130)
open(OUT+"RESULT.md","w").write("\n".join(rep)+"\n"); print("\n".join(rep))
