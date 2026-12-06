"""`python3 -m cotbench <command>`: the cotbench command line (see cotbench/cli.py).

    python3 -m cotbench                  # short help, starting with `python3 -m cotbench serve`
    python3 -m cotbench serve --open     # dashboard + JSON API on http://localhost:8899
    python3 -m cotbench eval qwen32b     # CoT reliance scorecard
    python3 -m cotbench --help           # every command
"""
import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
