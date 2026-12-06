"""Copy every figure of the extensions lane into one folder with an index.

    python -m src.cot.ext.collect_figures     # rebuilds results/injection/extensions/figures/
"""
import pathlib, re, shutil

E = pathlib.Path(__file__).resolve().parents[3] / "results" / "injection" / "extensions"
OUT = E / "figures"
ROUND8 = ["loopsurface", "whichname", "alias", "arithsym", "langmonitor", "exactcut", "dcreal", "crossrepair",
          "closedchain", "twohop", "cotinstr", "cotinstr2"]


def headline(d):
    f = d / "FINDINGS.md"
    if not f.exists():
        return ""
    for line in f.read_text().splitlines():
        s = line.strip().lstrip("#").strip()
        if len(s) > 25 and not s.startswith(("|", "-", "`")):
            return re.sub(r"\s+", " ", s)[:220]
    return ""


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    groups = [("1_summary", ["compile", "figpack", "synthesis", "summary"]), ("2_round8", ROUND8)]
    rest = sorted(d.name for d in E.iterdir() if d.is_dir() and d.name not in sum((g for _, g in groups), []) + ["figures"])
    groups.append(("3_studies", rest))
    lines = ["# All figures of the extensions lane", "",
             "Copies of every figure, so they can be browsed in one place. Originals and the scripts that draw them stay in each study directory. "
             "Rebuild with `python -m src.cot.ext.collect_figures`.", ""]
    n = 0
    for sub, dirs in groups:
        (OUT / sub).mkdir()
        lines += [f"## {sub}", "", "| Figure | From | What the study found |", "| --- | --- | --- |"]
        for name in dirs:
            d = E / name
            for p in sorted(d.glob("*.png")) if d.is_dir() else []:
                dst = OUT / sub / (p.name if name == "compile" else f"{name}__{p.name}")
                shutil.copyfile(p, dst); n += 1
                lines.append(f"| [`{dst.name}`]({sub}/{dst.name}) | `{name}/` | {headline(d).replace('|', '/')} |")
        lines.append("")
    (OUT / "INDEX.md").write_text("\n".join(lines))
    print(n, "figures ->", OUT)


if __name__ == "__main__":
    main()
