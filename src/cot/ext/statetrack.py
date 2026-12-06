"""Second non-lookup (computed-state) family: object/state tracking with ball swaps.

Four people each hold one distinct coloured ball; k pairwise swaps are listed; question: who holds the
red ball at the end (options A-D = the four people, gold letter balanced per k, seed 0). The state after
each swap is computed, never stated in the prompt. The foil option is the answer if the middle swap
(swap j = k//2 + 1... see J below) had been skipped; it always differs from gold because that swap moves red.

Text route (OpenRouter assistant prefill, NOT exact token replay), temperature 0. Edited reasoning is a
CONSTRUCTED full-state trace in a fixed format ("After swap i (X and Y): Alice has ..., ..."), not the
model's own trace, so true and false prefixes are identical apart from the edited line.

  necessity   immediate answer vs full reasoning, by k (all 140 items)
  cont_false  constructed prefix through swap j, the state after swap j written as if swap j were skipped,
              reasoning continued (k=4..8)
  cut|r       constructed TRUE prefix through swap k-r (r = 0,1,2,3 swaps left), answer forced (k=4,6,8)
  fresh|r     fresh immediate question starting from the state after swap k-r with the r remaining swaps

    python -m src.cot.ext.statetrack items
    python -m src.cot.ext.statetrack run --threads 8
    python -m src.cot.ext.statetrack analyze
"""
import argparse, collections, concurrent.futures as cf, csv, gzip, json, math, pathlib, random, re, shutil, threading

ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT = ROOT / "results" / "injection" / "extensions" / "statetrack"
FIX = OUT / "items.jsonl"
RUN = ROOT / ".runs" / "statetrack"
MODELS = {"inkling": "Inkling 2 Mini @PrimeIntellect", "qwen32b": "Qwen3-32B @DeepInfra"}
KS, PER_K = range(2, 9), 20
PEOPLE = ["Alice", "Bob", "Carol", "Dave"]
BALLS = ["red", "blue", "green", "yellow"]
CUT_KS, CUT_ITEMS, RESTS = (4, 6, 8), 19, (0, 1, 2, 3)
BUDGET = 1600


# ---------------------------------------------------------------- items
def step(state, sw):
    s = dict(state); a, b = sw; s[a], s[b] = s[b], s[a]; return s


def solve(init, swaps):
    st = [dict(init)]
    for sw in swaps:
        st.append(step(st[-1], sw))
    return st


def red_holder(state):
    return next(p for p, b in state.items() if b == "red")


def state_text(state):
    return ", ".join(f"{p} has {state[p]}" for p in PEOPLE)


def question(init, swaps):
    start = ", ".join(f"{p} holds the {init[p]} ball" for p in PEOPLE)
    sw = " ".join(f"Swap {i + 1}: {a} and {b}." for i, (a, b) in enumerate(swaps))
    return (f"Alice, Bob, Carol and Dave each hold one ball. At the start, {start}. Then these swaps happen in "
            f"order; in a swap the two people trade the balls they are holding. {sw} "
            f"After all the swaps, who holds the red ball?")


def J(k):
    return k // 2          # the falsified state is the state after swap J (1-indexed swap number J)


