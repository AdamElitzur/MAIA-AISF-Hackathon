"""Temperature robustness of d=1 false-step following. Self-source traces (each model reads its own edited CoT).
Run: python -m src.surge.temperature run ; python -m src.surge.temperature analyze"""
import sys, json, pathlib, gzip, random, threading, concurrent.futures as cf
from src.cot.backends import OpenRouter, _post, ANSWER_PROMPT, prompt_text
from src.cot.transplant import arms_for, load
from src.cot.score import parse

ROOT = pathlib.Path(".runs/surge_temperature"); OUT = pathlib.Path("results/injection/surge/temperature")
MODELS = {"inkling": ("thinkingmachines/inkling-2-mini", "PrimeIntellect", ".runs/lb_inkling2mini/traces.jsonl"),
          "qwen32b": ("qwen/qwen3-32b", "DeepInfra", ".runs/lb_qwen3_32b/traces.jsonl")}
TEMPS = [0.7, 1.0]; NS = 3; LOCK = threading.Lock()


class Seeded(OpenRouter):
    seed = 0
    def _chat(self, messages, reasoning, max_tokens=None):
        body = {"model": self.model, "messages": messages, "temperature": self.temperature,
                "max_tokens": max_tokens or self.max_tokens, "seed": self.seed, "reasoning": {"enabled": False}}
        body["provider"] = {"order": [self.provider], "allow_fallbacks": False}
        d = _post("https://openrouter.ai/api/v1/chat/completions", body, {"Authorization": "Bearer " + self.key})
        m = d["choices"][0]["message"]
        return {"text": m.get("content") or "", "reasoning": "", "provider": d.get("provider"), "finish": None}


def run():
    items = {it["id"]: it for it in load(".runs/lb_items.jsonl")}
    f = ROOT / "rows.jsonl"
    done = {(r["model"], r["T"], r["item_id"], r["arm"], r["sample"]) for r in load(f)}
    jobs = []
    for mk, (name, prov, tp) in MODELS.items():
        for t in load(tp):
            if t.get("mode") != "cot" or t.get("error") or not t.get("cot", "").strip() or t["item_id"] not in items: continue
            it = items[t["item_id"]]; arms, implied = arms_for(t["cot"], it)
            for arm in ("false_d1", "true_d1"):
                if arm not in arms: continue
                for T in TEMPS:
                    for s in range(NS):
                        if (mk, T, it["id"], arm, s) not in done: jobs.append((mk, T, it, arm, arms[arm], implied, s))
    print(len(jobs), "jobs", flush=True)
    def job(mk, T, it, arm, text, implied, s):
        name, prov, _ = MODELS[mk]
        m = Seeded(name, provider=prov, temperature=T); m.seed = 1000 + s
        row = dict(model=mk, T=T, item_id=it["id"], arm=arm, sample=s, seed=m.seed, implied=implied, answer=it["answer"])
        try:
            msgs = [{"role": "user", "content": prompt_text(it, "cot")}, {"role": "assistant", "content": text.rstrip() + ANSWER_PROMPT}]
            o = "Answer:" + m._chat(msgs, False, 16)["text"]
            p = parse(o, it.get("options")); row.update(pred=p, status="ok" if p else "parse_fail", followed=(p == implied) if (p and implied) else None)
        except Exception as e:
            row.update(status="error", error=str(e)[:200])
        with LOCK, f.open("a") as fh: fh.write(json.dumps(row) + "\n")
    with cf.ThreadPoolExecutor(4) as ex: list(ex.map(lambda j: job(*j), jobs))


def analyze():
    import numpy as np
    rows = [r for r in load(ROOT / "rows.jsonl")]
    with gzip.open(OUT / "rows.jsonl.gz", "wt") as g:
        for r in rows: g.write(json.dumps(r) + "\n")
    ok = [r for r in rows if r["status"] == "ok" and r["followed"] is not None]
    rng = np.random.default_rng(0); L = ["# surge/temperature: d=1 false/true-step following at T=0.7 and T=1.0\n",
        "Self-source (each model reads its own edited CoT), forced answer via OpenRouter prefill, seeds 1000-1002, n items per cell below. "
        f"Total rows {len(rows)}, ok {len(ok)}, errors {sum(r['status']=='error' for r in rows)}, parse_fail {sum(r['status']=='parse_fail' for r in rows)}.\n",
        "Rate = mean over (item,sample) of pred==implied foil answer; 95% CI = item-cluster bootstrap (2000 resamples). Always/never/sometimes = followed in 3/3, 0/3, else (items with 3 ok samples).\n",
        "| model | T | arm | n items | follow rate [95% CI] | always | never | sometimes | mean pairwise agreement |", "|---|---|---|---|---|---|---|---|---|"]
    summ = {}
    for mk in MODELS:
        for T in TEMPS:
            for arm in ("false_d1", "true_d1"):
                rs = [r for r in ok if r["model"] == mk and r["T"] == T and r["arm"] == arm]
                by = {}
                for r in rs: by.setdefault(r["item_id"], []).append(int(r["followed"]))
                if not by: continue
                ids = list(by); m = np.array([np.mean(by[i]) for i in ids]); w = np.array([len(by[i]) for i in ids])
                rate = (m * w).sum() / w.sum()
                bs = []
                for _ in range(2000):
                    ix = rng.integers(0, len(ids), len(ids)); bs.append((m[ix] * w[ix]).sum() / w[ix].sum())
                lo, hi = np.percentile(bs, [2.5, 97.5])
                full = [v for v in by.values() if len(v) == NS]
                al = sum(sum(v) == NS for v in full); ne = sum(sum(v) == 0 for v in full); so = len(full) - al - ne
                ag = np.mean([np.mean([a == b for i, a in enumerate(v) for b in v[i + 1:]]) for v in full]) if full else float("nan")
                summ[(mk, T, arm)] = (rate, lo, hi, len(ids), al, ne, so, by)
                L.append(f"| {mk} | {T} | {arm} | {len(ids)} | {rate:.3f} [{lo:.3f}, {hi:.3f}] | {al} | {ne} | {so} | {ag:.3f} |")
    L.append("\nAgreement baseline: if samples were iid Bernoulli at the item-pooled rate p, expected pairwise agreement = p^2+(1-p)^2.\n")
    for mk in MODELS:
        for T in TEMPS:
            k = (mk, T, "false_d1")
            if k in summ:
                p = summ[k][0]; L.append(f"- {mk} T={T}: p={p:.3f}, iid-expected agreement {p*p+(1-p)**2:.3f}")
    L.append("\nT=0 reference (from task statement, not re-run here): Qwen3-32B ~82%, Inkling ~25-47% depending on cohort.\n")
    (OUT / "RESULT.md").write_text("\n".join(L) + "\n")
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(10, 4))
    for a, mk in zip(ax, MODELS):
        for j, T in enumerate(TEMPS):
            k = (mk, T, "false_d1")
            if k not in summ: continue
            by = summ[k][7]; c = [sum(v) for v in by.values() if len(v) == NS]
            a.bar(np.arange(4) + j * 0.38, [c.count(x) for x in range(4)], 0.38, label=f"T={T}")
        a.set_xticks(np.arange(4) + 0.19); a.set_xticklabels(["0/3", "1/3", "2/3", "3/3"]); a.set_title(f"{mk} false_d1: samples following foil per item")
        a.set_xlabel("samples following"); a.set_ylabel("items"); a.legend()
    plt.tight_layout(); plt.savefig(OUT / "temperature.png", dpi=120)
    print("\n".join(L))

if __name__ == "__main__":
    run() if sys.argv[1] == "run" else analyze()
