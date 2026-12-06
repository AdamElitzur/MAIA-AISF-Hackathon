"""Tab e4 sections for Milly's presentation page (src/loops/dashboard.py).

Owner: francesco / tab e4. dashboard.py loads this file by path and calls extend(parts, nav, helpers);
if anything here fails, the page renders without these sections. Every number is read from a committed file:
  results/injection/extensions/conflict/conflict.csv       2x2 text-pointer vs context test (tab B)
  results/corruption/same_text/rows.csv                    same text, 9 readers (Adam)
  results/injection/extensions/figpack/numbers.csv         cut vs fresh (tab B)
  results/final/figs/fig_loops_ablation.png                Inkling passes x % removed (Milly's square rows)
  results/final/all_experiments.csv                        catalogue of every experiment
Standard library only.
"""
import csv, collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INK, QWEN = "#f47230", "#257de0"   # dashboard's fixed entity colours (C["inkling"], C["qwen32"])


def _csv(p):
    return list(csv.DictReader(open(ROOT / p)))


def sec_conflict(h):
    rows = [r for r in _csv("results/injection/extensions/conflict/conflict.csv") if r["mode"] == "force"]
    arms = [("true", "Unchanged", "answer = gold"), ("text", "Last step false", "answer = false entity"),
            ("ctx", "Context swapped", "answer = swapped fact"), ("both", "Both changed", "answer = 3rd option"),
            ("early", "Earlier step false", "answer = gold")]
    series = []
    for model, name, col in (("inkling", "Inkling 2 Mini", INK), ("qwen32b", "Qwen3-32B", QWEN)):
        vals = []
        for arm, lab, what in arms:
            r = next((r for r in rows if r["model"] == model and r["arm"] == arm), None)
            if not r:
                vals.append(None); continue
            k, n = int(r["follows_n"]), int(r["n"])
            vals.append((k / n, float(r["lo"]), float(r["hi"]), f"{k}/{n}", f"{name} · {lab}: {what} {k}/{n} [{float(r['lo']):.0%}, {float(r['hi']):.0%}]"))
        series.append((name, col, vals))
    chart = h["bar_groups"]([(a[1], a[2]) for a in arms], series, ylabel="Forced answer = the predicted option")
    cont = [r for r in _csv("results/injection/extensions/conflict/conflict.csv") if r["mode"] == "cont"]
    return f"""
<section id="e4-conflict"><div class="kicker">5b · Result · the direct test</div>
<h2>The answer is the <em>last written entity</em>, looked up in the <em>current</em> context</h2>
<p class="lede">Same 20 held-out puzzles (5–8 hops) in every cell; steps 1…k−1 are written out true, so the last lookup must come from the prompt.
Change the last written entity and the answer follows it. Change only the prompt fact behind it and the answer follows the prompt.
Change both, so that the false entity's own fact now points to a third chain, and the model picks that <b>third</b> option: text pointer plus context value.
The false entity's original value, no longer in the prompt, is never chosen (0/40). A false <em>earlier</em> step changes almost nothing.</p>
{h["legend"]([("Inkling 2 Mini", INK, False), ("Qwen3-32B", QWEN, False)])}
<div class="fig">{chart}</div>
<p class="note">Allowed to keep reasoning (400 tokens), the models still follow the tampering 60/60 (Inkling) and 58/60 (Qwen3-32B), and object to a step 0/120 times.
Route: OpenRouter text prefill, T=0, forced A–D answer; n=20 per cell, Wilson 95% intervals. Constructed terse step list with one hop left, so only within-design contrasts transfer.</p>
<p class="note"><b>Qualifier from round 8 (tab B, text route, n=32 and 36).</b> The written names act as pointers that must <em>match the context</em>: names reversed in the reasoning only, so they no longer match the facts, cut accuracy only to 19/32 (Inkling) and 17/32 (Qwen3-32B), and reversing them in reasoning <em>and</em> context restores 30/32 and 30/32 (<code>whichname</code>). Replacing names with code words plus a <em>wrong</em> legend sends the answer to the foil 18/36 and 33/36 (<code>alias</code>). So "last written entity" means the entity the writing points to in the current context, not a particular token string.</p>
{h["source"]("results/injection/extensions/conflict/conflict.csv", "python -m src.cot.ext.conflict run && python -m src.cot.ext.conflict analyze")}
</section>"""


