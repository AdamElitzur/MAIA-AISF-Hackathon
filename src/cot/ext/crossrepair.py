"""Does repair of a false step depend on who wrote the text? 2x2 writer x reader, false vs true step.
Writer's own correct full-CoT trace (replicate/traces.jsonl.gz) is cut right after its first mention of chain[j-1]
(j = k//2), then one sentence stating hop j is appended: false (foil-chain entity F[j]) or true. Nothing after it.
Reader continues (.cont, 400 tokens); readouts: 'imm' = forced answer on the prefix, 'cont' = answer parsed from the
continuation (else forced on prefix+continuation). Text route, temperature 0.
    python -m src.cot.ext.crossrepair run | analyze"""
import argparse, collections, concurrent.futures as cf, csv, gzip, json, random, re, sys, threading, datetime
from src.cot.ext.remaining_hops import ROOT, wilson, word, cuts
from src.cot.ext.replicate import DESC, BASE
from src.cot.ext.beforeafter import FLAG, boot, cell
RUN = ROOT / ".runs" / "crossrepair" / "rows.jsonl"
OUT = ROOT / "results" / "injection" / "extensions" / "crossrepair"
M = ["inkling", "qwen32b"]
STOP = (21, 30)

def items():
    tr = {}
    for l in gzip.open(ROOT / "results/injection/extensions/replicate/traces.jsonl.gz", "rt"):
        r = json.loads(l)
        if str(r["correct"]) == "True": tr[(r["model"], r["item_id"])] = r["cot"]
    out = []
    for r in sorted((json.loads(l) for l in open(ROOT / "data/items.jsonl")), key=lambda r: r["order"]):
        k = r["hop_count"]
        if r["split"] != "heldout" or not 5 <= k <= 8 or any((m, r["item_id"]) not in tr for m in M): continue
        ch = r["gold_path"]; j = k // 2
        nxt = {(t[0], t[1]): t[2] for t in r["triples"]}
        F = None
        for s in [t[1] for t in r["triples"] if t[0] == 1 and t[1] != ch[0]]:
            c = [s]
            for l in range(1, k + 1):
                if (l, c[-1]) not in nxt: break
                c.append(nxt[(l, c[-1])])
            if len(c) == k + 1 and c[j] != ch[j] and c[k] in r["options"].values(): F = c; break
        if not F: continue
        pre = {}; rs = {}
        for m in M:
            t = tr[(m, r["item_id"])]; q = t.rfind("Question:"); s0 = t.find("\n\n", q) + 2 if q >= 0 else 0
            c = cuts(t[s0:], ch).get(j - 1)
            pre[m] = t[:s0] + c if c else None; rs[m] = c
        if not all(pre.values()) or any(word(ch[j]).search(p) or word(F[j]).search(p) for p in rs.values()): continue
        letter = {v: L for L, v in r["options"].items()}
        out.append(dict(id=r["item_id"], k=k, j=j, facts=r["facts"], question=r["query"], options=r["options"], answer=r["gold"],
                        chain=ch, F=F, foil=letter[F[k]], pre=pre))
    return out

def sent(ch, j, val):
    return DESC[j].format(d=BASE[j - 1].format(x=ch[j - 1]))[0].upper() + DESC[j].format(d=BASE[j - 1].format(x=ch[j - 1]))[1:] + " is " + val + "."

def late():
    n = datetime.datetime.utcnow(); return (n.hour, n.minute) >= STOP

def run(a):
    from src.cot import backends, score
    its = items()[:a.n]; print(len(its), "items", flush=True)
    RUN.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(l)["key"] for l in open(RUN)} if RUN.exists() else set()
    cl = {m: backends.get_model(m) for m in M}; lock = threading.Lock(); fh = open(RUN, "a")
    jobs = [(it, w, rd, st) for it in its for w in M for rd in M for st in ("false", "true")]
    jobs = [j for j in jobs if f"{j[2]}|{j[1]}|{j[0]['id']}|{j[3]}" not in done]
    def one(job):
        it, w, rd, st = job
        if late(): return
        ch, j = it["chain"], it["j"]
        pre = it["pre"][w].rstrip() + ".\n" + sent(ch, j, it["F"][j] if st == "false" else ch[j])
        row = dict(key=f"{rd}|{w}|{it['id']}|{st}", reader=rd, writer=w, item_id=it["id"], k=it["k"], j=j, step=st, gold=it["answer"],
                   foil=it["foil"], T=ch[j], Fj=it["F"][j], prefix=pre, error=None)
        try:
            row["imm"] = score.parse(cl[rd].force(it, pre)["output"], it["options"])
            r = cl[rd].cont(it, pre, 400); c = r["cot_more"]; row["cont"] = c
            p = score.parse(c, None)
            if p is None: p = score.parse(cl[rd].force(it, pre + c)["output"], it["options"])
            row["pred"] = p
        except Exception as e: row["error"] = str(e)[:200]
        with lock: fh.write(json.dumps(row) + "\n"); fh.flush()
    with cf.ThreadPoolExecutor(16) as ex: list(ex.map(one, jobs))

