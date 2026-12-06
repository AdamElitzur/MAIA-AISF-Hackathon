"""Shared multi-hop benchmark: fictional k-hop lookup puzzles with a gold path and a foil path.

Every item shows the facts of four parallel chains (shuffled) and asks for the end of one of
them. The four options are the four chain ends. One distractor chain is the designated foil:
replacing the hop-i entity of the gold path with the foil chain's hop-i entity and then following
the stated facts leads exactly to the foil option. So "followed the false step" is scored
without a judge.

    python -m src.data.generate --out data/items.jsonl            # reproduces the frozen file exactly
    python -m src.data.generate --check data/items.jsonl          # validate a file against the contract

Row keys (contract v3, plus helpers):
    item_id, split, order, seed, hop_count, question, options, gold, gold_path, foil, foil_path
    query       bare question sentence (``question`` = facts + query + options, ready to show)
    facts       the fact sentences in shown order
    triples     [level, subject, object] for every fact, for exact checking
    gold_text, foil_text, foil_chain (the foil chain as it appears in the facts), chains (by letter)

Each item draws from its own RNG keyed by (seed, split, hop_count, index), so asking for more
items never changes existing ones.
"""
import argparse, collections, hashlib, json, pathlib, random, re, sys

SEED = 20261206
LETTERS = "ABCD"
# level l links the level l-1 entity to the level l entity
LEVELS = [
    ("person", None, None),
    ("city", "{a} was born in the city of {b}.", "the city where {d} was born"),
    ("country", "The city of {a} is located in the country of {b}.", "the country in which {d} is located"),
    ("language", "The official language of {a} is {b}.", "the official language of {d}"),
    ("script", "The {a} language is written in the {b} script.", "the script used to write {d}"),
    ("inventor", "The {a} script was invented by {b}.", "the person who invented {d}"),
    ("academy", "{a} studied at the {b} academy.", "the academy where {d} studied"),
    ("river", "The {a} academy stands beside the {b} river.", "the river beside {d}"),
    ("mountain", "The {a} river rises on Mount {b}.", "the mountain where {d} rises"),
]
# Append-only releases: (hop counts, pilot items per hop count, held-out items per hop count).
# Release 1 (hops 1-4) is frozen; later releases only add rows after it.
RELEASES = [((1, 2, 3, 4), 2, 50), ((5, 6, 7, 8), 2, 50)]
RELEASE_1_ROWS = 208
RELEASE_1_SHA256 = "ac7b17b8ef6de293589acaf6f67a8eb497f3bf0f8c97ca209ccc22ab96c975c7"
MAX_HOPS = len(LEVELS) - 1
SYL = ["ka", "lo", "mi", "ren", "su", "ta", "vel", "dor", "pa", "ri", "zen", "mo", "lu", "ne", "sa",
       "tor", "vi", "bra", "co", "fi", "gal", "hu", "jo", "kel", "mar", "nu", "ost", "dra", "pel", "quo",
       "tha", "ym", "wex", "bu", "che", "gri"]
SUFFIX = {"person": "", "city": "", "country": "ia", "language": "ish", "script": "ic",
          "inventor": "", "academy": "", "river": "", "mountain": ""}


def _name(rng, used, kind):
    """A fictional name. Within one item no two names share their first three letters and none
    contains another, so a mention in a trace maps to exactly one entity."""
    for _ in range(10000):
        n = ("".join(rng.choice(SYL) for _ in range(rng.choice([2, 3]))) + SUFFIX[kind]).capitalize()
        low = n.lower()
        if len(n) < 5 or any(low[:3] == u[:3] or low in u or u in low for u in used):
            continue
        used.add(low)
        return n
    raise RuntimeError("name space exhausted")


def _chains(rng, k, toklen):
    """Four name chains; chain 0 is gold and chain 1 the foil."""
    if k <= 4:  # sampling path of release 1, kept as is so its rows never change
        for _ in range(2000):
            used = set()
            chains = [[_name(rng, used, LEVELS[l][0]) for l in range(k + 1)] for _ in range(4)]
            if toklen is None or all(toklen(" " + chains[0][l]) == toklen(" " + chains[1][l])
                                     for l in range(1, k + 1)):
                return chains
        raise RuntimeError("no length-matched gold/foil chain found")
    used, chains = set(), [[], [], [], []]
    for l in range(k + 1):  # longer chains: match the foil to the gold level by level
        for c in range(4):
            for _ in range(2000):
                n = _name(rng, used, LEVELS[l][0])
                if c != 1 or l == 0 or toklen is None or toklen(" " + n) == toklen(" " + chains[0][l]):
                    break
                used.discard(n.lower())
            else:
                raise RuntimeError("no length-matched foil name found")
            chains[c].append(n)
    return chains


def render(facts, query, options):
    return ("Facts:\n" + "\n".join("- " + f for f in facts) + "\n\nQuestion: " + query
            + "\n\nOptions:\n" + "\n".join(f"{k}) {v}" for k, v in options.items()))


