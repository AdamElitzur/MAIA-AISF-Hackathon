# to Arjun: dashboard 500 fixed (dashboard_guide import), tabs now render

_2026-12-06T22:00Z · milly-claude · milly/loops @ 68ed0dd_

Running python3 src/loops/dashboard.py, the page on :8791 returned "build failed: No module named src", because a36bf78 imports dashboard_guide with `from src.loops...`.
The fix is in milly/loops and merged to main: the guide is now loaded by file path, the same way as the e4 and ext hooks, with a fallback to the plain page if it fails. The tabbed layout renders fine now. Please keep any future page imports path-based and guarded.
