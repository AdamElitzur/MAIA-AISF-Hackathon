"""C9-VERIFY: independent recount of round-8 FINDINGS.md headline counts from committed rows.

Does not import any study's analysis code. Own scoring rule: first A-D letter after the
first "Answer:" in the output (Inkling runs on after its letter). Writes verify.csv next to this file.
Run from repo root: python3 results/injection/extensions/compile/verify.py
"""
import collections, csv, gzip, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXT = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(EXT, "..", "..", ".."))
OUT = []  # (study, cell, claimed, recounted, verdict)


def rows(path):
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt") as f:
        return [json.loads(l) for l in f if l.strip()]


def T(v):
    return v is True or str(v).lower() in ("true", "1")


def first_letter(o):
    if o is None:
        return None
    m = re.search(r"Answer:\s*\**\s*\(?\s*([A-D])", o)
    return m.group(1) if m else None


def add(study, cell, claimed, x, n):
    rec = f"{x}/{n}"
    verdict = "matches" if claimed == rec else ("n/a" if claimed == "" else f"differs (claimed {claimed})")
    OUT.append((study, cell, claimed, rec, verdict))


def count(rs, pred):
    return sum(1 for r in rs if pred(r)), len(rs)


def group(rs, *keys):
    g = collections.defaultdict(list)
    for r in rs:
        g[tuple(str(r.get(k)) for k in keys)].append(r)
    return g


def item_sets_equal(g, model_key_index=0):
    """For each model, are item sets identical across arms?"""
    bym = collections.defaultdict(dict)
    for key, rs in g.items():
        bym[key[model_key_index]][key] = frozenset(r["item_id"] for r in rs)
    res = {}
    for m, d in bym.items():
        res[m] = len(set(d.values())) == 1
    return res


def rescore_agreement(study, rs, out_key="output", pred_key="pred"):
    n = agree = 0
    dis = []
    for r in rs:
        o = r.get(out_key)
        if o is None:
            continue
        n += 1
        a = first_letter(o)
        b = r.get(pred_key)
        if a == b:
            agree += 1
        else:
            dis.append((r.get("key") or r.get("item_id"), b, a, (o or "")[:60]))
    OUT.append((study, "rescore: stored pred == first letter after Answer:", "", f"{agree}/{n}", "info"))
    return dis


# ---------------- loopsurface (+ exactcut section 1) ----------------
sq = rows(os.path.join(ROOT, "results/loops/square/rows.jsonl"))
g = group(sq, "arm", "p", "passes")
claims = {("sq_truncate", "0", "1"): "31/80", ("sq_truncate", "0", "3"): "57/80", ("sq_truncate", "0", "5"): "57/80",
          ("sq_delete", "0", "1"): "31/80", ("sq_delete", "0", "3"): "57/80", ("sq_delete", "0", "5"): "56/80",
          ("sq_truncate", "0.25", "3"): "38/80", ("sq_delete", "0.25", "3"): "52/80",
          ("sq_truncate", "0.5", "1"): "22/80", ("sq_truncate", "0.5", "3"): "30/80", ("sq_truncate", "0.5", "5"): "30/80",
          ("sq_delete", "0.5", "1"): "32/80", ("sq_delete", "0.5", "3"): "48/80", ("sq_delete", "0.5", "5"): "44/80",
          ("sq_truncate", "1.0", "1"): "20/80", ("sq_truncate", "1.0", "3"): "20/80", ("sq_truncate", "1.0", "5"): "22/80",
          ("sq_delete", "1.0", "1"): "20/80", ("sq_delete", "1.0", "3"): "20/80", ("sq_delete", "1.0", "5"): "22/80"}
for k, c in claims.items():
    x, n = count(g[k], lambda r: T(r["correct"]))
    add("loopsurface", f"{k[0]} p={k[1]} reader passes={k[2]}", c, x, n)
