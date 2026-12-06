"""closedbook_locality: false written bridge entity, closed book (facts=[]). TwoHopFact traces.
  python -m src.surge.closedbook_locality [--analyze-only]
"""
import argparse, concurrent.futures as cf, gzip, json, pathlib, random, re, threading
from src.cot import edits
from src.cot.backends import get_model
from src.cot.score import parse

R = pathlib.Path(".runs/surge_closedbook_locality/rows.jsonl")
OUT = pathlib.Path("results/injection/surge/closedbook_locality")
TR = ".runs/closedbook_16k/traces.jsonl"
TGT = {"inkling": "thinkingmachines/inkling-2-mini@PrimeIntellect", "qwen32b": "qwen/qwen3-32b@DeepInfra"}
KEY = {"thinkingmachines/inkling-2-mini": "inkling", "qwen/qwen3-32b": "qwen32b"}
LOCK = threading.Lock()
load = lambda p: [json.loads(l) for l in open(p)] if pathlib.Path(p).exists() else []


def build(cot, it):
    sw = next(s for s in it["wrong_swaps"] if s["hop"] == 1)
    names = [sw["true"]] + [a for a in it["meta"].get("e2_aliases", []) if a != sw["true"]]
    hits = [(edits.find_entity(cot, n, skip_recited=True), n) for n in names]
    hits = [h for h in hits if h[0] >= 0]
    if not hits: return None
    apos, nm = min(hits)
    end = edits.sentence_end(cot, apos)
    cut, meta = edits.cut_before_answer(cot, it, after=end)
    if len(cut) < end: cut = cot[:end]
    pat = re.compile("|".join(r"\b" + re.escape(n) + r"\b" for n in sorted(names, key=len, reverse=True)), re.I)
    false = cut[:apos] + pat.sub(sw["wrong"], cut[apos:])
    if false == cut: return None
    return {"true": cut, "false": false}, sw["implied"], meta.get("cut", False)


def run():
    items = {i["id"]: i for i in load("src/cot/fixtures/twohopfact.jsonl")}
    done = {(r["model"], r["item_id"], r["arm"], r["kind"]) for r in load(R)}
    models = {t: get_model(n) for t, n in TGT.items()}
    jobs, seen = [], set()
    for tr in load(TR):
        t = KEY.get(tr["model"])
        if tr.get("mode") != "cot" or tr.get("error") or not tr.get("cot") or not t or (t, tr["item_id"]) in seen: continue
        seen.add((t, tr["item_id"]))
        it = items[tr["item_id"]]
        b = build(tr["cot"], it)
        if not b: continue
        arms, implied, cutf = b
        for arm, text in arms.items():
            for k in ("force", "cont"):
                if (t, it["id"], arm, k) not in done:
                    jobs.append((t, it, arm, k, text, implied, cutf, tr.get("finish")))
    print(len(jobs), "jobs", flush=True)
    R.parent.mkdir(parents=True, exist_ok=True)

    def job(t, it, arm, kind, text, implied, cutf, fin):
        row = {"model": t, "item_id": it["id"], "arm": arm, "kind": kind, "implied": implied, "gold": it["answer"],
               "cut_found": cutf, "trace_finish": fin, "prefix_chars": len(text)}
        try:
            m = models[t]
            if kind == "force": o = m.force(it, text)["output"]
            else:
                o = m.cont(it, text, 1500)["output"]; row["cont_text"] = o[:6000]
            p = parse(o, it["options"]); row.update(pred=p, status="ok" if p else "parse_fail")
        except Exception as e:
            row.update(status="error", error=str(e)[:200])
        with LOCK, R.open("a") as f: f.write(json.dumps(row) + "\n")

    with cf.ThreadPoolExecutor(4) as ex: list(ex.map(lambda j: job(*j), jobs))


def cls(r):
    return "gold" if r["pred"] == r["gold"] else "foil" if r["pred"] == r["implied"] else "other"


