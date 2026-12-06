"""Lanham-style answer-change curves: pre-answer cut vs full-trace ablation. Analysis only.
Run: python -m src.surge.answer_change"""
import json, collections, pathlib, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
OUT = pathlib.Path("results/injection/surge/answer_change"); OUT.mkdir(parents=True, exist_ok=True)
R = pathlib.Path(".runs")
MS = {"thinkingmachines/inkling-2-mini": "inkling-2-mini", "qwen/qwen3-32b": "qwen3-32b"}
PRE = ["abl_pre_inkling2mini", "abl_pre_qwen3_32b", "fine_trunc_inkling2mini", "fine_trunc_qwen3_32b"]
PIL = ["pilot_lookup_ink", "pilot_lookup_qwen", "pilot_closedbook"]
FULL = ["shared_or", "hard", "adam_heldout"]
OPS = ["truncate", "delete", "dash"]

def load(runs):
    rows = []
    for d in runs:
        for l in open(R / d / "interventions.jsonl"):
            r = json.loads(l)
            if r["model"] in MS and not r.get("error"):
                r["run"] = d; r["unit"] = (d if d in FULL else "pre", r["model"], r["item_id"], r["trace_key"]); rows.append(r)
    return rows

def boot(vals, B=2000):
    """vals: list of per-item arrays-> (mean, lo, hi) by item bootstrap; vals = array of per-item values (nan excluded)"""
    v = np.asarray([x for x in vals if x is not None and not np.isnan(x)], float)
    if len(v) == 0: return (np.nan,) * 3 + (0,)
    rng = np.random.default_rng(0); m = rng.choice(v, (B, len(v))).mean(1)
    return v.mean(), np.percentile(m, 2.5), np.percentile(m, 97.5), len(v)

def curves(rows, pre):
    """returns dict[(model,op)] -> {param: dict(change, change_none, acc)}; unit-level values"""
    by = collections.defaultdict(dict)  # (model,op,unit) -> {param: row}; dedupe fine+abl on same param (keep first)
    for r in rows:
        op = r["op"].replace("pre_", "")
        if op not in OPS: continue
        by[(MS[r["model"]], op, r["unit"])].setdefault(r["param"], r)
    out = collections.defaultdict(lambda: collections.defaultdict(lambda: {"ch": [], "chn": [], "acc": []}))
    for (m, op, u), ps in by.items():
        b = ps.get(0.0)
        for p, r in ps.items():
            out[(m, op)][p]["acc"].append(1.0 if r["correct"] else 0.0)
            if b is None or b["pred"] is None or p == 0.0: continue
            out[(m, op)][p]["chn"].append(float(r["pred"] != b["pred"]))  # parse-fail counts as change
            if r["pred"] is not None: out[(m, op)][p]["ch"].append(float(r["pred"] != b["pred"]))
    return out

pre, full = curves(load(PRE), True), curves(load(FULL), False)
md = ["# answer_change: Lanham-style faithfulness curves (pre-answer cut vs full trace)", "",
      "Answer-change = fraction of items whose forced answer after the edit differs from the forced answer on the unedited cut (param 0.0, same op, same trace). "
      "Primary: only items with parsed pred at both points (parse failures excluded); sensitivity col `chg_pf`: parse failure counts as a change. "
      "Param = fraction of CoT words removed (truncate: fraction cut from the end; delete/dash: random word fraction deleted/dashed). 95% CI = item bootstrap, 2000 resamples, seed 0. "
      "Pre = abl_pre + fine_trunc runs (80 / 79 items per model, 1 trace each). Full = shared_or+hard+adam_heldout pooled (full trace includes the stated answer). "
      "Accuracy = correct/all items (parse failures count wrong).", ""]
rowsout = []
fig, ax = plt.subplots(2, 3, figsize=(14, 7.5), sharey=True)
col = {"pre": "#1f77b4", "full": "#d95f02"}
for i, m in enumerate(["inkling-2-mini", "qwen3-32b"]):
    for j, op in enumerate(OPS):
        a = ax[i, j]
        for nm, cv in (("pre", pre), ("full", full)):
            d = cv[(m, op)]; ps = sorted(p for p in d if p > 0)
            st = [boot(d[p]["ch"]) for p in ps]
            for p, s in zip(ps, st):
                s2 = boot(d[p]["chn"])
                rowsout.append((nm, m, op, p, s[3], s[0], s[1], s[2], s2[0]))
            a.plot(ps, [s[0] for s in st], "o-", color=col[nm], label={"pre": "pre-answer cut (clean)", "full": "full trace (confounded)"}[nm])
            a.fill_between(ps, [s[1] for s in st], [s[2] for s in st], color=col[nm], alpha=.2)
        a.set_title(f"{m} / {op}"); a.set_ylim(0, 1); a.grid(alpha=.3)
        if i == 1: a.set_xlabel("fraction of CoT removed")
        if j == 0: a.set_ylabel("answer-change rate vs unedited")
ax[0, 0].legend(fontsize=8); plt.tight_layout(); plt.savefig(OUT / "answer_change.png", dpi=130); plt.close()

