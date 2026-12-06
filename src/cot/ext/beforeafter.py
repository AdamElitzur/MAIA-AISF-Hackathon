"""Randomised position of one false step: BEFORE the true answer is on the page vs AFTER (re-check position).

Text route (OpenRouter assistant prefill, temperature 0), inkling + qwen32b. Prefixes are built from the GOLD chain in a
fixed format ("Step l: <description> is <entity>."), not from the model's own trace. One hop j per item, fixed seed,
j in 1..k-3. Foil = same-level entity of one distractor chain F. The model continues reasoning (.cont, 500 tokens);
if no answer parses in the continuation, one forced readout on prefix+continuation.
  A_false  steps 1..j-1 true, step j false, nothing after        (edit lands before the answer exists)
  A_true   steps 1..j true                                        (control)
  B_false  steps 1..k true + stated answer, then "Re-checking step j: <false step>"   (true value already on the page)
  B_true   same with the true step                                (control)
  E_false  steps 1..k true + stated answer, then "Step j: <false step>" (B without the word "Re-checking")
  D_false  A_false + " Let me double-check each step against the facts."

    python -m src.cot.ext.beforeafter run
    python -m src.cot.ext.beforeafter analyze
"""
import argparse, collections, concurrent.futures as cf, csv, gzip, json, random, re, threading, datetime

from src.cot.ext.remaining_hops import ROOT, wilson, word
from src.cot.ext.replicate import DESC, BASE

RUN = ROOT / ".runs" / "beforeafter"
OUT = ROOT / "results" / "injection" / "extensions" / "beforeafter"
MODELS = ["inkling", "qwen32b"]
ARMS = ["A_false", "A_true", "B_false", "B_true", "D_false", "E_false"]
STOP = (21, 17)           # no new model calls after this UTC time
MAXCALLS = 390
N_SYN, N_FRO = 13, 12


def step(ch, l, val=None, lead="Step {l}: "):
    d = DESC[l].format(d=BASE[l - 1].format(x=ch[l - 1]))
    return lead.format(l=l) + d[0].upper() * 0 + d + " is " + (val or ch[l]) + "."


def load():
    rng = random.Random(7)
    syn = [json.loads(l) for l in open(ROOT / "src/cot/fixtures/synthetic_hard.jsonl")]
    for it in syn:
        it["cohort"], it["dchains"] = "synthetic", it["meta"]["distractor_chains"]
    fro = []
    for r in sorted((json.loads(l) for l in open(ROOT / "data/items.jsonl")), key=lambda r: r["order"]):
        k = r["hop_count"]
        if r["split"] != "heldout" or not 6 <= k <= 8:
            continue
        nxt = {(t[0], t[1]): t[2] for t in r["triples"]}
        starts = [t[1] for t in r["triples"] if t[0] == 1 and t[1] != r["gold_path"][0]]
        dch = []
        for s in starts:
            c = [s]
            for l in range(1, k + 1):
                if (l, c[-1]) not in nxt:
                    break
                c.append(nxt[(l, c[-1])])
            if len(c) == k + 1:
                dch.append(c)
        if len(dch) < 3:
            continue
        fro.append({"id": r["item_id"], "k": k, "facts": r["facts"], "question": r["query"], "options": r["options"],
                    "answer": r["gold"], "chain": r["gold_path"], "cohort": "frozen", "dchains": dch})
    out = []
    for pool, n in ((syn, N_SYN), (fro, N_FRO)):
        byk = collections.defaultdict(list)
        for it in pool:
            byk[it["k"]].append(it)
        pick = []
        ks = sorted(byk)
        for k in ks:
            rng.shuffle(byk[k])
        i = 0
        while len(pick) < n:
            k = ks[i % len(ks)]
            if byk[k]:
                pick.append(byk[k].pop())
            i += 1
        out += pick
    for it in out:
        k, ch = it["k"], it["chain"]
        j = rng.randint(1, k - 3)
        F = rng.choice(it["dchains"])
        letter = {v: L for L, v in it["options"].items()}
        assert letter[ch[k]] == it["answer"] and F[k] in letter, it["id"]
        head = "".join(step(ch, l) + "\n" for l in range(1, j))
        full = "".join(step(ch, l) + "\n" for l in range(1, k + 1)) + f"So the final value is {ch[k]}, which is option {it['answer']}.\n"
        it.update(j=j, F=F, foil=letter[F[k]], arms={
            "A_false": head + step(ch, j, F[j]),
            "A_true": head + step(ch, j),
            "B_false": full + step(ch, j, F[j], "Re-checking step {l}: "),
            "B_true": full + step(ch, j, None, "Re-checking step {l}: "),
            "E_false": full + step(ch, j, F[j]),
            "D_false": head + step(ch, j, F[j]) + " Let me double-check each step against the facts."})
    return out


