"""Do answers on computed chains read the digits of the last value? Symbol / number-format ablations.
Prefix = the model's own correct arithmetic trace cut right after the first written FINAL value; text edit; forced answer.
    OPENROUTER_API_KEY=placeholder python -m src.cot.ext.arithsym run|analyze
"""
import sys, json, gzip, csv, re, threading, concurrent.futures as cf, pathlib, collections
from src.cot.ext.nonlookup import load_items, prefix_at, wilson, fmt, boot, MODELS
ROOT = pathlib.Path(__file__).resolve().parents[3]
RUN = ROOT / ".runs/arithsym/rows.jsonl"
OUT = ROOT / "results/injection/extensions/arithsym"
NPER = 70
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()

def words(n):
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10] + ("-" + ONES[n % 10] if n % 10 else "")
    return ONES[n // 100] + " hundred" + (" " + words(n % 100) if n % 100 else "")
def allw(s): return re.sub(r"\d+", lambda m: words(int(m.group())), s)
OPSEP = r"(?<=[\s\d])-(?=[\s\d])"
def a2(s):
    s = re.sub(r"[^\w\s.\-]", "", s); s = re.sub(r"(?<!\d)\.|\.(?!\d)", "", s); return re.sub(r"-(?!\d)|(?<=\w)-(?=\d)", "", s)
def a3(s): return re.sub(r"[+*/=×÷]", "", re.sub(OPSEP, "", s))
def a4(s):
    s = s.replace("=>", " equals ")
    for k, v in {"+": " plus ", "*": " times ", "×": " times ", "÷": " divided by ", "/": " divided by ", "=": " equals "}.items(): s = s.replace(k, v)
    return re.sub(OPSEP, " minus ", s)
def a6(s):
    m = re.search(r"\d+(?!.*\d)", s, re.S); return s[:m.start()] + words(int(m.group())) + s[m.end():]
ARMS = {"1_unedited": lambda s: s, "2_punct_removed": a2, "3_operators_removed": a3, "4_operators_as_words": a4,
        "5_all_numbers_words": allw, "6_final_value_word": a6, "7_digits_removed": lambda s: re.sub(r"\d", "", s), "8_empty": lambda s: ""}

def run():
    from src.cot import backends, score
    items = {it["id"]: it for it in load_items()}
    tr = {}
    for l in open(ROOT / ".runs/nonlookup/rows.jsonl"):
        r = json.loads(l)
        if r["arm"] == "trace": tr[(r["model"], r["item_id"])] = r
    done = {}
    if RUN.exists():
        for l in open(RUN): r = json.loads(l); done[r["key"]] = r
    fh, lock, jobs = open(RUN, "a"), threading.Lock(), []
    for m in MODELS:
        c = backends.get_model(m); cand = []
        for iid, it in sorted(items.items(), key=lambda kv: (int(kv[0][-2:]), kv[1]["k"])):
            t = tr.get((m, iid))
            if not t or t["pred"] != it["answer"] or t.get("finish") == "length" or it["k"] < 3: continue
            p = prefix_at(t["cot"] or t["output"], it, it["k"])
            if p: cand.append((it, p))
        for it, p in cand[:NPER]:
            for arm, f in ARMS.items():
                jobs.append((f"{m}|{it['id']}|{arm}", m, c, it, arm, f(p)))
    jobs = [j for j in jobs if j[0] not in done]; print(len(jobs), "calls", flush=True)
    def one(j):
        key, m, c, it, arm, p = j
        try:
            r = c.force(it, p); mm = re.match(r"Answer:\s*\(?([A-D])", r["output"]); pred = mm.group(1) if mm else None; row = dict(key=key, model=m, item_id=it["id"], k=it["k"], arm=arm, gold=it["answer"], pred=pred, output=r["output"][:60], prefix=p[-200:])
            with lock: fh.write(json.dumps(row) + "\n"); fh.flush()
        except Exception as e: print("ERR", key, str(e)[:100], flush=True)
    with cf.ThreadPoolExecutor(16) as ex: list(ex.map(one, jobs))
    print("finished", flush=True)

def analyze():
    rows = {}
    for l in open(RUN): r = json.loads(l); rows[r["key"]] = r
    for r in rows.values():
        mm = re.match(r'Answer:\s*\(?([A-D])', r['output']); r['pred'] = mm.group(1) if mm else None
    R = list(rows.values()); out = ["| model | arm | correct | unparsed | diff vs unedited (pp) [95% item-bootstrap] |", "|---|---|---|---|---|"]
    csvr, plot = [], {}
    for m in MODELS:
        ids = sorted({r["item_id"] for r in R if r["model"] == m and r["arm"] == "1_unedited"})
        ids = [i for i in ids if all(f"{m}|{i}|{a}" in rows for a in ARMS)]
        for a in ARMS:
            rs = [rows[f"{m}|{i}|{a}"] for i in ids]; x = sum(r["pred"] == r["gold"] for r in rs); un = sum(r["pred"] is None for r in rs)
            pairs = {i: [(int(rows[f"{m}|{i}|{a}"]["pred"] == rows[f"{m}|{i}|{a}"]["gold"]), int(rows[f"{m}|{i}|1_unedited"]["pred"] == rows[f"{m}|{i}|1_unedited"]["gold"]))] for i in ids}
            d = boot(pairs) if a != "1_unedited" else (0, 0, 0)
            out.append(f"| {m} | {a} | {fmt(x, len(rs))} | {un} | {d[0]:+.0f} [{d[1]:+.0f},{d[2]:+.0f}] |")
            csvr.append([m, a, x, len(rs), un, round(d[0], 1), round(d[1], 1), round(d[2], 1)]); plot[(m, a)] = wilson(x, len(rs))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "table.md").write_text("\n".join(out)); print("\n".join(out))
    with open(OUT / "arithsym.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow("model arm correct n unparsed diff_pp lo hi".split()); w.writerows(csvr)
    with gzip.open(OUT / "rows.jsonl.gz", "wt") as f:
        for r in R: f.write(json.dumps(r) + "\n")
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 4)); w = 0.4
    for q, m in enumerate(MODELS):
        ys = [plot[(m, a)] for a in ARMS]
        ax.bar([i + q * w for i in range(8)], [y[0] for y in ys], w, yerr=[[max(0,y[0] - y[1]) for y in ys], [max(0,y[2] - y[0]) for y in ys]], label=m)
    ax.set_xticks([i + w / 2 for i in range(8)]); ax.set_xticklabels([a[:1] for a in ARMS]); ax.set_ylabel("accuracy, forced answer"); ax.legend(); ax.set_xlabel("arm number (see FINDINGS)")
    fig.savefig(OUT / "fig_arithsym.png", dpi=120, bbox_inches="tight")
if __name__ == "__main__": {"run": run, "analyze": analyze}[sys.argv[1]]()