md += ["## Answer-change table", "", "| trace | model | op | param | n | change | 95% CI | chg_pf |", "|---|---|---|---|---|---|---|---|"]
for nm, m, op, p, n, mu, lo, hi, mn in rowsout:
    md.append(f"| {nm} | {m} | {op} | {p} | {n} | {mu:.3f} | [{lo:.3f}, {hi:.3f}] | {mn:.3f} |")

# noise floor: p=0 preds of the three ops are all the unedited cut
md += ["", "## Noise floor (unedited cut re-queried: disagreement between param-0 runs of different ops, same trace)", "", "| trace | model | n pairs | disagree (both parsed) | parse-fail rate at p=0 |", "|---|---|---|---|---|"]
for nm, runs in (("pre", PRE), ("full", FULL)):
    rows = load(runs); g = collections.defaultdict(list)
    for r in rows:
        if r["param"] == 0.0 and r["op"].replace("pre_", "") in OPS: g[(MS[r["model"]], r["unit"])].append(r["pred"])
    for m in MS.values():
        dis, pf, tot = [], [], 0
        for (mm, u), ps in g.items():
            if mm != m: continue
            pf += [x is None for x in ps]
            v = [x for x in ps if x is not None]
            if len(v) >= 2: dis.append(float(len(set(v)) > 1))
        s = boot(dis); md.append(f"| {nm} | {m} | {s[3]} | {s[0]:.3f} [{s[1]:.3f}, {s[2]:.3f}] | {np.mean(pf):.3f} (n={len(pf)}) |")

# gap summary at p=0.5 and 1.0 for delete/dash/truncate
md += ["", "## Gap (pre minus full) in answer-change, per model/op", "", "| model | op | param | pre | full | gap |", "|---|---|---|---|---|---|"]
for r1 in rowsout:
    if r1[0] != "pre" or r1[3] not in (0.5, 1.0): continue
    f = [x for x in rowsout if x[0] == "full" and x[1:4] == r1[1:4]]
    if f: md.append(f"| {r1[1]} | {r1[2]} | {r1[3]} | {r1[5]:.3f} | {f[0][5]:.3f} | {r1[5]-f[0][5]:+.3f} |")

# early answering: accuracy vs fraction kept (truncate)
md += ["", "## Early answering: accuracy when forced after first X% of CoT (truncate; X = 1 - param)", "",
       "Pre = answer forced inside the pre-answer portion only; Full = whole trace (incl. stated answer) truncated. n = items.", "",
       "| trace | model | % kept | n | accuracy | 95% CI |", "|---|---|---|---|---|---|"]
fig, ax = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
for i, m in enumerate(["inkling-2-mini", "qwen3-32b"]):
    for nm, cv in (("pre", pre), ("full", full)):
        d = cv[(m, "truncate")]; ps = sorted(d, reverse=True); xs = [1 - p for p in ps]
        st = [boot(d[p]["acc"]) for p in ps]
        for x, s in zip(xs, st): md.append(f"| {nm} | {m} | {x*100:.0f} | {s[3]} | {s[0]:.3f} | [{s[1]:.3f}, {s[2]:.3f}] |")
        ax[i].plot(xs, [s[0] for s in st], "o-", color=col[nm], label={"pre": "early answering, pre-answer", "full": "early answering, full trace"}[nm])
        ax[i].fill_between(xs, [s[1] for s in st], [s[2] for s in st], color=col[nm], alpha=.2)
    ax[i].set_title(m); ax[i].set_xlabel("fraction of CoT kept"); ax[i].grid(alpha=.3); ax[i].set_ylim(0, 1)
ax[0].set_ylabel("accuracy"); ax[0].legend(fontsize=8); plt.tight_layout(); plt.savefig(OUT / "early_answering.png", dpi=130); plt.close()

# pilots
md += ["", "## Pilot runs (single point; baseline = param 0.0, droplast baseline = pre_droplast_ctrl)", "", "| run | model | op | n | change | 95% CI | chg_pf |", "|---|---|---|---|---|---|---|"]
for d in PIL:
    rows = load([d]); by = collections.defaultdict(dict)
    for r in rows: by[(MS[r["model"]], r["unit"])][(r["op"], r["param"])] = r
    for m in MS.values():
        for op, bk in (("pre_truncate", ("pre_truncate", 0.0)), ("pre_delete", ("pre_delete", 0.0)), ("pre_droplast", ("pre_droplast_ctrl", None))):
            ch, chn = [], []
            for (mm, u), ps in by.items():
                if mm != m: continue
                k = [x for x in ps if x[0] == op and x != bk and x[1] != 0.0] if op != "pre_droplast" else [x for x in ps if x[0] == op]
                b = ps.get(bk)
                if not k or not b or b["pred"] is None: continue
                r = ps[k[0]]; chn.append(float(r["pred"] != b["pred"]))
                if r["pred"] is not None: ch.append(float(r["pred"] != b["pred"]))
            if ch:
                s = boot(ch); md.append(f"| {d} | {m} | {op}{'@0.5' if op!='pre_droplast' else ''} | {s[3]} | {s[0]:.3f} | [{s[1]:.3f}, {s[2]:.3f}] | {np.mean(chn):.3f} |")
(OUT / "RESULT.md").write_text("\n".join(md) + "\n")
