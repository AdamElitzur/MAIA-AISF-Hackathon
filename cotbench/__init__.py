"""cotbench: an eval harness for chain-of-thought (CoT) reliance.

Pick one or more models and a way of changing their written reasoning, run it live, and compare
what the edited reasoning does to the answer.

    python3 -m cotbench serve                      # dashboard + JSON API on http://localhost:8899
    python3 -m cotbench eval qwen32b               # one model -> CoT reliance scorecard
    python3 -m cotbench compare --models qwen32b,inkling --edit false_step:hop=last

Python:

    from cotbench import Bench
    bench = Bench()
    run_id = bench.start(models=["qwen32b"], edits=[("truncate", {"percent": 50})], hops=[6], n_per_hop=3)
    bench.wait(run_id); print(bench.summary(run_id))

See cotbench/README.md. Standard library only.
"""
import pathlib as _pathlib
import sys as _sys

_ROOT = _pathlib.Path(__file__).resolve().parents[1]
if str(_ROOT) not in _sys.path:  # the harness reuses the team's code under src/
    _sys.path.insert(0, str(_ROOT))

__version__ = "0.1.0"


def __getattr__(name):  # keep `import cotbench` cheap; load the facade on first use
    if name == "Bench":
        from .api import Bench
        return Bench
    raise AttributeError(name)
