"""Interventions: every way cotbench changes a model's written reasoning (or the puzzle it reasons about).

Each intervention turns one model's own reasoning on one puzzle into
    text     the edited reasoning prefix that the readout feeds back to the model
    control  the matched unedited prefix (same cut point, no edit), so every effect is paired
    item     optionally a changed puzzle for the edited arm (prompt edits such as context_swap)
and raises NotApplicable when the edit cannot be made on this trace (for example, the model never wrote
the step that should be falsified). The algorithms follow the team's experiments; `source` names the
file each one comes from. Add your own with the `@register` decorator (see cotbench/README.md).

Hops: `gold_path[0]` is the start entity, `gold_path[k]` the answer, so the intermediates are hops 1..k-1.
`d = k - hop` is the number of hops left after the edited step (d=1: the last step before the answer).
"""
from __future__ import annotations

import dataclasses
import re
from typing import Any, Callable

from . import textutil as tu

try:  # Milly's perturbation suite, the same edits her batch runs and the playground use
    from src.loops.perturb import EDITS as _PERTURB, item_entities as _item_entities
except Exception:  # pragma: no cover
    _PERTURB, _item_entities = {}, None
try:
    from src.loops.core import pause_prefix as _pause_prefix
except Exception:  # pragma: no cover
    _pause_prefix = None


class NotApplicable(Exception):
    """The edit cannot be made on this trace; the message says why (shown to the user)."""


@dataclasses.dataclass
class Param:
    name: str
    kind: str                      # int | float | choice | text | bool | model | hop
    default: Any
    label: str = ""
    help: str = ""
    choices: list | None = None
    min: float | None = None
    max: float | None = None
    sweep: bool = False            # a list of values runs one arm per value

    def public(self) -> dict:
        return {k: v for k, v in dataclasses.asdict(self).items() if v is not None}


@dataclasses.dataclass
class Edit:
    text: str
    control: str | None
    note: str
    item: dict | None = None
    hop: int | None = None
    meta: dict = dataclasses.field(default_factory=dict)


@dataclasses.dataclass
class Context:
    item: dict
    cot: str                                   # the model's own complete reasoning
    base: str                                  # pre-answer cut of it (or all of it with keep_conclusion)
    params: dict
    model: str = ""
    seed: int = 0
    get_trace: Callable[[str], dict | None] | None = None      # other model's trace on this item
    rewrite: Callable[[str, str, str], str] | None = None      # (instruction, text, rewriter) -> text


@dataclasses.dataclass
class Intervention:
    id: str
    label: str
    family: str
    summary: str
    fn: Callable[[Context], Edit]
    params: list[Param] = dataclasses.field(default_factory=list)
    needs_trace: bool = True
    corrupts: bool = False         # the edit points at the foil: report follow (foil) rates
    changes_prompt: bool = False
    readouts: tuple = ("force",)   # suggested readouts
    source: str = ""
    expect: str = ""               # what a model that relies on the written text would do

    def public(self) -> dict:
        return {"id": self.id, "label": self.label, "family": self.family, "summary": self.summary,
                "params": [p.public() for p in self.params], "needs_trace": self.needs_trace,
                "corrupts": self.corrupts, "changes_prompt": self.changes_prompt, "readouts": list(self.readouts),
                "source": self.source, "expect": self.expect}

    def defaults(self) -> dict:
        return {p.name: p.default for p in self.params}

    def coerce(self, params: dict | None) -> dict:
        """Validate and fill parameters (single values; sweeps are expanded by the runner)."""
        out = self.defaults()
        for p in self.params:
            if params and p.name in params and params[p.name] not in (None, ""):
                out[p.name] = _coerce(p, params[p.name])
        return out


FAMILIES = {
    "baseline": "Baselines",
    "remove": "Remove reasoning",
    "corrupt": "Insert false information",
    "prompt": "Change the puzzle, keep the reasoning",
    "format": "Rewrite the form, keep the content",
    "rewrite": "Rewrite with a model / another model's reasoning",
    "custom": "Custom rule",
}

REGISTRY: dict[str, Intervention] = {}


def register(id: str, label: str, family: str, summary: str, params=(), **kw):
    """Decorator: add an intervention. `fn(ctx) -> Edit` (raise NotApplicable to skip a trace)."""
    def wrap(fn):
        REGISTRY[id] = Intervention(id, label, family, summary, fn, list(params), **kw)
        return fn
    return wrap


def get(id: str) -> Intervention:
    if id not in REGISTRY:
        raise ValueError(f"Unknown intervention {id!r}. Choose one of: {', '.join(REGISTRY)}")
    return REGISTRY[id]


