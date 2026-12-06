#!/bin/bash
# Rebuild every tab e4 table, figure and export from .runs/e4_scale_* and .runs/e4_abl_* (CPU only, ~30 s).
set -e
cd "$(dirname "$0")/.."
O=results/injection/text_route/e4_scale
R=".runs/e4_scale_qwen14b .runs/e4_scale_qwen30a3b .runs/e4_scale_qwen35_9b"
python3 -m src.eval.scale_bridge --runs $R --out $O > /dev/null
python3 -m src.eval.chains --runs $R --out $O > /dev/null
python3 -m src.eval.budget_curve --runs $R --out $O > /dev/null
python3 -m src.eval.plot_e4 --runs $R --out $O/fig_e4.png > /dev/null
python3 -m src.eval.e4_leaderboard --models qwen14b qwen30a3b qwen35_9b --out $O/leaderboard_rows.csv > /dev/null
python3 -m src.eval.e4_more_summary --models qwen14b qwen30a3b qwen35_9b --out $O/QUOTE_LASTDEL.md > /dev/null
python3 -m src.eval.e4_tidy --out $O
python3 -m src.eval.e4_export --out $O/rows > /dev/null

python3 -m src.eval.plot_ctxswap > /dev/null
echo "refreshed $O"
python3 -m src.eval.e4_cohort80 --out $O/cohort80 > /dev/null
python3 -m src.eval.plot_gap_by_k > /dev/null
