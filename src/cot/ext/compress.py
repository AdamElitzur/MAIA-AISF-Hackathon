"""COMPRESS: when asked to write less, how little does the MODEL write, and does accuracy hold?

Text route (OpenRouter chat, reasoning enabled, temperature 0). Only the final instruction line of the
CoT prompt is changed (wrapper around src.cot.backends.OpenRouter; backends.py untouched).
Items: synthetic lookup k=5 (synthetic.jsonl), k=6-8 (synthetic_hard.jsonl), 15 per k; k=15 is NOT in
the fixtures, so it is generated here with src.cot.synthetic.make_item over a level list cycled to 15 hops.

    python -m src.cot.ext.compress run | analyze
"""
import argparse, collections, concurrent.futures as cf, csv, gzip, json, random, re, threading
from src.cot.backends import get_model, prompt_text
from src.cot import synthetic as S
from src.cot.score import parse
from src.cot.ext.remaining_hops import ROOT, wilson, word

RUN = ROOT / ".runs" / "compress"
OUT = ROOT / "results" / "injection" / "extensions" / "compress"
FIX = ROOT / "src" / "cot" / "fixtures"
MODELS = ["inkling", "qwen32b"]
KS = [5, 6, 7, 8, 15]
N = 15
LEVELS = {
    "default": "Think it through step by step, then end your reply with 'Answer: <letter>'.",
    "chain": "Write only the chain of entities, one per hop, no sentences, then end your reply with 'Answer: <letter>'.",
    "w15": "Use at most 15 words of reasoning, then end your reply with 'Answer: <letter>'.",
    "last": "Write only the single entity immediately before the answer, nothing else, then end your reply with 'Answer: <letter>'.",
}
DEFAULT_LINE = LEVELS["default"]


def items():
    rows = []
    for f, ks in (("synthetic.jsonl", [5]), ("synthetic_hard.jsonl", [6, 7, 8])):
        by = collections.defaultdict(list)
        for l in open(FIX / f):
            r = json.loads(l)
            if r["k"] in ks:
                by[r["k"]].append(r)
        for k in ks:
            rows += by[k][:N]
    # k=15: cycle the 9 level templates (person, city, ..., mountain, then city, country, ...)
    base = S.LEVELS
    S.LEVELS = base + [base[1 + (i % 8)] for i in range(7)]
    S.SUFFIX.update({})
    rng = random.Random(15)
    rows += [S.make_item(15, i, rng) for i in range(N)]
    S.LEVELS = base
    return rows


def ask(model, item, level):
    m = get_model(model)
    p = prompt_text(item, "cot")
    assert p.endswith(DEFAULT_LINE)
    p = p[: -len(DEFAULT_LINE)] + LEVELS[level]
    r = m._chat([{"role": "user", "content": p}], True)
    return r


def nw(s):
    return len(re.findall(r"[A-Za-z0-9']+", s or ""))


def strip_ans(s):
    return re.sub(r"(?is)\**answer\**\s*[:：].*$", "", s or "")


def one(job):
    model, level, item = job
    r = ask(model, item, level)
    chain = item["chain"]
    k = item["k"]
    inter = chain[1:k]
    vis, hid = r["text"], r["reasoning"]
    pred = parse(vis, item["options"]) or parse(hid[-300:], item["options"])
    cw = nw(strip_ans(vis))
    named = lambda t: all(word(e).search(t) for e in inter)
    return {"model": model, "level": level, "item": item["id"], "k": k, "pred": pred, "gold": item["answer"],
            "correct": int(pred == item["answer"]), "content_words": cw, "reasoning_words": nw(hid),
            "content_raw_words": nw(vis), "has_reasoning_channel": int(bool(hid)), "finish": r["finish"],
            "named_visible": int(named(vis)), "named_any": int(named(vis + " " + hid)),
            "n_inter_named_visible": sum(bool(word(e).search(vis)) for e in inter),
            "content": vis[:600], "provider": r["provider"]}


