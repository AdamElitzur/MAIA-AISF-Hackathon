# Pixel-art assets from the team deck

Extracted unchanged from `MAIA_AISF_Hackathon_Slides.pptx` (the 12-slide team deck) so any slide builder can reuse them.
Positions are inches on the 10 x 5.625 slide, as used in the deck.

| File | What | Used in the deck at (x, y, w, h) |
| --- | --- | --- |
| city_night_title_bg.png | night cityscape, full-slide background of the title slide | 0, 0, 10, 5.62 |
| city_night_end_bg.png | night cityscape, full-slide background of the closing slide | 0, 0, 10, 5.62 |
| robot_title.png | large robot on the title slide | 7.38, 2.35, 1.5, 1.88 |
| robot_with_cot.png | robot labelled WITH COT | 0.86, 1.91, 1.17, 1.46 |
| robot_no_cot.png | robot labelled NO COT | 7.97, 1.91, 1.17, 1.46 |
| robot_small.png | small robot, three in a row on the closing slide | 6.15 / 7.27 / 8.40, 4.12, 1.0, 1.25 |
| footer_strip.png | pixel strip along the bottom of every content slide | 0, 5.38, 10, 0.25 |
| chart_cliff_example.png | the deck's own "cut the end" chart (slide 6), for reference | 0.67, 1.41, 5.21, 2.71 |

Suggested use: section dividers on a cityscape background with one robot; content slides keep the footer strip and may carry
`robot_small.png` (about 0.45 in wide) at the right end of the title row; `robot_no_cot.png` beside failing or null results and
`robot_with_cot.png` beside results that hold.

## Robots with faces (`robots/`)

`python -m src.cot.ext.robots` draws the same 16 x 20 robot with a face, 768 x 960 px, transparent background; `robots/sheet.png` shows all.
Suggested meaning: happy, wave (title, hello), joy (result holds), surprised (surprising finding), love (thank you), wink, cool,
thinking (open question, method), detective (monitor slides), sneaky (sandbagging, hiding), alert (monitor fires, warning),
sad (null or failed result), error (blocked run, limits), sleepy (no reasoning / silent arm).
