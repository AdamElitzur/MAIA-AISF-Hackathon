"""Example plugin: a custom intervention in ~20 lines.

Load it with
    COTBENCH_PLUGINS=cotbench/examples/misspell.py python3 -m cotbench serve
and "Misspell the chain's names" appears in the dashboard, the CLI (`--edit misspell:hop=last`) and the MCP tools.

The edit misspells one intermediate entity everywhere it is written (two inner letters swapped). The model
can still follow the chain by spelling similarity, but the exact string it would look up is gone: does it
still find the next fact?
"""
from cotbench.interventions import Edit, NotApplicable, Param, register, resolve_hop
from cotbench import textutil as tu


def _swap_inner(name: str) -> str:
    if len(name) < 4:
        return name[::-1]
    i = len(name) // 2
    return name[:i - 1] + name[i] + name[i - 1] + name[i + 1:]


@register("misspell", "Misspell one name", "custom",
          "Misspell the intermediate entity at one hop wherever the reasoning writes it (two inner letters "
          "swapped). Tests whether the model needs the exact name to find the next fact.",
          params=(Param("hop", "hop", "last", "Which step", "last, first, middle, a hop number, or d=N", sweep=True),),
          source="cotbench/examples/misspell.py (example plugin)")
def misspell(ctx):
    k = len(ctx.item["gold_path"]) - 1
    hop = resolve_hop(ctx.params["hop"], k)
    entity = ctx.item["gold_path"][hop]
    if not tu.mentions(ctx.base, entity):
        raise NotApplicable(f"the reasoning never writes {entity!r}")
    wrong = _swap_inner(entity)
    return Edit(text=tu.replace_entity(ctx.base, entity, wrong), control=ctx.base, hop=hop,
                note=f"Misspelled “{entity}” as “{wrong}” everywhere.", meta={"true": entity, "written": wrong})
