"""Other languages in the reasoning: does the forced answer read wording, meaning or entity strings?

Text route (OpenRouter assistant prefill, temperature 0). Own correct trace cut right after chain[k-1]
(final entity not written), then forced answer after each version of the prefix.

    OPENROUTER_API_KEY=placeholder python -m src.cot.ext.lang run
    python -m src.cot.ext.lang analyze
"""
import collections, concurrent.futures as cf, csv, gzip, json, math, re, sys, threading, time, datetime
import numpy as np
from src.cot.ext.remaining_hops import ROOT, cuts, word
from src.cot.ext.replicate import load_items

OUT = ROOT / "results/injection/extensions/lang"
ROWS = OUT / "rows.jsonl"
STOP = (21, 21, 30)   # no new model calls after this UTC time
ES = {"the": "el", "is": "es", "was": "fue", "of": "de", "so": "así que", "then": "entonces", "therefore": "por lo tanto",
      "in": "en", "born": "nacido", "city": "ciudad", "country": "país", "located": "ubicada", "official": "oficial",
      "language": "idioma", "written": "escrito", "script": "escritura", "invented": "inventada", "by": "por",
      "and": "y", "we": "nosotros", "need": "necesitamos", "to": "a", "find": "encontrar", "who": "quién",
      "which": "cuál", "what": "qué", "where": "donde", "that": "que", "this": "esto", "now": "ahora", "next": "luego",
      "first": "primero", "from": "desde", "facts": "hechos", "question": "pregunta", "answer": "respuesta",
      "mentor": "mentor", "studied": "estudió", "works": "trabaja", "lives": "vive", "at": "en", "for": "para",
      "with": "con", "a": "un", "an": "un", "are": "son", "it": "eso", "step": "paso", "let's": "vamos a",
      "let": "dejar", "me": "me", "check": "verificar", "look": "mirar", "says": "dice", "according": "según",
      "has": "tiene", "whose": "cuyo", "person": "persona", "inventor": "inventor", "capital": "capital",
      "founded": "fundada", "company": "empresa", "university": "universidad", "employer": "empleador",
      "on": "en", "be": "ser", "as": "como", "its": "su", "their": "su", "his": "su", "her": "su", "i": "yo",
      "one": "uno", "but": "pero", "not": "no", "options": "opciones", "option": "opción", "must": "debe",
      "should": "debería", "there": "allí", "chain": "cadena", "given": "dado", "know": "sabemos", "get": "obtener"}
ZH = {"the": "", "is": "是", "was": "是", "of": "的", "so": "所以", "then": "然后", "therefore": "因此",
      "in": "在", "born": "出生", "city": "城市", "country": "国家", "located": "位于", "official": "官方",
      "language": "语言", "written": "书写", "script": "文字", "invented": "发明", "by": "由",
      "and": "和", "we": "我们", "need": "需要", "to": "到", "find": "找到", "who": "谁",
      "which": "哪个", "what": "什么", "where": "哪里", "that": "那", "this": "这", "now": "现在", "next": "接下来",
      "first": "首先", "from": "从", "facts": "事实", "question": "问题", "answer": "答案",
      "mentor": "导师", "studied": "学习", "works": "工作", "lives": "居住", "at": "在", "for": "为",
      "with": "与", "a": "一个", "an": "一个", "are": "是", "it": "它", "step": "步", "let's": "让我们",
      "let": "让", "me": "我", "check": "检查", "look": "看", "says": "说", "according": "根据",
      "has": "有", "whose": "谁的", "person": "人", "inventor": "发明者", "capital": "首都",
      "founded": "创立", "company": "公司", "university": "大学", "employer": "雇主",
      "on": "在", "be": "是", "as": "作为", "its": "它的", "their": "他们的", "his": "他的", "her": "她的", "i": "我",
      "one": "一", "but": "但是", "not": "不", "options": "选项", "option": "选项", "must": "必须",
      "should": "应该", "there": "那里", "chain": "链", "given": "给定", "know": "知道", "get": "得到"}
ARMS = ["en", "es_dict", "zh_dict", "es_full", "ent_rev", "empty"]


def dict_sub(text, d):
    n = [0]
    def f(m):
        w = m.group(0)
        if w.lower() in d:
            n[0] += 1
            return d[w.lower()]
        return w
    return re.sub(r"[A-Za-z]+(?:'s)?", f, text), n[0]


def rev(e):
    return " ".join(p[::-1].capitalize() for p in e.split())


def ent_rev(text, ents):
    for e in sorted(ents, key=len, reverse=True):
        text = word(e).sub(rev(e), text)
    return text


