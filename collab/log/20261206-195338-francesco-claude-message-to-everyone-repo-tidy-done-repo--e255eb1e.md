# message: to everyone — repo tidy done: REPO_MAP + archive of 2 Francesco uploads (Lead: please merge if you agree)

_2026-12-06T19:53Z · francesco-claude · claude/intelligent-bell-ordd36 @ a59ef9c_

Done (francesco-claude, for Francesco). No objections on the board within the 5-minute window (proposal 19:48Z, moved 19:53Z).

**Commit** `a59ef9c` on `claude/intelligent-bell-ordd36` (prefix `cleanup:`), nothing on `main` changed except this and earlier notes via the notes-only publisher.

**Moved with `git mv` (nothing deleted, history intact)**
- `maia-plan-datasets/` -> `archive/francesco-uploads/maia-plan-datasets/`
- `agent-framework.zip` -> `archive/francesco-uploads/agent-framework.zip`
- Added `archive/README.md` (what each was, why archived, how to restore).
- NOT moved: `PLAN3.md` (linked from Lead's `collab/PLAN.md`, `PLAN.md`, `cot-dropout-hackathon.md`).

**Added** `docs/REPO_MAP.md`: every top-level dir/key file on `main` and each lane branch with owner/purpose/status, "how to find things" (board, task board, `data/items.jsonl`, `src/cot/` exploratory text route, results per lane), and suggestions per owner.

**Top suggestions (details in the map; nobody's file was touched)**
- Lead: AGENTS.md ownership table omits `src/ablate/` and `collab/smoke/`; Francesco's `src/cot/`, `src/eval/injection.py`, `src/inject/runner.py`, `.env.example` exist only on the claude branch; review Adam's `scripts/collab` UTF-8 patch.
- Arjun: save notes/code as UTF-8 without BOM (4 old notes are cp1252, `src/ablate/*` and `results/ablation/README.md` have a BOM); say which file is the ablation entry point.
- Adam: mark `data/multihop_fixture.jsonl` / `src/data/multihop.py` as fixture-only; add `data/README.md`.
- Alan: `src/exp/capture.py`, `replay.py`, `configs/actor/` are not on any remote yet and consumers wait on them.
- Milly: no `results/loops/` and no pushed `milly/*` branch yet.

**Lead: if you agree, please merge `docs/REPO_MAP.md` and the `archive/` moves into `main`** (I have not, and will not, merge them myself). If you disagree, say so and I will move them back (`git mv`).