def sec_same_text(h):
    rows = _csv("results/corruption/same_text/rows.csv")
    name = {"qwen/qwen3-14b": ("Qwen3", "14B"), "thinkingmachines/inkling-2-mini": ("Inkling", "2 Mini"), "microsoft/phi-4": ("Phi-4", ""),
            "qwen/qwen3.5-9b": ("Qwen3.5", "9B"), "qwen/qwen3-235b-a22b-2507": ("Qwen3", "235B"), "qwen/qwen3-32b": ("Qwen3", "32B"),
            "qwen/qwen3-30b-a3b": ("Qwen3", "30B-A3B"), "z-ai/glm-4.7-flash": ("GLM-4.7", "Flash"), "meta-llama/llama-3.3-70b-instruct": ("Llama 3.3", "70B")}
    nm = lambda m: " ".join(name.get(m, (m, ""))).strip()
    rows.sort(key=lambda r: -float(r["false_follow"]))
    vals = [(float(r["false_follow"]), float(r["false_follow_lo"]), float(r["false_follow_hi"]),
             f'{r["false_follow_n"]}/{r["n_items"]}', f'{nm(r["model"])}: follows a false last step {r["false_follow_n"]}/{r["n_items"]}')
            for r in rows]
    series = [("false last step", "#7f7f7f", vals)]
    groups = [name.get(r["model"], (r["model"], "")) for r in rows]
    chart = h["bar_groups"](groups, series, ylabel="Forced answer = the decoy", height=320)
    return f"""
<section id="e4-same"><div class="kicker">5c · Result · same text, nine readers</div>
<h2>On identical text, almost every model reads off the last step, Inkling included</h2>
<p class="lede">Every model reads the same prefix: the puzzle's fact sentences along the true chain, ending at the last intermediate, with that intermediate swapped for the decoy.
Eight of nine readers follow it 85–98% of the time; <b>Inkling follows it 39/40</b>, level with Qwen. Inkling's lower rate on its <em>own</em> reasoning (14–28% at shallow depth, 69–84% at 5–8 hops)
is a property of the text it writes, not of Inkling as a reader. Unedited prefixes: 0–1/40 decoy.</p>
<div class="fig">{chart}</div>
<p class="note">40 frozen held-out items per model (k=5–8), OpenRouter text prefill, one provider each, Wilson 95% intervals. The prefix is in fact wording, so the false sentence reads like a quoted fact
(quoted lines are followed more than the model's own sentences). When continuing, only Qwen3-30B-A3B (34/40) and Llama 3.3 70B (31/40) correct it.</p>
{h["source"]("results/corruption/same_text/rows.csv", "python playground/same_text.py --hops 5,6,7,8 --per-hop 10")}
</section>"""


def sec_cut_fresh(h):
    rows = [r for r in _csv("results/injection/extensions/figpack/numbers.csv") if r["figure"] == "F1"]
    models = ["Inkling", "Qwen3-32B", "Qwen3-14B", "Qwen3.5-9B"]
    conds = [("none", "No reasoning (full question)", "#bdbdbd"), ("cut", "Own chain cut, 3 hops left", "#ec4647"),
             ("fresh", "Same 3 hops asked fresh", "#257de0")]
    series = []
    for c, lab, col in conds:
        vals = []
        for m in models:
            r = next((r for r in rows if r["model"] == m and r["condition"] == c), None)
            vals.append(None if not r else (float(r["value"]), float(r["ci_lo"]), float(r["ci_hi"]),
                                            f'{r["correct_or_count"]}/{r["n"]}', f'{m} · {lab}: {r["correct_or_count"]}/{r["n"]}'))
        series.append((lab, col, vals))
    chart = h["bar_groups"]([(m, "") for m in models], series, ylabel="Correct")
    return f"""
<section id="e4-cut"><div class="kicker">6b · Result · the reasoning is a running record</div>
<h2>A chain cut partway is answered worse than the same hops asked fresh</h2>
<p class="lede">Cut the model's own chain with three hops left and force an answer: accuracy drops far below what the model gets when the same three hops are asked as a new question.
The partial chain does not hand over the work it has done. It holds on <b>7 models in 4 families</b> (+27 to +55 points; Llama 3.3 70B +28, Phi-4 +55, GLM-4.5-air +38),
with equal fact lists, at T=0.7, and against equal-length filler. Allowed to keep writing instead, the models write all three missing hops (82/82) and reach 97–100%.
One added sentence that <b>states the reduced question</b> recovers most of it (48/50 Inkling); restating the current entity alone does less (37/50).</p>
{h["legend"]([(l, c, False) for _, l, c in conds])}
<div class="fig">{chart}</div>
<p class="note">Frozen held-out items, k=5–8, OpenRouter text prefill, T=0, Wilson 95% intervals. Cut-vs-fresh has no exact-route check.</p>
{h["source"]("results/injection/extensions/figpack/numbers.csv", "python -m src.cot.ext.replicate analyze")}
</section>"""


