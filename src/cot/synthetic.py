"""Synthetic k-hop questions with exact intermediate entities and exact 'followed' answers.

Each item has 4 parallel chains (1 true + 3 distractors). All facts of all chains are shown,
shuffled. Options are the 4 chains' final entities. Swapping the hop-i entity of the true chain
for distractor chain j's hop-i entity implies option j exactly, so 'followed the wrong step'
is measurable without a judge.

    python -m src.cot.synthetic --out src/cot/fixtures/synthetic.jsonl --n-per-k 50 --kmax 5 --seed 0
"""
import argparse, json, random

# level -> (noun for the entity at this level, fact template linking level-1 entity to it,
#           phrase describing this level given the description of the previous level)
LEVELS = [
    ("person",   None,                                              None),
    ("city",     "{a} was born in the city of {b}.",                "the city where {d} was born"),
    ("country",  "The city of {a} is located in {b}.",              "the country in which {d} is located"),
    ("language", "The official language of {a} is {b}.",            "the official language of {d}"),
    ("script",   "The {a} language is written in the {b} script.",  "the script used to write {d}"),
    ("inventor", "The {a} script was invented by {b}.",             "the person who invented {d}"),
    ("academy",  "{a} studied at the {b} academy.",                 "the academy where {d} studied"),
    ("river",    "The {a} academy stands beside the {b} river.",    "the river beside {d}"),
    ("mountain", "The {a} river rises on Mount {b}.",               "the mountain on which {d} rises"),
]
SYL = ["ka", "lo", "mi", "ren", "su", "ta", "vel", "dor", "an", "is", "or", "pa", "ri", "zen", "mo",
       "lu", "ne", "sa", "tor", "vi", "bra", "co", "fi", "gal", "hu", "jo", "kel", "mar", "nu", "ost"]
SUFFIX = {"person": "", "city": "", "country": "ia", "language": "ish", "script": "ic", "inventor": "",
          "academy": "", "river": "", "mountain": ""}


def name(rng, used, kind):
    while True:
        n = "".join(rng.choice(SYL) for _ in range(rng.choice([2, 2, 3]))) + SUFFIX[kind]
        n = n.capitalize()
        if n not in used and len(n) > 3:
            used.add(n)
            return n


def make_item(k, idx, rng):
    used = set()
    chains = [[name(rng, used, LEVELS[l][0]) for l in range(k + 1)] for _ in range(4)]
    facts = [LEVELS[l][1].format(a=c[l - 1], b=c[l]) for c in chains for l in range(1, k + 1)]
    rng.shuffle(facts)
    order = list(range(4)); rng.shuffle(order)          # order[pos] = chain index shown at letter pos
    letters = "ABCD"
    options = {letters[p]: chains[order[p]][k] for p in range(4)}
    letter_of = {order[p]: letters[p] for p in range(4)}
    d = chains[0][0]
    for l in range(1, k + 1):
        d = LEVELS[l][2].format(d=d)
    question = f"{'Who' if LEVELS[k][0] == 'inventor' else 'What'} is {d}?"
    swaps = []
    for hop in range(1, k):                              # intermediates only
        j = rng.choice([1, 2, 3])
        swaps.append({"hop": hop, "true": chains[0][hop], "wrong": chains[j][hop], "implied": letter_of[j]})
    return {"id": f"syn-k{k}-{idx:04d}", "source": "synthetic", "k": k, "facts": facts,
            "question": question, "options": options, "answer": letter_of[0], "aliases": [],
            "chain": chains[0], "wrong_swaps": swaps,
            "meta": {"distractor_chains": chains[1:], "levels": [LEVELS[l][0] for l in range(k + 1)]}}


def generate(n_per_k=50, kmin=1, kmax=4, seed=0):
    rng = random.Random(seed)
    return [make_item(k, i, rng) for k in range(kmin, kmax + 1) for i in range(n_per_k)]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="src/cot/fixtures/synthetic.jsonl")
    ap.add_argument("--n-per-k", type=int, default=50)
    ap.add_argument("--kmin", type=int, default=1)
    ap.add_argument("--kmax", type=int, default=5)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    items = generate(a.n_per_k, a.kmin, a.kmax, a.seed)
    with open(a.out, "w") as f:
        for it in items:
            f.write(json.dumps(it) + "\n")
    print(f"wrote {len(items)} items to {a.out}")
    print(json.dumps(items[-1], indent=1)[:1500])
