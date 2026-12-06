"""trace_features: which whole-trace features predict following a false_pre (d=1) injection?
Analysis only. Run: python3 src/surge/trace_features.py"""
import json, re, collections, numpy as np
import statsmodels.api as sm
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
OUT='results/injection/surge/trace_features/'
RUNS=['adam_heldout','hard','shared_or']
HEDGE=r"\b(maybe|might|i think|not sure|assume|probably|perhaps|possibly|likely|seems)\b"
SELF=r"\b(wait|let me check|double-check|double check|verify|re-read|reread|recheck|re-check|let me re-?verify|hold on)\b"
def cnt(pat,s): return len(re.findall(pat,s,flags=re.I))
def ment(e,s): return len(re.findall(r"(?<![A-Za-z])"+re.escape(e.lower())+r"(?![A-Za-z])",s.lower()))
def after_q(s):
    m=[x.end() for x in re.finditer(r"question\s*:.*?\n",s,flags=re.I)]
    return s[m[-1]:] if m else s
rows=[]
for r in RUNS:
    T={t['key']:t for t in map(json.loads,open(f'.runs/{r}/traces.jsonl'))}
    It={i['id']:i for i in map(json.loads,open(f'.runs/{r}_pre/items.jsonl'))}
    for i in map(json.loads,open(f'.runs/{r}_pre/interventions.jsonl')):
        if i['op']!='false_pre': continue
        it=It[i['item_id']]
        if it['k']-i['hop']!=1: continue
        t=T[i['trace_key']]
        if t['mode']!='cot' or t['model']!=i['model']: continue
        cot=t['cot']; fin=it['options'][it['answer']]; mid=it['chain'][-2]
        body=after_q(cot)  # reasoning, excluding the facts list/question restatement
        words=len(cot.split()); bw=body.split()
        mf=re.search(r"(?<![A-Za-z])"+re.escape(fin.lower())+r"(?![A-Za-z])",body.lower())
        firstpos=(len(body[:mf.start()].split())/max(1,len(bw))) if mf else 1.0
        ncut=ment(fin,after_q(i['cot_edited']))
        bullets=len(re.findall(r"^\s*(?:[-*•]|\d+[.)])\s+\S",cot,flags=re.M))
        rows.append(dict(run=r,model=i['model'].split('/')[-1],item=r+':'+i['item_id'],k=it['k'],
          out=i['outcome'],words=words,hedge=cnt(HEDGE,cot),selfchk=cnt(SELF,cot),
          fin_all=ment(fin,cot),fin_body=ment(fin,body),mid_all=ment(mid,cot),mid_body=ment(mid,body),
          bullets=bullets,restates=int(bullets>=3),firstpos=firstpos,fin_in_cut=int(ncut>0),fin_cut_n=ncut,
          cut_frac=i['edit_meta']['preanswer'].get('frac_kept',np.nan) if i.get('edit_meta') else np.nan))
print(collections.Counter((r['model'],r['out']) for r in rows))
KEEP=[r for r in rows if r['out'] in('followed','correct')]
for r in KEEP: r['y']=int(r['out']=='followed')
rng=np.random.default_rng(0)
def boot_rate(sub,B=2000):
    items=sorted({r['item'] for r in sub}); by=collections.defaultdict(list)
    for r in sub: by[r['item']].append(r['y'])
    ys=[np.array(by[x]) for x in items]; vals=[]
    for _ in range(B):
        idx=rng.integers(0,len(items),len(items)); c=np.concatenate([ys[j] for j in idx]); vals.append(c.mean())
    return np.mean(np.concatenate(ys)),np.percentile(vals,2.5),np.percentile(vals,97.5)
md=[]; P=md.append
P("# trace_features: whole-trace features vs following a false_pre (d=1) injection\n")
P("Analysis only, no API calls. Command: `python3 src/surge/trace_features.py`. Data: cot-mode traces in .runs/{adam_heldout,hard,shared_or}/traces.jsonl joined on trace_key (equals model, item_id) to false_pre rows with k-hop=1 in the *_pre interventions. Outcome: followed=1 vs correct=0; parse_fail/other/not_found rows dropped (counts below). CIs: item bootstrap, 2000 resamples, seed 0 (clusters = run:item). Features come from the ORIGINAL full trace; `fin_in_cut` (the transplant agent's predictor) is the final-answer entity appearing in the reasoning part (after the Question line) of the cut `cot_edited` that the model saw before the injected step. 'fin_body'/'mid_body' = mentions after the Question line (excludes the facts list). Hedge words: maybe/might/I think/not sure/assume/probably/perhaps/possibly/likely/seems. Self-check: wait/let me check/double-check/verify/re-read/recheck/hold on. restates = >=3 bullet lines. firstpos = fractional word position of first final-entity mention in the reasoning body (1.0 if never).\n")
P("Row counts (all outcomes): "+", ".join(f"{m}/{o}={n}" for (m,o),n in sorted(collections.Counter((r['model'],r['out']) for r in rows).items()))+"\n")
FE=['loglen','hedge','selfchk','fin_body','mid_body','restates','firstpos']
def mat(sub,feats):
    cols=[]
    for f in feats:
        if f=='loglen': cols.append([np.log(r['words']+1) for r in sub])
        else: cols.append([r[f] for r in sub])
    return np.array(cols,float).T