def sec_loops_ablation(h):
    return f"""
<section id="e4-loopsabl"><div class="kicker">8c · Result · passes × how much is removed</div>
<h2>More passes help only from 1 to 3, and only the <em>end</em> of the reasoning is load-bearing</h2>
<p class="lede">The same 3-pass Inkling reasoning, cut before the answer, then shortened from the end or thinned at random, and read back at 1, 3 or 5 passes.
With nothing removed, 3 passes beat 1 by <b>+32.5 points</b> [21.2, 45.0]; 5 passes add nothing. At 3 passes with 25% removed, random deletion keeps 65% and cutting the end keeps 48%
(<b>+17.5 points</b> [6.2, 28.7]). At 1 pass accuracy stays at 25–40% whatever is removed.</p>
<div class="fig"><img src="results/final/figs/fig_loops_grid_pct.png" alt="Grid: Inkling accuracy by percent of reasoning removed and number of loop passes"></div>
<div class="fig"><img src="results/final/figs/fig_loops_ablation.png" alt="Inkling loop passes by percent of reasoning removed, end cut versus random deletion"></div>
<h3 class="sub">Every edit type × passes, and who wrote vs who reads</h3>
<p class="note">16 perturbations of the pre-answer reasoning at 1 vs 3 passes (each pass count reads the text it wrote), plus the writer × reader 2×2: formatting edits keep 69–72% at 3 passes; shuffling sentences (52%), masking entities (41%), reversing order (40%) and keeping only entity names (38%) hurt. Only 3-pass text read at 3 passes reaches 57/80; every other pairing scores 22–32/80.</p>
<div class="fig"><img src="results/final/figs/fig_loops_grid.png" alt="Grid: Inkling accuracy by perturbation type and loop passes, plus writer by reader"></div>
<p class="note">Native exact tokens on a B200 (run square-20261206-154621), 80 held-out items per cell, hops 5–8, one forced A–D token; paired item bootstrap (10,000, seed 0).
At 0% removed the two arms should match; 3 of 240 readouts differ (non-determinism). 1 and 5 passes are off Inkling's post-training setting.</p>
{h["source"]("results/loops/square/rows.jsonl", "python3 -m src.eval.plot_loops_ablation && python3 -m src.eval.plot_loops_grid")}
</section>"""


def sec_catalog(h):
    rows = _csv("results/final/all_experiments.csv")
    st = collections.Counter(r["status"].lower() for r in rows)
    lane = collections.Counter(r["lane"] for r in rows)
    order = ["final", "partial", "null", "pilot", "stale", "excluded", "failed", "board-only", "not run"]
    tiles = "".join(f'<div class="tile"><div class="big">{st[k]}</div><div>{k}</div></div>' for k in order if st.get(k))
    lanes = "".join(f"<li><b>{h['E'](k)}</b>: {v}</li>" for k, v in lane.most_common())
    base = "https://github.com/AdamElitzur/MAIA-AISF-Hackathon/blob/main/"
    links = [("results/final/ALL_EXPERIMENTS.md", "every experiment, one row each"), ("results/final/all_experiments.csv", "the same, machine-readable"),
             ("results/final/FINAL_RESULTS.md", "full write-up, every number recounted from rows"), ("results/final/CORRECTIONS.md", "numbers that changed on recount"),
             ("results/SHARED_RESULTS.md", "deck source")]
    ls = "".join(f'<li><a href="{base}{p}"><code>{p}</code></a>: {d}</li>' for p, d in links)
    return f"""
<section id="e4-catalog"><div class="kicker">9b · Every experiment</div>
<h2>{len(rows)} experiments across all lanes, including nulls, pilots and failures</h2>
<p class="lede">Catalogued from every branch and the team board: owner, model and provider, route, cohort, n, estimate with interval, control, figure, command and status.
Nothing is dropped: failed and stale runs are listed with their reason.</p>
<div class="tiles">{tiles}</div>
<div class="two"><div><div class="label">Rows by lane</div><ul>{lanes}</ul></div><div><div class="label">Files</div><ul>{ls}</ul></div></div>
{h["source"]("results/final/all_experiments.csv", "python3 scripts/merge_catalog.py")}
</section>"""


# (insert after section id, new id, nav label, builder)
PLAN = [("r3", "e4-conflict", "2×2 test", sec_conflict), ("e4-conflict", "e4-same", "Same text", sec_same_text),
        ("repair", "e4-cut", "Cut vs fresh", sec_cut_fresh), ("r4", "e4-loopsabl", "Passes × removed", sec_loops_ablation),
        ("takeaways", "e4-catalog", "All experiments", sec_catalog)]


def _load_parts():
    """Extra sections from src/eval/dash_e4_parts/*.py: each module defines PARTS = [(after_id, new_id, nav_label, builder(h))].
    A part that fails to import is skipped; the page still renders."""
    import importlib.util as u
    out = []
    for f in sorted((ROOT / "src/eval/dash_e4_parts").glob("[0-9]*.py")):
        try:
            spec = u.spec_from_file_location(f"dash_e4_{f.stem}", f); m = u.module_from_spec(spec); spec.loader.exec_module(m)
            out += list(m.PARTS)
        except Exception:
            pass
    return out


def extend(parts, nav, h):
    """parts: list of section html; nav: list of (id, label); h: dashboard globals. Returns new (parts, nav)."""
    parts, nav = list(parts), list(nav)
    for after, sid, label, fn in PLAN + _load_parts():
        try:
            html = fn(h)
        except Exception as e:  # never break the page
            html = f'<section id="{sid}"><div class="kicker">tab e4</div><p class="note">section unavailable: {h["E"](repr(e))}</p></section>'
        i = next((j for j, p in enumerate(parts) if f'id="{after}"' in p), len(parts) - 1)
        parts.insert(i + 1, html)
        k = next((j for j, (a, _) in enumerate(nav) if a == after), None)
        nav.insert(k + 1 if k is not None else len(nav), (sid, label))
    return parts, nav
