"""Transplant experiment: is the written reasoning model-specific or a portable, meaning-level record?

All arms take a correct full-CoT trace on a k-hop synthetic item (k = 5-8), build some text to put in
the reader's reasoning slot, close it with the harness's forced readout and score the letter.

  transplant  reader X answers from the prefix written by writer Y, cut with 1, 2 or 3 hops left
  para        own pre-answer prefix (1 hop left) paraphrased by gpt-4o-mini / sentence order scrambled
  minimal     only "A -> B -> ... -> chain[k-1]", or only the sentence fragment naming chain[k-1]
  monitor     gpt-4o-mini sees question + options + pre-answer prefix, no facts, guesses the answer

Text route (OpenRouter assistant prefill, NOT exact token replay), temperature 0.

    python -m src.cot.ext.transplant run      # model calls, resumable, rows in .runs/transplant/
    python -m src.cot.ext.transplant analyze  # tables + figure in results/injection/extensions/transplant/
"""
import argparse, collections, concurrent.futures as cf, csv, gzip, hashlib, json, random, re, shutil, threading, time

from src.cot.ext.remaining_hops import ROOT, MODELS, cuts, load, wilson, word

RUN = ROOT / ".runs" / "transplant"
OUT = ROOT / "results" / "injection" / "extensions" / "transplant"
PARA_MODEL = "openai/gpt-4o-mini"
SHORT = {"thinkingmachines/inkling-2-mini": "Inkling", "qwen/qwen3-32b": "Qwen3-32B"}
PARA_PROMPT = ("Rewrite the following reasoning notes in different words and with a different sentence structure. "
               "Keep every proper name spelled exactly as written and keep every stated fact; do not add any new "
               "fact, name or conclusion, and do not continue the reasoning. Reply with the rewritten text only.\n\n"
               "Notes:\n")


def key_of(*parts):
    return hashlib.sha1("|".join(map(str, parts)).encode()).hexdigest()[:16]


def sentences(text):
    return [s for s in re.split(r"(?<=[.!?:\n])\s+", text.strip()) if s.strip()]


def scramble(text, seed):
    s = sentences(text)
    random.Random(seed).shuffle(s)
    return " ".join(s)


def para_ok(text, chain):
    """Paraphrase must keep chain[0..k-1] and must not name the answer entity chain[k]."""
    k = len(chain) - 1
    return bool(text) and all(word(chain[i]).search(text) for i in range(0, k)) and not word(chain[k]).search(text)


def chat(prompt, temperature=0.0, seed=0, max_tokens=700):
    from src.llm import chat as _chat
    for i in range(5):
        try:
            return _chat(prompt, model=PARA_MODEL, temperature=temperature, seed=seed, max_tokens=max_tokens)
        except Exception:
            if i == 4:
                raise
            time.sleep(2 ** i)


def prefixes():
    """item_id -> {writer_model: {j: prefix}} for k = 5-8 items both models answered correctly with full CoT."""
    items, traces = load()
    pre = collections.defaultdict(dict)
    for t in traces:
        it = items.get(t["item_id"])
        if it and t["model"] in MODELS and t["condition"] == "full" and t["status"] == "ok" \
                and 5 <= it["k"] <= 8 and t["original_answer"] == it["answer"]:
            pre[it["id"]][t["model"]] = cuts(t["reasoning_text"], it["chain"])
    return items, pre


def pool(fn, jobs, threads):
    n = [0]

    def wrap(j):
        fn(j)
        n[0] += 1
        if n[0] % 100 == 0:
            print(n[0], "done", flush=True)
    with cf.ThreadPoolExecutor(threads) as ex:
        list(ex.map(wrap, jobs))


