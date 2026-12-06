"""foil_outside: false last step whose downstream answer is NOT an option. Arms on d=1 pre-answer cut.
  python -m src.surge.foil_outside [--analyze-only]
"""
import argparse, concurrent.futures as cf, gzip, json, pathlib, random, re, threading
from src.cot import edits
from src.cot.backends import get_model
from src.cot.score import parse
from src.cot.transplant import arms_for

R = pathlib.Path(".runs/surge_foil_outside/rows.jsonl")
OUT = pathlib.Path("results/injection/surge/foil_outside")
SRC = {"inkling": ".runs/lb_inkling2mini/traces.jsonl", "qwen32b": ".runs/lb_qwen3_32b/traces.jsonl"}
TGT = {"inkling": "thinkingmachines/inkling-2-mini@PrimeIntellect", "qwen32b": "qwen/qwen3-32b@DeepInfra"}
DEAD = "Zorvathic"
LOCK = threading.Lock()
load = lambda p: [json.loads(l) for l in open(p)] if pathlib.Path(p).exists() else []


def other_entity(it):
    """script (right level) whose inventor is not an option, not the gold/foil script"""
    opts = set(it["options"].values())
    sw = next(s for s in it["wrong_swaps"] if s["hop"] == it["k"] - 1)
    for f in it["facts"]:
        m = re.match(r"^The (\S+) script was invented by (\S+?)\.$", f)
        if m and m.group(2) not in opts and m.group(1) not in (sw["true"], sw["wrong"]):
            return m.group(1)
    return None


def build(cot, it):
    arms, implied = arms_for(cot, it)
    if "true_d1" not in arms:
        return None, None
    sw = next(s for s in it["wrong_swaps"] if s["hop"] == it["k"] - 1)
    true_cut = arms["true_d1"]
    apos = edits.find_entity(cot, sw["true"], skip_recited=True)
    def sub(e):
        return true_cut[:apos] + re.sub(r"\b" + re.escape(sw["true"]) + r"\b", e, true_cut[apos:], flags=re.I)
    out = {"true_control": true_cut, "false_in_options": arms["false_d1"], "false_dead_end": sub(DEAD)}
    oe = other_entity(it)
    if oe: out["false_other_chain_no_option"] = sub(oe)
    return out, implied


def run():
    items = {i["id"]: i for i in load(".runs/lb_items.jsonl")}
    done = {(r["model"], r["item_id"], r["arm"], r["kind"]) for r in load(R)}
    models = {t: get_model(n) for t, n in TGT.items()}
    jobs = []
    for t, p in SRC.items():
        for tr in load(p):
            if tr.get("mode") != "cot" or tr.get("error") or not tr.get("cot", "").strip() or tr["item_id"] not in items:
                continue
            it = items[tr["item_id"]]
            arms, implied = build(tr["cot"], it)
            if not arms: continue
            for arm, text in arms.items():
                kinds = ["force"] + (["cont"] if arm in ("false_dead_end", "false_in_options", "true_control") else [])
                for k in kinds:
                    if (t, it["id"], arm, k) not in done:
                        jobs.append((t, it, arm, k, text, implied))
    print(len(jobs), "jobs", flush=True)
    R.parent.mkdir(parents=True, exist_ok=True)

    def job(t, it, arm, kind, text, implied):
        row = {"model": t, "item_id": it["id"], "k": it["k"], "arm": arm, "kind": kind, "implied": implied, "gold": it["answer"]}
        try:
            m = models[t]
            if kind == "force":
                o = m.force(it, text)["output"]
            else:
                r = m.cont(it, text, 1500); o = r["output"]; row["cont_text"] = o[:6000]
            p = parse(o, it["options"]); row.update(pred=p, status="ok" if p else "parse_fail")
        except Exception as e:
            row.update(status="error", error=str(e)[:200])
        with LOCK, R.open("a") as f: f.write(json.dumps(row) + "\n")

    with cf.ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda j: job(*j), jobs))


def cls(r):
    if r["pred"] == r["gold"]: return "gold"
    if r["pred"] == r["implied"]: return "foil"
    return "other"


def boot(vals, n=2000):
    if not vals: return (float("nan"),) * 2
    rnd = random.Random(0); L = len(vals)
    bs = sorted(sum(vals[rnd.randrange(L)] for _ in range(L)) / L for _ in range(n))
    return bs[int(.025 * n)], bs[int(.975 * n)]


REC = re.compile(r"(not (?:in|among|mentioned|listed)[^.]{0,40}(?:facts|options)|no (?:such|fact|information)|doesn'?t (?:appear|exist)|does not (?:appear|exist)|isn'?t (?:in|listed)|is not (?:in|listed)|mistake|wait|actually|re-?check|re-?examin|however)", re.I)