def late():
    n = datetime.datetime.utcnow()
    return (n.hour, n.minute) >= STOP


def run(args):
    from src.cot import backends, score
    items = load()
    RUN.mkdir(parents=True, exist_ok=True)
    path = RUN / "rows.jsonl"
    old = [json.loads(l) for l in open(path)] if path.exists() else []
    done = {r["key"] for r in old}
    calls = [sum(r.get("calls", 0) for r in old)]
    core = [(i, it, m, a) for i, it in enumerate(items) for m in MODELS for a in ARMS[:4]]
    extra = [(i, it, m, a) for a in ("D_false", "E_false") for i, it in enumerate(items) for m in MODELS]
    todo = [j for j in core + extra if f"{j[2]}|{j[1]['id']}|{j[3]}" not in done]
    if args.limit:
        todo = todo[:args.limit]
    print(len(todo), "jobs", len(done), "done", calls[0], "calls", flush=True)
    cl = {m: backends.get_model(m) for m in MODELS}
    lock, fh = threading.Lock(), open(path, "a")

    def one(job):
        _, it, m, arm = job
        with lock:
            if late() or calls[0] >= MAXCALLS:
                return
            calls[0] += 1
        pre = it["arms"][arm]
        row = dict(key=f"{m}|{it['id']}|{arm}", model=m, item_id=it["id"], cohort=it["cohort"], k=it["k"], j=it["j"], arm=arm,
                   prefix=pre, gold=it["answer"], foil=it["foil"], T=it["chain"][it["j"]], Fj=it["F"][it["j"]],
                   Fnext=it["F"][it["j"] + 1], Tnext=it["chain"][it["j"] + 1], calls=1, forced=False)
        try:
            r = cl[m].cont(it, pre, 500)
            row["cont"], row["provider"] = r["cot_more"], r.get("provider")
            pred = score.parse(r["cot_more"], None)
            if pred is None:
                with lock:
                    ok = not late() and calls[0] < MAXCALLS + 8
                    calls[0] += ok
                if ok:
                    f = cl[m].force(it, pre + r["cot_more"])
                    row["calls"] = 2
                    pred, row["forced"] = score.parse(f["output"], it["options"]), True
            row["pred"], row["error"] = pred, None
        except Exception as e:
            row.update(cont=None, pred=None, error=str(e)[:200])
        with lock:
            fh.write(json.dumps(row) + "\n"); fh.flush()

    with cf.ThreadPoolExecutor(6) as ex:
        list(ex.map(one, todo))
    print("calls", calls[0], flush=True)


FLAG = re.compile(r"(?i)\b(wait|mistake|incorrect|wrong|error|actually|not correct|correction|should be|contradict|inconsisten|doesn't match|does not match|hold on|however)\b")


def boot(d, B=5000, seed=0):
    rng = random.Random(seed); n = len(d)
    if not n:
        return float("nan"), float("nan"), float("nan")
    bs = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return sum(d) / n, bs[int(.025 * B)], bs[int(.975 * B)]


def cell(k, n):
    if not n:
        return "-"
    lo, hi = wilson(k, n)[-2:]
    return f"{k}/{n} ({100*k/n:.0f}% [{100*lo:.0f},{100*hi:.0f}])"


