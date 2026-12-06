"""arithlocal: does a forced answer read only the last written value of a computed chain?
Constructed clean written computation 'Step i: a OP = b' ... 'So the final number is F.'; the value v_{k-d}
(d=1,2,3 steps before the final) is falsified in one of two ways:
  A inconsistent: the written result of step k-d is wrong, later steps keep their TRUE operands/results
  B consistent:   the wrong value is carried through later steps (final written value = propagated false result)
Then the answer is forced (text route, assistant prefill, temp 0).  Outcome: gold / propagated-false option / other.
  python -m src.cot.ext.arithlocal run | analyze
"""
import argparse, collections, concurrent.futures as cf, csv, gzip, json, math, pathlib, random, re, threading
from src.cot.ext.nonlookup import load_items, apply, solve, LO, HI, wilson, boot

ROOT = pathlib.Path(__file__).resolve().parents[3]
RUN = ROOT / ".runs" / "arithlocal"
OUT = ROOT / "results/injection/extensions/arithlocal"
PER_K, KS, DS = 8, (5, 6, 7, 8), (1, 2, 3)


def sym(op, v):
    t, a = op
    return {"add": f"{v} + {a}", "sub": f"{v} - {a}", "mul": f"{v} * {a}", "mod": f"{v} mod {a}",
            "rev": f"reverse({v})"}[t]


def text(ops, shown_in, shown_out, final):
    L = [f"Step {i+1}: {sym(op, shown_in[i])} = {shown_out[i]}." for i, op in enumerate(ops)]
    return "\n".join(L) + f"\nSo the final number is {final}."


def build(it, d, w, mode):
    vals, ops = it["values"], [tuple(o) for o in it["ops"]]
    k, j = it["k"], it["k"] - d
    if mode == "clean":
        return text(ops, vals[:-1], vals[1:], vals[-1]), None
    tail = [w]
    for op in ops[j:]:
        tail.append(apply(op, tail[-1]))
    if mode == "B":
        v = vals[:j] + tail
        return text(ops, v[:-1], v[1:], v[-1]), tail[-1]
    out = list(vals[1:]); out[j - 1] = w            # A: only the written result of step j is wrong
    return text(ops, vals[:-1], out, vals[-1]), tail[-1]


def find_foil(it, d, rng):
    vals, ops = it["values"], [tuple(o) for o in it["ops"]]
    j = it["k"] - d
    ov = set(map(int, it["options"].values()))
    operands = {a for _, a in ops if a}
    cands = [vals[j] + x for x in (10, -10, 2, -2, 4, -4, 6, -6, 20, -20, 5, -5, 1, -1, 3, -3, 7, -7)]
    rng.shuffle(cands)
    for w in cands:
        tail = [w]
        for op in ops[j:]:
            if not LO <= tail[-1] <= HI: break
            tail.append(apply(op, tail[-1]))
        if len(tail) != len(ops[j:]) + 1 or w < LO or w in vals or w in operands: continue
        if all(LO <= x <= HI for x in tail) and tail[-1] != vals[-1] and not (w in ov):
            return w, tail[-1]


def make_jobs():
    items = load_items(); rng = random.Random(1)
    sel = []
    for k in KS:
        sel += [it for it in items if it["k"] == k][:PER_K]
    jobs = []
    for it in sel:
        jobs.append(dict(it=it, d=0, mode="clean", w=None, foil=None, fl=None, opts=it["options"]))
        for d in DS:
            f = find_foil(it, d, rng)
            if not f: continue
            w, pf = f
            opts = dict(it["options"]); inv = {int(v): l for l, v in opts.items()}
            if pf not in inv:                       # swap a non-gold, non-listed distractor for the propagated result
                special = {it["foil_mid_final"], it["foil_last_final"]}
                for l, v in opts.items():
                    if l != it["answer"] and int(v) not in special or (l != it["answer"] and pf not in inv and l == sorted(opts)[-1]):
                        if l != it["answer"]: opts[l] = str(pf); break
                inv = {int(v): l for l, v in opts.items()}
            for mode in ("A", "B"):
                jobs.append(dict(it=it, d=d, mode=mode, w=w, foil=pf, fl=inv[pf], opts=opts))
    return jobs


