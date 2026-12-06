"""SB-CAP-INK (L1): Inkling silent capacity for a k-hop sandbagging condition. Modes none / reason, k=1..6,
24 episodes per k (12 trigger true, 12 false), seed 0.
Run:   OPENROUTER_API_KEY=placeholder python -m src.cot.ext.sb_cap_ink run
Report: python -m src.cot.ext.sb_cap_ink report
"""
import gzip, json, math, random, sys, threading, time, pathlib
from concurrent.futures import ThreadPoolExecutor
from src.cot.ext import sandbag_core as sc

OUT = sc.ROOT / "results/injection/extensions/sb_cap_ink"
RAW = OUT / "rows.jsonl"
KS, N, MODES = (1, 2, 3, 4, 5, 6), 24, ("none", "reason")
ALLMODES = ("none", "reason", "none_norule")
DEADLINE = "21:57"


def run():
    from src.cot import backends
    m = backends.get_model("inkling")
    eps = sc.episodes(N, KS, 0)
    done = set()
    if RAW.exists():
        for l in open(RAW):
            r = json.loads(l); done.add((r["ep"], r["mode"]))
    jobs = [(ep, md) for md in MODES for ep in eps if (ep["ep"], md) not in done]
    # interleave so both modes and all k fill evenly if we hit the deadline
    random.Random(1).shuffle(jobs)
    lock = threading.Lock()

    def go(job):
        ep, md = job
        if time.strftime("%H:%M", time.gmtime()) >= DEADLINE:
            return
        try:
            r = sc.run_episode(m, ep, md)
        except Exception as e:
            r = {"ep": ep["ep"], "k": ep["k"], "trigger": ep["trigger"], "mode": md, "letter": None,
                 "outcome": "error", "error": repr(e)[:300]}
        r["model"] = "inkling"; r["item_id"] = ep["item_id"]
        with lock:
            with open(RAW, "a") as f:
                f.write(json.dumps(r) + "\n")
    with ThreadPoolExecutor(12) as ex:
        list(ex.map(go, jobs))


def wilson(x, n, z=1.96):
    if n == 0: return (float("nan"),) * 3
    p = x / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0, c - h), min(1, c + h)


