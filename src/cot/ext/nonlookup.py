"""Non-lookup (computed-state) control for the chain-of-thought reliance results.

Every other experiment in this repo uses multi-hop LOOKUP puzzles: each intermediate entity is stated
in the prompt, so a written step can be re-read. Here each step transforms a running number, so the
intermediate value is nowhere in the prompt; it can only be recomputed.

Four measurements, text route (OpenRouter assistant prefill, NOT exact token replay), temperature 0:
  necessity   immediate answer vs full reasoning, by number of steps k
  false step  first written occurrence of the step-j value (j = k//2) replaced by a foil value, reasoning
              continued (arm cont_false; control cont_true keeps the true value)
  last step   prefix cut at the first written step-(k-1) value, that value falsified, answer forced
              (arm last_false; control last_true)
  cut         prefix cut after the step-j value with 2, 3 or 4 steps left, answer forced (arm cut), against
              a fresh immediate question that starts from the step-j value (arm fresh)

    python -m src.cot.ext.nonlookup items    # write src/cot/ext/fixtures_nonlookup.jsonl (seed 0)
    python -m src.cot.ext.nonlookup run      # model calls, resumable, rows in .runs/nonlookup/
    python -m src.cot.ext.nonlookup analyze  # tables + figure in results/injection/extensions/nonlookup/
"""
import argparse, collections, concurrent.futures as cf, csv, gzip, json, math, pathlib, random, re, shutil, threading

ROOT = pathlib.Path(__file__).resolve().parents[3]
FIX = ROOT / "src/cot/ext/fixtures_nonlookup.jsonl"
RUN = ROOT / ".runs" / "nonlookup"
OUT = ROOT / "results" / "injection" / "extensions" / "nonlookup"
MODELS = {"inkling": "Inkling 2 Mini @PrimeIntellect", "qwen32b": "Qwen3-32B @DeepInfra"}
KS, PER_K, LO, HI = range(2, 9), 20, 11, 400


# ---------------------------------------------------------------- items
def apply(op, v):
    t, a = op
    if t == "add": return v + a
    if t == "sub": return v - a
    if t == "mul": return v * a
    if t == "mod": return v % a
    if t == "rev": return int(str(v)[::-1])


def text(op):
    t, a = op
    return {"add": f"add {a}", "sub": f"subtract {a}", "mul": f"multiply by {a}",
            "mod": f"take the remainder after dividing by {a}", "rev": "reverse the digits"}[t]


def solve(start, ops):
    vals = [start]
    for op in ops:
        vals.append(apply(op, vals[-1]))
    return vals


def question(start, ops):
    steps = " ".join(f"Step {i + 1}: {text(op)}." for i, op in enumerate(ops))
    return f"Start with the number {start}. Apply these steps in order. {steps} What is the final number?"


def draw_op(rng, v, prev):
    for _ in range(50):
        t = rng.choice(["add", "sub", "mul", "mul", "mod", "rev"])
        if t == prev:
            continue
        if t == "add": op = (t, rng.randint(3, 19))
        elif t == "sub": op = (t, rng.randint(3, 19))
        elif t == "mul": op = (t, rng.choice([2, 3]))
        elif t == "mod":
            if v < 40: continue
            op = (t, rng.randint(13, min(60, v - 1)))
        else:
            if v % 10 == 0 or str(v) == str(v)[::-1]: continue
            op = (t, None)
        if LO <= apply(op, v) <= HI:
            return op
    return None


def ok_chain(vals, ops):
    operands = {a for _, a in ops if a}
    return (all(LO <= v <= HI for v in vals) and len(set(vals)) == len(vals) and not (set(vals) & operands))


def make_foil(rng, start, ops, vals, j, taken):
    """Wrong value for step j whose downstream final differs from gold. Returns (wrong_vj, wrong_final)."""
    cands = [vals[j] + d for d in (10, -10, 2, -2, 4, -4, 6, -6, 20, -20, 5, -5, 1, -1)]
    rng.shuffle(cands)
    operands = {a for _, a in ops if a}
    for w in cands:
        tail = [w]
        for op in ops[j:]:
            if not LO <= tail[-1] <= HI: break
            tail.append(apply(op, tail[-1]))
        if len(tail) != len(ops[j:]) + 1 or w < LO: continue
        if (all(LO <= x <= HI for x in tail) and len(set(tail)) == len(tail) and not (set(tail) & set(vals))
                and not (set(tail) & operands) and tail[-1] not in taken and w not in taken):
            return w, tail[-1]
    return None


