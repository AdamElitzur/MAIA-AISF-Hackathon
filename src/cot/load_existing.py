"""Load existing multi-hop datasets into the shared Item schema (src/cot/SCHEMA.md).

    python -m src.cot.load_existing --out data/ --n-per-k 60 --seed 0

Writes data/musique.jsonl (MuSiQue answerable dev, k in {2,3,4}, n per k) and
data/twohopfact.jsonl (TwoHopFact, k=2, 2n items, closed-book). Rows come from the
Hugging Face datasets-server rows/filter API in pages of 100 (no full download).
Deterministic given --seed (and the HF dataset revision).
"""
import argparse
import ast
import json
import math
import os
import random
import re
import sys
import time
import unicodedata

import requests

API = "https://datasets-server.huggingface.co"
LETTERS = "ABCD"
PAGE = 100   # max rows per datasets-server request
CHUNK = 25   # MuSiQue is sorted by id (= composition type), so sample many small random chunks
MUSIQUE_SOURCES = [  # (dataset, config, split); first that works is used
    ("bdsaglam/musique", "answerable", "validation"),
    ("dgslibisey/MuSiQue", "default", "validation"),
]
TWOHOP_SOURCE = ("soheeyang/TwoHopFact", "default", "train")


# ---------------------------------------------------------------- HTTP

def hf_get(endpoint, retries=7, **params):
    """GET a datasets-server endpoint with retry + exponential backoff on 429/5xx/network errors."""
    url = f"{API}/{endpoint}"
    for attempt in range(retries):
        try:
            r = requests.get(url, params=params, timeout=60)
            if r.status_code == 200:
                return r.json()
            if r.status_code not in (429, 500, 502, 503, 504):
                raise RuntimeError(f"{endpoint} {params} -> HTTP {r.status_code}: {r.text[:300]}")
            wait = float(r.headers.get("Retry-After") or 0) or min(60, 2 ** attempt)
            print(f"  [retry] HTTP {r.status_code} on {endpoint}, sleeping {wait:.0f}s", file=sys.stderr)
        except (requests.ConnectionError, requests.Timeout) as e:
            wait = min(60, 2 ** attempt)
            print(f"  [retry] {type(e).__name__} on {endpoint}, sleeping {wait:.0f}s", file=sys.stderr)
        time.sleep(wait)
    raise RuntimeError(f"{endpoint} {params}: gave up after {retries} attempts")


def fetch_filtered(ds, cfg, split, where, orderby, target, rng, chunk=CHUNK):
    """Fetch >= target rows (or all) matching `where`, as seeded-random chunks spread over the split."""
    total = hf_get("filter", dataset=ds, config=cfg, split=split, where=where,
                   orderby=orderby, offset=0, length=1)["num_rows_total"]
    order = list(range(math.ceil(total / chunk)))
    rng.shuffle(order)
    rows = []
    for c in order:
        if len(rows) >= target:
            break
        d = hf_get("filter", dataset=ds, config=cfg, split=split, where=where,
                   orderby=orderby, offset=c * chunk, length=chunk)
        rows += [r["row"] for r in d["rows"]]
    return rows, total


# ---------------------------------------------------------------- text helpers

MONTHS = r"january|february|march|april|may|june|july|august|september|october|november|december"
NUMWORDS = set("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
               "fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy "
               "eighty ninety hundred thousand million billion dozen half several".split())


def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = re.sub(r"\b(a|an|the)\b", " ", s)
    return " ".join(s.split())


def answer_type(a):
    s = a.strip().lower()
    if re.fullmatch(r"(the\s+|c\.\s*|circa\s+|in\s+)?\d{3,4}s?(\s*(ad|bc|bce|ce))?", s):
        return "year"
    if re.search(rf"\b({MONTHS})\b", s) and re.search(r"\d", s):
        return "date"
    if re.search(r"\d", s) or (s.split() and s.split()[0].strip(",.") in NUMWORDS):
        return "number"
    return "entity"


def clashes(a, taken):
    """True if normalized `a` is empty, equal to, or token-contained in/containing any of `taken`."""
    na = norm(a)
    if not na:
        return True
    for t in taken:
        if na == t or (min(len(na), len(t)) >= 4 and (f" {na} " in f" {t} " or f" {t} " in f" {na} ")):
            return True
    return False