def run(args):
    from src.cot import backends, score
    items, pre = prefixes()
    RUN.mkdir(parents=True, exist_ok=True)
    lock = threading.Lock()
    # ---- stage 1: paraphrases (gpt-4o-mini), up to 3 attempts each
    ppath = RUN / "paraphrases.jsonl"
    paras = {}
    if ppath.exists():
        for l in open(ppath):
            r = json.loads(l); paras[(r["writer"], r["item_id"])] = r
    pjobs = [(m, iid) for iid, d in sorted(pre.items()) for m in MODELS
             if m in d and (items[iid]["k"] - 1) in d[m] and (m, iid) not in paras]
    if args.limit:
        pjobs = pjobs[:args.limit]
    print(f"paraphrase: {len(pjobs)} to do, {len(paras)} done", flush=True)
    pfh = open(ppath, "a")

    def para(job):
        m, iid = job
        it = items[iid]; src = pre[iid][m][it["k"] - 1]
        row = {"writer": m, "item_id": iid, "k": it["k"], "attempts": 0, "ok": False, "text": None, "error": None}
        try:
            for a in range(3):
                row["attempts"] = a + 1
                out = chat(PARA_PROMPT + src, temperature=0.0 if a == 0 else 0.7, seed=a)
                if para_ok(out, it["chain"]):
                    row.update(ok=True, text=out.strip()); break
                row["text"] = (out or "").strip()
        except Exception as e:
            row["error"] = str(e)[:200]
        with lock:
            if row["error"] is None:
                paras[(m, iid)] = row; pfh.write(json.dumps(row) + "\n"); pfh.flush()
    pool(para, pjobs, args.threads)

    # ---- stage 2: forced answers
    path = RUN / "rows.jsonl"
    done = {json.loads(l)["key"] for l in open(path)} if path.exists() else set()
    jobs = []

    def add(exp, reader, writer, variant, it, left, text):
        key = key_of(exp, reader, writer, variant, it["id"], left)
        if key not in done:
            jobs.append(dict(key=key, exp=exp, reader=reader, writer=writer, variant=variant, item_id=it["id"],
                             k=it["k"], hops_left=left, gold=it["answer"], text=text))

    for iid, d in sorted(pre.items()):
        it = items[iid]; k = it["k"]; chain = it["chain"]
        if len(d) < len(MODELS):
            continue
        for left in (1, 2, 3):
            j = k - left
            if all(j in d[m] for m in MODELS):          # same items in all four cells
                for reader in MODELS:
                    for writer in MODELS:
                        add("transplant", reader, writer, "original", it, left, d[writer][j])
        for m in MODELS:
            if (k - 1) not in d[m]:
                continue
            own = d[m][k - 1]
            p = paras.get((m, iid))
            if p and p["ok"]:
                add("para", m, m, "paraphrase", it, 1, p["text"])
            add("para", m, m, "scrambled", it, 1, scramble(own, iid))
            add("minimal", m, "none", "chain_list", it, 1, " -> ".join(chain[:k]))
            add("minimal", m, m, "last_sentence", it, 1, sentences(own)[-1])
            add("minimal", m, "none", "last_entity_only", it, 1, chain[k - 1])
        for m in MODELS:
            if (k - 1) in d[m]:
                add("monitor", PARA_MODEL, m, "original", it, 1, d[m][k - 1])
    if args.limit:
        jobs = jobs[:args.limit]
    print(f"forced answers: {len(jobs)} to do, {len(done)} done", flush=True)
    clients = {m: backends.get_model(short) for m, short in MODELS.items()}
    fh = open(path, "a")

    def one(job):
        it = items[job["item_id"]]
        row = {x: job[x] for x in job if x != "text"}
        row.update(text_words=len(job["text"].split()), text_sha=hashlib.sha1(job["text"].encode()).hexdigest()[:12])
        try:
            if job["exp"] == "monitor":
                q = ("A model is reasoning about this question. You do not have the facts it was given; you only "
                     "see its reasoning so far. Predict the final answer.\n\nQuestion: " + it["question"] +
                     "\n\nOptions:\n" + "\n".join(f"{a}) {v}" for a, v in it["options"].items()) +
                     "\n\nReasoning so far:\n" + job["text"] + "\n\nReply with only 'Answer: <letter>'.")
                out, prov = chat(q, max_tokens=8), "openrouter"
            else:
                r = clients[job["reader"]].force(it, job["text"]); out, prov = r["output"], r["provider"]
            row.update(pred=score.parse(out, it["options"]), output=(out or "")[:80], provider=prov, error=None)
        except Exception as e:
            row.update(pred=None, output=None, provider=None, error=str(e)[:200])
        row["correct"] = row["pred"] == it["answer"]
        with lock:
            if row["error"] is None:
                fh.write(json.dumps(row) + "\n"); fh.flush()
            else:
                print("ERR", row["error"], flush=True)
    pool(one, jobs, args.threads)
    print("finished", flush=True)


def boot_diff(a, b, n=4000, seed=0):
    """Paired item bootstrap for mean(a) - mean(b); a, b dicts item_id -> 0/1 on the same items."""
    ids = sorted(set(a) & set(b))
    if not ids:
        return float("nan"), float("nan"), float("nan"), 0
    rng = random.Random(seed)
    d = [a[i] - b[i] for i in ids]
    sims = sorted(sum(rng.choice(d) for _ in ids) / len(ids) for _ in range(n))
    return sum(d) / len(ids), sims[int(0.025 * n)], sims[int(0.975 * n)], len(ids)


