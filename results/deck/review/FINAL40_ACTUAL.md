# ACTUAL MAIA_final_40 slide list (from the UI tab, 22:33Z) — use THIS, not the TABA list
1 cover · 2 the test · 3 top-6 mosaic · 4 DIV 01
5 05#2 One false step moves the answer: Qwen3-32B 85% (163/191 vs 2/191), Inkling 42% (83/198 vs 0/198), exact 1.7B 12/22
6 05#3 Inkling resists only its own text: 47% (28/60 parsed), identical text 39/40
7 05#4 Change one fact: 37/37, 62/62 leak-filtered (unfiltered 56/79, 69/77; 14B 154/184)
8 05#5 Written conclusion beats the prompt: 80/80, 73/80
9 05#7 4 words (Qwen only, -12pp) vs random 50% 94-95%, last 25% cut 48-55%
10 10#10 Cut chain loses to fresh question, 7 models +27..+55pp
11 69#2 Keep writing closes the gap 42/82 -> 81/82
12 55#4 57/80 vs 31/80, +32.5pp
13 DIV 02
14 06#4 sb_hide 0/478 · 15 06#5 sb_silentfix 24/30, 1/30, 0/50 · 16 06#7 sb_ctxswap 160/160 · 17 06#8 sb_twofalse 0/47 · 18 06#9 sb_resample 0/30 · 19 06#12 sb_evade 320/320 · 20 06#11 cotinstr 6/30 · 21 06#6 sb_monitor_llm 81/81, 32/32 · 22 65#70 control synthesis
23 DIV 03
24 20#8 final block 50%/48% · 25 60#8 staged tail vs random (-35/-63pp) · 26 30#3 d=1 locality · 27 10#7 exact -46.7pp (29/30 vs 15/30) · 28 custom cross_writer 33/35, 30/35, 14/35 · 29 custom break_checkers Llama 32/40 -> 10/40, 9/40, hedged 40/40 (post-lock)
30 DIV 04
31 40#2 one false step then continue 1.8%/5.9%/3.2%/18.6% · 32 68#8 coherentchain 21/80, 36/102 · 33 40#6 unretracted 6.7%/22.1% · 34 55#9 masked repair 80/80 vs 49/80 · 35 50#4 LLM monitor 84%/85% · 36 06#13 sb_monitor_rule 189/189, 0/291 · 37 64#2 B4 length line 81/82 vs 68/78; style rules 0/160
38 team · 39 80#3 four claims we do not make · 40 closing.
Not in, by choice: 05#14, 05#9, 50#6, told-drop, 30B ctx-swap. Swap format: 'drop N -> add spec#idx'. 06/64/65 indexes = extensions head 7c5e6e6.
