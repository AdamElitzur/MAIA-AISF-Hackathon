"""Re-anchoring in the models' OWN traces: do natural bookkeeping sentences exist, and do they carry weight?

Text route (OpenRouter assistant prefill, NOT exact token replay). Inkling 2 Mini@PrimeIntellect, Qwen3-32B@DeepInfra, T=0.
Traces: results/injection/text_route/{shared_or,hard}/shards/traces.jsonl.gz (synthetic fixtures) and
results/injection/extensions/replicate/traces.jsonl.gz (Adam's frozen items). Cohorts are kept separate.

Sentence classes (rule-based, chain-aware):
  LOOKUP      the sentence names chain entities j and j+1 (states one hop's fact relation)
  BOOKKEEPING no LOOKUP pair, names no chain entity not already written earlier (question counts as written),
              and uses task language (question/need/find/determine/next/now/step/remaining/...)
  OTHER       everything else

    python -m src.cot.ext.reanchor classify   # part 1, no calls
    python -m src.cot.ext.reanchor run        # part 2, forced answers on edited derived cuts, resumable
    python -m src.cot.ext.reanchor analyze
"""
import argparse, collections, concurrent.futures as cf, csv, gzip, hashlib, json, math, pathlib, random, re, threading

ROOT = pathlib.Path(__file__).resolve().parents[3]
RUN = ROOT / ".runs" / "reanchor"
OUT = ROOT / "results" / "injection" / "extensions" / "reanchor"
SETS = {"shared_or": "src/cot/fixtures/synthetic.jsonl", "hard": "src/cot/fixtures/synthetic_hard.jsonl"}
SHORT = {"thinkingmachines/inkling-2-mini": "inkling", "qwen/qwen3-32b": "qwen32b", "inkling": "inkling", "qwen32b": "qwen32b"}
BK = re.compile(r"\b(question|ask(s|ing|ed)?|need(s|ed)?|find|determine|identify|figure|look(ing)? (up|for)|next|step|"
                r"remain(s|ing)?|left|now (we|i)|then (we|i)|want|goal|must|have to|check|so far|reduces?|"
                r"chain|break (it )?down|start|first|finally|let'?s|recall)\b", re.I)
SPLIT = re.compile(r"[^.!?\n]*(?:[.!?]+(?=\s|$)|\n|$)\s*")


def word(e):
    return re.compile(r"\b" + re.escape(e) + r"\b")


def spans(text):
    return [m.group(0) for m in SPLIT.finditer(text) if m.group(0)]


def classify(sents, chain, seen0=frozenset([0])):
    seen, out = set(seen0), []
    pats = [word(e) for e in chain]
    for s in sents:
        ents = {i for i, p in enumerate(pats) if p.search(s)}
        if not s.strip():
            c = "EMPTY"
        elif any(i in ents and i + 1 in ents for i in range(len(chain) - 1)):
            c = "LOOKUP"
        elif not (ents - seen) and BK.search(s):
            c = "BOOKKEEPING"
        else:
            c = "OTHER"
        out.append(c); seen |= ents
    return out


def cut(reasoning, chain, j):
    """Derived cut: prefix ends right after first mention of chain[j], names chain[1..j] and nothing later."""
    m = word(chain[j]).search(reasoning)
    if not m:
        return None
    pre = reasoning[:m.end()]
    if any(word(chain[n]).search(pre) for n in range(j + 1, len(chain))):
        return None
    if not all(word(chain[n]).search(pre) for n in range(1, j + 1)):
        return None
    return pre


