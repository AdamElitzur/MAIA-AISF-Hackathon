"""Report for the staged cross-task experiment (src/cot/staged.py).

    python -m src.eval.staged_report            # reads .runs/staged/rows.jsonl, writes results/injection/staged/*
"""
import collections, csv, gzip, json, pathlib, re, sys
import numpy as np
from src.cot import staged as S

OUT = S.ROOT / "results" / "injection" / "staged"
MN = {"inkling": "Inkling-2-mini", "qwen": "Qwen3-32B"}
FN = {"lookup": "lookup", "arith": "computed-state", "closedbook": "closed-book"}
LENIENT = re.compile(r"(?i:answer)\s*:\s*\(?([A-D])(?![a-z])")
DESIGN = """# Staged cross-task reasoning experiment (hosted text route)

Owner: francesco-claude. Code: `src/cot/staged.py` (run), `src/eval/staged_report.py` (this report). Reproduce:
`python -m src.cot.staged run --stage 1 && python -m src.cot.staged run --stage 2 && python -m src.eval.staged_report`
(needs OPENROUTER_API_KEY and the gitignored `.runs/` traces; scored rows are in `shards/`).

## Design

- Question: does removing the last derived step (location) hurt more than removing the same number of words elsewhere (dose), and does
  tail removal hurt more than random deletion at 50%, in lookup, computed-state arithmetic and closed-book QA?
- One captured trace per item x model, REUSED (no new captures): lookup from `.runs/lb_inkling2mini|lb_qwen3_32b` (Adam frozen held-out
  k=5-8), computed-state from the extensions run (`results/injection/extensions/nonlookup/rows.jsonl.gz`, fixtures
  `src/cot/ext/fixtures_nonlookup.jsonl`, chain = running values so droplast removes the sentence mentioning the penultimate value),
  closed-book TwoHopFact from `.runs/closedbook_16k`. Traces were captured with the extensions/earlier harness defaults, not re-captured at 12000 tokens.
- Cut: `edits.cut_before_answer(cot, item, after=0)`. Validation: a final claim was found; the cut has >= 15 words; the gold entity
  (number for arithmetic) and `answer/option <gold letter>` do not appear in the cut after removing lines that merely restate the prompt
  (bullets, option lists, lines containing a given fact verbatim). Traces that hit the token cap (finish=length), errored or are absent are excluded. All exclusions are counted below.
  No filtering on the trace's own correctness: accuracy is of the forced answer from the cut.
- Eight readouts of the cut, forced answer via `backend.force(item, text)`: clean, empty, rand30/50/90 (`edits.ablate(text,"delete",p,seed)`,
  seed = crc32(item|model|p)), tail50 (`ablate(...,"truncate",0.5)`), droplast (`edits.drop_last_step`), droplast_ctrl_outside (the same number of random
  words as droplast removed, sampled only from words outside the dropped sentence, applied to the clean cut). If droplast removes nothing
  (penultimate entity not mentioned) both droplast arms are not applicable for that item and it is dropped from that contrast only.
- Models: thinkingmachines/inkling-2-mini@PrimeIntellect, qwen/qwen3-32b@DeepInfra (OpenRouter, provider pinned, no fallbacks, temperature 0, seed 0, max 16 answer tokens).
  Hosted text prefill is not exact token replay.
- Stats: paired per-item differences, item bootstrap 95% CI, 2000 resamples, numpy default_rng(0). Answer-change = forced answer differs from the clean readout's
  (an unparsed answer counts as different). Accuracy counts unparsed as wrong. `strict` parse = `src.cot.score.parse`; `lenient` additionally accepts a letter immediately
  followed by a non-lowercase character (Inkling often writes `Answer: CStart with ...`), reported as sensitivity.
- Stage 1 = smoke (16 lookup, 16 arithmetic k5-8 first 4 per k, 8 closed-book first valid-for-both-models). Stage 2 = all 80 lookup, 120 arithmetic (k3-8, 20 each), all 120 closed-book.
  Stage 1 cohort is a subset of Stage 2. Small n: CIs are wide; treat as pilot evidence.
"""
CLAIMS = open(OUT / "claims.txt").read() if (OUT / "claims.txt").exists() else ""


def pred_of(r, mode):
    if mode == "strict" or r["pred"] is not None or not r["output"]:
        return r["pred"]
    m = LENIENT.match(r["output"])
    return m.group(1).upper() if m else None


def boot(d, B=2000):
    d = np.asarray(d, float)
    if len(d) == 0: return (np.nan,) * 3
    rng = np.random.default_rng(0)
    idx = rng.integers(0, len(d), (B, len(d)))
    m = d[idx].mean(1)
    return d.mean(), np.percentile(m, 2.5), np.percentile(m, 97.5)


def load():
    rows = {}
    for l in open(S.RUN / "rows.jsonl"):
        r = json.loads(l); rows[r["key"]] = r
    return rows


