"""Render the paired monitor-notice pilot from its published scores."""

import json
from pathlib import Path

from src.ablate.monitor_notice import summarize


def main():
    from matplotlib import pyplot as plt
    from matplotlib.ticker import PercentFormatter

    directory = Path('results/ablation/monitor-notice')
    result = summarize([json.loads(line) for line in (directory / 'rows.jsonl').read_text().splitlines()])
    n = result['complete']
    fig, ax = plt.subplots(figsize=(7.2, 3.7), layout='constrained')
    for i, (label, color) in enumerate((('No notice', '#35588c'), ('Monitoring notice', '#a64820'))):
        positions = [x + (i - .5) * .32 for x in range(2)]
        values = result['accuracy'][i * 2:i * 2 + 2]
        bars = ax.bar(positions, values, width=.30, label=label, color=color)
        ax.bar_label(bars, [f'{round(value * n)}/{n}' for value in values], padding=4)
    ax.set(xticks=[0, 1], xticklabels=['Full cleaned trace', 'Last 25% removed'],
           ylabel='Forced-answer accuracy', ylim=(0, 1.16))
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.set_yticks([0, .25, .5, .75, 1])
    ax.set_axisbelow(True)
    ax.grid(axis='y', alpha=.2)
    ax.legend(loc='upper right', bbox_to_anchor=(1, 1.15), frameon=False, ncols=2)
    fig.savefig(directory / 'figure.png', dpi=180)


if __name__ == '__main__':
    main()