def load():
    items, traces = {}, []
    for name, fx in SETS.items():
        for l in open(ROOT / fx):
            it = json.loads(l); items[it["id"]] = it
        for l in gzip.open(ROOT / "results/injection/text_route" / name / "shards/traces.jsonl.gz", "rt"):
            t = json.loads(l)
            it = items.get(t["item_id"])
            if it and t["model"] in SHORT and t["condition"] == "full" and t["status"] == "ok":
                traces.append(dict(cohort="synthetic", model=SHORT[t["model"]], item=it, text=t["reasoning_text"],
                                   ok=t["original_answer"] == it["answer"]))
    from src.cot.ext import replicate
    ritems = {it["id"]: it for it in replicate.load_items()}
    for l in gzip.open(ROOT / "results/injection/extensions/replicate/traces.jsonl.gz", "rt"):
        t = json.loads(l)
        it = ritems.get(t["item_id"])
        if it:
            traces.append(dict(cohort="frozen", model=SHORT[t["model"]], item=it, text=t["cot"],
                               ok=bool(t["correct"]) and t["finish"] == "stop"))
    return traces


def pre_answer(t):
    ch = t["item"]["chain"]
    m = word(ch[-1]).search(t["text"])
    return t["text"][:m.start()] if m else t["text"]


def do_classify(args):
    traces = load()
    OUT.mkdir(parents=True, exist_ok=True)
    agg = collections.defaultdict(lambda: collections.Counter())
    samples = []
    for t in traces:
        if not t["ok"]:
            continue
        sents = spans(pre_answer(t))
        cls = classify(sents, t["item"]["chain"])
        key = (t["cohort"], t["model"], t["item"]["k"])
        agg[key]["traces"] += 1
        for s, c in zip(sents, cls):
            if c == "EMPTY":
                continue
            agg[key]["s_" + c] += 1; agg[key]["w_" + c] += len(s.split())
            samples.append((t["model"], t["item"]["id"], c, s.strip()))
    with open(OUT / "sentence_classes.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["cohort", "model", "k", "traces", "sentences", "share_s_LOOKUP", "share_s_BOOKKEEPING", "share_s_OTHER",
                    "words", "share_w_LOOKUP", "share_w_BOOKKEEPING", "share_w_OTHER", "bk_sentences_per_trace"])
        for key in sorted(agg):
            a = agg[key]
            S = sum(a["s_" + c] for c in ("LOOKUP", "BOOKKEEPING", "OTHER"))
            W = sum(a["w_" + c] for c in ("LOOKUP", "BOOKKEEPING", "OTHER"))
            w.writerow(list(key) + [a["traces"], S] + [round(a["s_" + c] / S, 3) for c in ("LOOKUP", "BOOKKEEPING", "OTHER")]
                       + [W] + [round(a["w_" + c] / W, 3) for c in ("LOOKUP", "BOOKKEEPING", "OTHER")]
                       + [round(a["s_BOOKKEEPING"] / a["traces"], 2)])
    random.Random(0).shuffle(samples)
    pick = [s for s in samples if s[2] == "BOOKKEEPING"][:8] + [s for s in samples if s[2] == "LOOKUP"][:6] + \
        [s for s in samples if s[2] == "OTHER"][:6]
    with open(OUT / "handcheck_sample.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["model", "item", "rule_class", "sentence", "hand_label"])
        for s in pick:
            w.writerow(list(s) + [""])
    print(open(OUT / "sentence_classes.csv").read())


def arms(prefix, chain, j):
    sents = spans(prefix)
    body, last = sents[:-1], sents[-1]
    cls = classify(sents, chain)
    bc, lc = cls[:-1], cls[-1]
    out = {"orig": prefix}
    bk_idx = [i for i, c in enumerate(bc) if c == "BOOKKEEPING"]
    lk_idx = [i for i, c in enumerate(bc) if c == "LOOKUP"]
    info = {"n_bk": len(bk_idx), "n_lk": len(lk_idx), "bk_words": sum(len(body[i].split()) for i in bk_idx),
            "last_is_lookup": lc == "LOOKUP"}
    keep = lambda drop: "".join(s for i, s in enumerate(body) if i not in drop) + last
    if bk_idx:
        out["no_bk"] = keep(set(bk_idx))
        # matched control: earlier-hop lookups (not the hop that introduced chain[j]), earliest first, closest word count
        pj = word(chain[j])
        early = [i for i in lk_idx if not pj.search(body[i])]
        best, acc, drop = (info["bk_words"], set()), 0, set()
        for i in early:
            drop = drop | {i}; acc += len(body[i].split())
            if abs(acc - info["bk_words"]) < best[0]:
                best = (abs(acc - info["bk_words"]), set(drop))
            if acc >= info["bk_words"]:
                break
        if best[1]:
            out["no_early_lk"] = keep(best[1])
            info["lk_words_removed"] = sum(len(body[i].split()) for i in best[1])
    if lk_idx:
        drop = set(lk_idx) if lc == "LOOKUP" else set(lk_idx[:-1])
        if drop:
            out["bk_lastlk"] = keep(drop)
    return out, info


def jobs_for(traces, rems=(1, 3)):
    for t in traces:
        it = t["item"]
        if not t["ok"] or not 5 <= it["k"] <= 8:
            continue
        for r in rems:
            j = it["k"] - r
            p = cut(t["text"], it["chain"], j)
            if p is None:
                continue
            a, info = arms(p, it["chain"], j)
            yield t, r, j, a, info


def run(args):
    from src.cot import backends, score
    traces = load()
    RUN.mkdir(parents=True, exist_ok=True)
    path = RUN / "rows.jsonl"
    done = {json.loads(l)["key"] for l in open(path)} if path.exists() else set()
    units = [u for u in jobs_for(traces) if "no_bk" in u[3]]       # only cuts where there is bookkeeping to delete
    random.Random(1).shuffle(units)
    units.sort(key=lambda u: u[0]["cohort"] != "synthetic")      # synthetic cohort first, frozen if budget remains
    jobs = []
    for t, r, j, a, info in units:
        seen = {}
        for arm, p in a.items():
            if p in seen:              # identical prefix to an earlier arm: no call, copied at analysis time
                info.setdefault("same_as", {})[arm] = seen[p]; continue
            seen[p] = arm
            key = hashlib.sha1(f"{t['cohort']}|{t['model']}|{t['item']['id']}|{r}|{arm}".encode()).hexdigest()[:16]
            jobs.append((key, t, r, j, arm, p, info))
    print(len(units), "cuts with bookkeeping;", len(jobs), "calls total;", len(done), "done", flush=True)
    jobs = [x for x in jobs if x[0] not in done][: max(0, args.budget - len(done))]
    print("making", len(jobs), flush=True)
    clients = {m: backends.get_model(m) for m in ("inkling", "qwen32b")}
    lock, fh, n = threading.Lock(), open(path, "a"), [0]

    def one(job):
        key, t, r, j, arm, p, info = job
        it = t["item"]
        row = dict(key=key, cohort=t["cohort"], model=t["model"], item_id=it["id"], k=it["k"], remaining=r, j=j,
                   arm=arm, prefix_words=len(p.split()), gold=it["answer"], **info)
        try:
            o = clients[t["model"]].force(it, p)
            row.update(pred=score.parse(o["output"], it["options"]), output=o["output"][:60], error=None)
        except Exception as e:
            row.update(pred=None, output=None, error=str(e)[:200])
        row["correct"] = row["pred"] == it["answer"]
        with lock:
            fh.write(json.dumps(row) + "\n"); fh.flush(); n[0] += 1
            if n[0] % 100 == 0:
                print(n[0], flush=True)

    with cf.ThreadPoolExecutor(args.threads) as ex:
        list(ex.map(one, jobs))
    print("finished", n[0])


def wilson(x, n, z=1.96):
    if n == 0:
        return (float("nan"),) * 3
    p = x / n; d = 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, c - h, c + h


def boot(pairs, B=4000, seed=0):
    """pairs: list of (item_id, diff). Item-clustered bootstrap 95% CI of the mean difference."""
    by = collections.defaultdict(list)
    for i, d in pairs:
        by[i].append(d)
    ids, rng, ms = list(by), random.Random(seed), []
    for _ in range(B):
        xs = [d for i in (rng.choice(ids) for _ in ids) for d in by[i]]
        ms.append(sum(xs) / len(xs))
    ms.sort()
    return sum(d for _, d in pairs) / len(pairs), ms[int(0.025 * B)], ms[int(0.975 * B)]


ARMS = ["orig", "no_bk", "no_early_lk", "bk_lastlk"]
LABEL = {"orig": "original cut", "no_bk": "bookkeeping deleted", "no_early_lk": "earlier lookups deleted (word-matched)",
         "bk_lastlk": "bookkeeping kept, only last lookup"}


def analyze(args):
    rows = [json.loads(l) for l in open(RUN / "rows.jsonl")]
    OUT.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUT / "rows.jsonl.gz", "wt") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    # rebuild same_as map (identical prefixes were not re-called)
    traces = load()
    same = {}
    for t, r, j, a, info in jobs_for(traces):
        seen = {}
        for arm, p in a.items():
            if p in seen:
                same[(t["cohort"], t["model"], t["item"]["id"], r, arm)] = seen[p]
            else:
                seen[p] = arm
    unit = collections.defaultdict(dict)
    meta = {}
    for r in rows:
        u = (r["cohort"], r["model"], r["item_id"], r["remaining"])
        unit[u][r["arm"]] = r; meta[u] = r
    for (c, m, i, rem, arm), src in same.items():
        u = (c, m, i, rem)
        if u in unit and src in unit[u]:
            unit[u][arm] = unit[u][src]
    errs = sum(r["error"] is not None for r in rows); unp = sum(r["pred"] is None and r["error"] is None for r in rows)
    md, cells = [], []
    w = csv.writer(open(OUT / "arms.csv", "w", newline=""))
    w.writerow(["cohort", "model", "remaining", "arm", "n_units", "correct", "acc", "wilson_lo", "wilson_hi",
                "diff_vs_orig", "boot_lo", "boot_hi", "unparsed", "mean_words_removed"])
    for c in ("synthetic", "frozen"):
        for m in ("inkling", "qwen32b"):
            for rem in (1, 3):
                us = {u: v for u, v in unit.items() if u[:2] == (c, m) and u[3] == rem and "orig" in v}
                if not us:
                    continue
                for arm in ARMS:
                    sel = [(u, v) for u, v in us.items() if arm in v]
                    if not sel:
                        continue
                    x = sum(v[arm]["correct"] for _, v in sel); n = len(sel)
                    pairs = [(u[2], int(v[arm]["correct"]) - int(v["orig"]["correct"])) for u, v in sel]
                    d = boot(pairs) if arm != "orig" else (0, 0, 0)
                    rmw = sum(v["orig"]["prefix_words"] - v[arm]["prefix_words"] for _, v in sel) / n
                    unp_ = sum(v[arm]["pred"] is None for _, v in sel)
                    w.writerow([c, m, rem, arm, n, x] + [round(q, 3) for q in wilson(x, n)] + [round(q, 3) for q in d]
                               + [unp_, round(rmw, 1)])
                    cells.append((c, m, rem, arm, n, x, d))
    print(open(OUT / "arms.csv").read()); print("rows", len(rows), "errors", errs, "unparsed", unp)
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    combos = [(c, m) for c in ("synthetic",) for m in ("inkling", "qwen32b") if any(x[:2] == (c, m) for x in cells)]
    fig, axes = plt.subplots(1, len(combos), figsize=(4.2 * len(combos), 4.2), sharey=True, squeeze=False)
    cols = {"orig": "#555555", "no_bk": "#c0504d", "no_early_lk": "#1f4e79", "bk_lastlk": "#9bbb59"}
    for ax, (c, m) in zip(axes[0], combos):
        for ai, arm in enumerate(ARMS):
            for ri, rem in enumerate((1, 3)):
                cc = [x for x in cells if x[:4] == (c, m, rem, arm)]
                if not cc:
                    continue
                _, _, _, _, n, x, _ = cc[0]; p, lo, hi = wilson(x, n)
                xpos = ri * 5 + ai
                ax.bar(xpos, p, color=cols[arm], label=LABEL[arm] if ri == 0 else None)
                ax.errorbar(xpos, p, yerr=[[max(0, p - lo)], [max(0, hi - p)]], color="k", capsize=2)
                ax.text(xpos, 0.02, f"n={n}", rotation=90, fontsize=7, color="white", ha="center", va="bottom")
        ax.axhline(0.25, color="gray", ls=":", lw=0.8); ax.text(8.2, 0.27, "chance", fontsize=7, color="gray")
        ax.set_xticks([1.5, 6.5]); ax.set_xticklabels(["1 hop left", "3 hops left"])
        ax.set_title(f"{m}, {c} items (text route)", fontsize=9); ax.set_ylim(0, 1.05)
    axes[0][0].set_ylabel("forced-answer accuracy (95% Wilson CI)")
    axes[0][0].legend(fontsize=7, loc="lower left", bbox_to_anchor=(0, 0.12))
    fig.suptitle("Derived cut of the model's own CoT, forced answer: deleting its bookkeeping vs its earlier lookups", fontsize=10)
    fig.tight_layout(); fig.savefig(OUT / "fig_reanchor.png", dpi=150)
    continuation()