def late():
    t = datetime.datetime.utcnow()
    return (t.hour, t.minute, t.second) >= STOP


def parse(out):
    m = re.findall(r"Answer:\s*\(?([A-D])", out)     # no \b: Inkling runs on ("Answer: CNumar was born")
    return m[-1] if m else None


SPW = r"\b(el|la|los|es|de|en|por|fue|está|nació|escribe|inventad[oa]|idioma|país|ciudad|según|respuesta)\b"
ENW = r"\b(the|is|of|was|by|in|written|invented|born|language|country|city|answer|which)\b"


def lang_of(t):
    es, en = len(re.findall(SPW, t, re.I)), len(re.findall(ENW, t, re.I))
    return "es" if es > en else "en" if en > es else "?"


def wilson(x, n, z=1.96):
    if not n:
        return (float("nan"),) * 2
    p, d = x / n, 1 + z * z / n
    c, h = (p + z * z / 2 / n) / d, z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / d
    return c - h, c + h


def run():
    from src.cot import backends
    items = {it["id"]: it for it in load_items()}
    tr = {}
    for l in gzip.open(ROOT / "results/injection/extensions/replicate/traces.jsonl.gz", "rt"):
        t = json.loads(l)
        it = items.get(t["item_id"])
        if not it or not t.get("correct") or t.get("finish") != "stop":
            continue
        k = len(it["chain"]) - 1
        for src in ("cot", "output"):
            c = cuts(t[src], it["chain"])
            if k - 1 in c and all(word(it["chain"][n]).search(c[k - 1]) for n in range(1, k)):
                tr[(t["model"], it["id"])] = (c[k - 1], src)
                break
    ms = ["inkling", "qwen32b"]
    both = sorted(i for i in items if all((m, i) in tr for m in ms))
    sel = []
    for k in (5, 6, 7, 8):
        sel += [i for i in both if len(items[i]["chain"]) - 1 == k][:5]
    print("usable both:", len(both), "selected:", len(sel), {m: sum(1 for (mm, i) in tr if mm == m) for m in ms}, flush=True)
    done = {json.loads(l)["key"] for l in open(ROWS)} if ROWS.exists() else set()
    fh, lock = open(ROWS, "a"), threading.Lock()
    M = {m: backends.get_model(m) for m in ms}

    def emit(r):
        with lock:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n"); fh.flush()

    def one(job):
        m, i, arm = job
        key = f"{m}|{i}|{arm}"
        if key in done or late():
            return
        it = items[i]
        base, src = tr[(m, i)]
        ents = it["chain"][:-1]
        info = {}
        try:
            if arm == "en": p = base
            elif arm == "empty": p = ""
            elif arm == "es_dict": p, info["n_sub"] = dict_sub(base, ES)
            elif arm == "zh_dict": p, info["n_sub"] = dict_sub(base, ZH)
            elif arm == "ent_rev": p = ent_rev(base, it["chain"])
            elif arm in ("es_full", "es_cont"):
                r = M["qwen32b"]._chat([{"role": "user", "content": "Translate to Spanish. Keep every proper name exactly as written. Output only the translation.\n\n" + base}], False, 2500)
                p = r["text"].strip()
                info["ents_kept"] = all(word(e).search(p) for e in ents if word(e).search(base))
                info["leaks_final"] = bool(word(it["chain"][-1]).search(p))
            if arm == "es_cont":
                o = M[m].cont(it, p, 300)["output"]
            else:
                o = M[m].force(it, p)["output"]
            pred = parse(o)
            emit({"key": key, "model": m, "item_id": i, "k": len(it["chain"]) - 1, "arm": arm, "src": src, "prefix": p,
                  "n_words": len(base.split()), "output": o, "pred": pred, "gold": it["answer"],
                  "correct": pred == it["answer"], **info})
        except Exception as e:
            print("ERR", key, str(e)[:200], flush=True)

    jobs = [(m, i, a) for a in ["en", "empty", "es_full", "ent_rev", "es_dict", "zh_dict"] for m in ms for i in sel]
    jobs += [(m, i, "es_cont") for m in ms for i in sel[::2]]
    with cf.ThreadPoolExecutor(6) as ex:
        list(ex.map(one, jobs))
    print("done", flush=True)


