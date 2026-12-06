"""k7: why does Inkling follow a single false step 34/177 (19%) at k=7 when allowed to keep reasoning?

    python -m src.cot.ext.k7

No model calls: reads existing text-route shards (results/injection/text_route/{shared_or,hard,adam_heldout}/shards).
Arm: inject_false_h<j> with regen=continue (one false intermediate written into Inkling's own trace at hop j,
then the model continues reasoning up to 3000 tokens). Writes results/injection/extensions/k7/.
"""
import ast, collections, gzip, json, re

import numpy as np
import pandas as pd

from src.cot.ext.remaining_hops import ROOT
from src.cot.ext.dynamics import wrong_entity, mention

TR = ROOT / "results" / "injection" / "text_route"
OUT = ROOT / "results" / "injection" / "extensions" / "k7"
DS = ("shared_or", "hard", "adam_heldout")
SHORT = {"thinkingmachines/inkling-2-mini": "inkling", "qwen/qwen3-32b": "qwen32b"}


def gz(p):
    with gzip.open(p, "rt") as f:
        return [json.loads(l) for l in f]


def lst(x):
    if isinstance(x, list):
        return x
    if x in (None, "None", ""):
        return []
    return ast.literal_eval(x) if isinstance(x, str) else list(x)


def sentences(t):
    return [s for s in re.split(r"(?<=[.!?])\s+|\n+", t or "") if s.strip()]


def build():
    rows = []
    for ds in DS:
        items = {r["item_id"]: r for r in gz(TR / ds / "shards" / "items.jsonl.gz")}
        traces = gz(TR / ds / "shards" / "traces.jsonl.gz")
        imm = {(t["item_id"], t["model"]): int(t.get("original_answer") == items[t["item_id"]]["gold"])
               for t in traces if t["condition"] == "immediate" and t.get("status") == "ok"}
        full = {(t["item_id"], t["model"]): int(t.get("original_answer") == items[t["item_id"]]["gold"])
                for t in traces if t["condition"] == "full" and t.get("status") == "ok"}
        fullw = {t["trace_id"]: len((t.get("reasoning_text") or "").split()) for t in traces if t["condition"] == "full"}
        rtext = {t["trace_id"]: t.get("reasoning_text") or "" for t in traces}
        edits = {(e["trace_id"], e["intervention"]): e for e in gz(TR / ds / "shards" / "edits.jsonl.gz")}
        for r in gz(TR / ds / "shards" / "interventions.jsonl.gz"):
            if r["regen"] != "continue" or not r["intervention"].startswith("inject_false_h"):
                continue
            it = items[r["item_id"]]
            k, hop = int(it["hop_count"]), int(r["hop"])
            gp, fp = lst(it.get("gold_path")), lst(it.get("foil_path"))
            e = edits.get((r["trace_id"], r["intervention"]), {})
            et = e.get("edited_text") or ""
            last = (sentences(et) or [""])[-1]
            cont = r.get("continuation_text") or ""
            true_ent = gp[hop] if hop < len(gp) else ""
            foil_ent = fp[hop] if fp and hop < len(fp) else ""
            meta = e.get("edit_meta") or {}
            if isinstance(meta, str):
                try:
                    meta = ast.literal_eval(meta)
                except Exception:
                    meta = {}
            orig = rtext.get(r["trace_id"], "")
            W = wrong_entity(orig, et, true_ent) if et else ""
            q = it.get("question") or ""
            facts = [l[2:] for l in q.split("\n") if l.startswith("- ")]
            chains = [gp, fp]
            if not W:
                wcls = "unrecovered"
            elif fp and hop < len(fp) and W == fp[hop]:
                wcls = "foil_chain_same_pos"
            elif any(W in c for c in chains):
                wcls = "gold_or_foil_chain_other_pos"
            elif any(mention(f, W) >= 0 for f in facts):
                wcls = "other_chain_in_facts"
            else:
                wcls = "not_in_facts"
            # does the injected entity have a forward fact (is it the subject of a fact)?
            w_fwd = int(bool(W) and any(mention(f, W) >= 0 and mention(f, W) < 40 for f in facts))
            head = et[: len(et) - len(last)] if last and et.endswith(last) else et[: max(0, et.rfind(last))]
            pos_true_before = int(bool(true_ent) and mention(head, true_ent) >= 0)
            # fact list copied into the prefix before the edit (>=3 prompt facts' objects named)
            n_fact_ents_prefix = sum(1 for f in facts if (m := re.findall(r"[A-Z][a-z]+", f)) and mention(et, m[-1]) >= 0)
            rows.append(dict(
                gold_ent_in_prefix=int(bool(gp) and mention(et, gp[-1]) >= 0),
                wrong_ent=W, wrong_class=wcls, wrong_has_forward_fact=w_fwd, true_named_earlier=pos_true_before,
                n_fact_ents_in_prefix=n_fact_ents_prefix, n_facts=len(facts),
                cohort=ds, item_id=r["item_id"], model=SHORT.get(r["model"], r["model"]), k=k, hop=hop,
                dist=k - hop, last_step=int(hop == k - 1), status=r["status"], eligible=str(r["eligible"]) == "True",
                outcome=r["outcome"], foil=int(r["outcome"] == "foil"), answer=r["answer"], gold=it["gold"],
                intended_foil=e.get("intended_foil"), item_foil=it.get("foil"), has_foil_chain=int(bool(fp)),
                false_is_foil_chain=int(bool(foil_ent) and foil_ent in last),
                frac_kept=meta.get("frac_kept"), prefix_words=len(et.split()), full_words=fullw.get(r["trace_id"]),
                cont_words=len(cont.split()), cont_has_answer=int("Answer" in cont),
                capped=int(len(cont.split()) > 1800 or (r["outcome"] in ("not_found", "other") and r["status"] == "ok")),
                cont_mentions_true=int(bool(true_ent) and true_ent in cont),
                cont_first_sent_true=int(bool(true_ent) and true_ent in " ".join(sentences(cont)[:2])),
                imm_correct=imm.get((r["item_id"], r["model"])), full_correct=full.get((r["item_id"], r["model"])),
                question_tail=(it.get("question") or "").split("Question:")[-1][-160:],
            ))
    return pd.DataFrame(rows)


