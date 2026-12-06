"""Merge results/final/0[1-4]_*.md into results/final/FINAL_RESULTS.md.

    python3 scripts/merge_final.py
Header and key idea come from results/SHARED_RESULTS.md; corrections from results/final/CORRECTIONS.md.
"""
import pathlib, re
R = pathlib.Path("results")
shared = (R / "SHARED_RESULTS.md").read_text()
def section(md, title):
    i = md.index(title); j = md.find("\n## ", i + 1)
    return md[i:j if j > 0 else None].strip()
key = section(shared, "## Key idea")
one = section(shared, "## The result in one sentence")
parts = sorted((R / "final").glob("0[1-4]_*.md"))
toc, body = [], []
for p in parts:
    t = p.read_text().strip()
    h = re.match(r"#\s+(.*)", t).group(1)
    anchor = re.sub(r"[^a-z0-9 -]", "", h.lower()).replace(" ", "-")
    toc.append(f"- [{h}](#{anchor}) (`{p.name}`)")
    body.append(t)
corr = (R / "final" / "CORRECTIONS.md").read_text().strip()
out = ["# Final results: \"models read the last thing they wrote\"", "",
       "MAIA-AISF hackathon, 6 Dec 2026. This merges four section drafts written from committed rows and shards, then cross-checked against `results/SHARED_RESULTS.md`, which remains the deck source. Routes and cohorts are never pooled. Where a section and the shared page disagree, the **Corrections** table below gives the number to use.", "",
       one.replace("## The result in one sentence", "## The result in one sentence"), "", key, "", "## Contents", *toc,
       "- [Corrections and cross-section consistency](#corrections-and-cross-section-consistency)", "", "---", ""]
out += [b + "\n\n---\n" for b in body]
out += [corr, ""]
(R / "final" / "FINAL_RESULTS.md").write_text("\n".join(out))
print("wrote results/final/FINAL_RESULTS.md", sum(len(x) for x in out), "chars")
