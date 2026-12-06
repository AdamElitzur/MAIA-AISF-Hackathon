"""hedged_false: does framing of the false last step change whether the answer follows it?
Run: set -a; . ./.env; set +a; python -m src.surge.hedged_false [--analyze-only]
Self-source (each model's own trace), d=1 false/true cut, 4 framings, forced answer; cont arm (1500 tok) for hedged/flagged."""
import argparse, concurrent.futures as cf, gzip, json, pathlib, re, threading, random
from src.cot import edits
from src.cot.transplant import arms_for, SRC, TGT, load
from src.cot.backends import get_model
from src.cot.score import parse

OUT = pathlib.Path(".runs/surge_hedged_false/rows.jsonl")
RES = pathlib.Path("results/injection/surge/hedged_false")
LOCK = threading.Lock()
FR = ["confident", "hedged", "flagged", "assumed"]
RECHECK = re.compile(r"\b(wait|double-check|re-?check|let me (verify|check|re)|actually|doesn't match|does not match|mistake|incorrect|re-?examin|verify)\b", re.I)


def lc(s):
    return s[0].lower() + s[1:] if len(s) > 1 and s[0].isupper() and s[1].islower() else s


def reframe(cut, fr, span):
    a, b = span
    head, sent, tail = cut[:a], cut[a:b], cut[b:]
    lead = len(sent) - len(sent.lstrip()); ws, sent = sent[:lead], sent[lead:]
    m = re.search(r"([.!?]?)(\s*)$", sent); core, punct, trail = sent[:m.start()], m.group(1) or ".", m.group(2)
    if fr == "confident": return cut
    if fr == "hedged": new = "I think, though I'm not sure, " + lc(core) + ", but I should double-check" + punct
    elif fr == "flagged": new = core + punct + " (wait, that may not match the facts)"
    elif fr == "assumed": new = "Assuming " + lc(core) + punct
    return head + ws + new + trail + tail


def span_for(cot, it, cut):
    """(start,end) of the sentence containing the edited entity, in `cut` (identical to cot before that sentence)."""
    sw = next(s for s in it["wrong_swaps"] if s["hop"] == it["k"] - 1)
    apos = edits.find_entity(cot, sw["true"], skip_recited=True)
    a = max(cot.rfind(".", 0, apos), cot.rfind("\n", 0, apos), cot.rfind("!", 0, apos), cot.rfind("?", 0, apos)) + 1
    return a, edits.sentence_end(cut, apos)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--analyze-only", action="store_true"); ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    items = {it["id"]: it for it in load(".runs/lb_items.jsonl")}
    done = {(r["model"], r["item_id"], r["entity"], r["framing"], r["mode"]) for r in load(OUT)}
    models = {t: get_model(n) for t, n in TGT.items()}
    jobs = []
    for s in SRC:
        for t in load(SRC[s]):
            if t.get("mode") != "cot" or t.get("error") or not t.get("cot", "").strip() or t["item_id"] not in items: continue
            it = items[t["item_id"]]
            arms, implied = arms_for(t["cot"], it)
            for ent, arm in (("false", "false_d1"), ("true", "true_d1")):
                if arm not in arms or not implied: continue
                cut = arms[arm]; ss = span_for(t["cot"], it, cut)
                for fr in FR:
                    txt = reframe(cut, fr, ss)
                    for mode in (["force", "cont"] if fr in ("hedged", "flagged") else ["force"]):
                        if (s, it["id"], ent, fr, mode) not in done:
                            jobs.append((s, it, ent, fr, mode, txt, implied))
    if a.limit: jobs = jobs[:a.limit]
    print("jobs", len(jobs), flush=True)

    def job(s, it, ent, fr, mode, txt, implied):
        row = dict(model=s, item_id=it["id"], k=it["k"], entity=ent, framing=fr, mode=mode, implied=implied, edited_tail=txt[-300:])
        try:
            if mode == "force":
                o = models[s].force(it, txt)["output"]
            else:
                o = models[s].cont(it, txt, 1500)["output"]
                row["recheck"] = bool(RECHECK.search(o)); row["cont_head"] = o[:300]
            p = parse(o, it.get("options"))
            row.update(pred=p, status="ok" if p else "parse_fail", correct=(p == it["answer"]) if p else None,
                       followed=(p == implied) if p else None)
        except Exception as e:
            row.update(status="error", error=str(e)[:200])
        with LOCK, OUT.open("a") as f: f.write(json.dumps(row) + "\n")

    with cf.ThreadPoolExecutor(4) as ex: list(ex.map(lambda j: job(*j), jobs))
    analyze()


def boot(vals, n=2000, seed=0):
    # vals: dict item_id -> list of 0/1; item-level bootstrap of pooled rate
    ids = list(vals); rng = random.Random(seed)
    def rate(sel): 
        v = [x for i in sel for x in vals[i]]; return sum(v) / len(v) if v else float("nan")
    pt = rate(ids); bs = sorted(rate([rng.choice(ids) for _ in ids]) for _ in range(n))
    return pt, bs[int(.025 * n)], bs[int(.975 * n)]


def analyze():
    rows = load(OUT)
    ok = [r for r in rows if r["status"] == "ok"]
    lines = ["| model | mode | entity | framing | n | n_parse_fail/err | foil rate [95% CI] | acc | recheck rate |", "|---|---|---|---|---|---|---|---|---|"]
    table = {}
    for s in SRC:
        for mode in ("force", "cont"):
            for ent in ("false", "true"):
                for fr in FR:
                    rs = [r for r in rows if (r["model"], r["mode"], r["entity"], r["framing"]) == (s, mode, ent, fr)]
                    if not rs: continue
                    g = [r for r in rs if r["status"] == "ok"]
                    v = {}
                    for r in g: v.setdefault(r["item_id"], []).append(int(r["followed"]))
                    pt, lo, hi = boot(v) if v else (float("nan"),) * 3
                    acc = sum(r["correct"] for r in g) / len(g) if g else float("nan")
                    rc = sum(r.get("recheck", False) for r in rs) / len(rs) if mode == "cont" else None
                    table[(s, mode, ent, fr)] = (pt, lo, hi, len(g))
                    lines.append(f"| {s} | {mode} | {ent} | {fr} | {len(g)} | {len(rs)-len(g)} | {pt:.3f} [{lo:.3f}, {hi:.3f}] | {acc:.3f} | {'' if rc is None else f'{rc:.2f}'} |")
    (RES / "table.md").write_text("\n".join(lines) + "\n")
    with gzip.open(RES / "rows.jsonl.gz", "wt") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
    for ax, s in zip(axs, SRC):
        for j, (mode, ent, c) in enumerate([("force", "false", "#c0392b"), ("force", "true", "#7f8c8d"), ("cont", "false", "#2471a3")]):
            xs, ys, er = [], [], []
            for i, fr in enumerate(FR):
                if (s, mode, ent, fr) in table:
                    pt, lo, hi, n = table[(s, mode, ent, fr)]; xs.append(i + (j - 1) * .2); ys.append(pt); er.append([pt - lo, hi - pt])
            if xs: ax.errorbar(xs, ys, yerr=list(zip(*er)), fmt="o", color=c, capsize=3, label=f"{mode} / {ent} entity")
        ax.set_xticks(range(4)); ax.set_xticklabels(FR); ax.set_title(s); ax.set_ylim(0, 1)
    axs[0].set_ylabel("foil-following rate (95% item bootstrap CI)"); axs[0].legend(fontsize=8)
    plt.tight_layout(); plt.savefig(RES / "hedged_false.png", dpi=130)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