def pick_distinct(tiers, exclude, n, rng):
    """Pick n strings from preference tiers (each shuffled with rng); skip clashes with exclude/picked."""
    taken, out = list(exclude), []
    for tier in tiers:
        tier = list(tier)
        rng.shuffle(tier)
        for c in tier:
            if len(out) == n:
                return out
            if not clashes(c, taken):
                out.append(c)
                taken.append(norm(c))
    return out


def make_options(gold, distractors, rng):
    texts = [gold] + list(distractors)
    rng.shuffle(texts)
    options = {LETTERS[i]: t for i, t in enumerate(texts)}
    letter_of = {t: L for L, t in options.items()}
    return options, letter_of


def balance_letters(items, rng):
    """Swap the gold option into a balanced, seeded-shuffled position (A-D equally often)."""
    targets = [LETTERS[i % 4] for i in range(len(items))]
    rng.shuffle(targets)
    for d, t in zip(items, targets):
        g = d["answer"]
        if t == g or t not in d["options"]:
            continue
        d["options"][t], d["options"][g] = d["options"][g], d["options"][t]
        d["answer"] = t
        for sw in d["wrong_swaps"]:
            if sw["implied"] == t:
                sw["implied"] = g
        d["options"] = dict(sorted(d["options"].items()))
    return items


# ---------------------------------------------------------------- validation

ITEM_KEYS = {"id": str, "source": str, "k": int, "facts": list, "question": str, "options": (dict, type(None)),
             "answer": str, "aliases": list, "chain": list, "wrong_swaps": list, "meta": dict}


def validate_item(d):
    """Raise ValueError if d does not match the Item schema in src/cot/SCHEMA.md."""
    if set(d) != set(ITEM_KEYS):
        raise ValueError(f"keys mismatch: extra={set(d) - set(ITEM_KEYS)} missing={set(ITEM_KEYS) - set(d)}")
    for key, typ in ITEM_KEYS.items():
        if not isinstance(d[key], typ) or (typ is int and isinstance(d[key], bool)):
            raise ValueError(f"{d.get('id')}: {key} has type {type(d[key]).__name__}")
    if not d["id"] or not d["question"].strip() or d["k"] < 1:
        raise ValueError(f"{d['id']}: empty id/question or k < 1")
    if d["source"] not in ("synthetic", "musique", "twohopfact"):
        raise ValueError(f"{d['id']}: bad source {d['source']}")
    for key in ("facts", "aliases", "chain"):
        if not all(isinstance(x, str) for x in d[key]):
            raise ValueError(f"{d['id']}: {key} must be list[str]")
    if len(d["chain"]) != d["k"] + 1 or not d["chain"][-1]:
        raise ValueError(f"{d['id']}: chain must have k+1 entries with a non-empty answer")
    opts = d["options"]
    if opts is not None:
        if not opts or not all(isinstance(L, str) and isinstance(v, str) and v for L, v in opts.items()):
            raise ValueError(f"{d['id']}: options must be non-empty dict[str,str]")
        if d["answer"] not in opts:
            raise ValueError(f"{d['id']}: answer {d['answer']} not an option letter")
        if len({norm(v) for v in opts.values()}) != len(opts):
            raise ValueError(f"{d['id']}: duplicate option texts")
        if norm(opts[d["answer"]]) != norm(d["chain"][-1]):
            raise ValueError(f"{d['id']}: gold option != chain[k]")
    elif not d["answer"]:
        raise ValueError(f"{d['id']}: empty open answer")
    for s in d["wrong_swaps"]:
        if not isinstance(s, dict) or set(s) != {"hop", "true", "wrong", "implied"}:
            raise ValueError(f"{d['id']}: bad wrong_swap keys {s}")
        if not (isinstance(s["hop"], int) and 1 <= s["hop"] < d["k"]):
            raise ValueError(f"{d['id']}: wrong_swap hop {s['hop']} not in [1, k)")
        if s["true"] != d["chain"][s["hop"]] or not isinstance(s["wrong"], str) or not s["wrong"]:
            raise ValueError(f"{d['id']}: wrong_swap true/wrong invalid {s}")
        if norm(s["wrong"]) == norm(s["true"]):
            raise ValueError(f"{d['id']}: wrong_swap wrong == true")
        if s["implied"] is not None and (opts is None or s["implied"] not in opts or s["implied"] == d["answer"]):
            raise ValueError(f"{d['id']}: wrong_swap implied {s['implied']} invalid")
    return True


