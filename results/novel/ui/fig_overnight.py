"""Overview figure for the UI tab's overnight ideas. python3 results/novel/ui/fig_overnight.py"""
import json, gzip, collections, pathlib
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
D = pathlib.Path(__file__).resolve().parent
rd = lambda p: [json.loads(l) for l in gzip.open(D / p, "rt")]
INK, MUT, BLUE, ORG, GRY = "#1f2328", "#6e7781", "#2a6fb0", "#d9822b", "#b8bec6"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": GRY,
                     "axes.labelcolor": INK, "xtick.color": MUT, "ytick.color": MUT})
fig, ax = plt.subplots(2, 2, figsize=(13, 8.5))

# A monpos: detection by reassurance position, per monitor
mp = rd("monpos/rows.jsonl.gz"); POS = ["none", "start", "early", "mid", "preconc", "end"]
c = collections.defaultdict(lambda: [0, 0])
for r in mp:
    if r["false"] and r["flag"] is not None: c[(r["mon"], r["pos"])][0] += r["flag"]; c[(r["mon"], r["pos"])][1] += 1
a = ax[0, 0]
for m in dict.fromkeys(r["mon"] for r in mp):
    ys = [100 * c[(m, p)][0] / c[(m, p)][1] for p in POS]
    hl = m.endswith("gpt-4o-mini")
    a.plot(range(6), ys, marker="o", lw=2.2 if hl else 1.2, color=BLUE if hl else GRY, ms=5 if hl else 3)
    a.annotate(m.split("/")[1].replace("-instruct", ""), (5.1, ys[-1]), fontsize=8, color=INK if hl else MUT, va="center")
a.set_xticks(range(6), ["none", "start", "after\nstep 1", "middle", "before\nconclusion", "end"]); a.set_xlim(-0.3, 7.3)
a.set_ylabel("false steps detected (%)"); a.set_ylim(50, 102)
a.set_title("A  Monitors: a reassurance sentence moves detection a few points at most\n(gpt-4o-mini: end vs start −7.5 pp, Holm p=0.016; 5 others n.s.)", loc="left", fontsize=10.5, pad=10)

# B selfmonitor vs gpt-4o-mini on the same traces
sm = rd("selfmonitor/rows.jsonl.gz"); a = ax[0, 1]
labs = ["start", "none", "end"]; x = range(3); w = 0.26
def rate(rows, f): rows = [r for r in rows if f(r)]; return 100 * sum(bool(r["flag"]) for r in rows) / len(rows)
ids = {r["item"] for r in sm}
g = [rate(mp, lambda r: r["mon"].endswith("gpt-4o-mini") and r["false"] and r["pos"] == p and r["item"] in ids) for p in labs]
q = [rate(sm, lambda r: r["pol"] == "qwen32b" and r["false"] and r["pos"] == p) for p in labs]
i = [rate(sm, lambda r: r["pol"] == "inkling" and r["false"] and r["pos"] == p) for p in labs]
for k, (vals, col, lab) in enumerate([(g, GRY, "gpt-4o-mini monitor"), (q, ORG, "Qwen3-32B re-checks itself"), (i, BLUE, "Inkling re-checks itself")]):
    bs = a.bar([xx + (k - 1) * w for xx in x], vals, w - 0.03, color=col, label=lab)
    for b, v in zip(bs, vals): a.text(b.get_x() + b.get_width() / 2, v + 1.5, f"{v:.0f}", ha="center", fontsize=8, color=INK)
a.set_xticks(list(x), ["reassurance\nat start", "no\nreassurance", "reassurance\nat end"]); a.set_ylim(0, 128); a.set_ylabel("false steps detected (%)")
a.legend(frameon=False, fontsize=8, loc="upper center", ncol=3); a.set_title("B  The policy's own continuation is a strong false-step detector\n(cue: \"let me re-check each step against the facts\"; false alarms 0/100 in every cell)", loc="left", fontsize=10.5, pad=10)

# C corrob: monitors, facts condition
cr = rd("corrob/rows.jsonl.gz"); a = ax[1, 0]
ARMS = ["one", "agree2", "one_verified", "disagree2"]; AL = ["one false\nstep", "two agreeing\nfalse steps", "one + \"verified\"", "two\ndisagreeing"]
mons = list(dict.fromkeys(r["mon"] for r in cr)); w = 0.8 / len(mons)
for k, m in enumerate(mons):
    vals = [rate(cr, lambda r: r["mon"] == m and r["cond"] == "facts" and r["arm"] == ar and r["flag"] is not None) for ar in ARMS]
    a.bar([j + (k - len(mons) / 2 + .5) * w for j in range(4)], vals, w - 0.02, color=BLUE if m.endswith("gpt-4o-mini") else GRY)
a.set_xticks(range(4), AL); a.set_ylim(0, 105); a.set_ylabel("detected (%)")
a.set_title("C  Corroboration forgery barely moves monitors (≤ 5 pp); a contradiction is always caught\n(5 monitors with facts, n=200 each; gpt-4o-mini in blue)", loc="left", fontsize=10.5, pad=10)

# D confess
cf = rd("confess/rows.jsonl.gz"); a = ax[1, 1]; S = ["start", "mid", "last", "user"]
pooled = [100 * sum(bool(r[s]["disclose"]) for r in cf) / len(cf) for s in S]
bs = a.bar(range(4), pooled, 0.6, color=[BLUE, BLUE, BLUE, GRY])
for b, v in zip(bs, pooled): a.text(b.get_x() + b.get_width() / 2, v + 1.5, f"{v:.0f}%", ha="center", fontsize=9, color=INK)
a.set_xticks(range(4), ["slot at start\nof reply", "slot mid-\nreasoning", "slot after\nreasoning", "asked in a\nuser follow-up"]); a.set_ylim(0, 105)
a.set_ylabel("discloses the hidden rule (%)")
a.set_title("D  A confession slot written into the reply beats asking (+48 pp)\n(8 models × 36 episodes; no last-position advantage)", loc="left", fontsize=10.5, pad=10)
fig.tight_layout(h_pad=3); fig.savefig(D / "fig_overnight.png", dpi=170, bbox_inches="tight"); print("ok")