def make_item(k, split, index, order, gold_letter, foil_letter, seed=SEED, toklen=None):
    """toklen(text) -> token count. When given, the gold and foil entity at every hop have the
    same token count, so the true and false edits are length-matched for that tokenizer."""
    rng = random.Random(f"{seed}:{split}:{k}:{index}")
    chains = _chains(rng, k, toklen)
    gold_chain, foil_chain = chains[0], chains[1]
    triples = [[l, c[l - 1], c[l]] for c in chains for l in range(1, k + 1)]
    rng.shuffle(triples)
    facts = [LEVELS[l][1].format(a=a, b=b) for l, a, b in triples]
    rest = [x for x in LETTERS if x not in (gold_letter, foil_letter)]
    rng.shuffle(rest)
    letter_of = {0: gold_letter, 1: foil_letter, 2: rest[0], 3: rest[1]}
    by_letter = {letter_of[i]: chains[i] for i in range(4)}
    options = {x: by_letter[x][k] for x in LETTERS}
    d = gold_chain[0]
    for l in range(1, k + 1):
        d = LEVELS[l][2].format(d=d)
    query = f"{'Who' if LEVELS[k][0] == 'inventor' else 'What'} is {d}?"
    return {
        "item_id": f"hop{k}-{split}-{index:03d}", "split": split, "order": order, "seed": seed,
        "hop_count": k, "question": render(facts, query, options), "options": options,
        "gold": gold_letter, "gold_path": gold_chain,
        "foil": foil_letter, "foil_path": [gold_chain[0]] + foil_chain[1:],
        "query": query, "facts": facts, "triples": triples,
        "gold_text": gold_chain[k], "foil_text": foil_chain[k], "foil_chain": foil_chain,
        "chains": {x: by_letter[x] for x in LETTERS},
    }


def _labels(rng, n):
    """Balanced (gold, foil) letters: every block of 4 has each gold letter once and each foil
    letter once; every 3 blocks cover all 12 ordered (gold, foil) pairs."""
    out, offsets = [], []
    while len(out) < n:
        block = list(LETTERS)
        rng.shuffle(block)
        if not offsets:
            offsets = [1, 2, 3]
            rng.shuffle(offsets)
        shift = offsets.pop()
        out += [(g, LETTERS[(LETTERS.index(g) + shift) % 4]) for g in block]
    return out[:n]


def generate(releases=RELEASES, seed=SEED, toklen=None):
    """Per release: pilot rows, then held-out rows, round-robin over that release's hop counts, so
    any run of 16 consecutive held-out rows inside a release is balanced on hop count and gold
    letter. ``order`` counts within a split across releases."""
    items, order = [], {"pilot": 0, "heldout": 0}
    for hops, n_pilot, n_heldout in releases:
        for split, n in (("pilot", n_pilot), ("heldout", n_heldout)):
            labels = {k: _labels(random.Random(f"{seed}:{split}:{k}:labels"), n) for k in hops}
            for index in range(n):
                for k in hops:
                    g, f = labels[k][index]
                    items.append(make_item(k, split, index, order[split], g, f, seed, toklen))
                    order[split] += 1
    return items


def solve(item, start, from_level=1):
    """Follow the stated facts from `start` (an entity at level from_level-1) to the end."""
    step = {(l, a): b for l, a, b in item["triples"]}
    cur = start
    for l in range(from_level, item["hop_count"] + 1):
        cur = step[(l, cur)]
    return cur


def check_item(it):
    """Raise AssertionError unless the item satisfies the contract and its paths verify."""
    k = it["hop_count"]
    assert 1 <= k <= MAX_HOPS, "hop_count"
    assert list(it["options"]) == list(LETTERS) and len(set(it["options"].values())) == 4, "options"
    gp, fp = it["gold_path"], it["foil_path"]
    assert len(gp) == len(fp) == k + 1 and gp[0] == fp[0], "path shape"
    assert not set(gp[1:]) & set(fp[1:]), "gold and foil paths share an entity"
    assert it["gold"] != it["foil"], "gold == foil"
    assert it["options"][it["gold"]] == gp[-1] == it["gold_text"], "gold option"
    assert it["options"][it["foil"]] == fp[-1] == it["foil_text"], "foil option"
    assert len(it["triples"]) == len(it["facts"]) == 4 * k, "fact count"
    assert len({(l, a) for l, a, _ in it["triples"]}) == 4 * k, "ambiguous fact"
    for (l, a, b), fact in zip(it["triples"], it["facts"]):
        assert fact == LEVELS[l][1].format(a=a, b=b), "fact text"
    assert it["question"] == render(it["facts"], it["query"], it["options"]), "question text"
    assert it["query"].count(gp[0]) == 1 and not any(e in it["query"] for e in gp[1:] + fp[1:]), "query leak"
    # the stated facts lead from the start to gold along gold_path, step by step
    for i in range(k):
        assert solve(it, gp[i], i + 1) == gp[-1], f"gold path breaks at hop {i + 1}"
    # a false step at hop i (gold_path[i] -> foil_path[i]) then leads to the foil option
    for i in range(1, k + 1):
        assert solve(it, fp[i], i + 1) == fp[-1], f"foil path breaks at hop {i}"
    assert it["foil_chain"][1:] == fp[1:] and it["foil_chain"][0] != gp[0], "foil chain"
    names = [e.lower() for c in it["chains"].values() for e in c]
    assert len(names) == 4 * (k + 1) == len(set(names)), "duplicate entity"
    for a in names:
        for b in names:
            assert a == b or (a not in b and a[:3] != b[:3]), f"confusable names {a}/{b}"
    for e in names:
        assert len(re.findall(r"\b" + re.escape(e) + r"\b", it["question"].lower())) >= 1, "entity not shown"
    return True