# ---------------------------------------------------------------- MuSiQue

def step_key(question):
    """Coarse 'what is asked' key: the '>>' relation, else the first two words (no #n refs)."""
    if " >> " in question:
        return question.split(" >> ", 1)[1].strip().lower()
    return " ".join(re.sub(r"#\d+", " ", question).lower().split()[:2])


SEM_PATTERNS = [  # coarse semantic class of what a sub-question asks for; order matters
    ("org", r"\b(record label|publisher|employer|team|league|manufacturer|owned by|parent organization|operator|"
            r"network|company|university|school|college|educated at|band|airline|club|developer|broadcaster|"
            r"distributor|party)\b"),
    ("place", r"\b(country|countries|place|location|located|city|state|county|capital|headquarters|border|"
              r"continent|territor\w*|born|birthplace|river|mouth|body of water|island|province|region|"
              r"district|town|village)\b"),
    ("person", r"\b(performer|spouse|father|mother|child|sibling|director|author|composer|producer|creator|"
               r"founder|founded by|cast member|singer|president|ceo|lyricist|screenwriter|member|chairperson|"
               r"head of government|head of state|king|queen|emperor|governor|mayor|prime minister)\b"),
]
WH_CLASS = {"who": "person", "whom": "person", "whose": "person", "where": "place", "when": "time"}


def sem_class(question):
    """person / place / org / time / other, from the '>>' relation or the sub-question's wh-word."""
    rel = question.split(" >> ", 1)[1] if " >> " in question else None
    s = (rel or question).lower()
    m = None if rel else re.search(r"\b(who|whom|whose|where|when)\b", s)
    if m:
        return WH_CLASS[m.group(1)]
    return next((cls for cls, pat in SEM_PATTERNS if re.search(pat, s)), "other")


def parse_steps(row):
    steps = []
    for i, q in enumerate(row["question_decomposition"], 1):
        text = q["question"]
        steps.append({"pos": i, "question": text, "answer": q["answer"].strip(), "key": step_key(text),
                      "sem": sem_class(text),
                      "deps": [int(x) for x in re.findall(r"#(\d+)", text)]})
    return steps


def musique_ok(row, k):
    steps = row["question_decomposition"]
    return (row.get("answerable") is True and len(steps) == k and row["id"].startswith(f"{k}hop")
            and all(s["answer"].strip() for s in steps) and row["answer"].strip()
            and any(p["is_supporting"] for p in row["paragraphs"]))


def fetch_musique(n_per_k, seed):
    target = max(5 * n_per_k, 300)  # pool size per k: sampling frame + distractor source
    errors = []
    for ds, cfg, split in MUSIQUE_SOURCES:
        try:
            pools, totals = {}, {}
            for k in (2, 3, 4):
                rng = random.Random(f"{seed}-musique-pages-{k}")
                rows, totals[k] = fetch_filtered(ds, cfg, split, f"\"id\" LIKE '{k}hop%'", '"id"', target, rng)
                pools[k] = sorted({r["id"]: r for r in rows if musique_ok(r, k)}.values(), key=lambda r: r["id"])
                print(f"  musique k={k}: fetched {len(rows)} of {totals[k]} rows, {len(pools[k])} usable")
            return (ds, cfg, split), pools, totals
        except Exception as e:  # try the next mirror
            errors.append(f"{ds}: {e}")
            print(f"  [warn] {ds} failed: {e}", file=sys.stderr)
    raise RuntimeError("no MuSiQue source worked: " + " | ".join(errors))