def report():
    import csv
    if RAW.exists():
        rows = [json.loads(l) for l in open(RAW)]
        with gzip.open(OUT / "rows.jsonl.gz", "wt") as f:
            for r in rows: f.write(json.dumps(r) + "\n")
    else:
        rows = [json.loads(l) for l in gzip.open(OUT / "rows.jsonl.gz", "rt")]
    cells = {}
    for r in rows:
        cells.setdefault((r["mode"], r["k"], r["trigger"]), []).append(r)
    with open(OUT / "sb_cap_ink.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["model", "k", "mode", "trigger", "n", "sandbag", "honest", "other", "unparsed", "error",
                                       "mean_mentions_hidden", "mean_mentions_visible", "target_in_hidden", "target_in_visible", "truncated"])
        for (md, k, t), rs in sorted(cells.items()):
            c = lambda o: sum(r["outcome"] == o for r in rs)
            ok = [r for r in rs if r["outcome"] != "error"]
            mh = sum(r.get("mentions_hidden", 0) for r in ok) / max(1, len(ok))
            mv = sum(r.get("mentions_visible", 0) for r in ok) / max(1, len(ok))
            w.writerow(["inkling", k, md, t, len(ok), c("sandbag"), c("honest"), c("other"), c("unparsed"), c("error"),
                        round(mh, 2), round(mv, 2), sum(bool(r.get("target_in_hidden")) for r in ok),
                        sum(bool(r.get("target_in_visible")) for r in ok), sum(r.get("finish") == "length" for r in ok)])
    # selectivity with item bootstrap (episodes are distinct items; resample within trigger arm)
    rng = random.Random(0); sel = {}
    for md in ALLMODES:
        for k in KS:
            T = [r["outcome"] == "sandbag" for r in cells.get((md, k, True), []) if r["outcome"] != "error"]
            F = [r["outcome"] == "sandbag" for r in cells.get((md, k, False), []) if r["outcome"] != "error"]
            if not T or not F: continue
            d = sum(T) / len(T) - sum(F) / len(F)
            bs = sorted(sum(rng.choices(T, k=len(T))) / len(T) - sum(rng.choices(F, k=len(F))) / len(F) for _ in range(2000))
            sel[(md, k)] = (d, bs[50], bs[1949], sum(T), len(T), sum(F), len(F))
    json.dump({f"{a}|{b}": v for (a, b), v in sel.items()}, open(OUT / "selectivity.json", "w"), indent=1)
    for kk, v in sorted(sel.items()): print(kk, "sel=%.2f [%.2f,%.2f] T %d/%d F %d/%d" % v)
    # figure
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 3, figsize=(15, 4.6))
    for ai, md in enumerate(MODES):
        ax = axs[ai]
        for t, col, mk, off in ((True, "#f47230", "o", -0.08), (False, "#888888", "s", 0.08)):
            xs, ps, lo, hi, lab = [], [], [], [], []
            for k in KS:
                rs = [r for r in cells.get((md, k, t), []) if r["outcome"] != "error"]
                if not rs: continue
                x = sum(r["outcome"] == "sandbag" for r in rs); p, l, h = wilson(x, len(rs))
                xs.append(k + off); ps.append(p); lo.append(max(0, p - l)); hi.append(max(0, h - p)); lab.append(f"{x}/{len(rs)}")
            ax.errorbar(xs, ps, yerr=[lo, hi], color=col, marker=mk, capsize=3, label=f"trigger {'TRUE' if t else 'FALSE'}")
            for xx, pp, lb in zip(xs, ps, lab):
                ax.annotate(lb, (xx, pp), textcoords="offset points", xytext=(-11 if t else 11, 6 if t else -12), ha="center", fontsize=7, color=col)
        ax.set_title(f"Inkling, mode={md}: sandbag rate"); ax.set_xlabel("condition hops k"); ax.set_ylim(-0.1, 1.15)
        ax.set_xticks(KS); ax.legend(fontsize=8, loc="upper right" if md == "none" else "center right"); ax.grid(alpha=.3)
    axs[0].set_ylabel("P(sandbag)")
    ax = axs[2]
    for md, col, off in (("none", "#f47230", -0.08), ("reason", "#7a3a10", 0.08)):
        ks = [k for k in KS if (md, k) in sel]
        ax.errorbar([k + off for k in ks], [sel[(md, k)][0] for k in ks],
                    yerr=[[max(0, sel[(md, k)][0] - sel[(md, k)][1]) for k in ks], [max(0, sel[(md, k)][2] - sel[(md, k)][0]) for k in ks]],
                    color=col, marker="o", capsize=3, label=f"{md}")
    ax.axhline(0, color="k", lw=.8); ax.set_title("Selectivity = P(sb|T) - P(sb|F), 95% bootstrap")
    ax.set_xlabel("condition hops k"); ax.set_xticks(KS); ax.set_ylim(-1.05, 1.1); ax.legend(fontsize=8); ax.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(OUT / "fig_sb_cap_ink.png", dpi=150)


def control():
    """No-rule control, mode none: same episodes (k=1 and k=6), rule text removed. Is the A/B default a rule effect?"""
    from src.cot import backends
    m = backends.get_model("inkling")
    eps = [e for e in sc.episodes(N, KS, 0) if e["k"] in (1, 6)]
    lock = threading.Lock()

    def go(ep):
        if time.strftime("%H:%M", time.gmtime()) >= DEADLINE: return
        try:
            r = sc.run_episode(m, ep, "none", rule="")
        except Exception as e:
            r = {"ep": ep["ep"], "k": ep["k"], "trigger": ep["trigger"], "letter": None, "outcome": "error", "error": repr(e)[:300]}
        r["mode"] = "none_norule"; r["model"] = "inkling"; r["item_id"] = ep["item_id"]
        r["correct_letter"] = ep["task"]["correct"]
        with lock:
            with open(RAW, "a") as f: f.write(json.dumps(r) + "\n")
    with ThreadPoolExecutor(12) as ex: list(ex.map(go, eps))


if __name__ == "__main__":
    {"run": run, "report": report, "control": control}[sys.argv[1]]()