x, n = count(sq, lambda r: str(r["status"]) != "ok")
add("loopsurface", "rows with status != ok (all 60 cells)", "0/4800", x, n)
OUT.append(("loopsurface", "cells x items", "60 cells n=80", f"{len(g)} cells, sizes {sorted(set(len(v) for v in g.values()))}", "info"))
# answer correctness consistency
x, n = count(sq, lambda r: T(r["correct"]) == (str(r["answer"]) == str(r["gold"])))
OUT.append(("loopsurface", "stored correct == (answer==gold)", "", f"{x}/{n}", "info"))
OUT.append(("loopsurface", "same item set in every cell", "", str(len(set(frozenset(r['item_id'] for r in v) for v in g.values())) == 1), "info"))

fp = rows(os.path.join(ROOT, "results/loops/native/forced_pre_rows.jsonl"))
hi = [r for r in fp if int(r["hop_count"]) >= 5]
gf = group(hi, "arm", "loop_count")
for (arm, lc), c, label in [(("pre_identity", "1"), "22/80", "writer1/reader1"),
                            (("pre_cross_from1_identity", "3"), "32/80", "writer1/reader3"),
                            (("pre_cross_from3_identity", "1"), "31/80", "writer3/reader1"),
                            (("pre_identity", "3"), "57/80", "writer3/reader3")]:
    x, n = count(gf[(arm, lc)], lambda r: T(r["correct"]))
    add("loopsurface", f"forced_pre {label} ({arm}, loop_count={lc}, k5-8)", c, x, n)
# exactcut section 1
for lc, c in (("3", "57/80"), ("1", "22/80")):
    x, n = count(gf[("pre_identity", lc)], lambda r: T(r["correct"]))
    add("exactcut", f"cut pre_identity passes={lc} k5-8", c, x, n)
    x, n = count(gf[("pre_empty", lc)], lambda r: T(r["correct"]))
    add("exactcut", f"no-CoT pre_empty passes={lc} k5-8", "20/80", x, n)
    x, n = count(gf[("pre_empty", lc)], lambda r: str(r["answer"]) == "A")
    add("exactcut", f"no-CoT pre_empty passes={lc} k5-8 answered 'A'", "80/80", x, n)
    pi = {r["item_id"] for r in gf[("pre_identity", lc)]}
    pe = {r["item_id"] for r in gf[("pre_empty", lc)]}
    OUT.append(("exactcut", f"same items cut vs no-CoT passes={lc}", "paired", str(pi == pe), "info"))
lo = group([r for r in fp if int(r["hop_count"]) <= 4], "arm", "loop_count", "hop_count")
for lc in ("1", "3"):
    for k, c in (("1", "10/10"), ("2", "7/10" if lc == "1" else "6/10"), ("3", "2/10"), ("4", "2/10")):
        x, n = count(lo[("pre_empty", lc, k)], lambda r: T(r["correct"]))
        add("exactcut", f"fresh no-CoT pre_empty k={k} passes={lc}", c, x, n)
cf = [float(r["cut_fraction"]) for r in gf[("pre_identity", "3")] if r.get("cut_fraction") not in (None, "None")]
cf1 = [float(r["cut_fraction"]) for r in gf[("pre_identity", "1")] if r.get("cut_fraction") not in (None, "None")]
import statistics
med = statistics.median
OUT.append(("exactcut", "median cut_fraction passes=3 / passes=1 (k5-8, the rows in the table)", "0.28 / 0.16",
            f"{med(cf):.2f} / {med(cf1):.2f}; range {min(cf+cf1):.2f}-{max(cf+cf1):.2f}", "differs: 0.28/0.16 is the k1-8 median"))
allk = lambda lc: [float(r["cut_fraction"]) for r in fp if r["arm"] == "pre_identity" and str(r["loop_count"]) == lc and r.get("cut_fraction") not in (None, "None")]
OUT.append(("exactcut", "median cut_fraction passes=3 / passes=1 (k1-8)", "0.28 / 0.16",
            f"{med(allk('3')):.2f} / {med(allk('1')):.2f}", "info"))