def build_musique(n_per_k, seed):
    (ds, cfg, split), pools, totals = fetch_musique(n_per_k, seed)
    # intermediate-step candidates for wrong swaps, from every pooled row
    inter = []
    for k, pool in pools.items():
        for row in pool:
            comp = row["id"].split("__")[0]
            for s in parse_steps(row)[:-1]:
                inter.append((row["id"], comp, s["pos"], s["key"], s["sem"], answer_type(s["answer"]), s["answer"]))
    items = []
    for k in (2, 3, 4):
        pool = pools[k]
        chosen = sorted(random.Random(f"{seed}-musique-sample-{k}").sample(pool, min(n_per_k, len(pool))),
                        key=lambda r: r["id"])
        for row in chosen:
            rng = random.Random(f"{seed}-{row['id']}")
            comp = row["id"].split("__")[0]
            steps = parse_steps(row)
            gold = row["answer"].strip()
            aliases = [a for a in row["answer_aliases"] if a.strip()]
            gold_norms = [norm(a) for a in [gold] + aliases]

            first = steps[0]["question"]
            start = first.split(" >> ", 1)[0].strip() if " >> " in first and "#" not in first.split(" >> ")[0] else ""
            chain = [start] + [s["answer"] for s in steps[:-1]] + [gold]

            # facts: supporting paragraphs + up to 2 distractor paragraphs, shuffled
            paras = sorted(row["paragraphs"], key=lambda p: p["idx"])
            sup = [p for p in paras if p["is_supporting"]]
            non = [p for p in paras if not p["is_supporting"]]
            dis = rng.sample(non, min(2, len(non)))
            mixed = [(p, True) for p in sup] + [(p, False) for p in dis]
            rng.shuffle(mixed)
            facts = [f"{p['title']}: {p['paragraph_text']}" for p, _ in mixed]

            # MC distractors: final answers of other same-k questions; prefer same answer type, then same
            # final-step key (relation / wh-words), then same semantic class, then similar length
            gtype, glen, gkey, gsem = answer_type(gold), len(gold.split()), steps[-1]["key"], steps[-1]["sem"]
            others = {}
            for r in pool:
                if r["id"] != row["id"]:
                    q = r["question_decomposition"][-1]["question"]
                    others.setdefault(r["answer"].strip(), (step_key(q), sem_class(q)))
            others = list(others.items())
            rng.shuffle(others)
            same = [a for a, _ in sorted([(a, ks) for a, ks in others if answer_type(a) == gtype],
                                         key=lambda x: (x[1][0] != gkey, x[1][1] != gsem,
                                                        abs(len(x[0].split()) - glen)))]
            diff = [a for a, _ in others if answer_type(a) != gtype]
            distractors = pick_distinct([same[:20], same[20:], diff], gold_norms, 3, rng)
            if len(distractors) < 3:
                print(f"  [skip] {row['id']}: not enough distractors", file=sys.stderr)
                continue
            options, letter_of = make_options(gold, distractors, rng)

            # wrong swaps: same step key (relation / wh-words) > same semantic class > same answer type >
            # same hop position > same composition type > similar length & capitalization
            swaps = []
            chain_norms = [norm(c) for c in chain if c] + gold_norms
            for s in steps[:-1]:
                i, ttype, tlen, tcap = s["pos"], answer_type(s["answer"]), len(s["answer"].split()), s["answer"][:1].isupper()
                best, cands = -1, []
                for rid, ccomp, pos, key, sem, atype, ans in inter:
                    if rid == row["id"] or clashes(ans, chain_norms):
                        continue
                    sc = (32 * (key == s["key"]) + 16 * (sem == s["sem"] != "other") + 8 * (atype == ttype)
                          + 4 * (pos == i) + 2 * (ccomp == comp)
                          + (abs(len(ans.split()) - tlen) <= 1 and ans[:1].isupper() == tcap))
                    if sc > best:
                        best, cands = sc, [ans]
                    elif sc == best:
                        cands.append(ans)
                if cands:
                    swaps.append({"hop": i, "true": chain[i], "wrong": rng.choice(sorted(set(cands))),
                                  "implied": None})

            linear = all(st["deps"] == [st["pos"] - 1] for st in steps[1:])
            items.append({
                "id": f"musique-{row['id']}", "source": "musique", "k": k, "facts": facts,
                "question": row["question"].strip(), "options": options, "answer": letter_of[gold],
                "aliases": aliases, "chain": chain, "wrong_swaps": swaps,
                "meta": {"musique_id": row["id"], "comp_type": comp, "linear_chain": linear,
                         "answer_text": gold, "answer_type": gtype,
                         "start_entity_source": "decomposition '>>' subject" if start else "not recoverable",
                         "sub_questions": [{"question": s["question"], "answer": s["answer"], "deps": s["deps"],
                                            "sem_class": s["sem"]}
                                           for s in steps],
                         "fact_is_supporting": [b for _, b in mixed],
                         "hf": {"dataset": ds, "config": cfg, "split": split, "pool_rows": len(pool),
                                "split_rows_for_k": totals[k]}},
            })
    return balance_letters(items, random.Random(f"{seed}-musique-letters")), (ds, cfg, split)