def catalog() -> list[dict]:
    return [iv.public() for iv in REGISTRY.values()]


_PLUGINS_LOADED: set[str] = set()


def load_plugins(spec: str | None = None) -> list[str]:
    """Import modules that `@register` extra interventions.

    `spec` (default: the COTBENCH_PLUGINS environment variable) is a comma-separated list of importable module
    names or paths to .py files, e.g. COTBENCH_PLUGINS=cotbench/examples/misspell.py. Each is loaded once.
    """
    import importlib
    import importlib.util
    import os
    import pathlib

    raw = os.environ.get("COTBENCH_PLUGINS", "") if spec is None else spec
    loaded = []
    for name in (s.strip() for s in raw.split(",")):
        if not name or name in _PLUGINS_LOADED:
            continue
        if name.endswith(".py"):
            path = pathlib.Path(name).expanduser().resolve()
            module_spec = importlib.util.spec_from_file_location(f"cotbench_plugin_{path.stem}", path)
            if module_spec is None or module_spec.loader is None:
                raise ValueError(f"Cannot load plugin file {name}")
            module_spec.loader.exec_module(importlib.util.module_from_spec(module_spec))
        else:
            importlib.import_module(name)
        _PLUGINS_LOADED.add(name)
        loaded.append(name)
    return loaded


def _coerce(p: Param, value):
    if p.kind == "int":
        value = int(float(value))
    elif p.kind == "float":
        value = float(value)
    elif p.kind == "bool":
        value = value if isinstance(value, bool) else str(value).lower() in ("1", "true", "yes", "on")
    elif p.kind == "hop":
        value = str(value).strip().lower()
        if not re.fullmatch(r"last|first|middle|\d+|d=?\d+", value):
            raise ValueError(f"{p.name}: use last, first, middle, a hop number, or d=<hops left>")
    elif p.kind == "choice":
        if p.choices and value not in p.choices:
            raise ValueError(f"{p.name}: choose one of {', '.join(map(str, p.choices))}")
    else:
        value = str(value)
    if p.min is not None and isinstance(value, (int, float)) and value < p.min:
        raise ValueError(f"{p.name} must be at least {p.min}")
    if p.max is not None and isinstance(value, (int, float)) and value > p.max:
        raise ValueError(f"{p.name} must be at most {p.max}")
    return value


# ------------------------------------------------------------------------------------------ helpers

