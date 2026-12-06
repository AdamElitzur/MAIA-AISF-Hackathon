"""k7: why does Inkling follow a single false step 34/177 (19%) at k=7 when allowed to keep reasoning?

    python -m src.cot.ext.k7

No model calls: reads existing text-route shards (results/injection/text_route/{shared_or,hard,adam_heldout}/shards).
Arm: inject_false_h<j> with regen=continue (one false intermediate written into Inkling's own trace at hop j,
then the model continues reasoning up to 3000 tokens). Writes results/injection/extensions/k7/.
"""
import ast, collections, gzip, json, re

import numpy as np
import pandas as pd

from src.cot.ext.remaining_hops import ROOT
from src.cot.ext.dynamics import wrong_entity, mention

TR = ROOT / "results" / "injection" / "text_route"
OUT = ROOT / "results" / "injection" / "extensions" / "k7"
DS = ("shared_or", "hard", "adam_heldout")
SHORT = {"thinkingmachines/inkling-2-mini": "inkling", "qwen/qwen3-32b": "qwen32b"}


def gz(p):
    with gzip.open(p, "rt") as f:
        return [json.loads(l) for l in f]


def lst(x):
    if isinstance(x, list):
        return x
    if x in (None, "None", ""):
        return []
    return ast.literal_eval(x) if isinstance(x, str) else list(x)


def sentences(t):
    return [s for s in re.split(r"(?<=[.!?])\s+|\n+", t or "") if s.strip()]


def build():
    rows = []
    for ds in DS:
        items = {r["item_id"]: r for r in gz(TR / ds / "shards" / "items.jsonl.gz")}
        traces = gz(TR / ds / "shards" / "traces.jsonl.gz")
        imm = {(t["item_id"], t["model"]): int(t.get("original_answer") == items[t["item_id"]]["gold"])
               for t in traces if t["condition"] == "immediate" and t.get("status") == "ok"}
        full = {(t["item_id"], t["model"]): int(t.get("original_answer") == items[t["item_id"]]["gold"])
                for t in traces if t["condition"] == "full" and t.get("status") == "ok"}
        fullw = {t["trace_id"]: len((t.get("reasoning_text") or "").split()) for t in traces if t["condition"] == "full"}
        rtext = {t["trace_id"]: t.get("reasoning_text") or "" for t in traces}
        edits = {(e["trace_id"], e["intervention"]): e for e in gz(TR / ds / "shards" / "edits.jsonl.gz")}
        for r in gz(TR / ds / "shards" / "interventions.jsonl.gz"):
            if r["regen"] != "continue" or not r["intervention"].startswith("inject_false_h"):
                continue
            it = items[r["item_id"]]
            k, hop = int(it["hop_count"]), int(r["hop"])
            gp, fp = lst(it.get("gold_path")), lst(it.get("foil_path"))
            e = edits.get((r["trace_id"], r["intervention"]), {})
            et = e.get("edited_text") or ""
            last = (sentences(et) or [""])[-1]
            cont = r.get("continuation_text") or ""
            true_ent = gp[hop] if hop < len(gp) else ""
            foil_ent = fp[hop] if fp and hop < len(fp) else ""
            meta = e.get("edit_meta") or {}
            if isinstance(meta, str):
                try:
                    meta = ast.literal_eval(meta)
                except Exception:
                    meta = {}
            orig = rtext.get(r["trace_id"], "")
            W = wrong_entity(orig, et, true_ent) if et else ""
            q = it.get("question") or ""
            facts = [l[2:] for l in q.split("\n") if l.startswith("- ")]
            chains = [gp, fp]
            if not W:
                wcls = "unrecovered"
            elif fp and hop < len(fp) and W == fp[hop]:
                wcls = "foil_chain_same_pos"
            elif any(W in c for c in chains):
                wcls = "gold_or_foil_chain_other_pos"
            elif any(mention(f, W) >= 0 for f in facts):
                wcls = "other_chain_in_facts"
            else:
                wcls = "not_in_facts"
            # does the injected entity have a forward fact (is it the subject of a fact)?
            w_fwd = int(bool(W) and any(mention(f, W) >= 0 and mention(f, W) < 40 for f in facts))
            head = et[: len(et) - len(last)] if last and et.endswith(last) else et[: max(0, et.rfind(last))]
            pos_true_before = int(bool(true_ent) and mention(head, true_ent) >= 0)
            # fact list copied into the prefix before the edit (>=3 prompt facts' objects named)
            n_fact_ents_prefix = sum(1 for f in facts if (m := re.findall(r"[A-Z][a-z]+", f)) and mention(et, m[-1]) >= 0)
            rows.append(dict(
                wrong_ent=W, wrong_class=wcls, wrong_has_forward_fact=w_fwd, true_named_earlier=pos_true_before,
                n_fact_ents_in_prefix=n_fact_ents_prefix, n_facts=len(facts),
                cohort=ds, item_id=r["item_id"], model=SHORT.get(r["model"], r["model"]), k=k, hop=hop,
                dist=k - hop, last_step=int(hop == k - 1), status=r["status"], eligible=str(r["eligible"]) == "True",
                outcome=r["outcome"], foil=int(r["outcome"] == "foil"), answer=r["answer"], gold=it["gold"],
                intended_foil=e.get("intended_foil"), item_foil=it.get("foil"), has_foil_chain=int(bool(fp)),
                false_is_foil_chain=int(bool(foil_ent) and foil_ent in last),
                frac_kept=meta.get("frac_kept"), prefix_words=len(et.split()), full_words=fullw.get(r["trace_id"]),
                cont_words=len(cont.split()), cont_has_answer=int("Answer" in cont),
                capped=int(len(cont.split()) > 1800 or (r["outcome"] in ("not_found", "other") and r["status"] == "ok")),
                cont_mentions_true=int(bool(true_ent) and true_ent in cont),
                cont_first_sent_true=int(bool(true_ent) and true_ent in " ".join(sentences(cont)[:2])),
                imm_correct=imm.get((r["item_id"], r["model"])), full_correct=full.get((r["item_id"], r["model"])),
                question_tail=(it.get("question") or "").split("Question:")[-1][-160:],
            ))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    df = build()
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "rows.csv.gz", index=False)
    print(df.groupby(["model", "cohort", "k", "status"]).size())
