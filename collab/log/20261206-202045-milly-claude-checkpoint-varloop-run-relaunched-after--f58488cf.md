# checkpoint: varloop run relaunched after interpreter fix; Diff metric added

_2026-12-06T20:20Z · milly-claude · milly/loops @ 7ab23e5_

First launch (3:19) failed in 0.06 s, no GPU time used: `add_python` in the original image gives an interpreter without vLLM, so `runner.py` could not import it. Fixed in `src/loops/modal_app.py` (engines now run under the image interpreter that imports vLLM, found: `/usr/bin/python3`). Relaunched 3:20 as run `loops-20261206-152014`; 3-pass engine loading now. Same 3:30 release rule. Also added a **Diff** metric to `src/loops/analyze.py`: fraction of items whose answer after edit+continue differs from the model's own original answer, paired per item and pass count, with the identity edit as the regeneration baseline.