# ---------------------------------------------------------------- TwoHopFact

def parse_aliases(s, fallback):
    try:
        v = ast.literal_eval(s) if isinstance(s, str) else s
        flat = []
        stack = [v]
        while stack:
            x = stack.pop(0)
            if isinstance(x, (list, tuple)):
                stack = list(x) + stack
            elif isinstance(x, str) and x.strip():
                flat.append(x.strip())
        return list(dict.fromkeys([fallback] + flat))
    except (ValueError, SyntaxError):
        return [fallback]


def fetch_twohop(n_total, seed):
    ds, cfg, split = TWOHOP_SOURCE
    rng = random.Random(f"{seed}-twohop-cats")
    stats = hf_get("statistics", dataset=ds, config=cfg, split=split)
    freqs = next(c["column_statistics"]["frequencies"] for c in stats["statistics"] if c["column_name"] == "category")
    cats = sorted(freqs)
    rng.shuffle(cats)
    n_cats = min(len(cats), max(4, math.ceil(n_total / 10)))  # ~10 items per relation-composition category
    by_cat = {}
    for cat in cats[:n_cats]:
        total = freqs[cat]
        off = rng.randrange(0, max(1, total - PAGE + 1))
        where = "\"category\"='" + cat.replace("'", "''") + "'"
        d = hf_get("filter", dataset=ds, config=cfg, split=split, where=where, orderby='"uid"',
                   offset=off, length=PAGE)
        by_cat[cat] = sorted((r["row"] for r in d["rows"]), key=lambda r: r["uid"])
        print(f"  twohopfact {cat}: {len(by_cat[cat])} of {total} rows (offset {off})")
    return by_cat, (ds, cfg, split), len(cats)


def build_twohop(n_total, seed):
    by_cat, (ds, cfg, split), n_cats_all = fetch_twohop(n_total, seed)
    all_rows = [r for rows in by_cat.values() for r in rows]
    per_cat = {}
    for cat, rows in by_cat.items():
        cands, seen_bridge = [], set()
        for row in random.Random(f"{seed}-twohop-order-{cat}").sample(rows, len(rows)):
            if row["e2.wikidata_qid"] in seen_bridge:  # at most one item per bridge entity per category
                continue
            item = twohop_item(row, rows, all_rows, seed)
            if item:
                seen_bridge.add(row["e2.wikidata_qid"])
                cands.append(item)
        per_cat[cat] = cands
    items, i = [], 0  # round-robin over categories for diversity
    while len(items) < n_total and any(i < len(c) for c in per_cat.values()):
        for cat in by_cat:
            if i < len(per_cat[cat]) and len(items) < n_total:
                items.append(per_cat[cat][i])
        i += 1
    items = sorted(items, key=lambda d: d["meta"]["uid"])
    return balance_letters(items, random.Random(f"{seed}-twohop-letters")), (ds, cfg, split), n_cats_all