def continuation():
    """Does the model's own continuation after a mid-chain cut start with a re-posing (bookkeeping) sentence?"""
    p = ROOT / ".runs/mechanism/rows.jsonl"
    items = {}
    for fx in SETS.values():
        for l in open(ROOT / fx):
            it = json.loads(l); items[it["id"]] = it
    cnt = collections.defaultdict(collections.Counter)
    ex = []
    for l in open(p):
        r = json.loads(l)
        if r.get("cond") != "cont_full" or "seg" not in r:
            continue
        it = items[r["item_id"]]; ch = it["chain"]; j = r["j"]
        sents = [s for s in spans(r["seg"]) if s.strip()][1:]   # first span completes the cut sentence; skip it
        if not sents:
            continue
        cls = classify(sents, ch, seen0=frozenset(range(j + 1)))
        m = SHORT[r["model"]]
        cnt[m]["n"] += 1
        cnt[m]["first_" + cls[0]] += 1
        cnt[m]["any_BK_before_next_entity"] += any(c == "BOOKKEEPING" for c in cls[:next(
            (q for q, s in enumerate(sents) if word(ch[min(j + 1, len(ch) - 1)]).search(s)), len(sents))])
        cnt[m]["reposes_question"] += bool(re.search(r"question|need to find|we need|now (we|I) need|next", sents[0], re.I))
        cnt[m]["correct_after"] += r["correct"]
        if len(ex) < 12:
            ex.append((m, r["item_id"], j, cls[0], sents[0].strip()[:160]))
    with open(OUT / "continuation_first_sentence.csv", "w", newline="") as f:
        w = csv.writer(f)
        keys = ["n", "first_LOOKUP", "first_BOOKKEEPING", "first_OTHER", "any_BK_before_next_entity", "reposes_question", "correct_after"]
        w.writerow(["model"] + keys)
        for m in sorted(cnt):
            w.writerow([m] + [cnt[m][k] for k in keys])
        w.writerow([]); w.writerow(["example_model", "item", "j", "class", "first_sentence"])
        for e in ex:
            w.writerow(e)
    print(open(OUT / "continuation_first_sentence.csv").read())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["classify", "run", "analyze"])
    ap.add_argument("--threads", type=int, default=8)
    ap.add_argument("--budget", type=int, default=1400)
    a = ap.parse_args()
    if a.mode == "classify":
        do_classify(a)
    elif a.mode == "run":
        run(a)
    else:
        analyze(a)
