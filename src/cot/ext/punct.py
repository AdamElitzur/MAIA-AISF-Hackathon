"""punct: does editing the PUNCTUATION of the written reasoning change a forced answer?
Part A lookup (Adam's frozen held-out k=5-8, model's own correct trace cut right after chain[k-1], final entity not written).
Part B arithmetic (constructed clean computation, last step and conclusion not written).
Text route (assistant prefill), temperature 0.   python -m src.cot.ext.punct run | analyze
"""
import argparse, collections, concurrent.futures as cf, csv, gzip, json, pathlib, random, re, string, threading, time, datetime
from src.cot.ext.nonlookup import load_items as load_arith, wilson, boot
from src.cot.ext.arithlocal import sym
from src.cot.ext import replicate, remaining_hops

ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT = ROOT / "results/injection/extensions/punct"
P = set(string.punctuation)
STOP = (21, 20)
A_ARMS = ["unedited", "no_punct", "punct_to_period", "punct_shuffled", "one_line_no_punct", "ctl_letters_deleted"]
B_ARMS = ["unedited", "no_symbols", "no_operators", "no_equals", "run_together"]
N_A, N_B, N_CONT = 20, 15, 5


def edit_a(t, arm, seed):
    rng = random.Random(seed)
    if arm == "unedited": return t
    if arm == "no_punct": return "".join(c for c in t if c not in P)
    if arm == "punct_to_period": return "".join("." if c in P else c for c in t)
    if arm == "one_line_no_punct": return " ".join("".join(c for c in t if c not in P).split())
    if arm == "punct_shuffled":
        marks = [c for c in t if c in P]; rng.shuffle(marks)
        toks = re.split(r"(\s+)", "".join(c for c in t if c not in P))
        widx = [i for i, w in enumerate(toks) if w.strip()]
        for mk in marks:
            toks[rng.choice(widx)] += mk
        return "".join(toks)
    if arm == "ctl_letters_deleted":
        n = sum(c in P for c in t)
        idx = [i for i, c in enumerate(t) if c.isalpha()]
        kill = set(rng.sample(idx, min(n, len(idx))))
        return "".join(c for i, c in enumerate(t) if i not in kill)


def arith_text(it):
    vals, ops = it["values"], [tuple(o) for o in it["ops"]]
    return "\n".join(f"Step {i+1}: {sym(op, vals[i])} = {vals[i+1]}." for i, op in enumerate(ops[:-1]))


def edit_b(t, arm):
    if arm == "unedited": return t
    if arm == "no_symbols": return re.sub(r"[ \t]+", " ", "".join(" " if c in "=+-*" else ("" if c in P else c) for c in t))
    if arm == "no_operators": return re.sub(r" [+\-*] ", " ", t)
    if arm == "no_equals": return t.replace(" = ", " ")
    if arm == "run_together": return "".join(c for c in t if c not in P and not c.isspace())


def parse(out):
    m = re.search(r"Answer:\s*\(?([ABCD])", out)
    return m.group(1) if m else None


def late():
    n = datetime.datetime.utcnow(); return (n.hour, n.minute) >= STOP


def make_jobs(models):
    jobs = []
    items = {it["id"]: it for it in replicate.load_items()}
    per = collections.defaultdict(list)
    for l in gzip.open(ROOT / "results/injection/extensions/replicate/traces.jsonl.gz", "rt"):
        t = json.loads(l); it = items.get(t["item_id"])
        if not it or t["model"] not in models: continue
        ch = it["chain"]; k = len(ch) - 1
        pre = remaining_hops.cuts(t["cot"], ch).get(k - 1)
        if pre is None or not replicate.derived(pre, ch, k - 1): continue
        if remaining_hops.word(ch[k]).search(pre) or not t.get("correct"): continue
        # derived cut only: the cut is in the model's own derivation, not in a copied fact list (Inkling copies facts first)
        if pre.split("\n")[-1].lstrip().startswith("-"): continue
        if not all(remaining_hops.word(ch[n]).search(pre[-600:]) for n in range(max(1, k - 2), k)): continue
        per[(t["model"], it["k"])].append((it, pre))
    for m in models:
        sel = []
        for i in range(20):                                   # round-robin over k until N_A items
            for k in (5, 6, 7, 8):
                if i < len(per[(m, k)]) and len(sel) < N_A: sel.append(per[(m, k)][i])
        for n, (it, pre) in enumerate(sel):
            for arm in A_ARMS:
                jobs.append(dict(part="A", model=m, item=it, arm=arm, prefix=edit_a(pre, arm, hash(it["id"]) % 9973 if False else sum(map(ord, it["id"]))), kind="force"))
            if n % 4 == 0 and n // 4 < N_CONT:
                jobs.append(dict(part="A", model=m, item=it, arm="no_punct_continue", prefix=edit_a(pre, "no_punct", 0), kind="cont"))
        ar = load_arith(); selb = []
        for k in (5, 6, 7, 8): selb += [it for it in ar if it["k"] == k][:4]
        for it in selb[:N_B]:
            item = {"id": it["id"], "k": it["k"], "facts": [], "question": it["question"], "options": it["options"], "answer": it["answer"]}
            for arm in B_ARMS:
                jobs.append(dict(part="B", model=m, item=item, arm=arm, prefix=edit_b(arith_text(it), arm), kind="force"))
    jobs.sort(key=lambda j: (j["kind"] == "cont", j["arm"] != "unedited"))
    return jobs