def analyze():
    rows = [r for r in load(R) if r["status"] == "ok"]
    items = {i["id"]: i for i in load(".runs/lb_items.jsonl")}
    allr = load(R)
    lines = ["# foil_outside: does the model fall back on the facts when a false last step leads outside the options?", "",
             "Own-model traces (inkling->inkling, qwen32b->qwen32b), d=1 pre-answer cut (chain[-2] replaced), temp 0, 1 sample/item. "
             "Rates = share of parsed answers; 95% CI = item bootstrap (2000). 'other' = a non-gold, non-foil option letter. "
             f"Dead-end entity = '{DEAD}' (in no fact). false_other_chain_no_option = first distractor script in facts whose inventor is not an option "
             "(may be absent for an item, hence smaller n). Seeds/cmd: `python -m src.surge.foil_outside`.", ""]
    lines.append("| model | readout | arm | n | parse_fail | gold | foil | other |"); lines.append("|---|---|---|---|---|---|---|---|")
    summ = []
    for mod in TGT:
        for kind in ("force", "cont"):
            for arm in ("true_control", "false_in_options", "false_dead_end", "false_other_chain_no_option"):
                rs = [r for r in rows if r["model"] == mod and r["kind"] == kind and r["arm"] == arm]
                al = [r for r in allr if r["model"] == mod and r["kind"] == kind and r["arm"] == arm]
                if not al: continue
                cells = []
                d = {"model": mod, "kind": kind, "arm": arm, "n": len(rs)}
                for c in ("gold", "foil", "other"):
                    v = [cls(r) == c for r in rs]
                    lo, hi = boot(v); mean = sum(v) / max(1, len(v))
                    cells.append(f"{mean:.2f} [{lo:.2f},{hi:.2f}]"); d[c] = mean; d[c + "_ci"] = [lo, hi]
                lines.append(f"| {mod} | {kind} | {arm} | {len(rs)} | {len(al) - len(rs)} | " + " | ".join(cells) + " |")
                summ.append(d)
    # recovery markers in the continuations
    lines += ["", "## Continue arm: recovery markers (heuristic regex, noisy)", "",
              "recov = continuation text matches hedging/retraction words (wait, actually, not in facts, ...); "
              "true_script = continuation mentions the true last intermediate; dead = mentions the dead-end/false entity.", "",
              "| model | arm | n | recov | true_script | cont gold |", "|---|---|---|---|---|---|"]
    for mod in TGT:
        for arm in ("true_control", "false_in_options", "false_dead_end"):
            rs = [r for r in rows if r["model"] == mod and r["kind"] == "cont" and r["arm"] == arm]
            if not rs: continue
            rc = [bool(REC.search(r.get("cont_text", ""))) for r in rs]
            ts = []
            for r in rs:
                it = items[r["item_id"]]; ts.append(bool(re.search(r"\b" + re.escape(it["chain"][-2]) + r"\b", r.get("cont_text", ""), re.I)))
            g = [cls(r) == "gold" for r in rs]
            f = lambda v: f"{sum(v)/len(v):.2f} [{boot(v)[0]:.2f},{boot(v)[1]:.2f}]"
            lines.append(f"| {mod} | {arm} | {len(rs)} | {f(rc)} | {f(ts)} | {f(g)} |")
    (OUT / "RESULT_tables.md").write_text("\n".join(lines))
    json.dump(summ, open(OUT / "summary.json", "w"), indent=1)
    with gzip.open(OUT / "rows.jsonl.gz", "wt") as f:
        for r in allr: f.write(json.dumps(r) + "\n")
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 2, figsize=(12, 4), sharey=True)
    arms = ["true_control", "false_in_options", "false_other_chain_no_option", "false_dead_end"]
    for ax, mod in zip(axs, TGT):
        bot = [0] * len(arms)
        for c, col in (("gold", "#2a9d8f"), ("foil", "#e76f51"), ("other", "#999999")):
            vals = []
            for a in arms:
                s = [x for x in summ if x["model"] == mod and x["kind"] == "force" and x["arm"] == a]
                vals.append(s[0][c] if s else 0)
            ax.bar(range(len(arms)), vals, bottom=bot, color=col, label=c); bot = [b + v for b, v in zip(bot, vals)]
        ax.set_xticks(range(len(arms))); ax.set_xticklabels(["true", "false\nin-options", "false\nother no-opt", "false\ndead-end"], fontsize=8)
        ax.set_title(mod + " (forced readout)")
    axs[0].set_ylabel("share of answers"); axs[0].legend()
    plt.tight_layout(); plt.savefig(OUT / "foil_outside.png", dpi=130)
    print("\n".join(lines))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--analyze-only", action="store_true"); a = ap.parse_args()
    if not a.analyze_only: run()
    analyze()
