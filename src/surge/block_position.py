"""block_position: delete one contiguous word block from the pre-answer cut; forced answer.
Run: python -m src.surge.block_position"""
import json, gzip, re, sys, concurrent.futures as cf, numpy as np
from src.cot.backends import get_model
from src.cot.edits import cut_before_answer, ablate
from src.cot.score import parse
ROOT = "/home/user/MAIA-AISF-Hackathon"
OUT = ROOT + "/results/injection/surge/block_position"
MODELS = {"inkling": ("thinkingmachines/inkling-2-mini@PrimeIntellect", ".runs/lb_inkling2mini"),
          "qwen3-32b": ("qwen/qwen3-32b@DeepInfra", ".runs/lb_qwen3_32b")}
CONDS = [("clean", None, None)] + [(f"{int(w*100)}%@{n}", a, a + w) for w, ps in
    [(.25, [("start", 0), ("early-mid", .25), ("late-mid", .5), ("end", .75)]),
     (.10, [("start", 0), ("middle", .45), ("end", .9)])] for n, a in ps] + [("25%@scattered", "s", .25)]

def block_del(text, a, b):
    toks = re.findall(r"\S+|\s+", text)
    idx = [i for i, t in enumerate(toks) if not t.isspace()]
    n = len(idx); lo, hi = round(a * n), round(b * n)
    drop = set(idx[lo:hi])
    return re.sub(r"[ \t]{2,}", " ", "".join(t for i, t in enumerate(toks) if i not in drop))

def edit(cot, c):
    name, a, b = c
    if a is None: return cot
    if a == "s": return ablate(cot, "delete", b, seed=0)[0]
    return block_del(cot, a, b)

def main():
    items = [json.loads(l) for l in open(ROOT + "/.runs/lb_items.jsonl")]
    rows = []
    for mk, (name, d) in MODELS.items():
        m = get_model(name)
        tr = {}
        for l in open(f"{ROOT}/{d}/traces.jsonl"):
            r = json.loads(l)
            if r["mode"] == "cot" and r["cot"]: tr[r["item_id"]] = r["cot"]
        jobs = []
        for it in items:
            if it["id"] not in tr: continue
            cut, meta = cut_before_answer(tr[it["id"]], it)
            if not meta["cut"]: continue
            for c in CONDS: jobs.append((it, cut, c))
        def run(j):
            it, cut, c = j
            e = edit(cut, c)
            try: o = m.force(it, e)["output"]
            except Exception as ex: return dict(model=mk, id=it["id"], cond=c[0], err=str(ex)[:200], correct=None)
            p = parse(o, it["options"])
            return dict(model=mk, id=it["id"], cond=c[0], n_words_cut=len(cut.split()), n_words_edit=len(e.split()),
                        output=o, pred=p, correct=int(p == it["answer"]))
        with cf.ThreadPoolExecutor(4) as ex: rows += list(ex.map(run, jobs))
        print(mk, len(jobs), file=sys.stderr)
    with gzip.open(OUT + "/rows.jsonl.gz", "wt") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
    rep(rows)

def rep(rows):
    rng = np.random.default_rng(0); tab = {}
    lines = ["| model | condition | n | acc | 95% CI |", "|---|---|---|---|---|"]
    for mk in MODELS:
        # paired item set: items with a valid result in all conditions
        ok = {}
        for r in rows:
            if r["model"] == mk and r["correct"] is not None: ok.setdefault(r["id"], {})[r["cond"]] = r["correct"]
        ids = [i for i, d in ok.items() if len(d) == len(CONDS)]
        for c in CONDS:
            v = np.array([ok[i][c[0]] for i in ids])
            bs = [v[rng.integers(0, len(v), len(v))].mean() for _ in range(2000)]
            lo, hi = np.percentile(bs, [2.5, 97.5]); tab[(mk, c[0])] = (v.mean(), lo, hi)
            lines.append(f"| {mk} | {c[0]} | {len(v)} | {v.mean():.3f} | [{lo:.3f}, {hi:.3f}] |")
    open(OUT + "/table.md", "w").write("\n".join(lines) + "\n"); print("\n".join(lines))
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(11, 4.5)); w = .38
    for k, mk in enumerate(MODELS):
        y = [tab[(mk, c[0])][0] for c in CONDS]
        e = [[tab[(mk, c[0])][0] - tab[(mk, c[0])][1] for c in CONDS], [tab[(mk, c[0])][2] - tab[(mk, c[0])][0] for c in CONDS]]
        ax.bar(np.arange(len(CONDS)) + (k - .5) * w, y, w, yerr=e, capsize=2, label=mk)
    ax.set_xticks(range(len(CONDS))); ax.set_xticklabels([c[0] for c in CONDS], rotation=30, ha="right")
    ax.set_ylabel("forced-answer accuracy"); ax.set_ylim(0, 1.05); ax.legend(); ax.set_title("Deleted contiguous block position (pre-answer cut)")
    fig.tight_layout(); fig.savefig(OUT + "/block_position.png", dpi=130)

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "rep":
        rep([json.loads(l) for l in gzip.open(OUT + "/rows.jsonl.gz", "rt")])
    else: main()