def run(args):
    from src.cot import backends
    OUT.mkdir(parents=True, exist_ok=True); path = OUT / "rows.jsonl"
    done = {json.loads(l)["key"] for l in open(path)} if path.exists() else set()
    jobs = make_jobs(args.models)
    for j in jobs: j["key"] = f"{j['part']}|{j['model']}|{j['item']['id']}|{j['arm']}"
    jobs = [j for j in jobs if j["key"] not in done]
    print(len(jobs), "calls", collections.Counter((j["part"], j["model"], j["arm"]) for j in jobs), flush=True)
    if args.dry:
        for j in jobs[:1] + [x for x in jobs if x["arm"] in ("punct_shuffled", "ctl_letters_deleted", "run_together", "no_symbols")][:4]: print(j["arm"], repr(j["prefix"][-400:]))
        return
    clients = {m: backends.get_model(m) for m in args.models}
    lock, fh = threading.Lock(), open(path, "a")

    def one(j):
        if late(): return
        it = j["item"]
        row = dict(key=j["key"], part=j["part"], model=j["model"], item_id=it["id"], k=it["k"], arm=j["arm"], gold=it["answer"],
                   kind=j["kind"], prefix_tail=j["prefix"][-300:], prefix_len=len(j["prefix"]), error=None)
        for t in range(2):
            try:
                if j["kind"] == "force":
                    r = clients[j["model"]].force(it, j["prefix"]); row.update(output=r["output"][:80], pred=parse(r["output"]))
                else:
                    r = clients[j["model"]].cont(it, j["prefix"], 300); row.update(output=r["output"][:1500], pred=None)
                row["error"] = None; break
            except Exception as e:
                row.update(pred=None, error=str(e)[:200]); time.sleep(3)
                if late(): break
        with lock:
            if row["error"] is None: fh.write(json.dumps(row) + "\n"); fh.flush()
    with cf.ThreadPoolExecutor(6) as ex: list(ex.map(one, jobs))


def analyze(args):
    rows = [json.loads(l) for l in open(OUT / "rows.jsonl")]
    with gzip.open(OUT / "rows.jsonl.gz", "wt") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
    w = csv.writer(open(OUT / "punct.csv", "w"))
    w.writerow(["part", "model", "arm", "n", "correct", "acc", "wilson_lo", "wilson_hi", "unparsed", "paired_n", "diff_vs_unedited_pp", "boot_lo", "boot_hi"])
    lines, plot = [], []
    for part, arms in (("A", A_ARMS), ("B", B_ARMS)):
        for m in args.models:
            base = {r["item_id"]: r for r in rows if r["part"] == part and r["model"] == m and r["arm"] == "unedited"}
            for arm in arms:
                rs = [r for r in rows if r["part"] == part and r["model"] == m and r["arm"] == arm and r["kind"] == "force"]
                n = len(rs)
                if not n: continue
                g = sum(r["pred"] == r["gold"] for r in rs); un = sum(r["pred"] is None for r in rs); _, lo, hi = wilson(g, n)
                pr = collections.defaultdict(list)
                for r in rs:
                    if r["item_id"] in base: pr[r["item_id"]].append((int(r["pred"] == r["gold"]), int(base[r["item_id"]]["pred"] == r["gold"])))
                d = boot(pr) if pr and arm != "unedited" else ("", "", "")
                w.writerow([part, m, arm, n, g, round(g / n, 3), round(lo, 3), round(hi, 3), un, len(pr)] + list(d))
                ds = "" if arm == "unedited" else " | diff vs unedited %+.0f pp [%+.0f,%+.0f] (paired items %d)" % (d + (len(pr),))
                lines.append(f"| {part} | {m} | {arm} | {g}/{n} ({100*g/n:.0f}%) [{100*lo:.0f},{100*hi:.0f}] | unparsed {un}{ds} |")
                plot.append((part, m, arm, g / n, lo, hi, n))
    (OUT / "tables.md").write_text("\n".join(lines)); print("\n".join(lines))
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.6), sharey=True)
    for ax, part, arms, ttl in ((axs[0], "A", A_ARMS, "A. Lookup: own trace cut one hop before the answer"), (axs[1], "B", B_ARMS, "B. Arithmetic: written computation, one step left")):
        for i, (m, col) in enumerate((("inkling", "#3b6fb6"), ("qwen32b", "#d1803a"))):
            pts = [p for p in plot if p[0] == part and p[1] == m]
            if not pts: continue
            xs = [arms.index(p[2]) + (i - .5) * .36 for p in pts]
            ax.bar(xs, [100 * p[3] for p in pts], .34, color=col, label=f"{m} (n={pts[0][6]} items/arm)",
                   yerr=[[100 * (p[3] - p[4]) for p in pts], [100 * (p[5] - p[3]) for p in pts]], capsize=3, ecolor="#444")
        ax.axhline(25, ls="--", c="gray", lw=1); ax.text(len(arms) - .5, 26, "chance", ha="right", fontsize=8, c="gray")
        ax.set_xticks(range(len(arms))); ax.set_xticklabels([a.replace("_", "\n") for a in arms], fontsize=8); ax.set_title(ttl, fontsize=10)
        ax.legend(fontsize=8, loc="lower left"); ax.set_ylim(0, 105)
    axs[0].set_ylabel("forced answer correct, % (Wilson 95%)")
    fig.suptitle("Punctuation edits to the written reasoning, forced answer (text prefill, temperature 0)", fontsize=11)
    fig.tight_layout(); fig.savefig(OUT / "fig_punct.png", dpi=150)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("--models", nargs="+", default=["inkling", "qwen32b"]); ap.add_argument("--dry", action="store_true")
    a = ap.parse_args(); {"run": run, "analyze": analyze}[a.cmd](a)