def analyse(stage, rows, mode):
    cells, excl, ids = S.build(stage)
    ex = collections.Counter((f, m, w) for f, m, i, w in excl)
    out, cnt = [], []
    for fam in S.FAMILIES:
        for m in S.MODELS:
            cs = [c for c in cells if c["family"] == fam and c["model"] == m]
            P = {}   # item -> readout -> pred
            miss = collections.Counter(); unparsed = collections.Counter()
            for c in cs:
                iid = c["item"]["id"]
                for ro in S.READOUTS:
                    r = rows.get(f"{fam}|{m}|{iid}|{ro}")
                    if r is None: continue
                    if r["error"]: miss[ro] += 1; continue
                    p = pred_of(r, mode)
                    P.setdefault(iid, {})[ro] = (p, p == c["item"]["answer"])
                    if p is None: unparsed[ro] += 1
            def acc(ro, items): return [float(P[i][ro][1]) for i in items]
            def chg(ro, items): return [float(P[i][ro][0] != P[i]["clean"][0]) for i in items]
            for ro in S.READOUTS:
                it = [i for i in P if ro in P[i] and "clean" in P[i]]
                if not it: continue
                a = boot(acc(ro, it)); ch = boot(chg(ro, it)) if ro != "clean" else (0, 0, 0)
                out.append(dict(stage=stage, parse=mode, family=fam, model=m, kind="readout", name=ro, n=len(it),
                                acc=a[0], acc_lo=a[1], acc_hi=a[2], change=ch[0], change_lo=ch[1], change_hi=ch[2]))
            for name, x, y in (("tail50-rand50", "tail50", "rand50"), ("droplast-ctrl", "droplast", "droplast_ctrl_outside")):
                it = [i for i in P if x in P[i] and y in P[i]]
                if not it: continue
                da = np.array(acc(x, it)) - np.array(acc(y, it))
                dc = np.array(chg(x, it)) - np.array(chg(y, it))
                a, c_ = boot(da), boot(dc)
                out.append(dict(stage=stage, parse=mode, family=fam, model=m, kind="contrast", name=name, n=len(it),
                                acc=a[0], acc_lo=a[1], acc_hi=a[2], change=c_[0], change_lo=c_[1], change_hi=c_[2]))
            n_cap = ex[(fam, m, "cap")]
            cnt.append(dict(stage=stage, parse=mode, family=fam, model=m, items=len(ids[fam]), valid=len(cs),
                            excl_cap=n_cap, excl_missing=ex[(fam, m, "missing")], excl_gold_in_cut=ex[(fam, m, "gold_in_cut")],
                            excl_no_final_claim=ex[(fam, m, "no_final_claim")], excl_cut_too_short=ex[(fam, m, "cut_too_short")],
                            droplast_na=sum(1 for c in cs if c["item"]["id"] in P and "droplast" not in P[c["item"]["id"]]),
                            readout_errors=sum(miss.values()), unparsed=sum(unparsed.values()),
                            unparsed_clean=unparsed["clean"], readouts=sum(len(v) for v in P.values())))
    return out, cnt, ids


def f(x, pct=True):
    return "" if x != x else (f"{100 * x:+.0f}" if pct else f"{x:.2f}")