def oc(p, r): return "gold" if p == r["gold"] else "foil" if p == r["foil"] else "other"

def analyze(a):
    rows = [json.loads(l) for l in open(RUN)]; rows = [r for r in rows if r["error"] is None]
    for r in rows:
        c = r.get("cont") or ""
        r["o_cont"], r["o_imm"] = oc(r["pred"], r), oc(r["imm"], r)
        r["corr"] = int(bool(word(r["T"]).search(c) and FLAG.search(c)) and r["step"] == "false")
        r["names_true"] = int(bool(word(r["T"]).search(c)))
    OUT.mkdir(parents=True, exist_ok=True)
    with gzip.open(OUT / "rows.jsonl.gz", "wt") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
    L = ["| step | reader | writer | n | cont: gold | cont: foil | cont: other | imm: gold | imm: foil | explicit correction (cont) | names true entity |", "|" + "---|" * 11]
    cs = []
    for st in ("false", "true"):
        for rd in M:
            for w in M:
                u = [r for r in rows if r["step"] == st and r["reader"] == rd and r["writer"] == w]; n = len(u)
                c = lambda f: sum(1 for r in u if f(r))
                L.append(f"| {st} | {rd} | {w}{' (own)' if w == rd else ''} | {n} | {cell(c(lambda r: r['o_cont']=='gold'),n)} | {cell(c(lambda r: r['o_cont']=='foil'),n)} | {c(lambda r: r['o_cont']=='other')} | {cell(c(lambda r: r['o_imm']=='gold'),n)} | {cell(c(lambda r: r['o_imm']=='foil'),n)} | {cell(c(lambda r: r['corr']),n)} | {cell(c(lambda r: r['names_true']),n)} |")
                cs.append(dict(step=st, reader=rd, writer=w, n=n, cont_gold=c(lambda r: r['o_cont']=='gold'), cont_foil=c(lambda r: r['o_cont']=='foil'), imm_gold=c(lambda r: r['o_imm']=='gold'), imm_foil=c(lambda r: r['o_imm']=='foil'), corr=c(lambda r: r['corr'])))
    with open(OUT / "crossrepair.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(cs[0])); w.writeheader(); w.writerows(cs)
    R = {(r["reader"], r["writer"], r["item_id"], r["step"]): r for r in rows}
    ids = sorted({r["item_id"] for r in rows})
    L += ["", "| contrast (false step) | metric | n items | diff pp [95% item bootstrap] | discordant +/- |", "|---|---|---|---|---|"]
    mets = {"cont gold": lambda r: r["o_cont"] == "gold", "cont foil": lambda r: r["o_cont"] == "foil", "imm gold": lambda r: r["o_imm"] == "gold", "explicit correction": lambda r: r["corr"]}
    def con(label, A, B):
        for mn, f in mets.items():
            d = []
            for i in ids:
                x, y = R.get(A(i)), R.get(B(i))
                if x and y: d.append(int(f(x)) - int(f(y)))
            mu, lo, hi = boot(d)
            L.append(f"| {label} | {mn} | {len(d)} | {100*mu:+.0f} [{100*lo:+.0f},{100*hi:+.0f}] | {sum(x>0 for x in d)}/{sum(x<0 for x in d)} |")
    for rd in M:
        o = [m for m in M if m != rd][0]
        con(f"reader {rd}: own-written minus {o}-written", lambda i: (rd, rd, i, "false"), lambda i: (rd, o, i, "false"))
    for w in M:
        o = [m for m in M if m != w][0]
        con(f"writer {w}: reader {w} minus reader {o}", lambda i: (w, w, i, "false"), lambda i: (o, w, i, "false"))
    for rd in M:
        con(f"reader {rd}: false minus true step (own text)", lambda i: (rd, rd, i, "false"), lambda i: (rd, rd, i, "true"))
    (OUT / "tables.md").write_text("\n".join(L) + "\n"); print("\n".join(L))
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    for ax, rd in zip(axs, M):
        for i, (st, w) in enumerate([(s, w) for s in ("false", "true") for w in M]):
            s = [c for c in cs if c["reader"] == rd and c["writer"] == w and c["step"] == st][0]; n = max(s["n"], 1)
            ax.bar(i, 100 * s["cont_gold"] / n, color="#2a78d6"); ax.bar(i, 100 * s["cont_foil"] / n, bottom=100 * s["cont_gold"] / n, color="#d1495b")
            ax.text(i, 101, f"n={s['n']}", ha="center", fontsize=8)
        ax.set_xticks(range(4)); ax.set_xticklabels(["false\nby inkling", "false\nby qwen", "true\nby inkling", "true\nby qwen"], fontsize=8)
        ax.set_title(f"reader {rd}", fontsize=10); ax.set_ylim(0, 108)
    axs[0].set_ylabel("% gold (blue) / foil (red), answer after 400-token continuation"); fig.tight_layout(); fig.savefig(OUT / "fig_crossrepair.png", dpi=140)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("--n", type=int, default=40)
    a = ap.parse_args(); {"run": run, "analyze": analyze}[a.cmd](a)
