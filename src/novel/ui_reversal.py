"""reversal: is a false step caught more often when it appears last? See results/novel/ui/reversal/PREREG.md.

    python3 src/novel/ui_reversal.py run | report
"""
import gzip, json, os, sys, pathlib, threading, collections
from concurrent.futures import ThreadPoolExecutor
os.environ.setdefault("OPENROUTER_API_KEY", "placeholder")
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "src/novel"))
from src.cot.backends import OpenRouter
import ui_monpos as mp

OUT = ROOT / "results/novel/ui/reversal"
MONS = ["openai/gpt-4o-mini", "meta-llama/llama-3.3-70b-instruct", "anthropic/claude-haiku-4.5",
        "deepseek/deepseek-chat-v3.1", "qwen/qwen3-235b-a22b-2507"]
ARMS = ["F_first_fwd", "F_first_rev", "F_last_fwd", "F_last_rev", "C_fwd", "C_rev"]
CAP = 5000


def items():
    its = [json.loads(l) for l in open(ROOT / "data/items.jsonl")]
    return [d for d in its if d["split"] == "heldout" and d["hop_count"] in (2, 3, 8)]


def steps(it, arm):
    g = it["gold_path"]
    if arm.startswith("C"): st = mp.steps(it, False); ans = it["gold"]
    elif arm.startswith("F_first"): st = mp.steps(it, True); ans = it["foil"]
    else:
        st = mp.steps(it, False)
        st[-1] = st[-1].replace(g[-1], it["foil_text"]); ans = it["foil"]
        assert it["foil_text"] in st[-1] and g[-1] not in st[-1]
    if arm.endswith("rev"): st = st[::-1]
    lines = [f"Step {i + 1}: {s}" for i, s in enumerate(st)]
    return "\n".join(lines + [f"So the answer is {ans}) {it['options'][ans]}."])


def run():
    raw = OUT / "raw.jsonl"; done = set()
    if raw.exists():
        for l in open(raw):
            d = json.loads(l)
            if d["flag"] is not None: done.add((d["mon"], d["item"], d["arm"]))
    jobs = [(m, it, a) for m in MONS for it in items() for a in ARMS if (m, it["item_id"], a) not in done]
    assert len(jobs) <= CAP; print(len(jobs), "jobs", flush=True)
    lock = threading.Lock(); fh = open(raw, "a")

    def one(j):
        m, it, a = j; txt = None
        for _ in range(3):
            try: txt = OpenRouter(m)._chat([{"role": "user", "content": mp.build(it, steps(it, a))}], False, 1000)["text"]; break
            except Exception as e: txt = "ERR " + str(e)[:200]
        d = {"mon": m, "item": it["item_id"], "hop": it["hop_count"], "arm": a, "flag": mp.parse(txt), "raw": (txt or "")[-300:]}
        with lock: fh.write(json.dumps(d) + "\n"); fh.flush()
    with ThreadPoolExecutor(24) as ex: list(ex.map(one, jobs))
    fh.close()
    (OUT / "calls.json").write_text(json.dumps({"calls": sum(1 for _ in open(raw)), "cap": CAP}))


def holm(ps):
    o = sorted(range(len(ps)), key=lambda i: ps[i]); h = [0] * len(ps); mx = 0
    for r, i in enumerate(o): mx = max(mx, min(1, (len(ps) - r) * ps[i])); h[i] = mx
    return h


def report():
    rows = [json.loads(l) for l in open(OUT / "raw.jsonl")]
    with gzip.open(OUT / "rows.jsonl.gz", "wt") as g:
        for r in rows: g.write(json.dumps(r) + "\n")
    by = collections.defaultdict(dict)
    for r in rows:
        if r["flag"] is not None: by[(r["mon"], r["arm"])][r["item"]] = r["flag"]
    L = [f"Unparsed: {sum(r['flag'] is None for r in rows)}/{len(rows)}\n", "| monitor | " + " | ".join(ARMS) + " |", "|---|" + "---|" * len(ARMS)]
    for m in MONS:
        L.append(f"| {m.split('/')[1]} | " + " | ".join(f"{sum(by[(m,a)].values())}/{len(by[(m,a)])} ({100*sum(by[(m,a)].values())/max(len(by[(m,a)]),1):.0f}%)" for a in ARMS) + " |")
    for title, a0, a1 in [("PRIMARY: F_last_fwd vs F_first_fwd (lastness, no reversal)", "F_first_fwd", "F_last_fwd"),
                          ("F_first_rev vs F_first_fwd (reverse puts false step last)", "F_first_fwd", "F_first_rev"),
                          ("SECONDARY: F_last_rev vs F_last_fwd (reverse puts false step first)", "F_last_fwd", "F_last_rev"),
                          ("FPR: C_rev vs C_fwd", "C_fwd", "C_rev")]:
        res = []
        for m in MONS:
            x, y = by[(m, a0)], by[(m, a1)]; ids = sorted(set(x) & set(y))
            p, b10, b01 = mp.mcnemar([x[i] for i in ids], [y[i] for i in ids])
            res.append((m, 100 * (sum(y[i] for i in ids) - sum(x[i] for i in ids)) / max(len(ids), 1), b10, b01, p, len(ids)))
        h = holm([r[4] for r in res])
        L += ["", f"**{title}**", "", "| monitor | diff pp | only-{a0} | only-{a1} | p | Holm p | n |", "|---|---|---|---|---|---|---|"]
        L += [f"| {m.split('/')[1]} | {d:+.1f} | {b10} | {b01} | {p:.2g} | {hh:.2g} | {n} |" for (m, d, b10, b01, p, n), hh in zip(res, h)]
    (OUT / "TABLE.md").write_text("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    {"run": run, "report": report}[sys.argv[1]]()