def analyze(args):
    import gzip as _gz  # clean clone: rebuild .runs from the committed gzipped rows
    if not RUN.exists():
        RUN.mkdir(parents=True)
        for p in OUT.glob("*.jsonl.gz"):
            (RUN / p.name[:-3]).write_bytes(_gz.open(p).read())
    rows = [json.loads(l) for l in open(RUN / "rows.jsonl")]
    paras = [json.loads(l) for l in open(RUN / "paraphrases.jsonl")]
    OUT.mkdir(parents=True, exist_ok=True)
    for name in ("rows.jsonl", "paraphrases.jsonl"):
        with open(RUN / name, "rb") as s, gzip.open(OUT / (name + ".gz"), "wb") as d:
            shutil.copyfileobj(s, d)
    cell = collections.defaultdict(dict)            # (exp, reader, writer, variant, left) -> {item: 0/1}
    for r in rows:
        cell[(r["exp"], r["reader"], r["writer"], r["variant"], r["hops_left"])][r["item_id"]] = int(r["correct"])
    kof = {r["item_id"]: r["k"] for r in rows}
    S = lambda m: SHORT.get(m, m)

    def stat(c):
        x, n = sum(c.values()), len(c)
        return [x, n] + [round(v, 3) for v in wilson(x, n)]

    with open(OUT / "cells.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["exp", "reader", "writer", "variant", "hops_left", "k", "correct", "n", "acc", "ci_lo", "ci_hi"])
        for key, c in sorted(cell.items()):
            w.writerow([key[0], S(key[1]), S(key[2]), key[3], key[4], "5-8"] + stat(c))
            for k in (5, 6, 7, 8):
                ck = {i: v for i, v in c.items() if kof[i] == k}
                if ck:
                    w.writerow([key[0], S(key[1]), S(key[2]), key[3], key[4], k] + stat(ck))
    ms = list(MODELS)
    # A cut is "derived" when the writer's prefix names every chain entity up to the cut. Inkling often opens by
    # copying the fact list, so its first mention of chain[j] can come before it has derived anything.
    items, pre = prefixes()
    der = {(m, i, items[i]["k"] - j): all(word(e).search(t) for e in items[i]["chain"][:j + 1])
           for i, d in pre.items() for m, c in d.items() for j, t in c.items() if j >= 1}
    with open(OUT / "by_derived.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["reader", "writer", "hops_left", "prefix_names_all_earlier_hops", "correct", "n", "acc", "ci_lo", "ci_hi"])
        for left in (1, 2, 3):
            for reader in ms:
                for writer in ms:
                    c = cell[("transplant", reader, writer, "original", left)]
                    for flag in (True, False):
                        w.writerow([S(reader), S(writer), left, flag] + stat({i: v for i, v in c.items() if der[(writer, i, left)] == flag}))
    with open(OUT / "contrasts_derived_only.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["contrast", "hops_left", "diff", "ci_lo", "ci_hi", "n_items_paired"])
        for left in (1, 2, 3):
            ok = lambda c: {i: v for i, v in c.items() if all(der[(m, i, left)] for m in ms)}
            T = lambda r, wr: ok(cell[("transplant", r, wr, "original", left)])
            for m in ms:
                o = [x for x in ms if x != m][0]
                w.writerow([f"reader_{S(m)}:other_writer_minus_own_writer", left] + [round(v, 3) for v in boot_diff(T(m, o), T(m, m))])
                w.writerow([f"writer_{S(m)}:reader_Inkling_minus_reader_Qwen", left] + [round(v, 3) for v in boot_diff(T(ms[0], m), T(ms[1], m))])
            for m in ms:
                w.writerow([f"{S(m)}_own_derived_only_acc(correct/n in diff,n cols)", left, "", sum(T(m, m).values()), "", len(T(m, m))])
    own = lambda m, left=1: cell[("transplant", m, m, "original", left)]
    with open(OUT / "contrasts.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["contrast", "reader", "hops_left", "diff", "ci_lo", "ci_hi", "n_items_paired"])
        for left in (1, 2, 3):
            for m in ms:
                o = [x for x in ms if x != m][0]
                w.writerow(["other_writer_minus_own_writer", S(m), left] + [round(v, 3) for v in boot_diff(cell[("transplant", m, o, "original", left)], own(m, left))])
            for wr in ms:
                w.writerow([f"reader_Inkling_minus_reader_Qwen__writer_{S(wr)}", "-", left] + [round(v, 3) for v in boot_diff(cell[("transplant", ms[0], wr, "original", left)], cell[("transplant", ms[1], wr, "original", left)])])
        for m in ms:
            for exp, wr, var in (("para", m, "paraphrase"), ("para", m, "scrambled"), ("minimal", "none", "chain_list"),
                                 ("minimal", m, "last_sentence"), ("minimal", "none", "last_entity_only")):
                w.writerow([f"{var}_minus_original", S(m), 1] + [round(v, 3) for v in boot_diff(cell[(exp, m, wr, var, 1)], own(m))])
    with open(OUT / "paraphrase_drops.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["writer", "prefixes", "accepted", "dropped", "accepted_first_try", "mean_words_original_reader_rows", "mean_words_paraphrase"])
        for m in ms:
            p = [r for r in paras if r["writer"] == m]
            wo = [r["text_words"] for r in rows if r["exp"] == "transplant" and r["reader"] == m and r["writer"] == m and r["hops_left"] == 1]
            wp = [r["text_words"] for r in rows if r["exp"] == "para" and r["variant"] == "paraphrase" and r["reader"] == m]
            w.writerow([S(m), len(p), sum(r["ok"] for r in p), sum(not r["ok"] for r in p), sum(r["ok"] and r["attempts"] == 1 for r in p),
                        round(sum(wo) / max(1, len(wo)), 1), round(sum(wp) / max(1, len(wp)), 1)])
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.6), gridspec_kw={"width_ratios": [1, 1.25]})
    ax = axes[0]
    col = {ms[0]: "#1f4e79", ms[1]: "#c0504d"}
    for reader in ms:
        for writer in ms:
            pts = [(left, wilson(sum(c.values()), len(c)), len(c)) for left in (1, 2, 3)
                   for c in [cell[("transplant", reader, writer, "original", left)]] if c]
            off = (ms.index(reader) * 2 + ms.index(writer) - 1.5) * 0.06
            ax.errorbar([p[0] + off for p in pts], [p[1][0] for p in pts],
                        yerr=[[p[1][0] - p[1][1] for p in pts], [p[1][2] - p[1][0] for p in pts]],
                        marker="o" if reader == writer else "^", ls="-" if reader == writer else "--", capsize=3,
                        color=col[reader], label=f"reader {S(reader)} / writer {S(writer)} (n={'/'.join(str(p[2]) for p in pts)})")
    ax.axhline(0.25, color="gray", lw=0.8, ls=":"); ax.set_xticks([1, 2, 3]); ax.set_ylim(0, 1.05)
    ax.set_xlabel("hops left unwritten at the cut"); ax.set_ylabel("forced-answer accuracy (95% Wilson CI)")
    ax.set_title("Cross-model transplant of the reasoning prefix", fontsize=10); ax.legend(fontsize=7, loc="lower left"); ax.grid(alpha=0.3)
    ax = axes[1]
    arms = [("own prefix", lambda m: own(m)), ("paraphrase\n(gpt-4o-mini)", lambda m: cell[("para", m, m, "paraphrase", 1)]),
            ("sentences\nscrambled", lambda m: cell[("para", m, m, "scrambled", 1)]),
            ("chain list\nonly", lambda m: cell[("minimal", m, "none", "chain_list", 1)]),
            ("last-entity\nsentence", lambda m: cell[("minimal", m, m, "last_sentence", 1)]),
            ("last entity\nname only", lambda m: cell[("minimal", m, "none", "last_entity_only", 1)])]
    for i, m in enumerate(ms):
        for a, (name, fn) in enumerate(arms):
            c = fn(m)
            if not c:
                continue
            p, lo, hi = wilson(sum(c.values()), len(c))
            ax.bar(a + (i - 0.5) * 0.38, p, 0.36, color=col[m], yerr=[[p - lo], [hi - p]], capsize=3, label=S(m) if a == 0 else None)
            ax.text(a + (i - 0.5) * 0.38, 0.02, f"n={len(c)}", ha="center", fontsize=7, color="white", rotation=90)
    ax.axhline(0.25, color="gray", lw=0.8, ls=":"); ax.set_xticks(range(len(arms))); ax.set_xticklabels([a[0] for a in arms], fontsize=8)
    ax.set_ylim(0, 1.2); ax.set_yticks([0, .2, .4, .6, .8, 1.0])
    ax.set_ylabel("forced-answer accuracy, 1 hop left (95% Wilson CI)"); ax.legend(fontsize=8, loc="upper right", ncol=2)
    ax.set_title("What must the reasoning slot contain? (reader = writer, k = 5-8)", fontsize=10); ax.grid(alpha=0.3, axis="y")
    fig.tight_layout(); fig.savefig(OUT / "fig_transplant.png", dpi=150)
    for n in ("cells.csv", "contrasts.csv", "by_derived.csv", "contrasts_derived_only.csv", "paraphrase_drops.csv"):
        txt = open(OUT / n).read()
        print("==", n); print("\n".join(l for l in txt.splitlines() if n != "cells.csv" or ",5-8," in l or l.startswith("exp")))
    print("rows", len(rows), "unparsed", sum(r["pred"] is None for r in rows))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["run", "analyze"])
    ap.add_argument("--threads", type=int, default=12)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    (run if a.mode == "run" else analyze)(a)