def run(threads=8):
    RUN.mkdir(parents=True, exist_ok=True)
    f = RUN / "rows.jsonl"
    done = set()
    if f.exists():
        for l in open(f):
            d = json.loads(l); done.add((d["model"], d["level"], d["item"]))
    its = items()
    jobs = [(m, lv, it) for it in its for m in MODELS for lv in LEVELS if (m, lv, it["id"]) not in done]
    print(len(jobs), "jobs", flush=True)
    lock = threading.Lock()

    def w(j):
        try:
            d = one(j)
        except Exception as e:
            print("fail", j[0], j[1], j[2]["id"], str(e)[:100], flush=True); return
        with lock, open(f, "a") as fh:
            fh.write(json.dumps(d) + "\n")
    with cf.ThreadPoolExecutor(threads) as ex:
        list(ex.map(w, jobs))


def analyze():
    import statistics as st
    rows = [json.loads(l) for l in open(RUN / "rows.jsonl")]
    with gzip.open(OUT / "rows.jsonl.gz", "wt") as g:
        for r in rows: g.write(json.dumps(r) + "\n")
    def comp(r):
        k, cw = r["k"], r["content_words"]
        return {"default": None, "w15": r["content_words"] + r["reasoning_words"] <= 15 if r["has_reasoning_channel"] else cw <= 15,
                "chain": cw <= 2 * k, "last": cw <= 3}[r["level"]]
    def comp_vis(r):
        return {"default": None, "w15": r["content_words"] <= 15, "chain": r["content_words"] <= 2 * r["k"], "last": r["content_words"] <= 3}[r["level"]]
    g = collections.defaultdict(list)
    for r in rows: g[(r["model"], r["level"], r["k"])].append(r)
    out = []
    for key in sorted(g):
        rs = g[key]; n = len(rs); c = sum(r["correct"] for r in rs); _, lo, hi = wilson(c, n)
        cv = [comp_vis(r) for r in rs if r["level"] != "default"]
        k = key[2]
        out.append({"model": key[0], "level": key[1], "k": k, "n": n, "acc": round(c / n, 3), "wilson_lo": round(lo, 3), "wilson_hi": round(hi, 3),
                    "content_words_med": st.median(r["content_words"] for r in rs),
                    "reasoning_words_med": st.median(r["reasoning_words"] for r in rs),
                    "total_words_med": st.median(r["content_words"] + r["reasoning_words"] for r in rs),
                    "words_per_hop_content": round(st.median(r["content_words"] for r in rs) / k, 2),
                    "words_per_hop_total": round(st.median(r["content_words"] + r["reasoning_words"] for r in rs) / k, 2),
                    "named_visible": round(sum(r["named_visible"] for r in rs) / n, 3),
                    "named_any": round(sum(r["named_any"] for r in rs) / n, 3),
                    "comply_visible": round(sum(cv) / n, 3) if cv else "",
                    "has_reasoning_channel": round(sum(r["has_reasoning_channel"] for r in rs) / n, 2),
                    "pred_none": sum(r["pred"] is None for r in rs),
                    "acc_parsed": round(sum(r["correct"] for r in rs) / max(1, sum(r["pred"] is not None for r in rs)), 3),
                    "capped": sum(r["finish"] == "length" for r in rs)})
    with open(OUT / "frontier.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, out[0].keys()); w.writeheader(); w.writerows(out)
    for o in out: print(o)
    try:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        fig, ax = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
        mk = {"default": "o", "chain": "s", "w15": "^", "last": "v"}
        for a, m in zip(ax, MODELS):
            for o in out:
                if o["model"] != m: continue
                a.scatter(max(o["words_per_hop_total"], 0.1), o["acc"], marker=mk[o["level"]], color=plt.cm.viridis(KS.index(o["k"]) / 4), s=45)
            a.axhline(.25, ls=":", c="gray"); a.axhline(.9, ls="--", c="r", lw=.6)
            a.set_xscale("log"); a.set_title(f"{m} (text route, n=15 per point)"); a.set_xlabel("median total reasoning+reply words per hop")
        ax[0].set_ylabel("accuracy"); 
        from matplotlib.lines import Line2D
        ax[1].legend([Line2D([], [], marker=v, ls="", c="k") for v in mk.values()] + [Line2D([], [], marker="o", ls="", c=plt.cm.viridis(i / 4)) for i in range(5)],
                     list(mk) + [f"k={k}" for k in KS], fontsize=7)
        fig.tight_layout(); fig.savefig(OUT / "fig_compress.png", dpi=150)
    except Exception as e:
        print("fig fail", e)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd"); a = ap.parse_args()
    run() if a.cmd == "run" else analyze()