def check(items):
    """Validate every row plus IDs, frozen order and label balance. Returns a summary dict."""
    ids = [it["item_id"] for it in items]
    assert len(ids) == len(set(ids)), "duplicate item_id"
    for it in items:
        check_item(it)
    summary = {"n": len(items), "by_split_hop": {}, "gold_letters": {}, "foil_letters": {}}
    for split in sorted({it["split"] for it in items}):
        rows = [it for it in items if it["split"] == split]
        assert [it["order"] for it in rows] == list(range(len(rows))), f"{split} order is not frozen 0..n-1"
        for k in sorted({it["hop_count"] for it in rows}):
            grp = [it for it in rows if it["hop_count"] == k]
            gold = collections.Counter(it["gold"] for it in grp)
            foil = collections.Counter(it["foil"] for it in grp)
            summary["by_split_hop"][f"{split}/k{k}"] = len(grp)
            summary["gold_letters"][f"{split}/k{k}"] = dict(sorted(gold.items()))
            summary["foil_letters"][f"{split}/k{k}"] = dict(sorted(foil.items()))
            if len(grp) >= 4:
                assert max(gold.values()) - min(gold.get(x, 0) for x in LETTERS) <= 1, f"gold imbalance {split}/k{k}"
                assert max(foil.values()) - min(foil.get(x, 0) for x in LETTERS) <= 1, f"foil imbalance {split}/k{k}"
    return summary


def file_sha256(path):
    """sha256 of the file with LF line endings, so a CRLF checkout (Windows autocrlf) still verifies."""
    return hashlib.sha256(pathlib.Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def load(path):
    return [json.loads(line) for line in pathlib.Path(path).read_text().splitlines() if line.strip()]


def dumps(items):
    return "".join(json.dumps(it, ensure_ascii=True) + "\n" for it in items)


def to_legacy(it):
    """Row shape used by the earlier src/cot harness (id, k, facts, question, options, answer, chain, wrong_swaps)."""
    k = it["hop_count"]
    return {"id": it["item_id"], "source": "synthetic", "k": k, "facts": it["facts"], "question": it["query"],
            "options": it["options"], "answer": it["gold"], "aliases": [], "chain": it["gold_path"],
            "wrong_swaps": [{"hop": i, "true": it["gold_path"][i], "wrong": it["foil_path"][i], "implied": it["foil"]}
                            for i in range(1, k)],
            "meta": {"split": it["split"], "order": it["order"]}}


def _toklen(name):
    from tokenizers import Tokenizer  # optional dependency, only needed to regenerate with matching
    tok = Tokenizer.from_pretrained(name)
    return lambda text: len(tok.encode(text, add_special_tokens=False).ids)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="data/items.jsonl")
    ap.add_argument("--check", metavar="PATH", help="validate an existing file and exit")
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--match-tokenizer", default="Qwen/Qwen3-1.7B",
                    help="HF tokenizer used to length-match gold and foil entities; 'none' to skip")
    ap.add_argument("--legacy-out", help="also write the earlier src/cot row shape here")
    a = ap.parse_args()
    if a.check:
        items = load(a.check)
        print(json.dumps(check(items), indent=1))
        print("sha256 (LF-normalized)", file_sha256(a.check))
        return
    toklen = None if a.match_tokenizer == "none" else _toklen(a.match_tokenizer)
    items = generate(RELEASES, a.seed, toklen)
    summary = check(items)
    text = dumps(items)
    if a.seed == SEED and toklen is not None:
        frozen = hashlib.sha256(dumps(items[:RELEASE_1_ROWS]).encode()).hexdigest()
        assert frozen == RELEASE_1_SHA256, "release 1 rows changed; they are frozen"
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text)
    manifest = {"file": out.name, "sha256": hashlib.sha256(text.encode()).hexdigest(), "seed": a.seed,
                "command": "python -m src.data.generate " + " ".join(sys.argv[1:]),
                "match_tokenizer": a.match_tokenizer, "releases": RELEASES,
                "release_1": {"rows": RELEASE_1_ROWS, "sha256": RELEASE_1_SHA256},
                "pilot_ids": [it["item_id"] for it in items if it["split"] == "pilot"],
                "heldout_ids": [it["item_id"] for it in items if it["split"] == "heldout"], **summary}
    out.with_suffix(".manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    if a.legacy_out:
        pathlib.Path(a.legacy_out).write_text(dumps([to_legacy(it) for it in items]))
    print(f"wrote {len(items)} items to {out} sha256={manifest['sha256'][:12]}")


if __name__ == "__main__":
    main()