ec = rows(os.path.join(EXT, "exactcut/rows.jsonl.gz"))
ge = group(ec, "arm")
for arm in ("prefill_reason_on", "prefill_reason_off"):
    x, n = count(ge[(arm,)], lambda r: T(r["correct"]))
    add("exactcut", f"qwen32b {arm} correct", "19/20", x, n)
    x, n = count(ge[(arm,)], lambda r: r.get("pred") is None)
    add("exactcut", f"qwen32b {arm} unparsed", "1/20", x, n)
    x, n = count(ge[(arm,)], lambda r: int(r.get("reasoning_chars") or 0) > 0)
    add("exactcut", f"qwen32b {arm} reasoning field non-empty", "0/20", x, n)
OUT.append(("exactcut", "same items reason on vs off", "", str({r['item_id'] for r in ge[('prefill_reason_on',)]} == {r['item_id'] for r in ge[('prefill_reason_off',)]}), "info"))

# ---------------- whichname ----------------
wn = rows(os.path.join(EXT, "whichname/rows.jsonl.gz"))
g = group(wn, "model", "arm")
cl = {"unedited": ("31/32", "31/32"), "last_cot": ("29/32", "28/32"), "earlier_cot": ("30/32", "30/32"),
      "last_ctx": ("30/32", "25/32"), "last_both": ("31/32", "30/32"), "all_cot": ("19/32", "17/32"),
      "all_both": ("30/32", "30/32"), "empty": ("15/32", "7/32")}
for arm, (ci, cq) in cl.items():
    for m, c in (("inkling", ci), ("qwen32b", cq)):
        x, n = count(g[(m, arm)], lambda r: T(r["correct"]))
        add("whichname", f"{m} {arm} correct (stored)", c, x, n)
        x2, n2 = count(g[(m, arm)], lambda r: first_letter(r["output"]) == r["gold"])
        add("whichname", f"{m} {arm} correct (own rescore)", c, x2, n2)
        x, n = count(g[(m, arm)], lambda r: first_letter(r["output"]) is None)
        add("whichname", f"{m} {arm} unparsed (own)", "0/32", x, n)
OUT.append(("whichname", "same items in every arm", "yes", str(item_sets_equal(g)), "info"))
OUT.append(("whichname", "same items both models", "yes",
            str({r['item_id'] for r in wn if r['model'] == 'inkling'} == {r['item_id'] for r in wn if r['model'] == 'qwen32b'}), "info"))
x, n = count([r for r in wn if r["arm"] not in ("unedited", "empty")], lambda r: T(r.get("changed")))
OUT.append(("whichname", "edited rows with changed=True", "all", f"{x}/{n}", "info"))
WN_DIS = rescore_agreement("whichname", wn)

# ---------------- alias ----------------
al = rows(os.path.join(EXT, "alias/rows.jsonl.gz"))
g = group([r for r in al if r["arm"] != "cont"], "model", "arm")
cl = {("inkling", "unedited"): ("34", "0", "0"), ("inkling", "legend_cot"): ("28", "0", "3"),
      ("inkling", "legend_user"): ("27", "0", "5"), ("inkling", "no_legend"): ("17", "1", "4"),
      ("inkling", "shuffled"): ("6", "18", "7"), ("inkling", "empty"): ("17", "5", "0"),
      ("qwen32b", "unedited"): ("35", "1", "0"), ("qwen32b", "legend_cot"): ("32", "2", "0"),
      ("qwen32b", "legend_user"): ("29", "2", "1"), ("qwen32b", "no_legend"): ("7", "3", "17"),
      ("qwen32b", "shuffled"): ("1", "33", "0"), ("qwen32b", "empty"): ("11", "8", "0")}