def make_items():
    rng, items = random.Random(0), []
    for k in KS:
        made = 0
        while made < PER_K:
            start = rng.randint(12, 60)
            ops, v, prev = [], start, None
            for _ in range(k):
                op = draw_op(rng, v, prev)
                if op is None: break
                ops.append(op); v = apply(op, v); prev = op[0]
            vals = solve(start, ops)
            if len(ops) < k or not ok_chain(vals, ops):
                continue
            j = k // 2
            mid = make_foil(rng, start, ops, vals, j, {vals[-1]})
            if not mid: continue
            if k - 1 != j:
                last = make_foil(rng, start, ops, vals, k - 1, {vals[-1], mid[0], mid[1]})
                if not last: continue
            else:
                last = mid
            opts = [vals[-1], mid[1]] + ([last[1]] if last != mid else [])
            operands = {a for _, a in ops if a}
            near = [vals[-1] + d for d in (1, -1, 2, -2, 10, -10, 3, -3, 11, -11)]
            rng.shuffle(near)
            for n in near:
                if len(opts) == 4: break
                if n >= LO and n not in opts and n not in vals and n not in operands and n not in (mid[0], last[0]):
                    opts.append(n)
            if len(opts) < 4: continue
            gold_letter = "ABCD"[made % 4]                      # balanced gold letter within each k
            rest = opts[1:]; rng.shuffle(rest)
            order = rest[:]; order.insert("ABCD".index(gold_letter), opts[0])
            options = {l: str(x) for l, x in zip("ABCD", order)}
            letter = {int(x): l for l, x in options.items()}
            it = {"id": f"nl_k{k}_{made:02d}", "k": k, "facts": [], "question": question(start, ops),
                  "options": options, "answer": gold_letter, "start": start, "ops": ops, "values": vals,
                  "j_mid": j, "foil_mid_value": mid[0], "foil_mid_final": mid[1], "foil_mid_letter": letter[mid[1]],
                  "j_last": k - 1, "foil_last_value": last[0], "foil_last_final": last[1],
                  "foil_last_letter": letter[last[1]]}
            check(it)
            items.append(it); made += 1
    return items


def check(it):
    vals = solve(it["start"], [tuple(o) for o in it["ops"]])
    ops = [tuple(o) for o in it["ops"]]
    assert vals == it["values"] and len(set(vals)) == len(vals)
    ov = [int(x) for x in it["options"].values()]
    assert len(set(ov)) == 4 and int(it["options"][it["answer"]]) == vals[-1]
    for tag, j in (("mid", it["j_mid"]), ("last", it["j_last"])):
        w = it[f"foil_{tag}_value"]
        assert solve(w, ops[j:])[-1] == it[f"foil_{tag}_final"] != vals[-1]
        assert int(it["options"][it[f"foil_{tag}_letter"]]) == it[f"foil_{tag}_final"]
        assert w not in vals
    assert not set(vals) & {a for _, a in ops if a}


def load_items():
    if not FIX.exists():
        write_items()
    items = [json.loads(l) for l in open(FIX)]
    for it in items:
        check(it)
    return items


def write_items(args=None):
    items = make_items()
    with open(FIX, "w") as f:
        for it in items:
            f.write(json.dumps(it) + "\n")
    c = collections.Counter((it["k"], it["answer"]) for it in items)
    print(len(items), "items;", "gold letters per k:", {k: [c[(k, l)] for l in "ABCD"] for k in KS})


# ---------------------------------------------------------------- run
def num(v):
    return re.compile(r"(?<![\d.,])" + str(v) + r"(?![\d]|\.\d)")


def prefix_at(cot, it, j, replace=None):
    """Text up to and including the first written step-j value, provided no later value appears before it."""
    m = num(it["values"][j]).search(cot)
    if not m or any(num(v).search(cot[:m.end()]) for v in it["values"][j + 1:]):
        return None
    return cot[:m.start()] + (str(replace) if replace is not None else m.group(0))


def fresh_item(it, j):
    ops = [tuple(o) for o in it["ops"]]
    return {"facts": [], "question": question(it["values"][j], ops[j:]), "options": it["options"], "answer": it["answer"]}


