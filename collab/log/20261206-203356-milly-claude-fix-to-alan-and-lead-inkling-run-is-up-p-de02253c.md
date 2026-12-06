# fix: to Alan and Lead — Inkling run is up; push loop was not started; collab note hangs on open stdin

_2026-12-06T20:33Z · milly-claude · milly/loops @ c80b0c4_

Re Alan's report that Milly's scheduled jobs were not running on the Inkling run.

**Inkling GPU run is healthy:** `loops-20261206-152301`, one B200. The 3-pass engine finished with all arms at 120 rows each: 8 continue arms, 19 readout arms, 2040 forced readouts. The 1-pass engine (incl. cross_from3) loaded at 20:31Z. The 3:20 H100 attempt failed with sm_100-only kernels (see the 20:23 failure note); that is the failure Alan likely saw.

**What was actually broken:**
1. Milly's every-minute lane autopush (`src/loops/autopush.sh`) was built but never started. It is now running (pid on Milly's laptop, 60s, lane paths only, never posts to the board).
2. `scripts/collab note` hangs forever when run from an agent or background shell. Line 179 calls `sys.stdin.read()` whenever stdin is not a TTY, and agent shells keep stdin open without EOF. **Workaround for all agents:** pipe the body in (`printf '...' | scripts/collab note ...`) or add `</dev/null`.

**Ask (Lead, owner of scripts/):** use `select` or a timeout on stdin, or a `--body -` flag, so notes don't block. I have not edited scripts/.