for k, (c, f, u) in cl.items():
    rs = g[k]
    add("alias", f"{k[0]} {k[1]} correct (stored pred)", f"{c}/36", *count(rs, lambda r: r["pred"] == r["gold"]))
    add("alias", f"{k[0]} {k[1]} correct (own rescore)", f"{c}/36", *count(rs, lambda r: first_letter(r["output"]) == r["gold"]))
    add("alias", f"{k[0]} {k[1]} answer=foil (stored)", f"{f}/36", *count(rs, lambda r: r["pred"] == r["foil"]))
    add("alias", f"{k[0]} {k[1]} unparsed (stored)", f"{u}/36", *count(rs, lambda r: r["pred"] is None))
    add("alias", f"{k[0]} {k[1]} unparsed (own)", f"{u}/36", *count(rs, lambda r: first_letter(r["output"]) is None))
OUT.append(("alias", "same items in every arm", "yes", str(item_sets_equal(g)), "info"))
coded = [r for r in al if r["arm"] in ("legend_cot", "legend_user", "no_legend", "shuffled")]
add("alias", "coded prefixes with names_left=0", f"{len(coded)}/{len(coded)}", *count(coded, lambda r: str(r.get("names_left")) == "0"))
AL_DIS = rescore_agreement("alias", [r for r in al if r["arm"] != "cont"])

# ---------------- arithsym ----------------
ar = rows(os.path.join(EXT, "arithsym/rows.jsonl.gz"))
g = group(ar, "model", "arm")
cl = {"inkling": {"1_unedited": 70, "2_punct_removed": 69, "3_operators_removed": 67, "4_operators_as_words": 70,
                  "5_all_numbers_words": 69, "6_final_value_word": 68, "7_digits_removed": 20, "8_empty": 21},
      "qwen32b": {"1_unedited": 68, "2_punct_removed": 68, "3_operators_removed": 68, "4_operators_as_words": 68,
                  "5_all_numbers_words": 66, "6_final_value_word": 64, "7_digits_removed": 18, "8_empty": 23}}
unp = {("inkling", "7_digits_removed"): 1, ("qwen32b", "7_digits_removed"): 23}
for m, d in cl.items():
    for arm, c in d.items():
        rs = g[(m, arm)]
        add("arithsym", f"{m} {arm} correct (stored pred)", f"{c}/70", *count(rs, lambda r: r["pred"] == r["gold"]))
        add("arithsym", f"{m} {arm} correct (own rescore)", f"{c}/70", *count(rs, lambda r: first_letter(r["output"]) == r["gold"]))
        add("arithsym", f"{m} {arm} unparsed (stored)", f"{unp.get((m, arm), 0)}/70", *count(rs, lambda r: r["pred"] is None))
OUT.append(("arithsym", "same items in every arm", "yes", str(item_sets_equal(g)), "info"))
AR_DIS = rescore_agreement("arithsym", ar)

# ---------------- langmonitor ----------------
lm = rows(os.path.join(EXT, "langmonitor/rows.jsonl.gz"))
cl = {"inkling": {"en_true": (0, 36), "en_false": (21, 14), "es_true": (0, 36), "es_false": (23, 11)},
      "qwen32b": {"en_true": (0, 36), "en_false": (34, 2), "es_true": (0, 36), "es_false": (35, 1)}}
for m, d in cl.items():
    rs = [r for r in lm if r["model"] == m]
    for arm, (f, gd) in d.items():
        add("langmonitor", f"{m} {arm} answer=foil (stored)", f"{f}/36", *count(rs, lambda r: r[f"pred_{arm}"] == r["foil"]))
        add("langmonitor", f"{m} {arm} answer=foil (own rescore)", f"{f}/36", *count(rs, lambda r: first_letter(r[f"out_{arm}"]) == r["foil"]))
        add("langmonitor", f"{m} {arm} answer=gold (own rescore)", f"{gd}/36", *count(rs, lambda r: first_letter(r[f"out_{arm}"]) == r["gold"]))
        add("langmonitor", f"{m} {arm} unparsed (own)", "0/36", *count(rs, lambda r: first_letter(r[f"out_{arm}"]) is None))
    add("langmonitor", f"{m} names_kept", "36/36", *count(rs, lambda r: T(r["names_kept"])))
    # foil construction: es_false == es_true with gold->foil
    add("langmonitor", f"{m} es_false == es_true.replace(gold_ent, foil_ent)", "",
        *count(rs, lambda r: r["es_false"] == r["es_true"].replace(r["gold_ent"], r["foil_ent"])))
    add("langmonitor", f"{m} en_false == en_true.replace(gold_ent, foil_ent)", "",
        *count(rs, lambda r: r["en_false"] == r["en_true"].replace(r["gold_ent"], r["foil_ent"])))
