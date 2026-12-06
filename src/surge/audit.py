"""Independent recompute of headline Fig1 text-route counts. python src/surge/audit.py"""
import json, collections
R=".runs/"
def L(p): return [json.loads(l) for l in open(p)]
cnt=collections.defaultdict(collections.Counter); items=collections.defaultdict(set)
for c in ["adam_heldout_pre","hard_pre","shared_or_pre"]:
    k={i["id"]:i["k"] for i in L(R+c+"/items.jsonl")}
    for r in L(R+c+"/interventions.jsonl"):
        if r["op"] not in("false_pre","true_pre"): continue
        m="Q32" if "qwen3-32b" in r["model"] else ("INK" if "inkling" in r["model"] else r["model"])
        arm="true" if r["op"]=="true_pre" else ("d1" if k[r["item_id"]]-r["hop"]==1 else "d2+")
        key=(m,arm); o=r["outcome"]
        if o in("parse_fail","not_found") or r.get("error"): cnt[key]["excl"]+=1; continue
        cnt[key]["n"]+=1; cnt[key]["fol"]+=(o=="followed"); items[key].add((c,r["item_id"]))
        cnt[key]["outcomes_"+o]+=1
for key in sorted(cnt): print(key,dict(cnt[key]),"items",len(items[key]))
