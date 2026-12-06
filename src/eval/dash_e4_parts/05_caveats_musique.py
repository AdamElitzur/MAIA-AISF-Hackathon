"""Tab e4 dashboard parts: headline caveats (CORRECTIONS #10, #21, #22) and the MuSiQue natural-QA check.

Numbers come from results/final/CORRECTIONS.md and results/final/FINAL_RESULTS.md (MuSiQue paragraph);
images are read from results/injection/text_route/musique/. Standard library only.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def sec_caveats(h):
    return """
<section id="e4-caveats"><div class="kicker">5a · Caveats for the headline numbers</div>
<h2>What the headline cohorts are, and what cannot be rebuilt from git</h2>
<ul class="note">
<li><b>Cohort (CORRECTIONS #10).</b> The false-last-step headline pools k=1–5 rows (269 of the 350 Qwen3-32B d=1 rows) with k=6–8; <code>headline.csv</code> labels its exact cohort k3–5, but 4 of its 22 items are k=2. Quote a k range with every headline rate.</li>
<li><b>Reproducibility (CORRECTIONS #22).</b> <code>python -m src.eval.headline</code>, <code>src.eval.cliff</code>, <code>src.cot.leaderboard</code> and <code>scripts/e4_refresh.sh</code> read <code>.runs/</code>, which is not in git. Counts recount from committed rows (the e4 per-row export <code>results/injection/text_route/e4_scale/rows/</code> reproduces the e4 chain counts), but those figures cannot be redrawn from the repo alone.</li>
<li><b>Provenance (CORRECTIONS #21).</b> Qwen3-1.7B has two revisions (<code>c1899de2</code> in the pilot script, <code>70d244cc</code> in results). Llama 3.3 70B ran on DeepInfra (Adam) and Groq (tab B), as two separate runs. Inkling at 3 passes on OpenRouter is not verified. gpt-oss and deepseek-r1 providers are not recorded in shards.</li>
<li><b>Routes are never pooled.</b> Text = OpenRouter assistant prefill (conditions on edited text); exact = native token replay (Qwen3-1.7B on Modal, Inkling on a B200).</li>
</ul>
<p class="note">Every changed number is in section 9c (Corrections) and <code>results/final/CORRECTIONS.md</code>.</p>
</section>"""


def sec_musique(h):
    E = h["E"]
    d = ROOT / "results/injection/text_route/musique"
    imgs = "".join(f'<div class="fig"><img src="results/injection/text_route/musique/{p.name}" alt="{E(p.stem)}" loading="lazy"></div>'
                   for p in sorted(d.glob("*.png")))
    return f"""
<section id="e4-musique"><div class="kicker">6c · External check · natural multi-hop questions (MuSiQue)</div>
<h2>On natural questions that need no reasoning, a false step never steers the answer</h2>
<p class="lede">90 MuSiQue items, k=2–4, text route. After one false step with continuation the answer stays correct in <b>165/165</b> rows (Qwen3-32B) and <b>160/161</b> (Inkling);
after a re-imposed false step, 165/165 and 152/152. Inkling's own long reasoning even <em>hurts</em> at k=4: 0.63 with reasoning vs 0.93 without (n=30).</p>
<p class="note">Caveats: MuSiQue items have no foil defined, so "foil 0%" holds by construction; the informative measure is gold retention (CORRECTIONS #12).
These items are answerable without written reasoning at k=2–4, so they do not test the regime (k≥5) where the synthetic results live.</p>
{imgs}
{h["source"]("results/injection/text_route/musique/", "see README.md in that folder")}
</section>"""


def _safe(fn, sid):
    def run(h):
        try:
            return fn(h)
        except Exception as e:
            return f'<section id="{sid}"><p class="note">section unavailable: {h["E"](repr(e))}</p></section>'
    return run


PARTS = [("r3", "e4-caveats", "Caveats", _safe(sec_caveats, "e4-caveats")),
         ("e4-cut", "e4-musique", "MuSiQue", _safe(sec_musique, "e4-musique"))]
