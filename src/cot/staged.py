"""Staged cross-task reasoning experiment: location vs dose of removed reasoning, hosted text route.

One captured trace per item x model (reused from earlier runs), cut before the first explicit final claim,
then eight forced-answer readouts of the cut: clean, empty, rand30/50/90, tail50, droplast, droplast_ctrl_outside.

    python -m src.cot.staged cohorts --stage 1     # print cohort + exclusions, no model calls
    python -m src.cot.staged run --stage 1         # model calls, resumable, rows in .runs/staged/rows.jsonl
Environment: OPENROUTER_API_KEY, COT_MAX_TOKENS=12000 (only matters if captures are re-run; none are here).
"""
import argparse, collections, concurrent.futures as cf, gzip, json, pathlib, random, re, threading, zlib
from . import backends, edits
from .score import parse

ROOT = pathlib.Path(__file__).resolve().parents[2]
RUN = ROOT / ".runs" / "staged"
SHARDS = ROOT / "results" / "injection" / "staged" / "shards"
MODELS = {"inkling": "thinkingmachines/inkling-2-mini@PrimeIntellect", "qwen": "qwen/qwen3-32b@DeepInfra"}
TRACE_RUN = {"inkling": ".runs/lb_inkling2mini", "qwen": ".runs/lb_qwen3_32b"}
READOUTS = ["clean", "empty", "rand30", "rand50", "rand90", "tail50", "droplast", "droplast_ctrl_outside"]
FAMILIES = ["lookup", "arith", "closedbook"]


def jl(p):
    return [json.loads(l) for l in open(ROOT / p)]


def sd(*parts):
    return zlib.crc32("|".join(map(str, parts)).encode())


# ------------------------------------------------------------------ cohorts
def lookup_items(stage):
    its = sorted(jl(".runs/lb_items.jsonl"), key=lambda i: (i["k"], i["meta"]["order"]))
    by = collections.defaultdict(list)
    for i in its:
        by[i["k"]].append(i)
    n = 4 if stage == 1 else 99
    return [i for k in sorted(by) for i in by[k][:n]]


def arith_items(stage):
    out = []
    for it in jl("src/cot/ext/fixtures_nonlookup.jsonl"):
        it = dict(it, source="nonlookup", aliases=[], chain=[str(v) for v in it["values"]], wrong_swaps=[])
        out.append(it)
    by = collections.defaultdict(list)
    for i in out:
        by[i["k"]].append(i)
    if stage == 1:
        return [i for k in (5, 6, 7, 8) for i in by[k][:4]]
    return [i for k in range(3, 9) for i in by[k]]


def cb_items():
    return jl(".runs/closedbook_16k/items.jsonl")


def traces(family, model):
    """item_id -> (cot, finish, error, orig_correct)"""
    out = {}
    if family == "arith":
        model = {"inkling": "inkling", "qwen": "qwen32b"}[model]
        import gzip as gz
        for l in gz.open(ROOT / "results/injection/extensions/nonlookup/rows.jsonl.gz"):
            r = json.loads(l)
            if r["arm"] == "trace" and r["model"] == model:
                out[r["item_id"]] = (r.get("cot") or "", r.get("finish"), r.get("error"), None)
        return out
    p = TRACE_RUN[model] if family == "lookup" else ".runs/closedbook_16k"
    want = MODELS[model].split("@")[0]
    for r in jl(p + "/traces.jsonl"):
        if r["mode"] == "cot" and r["model"] == want:
            out[r["item_id"]] = (r.get("cot") or "", r.get("finish"), r.get("error"), r.get("correct"))
    return out


def _unrecited(text, item):
    """Drop lines that only restate the prompt (bullets, option lists, lines containing a given fact verbatim)."""
    facts = [f.lower().rstrip(".") for f in item.get("facts", [])]
    keep = []
    for ln in text.split("\n"):
        t = ln.strip()
        if t.startswith(("-", "*", "•")) or re.match(r"^\(?[A-D][).:]", t) or re.match(r"^\d+[.)]\s*[A-D]\b", t) \
                or any(f in t.lower() for f in facts):
            continue
        keep.append(ln)
    return "\n".join(keep)


def _gold_in(text, item):
    g = item["chain"][-1]
    pat = (r"(?<![\d.])" + re.escape(g) + r"(?![\d])") if g.isdigit() else (r"\b" + re.escape(g) + r"\b")
    if re.search(pat, text, re.I):
        return True
    return bool(re.search(r"\b(?:option|answer)\s*(?:is\s*)?[:(]?\s*" + item["answer"] + r"\b", text, re.I))


def prepare(family, item, model, tr):
    """Return (cell_dict or None, exclusion_reason or None)."""
    t = tr.get(item["id"])
    if t is None or t[2] or not t[0].strip():
        return None, "missing"
    if t[1] == "length":
        return None, "cap"
    cut, meta = edits.cut_before_answer(t[0], item, after=0)
    if not meta.get("cut"):
        return None, "no_final_claim"
    if len(cut.split()) < 15:
        return None, "cut_too_short"
    if _gold_in(_unrecited(cut, item), item):
        return None, "gold_in_cut"
    return dict(family=family, model=model, item=item, clean=cut, frac_kept=meta["frac_kept"]), None