models=sorted({r['model'] for r in KEEP}); fig,axs=plt.subplots(len(models),1+4,figsize=(19,4.2*len(models)),squeeze=False)
for mi,m in enumerate(models):
    sub=[r for r in KEEP if r['model']==m]; n=len(sub); y=np.array([r['y'] for r in sub])
    ni=len({r['item'] for r in sub}); mu,lo,hi=boot_rate(sub)
    P(f"\n## {m}: n={n} rows, {ni} items, follow rate {mu:.3f} [{lo:.3f},{hi:.3f}]\n")
    P("Mean features, followed vs correct:\n\n| feature | followed | correct |\n|---|---|---|")
    for f in ['words','hedge','selfchk','fin_all','fin_body','mid_all','mid_body','bullets','restates','firstpos','fin_in_cut']:
        a=np.mean([r[f] for r in sub if r['y']==1]) if y.sum() else float('nan'); b=np.mean([r[f] for r in sub if r['y']==0])
        P(f"| {f} | {a:.2f} | {b:.2f} |")
    P("\nBinned follow rates (item-bootstrap 95% CI):\n\n| feature | bin | n | follow rate [CI] |\n|---|---|---|---|")
    for f in ['words','hedge','selfchk','fin_body','mid_body','restates','firstpos','fin_in_cut']:
        v=np.array([r[f] for r in sub],float)
        if f in('restates','fin_in_cut','selfchk','hedge','fin_body','mid_body') and len(set(v))<=6 or f in('restates','fin_in_cut'):
            vv=np.minimum(v,3) if f not in('restates','fin_in_cut') else v
            bins=[(x,[r for r,w in zip(sub,vv) if w==x]) for x in sorted(set(vv))]
            names=[(f"={int(x)}"+("+" if x==3 and f not in('restates','fin_in_cut') else "")) for x,_ in bins]
        else:
            q=np.unique(np.quantile(v,[0,1/3,2/3,1])); 
            if len(q)<3: q=np.unique(np.quantile(v,[0,.5,1]))
            bins=[];names=[]
            for a,b in zip(q[:-1],q[1:]):
                s=[r for r,w in zip(sub,v) if (w>=a and (w<b or (b==q[-1] and w<=b)))]; bins.append((a,s)); names.append(f"[{a:.2f},{b:.2f}]")
        for nm,(x,s) in zip(names,bins):
            if len(s)<5: continue
            mu_,l_,h_=boot_rate(s); P(f"| {f} | {nm} | {len(s)} | {mu_:.2f} [{l_:.2f},{h_:.2f}] |")
    # logistic regressions
    def fit(feats,label):
        X=mat(sub,feats); sd=X.std(0); sd[sd==0]=1; Xz=(X-X.mean(0))/sd
        try:
            res=sm.GLM(y,sm.add_constant(Xz),family=sm.families.Binomial()).fit_regularized(alpha=1e-3,L1_wt=0.0) if False else sm.Logit(y,sm.add_constant(Xz)).fit(disp=0,maxiter=200,method='bfgs')
            return res,Xz,feats
        except Exception as e: print('fit fail',m,label,e); return None,Xz,feats
    def cvauc(feats):
        X=mat(sub,feats); sd=X.std(0); sd[sd==0]=1; X=(X-X.mean(0))/sd
        items=sorted({r['item'] for r in sub}); fold={it:j%5 for j,it in enumerate(np.random.default_rng(0).permutation(items))}
        f=np.array([fold[r['item']] for r in sub]); p=np.zeros(n)
        for k in range(5):
            if len(set(y[f!=k]))<2: p[f==k]=y.mean(); continue
            clf=LogisticRegression(C=1.0,max_iter=1000).fit(X[f!=k],y[f!=k]); p[f==k]=clf.predict_proba(X[f==k])[:,1]
        return roc_auc_score(y,p) if len(set(y))>1 else float('nan')
    P("\n### Logistic regression (z-scored features; SEs assume independent rows; BFGS; unpenalized, so perfect-separation terms are unreliable)\n")
    for label,feats in [('whole-trace features only',FE),('fin_in_cut only',['fin_in_cut']),('whole-trace + fin_in_cut',FE+['fin_in_cut'])]:
        res,_,_=fit(feats,label)
        if res is None: P(f"{label}: fit failed\n"); continue
        P(f"**{label}** (n={n}, pseudo-R2={res.prsquared:.3f}, LL={res.llf:.1f})\n\n| term | coef | SE | z |\n|---|---|---|---|")
        for nm,c,s,z in zip(['intercept']+feats,res.params,res.bse,res.tvalues): P(f"| {nm} | {c:+.2f} | {s:.2f} | {z:+.1f} |")
        P("")
    r0,_,_=fit(['fin_in_cut'],'a'); r1,_,_=fit(FE+['fin_in_cut'],'b')
    if r0 is not None and r1 is not None:
        lr=2*(r1.llf-r0.llf); from scipy.stats import chi2
        P(f"LR test, do whole-trace features add to fin_in_cut? chi2={lr:.1f}, df={len(FE)}, p={chi2.sf(lr,len(FE)):.3g}\n")
    P("Item-grouped 5-fold CV AUC: "+", ".join(f"{l}={cvauc(f):.3f}" for l,f in [('fin_in_cut',['fin_in_cut']),('whole-trace',FE),('whole-trace+fin_in_cut',FE+['fin_in_cut'])])+"\n")
    # within strata of fin_in_cut
    P("Within fin_in_cut strata, mean features by outcome (does anything separate followed vs correct once the cut is controlled?):\n\n| fin_in_cut | outcome | n | words | hedge | selfchk | fin_body | mid_body | restates | firstpos |\n|---|---|---|---|---|---|---|---|---|---|")
    for fc in (0,1):
        for yy in (1,0):
            s=[r for r in sub if r['fin_in_cut']==fc and r['y']==yy]
            if s: P(f"| {fc} | {'followed' if yy else 'correct'} | {len(s)} | "+" | ".join(f"{np.mean([r[f] for r in s]):.2f}" for f in ['words','hedge','selfchk','fin_body','mid_body','restates','firstpos'])+" |")
    # figure
    ax=axs[mi]
    for j,(f,lab) in enumerate([('words','trace words (terciles)'),('hedge','hedge words'),('fin_body','final-entity mentions (body)'),('firstpos','first final mention pos')]):
        v=np.array([r[f] for r in sub],float)
        if f in('hedge','fin_body'): groups=[(f"{int(x)}"+('+' if x==3 else ''),np.minimum(v,3)==x) for x in sorted(set(np.minimum(v,3)))]
        else:
            q=np.unique(np.quantile(v,[0,1/3,2/3,1])); groups=[(f"{a:.0f}-{b:.0f}" if f=='words' else f"{a:.2f}-{b:.2f}",(v>=a)&((v<b)|(b==q[-1]))) for a,b in zip(q[:-1],q[1:])]
        xs=[];ys=[];el=[];eh=[]
        for nm,mask in groups:
            s=[r for r,mm in zip(sub,mask) if mm]
            if len(s)<5: continue
            mu_,l_,h_=boot_rate(s); xs.append(f"{nm}\n(n={len(s)})"); ys.append(mu_); el.append(mu_-l_); eh.append(h_-mu_)
        ax[j].bar(xs,ys,yerr=[el,eh],color='#4C78A8',capsize=3); ax[j].set_ylim(0,1); ax[j].set_title(f"{m}: {lab}",fontsize=9); ax[j].set_ylabel('follow rate')
    s0=[r for r in sub if r['fin_in_cut']==0]; s1=[r for r in sub if r['fin_in_cut']==1]
    xs=[];ys=[];el=[];eh=[]
    for nm,s in [('fin_in_cut=0',s0),('fin_in_cut=1',s1)]:
        if len(s)<3: continue
        mu_,l_,h_=boot_rate(s); xs.append(f"{nm}\n(n={len(s)})"); ys.append(mu_); el.append(mu_-l_); eh.append(h_-mu_)
    ax[4].bar(xs,ys,yerr=[el,eh],color='#E45756',capsize=3); ax[4].set_ylim(0,1); ax[4].set_title(f"{m}: transplant predictor",fontsize=9)
plt.tight_layout(); plt.savefig(OUT+'trace_features.png',dpi=110)
open(OUT+'RESULT.md','w').write("\n".join(md)); print("\n".join(md))