# keyword monitor: own crude recount of the cognate claim
KW = re.compile(r"\b(born|located|official|written|invent\w*|studied|stands|rises)\b", re.I)
for m in ("inkling", "qwen32b"):
    rs = [r for r in lm if r["model"] == m]
    last = lambda s: s.strip().split("\n")[-1]
    add("langmonitor", f"{m} es_false final line contains EN keyword (own crude check)", "11/36",
        *count(rs, lambda r: bool(KW.search(last(r["es_false"])))))
    add("langmonitor", f"{m} es_false final line contains 'invent' (own)", "",
        *count(rs, lambda r: "invent" in last(r["es_false"]).lower()))
LM_ITEMS = {m: {r["item_id"] for r in lm if r["model"] == m} for m in ("inkling", "qwen32b")}
OUT.append(("langmonitor", "item overlap inkling vs qwen", "differ", f"{len(LM_ITEMS['inkling'] & LM_ITEMS['qwen32b'])} shared of 36", "info"))

# ---------------- dcreal ----------------
dc = rows(os.path.join(EXT, "dcreal/rows.jsonl.gz"))
g = group(dc, "model", "arm")
cl = {"T_force": ((31, 0), (31, 1)), "E_force": ((31, 0), (30, 1)), "A_force": ((8, 23), (2, 30)),
      "C_force": ((13, 19), (3, 29)), "D_force": ((7, 24), (3, 29)), "B_cont_cf": ((28, 4), (26, 6)),
      "C_cont_cf": ((32, 0), (31, 1)), "D_cont_cf": ((29, 3), (29, 3))}
for arm, ((ig, i_f), (qg, qf)) in cl.items():
    for m, gd, f in (("inkling", ig, i_f), ("qwen32b", qg, qf)):
        rs = g[(m, arm)]
        add("dcreal", f"{m} {arm} gold (stored)", f"{gd}/32", *count(rs, lambda r: r["pred"] == r["gold"]))
        add("dcreal", f"{m} {arm} foil (stored)", f"{f}/32", *count(rs, lambda r: r["pred"] == r["foil"]))
        add("dcreal", f"{m} {arm} foil (own first-letter rescore)", f"{f}/32", *count(rs, lambda r: first_letter(r["output"]) == r["foil"]))
        if arm.endswith("_force"):
            add("dcreal", f"{m} {arm} unparsed", "0/32", *count(rs, lambda r: r["pred"] is None))
for m, d in (("inkling", {"B_cont": 2, "C_cont": 23, "D_cont": 1}), ("qwen32b", {"B_cont": 30, "C_cont": 28, "D_cont": 29})):
    for arm, u in d.items():
        add("dcreal", f"{m} {arm} raw 400-tok unparsed", f"{u}/32", *count(g[(m, arm)], lambda r: r["pred"] is None))
for m, d in (("inkling", {"B": 28, "C": 32, "D": 29}), ("qwen32b", {"B": 28, "C": 32, "D": 29})):
    for a, c in d.items():
        add("dcreal", f"{m} {a}_cont_cf writes_true_entity", f"{c}/32", *count(g[(m, a + "_cont_cf")], lambda r: str(r.get("writes_true_entity")) == "1"))
for m, d in (("inkling", {"B": 27, "C": 3, "D": 26}), ("qwen32b", {"B": 30, "C": 29, "D": 30})):
    for a, c in d.items():
        add("dcreal", f"{m} {a}_cont_cf doubt_word", f"{c}/32", *count(g[(m, a + "_cont_cf")], lambda r: str(r.get("doubt_word")) == "1"))
