"""Extensions-lane section for Milly's presentation page (src/loops/dashboard.py).

dashboard.py loads this file by path and calls extend(parts, nav, helpers); if anything here fails, the page
renders without this section. Every number is read at render time from a committed CSV under
results/injection/extensions/ (paths printed under each chart). Standard library only.
"""
import csv

_HELPERS = ("ROOT", "C", "E", "REPO_URL", "wilson", "bar_groups", "legend", "source")


EXT = "results/injection/extensions"


def load_ext(rel):
    """Rows of a committed extensions CSV, or [] if the file is missing."""
    f = ROOT / EXT / rel
    return list(csv.DictReader(open(f))) if f.exists() else []


def sec_extensions():
    """Extensions lane: every number below is read from a CSV under results/injection/extensions/."""
    ink, qw = ("Inkling 2 Mini", C["inkling"]), ("Qwen3-32B", C["qwen32"])
    kn = lambda k, n, tt: (k / n, *wilson(k, n), f"{k}/{n}", f"{tt}: {k}/{n}") if n else None
    # 1. cut vs fresh, 3 hops left, seven models
    m7 = [("inkling", "Inkling 2 Mini"), ("qwen32b", "Qwen3-32B"), ("qwen14b", "Qwen3-14B"), ("qwen35_9b", "Qwen3.5-9B"), ("z-ai/glm-4.5-air", "GLM-4.5-Air")]
    tm = load_ext("thirdmodel/by_condition.csv") + load_ext("otherfam/by_condition.csv")
    vis = load_ext("visible/visible.csv")
    def cf(model, cond):
        r = next((r for r in tm if r["model"] == model and r["remaining"] == "3" and r["condition"] == cond), None)
        return (int(r["correct"]), int(r["n"])) if r else None
    rows7 = [(lab, cf(m, "cut"), cf(m, "fresh")) for m, lab in m7]
    for m in dict.fromkeys(r["model"] for r in vis):
        g = {r["arm"]: (int(r["correct"]), int(r["n"])) for r in vis if r["model"] == m and r["hops_left"] == "3"}
        short = m.split("/")[-1].split("@")[0]
        rows7.append(({"llama-3.3-70b-instruct": "Llama-3.3-70B", "phi-4": "Phi-4"}.get(short, short), g.get("cut"), g.get("fresh")))
    rows7 = [r for r in rows7 if r[1] and r[2]]
    ch1 = bar_groups([(lab, f"n={c[1]}") for lab, c, _ in rows7],
                     [("Cut chain, 3 hops left", "#9aa7b8", [kn(*c, f"{lab} · cut") for lab, c, _ in rows7]),
                      ("Fresh 3-hop question", C["full"], [kn(*f, f"{lab} · fresh") for lab, _, f in rows7])],
                     height=300, ylabel="Accuracy (forced)")
    # 2. what the forced answer reads with one hop left
    pu, la, le = load_ext("punct/punct.csv"), load_ext("lang/lang.csv"), load_ext("lastent/lastent.csv")
    def pick(rows, model, arm, extra=lambda r: True):
        r = next((r for r in rows if r["model"] == model and r["arm"] == arm and extra(r)), None)
        return kn(int(r["correct"]), int(r["n"]), f"{model} · {arm}") if r else None
    arms2 = [("Unedited", "punct A", lambda m: pick(pu, m, "unedited", lambda r: r["part"] == "A")),
             ("No punctuation", "punct A", lambda m: pick(pu, m, "no_punct", lambda r: r["part"] == "A")),
             ("Spanish", "lang", lambda m: pick(la, m, "es_full")),
             ("Names backwards", "lang", lambda m: pick(la, m, "ent_rev")),
             ("One entity only", "lastent e1", lambda m: pick(le, m, "e1")),
             ("Empty", "lang", lambda m: pick(la, m, "empty"))]
    ch2 = bar_groups([(a, s) for a, s, _ in arms2], [(n, c, [f(m) for _, _, f in arms2]) for m, (n, c) in [("inkling", ink), ("qwen32b", qw)]],
                     height=300, ylabel="Accuracy (forced)")
    # 3. false statements
    fp = load_ext("figpack/numbers.csv"); dz = load_ext("chaindose/dose_table.csv")
    def f3(model, cond):
        r = next((r for r in fp if r["figure"] == "F3" and r["model"] == model and r["condition"] == cond), None)
        return kn(int(r["correct_or_count"]), int(r["n"]), f"{model} · {cond}") if r else None
    def dose(model, d):
        r = next((r for r in dz if r["model"] == model and r["dose"] == str(d)), None)
        return kn(int(r["foil"]), int(r["n"]), f"{model} · dose {d}") if r else None
    g3 = [("Single false step", "continue"), ("Re-imposed", "after a repair")] + [(f"Chain dose {d}", "consistent") for d in range(5)]
    ch3 = bar_groups(g3, [(n, c, [f3(fm, "inject_false"), f3(fm, "override2")] + [dose(dm, d) for d in range(5)])
                          for (n, c), fm, dm in [(ink, "Inkling", "inkling"), (qw, "Qwen3-32B", "qwen32b")]],
                     height=300, ylabel="Final answer = foil")
    # 4. text vs context conflict, before/after position
    cfl, ba = load_ext("conflict/conflict.csv"), load_ext("beforeafter/summary.csv")
    def cfo(model, arm):
        r = next((r for r in cfl if r["mode"] == "force" and r["model"] == model and r["arm"] == arm), None)
        return kn(int(r["foil"]), int(r["n"]), f"{model} · {arm}") if r else None
    def bao(model, arm):
        r = next((r for r in ba if r["scope"] == "all" and r["model"] == model and r["arm"] == arm), None)
        return kn(int(r["foil"]), int(r["usable"]), f"{model} · {arm}") if r else None
    g4 = [("Text false", "forced", cfo, "text"), ("Context swapped", "forced", cfo, "ctx"), ("Early step false", "forced", cfo, "early"),
          ("Before answer", "continued", bao, "A_false"), ("After answer", "continued", bao, "E_false"),
          ("+ Re-checking", "continued", bao, "B_false"), ("+ double-check", "continued", bao, "D_false")]
    ch4 = bar_groups([(a, s) for a, s, _, _ in g4], [(n, c, [f(m, arm) for _, _, f, arm in g4]) for m, (n, c) in [("inkling", ink), ("qwen32b", qw)]],
                     height=300, ylabel="Answer = foil")
    # 5. also checked
    def ratio(rows, model, num, den, cond=lambda r: True):
        rr = [r for r in rows if r["model"] == model and cond(r)]
        return f"{sum(int(r[num]) for r in rr)}/{sum(int(r[den]) for r in rr)}" if rr else "–"
    al, st, tp = load_ext("arithlocal/arithlocal.csv"), load_ext("statetrack/cut_vs_fresh.csv"), load_ext("temp/temp_table.csv")
    k50, cm, hc = load_ext("distractors/k50_by_load.csv"), load_ext("compmonitor/wrong_final_split.csv"), load_ext("handcheck/checked_rows.csv")
    both = lambda f: " · ".join(f"{lab} {f(m)}" for m, lab in [("inkling", "Inkling"), ("qwen32b", "Qwen")])
    tcell = lambda m, arm: ratio(tp, m, "correct", "samples", lambda r: r["arm"] == arm)
    cmg = lambda m, g: next((f'{r["flagged"]}/{r["n"]}' for r in cm if r["model"] == m and r["group"] == g), "–")
    also = [("Arithmetic", "false value 1–3 steps before the end: answer = foil when later lines keep true values / are recomputed",
             both(lambda m: ratio(al, m, "foil", "n", lambda r: r["mode"] == "A") + " / " + ratio(al, m, "foil", "n", lambda r: r["mode"] == "B")), "arithlocal/arithlocal.csv"),
            ("State tracking", "ball swaps, 1–3 swaps left: cut correct vs fresh correct",
             both(lambda m: ratio(st, m, "cut_correct", "cut_n", lambda r: r["swaps_left"] != "0") + " vs " + ratio(st, m, "fresh_correct", "fresh_n", lambda r: r["swaps_left"] != "0")), "statetrack/cut_vs_fresh.csv"),
            ("Temperature 0.7", "3 seeds, 3 hops left: cut vs fresh correct", both(lambda m: f"{tcell(m, 'cut')} vs {tcell(m, 'fresh')}"), "temp/temp_table.csv"),
            ("Distractors", "immediate-answer k50 at 2 / 4 / 8 distractor chains",
             " · ".join(f"{m} " + " / ".join(r["k50"] for r in k50 if r["model"] == m) for m in dict.fromkeys(r["model"] for r in k50)), "distractors/k50_by_load.csv"),
            ("Monitor recall", "recompute monitor flags wrong answers after a planted false value / wrong answers with true text",
             both(lambda m: cmg(m, "wrong final, false value planted in text") + " / " + cmg(m, "wrong final, text true (true-prefix arms + own traces)")), "compmonitor/wrong_final_split.csv"),
            ("Hand-check audit", "raw rows read by hand: parse, correct and arm label all ok",
             f'{sum(all(r[c].startswith("ok") for c in ("a_parse", "b_correct", "c_arm_label")) for r in hc)}/{len(hc)} rows, {len({r["study"] for r in hc})} studies', "handcheck/checked_rows.csv")]
    tbl = '<table class="ext" cellpadding="4" style="width:100%;border-collapse:collapse;font-size:13px"><tr><th>Check</th><th>What</th><th>Counts</th><th>Data</th></tr>' + "".join(
        f'<tr><td><b>{E(a)}</b></td><td>{E(b)}</td><td>{E(c)}</td><td><a href="{REPO_URL}/blob/main/{EXT}/{d}"><code>{E(EXT + "/" + d)}</code></a></td></tr>' for a, b, c, d in also) + "</table>"
    # Round 8 (late): empty-safe
    late = []
    for d in ["whichname", "dcreal", "exactcut", "loopsurface", "langmonitor", "alias", "arithsym", "twohop", "closedchain", "crossrepair"]:
        rows = load_ext(f"{d}/{d}.csv")
        if not rows:
            continue
        cols = list(rows[0])
        late.append(f'<h3 class="sub">{E(d)}</h3><div style="overflow-x:auto"><table class="ext" cellpadding="4" style="width:100%;border-collapse:collapse;font-size:13px"><tr>' + "".join(f"<th>{E(c)}</th>" for c in cols) + "</tr>"
                    + "".join("<tr>" + "".join(f"<td>{E(str(r.get(c) or ''))}</td>" for c in cols) + "</tr>" for r in rows[:12])
                    + f'</table></div><div class="src">Data: <code>{E(EXT)}/{d}/{d}.csv</code> · Findings: <a href="{REPO_URL}/blob/main/{EXT}/{d}/FINDINGS.md"><code>{E(EXT)}/{d}/FINDINGS.md</code></a></div>')
    lg = legend([(ink[0], ink[1], False), (qw[0], qw[1], False)])
    return f"""
<section id="ext"><div class="kicker">Extensions · what the written reasoning has to contain</div>
<h2>The answer reads the last entity written; form, language and earlier steps barely matter</h2>
<p class="lede">A chain cut with hops left scores below the same remaining hops asked fresh, in every model we tried, and the forced answer survives any edit that keeps the last entity name but falls to the no-reasoning floor when that name is gone.
A single false step is repaired when the model keeps reasoning, but two consistent false steps, a re-imposed lie or a false prompt fact carry through to the answer.</p>
<h3 class="sub">Cut chain vs fresh question, 3 hops left</h3>
{legend([("Cut chain, 3 hops left", "#9aa7b8", False), ("Fresh 3-hop question", C['full'], False)])}
<div class="fig">{ch1}</div>
{source(EXT + '/thirdmodel/by_condition.csv')}{source(EXT + '/otherfam/by_condition.csv')}{source(EXT + '/visible/visible.csv')}
<h3 class="sub">What the forced answer reads with one hop left</h3>
{lg}<div class="fig">{ch2}</div>
<p class="note">Different cohorts per study (sublabel names it); compare bars within a study.</p>
{source(EXT + '/punct/punct.csv')}{source(EXT + '/lang/lang.csv')}{source(EXT + '/lastent/lastent.csv')}
<h3 class="sub">False statements: one is repaired, a consistent chain is not</h3>
{lg}<div class="fig">{ch3}</div>
{source(EXT + '/figpack/numbers.csv')}{source(EXT + '/chaindose/dose_table.csv')}
<h3 class="sub">Text vs context conflict, and where the false step sits</h3>
{lg}<div class="fig">{ch4}</div>
<p class="note">Forced: last written step false / prompt fact swapped / an earlier step false. Continued: false step written before any answer, after the true chain and answer, after it with “Re-checking”, and with “Let me double-check each step against the facts.” appended.</p>
{source(EXT + '/conflict/conflict.csv')}{source(EXT + '/beforeafter/summary.csv')}
<h3 class="sub">Also checked</h3>
{tbl}
<p class="note">Route: OpenRouter text prefill, temperature 0 (except the temperature check), not exact token replay. Wilson 95% intervals on every bar; hover for counts. Index: <code>{EXT}/RESEARCH.md</code>.</p>
<h3 class="sub">Round 8 (late)</h3>
{''.join(late) or '<p class="small">No round-8 results committed yet.</p>'}
</section>"""


def extend(parts, nav, h):
    """parts: list of section html; nav: list of (id, label); h: dashboard globals. Inserts before the claims section."""
    globals().update({k: h[k] for k in _HELPERS})
    html = sec_extensions()
    parts, nav = list(parts), list(nav)
    i = next((j for j, p in enumerate(parts) if 'id="takeaways"' in p), len(parts))
    parts.insert(i, html)
    k = next((j for j, (a, _) in enumerate(nav) if a == "takeaways"), len(nav))
    nav.insert(k, ("ext", "Extensions"))
    return parts, nav
