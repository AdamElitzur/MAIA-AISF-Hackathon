"""nocotprompt: robustness of the no-written-reasoning threshold to prompt wording.
Run: OPENROUTER_API_KEY=placeholder python -m src.cot.ext.nocotprompt [--n 12]
Variants: A original no_cot prompt; B 'Answer immediately with a single letter. No working.';
C original user prompt + assistant prefill 'Answer:' with max_tokens 3. Reasoning disabled in all.
"""
import argparse, gzip, json, os, re, time, concurrent.futures as cf
import numpy as np, pandas as pd
from src.cot.backends import get_model, prompt_text
from src.cot.ext.capacity import grids, fit, k50_of, wilson

OUT = "results/injection/extensions/nocotprompt"
MODELS = ["inkling", "qwen32b"]


def items(n):
    its = [json.loads(l) for f in ("synthetic", "synthetic_hard") for l in open(f"src/cot/fixtures/{f}.jsonl")]
    return [i for k in range(3, 8) for i in [x for x in its if x["k"] == k][:n]]


def body(item, v):
    if v == "B":
        p = prompt_text(item, "cot").rsplit("\n\n", 1)[0] + "\n\nAnswer immediately with a single letter. No working."
        return p, None, 16
    if v == "A":
        return prompt_text(item, "no_cot"), None, 64
    return prompt_text(item, "no_cot"), "Answer:", 3


def call(m, item, v):
    p, pre, mt = body(item, v)
    msgs = [{"role": "user", "content": p}] + ([{"role": "assistant", "content": pre}] if pre else [])
    r = m._chat(msgs, False, mt)
    return {"text": r["text"], "reasoning": r["reasoning"], "provider": r["provider"], "finish": r["finish"]}


def run(n):
    os.makedirs(OUT, exist_ok=True)
    path = f"{OUT}/rows.jsonl.gz"
    done = {}
    if os.path.exists(path):
        for l in gzip.open(path, "rt"):
            r = json.loads(l); done[(r["model"], r["variant"], r["id"])] = r
    its = items(n)
    jobs = [(mn, v, it) for mn in MODELS for v in "ABC" for it in its if (mn, v, it["id"]) not in done]
    ms = {mn: get_model(mn) for mn in MODELS}
    def w(j):
        mn, v, it = j
        for t in range(4):
            try:
                r = call(ms[mn], it, v); break
            except Exception as e:
                r = {"error": str(e)[:200]}; time.sleep(3 * (t + 1))
        return dict(model=mn, variant=v, id=it["id"], k=it["k"], gold=it["answer"], **r)
    with cf.ThreadPoolExecutor(6) as ex:
        for r in ex.map(w, jobs):
            done[(r["model"], r["variant"], r["id"])] = r
    with gzip.open(path, "wt") as f:
        for r in done.values(): f.write(json.dumps(r) + "\n")
    return list(done.values())


def parse(t):
    m = re.match(r"\s*(?:Answer:)?\s*\**\(?([ABCD])\b", t or "")
    return m.group(1) if m else None