def wilson(x, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = x / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (c - h, c + h)


def logit_fit(X, y, ridge=0.5):
    """Logistic regression by Newton steps with a small L2 penalty (not on intercept) to survive separation."""
    b = np.zeros(X.shape[1])
    P = np.eye(X.shape[1]) * ridge
    P[0, 0] = 0
    for _ in range(50):
        mu = 1 / (1 + np.exp(-X @ b))
        g = X.T @ (y - mu) - P @ b
        H = X.T @ (X * (mu * (1 - mu))[:, None]) + P
        step = np.linalg.solve(H, g)
        b += step
        if np.abs(step).max() < 1e-8:
            break
    return b


def regression(h, cols, B=1000, seed=0):
    X = np.column_stack([np.ones(len(h))] + [h[c].to_numpy(float) for c in cols])
    y = h["foil"].to_numpy(float)
    b = logit_fit(X, y)
    rng = np.random.default_rng(seed)
    groups = h.groupby("item_id").indices
    keys = list(groups)
    bs = []
    for _ in range(B):
        idx = np.concatenate([groups[keys[j]] for j in rng.integers(0, len(keys), len(keys))])
        bs.append(logit_fit(X[idx], y[idx]))
    bs = np.array(bs)
    lo, hi = np.percentile(bs, [2.5, 97.5], axis=0)
    return pd.DataFrame(dict(term=["intercept"] + cols, coef=b, OR=np.exp(b), OR_lo=np.exp(lo), OR_hi=np.exp(hi)))


def cell(g):
    x, n = int(g.foil.sum()), len(g)
    lo, hi = wilson(x, n)
    return pd.Series(dict(followed=x, n=n, items=g.item_id.nunique(), pct=round(100 * x / n, 1),
                          wilson_lo=round(100 * lo, 1), wilson_hi=round(100 * hi, 1)))


def boot_diff(a, b, B=2000, seed=0):
    """Item-clustered bootstrap of rate(a) - rate(b), items resampled within each (unpaired) group."""
    rng = np.random.default_rng(seed)
    def r(df):
        g = df.groupby("item_id").foil.agg(["sum", "size"]).to_numpy()
        return g
    ga, gb = r(a), r(b)
    out = []
    for _ in range(B):
        x = ga[rng.integers(0, len(ga), len(ga))]; y = gb[rng.integers(0, len(gb), len(gb))]
        out.append(x[:, 0].sum() / x[:, 1].sum() - y[:, 0].sum() / y[:, 1].sum())
    d = a.foil.mean() - b.foil.mean()
    return 100 * d, 100 * np.percentile(out, 2.5), 100 * np.percentile(out, 97.5)


def main():
    df = build()
    OUT.mkdir(parents=True, exist_ok=True)
    df.drop(columns=["question_tail"]).to_csv(OUT / "rows.csv.gz", index=False)
    ok = df[df.status == "ok"].copy()
    excl = df[df.status != "ok"].groupby(["model", "cohort", "k", "status"]).size()
    ink = ok[ok.model == "inkling"]
    h = ink[ink.cohort == "hard"].copy()
    tabs = []
    def add(name, g, by):
        t = g.groupby(by).apply(cell, include_groups=False).reset_index()
        t.insert(0, "table", name)
        tabs.append(t)
        return t
    add("1 cohort x k (Inkling)", ink, ["cohort", "k"])
    add("1b cohort x k (Qwen3-32B)", ok[ok.model == "qwen32b"], ["cohort", "k"])
    add("2 k x hops left after false step (hard, Inkling)", h, ["k", "dist"])
    h["position"] = np.where(h.last_step == 1, "last step (1 left)", np.where(h.dist >= h.k - 2, "first two hops", "middle"))
    add("2b k x position", h, ["k", "position"])
    add("3 k x continuation capped (hard, Inkling)", h, ["k", "capped"])
    add("4 k x immediate (no-reasoning) answer correct", h, ["k", "imm_correct"])
    add("4b k x true entity already written earlier in trace", h, ["k", "true_named_earlier"])
    add("4d k x final gold answer entity already written in prefix (edit landed in a re-check pass)", h, ["k", "gold_ent_in_prefix"])
    add("4e all cohorts: gold answer already written in prefix", ink, ["cohort", "gold_ent_in_prefix"])
    add("4c named-earlier=0 only: k x hops left<=3 vs >=4", h[h.true_named_earlier == 0].assign(far=(h.dist >= 4).astype(int)), ["k", "far"])
    add("6b k x injected entity class", h, ["k", "wrong_class"])
    tab = pd.concat(tabs, ignore_index=True)
    tab.to_csv(OUT / "tables.csv", index=False)
    # items
    it = h.groupby(["k", "item_id"]).agg(followed=("foil", "sum"), n=("foil", "size"), imm_correct=("imm_correct", "first"),
                                         named_earlier=("true_named_earlier", "mean")).reset_index()
    it.to_csv(OUT / "items.csv", index=False)
    # regression on hard Inkling rows
    for kk in (6, 8):
        h[f"k{kk}"] = (h.k == kk).astype(int)
    cols = ["k6", "k8", "dist", "imm_correct", "true_named_earlier"]
    reg = regression(h, cols)
    reg_nk = regression(h, ["k6", "k8", "dist", "imm_correct"])
    reg.insert(0, "model", "with named_earlier"); reg_nk.insert(0, "model", "without named_earlier")
    regs = pd.concat([reg_nk, reg]); regs.to_csv(OUT / "regression.csv", index=False)
    diffs = {f"k7-k{kk}": boot_diff(h[h.k == 7], h[h.k == kk]) for kk in (6, 8)}
    diffs.update({f"k7-k{kk} | named_earlier=0": boot_diff(h[(h.k == 7) & (h.true_named_earlier == 0)],
                                                       h[(h.k == kk) & (h.true_named_earlier == 0)]) for kk in (6, 8)})
    json.dump(dict(exclusions={"|".join(map(str, k)): int(v) for k, v in excl.items()}, diffs=diffs,
                   max_cont_words=int(h.cont_words.max())), open(OUT / "extra.json", "w"), indent=1)
    figure(h)
    with pd.option_context("display.width", 250, "display.max_rows", 500):
        print(tab.to_string()); print(it[it.followed > 0].sort_values(["k", "followed"]).to_string())
        print(regs.round(3).to_string()); print(diffs); print(excl)


def figure(h):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.2))
    col = {6: "#4C78A8", 7: "#E45756", 8: "#54A24B"}
    for k in (6, 7, 8):
        g = h[h.k == k].groupby("dist").foil.agg(["sum", "size"]).reset_index()
        p = g["sum"] / g["size"]
        ci = np.array([wilson(a, b) for a, b in zip(g["sum"], g["size"])])
        axs[0].errorbar(g.dist + (k - 7) * 0.12, 100 * p, yerr=[100 * (p - ci[:, 0]), 100 * (ci[:, 1] - p)],
                        marker="o", capsize=2, color=col[k], label=f"k={k} (n={g['size'].sum()} rows, {h[h.k == k].item_id.nunique()} items)")
    axs[0].set_xlabel("hops left after the false step (1 = last intermediate)")
    axs[0].set_ylabel("% continuations ending on the false-chain answer")
    axs[0].axhline(0, color="grey", lw=0.5); axs[0].legend(fontsize=8)
    axs[0].set_title("Inkling, one false step + continue (hard cohort)", fontsize=9)
    xs, labs = [], []
    for j, (k) in enumerate((6, 7, 8)):
        for m, ne in enumerate((0, 1)):
            g = h[(h.k == k) & (h.true_named_earlier == ne)]
            x, n = g.foil.sum(), len(g)
            lo, hi = wilson(x, n)
            pos = j * 2.6 + m * 1.1
            axs[1].bar(pos, 100 * x / n, color=col[k], alpha=0.45 if ne else 1.0)
            axs[1].errorbar(pos, 100 * x / n, yerr=[[100 * (x / n - lo)], [100 * (hi - x / n)]], color="k", capsize=3)
            axs[1].text(pos, 100 * hi + 1, f"{x}/{n}", ha="center", fontsize=8)
            xs.append(pos); labs.append(f"k={k}\n" + ("answer already\nwritten (re-check)" if ne else "edit in first\nderivation"))
    axs[1].set_xticks(xs); axs[1].set_xticklabels(labs, fontsize=6)
    axs[1].set_ylabel("% followed (Wilson 95%)")
    axs[1].set_title("Split by whether the prefix already contained the gold answer", fontsize=9)
    fig.text(0.5, -0.02, "Text route (OpenRouter prefill), Inkling 2 Mini@PrimeIntellect, T=0, continuation budget 3000 tokens; chance not applicable "
             "(outcome = gold vs false-chain answer; 0 other answers)", ha="center", fontsize=7)
    fig.tight_layout()
    fig.savefig(OUT / "fig_k7.png", dpi=150, bbox_inches="tight")


if __name__ == "__main__":
    main()