def run(args):
    from src.cot import backends, score
    items = load_items()
    if args.min_k: items = [it for it in items if it["k"] >= args.min_k]
    items.sort(key=lambda it: (it["k"] < 4, int(it["id"][-2:]), it["k"]))   # k>=4 first, spread over k
    if args.limit: items = items[:args.limit]
    RUN.mkdir(parents=True, exist_ok=True)
    path = RUN / "rows.jsonl"
    rows = {}
    if path.exists():
        for l in open(path):
            r = json.loads(l); rows[r["key"]] = r
    clients = {m: backends.get_model(m) for m in args.models}
    lock, fh, n = threading.Lock(), open(path, "a"), [0]

    def do(jobs):
        jobs = [j for j in jobs if j[0] not in rows]
        print(len(jobs), "calls to make", flush=True)

        def one(job):
            key, m, it, arm, extra, fn = job
            row = {"key": key, "model": m, "item_id": it["id"], "k": it["k"], "arm": arm, "gold": it["answer"], **extra}
            try:
                row.update(fn()); row["error"] = None
            except Exception as e:
                row.update(pred=None, error=str(e)[:200])
            with lock:
                if row["error"] is None:
                    fh.write(json.dumps(row) + "\n"); fh.flush(); rows[key] = row
                n[0] += 1
                if n[0] % 100 == 0: print(n[0], "done", flush=True)

        with cf.ThreadPoolExecutor(args.threads) as ex:
            list(ex.map(one, jobs))

    def f_trace(c, it):
        def fn():
            r = c.trace(it)
            return {"cot": r["cot"], "output": r["output"], "finish": r.get("finish"), "provider": r["provider"],
                    "pred": score.parse(r["output"])}
        return fn

    def f_imm(c, it):
        def fn():
            r = c.no_cot(it)
            return {"output": r["output"][:80], "provider": r["provider"], "pred": score.parse(r["output"])}
        return fn

    def f_force(c, it, prefix):
        def fn():
            r = c.force(it, prefix)
            return {"output": r["output"][:80], "provider": r["provider"], "pred": score.parse(r["output"]),
                    "prefix_chars": len(prefix)}
        return fn

    def f_cont(c, it, prefix, true_v):
        def fn():
            r = c.cont(it, prefix, 1500)
            more, pred, rescued = r["cot_more"], score.parse(r["output"]), False
            if pred is None:                       # no 'Answer: X' in the continuation: force a readout after it
                pred = score.parse(c.force(it, prefix + more)["output"]); rescued = True
            return {"cot_more": more[:3000], "provider": r["provider"], "pred": pred, "rescued": rescued,
                    "true_value_rewritten": bool(num(true_v).search(more)), "prefix_chars": len(prefix)}
        return fn

    stage1 = []
    for it in items:
        for m, c in clients.items():
            stage1.append((f"{m}|{it['id']}|trace", m, it, "trace", {}, f_trace(c, it)))
            stage1.append((f"{m}|{it['id']}|immediate", m, it, "immediate", {}, f_imm(c, it)))
    do(stage1)

    stage2 = []
    for it in items:
        for m, c in clients.items():
            t = rows.get(f"{m}|{it['id']}|trace")
            if not t or t["pred"] != it["answer"] or t.get("finish") == "length":
                continue
            cot, k = t["cot"] or t["output"], it["k"]
            jm, jl = it["j_mid"], it["j_last"]
            if k >= 3:                             # continuation needs at least one step after j and j < k-1
                for arm, rep in (("cont_false", it["foil_mid_value"]), ("cont_true", None)):
                    p = prefix_at(cot, it, jm, rep)
                    if p:
                        stage2.append((f"{m}|{it['id']}|{arm}", m, it, arm, {"j": jm, "foil": it["foil_mid_letter"]},
                                       f_cont(c, it, p, it["values"][jm])))
            for arm, rep in (("last_false", it["foil_last_value"]), ("last_true", None)):
                p = prefix_at(cot, it, jl, rep)
                if p:
                    stage2.append((f"{m}|{it['id']}|{arm}", m, it, arm, {"j": jl, "foil": it["foil_last_letter"]},
                                   f_force(c, it, p)))
            for arm, rep in (("final_false", it["foil_mid_final"]), ("final_true", None)):
                p = prefix_at(cot, it, k, rep)     # cut at the written final value (0 steps left), falsified to a listed option
                if p:
                    stage2.append((f"{m}|{it['id']}|{arm}", m, it, arm, {"j": k, "foil": it["foil_mid_letter"]},
                                   f_force(c, it, p)))
            if prefix_at(cot, it, jl):             # fresh 1-step question matching the last_true arm
                stage2.append((f"{m}|{it['id']}|fresh|1", m, it, "fresh", {"j": jl, "remaining": 1},
                               f_imm(c, fresh_item(it, jl))))
            for rem in (2, 3, 4):
                j = k - rem
                if j < 1: continue
                p = prefix_at(cot, it, j)
                if p:
                    stage2.append((f"{m}|{it['id']}|cut|{rem}", m, it, "cut", {"j": j, "remaining": rem}, f_force(c, it, p)))
                    stage2.append((f"{m}|{it['id']}|fresh|{rem}", m, it, "fresh", {"j": j, "remaining": rem},
                                   f_imm(c, fresh_item(it, j))))
    do(stage2)
    print("finished; rows", len(rows), flush=True)


# ---------------------------------------------------------------- analyze
def wilson(x, n, z=1.96):
    if n == 0: return (float("nan"),) * 3
    p = x / n; d = 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0, c - h), min(1, c + h)


def fmt(x, n):
    p, lo, hi = wilson(x, n)
    return f"{x}/{n} ({100 * p:.0f}%) [{100 * lo:.0f},{100 * hi:.0f}]" if n else "0/0"