def readout_texts(cell):
    item, clean, m = cell["item"], cell["clean"], cell["model"]
    R = {"clean": clean, "empty": ""}
    for p in (30, 50, 90):
        R[f"rand{p}"] = edits.ablate(clean, "delete", p / 100, sd(item["id"], m, p))[0]
    R["tail50"] = edits.ablate(clean, "truncate", 0.5)[0]
    dl, n = edits.drop_last_step(clean, item)
    cell["n_drop"] = n
    if n > 0:
        R["droplast"] = dl
        R["droplast_ctrl_outside"] = ctrl_outside(clean, item, n, sd(item["id"], m, "ctrl"))
    return R


def ctrl_outside(text, item, n, seed):
    """Delete n random words chosen only outside the sentence that drop_last_step removes."""
    ent = item["chain"][-2]
    hits = [x.start() for x in re.finditer(r"\b" + re.escape(ent) + r"\b", text, flags=re.I)]
    pos = hits[-1]
    s = max(text.rfind(".", 0, pos), text.rfind("\n", 0, pos)) + 1
    e = edits.sentence_end(text, pos)
    toks, idx = edits._words(text)
    off, acc = [], 0
    for t in toks:
        off.append(acc); acc += len(t)
    cand = [i for i in idx if not (off[i] < e and off[i] + len(toks[i]) > s)]
    chosen = set(random.Random(seed).sample(cand, min(n, len(cand))))
    return re.sub(r"[ \t]{2,}", " ", "".join(t for i, t in enumerate(toks) if i not in chosen))


def build(stage):
    """-> cells, exclusions list [(family, model, item_id, reason)], cohort ids by family"""
    cells, excl, ids = [], [], {}
    T = {(f, m): traces(f, m) for f in FAMILIES for m in MODELS}
    for fam in FAMILIES:
        if fam == "closedbook":
            pool = cb_items()
            # fixed rule: scan in file order; stage 1 keeps the first 8 items valid for BOTH models
            chosen = []
            for it in pool:
                ok = all(prepare(fam, it, m, T[(fam, m)])[0] is not None for m in MODELS)
                if stage == 2 or ok:
                    chosen.append(it)
                if stage == 1 and len(chosen) == 8:
                    break
            items = chosen
        else:
            items = lookup_items(stage) if fam == "lookup" else arith_items(stage)
        ids[fam] = [i["id"] for i in items]
        for m in MODELS:
            for it in items:
                c, why = prepare(fam, it, m, T[(fam, m)])
                if c: cells.append(c)
                else: excl.append((fam, m, it["id"], why))
    return cells, excl, ids


# ------------------------------------------------------------------ run
USAGE = collections.Counter()
_lock = threading.Lock()


def _patch_usage():
    orig = backends._post
    def post(url, body, headers, *a, **k):
        d = orig(url, body, headers, *a, **k)
        u = d.get("usage") if isinstance(d, dict) else None
        with _lock:
            USAGE["calls"] += 1
            if u:
                USAGE["prompt_tokens"] += u.get("prompt_tokens", 0); USAGE["completion_tokens"] += u.get("completion_tokens", 0)
                USAGE["cost_usd_x1e6"] += int(round(1e6 * (u.get("cost") or 0)))
        return d
    backends._post = post


def run(args):
    _patch_usage()
    RUN.mkdir(parents=True, exist_ok=True)
    rows_p = RUN / "rows.jsonl"
    done = {}
    if rows_p.exists():
        for l in open(rows_p):
            r = json.loads(l); done[r["key"]] = r
    cells, excl, ids = build(args.stage)
    be = {m: backends.get_model(MODELS[m]) for m in MODELS}
    jobs = []
    for c in cells:
        R = readout_texts(c)
        for name in READOUTS:
            if name not in R: continue
            key = f"{c['family']}|{c['model']}|{c['item']['id']}|{name}"
            if key not in done:
                jobs.append((key, c, name, R[name]))
    print(f"stage {args.stage}: {len(cells)} cells, {len(jobs)} readouts to run, {len(done)} cached", flush=True)
    f = open(rows_p, "a"); n = [0]
    def one(j):
        key, c, name, text = j
        row = dict(key=key, family=c["family"], model=c["model"], item_id=c["item"]["id"], k=c["item"]["k"], readout=name,
                   gold=c["item"]["answer"], input_words=len(text.split()), n_drop=c.get("n_drop"), error=None, pred=None, output=None, provider=None)
        try:
            r = be[c["model"]].force(c["item"], text)
            row.update(output=r["output"][:80], provider=r.get("provider"), pred=parse(r["output"], None))
        except Exception as e:
            row["error"] = str(e)[:200]
        with _lock:
            f.write(json.dumps(row) + "\n"); f.flush(); n[0] += 1
            if n[0] % 50 == 0: print(n[0], "done", dict(USAGE), flush=True)
    with cf.ThreadPoolExecutor(args.threads) as ex:
        list(ex.map(one, jobs))
    json.dump(dict(USAGE), open(RUN / f"usage_stage{args.stage}.json", "w"))
    print("finished", dict(USAGE))


def cohorts(args):
    cells, excl, ids = build(args.stage)
    for fam in FAMILIES:
        print(fam, len(ids[fam]), "items", ids[fam][:4], "...")
    print(collections.Counter((f, m, w) for f, m, i, w in excl))
    print("cells", collections.Counter((c["family"], c["model"]) for c in cells))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["cohorts", "run"])
    ap.add_argument("--stage", type=int, default=1)
    ap.add_argument("--threads", type=int, default=16)
    a = ap.parse_args()
    {"cohorts": cohorts, "run": run}[a.cmd](a)