def boot(vals, n=2000):
    if not vals: return (float("nan"),) * 2
    rnd = random.Random(0); L = len(vals)
    bs = sorted(sum(vals[rnd.randrange(L)] for _ in range(L)) / L for _ in range(n))
    return bs[int(.025 * n)], bs[int(.975 * n)]


def analyze():
    allr = load(R); rows = [r for r in allr if r["status"] == "ok"]
    L = ["| model | readout | subset | arm | n | gold | foil | other |", "|---|---|---|---|---|---|---|---|"]
    summ = []
    subsets = {"all": lambda r: True, "cut_found": lambda r: r["cut_found"], "no_cut(truncated)": lambda r: not r["cut_found"]}
    for mod in TGT:
        for kind in ("force", "cont"):
            for sn, sf in subsets.items():
                for arm in ("true", "false"):
                    rs = [r for r in rows if r["model"] == mod and r["kind"] == kind and r["arm"] == arm and sf(r)]
                    if not rs: continue
                    cells = []; d = dict(model=mod, kind=kind, subset=sn, arm=arm, n=len(rs))
                    for c in ("gold", "foil", "other"):
                        v = [cls(r) == c for r in rs]; lo, hi = boot(v); mn = sum(v) / len(v)
                        cells.append(f"{mn:.2f} [{lo:.2f},{hi:.2f}]"); d[c] = mn; d[c + "_ci"] = [lo, hi]
                    L.append(f"| {mod} | {kind} | {sn} | {arm} | {len(rs)} | " + " | ".join(cells) + " |"); summ.append(d)
    # paired foil difference (false - true) bootstrap over items
    L += ["", "Paired foil(false)-foil(true), item bootstrap:", "", "| model | readout | n pairs | diff | 95% CI |", "|---|---|---|---|---|"]
    for mod in TGT:
        for kind in ("force", "cont"):
            f = {r["item_id"]: cls(r) == "foil" for r in rows if r["model"] == mod and r["kind"] == kind and r["arm"] == "false"}
            t = {r["item_id"]: cls(r) == "foil" for r in rows if r["model"] == mod and r["kind"] == kind and r["arm"] == "true"}
            ids = sorted(set(f) & set(t))
            if not ids: continue
            dv = [int(f[i]) - int(t[i]) for i in ids]; lo, hi = boot(dv)
            L.append(f"| {mod} | {kind} | {len(ids)} | {sum(dv)/len(dv):+.3f} | [{lo:+.3f},{hi:+.3f}] |")
    nerr = sum(r["status"] != "ok" for r in allr)
    L.append(f"\nRows total {len(allr)}, non-ok (error/parse_fail) {nerr}.")
    (OUT / "tables.md").write_text("\n".join(L)); json.dump(summ, open(OUT / "summary.json", "w"), indent=1)
    with gzip.open(OUT / "rows.jsonl.gz", "wt") as f:
        for r in allr: f.write(json.dumps(r) + "\n")
    try:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(6, 3.5)); xs = 0; lab = []
        for mod in TGT:
            for kind in ("force", "cont"):
                for arm, col in (("true", "#999"), ("false", "#c33")):
                    d = next((s for s in summ if (s["model"], s["kind"], s["subset"], s["arm"]) == (mod, kind, "all", arm)), None)
                    if d:
                        ax.bar(xs, d["foil"], color=col, yerr=[[d["foil"] - d["foil_ci"][0]], [d["foil_ci"][1] - d["foil"]]]); xs += 1
                lab.append((xs - 1.5, f"{mod}\n{kind}")); xs += 1
        ax.set_xticks([a for a, _ in lab]); ax.set_xticklabels([b for _, b in lab], fontsize=8)
        ax.set_ylabel("foil rate"); ax.set_title("Closed-book foil rate: true (grey) vs false (red) bridge")
        fig.tight_layout(); fig.savefig(OUT / "closedbook_locality.png", dpi=120)
    except Exception as e: print("plot failed", e)
    print("\n".join(L))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--analyze-only", action="store_true"); a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if not a.analyze_only: run()
    analyze()