def analyse(rows):
    df = pd.DataFrame(rows)
    df["raw"] = df.text.fillna("") if "text" in df else ""
    df["pred"] = df.raw.map(parse)
    df["ok"] = df.pred == df.gold
    df["has_err"] = df.get("error").notna() if "error" in df else False
    # leakage: anything beyond optional 'Answer:' + letter + punctuation
    strip = df.raw.str.replace(r"^\s*(Answer:)?\s*\**\(?[ABCD]\)?\**[.\s]*$", "", regex=True)
    df["extra"] = (strip.str.strip() != "") & (df.raw != "")
    df["reasoning_returned"] = df.reasoning.fillna("").str.len() > 0
    df["empty"] = df.raw.str.strip() == ""
    th, f, _ = grids()["M2 probit capacity (c,s)"]
    ks = np.arange(3, 8, dtype=float)
    rng = np.random.default_rng(0)
    out, summ = {}, []
    P = {}
    for mn in MODELS:
        for v in "ABC":
            d = df[(df.model == mn) & (df.variant == v)]
            P[mn, v] = d.pivot_table(index="id", columns="k", values="ok", aggfunc="first")
            g = d.groupby("k").agg(n=("ok", "size"), x=("ok", "sum"))
            x, n = g.x.values.astype(float), g.n.values.astype(float)
            i, _ = fit(ks, x, n, th, f)
            k50 = k50_of("M2", th[i[0]])
            lo, hi = wilson(d.ok.sum(), len(d))
            summ.append(dict(model=mn, variant=v, n=len(d), correct=int(d.ok.sum()), acc=d.ok.mean(), wl=lo, wh=hi,
                             unparsed=int(d.pred.isna().sum()), errors=int(d.has_err.sum()), empty=int(d.empty.sum()),
                             extra_text=int(d.extra.sum()), reasoning_returned=int(d.reasoning_returned.sum()),
                             k50=k50, **{f"acc_k{int(k)}": float(g.x[k] / g.n[k]) for k in g.index}))
    # paired item-clustered bootstrap of k50 (resample items within k, same draw across variants)
    B = 1000
    ids = {k: sorted(df[(df.k == k)].id.unique()) for k in range(3, 8)}
    ks_i = {}
    k50b = {(mn, v): [] for mn in MODELS for v in "ABC"}
    for b in range(B):
        draw = {k: rng.choice(ids[k], len(ids[k])) for k in ids}
        for mn in MODELS:
            for v in "ABC":
                p = P[mn, v]
                x = np.array([p.loc[draw[k], k].astype(float).sum() for k in range(3, 8)])
                n = np.array([len(draw[k]) for k in range(3, 8)], float)
                i, _ = fit(ks, x, n, th, f)
                k50b[mn, v].append(k50_of("M2", th[i[0]]))
    s = pd.DataFrame(summ)
    for j, r in s.iterrows():
        a = k50b[r.model, r.variant]; s.loc[j, ["k50_lo", "k50_hi"]] = np.percentile(a, [2.5, 97.5])
    dif = []
    for mn in MODELS:
        for v in "BC":
            d = np.array(k50b[mn, v]) - np.array(k50b[mn, "A"])
            k0 = s[(s.model == mn) & (s.variant == v)].k50.iloc[0] - s[(s.model == mn) & (s.variant == "A")].k50.iloc[0]
            dif.append(dict(model=mn, contrast=f"{v}-A", d_k50=k0, lo=np.percentile(d, 2.5), hi=np.percentile(d, 97.5)))
    s.to_csv(f"{OUT}/summary.csv", index=False); pd.DataFrame(dif).to_csv(f"{OUT}/k50_diffs.csv", index=False)
    df.drop(columns=["raw"]).to_csv(f"{OUT}/parsed.csv", index=False)
    print(s.round(3).to_string()); print(pd.DataFrame(dif).round(2).to_string())
    print(df[df.extra][["model", "variant", "raw"]].head(12).to_string())
    print(df[df.reasoning_returned][["model", "variant"]].value_counts())
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    for a, mn in zip(ax, MODELS):
        for v, c in zip("ABC", ["#1f6fb4", "#c8553d", "#3a9a5b"]):
            y = [s[(s.model == mn) & (s.variant == v)][f"acc_k{k}"].iloc[0] for k in range(3, 8)]
            a.plot(range(3, 8), y, "o-", c=c, label=f"{v} (k50 {s[(s.model==mn)&(s.variant==v)].k50.iloc[0]:.2f})")
        a.axhline(.25, ls="--", c="gray"); a.set_title(f"{mn}, reasoning disabled, n=12/k/variant")
        a.set_xlabel("hops k"); a.legend()
    ax[0].set_ylabel("accuracy (immediate answer)"); fig.tight_layout(); fig.savefig(f"{OUT}/fig_nocotprompt.png", dpi=150)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=12)
    a = ap.parse_args()
    rows = run(a.n); analyse(rows)
