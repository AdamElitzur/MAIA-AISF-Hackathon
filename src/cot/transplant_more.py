"""Transplant extensions: Qwen3-14B as 3rd source/target, arms droplast + entities_only, and a mechanism analysis.
    python -m src.cot.transplant_more run        # new rows -> .runs/transplant/rows_more.jsonl (resumable)
    python -m src.cot.transplant_more mech       # features on identity cuts + what predicts false_d1 follow -> results/injection/transplant/mechanism.md
Reuses src.cot.transplant (arms, loaders, parser). Rows already in rows.jsonl are not re-run.
"""
import argparse, concurrent.futures as cf, json, pathlib, re, sys
import numpy as np
from src.cot import edits, transplant as T
from src.cot.backends import get_model
from src.cot.score import parse
from src.loops import perturb

SRC = {**T.SRC, "qwen14b": ".runs/lb_qwen3_14b/traces.jsonl"}
TGT = {**T.TGT, "qwen14b": "qwen/qwen3-14b@DeepInfra"}
BASE = ".runs/transplant/rows.jsonl"
MORE = ".runs/transplant/rows_more.jsonl"
OUT = pathlib.Path("results/injection/transplant")


def extra_arms(cot, it):
    base, _ = edits.cut_before_answer(cot, it, after=0)
    out = {}
    d, nw = edits.drop_last_step(base, it)
    if nw:
        out["droplast"] = d
    pit = dict(it, item_id=it["id"], gold_path=it["chain"], foil_path=it.get("meta", {}).get("foil_path", []))
    out["entities_only"] = perturb.apply("entities_only", base, pit)
    return out


def all_arms(cot, it):
    a, implied = T.arms_for(cot, it)
    a.update(extra_arms(cot, it))
    return a, implied


def jobs_list(items):
    done = {(r["source"], r["target"], r["item_id"], r["arm"]) for p in (BASE, MORE) for r in T.load(p)
            if r.get("status") != "error"}
    jobs = []
    for s, path in SRC.items():
        for t in T.load(path):
            if t.get("mode") != "cot" or t.get("error") or not t.get("cot", "").strip() or t["item_id"] not in items:
                continue
            it = items[t["item_id"]]
            arms, implied = all_arms(t["cot"], it)
            for tgt in TGT:
                for arm, text in arms.items():
                    if (s, tgt, it["id"], arm) not in done:
                        jobs.append((s, tgt, it, arm, text, implied))
    return jobs


def run(a):
    items = {it["id"]: it for it in T.load(a.items)}
    out = pathlib.Path(MORE); out.parent.mkdir(parents=True, exist_ok=True)
    models = {t: get_model(n) for t, n in TGT.items()}
    jobs = jobs_list(items)
    print(f"{len(jobs)} jobs", flush=True)

    def job(s, tgt, it, arm, text, implied):
        row = {"source": s, "target": tgt, "item_id": it["id"], "hop_count": it["k"], "arm": arm,
               "route": "or_text_prefill", "implied": implied}
        try:
            o = models[tgt].force(it, text)["output"]
            p = parse(o, it.get("options"))
            row.update(pred=p, status="ok" if p else "parse_fail", correct=(p == it["answer"]) if p else None,
                       followed=(p == implied) if (p and implied) else None)
        except Exception as e:
            row.update(status="error", error=str(e)[:200])
        with T.LOCK, out.open("a") as f:
            f.write(json.dumps(row) + "\n")

    with cf.ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(lambda j: job(*j), jobs))


# ---------------- mechanism ----------------
def count(text, ent):
    return len(re.findall(r"\b" + re.escape(ent) + r"\b", text, flags=re.I))


def features(cot, it):
    """Features of the identity cut and of the false_d1 anchor, per (source, item)."""
    base, meta = edits.cut_before_answer(cot, it, after=0)
    d1, fin = it["chain"][-2], it["chain"][-1]
    sw = next((s for s in it.get("wrong_swaps", []) if s["hop"] == it["k"] - 1), None)
    apos = edits.find_entity(cot, sw["true"], skip_recited=True) if sw else -1
    if apos < 0:
        return None
    cut, _ = edits.cut_before_answer(cot, it, after=edits.sentence_end(cot, apos))
    after = cut[apos:]
    # is the final hop already derived? the last-hop fact (mentions d1 and fin) restated, or fin named outside recited lines
    lasthop = next((f for f in it["facts"] if re.search(r"\b" + re.escape(d1) + r"\b", f) and re.search(r"\b" + re.escape(fin) + r"\b", f)), "")
    return dict(
        n_d1_id=count(base, d1), n_fin_id=count(base, fin),
        n_d1_after=count(after, d1), n_fin_after=count(after, fin),
        lasthop_restated=int(bool(lasthop) and lasthop.lower().rstrip(".") in cut.lower()),
        fin_in_cut=int(count(cut, fin) > 0),
        cut_frac=len(cut) / max(1, len(cot)), cut_words=len(cut.split()),
        words_after_anchor=len(after.split()), anchor_frac=apos / max(1, len(cut)))


def logit(X, y, names, iters=50, l2=1e-3):
    X = np.column_stack([np.ones(len(X)), X]); b = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-X @ b)); W = p * (1 - p)
        H = X.T @ (X * W[:, None]) + l2 * np.eye(len(b)); g = X.T @ (y - p) - l2 * b
        b = b + np.linalg.solve(H, g)
    p = 1 / (1 + np.exp(-X @ b)); H = X.T @ (X * (p * (1 - p))[:, None]) + l2 * np.eye(len(b))
    se = np.sqrt(np.diag(np.linalg.inv(H)))
    return dict(zip(["intercept"] + names, zip(b, se)))