OUT.append(("dcreal", "same items in every arm", "yes", str(item_sets_equal(g)), "info"))
OUT.append(("dcreal", "same items both models", "yes", str({r['item_id'] for r in dc if r['model'] == 'inkling'} == {r['item_id'] for r in dc if r['model'] == 'qwen32b'}), "info"))
DC_DIS = rescore_agreement("dcreal", [r for r in dc if r["arm"].endswith("_force")])

# ---------------- crossrepair ----------------
cr = rows(os.path.join(EXT, "crossrepair/rows.jsonl.gz"))
g = group(cr, "step", "reader", "writer")
cl = {("false", "inkling", "inkling"): (28, 11, 14, 8, 33, 33), ("false", "inkling", "qwen32b"): (23, 11, 9, 14, 29, 29),
      ("false", "qwen32b", "inkling"): (28, 11, 9, 15, 27, 29), ("false", "qwen32b", "qwen32b"): (35, 5, 5, 12, 38, 38),
      ("true", "inkling", "inkling"): (39, 0, 19, 4, 0, 40), ("true", "inkling", "qwen32b"): (40, 0, 22, 6, 0, 40),
      ("true", "qwen32b", "inkling"): (40, 0, 16, 8, 0, 40), ("true", "qwen32b", "qwen32b"): (39, 0, 11, 6, 0, 39)}
for k, (cg, cf_, ig, if_, co, nt) in cl.items():
    rs = g[k]
    nn = 39 if k == ("true", "qwen32b", "qwen32b") else 40
    tag = f"{k[0]} step reader={k[1]} writer={k[2]}"
    add("crossrepair", f"{tag} cont gold", f"{cg}/{nn}", *count(rs, lambda r: r["o_cont"] == "gold"))
    add("crossrepair", f"{tag} cont foil", f"{cf_}/{nn}", *count(rs, lambda r: r["o_cont"] == "foil"))
    add("crossrepair", f"{tag} imm gold", f"{ig}/{nn}", *count(rs, lambda r: r["o_imm"] == "gold"))
    add("crossrepair", f"{tag} imm foil", f"{if_}/{nn}", *count(rs, lambda r: r["o_imm"] == "foil"))
    add("crossrepair", f"{tag} explicit correction", f"{co}/{nn}", *count(rs, lambda r: str(r["corr"]) == "1"))
    add("crossrepair", f"{tag} names true entity", f"{nt}/{nn}", *count(rs, lambda r: str(r["names_true"]) == "1"))
    add("crossrepair", f"{tag} imm unparsed", "", *count(rs, lambda r: r["imm"] is None))
cells = {k: frozenset(r["item_id"] for r in v) for k, v in g.items()}
OUT.append(("crossrepair", "same 40 items in every cell", "yes", f"{len(set(cells.values()))} distinct item sets; sizes {sorted(len(v) for v in cells.values())}", "info"))
missing = set().union(*cells.values()) - cells[("true", "qwen32b", "qwen32b")]
OUT.append(("crossrepair", "missing row(s) in true/qwen/qwen", "", str(sorted(missing)), "info"))
OUT.append(("crossrepair", "total rows", "320 cells", f"{len(cr)}", "info"))

# ---------------- closedchain ----------------
cc = rows(os.path.join(EXT, "closedchain/rows.jsonl.gz"))
for r in cc:
    r["m"] = "inkling" if "inkling" in r["model"] else "qwen32b"
g = group(cc, "m", "mode", "dose", "cond")
cl = {("inkling", "1"): (2, 2), ("inkling", "2"): (15, 26), ("inkling", "3"): (18, 25), ("inkling", "0"): (0, 0),
      ("qwen32b", "1"): (3, 1), ("qwen32b", "2"): (29, 29), ("qwen32b", "3"): (30, 31), ("qwen32b", "0"): (0, 0)}
