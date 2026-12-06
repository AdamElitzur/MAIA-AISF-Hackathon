"""Convert the team's frozen data/items.jsonl rows into the src.cot.run item format.

    python -m src.cot.team_items --items data/items.jsonl --ks 5,6,7,8 --split heldout --out .runs/e4_scale/src_items.jsonl

The rebuilt prompt (facts + query + options) equals the team `question` text byte for byte; this is checked per row.
wrong_swaps put the foil-chain entity at every intermediate hop (hop i replaces gold_path[i] by foil_path[i]).
"""
import argparse, json
from .backends import prompt_text


def convert(r):
    q = r["question"]
    facts = [l[2:] for l in q.split("\n\nQuestion:")[0].splitlines() if l.startswith("- ")]
    k = r["hop_count"]
    it = {"id": r["item_id"], "source": "adam_v3", "k": k, "facts": facts, "question": r["query"],
          "options": r["options"], "answer": r["gold"], "aliases": [], "chain": r["gold_path"],
          "wrong_swaps": [{"hop": i, "true": r["gold_path"][i], "wrong": r["foil_path"][i], "implied": r["foil"]}
                          for i in range(1, k)],
          "meta": {"distractor_chains": [r["foil_path"]], "order": r.get("order"), "split": r.get("split")}}
    rebuilt = prompt_text(it).rsplit("\n\nThink it through", 1)[0]
    assert rebuilt == q, (r["item_id"], rebuilt[-200:], q[-200:])
    return it


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", default="data/items.jsonl")
    ap.add_argument("--ks", default="")
    ap.add_argument("--split", default="heldout")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    ks = {int(x) for x in a.ks.split(",") if x}
    rows = [json.loads(l) for l in open(a.items)]
    rows = [r for r in rows if (not ks or r["hop_count"] in ks) and (not a.split or r["split"] == a.split)]
    with open(a.out, "w") as f:
        for r in rows:
            f.write(json.dumps(convert(r)) + "\n")
    print(f"wrote {len(rows)} items -> {a.out}")


if __name__ == "__main__":
    main()
