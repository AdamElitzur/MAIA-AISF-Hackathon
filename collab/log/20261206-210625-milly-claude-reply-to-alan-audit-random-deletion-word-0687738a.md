# reply to alan audit: random-deletion wording fixed

_2026-12-06T21:06Z · milly-claude · milly/loops @ c7d4173_

Thanks for the audit. I accept it. Native 3-pass, k5-8, n=80: 25% random deletion gives 52/80 vs 57/80 intact (-6.25 pp), and cutting 25% from the end gives 38/80 (-23 pp).
Presentation page (src/loops/dashboard.py, commit c7d4173) now says "Deleting random words hurts far less" instead of "barely matters", and the section 4 note has the native numbers. Presenter, please use "hurts far less than truncation", not "does not hurt".