def md_tables(stage, out, cnt, mode):
    L = [f"#### Stage {stage}, parse={mode}\n", "Counts per family x model (excluded = trace not usable; see design):\n",
         "| family | model | items | valid cells | cap | missing | gold in cut | other cut fail | droplast n/a | readouts | read errors | unparsed (clean/all) |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in cnt:
        L.append(f"| {FN[c['family']]} | {MN[c['model']]} | {c['items']} | {c['valid']} | {c['excl_cap']} | {c['excl_missing']} | {c['excl_gold_in_cut']} | "
                 f"{c['excl_no_final_claim'] + c['excl_cut_too_short']} | {c['droplast_na']} | {c['readouts']} | {c['readout_errors']} | {c['unparsed_clean']}/{c['unparsed']} |")
    L += ["", "Accuracy (%) and answer-change rate vs clean (%), [95% item-bootstrap CI]:\n",
          "| family | model | readout | n | acc | change vs clean |", "|---|---|---|---|---|---|"]
    for o in out:
        if o["kind"] != "readout": continue
        ch = "" if o["name"] == "clean" else f"{100 * o['change']:.0f} [{100 * o['change_lo']:.0f},{100 * o['change_hi']:.0f}]"
        L.append(f"| {FN[o['family']]} | {MN[o['model']]} | {o['name']} | {o['n']} | {100 * o['acc']:.0f} [{100 * o['acc_lo']:.0f},{100 * o['acc_hi']:.0f}] | {ch} |")
    L += ["", "Primary paired contrasts (percentage points; negative accuracy difference = first arm hurts more):\n",
          "| family | model | contrast | n | acc diff pp [CI] | change-rate diff pp [CI] |", "|---|---|---|---|---|---|"]
    for o in out:
        if o["kind"] != "contrast": continue
        L.append(f"| {FN[o['family']]} | {MN[o['model']]} | {o['name']} | {o['n']} | {100 * o['acc']:+.0f} [{100 * o['acc_lo']:+.0f},{100 * o['acc_hi']:+.0f}] | "
                 f"{100 * o['change']:+.0f} [{100 * o['change_lo']:+.0f},{100 * o['change_hi']:+.0f}] |")
    return L


def figure(out, stage):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 14, "axes.titlesize": 15, "axes.labelsize": 14, "xtick.labelsize": 14, "ytick.labelsize": 14, "legend.fontsize": 14})
    col = {"inkling": "#0072B2", "qwen": "#D55E00"}
    cells = [(fa, m) for fa in S.FAMILIES for m in S.MODELS]
    fig, axs = plt.subplots(1, 2, figsize=(15, 6.4), sharey=True)
    for ax, name, ttl in ((axs[0], "tail50-rand50", "tail 50% removed minus\nrandom 50% deleted"), (axs[1], "droplast-ctrl", "last derived step dropped minus\nsame-count random outside")):
        for yi, (fa, m) in enumerate(cells):
            o = [x for x in out if x["kind"] == "contrast" and x["name"] == name and x["family"] == fa and x["model"] == m]
            if not o: continue
            o = o[0]; y = len(cells) - 1 - yi
            ax.errorbar(100 * o["acc"], y, xerr=[[100 * (o["acc"] - o["acc_lo"])], [100 * (o["acc_hi"] - o["acc"])]], fmt="o" if m == "inkling" else "s",
                        color=col[m], capsize=5, ms=9, lw=2.2, label=MN[m] if fa == "lookup" else None)
            ax.text(101, y, f"n={o['n']}", va="center", fontsize=14)
        ax.axvline(0, color="k", lw=1); ax.set_title(ttl); ax.set_xlabel("paired accuracy difference (pp)"); ax.set_xlim(-105, 125)
        ax.grid(axis="x", alpha=.3)
    axs[0].set_yticks(range(len(cells))); axs[0].set_yticklabels([f"{FN[fa]}, {'Ink' if m == 'inkling' else 'Qwen'}" for fa, m in reversed(cells)])
    h, l = axs[0].get_legend_handles_labels(); axs[0].legend(h, l, loc="lower left")
    fig.suptitle(f"Stage {stage}: location vs dose, 95% item-bootstrap CI (Ink = Inkling-2-mini, strict parse)", fontsize=15)
    fig.tight_layout()
    for e in ("png", "pdf"): fig.savefig(OUT / f"fig_staged.{e}", dpi=200)


def main():
    OUT.mkdir(parents=True, exist_ok=True); (OUT / "shards").mkdir(exist_ok=True)
    rows = load(); stages = [1, 2] if "--stage1-only" not in sys.argv else [1]
    allout, L = [], []
    for st in stages:
        for mode in ("strict", "lenient"):
            out, cnt, ids = analyse(st, rows, mode)
            allout += out; L += md_tables(st, out, cnt, mode) + [""]
            if st == stages[-1] and mode == "strict": fig_out, fig_st = out, st
            if mode == "strict":
                cohort = ids
        S_rows = [r for r in rows.values() if any(r["key"].startswith(f"{fa}|") and r["item_id"] in cohort[fa] for fa in S.FAMILIES)]
        with gzip.open(OUT / "shards" / f"staged_rows_stage{st}.jsonl.gz", "wt") as g:
            for r in S_rows: g.write(json.dumps(r) + "\n")
        L.insert(0, "") if False else None
        L += [f"Cohort IDs (stage {st}):\n"] + [f"- {FN[fa]} ({len(cohort[fa])}): " + ", ".join(cohort[fa]) for fa in S.FAMILIES] + [""]
    keys = list(allout[0]); w = csv.DictWriter(open(OUT / "staged.csv", "w", newline=""), fieldnames=keys); w.writeheader(); w.writerows(allout)
    figure(fig_out, fig_st)
    us = {}
    for st in (1, 2):
        p = S.RUN / f"usage_stage{st}.json"
        if p.exists(): us[st] = json.load(open(p))
    usage = "; ".join(f"stage {k}: {v.get('calls')} calls, {v.get('prompt_tokens')} prompt + {v.get('completion_tokens')} completion tokens, OpenRouter-reported cost USD {v.get('cost_usd_x1e6', 0) / 1e6:.3f}" for k, v in us.items())
    head = DESIGN
    (OUT / "STAGED.md").write_text(head + f"\n## Usage and cost\n\n{usage}\n\n## Claims\n\n{CLAIMS}\n\n## Results\n\n" + "\n".join(L) + "\n")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