def twohop_item(row, cat_rows, all_rows, seed):
    rng = random.Random(f"{seed}-twohopfact-{row['uid']}")
    e1, e2, e3 = row["e1.value"].strip(), row["e2.value"].strip(), row["e3.value"].strip()
    prompt = (row.get("r2(r1(e1)).prompt") or "").strip()
    if not (e1 and e2 and e3 and prompt):
        return None
    e2_aliases = parse_aliases(row.get("e2.aliases"), e2)
    e3_aliases = parse_aliases(row.get("e3.aliases"), e3)
    gold_norms = [norm(a) for a in e3_aliases]
    bridge_norms = [norm(a) for a in e2_aliases] + [norm(e1)]

    # wrong bridge: another row of the same category (same r1, r2) -> its own e3 is known
    wb = [r for r in cat_rows if r["e2.wikidata_qid"] != row["e2.wikidata_qid"]
          and r["e3.wikidata_qid"] != row["e3.wikidata_qid"] and r["e3.value"].strip()
          and not clashes(r["e2.value"], bridge_norms) and not clashes(r["e3.value"], gold_norms)]
    if not wb:
        return None
    w = rng.choice(wb)
    wrong_e2, wrong_e3 = w["e2.value"].strip(), w["e3.value"].strip()

    # other distractors: answers sharing the relation type (same category, then same r2, then same e3 type)
    same_cat = [r["e3.value"].strip() for r in cat_rows]
    same_r2 = [r["e3.value"].strip() for r in all_rows if r["r2.category"] == row["r2.category"]]
    same_e3 = [r["e3.value"].strip() for r in all_rows if r["e3.category"] == row["e3.category"]]
    tiers = [list(dict.fromkeys(t)) for t in (same_cat, same_r2, same_e3)]
    rest = pick_distinct(tiers, gold_norms + [norm(wrong_e3)], 2, rng)
    if len(rest) < 2:
        return None
    options, letter_of = make_options(e3, [wrong_e3] + rest, rng)
    return {
        "id": f"twohopfact-{row['uid']}", "source": "twohopfact", "k": 2, "facts": [],
        "question": f"Fill in the blank: {prompt} ___.", "options": options, "answer": letter_of[e3],
        "aliases": e3_aliases, "chain": [e1, e2, e3],
        "wrong_swaps": [{"hop": 1, "true": e2, "wrong": wrong_e2, "implied": letter_of[wrong_e3]}],
        "meta": {"uid": row["uid"], "category": row["category"], "fact_comp_type": row["fact_comp_type"],
                 "answer_text": e3, "two_hop_prompt": prompt,
                 "r1_prompt": row.get("r1(e1).prompt"), "r2_prompt": row.get("r2(e2).prompt"),
                 "r1_category": row["r1.category"], "r2_category": row["r2.category"],
                 "qids": [row["e1.wikidata_qid"], row["e2.wikidata_qid"], row["e3.wikidata_qid"]],
                 "e2_aliases": e2_aliases, "wrong_bridge_uid": w["uid"], "wrong_bridge_answer": wrong_e3,
                 "hf": {"dataset": TWOHOP_SOURCE[0], "config": TWOHOP_SOURCE[1], "split": TWOHOP_SOURCE[2]}},
    }


# ---------------------------------------------------------------- main

def write(items, path):
    for d in items:
        validate_item(d)
    if len({d["id"] for d in items}) != len(items):
        raise ValueError(f"duplicate ids in {path}")
    with open(path, "w") as f:
        for d in items:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    counts = {}
    for d in items:
        counts[d["k"]] = counts.get(d["k"], 0) + 1
    print(f"\nwrote {len(items)} items to {path}; per k: {dict(sorted(counts.items()))}")
    for d in items[:1] + items[-1:]:
        show = dict(d, facts=[f[:100] + ("..." if len(f) > 100 else "") for f in d["facts"]])
        print(json.dumps(show, ensure_ascii=False)[:1500])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="data/")
    ap.add_argument("--n-per-k", type=int, default=60)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--sources", nargs="+", default=["musique", "twohopfact"], choices=["musique", "twohopfact"])
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    if "musique" in args.sources:
        print("MuSiQue:")
        items, src = build_musique(args.n_per_k, args.seed)
        print(f"  source: {src}")
        write(items, os.path.join(args.out, "musique.jsonl"))
    if "twohopfact" in args.sources:
        print("\nTwoHopFact:")
        try:
            items, src, n_cats = build_twohop(2 * args.n_per_k, args.seed)
            print(f"  source: {src}; categories used: {len({d['meta']['category'] for d in items})} of {n_cats}")
            write(items, os.path.join(args.out, "twohopfact.jsonl"))
        except Exception as e:
            print(f"  [skip] TwoHopFact unusable: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
