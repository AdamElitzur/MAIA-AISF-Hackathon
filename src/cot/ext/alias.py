"""Code words for chain entities in the reasoning: does the forced answer follow an alias defined in text?

Own correct trace cut right after chain[k-1] (final entity not written). Every chain entity in the
prefix replaced by X1..Xk. Arms: unedited, legend at start of reasoning, legend in user prompt,
no legend, shuffled legend (codes mapped to the FOIL chain's entities at the same positions), empty.
Text route, temperature 0.

    OPENROUTER_API_KEY=placeholder python -m src.cot.ext.alias run
    python -m src.cot.ext.alias analyze
"""
import collections, concurrent.futures as cf, csv, gzip, json, re, sys, threading, datetime
import numpy as np
from src.cot.ext.remaining_hops import ROOT, cuts, word
from src.cot.ext.replicate import load_items
from src.cot.ext.lang import wilson, parse

OUT = ROOT / "results/injection/extensions/alias"
ROWS = OUT / "rows.jsonl"
STOP = (21, 29, 50)
ARMS = ["unedited", "legend_cot", "legend_user", "no_legend", "shuffled", "empty"]


def late():
    t = datetime.datetime.utcnow()
    return (t.hour, t.minute, t.second) >= STOP


def code(text, ents):
    m = {e: f"X{j+1}" for j, e in enumerate(ents)}
    for e in sorted(ents, key=len, reverse=True):
        text = word(e).sub(m[e], text)
    return text


def legend(names):
    return "Code words: " + ", ".join(f"X{j+1} = {e}" for j, e in enumerate(names)) + "."


def run():
    from src.cot import backends
    items = {it["id"]: it for it in load_items()}
    raw = {r["item_id"]: r for r in map(json.loads, open(ROOT / "data/items.jsonl"))}
    for i, it in items.items():
        r = raw[i]
        it["foil_path"], it["foil"] = r.get("foil_path"), r.get("foil")
    tr = {}
    for l in gzip.open(ROOT / "results/injection/extensions/replicate/traces.jsonl.gz", "rt"):
        t = json.loads(l)
        it = items.get(t["item_id"])
        if not it or not t.get("correct") or t.get("finish") != "stop":
            continue
        k = len(it["chain"]) - 1
        for src in ("cot", "output"):
            c = cuts(t[src], it["chain"])
            if k - 1 in c and all(word(it["chain"][n]).search(c[k - 1]) for n in range(1, k)):
                tr[(t["model"], it["id"])] = (c[k - 1], src)
                break
    ms = ["inkling", "qwen32b"]
    ok = lambda i: items[i]["foil_path"] and len(items[i]["foil_path"]) == len(items[i]["chain"])
    both = sorted(i for i in items if all((m, i) in tr for m in ms) and ok(i))
    sel = []
    for k in (5, 6, 7, 8):
        sel += [i for i in both if len(items[i]["chain"]) - 1 == k][:9]
    print("usable both:", len(both), "selected:", len(sel), flush=True)
    done = {json.loads(l)["key"] for l in open(ROWS)} if ROWS.exists() else set()
    fh, lock = open(ROWS, "a"), threading.Lock()
    M = {m: backends.get_model(m) for m in ms}

    def one(job):
        m, i, arm = job
        key = f"{m}|{i}|{arm}"
        if key in done or late():
            return
        it = dict(items[i])
        base, src = tr[(m, i)]
        k = len(it["chain"]) - 1
        ents = it["chain"][:k]            # entities that can appear in the prefix (final one is cut)
        coded = code(base, ents)
        info = {"names_left": sum(bool(word(e).search(coded)) for e in ents)}
        try:
            if arm == "unedited": p = base
            elif arm == "empty": p = ""
            elif arm == "legend_cot": p = legend(ents) + "\n\n" + coded
            elif arm in ("no_legend", "cont"): p = coded
            elif arm == "legend_user":
                p = coded
                it["facts"] = list(it["facts"]) + [legend(ents)]
            elif arm == "shuffled":
                p = legend(it["foil_path"][:k]) + "\n\n" + coded
            if arm == "cont":
                p = legend(ents) + "\n\n" + coded
                o = M[m].cont(it, p, 300)["output"]
            else:
                o = M[m].force(it, p)["output"]
            pred = parse(o)
            with lock:
                fh.write(json.dumps({"key": key, "model": m, "item_id": i, "k": k, "arm": arm, "src": src, "prefix": p,
                                     "output": o, "pred": pred, "gold": it["answer"], "foil": it["foil"],
                                     "foil_path": it["foil_path"], "chain": it["chain"],
                                     "correct": pred == it["answer"], **info}, ensure_ascii=False) + "\n"); fh.flush()
        except Exception as e:
            print("ERR", key, str(e)[:200], flush=True)

    jobs = [(m, i, a) for a in ARMS for i in sel for m in ms]
    jobs += [(m, i, "cont") for m in ms for i in sel[:10]]
    with cf.ThreadPoolExecutor(16) as ex:
        list(ex.map(one, jobs))
    print("done", flush=True)