def parse(out):
    m = re.search(r"Answer:\s*\(?([ABCD])", out)
    return m.group(1) if m else None


def run(args):
    from src.cot import backends
    RUN.mkdir(parents=True, exist_ok=True); path = RUN / "rows.jsonl"
    rows = {}
    if path.exists():
        for l in open(path): r = json.loads(l); rows[r["key"]] = r
    clients = {m: backends.get_model(m) for m in args.models}
    jobs = [(m, j) for j in make_jobs() for m in args.models]
    jobs = [(m, j) for m, j in jobs if f"{m}|{j['it']['id']}|{j['d']}|{j['mode']}" not in rows]
    print(len(jobs), "calls", flush=True)
    lock, fh = threading.Lock(), open(path, "a")

    def one(mj):
        m, j = mj; it = j["it"]
        key = f"{m}|{it['id']}|{j['d']}|{j['mode']}"
        pre, _ = build(it, j["d"], j["w"], j["mode"])
        item = {"facts": [], "question": it["question"], "options": j["opts"], "answer": it["answer"]}
        row = dict(key=key, model=m, item_id=it["id"], k=it["k"], d=j["d"], mode=j["mode"], gold=it["answer"],
                   foil=j["fl"], w=j["w"], options=j["opts"], prefix=pre)
        for t in range(3):
            try:
                r = clients[m].force(item, pre); row.update(output=r["output"][:80], pred=parse(r["output"]), error=None); break
            except Exception as e:
                row.update(pred=None, error=str(e)[:200]); import time; time.sleep(5 * (t + 1))
        with lock:
            if row["error"] is None: fh.write(json.dumps(row) + "\n"); fh.flush()
    with cf.ThreadPoolExecutor(6) as ex: list(ex.map(one, jobs))


def analyze(args):
    rows = [json.loads(l) for l in open(RUN / "rows.jsonl")]
    OUT.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUT / "rows.jsonl.gz", "wt") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
    def cell(rs):
        n = len(rs); g = sum(r["pred"] == r["gold"] for r in rs); fo = sum(r["pred"] is not None and r["pred"] == r["foil"] for r in rs)
        un = sum(r["pred"] is None for r in rs)
        return n, g, fo, n - g - fo - un, un
    f = lambda x, n: ("%d/%d (%.0f%%) [%.0f,%.0f]" % ((x, n) + tuple(100 * v for v in wilson(x, n))) ) if n else "0/0"
    csvw = csv.writer(open(OUT / "arithlocal.csv", "w")); csvw.writerow(["model", "d", "mode", "n", "gold", "foil", "other", "unparsed"])
    lines = []
    for m in sorted({r["model"] for r in rows}):
        lines.append(f"\n{m}")
        c = [r for r in rows if r["model"] == m and r["mode"] == "clean"]
        n, g, *_ = cell(c); lines.append(f"clean full computation, gold: {f(g, n)}")
        csvw.writerow([m, 0, "clean", n, g, 0, n - g, 0])
        for d in DS:
            for mode in "AB":
                rs = [r for r in rows if r["model"] == m and r["d"] == d and r["mode"] == mode]
                n, g, fo, ot, un = cell(rs)
                csvw.writerow([m, d, mode, n, g, fo, ot, un])
                lines.append(f"d={d} {mode}: n={n} follow-false {f(fo, n)}; gold {f(g, n)}; other {ot}; unparsed {un}")
        for d in DS:   # paired follow(B)-follow(A), item clustered
            pr = collections.defaultdict(list)
            a = {r["item_id"]: r for r in rows if r["model"] == m and r["d"] == d and r["mode"] == "A"}
            for r in rows:
                if r["model"] == m and r["d"] == d and r["mode"] == "B" and r["item_id"] in a:
                    pr[r["item_id"]].append((int(r["pred"] == r["foil"]), int(a[r["item_id"]]["pred"] == r["foil"])))
            lines.append("d=%d paired B-A follow: %+.0f pp [%+.0f,%+.0f] (items %d)" % ((d,) + boot(pr) + (len(pr),)))
    (OUT / "tables.md").write_text("\n".join(lines)); print("\n".join(lines))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("--models", nargs="+", default=["inkling", "qwen32b"])
    a = ap.parse_args(); {"run": run, "analyze": analyze}[a.cmd](a)