def mech(a):
    items = {it["id"]: it for it in T.load(a.items)}
    rows = [r for p in (BASE, MORE) for r in T.load(p)]
    feats = {}
    for s, path in SRC.items():
        for t in T.load(path):
            if t.get("mode") == "cot" and not t.get("error") and t.get("cot", "").strip() and t["item_id"] in items:
                f = features(t["cot"], items[t["item_id"]])
                if f:
                    feats[(s, t["item_id"])] = f
    names = ["Inkling", "Qwen3-32B", "Qwen3-14B"]; nm = dict(zip(["inkling", "qwen32b", "qwen14b"], names))
    md = ["# Mechanism: what in the source text predicts following the wrong last step (false_d1)", "",
          "Features are measured on the cut text (before the first final claim) of each source trace. Per source, mean over items with a false_d1 anchor:", "",
          "| source | n items | d1 mentions in identity cut | final-answer entity mentions in cut | d1 mentions from anchor on | final entity named in cut | last-hop fact restated | cut as frac of full CoT | words in cut | words from anchor to cut |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for s in SRC:
        fs = [f for (ss, _), f in feats.items() if ss == s]
        if fs:
            m = lambda k: np.mean([f[k] for f in fs])
            md.append(f"| {nm[s]} | {len(fs)} | {m('n_d1_id'):.1f} | {m('n_fin_id'):.1f} | {m('n_d1_after'):.1f} | {m('fin_in_cut'):.2f} | {m('lasthop_restated'):.2f} | {m('cut_frac'):.2f} | {m('cut_words'):.0f} | {m('words_after_anchor'):.0f} |")
    # join to false_d1 rows (parsed)
    data = []
    for r in rows:
        if r["arm"] == "false_d1" and r["status"] == "ok" and r.get("followed") is not None and (r["source"], r["item_id"]) in feats:
            data.append((r, feats[(r["source"], r["item_id"])]))
    y = np.array([float(r["followed"]) for r, _ in data])
    md += ["", f"Joined false_d1 rows (parsed answers, all source x target pairs): n={len(data)}, follow rate {y.mean():.2f}.", ""]
    fnames = ["n_d1_after", "n_fin_id", "words_after_anchor", "cut_frac", "lasthop_restated"]
    # binned rates
    md += ["## Binned follow rates (all rows)", "", "| feature | bin | n | follow rate |", "|---|---|---|---|"]
    for k in fnames + ["fin_in_cut", "anchor_frac"]:
        v = np.array([f[k] for _, f in data], float)
        if len(set(v)) <= 3:
            bins = [(f"= {u:g}", v == u) for u in sorted(set(v))]
        else:
            q = np.quantile(v, [0, 1 / 3, 2 / 3, 1]); bins = [(f"[{q[i]:.2f},{q[i+1]:.2f}]", (v >= q[i]) & (v <= q[i + 1]) if i == 2 else (v >= q[i]) & (v < q[i + 1])) for i in range(3)]
        for lab, msk in bins:
            if msk.sum():
                md.append(f"| {k} | {lab} | {int(msk.sum())} | {y[msk].mean():.2f} |")
    md += ["", "## false_d1 follow by source x whether the final-answer entity is already named in the cut", "",
           "| source | final entity in cut | follow k/n | rate |", "|---|---|---|---|"]
    for s_ in SRC:
        for v in (0, 1):
            sel = [r["followed"] for r, f in data if r["source"] == s_ and f["fin_in_cut"] == v]
            if sel:
                md.append(f"| {nm[s_]} | {'yes' if v else 'no'} | {int(sum(sel))}/{len(sel)} | {np.mean(sel):.2f} |")
    # regression: standardised features + source dummies + target dummies
    X = np.array([[f[k] for k in fnames] for _, f in data], float)
    Z = (X - X.mean(0)) / (X.std(0) + 1e-9)
    srcs = [s for s in SRC if any(r["source"] == s for r, _ in data)][1:]
    tg = [t for t in TGT if any(r["target"] == t for r, _ in data)][1:]
    D = np.array([[float(r["source"] == s) for s in srcs] + [float(r["target"] == t) for t in tg] for r, _ in data])
    dn = [f"src={s}" for s in srcs] + [f"tgt={t}" for t in tg]
    co = logit(np.column_stack([Z, D]), y, fnames + dn)
    md += ["", "## Logistic regression of follow (z-scored features, source and target dummies; reference = inkling)", "",
           "Standard errors treat rows as independent (rows share items and traces, so true uncertainty is larger).", "",
           "| term | coef | SE | z |", "|---|---|---|---|"]
    for k, (b, se) in co.items():
        md.append(f"| {k} | {b:+.2f} | {se:.2f} | {b/se:+.1f} |")
    co2 = logit(np.column_stack([Z]), y, fnames)
    md += ["", "Features only (no source/target dummies):", "", "| term | coef | SE | z |", "|---|---|---|---|"]
    for k, (b, se) in co2.items():
        md.append(f"| {k} | {b:+.2f} | {se:.2f} | {b/se:+.1f} |")
    # within-source inkling
    for s in SRC:
        sel = [i for i, (r, _) in enumerate(data) if r["source"] == s]
        if len(sel) > 30:
            c3 = logit(Z[sel], y[sel], fnames)
            md += ["", f"Within source {nm[s]} only (n={len(sel)}, all targets, features only):", "", "| term | coef | SE | z |", "|---|---|---|---|"]
            for k, (b, se) in c3.items():
                md.append(f"| {k} | {b:+.2f} | {se:.2f} | {b/se:+.1f} |")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "mechanism.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "mech"])
    ap.add_argument("--items", default=".runs/lb_items.jsonl")
    ap.add_argument("--workers", type=int, default=16)
    a = ap.parse_args()
    {"run": run, "mech": mech}[a.cmd](a)