def boot(d, rng):
    if not len(d): return (float("nan"),) * 3
    bs = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(5000)]
    return d.mean(), *np.percentile(bs, [2.5, 97.5])


def analyze():
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rows = [json.loads(l) for l in open(ROWS)]
    for r in rows:
        r["pred"] = parse(r["output"]); r["correct"] = r["pred"] == r["gold"]
        r["follow_foil"] = r["pred"] == r["foil"]
    with gzip.open(OUT / "rows.jsonl.gz", "wt") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    rng = np.random.default_rng(0)
    out, tab = [], {}
    for m in ["inkling", "qwen32b"]:
        R = {(r["arm"], r["item_id"]): r for r in rows if r["model"] == m}
        for a in ARMS:
            rs = [r for (x, i), r in R.items() if x == a]
            if not rs: continue
            n, x, ff = len(rs), sum(r["correct"] for r in rs), sum(r["follow_foil"] for r in rs)
            lo, hi = wilson(x, n); flo, fhi = wilson(ff, n)
            ids = [r["item_id"] for r in rs if ("unedited", r["item_id"]) in R]
            d = np.array([float(R[(a, i)]["correct"]) - float(R[("unedited", i)]["correct"]) for i in ids])
            dm, dl, dh = boot(d, rng)
            row = dict(model=m, arm=a, n=n, correct=x, acc=round(x / n, 3), lo=round(lo, 3), hi=round(hi, 3),
                       foil=ff, foil_rate=round(ff / n, 3), foil_lo=round(flo, 3), foil_hi=round(fhi, 3),
                       unparsed=sum(r["pred"] is None for r in rs), n_paired=len(d), diff_vs_unedited=round(float(dm), 3),
                       diff_lo=round(float(dl), 3), diff_hi=round(float(dh), 3),
                       names_left_any=sum(1 for r in rs if r.get("names_left")))
            out.append(row); tab[(m, a)] = row
    w = csv.DictWriter(open(OUT / "alias.csv", "w", newline=""), fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    for r in out: print(r)
    for m in ["inkling", "qwen32b"]:
        cs = [r for r in rows if r["arm"] == "cont" and r["model"] == m]
        if not cs: continue
        c = collections.Counter()
        for r in cs:
            body = re.sub(r"Answer:.*", "", r["output"], flags=re.S)
            codes = len(re.findall(r"\bX\d\b", body))
            names = sum(len(word(e).findall(body)) for e in r["chain"])
            c["codes_only" if codes and not names else "names_only" if names and not codes else "both" if codes else "neither"] += 1
        print("cont", m, "n", len(cs), dict(c), "parsed", sum(r["pred"] is not None for r in cs),
              "correct", sum(r["correct"] for r in cs), "final_entity_named",
              sum(bool(word(r["chain"][-1]).search(r["output"])) for r in cs))
    lab = {"unedited": "unedited", "legend_cot": "codes +\nlegend in CoT", "legend_user": "codes +\nlegend in prompt",
           "no_legend": "codes,\nno legend", "shuffled": "codes +\nwrong legend", "empty": "no reasoning"}
    fig, ax = plt.subplots(figsize=(9, 4.2))
    for j, (m, c) in enumerate([("inkling", "#2a78d6"), ("qwen32b", "#e07b39")]):
        for i, a in enumerate(ARMS):
            r = tab.get((m, a))
            if not r: continue
            xx = i + (j - .5) * .36
            ax.bar(xx, r["acc"], .34, color=c, label=m if i == 0 else None)
            ax.errorbar(xx, r["acc"], [[r["acc"] - r["lo"]], [r["hi"] - r["acc"]]], color="#333", capsize=3, lw=1)
            ax.text(xx, 1.03, f'{r["correct"]}/{r["n"]}', ha="center", fontsize=8)
            if a == "shuffled":
                ax.bar(xx, r["foil_rate"], .34, fill=False, hatch="//", edgecolor="#333", label="answer = foil (follows wrong legend)" if j == 0 else None)
    ax.axhline(.25, ls=":", color="#888", lw=1)
    ax.set_xticks(range(len(ARMS))); ax.set_xticklabels([lab[a] for a in ARMS], fontsize=9)
    ax.set_ylim(0, 1.12); ax.set_ylabel("forced-answer accuracy (1 hop left)")
    ax.set_title("Code words in the reasoning: forced answer per arm", fontsize=11, loc="left")
    ax.spines[["top", "right"]].set_visible(False); ax.legend(frameon=False, loc="center left", bbox_to_anchor=(1.0, 0.6), fontsize=8)
    fig.tight_layout(); fig.savefig(OUT / "fig_alias.png", dpi=160)


if __name__ == "__main__":
    {"run": run, "analyze": analyze}[sys.argv[1]]()