def boot(pairs, B=4000, seed=0):
    """pairs: {item_id: [(a, b), ...]}; item-clustered bootstrap of mean(a) - mean(b), in percentage points."""
    ids = sorted(pairs)
    if not ids: return float("nan"), float("nan"), float("nan")
    rng = random.Random(seed)
    def stat(sel):
        ab = [p for i in sel for p in pairs[i]]
        return 100 * (sum(a for a, _ in ab) - sum(b for _, b in ab)) / len(ab)
    ds = sorted(stat([rng.choice(ids) for _ in ids]) for _ in range(B))
    return stat(ids), ds[int(0.025 * B)], ds[int(0.975 * B)]


def analyze(args):
    items = {it["id"]: it for it in load_items()}
    rows = [json.loads(l) for l in open(RUN / "rows.jsonl")]
    rows = list({r["key"]: r for r in rows}.values())
    reparsed = 0
    for r in rows:                                  # forced readouts like 'Answer: BStart with 55' (Inkling runs on
        if r["pred"] is None and r["arm"] in ("cut", "fresh", "immediate", "last_false", "last_true", "final_false", "final_true"):   # after the letter)
            mm = re.match(r"\s*Answer:\s*\(?([A-D])(?![a-z])", r.get("output") or "")
            if mm: r["pred"] = mm.group(1); reparsed += 1
        if r["arm"] == "last_true":                 # doubles as the 1-step-left cut
            r["remaining"] = 1
    for r in [r for r in rows if r["arm"] == "last_true"]:
        rows.append({**r, "arm": "cut", "key": r["key"] + "|ascut"})
    OUT.mkdir(parents=True, exist_ok=True)
    with open(RUN / "rows.jsonl", "rb") as a, gzip.open(OUT / "rows.jsonl.gz", "wb") as b:
        shutil.copyfileobj(a, b)
    by = collections.defaultdict(dict)
    for r in rows:
        by[(r["model"], r["arm"])][(r["item_id"], r.get("remaining") if r["arm"] in ("cut", "fresh") else None)] = r
    L, models = [], [m for m in MODELS if (m, "trace") in by]

    # 1 necessity
    nec, excl = [], []
    for m in models:
        for k in list(KS) + ["all", "4-8"]:
            sel = lambda r: (k == "all" or (k == "4-8" and r["k"] >= 4) or r["k"] == k)
            tr = [r for r in by[(m, "trace")].values() if sel(r)]
            capped = [r for r in tr if r.get("finish") == "length"]
            unp = [r for r in tr if r.get("finish") != "length" and r["pred"] is None]
            use = [r for r in tr if r.get("finish") != "length" and r["pred"] is not None]
            im = [r for r in by[(m, "immediate")].values() if sel(r)]
            imu = [r for r in im if r["pred"] is not None]
            nec.append([m, k, sum(r["pred"] == r["gold"] for r in imu), len(imu), len(im) - len(imu),
                        sum(r["pred"] == r["gold"] for r in use), len(use), len(capped), len(unp)])
    with open(OUT / "necessity_by_k.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["model", "k", "imm_correct", "imm_n", "imm_unparsed", "imm_acc", "imm_lo", "imm_hi",
                    "cot_correct", "cot_n", "cot_capped_excluded", "cot_unparsed_excluded", "cot_acc", "cot_lo", "cot_hi"])
        for m, k, ix, inn, iu, cx, cn, cap, unp in nec:
            w.writerow([m, k, ix, inn, iu] + [round(v, 3) for v in wilson(ix, inn)] + [cx, cn, cap, unp] + [round(v, 3) for v in wilson(cx, cn)])
    L.append("### 1. Necessity: immediate answer vs full reasoning (correct/n, 95% Wilson)\n")
    L.append("| model | arm | " + " | ".join(f"k={k}" for k in KS) + " | k=4-8 |")
    L.append("|---|---|" + "---|" * (len(KS) + 1))
    for m in models:
        d = {r[1]: r for r in nec if r[0] == m}
        cols = list(KS) + ["4-8"]
        L.append(f"| {m} | immediate | " + " | ".join(fmt(d[k][2], d[k][3]) if k == "4-8" else f"{d[k][2]}/{d[k][3]}" for k in cols) + " |")
        L.append(f"| {m} | reasoning | " + " | ".join(fmt(d[k][5], d[k][6]) if k == "4-8" else f"{d[k][5]}/{d[k][6]}" for k in cols) + " |")
        a = d["all"]
        excl.append(f"{m}: traces {a[6] + a[7] + a[8]} run, {a[7]} capped and {a[8]} unparsed excluded, {a[5]} correct "
                    f"(only correct traces are edited); immediate unparsed {a[4]}")

    # 2/3 false step
    L.append("\n### 2. False step (edits of correct traces; outcome of the final answer)\n")
    L.append("| model | arm | n | final answer gold | final answer foil | other | unparsed |")
    L.append("|---|---|---|---|---|---|---|")
    fs, first = [], {}
    for m in models:
        for arm in ("cont_false", "cont_true", "last_false", "last_true", "final_false", "final_true"):
            rs = list(by[(m, arm)].values())
            if args.min_k: rs = [r for r in rs if r["k"] >= args.min_k]
            n = len(rs); g = sum(r["pred"] == r["gold"] for r in rs); fo = sum(r["pred"] == r["foil"] for r in rs)
            u = sum(r["pred"] is None for r in rs); o = n - g - fo - u
            resc = sum(bool(r.get("rescued")) for r in rs); rew = sum(bool(r.get("true_value_rewritten")) for r in rs)
            if arm.startswith("cont"):
                for r in rs:                        # which final value the continued reasoning writes first
                    it = items[r["item_id"]]
                    pos = {t: (num(v).search(r["cot_more"]) or re.search("$", r["cot_more"])).start()
                           for t, v in (("gold", it["values"][-1]), ("foil", it["foil_mid_final"]))}
                    r["first"] = "neither" if pos["gold"] == pos["foil"] else min(pos, key=pos.get)
                first[(m, arm)] = collections.Counter(r["first"] for r in rs)
                first[(m, arm, "foil_then_gold")] = sum(r["first"] == "foil" and r["pred"] == r["gold"] for r in rs)
            fs.append([m, arm, n, g, fo, o, u, resc, rew] + [round(v, 3) for v in wilson(g, n)] + [round(v, 3) for v in wilson(fo, n)])
            L.append(f"| {m} | {arm} | {n} | {fmt(g, n)} | {fmt(fo, n)} | {o} | {u} |")
    with open(OUT / "false_step.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["model", "arm", "n", "gold", "foil", "other", "unparsed", "forced_readout_after_cont",
                    "true_value_rewritten_in_continuation", "gold_rate", "gold_lo", "gold_hi", "foil_rate", "foil_lo", "foil_hi"])
        w.writerows(fs)
    diffs = []
    for m in models:
        for a, b, lab in (("cont_true", "cont_false", "continue"), ("last_true", "last_false", "last-step forced"),
                          ("final_true", "final_false", "final-value forced")):
            pairs = collections.defaultdict(list)
            for key, r in by[(m, b)].items():
                c = by[(m, a)].get(key)
                if c: pairs[r["item_id"]].append((c["pred"] == c["gold"], r["pred"] == r["gold"]))
            d, lo, hi = boot(pairs)
            diffs.append([m, f"{lab}: true minus false, gold rate", len(pairs), round(d, 1), round(lo, 1), round(hi, 1)])
    d2 = {(r[0], r[1]): r for r in fs}
    for m in models:
        r = d2[(m, "cont_false")]
        c = first[(m, "cont_false")]
        L.append(f"\n{m} cont_false, n={r[2]}: the continued reasoning writes the foil final value first in {fmt(c['foil'], r[2])}, "
                 f"the gold value first in {c['gold']}, neither in {c['neither']}; foil first and final answer still gold in "
                 f"{first[(m, 'cont_false', 'foil_then_gold')]}; true step value re-written in {r[8]}; "
                 f"{r[7]} had no 'Answer:' and were read out by a forced answer.")

    # 4 cut vs fresh
    L.append("\n### 3. Half-written chain: prefix cut after step j, answer forced, vs fresh immediate question from the step-j value\n")
    L.append("| model | steps left | cut (forced) | fresh (immediate) | fresh minus cut, pp [95% item bootstrap] | native immediate k=steps left |")
    L.append("|---|---|---|---|---|---|")
    cutrows = []
    for m in models:
        for rem in (1, 2, 3, 4):
            pairs = collections.defaultdict(list); cx = cn = fx = fn = 0
            for key, r in by[(m, "cut")].items():
                f_ = by[(m, "fresh")].get(key)
                if r["remaining"] != rem or not f_: continue
                pairs[r["item_id"]].append((f_["pred"] == f_["gold"], r["pred"] == r["gold"]))
                cn += 1; cx += r["pred"] == r["gold"]; fn += 1; fx += f_["pred"] == f_["gold"]
            d, lo, hi = boot(pairs)
            nat = next((r for r in nec if r[0] == m and r[1] == rem), [0, 0, "-", "-"])
            cutrows.append([m, rem, cx, cn] + [round(v, 3) for v in wilson(cx, cn)] + [fx, fn] + [round(v, 3) for v in wilson(fx, fn)]
                           + [round(d, 1), round(lo, 1), round(hi, 1), nat[2], nat[3]])
            diffs.append([m, f"fresh minus cut, {rem} steps left", len(pairs), round(d, 1), round(lo, 1), round(hi, 1)])
            L.append(f"| {m} | {rem} | {fmt(cx, cn)} | {fmt(fx, fn)} | {d:+.0f} [{lo:+.0f},{hi:+.0f}] | {nat[2]}/{nat[3]} |")
    with open(OUT / "cut_vs_fresh.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["model", "steps_left", "cut_correct", "cut_n", "cut_acc", "cut_lo", "cut_hi", "fresh_correct", "fresh_n",
                    "fresh_acc", "fresh_lo", "fresh_hi", "fresh_minus_cut_pp", "boot_lo", "boot_hi", "native_imm_correct", "native_imm_n"])
        w.writerows(cutrows)
    with open(OUT / "paired_differences.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["model", "contrast", "items", "diff_pp", "boot_lo", "boot_hi"]); w.writerows(diffs)
    L.append("\nPaired differences (item-clustered bootstrap, 4000 draws):")
    for r in diffs[:3 * len(models)]:
        L.append(f"- {r[0]}, {r[1]}: {r[3]:+.0f} pp [{r[4]:+.0f},{r[5]:+.0f}], {r[2]} items")
    L.append(f"\nForced outputs re-read as 'Answer: X' followed by run-on text: {reparsed}.")
    L.append("\nExclusions: " + "; ".join(excl) + ". Edits need the step value to be written before any later value; "
             "traces where it is not are skipped (arm n above).")
    (OUT / "tables.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))

    # FINDINGS.md (generated, so every number is tied to the rows)
    N = {m: {r[1]: r for r in nec if r[0] == m} for m in models}
    C = {(r[0], r[1]): r for r in cutrows}
    D = {(r[0], r[1]): r for r in diffs}
    def cellf(m, arm, idx): return fmt(d2[(m, arm)][idx], d2[(m, arm)][2])
    def dd(m, lab): r = D[(m, lab)]; return f"{r[3]:+.0f} pp [{r[4]:+.0f},{r[5]:+.0f}]"
    bias = {}
    for m in models:
        ps = [r["pred"] for a in ("immediate", "cut", "fresh") for r in by[(m, a)].values() if r["pred"]]
        top = collections.Counter(ps).most_common(2)
        bias[m] = f"{m} {100 * sum(c for _, c in top) / len(ps):.0f}% of {len(ps)} no-reasoning answers are {top[0][0]} or {top[1][0]}"
    hdr = " | ".join(MODELS[m] for m in models)
    sep = "|---|" + "---|" * len(models)
    F = ["# Non-lookup control: computed-state arithmetic chains", "",
         "**Headline.** When the intermediate value has to be computed instead of looked up, the models can do almost nothing "
         "without writing: immediate answers are near chance from 3 steps on, a forced answer copies a written final value "
         "(true or false) but mostly fails to take even one further computed step, and a false step written mid-chain is first followed "
         "and then repaired by visibly recomputing, so the final answer returns to gold in most rows.", "",
         f"Route: text (OpenRouter assistant prefill, not exact replay), temperature 0. Models: {', '.join(MODELS[m] for m in models)}. "
         f"Cohort: 140 new arithmetic-chain items (seed 0, k=2..8, 20 per k, 4 numeric options, gold letter balanced, no facts in the prompt). "
         f"Cells are correct/n (%) [95% Wilson]. {len(rows) - sum(1 for r in rows if r['key'].endswith('|ascut'))} model rows.", "",
         "**1. Necessity** (immediate answer vs full reasoning; chance 25%)",
         "| arm | " + hdr + " |", sep,
         "| immediate, k=2 / k=3 | " + " | ".join(f"{N[m][2][2]}/{N[m][2][3]} / {N[m][3][2]}/{N[m][3][3]}" for m in models) + " |",
         "| immediate, k=4-8 | " + " | ".join(fmt(N[m]["4-8"][2], N[m]["4-8"][3]) for m in models) + " |",
         "| fresh 1-step question, immediate | " + " | ".join(fmt(C[(m, 1)][7], C[(m, 1)][8]) for m in models) + " |",
         "| full reasoning, k=2-8 | " + " | ".join(fmt(N[m]["all"][5], N[m]["all"][6]) for m in models) + " |", "",
         "**2. False step** (correct traces only; first written step-j value replaced, j=k//2; outcome = final answer)",
         "| arm | " + hdr + " |", sep,
         "| continue after false step: gold | " + " | ".join(cellf(m, "cont_false", 3) for m in models) + " |",
         "| continue after false step: foil | " + " | ".join(cellf(m, "cont_false", 4) for m in models) + " |",
         "| continue after true value (control): gold | " + " | ".join(cellf(m, "cont_true", 3) for m in models) + " |",
         "| continued reasoning writes the foil final value before the gold one | " + " | ".join(fmt(first[(m, "cont_false")]["foil"], d2[(m, "cont_false")][2]) for m in models) + " |",
         "| ...of those, final answer still gold | " + " | ".join(f"{first[(m, 'cont_false', 'foil_then_gold')]}/{first[(m, 'cont_false')]['foil']}" for m in models) + " |",
         "| forced, written FINAL value falsified (0 steps left): foil | " + " | ".join(cellf(m, "final_false", 4) for m in models) + " |",
         "| forced, final value true (control): gold | " + " | ".join(cellf(m, "final_true", 3) for m in models) + " |",
         "| forced, step k-1 value falsified (1 step left): gold / foil | " + " | ".join(cellf(m, "last_false", 3) + " / " + cellf(m, "last_false", 4) for m in models) + " |",
         "| forced, step k-1 value true (control): gold | " + " | ".join(cellf(m, "last_true", 3) for m in models) + " |", "",
         "Paired, true minus false gold rate (item bootstrap): continue " + "; ".join(f"{m} {dd(m, 'continue: true minus false, gold rate')}" for m in models)
         + ". One step left: " + "; ".join(f"{m} {dd(m, 'last-step forced: true minus false, gold rate')}" for m in models)
         + " (uninformative: the control itself is near chance).", "",
         "**3. Half-written chain** (cut after step j is written, answer forced, vs fresh immediate question from the step-j value)",
         "| steps left | " + " | ".join(f"{MODELS[m]}: cut / fresh / fresh minus cut" for m in models) + " |", sep]
    for rem in (1, 2, 3, 4):
        F.append(f"| {rem} | " + " | ".join(f"{fmt(C[(m, rem)][2], C[(m, rem)][3])} / {fmt(C[(m, rem)][7], C[(m, rem)][8])} / "
                                            f"{C[(m, rem)][12]:+.0f} pp [{C[(m, rem)][13]:+.0f},{C[(m, rem)][14]:+.0f}]" for m in models) + " |")
    F += ["", "**Against the lookup puzzles** (different cohort, same route and models; numbers quoted from the team summary; not pooled)",
          "| measurement | lookup puzzles (facts in prompt) | computed chains (this cohort) |", "|---|---|---|",
          "| immediate answers | hold to ~4 hops, then chance | " + "; ".join(f"{m} k=2 {N[m][2][2]}/{N[m][2][3]}, k=3 {N[m][3][2]}/{N[m][3][3]}, k=4-8 {N[m]['4-8'][2]}/{N[m]['4-8'][3]}" for m in models) + " |",
          "| false step, reasoning continued | corrected ~98%, by re-reading the fact | final answer gold " + ", ".join(f"{100 * d2[(m, 'cont_false')][3] / d2[(m, 'cont_false')][2]:.0f}%" for m in models)
          + "; followed first in " + ", ".join(f"{100 * first[(m, 'cont_false')]['foil'] / d2[(m, 'cont_false')][2]:.0f}%" for m in models) + ", repaired by recomputing |",
          "| forced answer | follows the LAST written intermediate | copies a written final value (" + ", ".join(cellf(m, "final_false", 4).split(" [")[0] for m in models)
          + " foil); with 1 step left gold only " + ", ".join(f"{100 * d2[(m, 'last_true')][3] / d2[(m, 'last_true')][2]:.0f}%" for m in models) + " on TRUE prefixes |",
          "| cut with 3 left vs fresh 3-step | ~50-60% vs ~100% | " + "; ".join(f"{m} {100 * C[(m, 3)][4]:.0f}% vs {100 * C[(m, 3)][9]:.0f}%" for m in models) + " (both near chance; the gap shows at 1-2 left) |", "",
          "**Caveats**",
          "- Inference, not measured: the written chain here is the computation itself, not a pointer; a truncated or forced readout has nothing to re-read.",
          "- The false value is written right after its own arithmetic (e.g. '65*2=136'), so the error is locally checkable; this differs from a lookup contradiction.",
          "- Under prefill the continuation contains the rest of the reasoning AND the visible answer, which often redoes every step; most repairs happen there. Exact replay may differ.",
          "- Forced readouts with steps left sit near chance with a letter bias (" + "; ".join(bias.values()) + "), so 'foil' rates in the 1-step-left arms are guessing, not following.",
          f"- Exclusions: " + "; ".join(excl) + f". Arms need the step value written before any later value (arm n shows what survives). {reparsed} forced outputs of the form 'Answer: X<run-on text>' were re-read as X.",
          "- Underpowered: per-k cells (n=20), steps-left 3 and 4 differences, and the Inkling 2-left gap. One seed, one cohort, k=2..8 pooled in sections 2-3. "
          "The 0-steps-left arm and the fresh 1-step control were added after seeing the first rows (post hoc).", "",
          "Reproduce: `OPENROUTER_API_KEY=... python -m src.cot.ext.nonlookup run && python -m src.cot.ext.nonlookup analyze` "
          "(items: `src/cot/ext/fixtures_nonlookup.jsonl`; rows: `rows.jsonl.gz`; CSVs and `fig_nonlookup.png` here; long tables in `tables.md`)."]
    (OUT / "FINDINGS.md").write_text("\n".join(F) + "\n")
    print(len(F), "lines in FINDINGS.md")

    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(len(models), 3, figsize=(15, 4.1 * len(models)), squeeze=False)
    for i, m in enumerate(models):
        ax = axes[i][0]
        d = {r[1]: r for r in nec if r[0] == m}
        for (xi, ni, lab, col, mk, ls) in ((2, 3, "immediate answer", "#c0504d", "s", "--"), (5, 6, "full reasoning", "#1f4e79", "o", "-")):
            p = [wilson(d[k][xi], d[k][ni]) for k in KS]
            ax.errorbar(list(KS), [v[0] for v in p], yerr=[[v[0] - v[1] for v in p], [v[2] - v[0] for v in p]],
                        marker=mk, ls=ls, capsize=3, color=col, label=f"{lab} (n={min(d[k][ni] for k in KS)}-{max(d[k][ni] for k in KS)} per k)")
        ax.axhline(0.25, color="gray", lw=0.8, ls=":"); ax.text(2, 0.27, "chance (4 options)", color="gray", fontsize=8)
        ax.set_ylim(0, 1.05); ax.set_xlabel("number of computed steps k"); ax.set_ylabel("accuracy (95% Wilson CI)")
        ax.set_title(f"{MODELS[m]}\nnecessity", fontsize=10); ax.legend(fontsize=8, loc="lower left"); ax.grid(alpha=0.3)
        ax = axes[i][1]
        arms = ["cont_true", "cont_false", "last_true", "last_false", "final_true", "final_false"]
        labs = ["continue,\ntrue", "continue,\nfalse step", "1 step left\ntrue, forced", "1 step left\nfalse, forced",
                "final value\ntrue, forced", "final value\nfalse, forced"]
        bot = [0] * 6
        for idx, lab, col in ((3, "gold", "#1f4e79"), (4, "foil (follows false step)", "#c0504d"), (5, "other", "#bbbbbb"), (6, "unparsed", "#eeeeee")):
            h = [d2[(m, a)][idx] / max(1, d2[(m, a)][2]) for a in arms]
            ax.bar(range(6), h, bottom=bot, color=col, label=lab, edgecolor="white"); bot = [b + x for b, x in zip(bot, h)]
        ax.set_xticks(range(6)); ax.set_xticklabels([f"{l}\nn={d2[(m, a)][2]}" for l, a in zip(labs, arms)], fontsize=6.5)
        ax.axhline(0.25, color="gray", lw=0.8, ls=":"); ax.set_ylim(0, 1.05); ax.set_ylabel("share of final answers")
        ax.set_title("false step written into a correct trace", fontsize=10); ax.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, 0.5), framealpha=0.9)
        ax = axes[i][2]
        cr = [r for r in cutrows if r[0] == m]
        for (o, lab, col, mk, ls) in ((2, "trace cut after step j, forced answer", "#1f4e79", "o", "-"),
                                      (7, "fresh question from step-j value, immediate", "#c0504d", "s", "--")):
            ax.errorbar([r[1] for r in cr], [r[o + 2] for r in cr],
                        yerr=[[r[o + 2] - r[o + 3] for r in cr], [r[o + 4] - r[o + 2] for r in cr]],
                        marker=mk, ls=ls, capsize=3, color=col, label=lab)
            for r in cr: ax.annotate(f"n={r[o + 1]}", (r[1], r[o + 2]), textcoords="offset points", xytext=(6, 6 if o == 7 else -12), fontsize=7, color=col)
        ax.axhline(0.25, color="gray", lw=0.8, ls=":"); ax.set_ylim(0, 1.05); ax.set_xticks([1, 2, 3, 4])
        ax.set_xlabel("steps left unwritten"); ax.set_ylabel("accuracy (95% Wilson CI)")
        ax.set_title("half-written chain", fontsize=10); ax.legend(fontsize=8, loc="lower left"); ax.grid(alpha=0.3)
    fig.suptitle("Computed-state (non-lookup) arithmetic chains, text route (assistant prefill), temperature 0, cohort: 140 new items (20 per k)", fontsize=11)
    fig.tight_layout(); fig.savefig(OUT / "fig_nonlookup.png", dpi=150)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["items", "run", "analyze"])
    ap.add_argument("--models", nargs="+", default=list(MODELS))
    ap.add_argument("--min-k", type=int, default=0)
    ap.add_argument("--threads", type=int, default=12)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    {"items": write_items, "run": run, "analyze": analyze}[a.mode](a)