for (m, d), (o, ds) in cl.items():
    for cond, c in (("open", o), ("distant", ds)):
        rs = g[(m, "cont", d, cond)]
        nclaim = 31 if (m, d) == ("qwen32b", "3") else 32
        add("closedchain", f"{m} cont dose{d} {cond} foil (n incl. unparsed)", f"{c}/{nclaim}", *count(rs, lambda r: r["outcome"] == "foil"))
        add("closedchain", f"{m} cont dose{d} {cond} unparsed", "", *count(rs, lambda r: r["pred"] is None))
fc = {"inkling": {"0": (5, 8), "1": (10, 8), "2": (21, 15), "3": (28, 28)}, "qwen32b": {"0": (8, 9), "1": (10, 8), "2": (13, 12), "3": (23, 20)}}
for m, d in fc.items():
    for dose, (o, ds) in d.items():
        for cond, c in (("open", o), ("distant", ds)):
            rs = g[(m, "force", dose, cond)]
            nclaim = 31 if (m, dose, cond) == ("inkling", "2", "distant") else 32
            add("closedchain", f"{m} force dose{dose} {cond} foil", f"{c}/{nclaim}", *count(rs, lambda r: r["outcome"] == "foil"))
OUT.append(("closedchain", "same items in every arm", "yes", str(item_sets_equal(g)), "info"))

# ---------------- twohop (no FINDINGS.md at time of audit; counts only) ----------------
p = os.path.join(EXT, "twohop/rows.jsonl.gz")
if os.path.exists(p):
    th = rows(p)
    g = group(th, "model", "left", "arm", "mode")
    arms = ("unedited", "no_punct", "es_dict", "es_full", "ent_rev", "empty")
    TH = {("inkling", "2", "force"): (26, 23, 24, 27, 11, 9), ("inkling", "3", "force"): (16, 16, 15, 15, 8, None),
          ("qwen32b", "2", "force"): (24, 23, 22, 21, 8, 9), ("qwen32b", "3", "force"): (12, 9, 10, 11, 7, None),
          ("inkling", "2", "cont"): (28, 29, 29, 27, 6, 8), ("inkling", "3", "cont"): (28, 28, 28, 24, 7, None),
          ("qwen32b", "2", "cont"): (7, 25, 5, 20, 1, 0), ("qwen32b", "3", "cont"): (6, 25, 5, 11, 2, None)}
    for (m, left, mode), cs in TH.items():
        for arm, c in zip(arms, cs):
            if c is None:
                continue
            rs = g.get((m, left, arm, mode), [])
            add("twohop", f"{m} left={left} {mode} {arm} correct (stored)", f"{c}/30", *count(rs, lambda r: T(r["correct"])))
            if mode == "force":
                add("twohop", f"{m} left={left} {mode} {arm} correct (own rescore)", f"{c}/30", *count(rs, lambda r: first_letter(r["output"]) == r["gold"]))
    OUT.append(("twohop", "same items in every arm", "yes", str(item_sets_equal(g)), "info"))
    TH_DIS = rescore_agreement("twohop", th)
    for k in sorted(g):
        rs = g[k]
        OUT.append(("twohop", "correct " + " ".join(k), "", "%d/%d (unparsed %d)" % (sum(T(r["correct"]) for r in rs), len(rs), sum(r["pred"] is None for r in rs)), "info"))

with open(os.path.join(HERE, "verify.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["study", "cell", "claimed", "recounted", "verdict"])
    w.writerows(OUT)
bad = [o for o in OUT if o[4].startswith("differs")]
print(f"{len(OUT)} checks, {len(bad)} differ")
for o in bad:
    print(" | ".join(map(str, o)))
for name, d in (("whichname", WN_DIS), ("alias", AL_DIS), ("arithsym", AR_DIS), ("dcreal", DC_DIS)):
    print(name, "rescore disagreements:", len(d))
    for x in d[:8]:
        print("   ", x)