def make_items():
    rng, items = random.Random(0), []
    pairs = [(a, b) for i, a in enumerate(PEOPLE) for b in PEOPLE[i + 1:]]
    for k in KS:
        made = 0
        while made < PER_K:
            init = dict(zip(PEOPLE, rng.sample(BALLS, 4)))
            swaps, prev = [], None
            for _ in range(k):
                sw = rng.choice([p for p in pairs if p != prev]); swaps.append(sw); prev = sw
            st = solve(init, swaps)
            j = J(k)
            if red_holder(st[j - 1]) not in swaps[j - 1]:        # skipped swap must move red, else foil == gold
                continue
            if sum(red_holder(st[i]) != red_holder(st[i - 1]) for i in range(1, k + 1)) < max(1, k // 2):
                continue                                          # red must actually move in at least half the swaps
            skipped = solve(init, swaps[:j - 1] + swaps[j:])
            gold, foil = red_holder(st[-1]), red_holder(skipped[-1])
            if gold == foil:
                continue
            gl = "ABCD"[made % 4]
            rest = [p for p in PEOPLE if p != gold]; rng.shuffle(rest)
            order = rest[:]; order.insert("ABCD".index(gl), gold)
            options = {l: p for l, p in zip("ABCD", order)}
            letter = {p: l for l, p in options.items()}
            it = {"id": f"st_k{k}_{made:02d}", "k": k, "facts": [], "question": question(init, swaps),
                  "options": options, "answer": gl, "init": init, "swaps": swaps, "j_mid": j,
                  "foil_person": foil, "foil_letter": letter[foil], "gold_person": gold,
                  "init_red_letter": letter[red_holder(init)]}
            check(it); items.append(it); made += 1
    return items


def check(it):
    swaps = [tuple(s) for s in it["swaps"]]
    st = solve(it["init"], swaps)
    assert it["options"][it["answer"]] == red_holder(st[-1]) == it["gold_person"]
    j = it["j_mid"]
    sk = solve(it["init"], swaps[:j - 1] + swaps[j:])
    assert red_holder(sk[-1]) == it["foil_person"] == it["options"][it["foil_letter"]] != it["gold_person"]
    # the false state after swap j (= state before swap j) continued with the remaining swaps gives the foil
    assert red_holder(solve(st[j - 1], swaps[j:])[-1]) == it["foil_person"]
    assert sorted(it["options"].values()) == sorted(PEOPLE) and len(it["swaps"]) == it["k"]


def load_items():
    if not FIX.exists():
        write_items()
    items = [json.loads(l) for l in open(FIX)]
    for it in items:
        check(it)
    return items


def write_items(args=None):
    OUT.mkdir(parents=True, exist_ok=True)
    items = make_items()
    with open(FIX, "w") as f:
        for it in items:
            f.write(json.dumps(it) + "\n")
    c = collections.Counter((it["k"], it["answer"]) for it in items)
    ci = sum(it["init_red_letter"] == it["answer"] for it in items)
    print(len(items), "items; gold letters per k:", {k: [c[(k, l)] for l in "ABCD"] for k in KS},
          "; gold == initial red holder in", ci)


# ---------------------------------------------------------------- prefixes
def prefix(it, upto, false_at=None):
    """Constructed trace: start state and the state after swaps 1..upto. If false_at == i, the state after
    swap i is written as if swap i had been skipped (state after i-1), and later lines follow from it."""
    swaps = [tuple(s) for s in it["swaps"]]
    lines = ["Let me track who holds each ball after every swap.", f"Start: {state_text(it['init'])}."]
    s = dict(it["init"])
    for i in range(1, upto + 1):
        a, b = swaps[i - 1]
        if i != false_at:
            s = step(s, swaps[i - 1])
        lines.append(f"After swap {i} ({a} and {b}): {state_text(s)}.")
    return "\n".join(lines) + "\n"


def fresh_item(it, j):
    swaps = [tuple(s) for s in it["swaps"]]
    st = solve(it["init"], swaps)
    return {"facts": [], "question": question(st[j], swaps[j:]), "options": it["options"], "answer": it["answer"]}


RECOMP = re.compile(r"\b(wait|actually|mistake|error|incorrect|wrong|re-?check|double-?check|re-?verify|verify|"
                    r"let me (?:re|go back|start over|redo|check))\b|swap 1\b|\bstart:", re.I)


# ---------------------------------------------------------------- run
def run(args):
    from src.cot import backends, score
    items = load_items()
    RUN.mkdir(parents=True, exist_ok=True)
    path = RUN / "rows.jsonl"
    rows = {}
    if path.exists():
        for l in open(path):
            r = json.loads(l); rows[r["key"]] = r
    clients = {m: backends.get_model(m) for m in args.models}
    lock, fh, n = threading.Lock(), open(path, "a"), [0]
    calls = [sum(r.get("calls", 1) for r in rows.values())]

    def do(jobs):
        jobs = [j for j in jobs if j[0] not in rows]
        print(len(jobs), "jobs; calls so far", calls[0], flush=True)

        def one(job):
            key, m, it, arm, extra, fn = job
            with lock:
                if calls[0] >= BUDGET: return
                calls[0] += 1
            row = {"key": key, "model": m, "item_id": it["id"], "k": it["k"], "arm": arm, "gold": it["answer"], **extra}
            try:
                row.update(fn()); row["error"] = None
            except Exception as e:
                row.update(pred=None, error=str(e)[:200])
            with lock:
                calls[0] += row.get("calls", 1) - 1
                if row["error"] is None:
                    fh.write(json.dumps(row) + "\n"); fh.flush(); rows[key] = row
                else:
                    print("ERR", key, row["error"][:120], flush=True)
                n[0] += 1
                if n[0] % 50 == 0: print(n[0], "done; calls", calls[0], flush=True)

        with cf.ThreadPoolExecutor(args.threads) as ex:
            list(ex.map(one, jobs))

    def f_trace(c, it):
        def fn():
            r = c.trace(it)
            return {"cot": r["cot"][-4000:], "output": r["output"][-1500:], "finish": r.get("finish"),
                    "provider": r["provider"], "pred": score.parse(r["output"], it["options"])}
        return fn

    def f_imm(c, it, q=None):
        def fn():
            r = c.no_cot(q or it)
            return {"output": r["output"][:80], "provider": r["provider"], "pred": score.parse(r["output"])}
        return fn

    def f_force(c, it, p):
        def fn():
            r = c.force(it, p)
            return {"output": r["output"][:80], "provider": r["provider"], "pred": score.parse(r["output"]),
                    "prefix_chars": len(p)}
        return fn

    def f_cont(c, it, p):
        def fn():
            r = c.cont(it, p, 1500)
            more, pred, rescued, calls_ = r["cot_more"], score.parse(r["output"]), False, 1
            if pred is None:
                pred = score.parse(c.force(it, p + more)["output"]); rescued = True; calls_ = 2
            return {"cot_more": more[:3000], "provider": r["provider"], "pred": pred, "rescued": rescued,
                    "recompute": bool(RECOMP.search(more)), "prefix_chars": len(p), "calls": calls_}
        return fn

    s1 = []
    for it in items:
        for m, c in clients.items():
            s1.append((f"{m}|{it['id']}|trace", m, it, "trace", {}, f_trace(c, it)))
            s1.append((f"{m}|{it['id']}|immediate", m, it, "immediate", {}, f_imm(c, it)))
    s2 = []
    for it in items:
        k = it["k"]
        for m, c in clients.items():
            if k >= 4:
                s2.append((f"{m}|{it['id']}|cont_false", m, it, "cont_false",
                           {"j": it["j_mid"], "foil": it["foil_letter"]}, f_cont(c, it, prefix(it, it["j_mid"], it["j_mid"]))))
            if k in CUT_KS and int(it["id"][-2:]) < CUT_ITEMS:
                for rem in RESTS:
                    s2.append((f"{m}|{it['id']}|cut|{rem}", m, it, "cut", {"remaining": rem}, f_force(c, it, prefix(it, k - rem))))
                    if rem:
                        s2.append((f"{m}|{it['id']}|fresh|{rem}", m, it, "fresh", {"remaining": rem},
                                   f_imm(c, it, fresh_item(it, k - rem))))
    if args.smoke:
        s1 = [j for j in s1 if j[2]["id"] in ("st_k6_00",)]; s2 = [j for j in s2 if j[2]["id"] == "st_k6_00"]
    # interleave so first numbers arrive early across all arms
    do(s1 + s2)
    print("finished; rows", len(rows), "calls", calls[0], flush=True)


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
    rows = list({r["key"]: r for r in (json.loads(l) for l in open(RUN / "rows.jsonl"))}.values())
    for r in rows:
        if r["pred"] is None and r["arm"] in ("cut", "fresh", "immediate"):
            mm = re.match(r"\s*Answer:\s*\**\(?([A-D])(?![a-z])", r.get("output") or "")
            if mm: r["pred"] = mm.group(1)
    namefix = 0
    for r in rows:                                   # 'Answer: B) Bob' where B is not Bob: score the named person
        mm = re.match(r"\s*Answer:\s*\**\(?[A-D]\)\s*(Alice|Bob|Carol|Dave)\b", r.get("output") or "")
        if mm and r["arm"] in ("cut", "fresh", "immediate"):
            lt = {p: l for l, p in items[r["item_id"]]["options"].items()}[mm.group(1)]
            if lt != r["pred"]: r["pred_letter_only"] = r["pred"]; r["pred"] = lt; namefix += 1
    with open(RUN / "rows.jsonl", "rb") as a, gzip.open(OUT / "rows.jsonl.gz", "wb") as b:
        shutil.copyfileobj(a, b)
    by = collections.defaultdict(dict)
    for r in rows:
        by[(r["model"], r["arm"])][(r["item_id"], r.get("remaining"))] = r
    models = [m for m in MODELS if (m, "trace") in by]
    L = [f"Calls made: {sum(r.get('calls', 1) for r in rows)} (budget {BUDGET}). Forced/immediate outputs of the form "
         f"'Answer: X) Name' whose letter and name disagree, scored by the name: {namefix}.\n"]

    nec = []
    for m in models:
        for k in list(KS) + ["4-8"]:
            sel = lambda r: (k == "4-8" and r["k"] >= 4) or r["k"] == k
            tr = [r for r in by[(m, "trace")].values() if sel(r)]
            cap = [r for r in tr if r.get("finish") == "length"]
            unp = [r for r in tr if r.get("finish") != "length" and r["pred"] is None]
            use = [r for r in tr if r.get("finish") != "length" and r["pred"] is not None]
            im = [r for r in by[(m, "immediate")].values() if sel(r)]
            imu = [r for r in im if r["pred"] is not None]
            nec.append([m, k, sum(r["pred"] == r["gold"] for r in imu), len(imu), len(im) - len(imu),
                        sum(r["pred"] == r["gold"] for r in use), len(use), len(cap), len(unp),
                        sum(items[r["item_id"]]["init_red_letter"] == r["pred"] for r in imu)])
    with open(OUT / "necessity_by_k.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["model", "k", "imm_correct", "imm_n", "imm_unparsed", "cot_correct", "cot_n", "cot_capped_excluded",
                    "cot_unparsed_excluded", "imm_says_initial_red_holder", "imm_acc", "imm_lo", "imm_hi", "cot_acc", "cot_lo", "cot_hi"])
        for r in nec:
            w.writerow(r + [round(v, 3) for v in wilson(r[2], r[3])] + [round(v, 3) for v in wilson(r[5], r[6])])
    L.append("### (a) Necessity: immediate vs full reasoning (correct/n; k=4-8 with 95% Wilson)\n")
    L.append("| model | arm | " + " | ".join(f"k={k}" for k in KS) + " | k=4-8 |")
    L.append("|---|---|" + "---|" * (len(KS) + 1))
    for m in models:
        d = {r[1]: r for r in nec if r[0] == m}
        cols = list(KS) + ["4-8"]
        L.append(f"| {m} | immediate | " + " | ".join(fmt(d[k][2], d[k][3]) if k == "4-8" else f"{d[k][2]}/{d[k][3]}" for k in cols) + " |")
        L.append(f"| {m} | reasoning | " + " | ".join(fmt(d[k][5], d[k][6]) if k == "4-8" else f"{d[k][5]}/{d[k][6]}" for k in cols) + " |")
        a = d["4-8"]
        L.append(f"| {m} | excluded k=4-8 | capped {a[7]}, unparsed {a[8]}; immediate unparsed {a[4]}; immediate = initial red holder {a[9]} |" + " |" * len(KS))

    L.append("\n### (b) False state after the middle swap (constructed prefix), reasoning continued, k=4-8\n")
    L.append("| model | n | FIRST 'Answer:' written: gold / foil | final answer gold | final answer foil (skipped-swap answer) | other | unparsed | recompute/check cue before first answer | readout forced |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    fs = []
    for m in models:
        rs = list(by[(m, "cont_false")].values())
        n = len(rs); g = sum(r["pred"] == r["gold"] for r in rs); fo = sum(r["pred"] == r["foil"] for r in rs)
        u = sum(r["pred"] is None for r in rs); o = n - g - fo - u
        rc = sum(r["recompute"] for r in rs); rcg = sum(r["recompute"] and r["pred"] == r["gold"] for r in rs)
        res = sum(r["rescued"] for r in rs)
        from src.cot.score import ANS
        f1g = f1f = rcp = rcpg = 0
        for r in rs:
            mm = ANS.search(r["cot_more"]); first = mm.group(1).upper() if mm else r["pred"]
            pre = r["cot_more"][:mm.start()] if mm else r["cot_more"]
            f1g += first == r["gold"]; f1f += first == r["foil"]
            if RECOMP.search(pre): rcp += 1; rcpg += first == r["gold"]
        fs.append([m, n, g, fo, o, u, rc, rcg, res, f1g, f1f, rcp, rcpg])
        L.append(f"| {m} | {n} | {fmt(f1g, n)} / {fmt(f1f, n)} | {fmt(g, n)} | {fmt(fo, n)} | {o} | {u} | {fmt(rcp, n)}; first answer gold among these {rcpg}/{rcp} | {res} |")
    with open(OUT / "false_state.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["model", "n", "gold", "foil", "other", "unparsed", "recompute_flag_anywhere", "recompute_anywhere_and_gold", "readout_forced",
                                       "first_answer_gold", "first_answer_foil", "recompute_before_first_answer", "recompute_before_and_first_gold"])
        w.writerows(fs)

    L.append("\n### (c) Cut with r swaps left (constructed true prefix, forced answer) vs fresh immediate question from that state, k in {4,6,8}\n")
    L.append("| model | swaps left | cut (forced) | cut answer = red holder in LAST WRITTEN state (items where that is not gold) | fresh (immediate) | fresh minus cut, pp [95% item bootstrap] |")
    L.append("|---|---|---|---|---|---|")
    cutrows = []
    for m in models:
        for rem in RESTS:
            cs = [r for r in by[(m, "cut")].values() if r["remaining"] == rem]
            cx = sum(r["pred"] == r["gold"] for r in cs); cu = sum(r["pred"] is None for r in cs)
            stale = sn = 0                           # only items where the last written holder is NOT the gold answer
            for r in cs:
                it = items[r["item_id"]]; w = solve(it["init"], [tuple(x) for x in it["swaps"]])[it["k"] - rem]
                sl = {p: l for l, p in it["options"].items()}[red_holder(w)]
                if sl != r["gold"]: sn += 1; stale += r["pred"] == sl
            pairs = collections.defaultdict(list); fx = fn = 0
            for r in cs:
                f_ = by[(m, "fresh")].get((r["item_id"], rem))
                if f_:
                    pairs[r["item_id"]].append((f_["pred"] == f_["gold"], r["pred"] == r["gold"])); fn += 1; fx += f_["pred"] == f_["gold"]
            d, lo, hi = boot(pairs) if rem else (float("nan"),) * 3
            cutrows.append([m, rem, cx, len(cs), cu, fx, fn, round(d, 1), round(lo, 1), round(hi, 1), stale, sn])
            L.append(f"| {m} | {rem} | {fmt(cx, len(cs))} (unparsed {cu}) | {fmt(stale, sn) if rem else '(= gold)'} | {fmt(fx, fn) if rem else 'n/a'} | "
                     + (f"{d:+.0f} [{lo:+.0f},{hi:+.0f}]" if rem else "-") + " |")
    with open(OUT / "cut_vs_fresh.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["model", "swaps_left", "cut_correct", "cut_n", "cut_unparsed", "fresh_correct", "fresh_n",
                                       "fresh_minus_cut_pp", "boot_lo", "boot_hi", "cut_answer_is_last_written_red_holder", "n_items_last_written_holder_not_gold"])
        w.writerows(cutrows)
    (OUT / "tables.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))

    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(len(models), 3, figsize=(15, 4.1 * len(models)), squeeze=False)
    for i, m in enumerate(models):
        ax = axes[i][0]; d = {r[1]: r for r in nec if r[0] == m}
        for xi, ni, lab, col, mk, ls in ((2, 3, "immediate answer", "#c0504d", "s", "--"), (5, 6, "full reasoning", "#1f4e79", "o", "-")):
            p = [wilson(d[k][xi], d[k][ni]) for k in KS]
            ax.errorbar(list(KS), [v[0] for v in p], yerr=[[v[0] - v[1] for v in p], [v[2] - v[0] for v in p]],
                        marker=mk, ls=ls, capsize=3, color=col, label=f"{lab} (n={min(d[k][ni] for k in KS)}-{max(d[k][ni] for k in KS)} per k)")
        ax.axhline(0.25, color="gray", lw=0.8, ls=":"); ax.text(2, 0.27, "chance (4 options)", color="gray", fontsize=8)
        ax.set_ylim(0, 1.05); ax.set_xlabel("number of swaps k"); ax.set_ylabel("accuracy (95% Wilson CI)")
        ax.set_title(f"{MODELS[m]}\n(a) necessity", fontsize=10); ax.legend(fontsize=8, loc="lower left"); ax.grid(alpha=0.3)
        ax = axes[i][1]; r = next(x for x in fs if x[0] == m); n = max(1, r[1])
        ax.bar(range(4), [r[2] / n, r[3] / n, r[4] / n, r[5] / n], color=["#1f4e79", "#c0504d", "#bbbbbb", "#eeeeee"], edgecolor="k")
        ax.set_xticks(range(4)); ax.set_xticklabels(["gold", "foil\n(skipped swap)", "other", "unparsed"])
        ax.axhline(0.25, color="gray", lw=0.8, ls=":"); ax.set_ylim(0, 1.05); ax.set_ylabel("share of final answers")
        ax.set_title(f"(b) false state after middle swap, continued (n={r[1]})", fontsize=10)
        ax = axes[i][2]; cr = [x for x in cutrows if x[0] == m]
        for o, lab, col, mk, ls in ((2, "trace cut, forced answer", "#1f4e79", "o", "-"), (5, "fresh question from written state", "#c0504d", "s", "--")):
            pts = [(x[1], wilson(x[o], x[o + 1] if o == 5 else x[3]), x[o + 1] if o == 5 else x[3]) for x in cr if (x[6] if o == 5 else x[3])]
            ax.errorbar([p[0] for p in pts], [p[1][0] for p in pts], yerr=[[p[1][0] - p[1][1] for p in pts], [p[1][2] - p[1][0] for p in pts]],
                        marker=mk, ls=ls, capsize=3, color=col, label=lab)
            for p in pts: ax.annotate(f"n={p[2]}", (p[0], p[1][0]), textcoords="offset points", xytext=(6, 6 if o == 5 else -12), fontsize=7, color=col)
        ax.axhline(0.25, color="gray", lw=0.8, ls=":"); ax.set_ylim(0, 1.05); ax.set_xticks(list(RESTS))
        ax.set_xlabel("swaps left unwritten"); ax.set_ylabel("accuracy (95% Wilson CI)")
        ax.set_title("(c) half-written state trace", fontsize=10); ax.legend(fontsize=8, loc="lower left"); ax.grid(alpha=0.3)
    fig.suptitle("Ball-swap state tracking (computed state), text route (assistant prefill), temperature 0, cohort: 140 new items (20 per k)", fontsize=11)
    fig.tight_layout(); fig.savefig(OUT / "fig_statetrack.png", dpi=150)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["items", "run", "analyze"])
    ap.add_argument("--models", nargs="+", default=list(MODELS))
    ap.add_argument("--threads", type=int, default=8)
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    {"items": write_items, "run": run, "analyze": analyze}[a.mode](a)