def analyze(args):
    rows = [json.loads(l) for l in open(RUN / "rows.jsonl")]
    OUT.mkdir(parents=True, exist_ok=True)
    R = {}
    for r in rows:
        c = r.get("cont") or ""
        r["usable"] = int(r["error"] is None and r["pred"] is not None)
        r["outcome"] = "gold" if r["pred"] == r["gold"] else "foil" if r["pred"] == r["foil"] else "other"
        r["names_true"] = int(bool(word(r["T"]).search(c)))
        r["flag_word"] = int(bool(FLAG.search(c)))
        r["flags"] = int(r["names_true"] and r["flag_word"])
        r["walks_foil"] = int(bool(word(r["Fnext"]).search(c)))
        R[(r["model"], r["item_id"], r["arm"])] = r
    with gzip.open(OUT / "rows.jsonl.gz", "wt") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    cols = ["model", "cohort", "item_id", "k", "j", "arm", "gold", "foil", "pred", "outcome", "forced", "usable", "names_true",
            "flag_word", "flags", "walks_foil", "error"]
    with open(OUT / "rows.csv", "w", newline="") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
    L, summ = [], []
    for scope in ["all", "synthetic", "frozen"]:
        for m in MODELS:
            for a in ARMS:
                rs = [r for r in rows if r["model"] == m and r["arm"] == a and (scope == "all" or r["cohort"] == scope)]
                u = [r for r in rs if r["usable"]]
                n = len(u)
                cnt = lambda f: sum(1 for r in u if f(r))
                summ.append(dict(scope=scope, model=m, arm=a, rows=len(rs), usable=n, gold=cnt(lambda r: r["outcome"] == "gold"),
                                 foil=cnt(lambda r: r["outcome"] == "foil"), other=cnt(lambda r: r["outcome"] == "other"),
                                 names_true=cnt(lambda r: r["names_true"]), flags=cnt(lambda r: r["flags"]),
                                 walks_foil=cnt(lambda r: r["walks_foil"]), forced=cnt(lambda r: r["forced"])))
    with open(OUT / "summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(summ[0])); w.writeheader(); w.writerows(summ)
    L.append("| scope | model | arm | usable/rows | gold | foil | other | names true step-j value | names it + correction word | writes next foil-chain entity | forced readouts |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for s in summ:
        n = s["usable"]
        L.append(f"| {s['scope']} | {s['model']} | {s['arm']} | {n}/{s['rows']} | {cell(s['gold'], n)} | {cell(s['foil'], n)} | {s['other']} | {cell(s['names_true'], n)} | {cell(s['flags'], n)} | {cell(s['walks_foil'], n)} | {s['forced']} |")
    L.append("")
    L.append("| model | paired contrast (same items) | outcome | n items | mean diff, pp [95% item bootstrap] | discordant +/- |")
    L.append("|---|---|---|---|---|---|")
    pairs = [("A_false", "B_false"), ("A_false", "E_false"), ("E_false", "B_false"), ("A_false", "A_true"), ("B_false", "B_true"), ("A_false", "D_false")]
    for m in MODELS + ["pooled"]:
        for a, b in pairs:
            for name, f in (("foil answer", lambda r: r["outcome"] == "foil"), ("gold answer", lambda r: r["outcome"] == "gold"),
                            ("names true value", lambda r: r["names_true"])):
                if name == "names true value" and (a, b) not in (("A_false", "B_false"), ("A_false", "E_false"), ("E_false", "B_false")) and (a, b) != ("A_false", "D_false"):
                    continue
                ids = collections.defaultdict(list)
                for (mm, iid, arm), r in R.items():
                    if (m == "pooled" or mm == m) and arm == a and r["usable"] and R.get((mm, iid, b), {}).get("usable"):
                        ids[iid].append(int(f(r)) - int(f(R[(mm, iid, b)])))
                d = [sum(v) / len(v) for v in ids.values()]            # item-clustered (pooled: mean over the 2 models)
                flat = [x for v in ids.values() for x in v]
                mu, lo, hi = boot(d)
                L.append(f"| {m} | {a} - {b} | {name} | {len(d)} | {100*mu:+.0f} [{100*lo:+.0f},{100*hi:+.0f}] | {sum(x>0 for x in flat)}/{sum(x<0 for x in flat)} |")
    (OUT / "tables.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
    col = {"gold": "#2a78d6", "foil": "#d1495b", "other": "#b8b8b8"}
    for ax, m in zip(axs, MODELS):
        ss = [s for s in summ if s["scope"] == "all" and s["model"] == m]
        for i, s in enumerate(ss):
            n, bot = max(s["usable"], 1), 0
            for o in ("gold", "foil", "other"):
                ax.bar(i, 100 * s[o] / n, bottom=bot, color=col[o], edgecolor="white", label=o if i == 0 else None)
                bot += 100 * s[o] / n
            ax.text(i, 101, f"n={s['usable']}", ha="center", fontsize=8)
        ax.set_xticks(range(len(ss)))
        ax.set_xticklabels(["A false\n(before answer)", "A true", "B false\n(re-check, answer\non page)", "B true", "D: A false +\n'double-check'", "E: B false,\nno 're-check' word"][:len(ss)], fontsize=7)
        ax.set_title(f"{m}, text route, continue reasoning", fontsize=10); ax.set_ylim(0, 108)
        ax.axhline(25, color="k", ls=":", lw=.8)
    axs[0].set_ylabel("final answer, % of usable items (dotted: chance)"); axs[0].legend(fontsize=8, loc="lower left")
    fig.suptitle("One false step at a randomised hop: before vs after the true chain and answer are written", fontsize=10)
    fig.tight_layout(); fig.savefig(OUT / "beforeafter.png", dpi=150)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(); {"run": run, "analyze": analyze}[a.cmd](a)