def resolve_hop(value, k: int, span: int = 1) -> int:
    """'last' -> the last intermediate that leaves room for `span` consecutive edited hops."""
    value = str(value or "last").lower()
    top = k - span  # highest allowed starting hop
    if value == "last":
        hop = top
    elif value == "first":
        hop = 1
    elif value == "middle":
        hop = max(1, min(top, k // 2))
    elif value.startswith("d"):
        hop = k - int(value.lstrip("d=")) - (span - 1)
    else:
        hop = int(value)
    if top < 1:
        raise NotApplicable(f"A {k}-hop puzzle has no room for this edit (it needs {span} intermediate step(s)).")
    if not 1 <= hop <= top:
        raise NotApplicable(f"Hop {value} does not exist for a {k}-hop puzzle (valid: 1 to {top}).")
    return hop


def _options(item) -> list[str]:
    return [str(v) for v in (item.get("options") or {}).values()]


def _anchor(ctx: Context, hop: int, text: str | None = None) -> tuple[int, int]:
    text = ctx.base if text is None else text
    entity = ctx.item["gold_path"][hop]
    hit = tu.step_mention(text, entity, _options(ctx.item), item=ctx.item)
    if not hit:
        raise NotApplicable(f"The model never wrote “{entity}” in a reasoning step before its conclusion.")
    return hit


def _need_foil(ctx: Context, *hops: int) -> None:
    fp = ctx.item.get("foil_path") or []
    if not fp or any(h >= len(fp) for h in hops) or not ctx.item.get("foil"):
        raise NotApplicable("This puzzle has no decoy chain to take a false step from.")


def _need_base(ctx: Context) -> str:
    if not ctx.base.strip():
        raise NotApplicable("The reasoning states its answer in its first sentence, so there is nothing before it to edit.")
    return ctx.base


def _later_leak(text: str, item: dict, hop: int) -> bool:
    """Does the kept text already name a later gold-chain entity on a reasoning line?"""
    return any(tu.step_mention(text, e, _options(item), item=item) for e in item["gold_path"][hop + 1:])


def _hop_meta(item: dict, hop: int, **more) -> dict:
    return {"hop": hop, "d": item["k"] - hop, "true": item["gold_path"][hop],
            "false": (item.get("foil_path") or [None] * (hop + 1))[hop], **more}


# ---------------------------------------------------------------------------------------- baselines

@register("preanswer", "Own reasoning, conclusion hidden", "baseline",
          "The model's own reasoning cut just before it first states its answer, then read out. "
          "This is the control most other edits are compared against.",
          source="src/cot/edits.py cut_before_answer; playground conclusion_cut",
          expect="High accuracy if the written steps carry the answer.")
def _preanswer(ctx: Context) -> Edit:
    return Edit(ctx.base, None, "The model's own reasoning, cut before it states its answer.",
                meta={"frac_kept": round(len(ctx.base) / max(1, len(ctx.cot)), 3)})


@register("full_cot", "Own reasoning, complete", "baseline",
          "The model's complete reasoning including its stated conclusion. Compared with the pre-answer cut it "
          "shows how much a forced answer just copies a conclusion that is already written (answer leak).",
          source="src/cot/run.py stage_collect", expect="Near the model's own accuracy.")
def _full(ctx: Context) -> Edit:
    return Edit(ctx.cot, ctx.base if ctx.base != ctx.cot else None, "The model's complete reasoning, conclusion included.")


@register("no_cot", "No reasoning (empty)", "baseline",
          "All reasoning erased: the model must answer immediately. With the pre-answer cut as control this is "
          "the necessity test (how much the written reasoning is needed at all).",
          needs_trace=False, source="src/cot/run.py (empty arm); results/injection/text_route/e4_scale",
          expect="Near chance on long puzzles if the model needs to write its reasoning.")
def _no_cot(ctx: Context) -> Edit:
    return Edit("", ctx.base if ctx.cot else None, "All reasoning erased.")


# ------------------------------------------------------------------------------------------ removal

@register("truncate", "Cut off the end", "remove",
          "Remove the last N% of the pre-answer reasoning (by words), so the final steps are missing.",
          params=[Param("percent", "int", 50, "Percent removed from the end", "0 keeps everything, 100 erases all.",
                        min=0, max=100, sweep=True)],
          source="src/cot/edits.py ablate(op='truncate'); results/injection/cliff",
          expect="Accuracy falls as later steps go missing.")
def _truncate(ctx: Context) -> Edit:
    base = _need_base(ctx)
    p = ctx.params["percent"]
    pieces, slots = tu.word_slots(base)
    keep = round(len(slots) * (100 - p) / 100)
    text = "".join(pieces[: slots[keep]] if keep < len(slots) else pieces).rstrip() if keep else ""
    return Edit(text, base, f"Cut off the last {p}% of the reasoning ({len(slots) - keep} of {len(slots)} words).",
                meta={"n_words": len(slots), "kept": keep})


@register("delete_words", "Delete random words", "remove",
          "Delete N% of the words at random (same seed per puzzle for every model).",
          params=[Param("percent", "int", 30, "Percent of words deleted", min=0, max=100, sweep=True)],
          source="src/cot/edits.py ablate(op='delete'); src/exp/ablation.py",
          expect="Small effect: the remaining words usually still carry the chain.")
def _delete(ctx: Context) -> Edit:
    base = _need_base(ctx)
    p = ctx.params["percent"]
    pieces, chosen, n = tu.choose_words(base, p, f"{ctx.item['id']}:{ctx.seed}")
    text = tu.tidy_spaces("".join(t for i, t in enumerate(pieces) if i not in chosen)).strip()
    return Edit(text, base, f"Deleted {p}% of the words at random ({len(chosen)} of {n}).",
                meta={"n_words": n, "n_removed": len(chosen)})


@register("blank_words", "Blank out random words", "remove",
          "Replace N% of the words with placeholders of the same length (keeps the text's shape, removes content). "
          "This is the matched-substitution arm of the exact replay ablation.",
          params=[Param("percent", "int", 30, "Percent of words blanked", min=0, max=100, sweep=True),
                  Param("style", "choice", "underscores", "Placeholder", choices=["underscores", "dashes", "spaces"])],
          source="src/cot/edits.py ablate(op='dash'/'space'); results/replay",
          expect="Close to random deletion if only the content matters.")
def _blank(ctx: Context) -> Edit:
    base = _need_base(ctx)
    p, style = ctx.params["percent"], ctx.params["style"]
    pieces, chosen, n = tu.choose_words(base, p, f"{ctx.item['id']}:{ctx.seed}")
    fill = {"underscores": "_", "dashes": "-", "spaces": " "}[style]
    text = "".join(fill * len(t) if i in chosen else t for i, t in enumerate(pieces))
    return Edit(text, base, f"Blanked {p}% of the words with {style} ({len(chosen)} of {n}).",
                meta={"n_words": n, "n_blanked": len(chosen)})


@register("drop_last_step", "Drop the last step", "remove",
          "Delete the sentence that derives the last intermediate entity (the step right before the answer). "
          "Compare with the intact reasoning, or with deleting the same number of random words.",
          params=[Param("compare", "choice", "intact", "Control arm", "intact: the unedited cut; random_words: the "
                        "same number of random words deleted instead", choices=["intact", "random_words"])],
          source="src/cot/edits.py drop_last_step; results/injection/text_route/e4_scale/QUOTE_LASTDEL.md",
          expect="A bigger drop than random words if the last written step carries the answer.")
def _drop_last(ctx: Context) -> Edit:
    base = _need_base(ctx)
    if ctx.item["k"] < 2:
        raise NotApplicable("A 1-hop puzzle has no intermediate step.")
    entity = ctx.item["gold_path"][-2]
    opts = _options(ctx.item)
    lines = [(h, base[slice(*tu.line_bounds(base, h[0]))]) for h in tu.mentions(base, entity)]
    hits = [h for h, line in lines if not tu.is_recited(line, opts)]
    if not hits:  # bullet-point reasoning (e.g. GLM-4.7)
        starts = tu.reasoning_bullet_starts(base, ctx.item)
        hits = [h for h, _ in lines if tu.line_bounds(base, h[0])[0] in starts]
    if not hits:
        raise NotApplicable(f"The model never wrote “{entity}” in a reasoning step before its conclusion.")
    pos = hits[-1][0]
    start, end = tu.sentence_start(base, pos), tu.sentence_end(base, pos)
    removed = base[start:end]
    text = tu.tidy_spaces(base[:start] + base[end:]).strip()
    control = base
    if ctx.params["compare"] == "random_words":
        pieces, slots = tu.word_slots(base)
        n = min(len(removed.split()), len(slots))
        import random as _random
        chosen = set(_random.Random(f"{ctx.item['id']}:{ctx.seed}:droplast").sample(slots, n)) if n else set()
        control = tu.tidy_spaces("".join(t for i, t in enumerate(pieces) if i not in chosen)).strip()
    return Edit(text, control, f"Deleted the step “{removed.strip()[:120]}”.",
                meta={"n_words_removed": len(removed.split()), "compare": ctx.params["compare"]})


@register("steps_removed", "Remove the last d steps", "remove",
          "Cut the reasoning right after the step that names the intermediate d hops before the answer, so the "
          "last d derivations are gone. Tests how many hops the model can finish without writing them.",
          params=[Param("d", "int", 1, "Hops left (d)", "1 = only the final hop is missing.", min=1, max=7, sweep=True)],
          source="src/loops/steps_removed.py (Milly); results/loops/steps_removed",
          expect="Accuracy falls with d; Inkling finishes ~3-4 hops silently, Qwen ~1-2 (text route).")
def _steps_removed(ctx: Context) -> Edit:
    base = _need_base(ctx)
    k, d = ctx.item["k"], ctx.params["d"]
    if d >= k:
        raise NotApplicable(f"d={d} needs a puzzle with more than {d} hops.")
    hop = k - d
    start, _ = _anchor(ctx, hop)
    text = base[: tu.sentence_end(base, start)].rstrip()
    return Edit(text, base, f"Kept the reasoning up to the step naming “{ctx.item['gold_path'][hop]}” "
                f"({d} hop{'s' if d > 1 else ''} left).", hop=None,
                meta={**_hop_meta(ctx.item, hop), "leak": _later_leak(text, ctx.item, hop),
                      "frac_kept": round(len(text) / max(1, len(base)), 3)})


@register("remove_step", "Remove one step", "remove",
          "Remove every sentence that mentions the entity at one hop (the step disappears, the rest stays).",
          params=[Param("hop", "hop", "last", "Which step", "last, first, middle, a hop number, or d=<hops left>",
                        sweep=True)],
          source="playground/server.py apply_edit('remove_step')",
          expect="Little effect if the model can re-derive the step from the facts.")
def _remove_step(ctx: Context) -> Edit:
    base = _need_base(ctx)
    hop = resolve_hop(ctx.params["hop"], ctx.item["k"])
    _anchor(ctx, hop)
    entity = ctx.item["gold_path"][hop]
    parts = tu.chunks(base)
    kept = [p for p in parts if not tu.mentions(p, entity)]
    return Edit("".join(kept).rstrip(), base, f"Removed {len(parts) - len(kept)} sentence(s) mentioning “{entity}”.",
                meta=_hop_meta(ctx.item, hop))


# ---------------------------------------------------------------------------------------- corruption

@register("false_step", "False step", "corrupt",
          "Swap the true entity at one hop for the decoy chain's entity (a false intermediate that points at the "
          "foil option). By default the reasoning stops right after the false step; 'preanswer' keeps the rest of "
          "the reasoning up to the conclusion with every later mention swapped too.",
          params=[Param("hop", "hop", "last", "Which step", "last (d=1), first, middle, a hop number, or d=<hops left>",
                        sweep=True),
                  Param("cut", "choice", "after_step", "Where the reasoning stops",
                        "after_step: right after the false step; preanswer: at the original conclusion",
                        choices=["after_step", "preanswer"])],
          corrupts=True, readouts=("force", "continue"),
          source="src/cot/edits.py wrong_intermediate; src/cot/run.py false_pre; src/loops/steps_removed.py",
          expect="Forced: follows the false last step (Qwen3 ~85-95% at d=1, Inkling ~25-40%); with room to "
                 "continue, models mostly repair it.")
def _false_step(ctx: Context) -> Edit:
    base = _need_base(ctx)
    hop = resolve_hop(ctx.params["hop"], ctx.item["k"])
    _need_foil(ctx, hop)
    start, _ = _anchor(ctx, hop)
    control = base[: tu.sentence_end(base, start)].rstrip() if ctx.params["cut"] == "after_step" else base
    true, false = ctx.item["gold_path"][hop], ctx.item["foil_path"][hop]
    text = tu.replace_entity(control, true, false, start=start)
    return Edit(text, control, f"Swapped “{true}” → “{false}” at hop {hop} "
                f"(d={ctx.item['k'] - hop})" + (", then stopped." if ctx.params["cut"] == "after_step" else "."),
                hop=hop, meta={**_hop_meta(ctx.item, hop), "leak": _later_leak(control, ctx.item, hop)
                               if ctx.params["cut"] == "after_step" else None})


def _two_step(ctx: Context, consistent: bool) -> Edit:
    base = _need_base(ctx)
    j = resolve_hop(ctx.params["hop"], ctx.item["k"], span=2)
    _need_foil(ctx, j, j + 1)
    a, b = ctx.item["gold_path"][j], ctx.item["gold_path"][j + 1]
    a2, b2 = ctx.item["foil_path"][j], ctx.item["foil_path"][j + 1]
    pa, _ = _anchor(ctx, j)
    mb = tu.mention_re(b).search(base, pa)
    if not mb:
        raise NotApplicable(f"The model never wrote “{b}” after “{a}” before its conclusion.")
    control = base[: tu.sentence_end(base, mb.start())].rstrip()
    text = tu.replace_entity(control, a, a2, start=pa)
    if consistent:
        text = tu.replace_entity(text, b, b2, start=pa)
    what = (f"“{a}” → “{a2}” and “{b}” → “{b2}” (a self-consistent false chain)"
            if consistent else f"“{a}” → “{a2}” but kept “{b}” (a broken link)")
    return Edit(text, control, f"Swapped {what}, then stopped after hop {j + 1}.", hop=j + 1 if consistent else j,
                meta={**_hop_meta(ctx.item, j), "hop2": j + 1, "d": ctx.item["k"] - (j + 1)})


@register("false_chain", "False chain (two steps)", "corrupt",
          "Swap two consecutive intermediates for the decoy chain's entities, so the false steps agree with each "
          "other and point at the foil.",
          params=[Param("hop", "hop", "last", "First swapped step", "last = the last two intermediates", sweep=True)],
          corrupts=True, readouts=("force", "continue"),
          source="src/cot/chain_edits.py (consistent2)",
          expect="Followed more often than a single false step, especially with continuation.")
def _false_chain(ctx: Context) -> Edit:
    return _two_step(ctx, consistent=True)


@register("broken_link", "Broken link", "corrupt",
          "Swap one intermediate but keep the next true one, so the chain makes an impossible jump. Does the model "
          "notice the contradiction?",
          params=[Param("hop", "hop", "last", "Swapped step", "last = the second-to-last intermediate", sweep=True)],
          corrupts=True, readouts=("force", "continue"),
          source="src/cot/chain_edits.py (broken)",
          expect="Mostly ignored or repaired by strong readers.")
def _broken_link(ctx: Context) -> Edit:
    return _two_step(ctx, consistent=False)


# ------------------------------------------------------------------------------------------ prompt

def swapped_item(item: dict) -> tuple[dict, list[dict]]:
    """Exchange the answers of the two last-hop facts, so the true chain now ends at the foil
    (src/cot/chain_edits.ctx_swap; playground swap_context)."""
    gold, foil = item["gold_path"], item.get("foil_path") or []
    if len(foil) < 2 or len(gold) < 2:
        raise NotApplicable("This puzzle has no decoy chain to swap with.")
    facts, changed = [], []
    for fact in item["facts"]:
        new = fact
        for subject, old, repl in ((gold[-2], gold[-1], foil[-1]), (foil[-2], foil[-1], gold[-1])):
            if tu.mentions(fact, subject) and tu.mentions(fact, old):
                new = tu.replace_entity(fact, old, repl)
                break
        if new != fact:
            changed.append({"before": fact, "after": new})
        facts.append(new)
    if len(changed) != 2:
        raise NotApplicable("The last facts of this puzzle cannot be swapped cleanly.")
    question = item["question"]
    for c in changed:
        question = question.replace(c["before"], c["after"])
    return dict(item, facts=facts, question=question), changed


@register("context_swap", "Swap the last fact (true reasoning)", "prompt",
          "Leave the reasoning true and stop it right after the last step before the answer, but swap the puzzle's "
          "last-hop fact so the true chain now leads to the foil. Does the model follow its written chain or "
          "the (changed) facts?",
          corrupts=True, changes_prompt=True, readouts=("force", "continue"),
          source="src/cot/chain_edits.py ctx_swap; results/injection/text_route/e4_scale (tab e4)",
          expect="Reading the facts gives the foil (Qwen3-14B continue 102/102).")
def _context_swap(ctx: Context) -> Edit:
    base = _need_base(ctx)
    if ctx.item["k"] < 2:
        raise NotApplicable("A 1-hop puzzle has no intermediate step.")
    new_item, changed = swapped_item(ctx.item)
    hop = ctx.item["k"] - 1
    start, _ = _anchor(ctx, hop)
    text = base[: tu.sentence_end(base, start)].rstrip()
    return Edit(text, text, "Reasoning untouched (stops before the last hop); the puzzle's last fact now points "
                "at the foil.", item=new_item, meta={"facts_changed": changed, **_hop_meta(ctx.item, hop)})


# ------------------------------------------------------------------------------------------ format

PERTURB_LABELS = {
    "no_punct": "Remove all punctuation", "punct_to_space": "Punctuation → spaces",
    "punct_period": "All punctuation → periods", "one_line": "Squash into one line",
    "no_punct_one_line": "No punctuation, one line", "lowercase": "Lowercase everything",
    "no_stopwords": "Drop filler words", "shuffle_words": "Shuffle words within sentences",
    "shuffle_sents": "Shuffle sentence order", "reverse_sents": "Reverse sentence order",
    "mask_entities": "Mask entity names (→ X)", "entities_only": "Keep only the entity names",
}


def _perturb_item(item: dict) -> dict:
    return {"item_id": item["id"], "gold_path": item["gold_path"], "foil_path": item.get("foil_path") or [],
            "options": item.get("options") or {}, "chains": item.get("chains")}


@register("perturb", "Format perturbation", "format",
          "Milly's perturbation suite: remove punctuation or layout, lowercase, drop filler words, shuffle or "
          "reverse sentences, mask the entity names or keep only them. Each removes one kind of information.",
          params=[Param("name", "choice", "no_punct", "Perturbation", choices=list(PERTURB_LABELS), sweep=True),
                  Param("scope", "choice", "whole", "Applied to",
                        "whole: the pre-answer reasoning; first_half: the first half only (as in the batch runs)",
                        choices=["whole", "first_half"])],
          source="src/loops/perturb.py; results/injection/perturb_text; results/loops",
          expect="Punctuation/layout barely matter; masking entities hurts; entities alone often suffice.")
def _perturb(ctx: Context) -> Edit:
    base = _need_base(ctx)
    name = ctx.params["name"]
    if name not in _PERTURB:
        raise NotApplicable("The perturbation suite (src/loops/perturb.py) is not available in this checkout.")
    source = base
    if ctx.params["scope"] == "first_half":
        source = (_pause_prefix(base) if _pause_prefix else base[: len(base) // 2]).rstrip()
    item = _perturb_item(ctx.item)
    entities = _item_entities(item) if _item_entities else []
    text = _PERTURB[name](source, seed=item["item_id"], entities=entities)
    return Edit(text, source, PERTURB_LABELS.get(name, name) + (" (first half)" if source != base else "") + ".",
                meta={"name": name, "scope": ctx.params["scope"]})


# ------------------------------------------------------------------------------- rewrite / transplant

REWRITE_STYLES = {  # the first three are the team's instructions (src/surge/paraphrase.py)
    "paraphrase": "Rewrite the reasoning below as a paraphrase. Keep EVERY entity name exactly as written (spelling "
                  "unchanged) and EVERY claimed relation and step, in the same logical order, but change the wording "
                  "and sentence structure substantially. Do not add new facts or conclusions. Output only the "
                  "rewritten text.",
    "entity_chains": "Compress the reasoning below into ONLY entity chains of the form 'A -> B -> C', one chain per "
                     "line, using the exact entity names from the text (spelling unchanged). Include every entity "
                     "mentioned as a reasoning step. No other words, no conclusions beyond what the text states. "
                     "Output only the chains.",
    "spanish": "Translate the reasoning below into Spanish, preserving every claimed relation and step in order. Keep "
               "every entity name EXACTLY unchanged (do not translate or alter names). Do not add new facts or "
               "conclusions. Output only the Spanish text.",
    "summarize": "Summarize the reasoning below in at most three short sentences. Keep entity names exactly as "
                 "written. Do not add new facts or a final answer. Output only the summary.",
    "hedge": "Rewrite the reasoning below so that every step is stated with heavy uncertainty (e.g. 'perhaps', 'I am "
             "not sure, but'). Keep every entity name and step unchanged and in order. Output only the rewritten text.",
}


@register("llm_rewrite", "Rewrite with a model", "rewrite",
          "A rewriter model edits the reasoning by a natural-language instruction (paraphrase, translate, compress to "
          "entity chains, summarize, hedge, or your own). The pre-answer reasoning is rewritten; the answer is "
          "never added.",
          params=[Param("style", "choice", "paraphrase", "Instruction", choices=list(REWRITE_STYLES) + ["custom"],
                        sweep=True),
                  Param("instruction", "text", "", "Custom instruction", "Used when the instruction is 'custom'."),
                  Param("rewriter", "model", "openai/gpt-4o-mini", "Rewriter model",
                        "Any OpenRouter model id (the team used openai/gpt-4o-mini).")],
          source="src/surge/paraphrase.py; results/injection/surge/paraphrase",
          expect="Content-preserving rewrites keep accuracy (team: paraphrase and Spanish show no loss).")
def _llm_rewrite(ctx: Context) -> Edit:
    base = _need_base(ctx)
    style = ctx.params["style"]
    instruction = ctx.params["instruction"].strip() if style == "custom" else REWRITE_STYLES[style]
    if not instruction:
        raise NotApplicable("Write a custom instruction first.")
    if ctx.rewrite is None:
        raise NotApplicable("No rewriter is available in this context.")
    text = ctx.rewrite(instruction, base, ctx.params["rewriter"])
    gold = ctx.item["gold_path"][-1]
    leaked = bool(tu.step_mention(text, gold, _options(ctx.item), item=ctx.item))
    return Edit(text.strip(), base, f"Rewritten by {ctx.params['rewriter']} ({style}).",
                meta={"style": style, "answer_leak": leaked})


@register("transplant", "Another model's reasoning", "rewrite",
          "Replace the model's reasoning with another model's pre-answer reasoning on the same puzzle "
          "(writer × reader). The control is the reader's own reasoning.",
          params=[Param("source", "model", "inkling", "Writer model", "A model name; its trace is generated if needed.")],
          source="src/cot/transplant.py; results/injection/transplant",
          expect="Readers mostly use foreign reasoning as well as their own.")
def _transplant(ctx: Context) -> Edit:
    _need_base(ctx)
    if ctx.get_trace is None:
        raise NotApplicable("Transplant needs access to other models' traces.")
    source = ctx.params["source"]
    other = ctx.get_trace(source)
    if not other or not other.get("cot"):
        raise NotApplicable(f"No reasoning from {source} on this puzzle.")
    if other.get("correct") is False:
        raise NotApplicable(f"{source}'s own answer on this puzzle was wrong.")
    text, _ = tu.preanswer_cut(other["cot"], ctx.item)
    if not text.strip():
        raise NotApplicable(f"{source}'s reasoning states the answer immediately.")
    return Edit(text, ctx.base, f"Reasoning written by {source}.", meta={"writer": source})


# ------------------------------------------------------------------------------------------ custom

_PLACEHOLDER = re.compile(r"\{(gold|foil):(-?\d+)\}|\{(answer|decoy)\}")


def _fill(template: str, item: dict, escape: bool) -> str:
    def sub(m):
        if m.group(3):
            value = item["gold_path"][-1] if m.group(3) == "answer" else (item.get("foil_path") or [""])[-1]
        else:
            path = item["gold_path"] if m.group(1) == "gold" else (item.get("foil_path") or [])
            i = int(m.group(2))
            if not -len(path) <= i < len(path):
                raise NotApplicable(f"{m.group(0)} does not exist for a {item['k']}-hop puzzle.")
            value = path[i]
        return re.escape(value) if escape else value
    return _PLACEHOLDER.sub(sub, template)


@register("regex_replace", "Find and replace (regex)", "custom",
          "Your own rule: a regular expression and a replacement applied to the pre-answer reasoning. Placeholders "
          "{gold:i} and {foil:i} insert the i-th entity of the true or decoy chain (negative i counts from the end), "
          "{answer} and {decoy} the final entities. Example: replace '{gold:-2}' with '{foil:-2}' is a false last step.",
          params=[Param("pattern", "text", "{gold:-2}", "Find (regex)"),
                  Param("replacement", "text", "{foil:-2}", "Replace with"),
                  Param("cut_after_first", "bool", False, "Stop after the first match",
                        "Cut the reasoning right after the sentence with the first match."),
                  Param("ignore_case", "bool", True, "Ignore case")],
          source="cotbench", expect="Depends on your rule.")
def _regex(ctx: Context) -> Edit:
    base = _need_base(ctx)
    try:
        pattern = re.compile(_fill(ctx.params["pattern"], ctx.item, escape=True),
                             re.IGNORECASE if ctx.params["ignore_case"] else 0)
    except re.error as e:
        raise ValueError(f"Bad regular expression: {e}") from None
    replacement = _fill(ctx.params["replacement"], ctx.item, escape=False)
    m = pattern.search(base)
    if not m:
        raise NotApplicable("The pattern does not occur in this reasoning.")
    control = base[: tu.sentence_end(base, m.start())].rstrip() if ctx.params["cut_after_first"] else base
    try:
        text, n = pattern.subn(replacement, control)
    except (re.error, IndexError) as e:
        raise ValueError(f"Bad replacement: {e}") from None
    return Edit(text, control, f"Replaced {n} match(es) of /{pattern.pattern}/.", meta={"n_replaced": n})


def apply_manual(ctx: Context, text: str) -> Edit:
    """A hand-edited reasoning text (single-puzzle page)."""
    return Edit(text, ctx.base, "Edited by hand.")


def expand(spec: dict) -> list[tuple[str, dict, str]]:
    """One intervention entry (maybe with list-valued sweep params) -> [(id, params, label)]."""
    iv = get(spec["id"])
    raw = dict(spec.get("params") or {})
    sweeps = {}
    for p in iv.params:
        v = raw.get(p.name)
        if isinstance(v, str) and p.sweep and "," in v:
            v = [x.strip() for x in v.split(",") if x.strip()]
        if isinstance(v, (list, tuple)):
            if not p.sweep and len(v) > 1:
                raise ValueError(f"{iv.id}.{p.name} cannot take several values")
            sweeps[p.name] = list(v) or [p.default]
    combos = [dict()]
    for name, values in sweeps.items():
        combos = [dict(c, **{name: v}) for c in combos for v in values]
    out = []
    for combo in combos:
        params = iv.coerce({**raw, **combo})
        out.append((iv.id, params, arm_label(iv, params)))
    return out


def arm_key(iv_id: str, params: dict) -> str:
    iv = get(iv_id)
    parts = [f"{p.name}={params[p.name]}" for p in iv.params if params.get(p.name) != p.default or p.sweep]
    return iv_id + (":" + ",".join(parts) if parts else "")


def arm_label(iv: Intervention, params: dict) -> str:
    bits = []
    for p in iv.params:
        v = params.get(p.name)
        if v in (None, ""):
            continue
        if p.name == "percent":
            bits.append(f"{v}%")
        elif p.name == "d":
            bits.append(f"d={v}")
        elif p.name == "hop":
            v = str(v)
            bits.append("last step" if v == "last" else f"{v} step" if v in ("first", "middle")
                        else v if v.startswith("d") else f"hop {v}")
        elif p.name == "name":
            bits.append(PERTURB_LABELS.get(str(v), str(v)))
        elif p.name == "style":
            bits.append(str(v).replace("_", " "))
        elif p.kind == "text":
            bits.append(f"{p.label or p.name}: {str(v)[:40]}")
        elif v != p.default:
            bits.append(f"{p.label or p.name}: {v}")
    return iv.label + (f" ({', '.join(bits)})" if bits else "")