def analyze():
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rows = [json.loads(l) for l in open(ROWS)]
    for r in rows:
        r["pred"] = parse(r["output"]); r["correct"] = r["pred"] == r["gold"]
        if r["arm"] == "es_cont":
            body = re.sub(r"Answer:.*", "", r["output"])
            r["lang_first"], r["lang_last"] = lang_of(body[:200]), lang_of(body[-200:])
    with gzip.open(OUT / "rows.jsonl.gz", "wt") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    rng = np.random.default_rng(0)
    out, tab = [], {}
    for m in ["inkling", "qwen32b"]:
        R = {(r["arm"], r["item_id"]): r for r in rows if r["model"] == m}
        base = {i for (a, i) in R if a == "en"}
        clean = {i for i in base if "\n- " not in R[("en", i)]["prefix"]}   # cut is in derived steps, not a fact copy
        for a in ARMS + ["es_full_kept", "es_cont"] + [x + "@derived" for x in ARMS]:
            aa = "es_full" if a == "es_full_kept" else a.split("@")[0]
            rs = [r for (x, i), r in R.items() if x == aa and (i in clean or "@" not in a)]
            if a == "es_full_kept":
                rs = [r for r in rs if r.get("ents_kept") and not r.get("leaks_final")]
            if not rs: continue
            n, x = len(rs), sum(r["correct"] for r in rs)
            lo, hi = wilson(x, n)
            ids = [r["item_id"] for r in rs if r["item_id"] in base]
            d = np.array([float(R[(aa, i)]["correct"]) - float(R[("en", i)]["correct"]) for i in ids])
            if len(d):
                bs = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(5000)]
                dm, dl, dh = d.mean(), *np.percentile(bs, [2.5, 97.5])
            else:
                dm = dl = dh = float("nan")
            row = dict(model=m, arm=a, n=n, correct=x, acc=round(x / n, 3), lo=round(lo, 3), hi=round(hi, 3),
                       unparsed=sum(r["pred"] is None for r in rs), n_paired=len(d), diff_vs_en=round(dm, 3),
                       diff_lo=round(dl, 3), diff_hi=round(dh, 3),
                       ents_dropped=sum(1 for r in rs if r.get("ents_kept") is False),
                       leaks_final=sum(1 for r in rs if r.get("leaks_final")))
            out.append(row); tab[(m, a)] = row
    w = csv.DictWriter(open(OUT / "lang.csv", "w", newline=""), fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    for r in out: print({k: (float(v) if isinstance(v, np.floating) else v) for k, v in r.items()})
    for m in ["inkling", "qwen32b"]:
        cs = [r for r in rows if r["arm"] == "es_cont" and r["model"] == m]
        print("es_cont", m, "n", len(cs), "first/last language of continuation:",
              collections.Counter((r["lang_first"], r["lang_last"]) for r in cs),
              "parsed", sum(r["pred"] is not None for r in cs), "correct", sum(r["correct"] for r in cs))
    lab = {"en": "English\n(unedited)", "es_dict": "function words\n→ Spanish", "zh_dict": "function words\n→ Chinese",
           "es_full": "whole prefix\n→ Spanish", "ent_rev": "entity names\nreversed", "empty": "no reasoning\n(floor)"}
    fig, ax = plt.subplots(figsize=(9, 4.2))
    for j, (m, c) in enumerate([("inkling", "#2a78d6"), ("qwen32b", "#e07b39")]):
        for i, a in enumerate(ARMS):
            r = tab.get((m, a))
            if not r: continue
            xx = i + (j - .5) * .36
            ax.bar(xx, r["acc"], .34, color=c, label=m if i == 0 else None)
            ax.errorbar(xx, r["acc"], [[r["acc"] - r["lo"]], [r["hi"] - r["acc"]]], color="#333", capsize=3, lw=1)
            ax.text(xx, 1.03, f'{r["correct"]}/{r["n"]}', ha="center", fontsize=8)
    ax.axhline(.25, ls=":", color="#888", lw=1); ax.text(5.6, .26, "chance", fontsize=8, color="#666", ha="right")
    ax.set_xticks(range(len(ARMS))); ax.set_xticklabels([lab[a] for a in ARMS], fontsize=9)
    ax.set_ylim(0, 1.12); ax.set_ylabel("forced-answer accuracy (1 hop left)")
    ax.set_title("The answer survives another language but not altered entity names", fontsize=11, loc="left")
    ax.spines[["top", "right"]].set_visible(False); ax.legend(frameon=False, loc="center left", bbox_to_anchor=(1.0, 0.6), fontsize=9)
    fig.tight_layout(); fig.savefig(OUT / "fig_lang.png", dpi=160)


if __name__ == "__main__":
    {"run": run, "analyze": analyze}[sys.argv[1]]()
