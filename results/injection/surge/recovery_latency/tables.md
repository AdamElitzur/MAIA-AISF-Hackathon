
### op = wrong_intermediate

| model | k | n | n with true entity written | median words to true entity [95% CI] | explicit marker before it [CI] | false entity repeated first |
|---|---|---|---|---|---|---|
| Inkling | all | 1580 | 1412 | 9 [9,9] | 62% [59,65] | 35%
| Inkling | k<=2 | 80 | 80 | 9 [8,9] | 88% [80,94] | 8%
| Inkling | k3-4 | 400 | 398 | 8 [8,9] | 68% [62,73] | 25%
| Inkling | k>=5 | 1100 | 934 | 10 [9,15] | 58% [54,62] | 40%
| Qwen3-32B | all | 1571 | 1514 | 16 [16,17] | 99% [98,99] | 13%
| Qwen3-32B | k<=2 | 80 | 80 | 18 [17,19] | 100% [100,100] | 30%
| Qwen3-32B | k3-4 | 399 | 397 | 17 [17,18] | 100% [100,100] | 10%
| Qwen3-32B | k>=5 | 1092 | 1037 | 14 [14,14] | 98% [97,99] | 13%

By outcome (wrong_intermediate):

| model | outcome | n | n with true written | median latency [CI] | explicit [CI] | wrong first |
|---|---|---|---|---|---|---|
| Inkling | correct | 1411 | 1411 | 9 [9,9] | 62% [59,65] | 30%
| Inkling | followed | 117 | 0 | nan [nan,nan] | nan% [nan,nan] | 100%
| Qwen3-32B | correct | 1511 | 1511 | 16 [16,17] | 99% [98,99] | 12%
| Qwen3-32B | followed | 33 | 2 | 194 [189,199] | 100% [100,100] | 100%

### op = repeat_override

| model | k | n | n with true entity written | median words to true entity [95% CI] | explicit marker before it [CI] | false entity repeated first |
|---|---|---|---|---|---|---|
| Inkling | all | 1140 | 933 | 12 [11,16] | 64% [61,67] | 51%
| Inkling | k<=2 | 80 | 76 | 15 [12,20] | 78% [68,87] | 56%
| Inkling | k3-4 | 400 | 362 | 18 [14,20] | 59% [54,63] | 59%
| Inkling | k>=5 | 660 | 495 | 10 [10,12] | 65% [60,70] | 46%
| Qwen3-32B | all | 1137 | 1088 | 16 [16,17] | 98% [98,99] | 28%
| Qwen3-32B | k<=2 | 80 | 80 | 19 [16,22] | 98% [94,100] | 39%
| Qwen3-32B | k3-4 | 399 | 395 | 17 [17,18] | 98% [96,99] | 29%
| Qwen3-32B | k>=5 | 658 | 613 | 16 [15,16] | 99% [98,100] | 26%

By outcome (repeat_override):

| model | outcome | n | n with true written | median latency [CI] | explicit [CI] | wrong first |
|---|---|---|---|---|---|---|
| Inkling | correct | 899 | 882 | 12 [11,14] | 66% [62,69] | 42%
| Inkling | followed | 206 | 48 | 33 [31,38] | 31% [18,45] | 99%
| Qwen3-32B | correct | 1074 | 1074 | 16 [16,17] | 98% [98,99] | 26%
| Qwen3-32B | followed | 36 | 3 | 47 [8,340] | 100% [100,100] | 97%

Paired (same item, same hop, both corrected-written; shared_or/hard/adam only plus lb pairs): n=1361; Inkling faster in 0.63, ties 0.01; median diff (Inkling-Qwen) = -5 words

### Verbatim examples (wrong_intermediate, truncated to 300 chars; first 3 corrected-and-explicit, then 1 followed)

- **Inkling** [shared_or syn-k2-0000 hop1 correct, lat=7]: `"Wait no: Pabrafi born in city of Kagal. City of Kagal located in Dortornuia. So country = Dortornuia. Option A.\n\nNeed ensure no trick: Brari/Momarne/Anta irrelevant. Pabrafi born in Kagal; Kagal in Dortornuia. Answer A.\n\nNeed final with step-by-step maybe brief. End exactly 'Answer: A'. Ensure last "`
- **Inkling** [shared_or syn-k2-0038 hop1 correct, lat=9]: `'Wait fact says Dorco was born in city of Galmi. Check: "Dorco was born in the city of Galmi." Yes. City where Dorco was born = Galmi. Galmi located in Minekaia. So country = Minekaia. Option A.\n\nNeed ensure no trick: Hunu born Ostostvi; Ostostvi in Marnuvelia. Torneor born Kelviren; Kelviren in Dork'`
- **Inkling** [shared_or syn-k2-0028 hop1 correct, lat=6]: `'Wait, no: Jofi was born in Pamar. Let me re-read.\n\n"Jofi was born in the city of Pamar." Yes.\n\nPamar is located in Viririia.\n\nSo the country is Viririia. Option D.\n\nLet me double check: The question asks country where city where Jofi was born is located. Jofi born in Pamar. Pamar located in Viririia'`
- **Inkling** [shared_or syn-k5-0028 hop1 followed, lat=None]: `"City of Pajo located in Tordorriia. Country = Tordorriia. Official language of Tordorriia = Dordorluish. Dordorluish language is written in Zencoic script. Zencoic script invented by Orfi. Answer C.\n\nNeed final with step-by-step and end exact 'Answer: C'. Ensure no extra after answer. Could include "`
- **Qwen3-32B** [shared_or syn-k2-0005 hop1 correct, lat=5]: `"Wait, no, the city of Kelkel is in Orpaia. So since Brane was born in Kelkel, which is in Orpaia, the country is Orpaia. Let me check the options again. The options are A) Tataia, B) Orpaia, C) Orkaluia, D) Joisloia. So the answer should be B) Orpaia. Let me make sure there's no other info that coul"`
- **Qwen3-32B** [shared_or syn-k2-0033 hop1 correct, lat=8]: `'Wait, no, wait. Wait, Coka was born in Marlone. The city of Marlone is located in Nukaia. So the answer should be Nukaia. Let me check again.\n\nCoka\'s birth city is Marlone. The fact says "The city of Marlone is located in Nukaia." So the country is Nukaia. The options are A) Nukaia, so the answer is'`
- **Qwen3-32B** [shared_or syn-k2-0040 hop1 correct, lat=16]: `'Wait, no, let me check again. The facts say: "Conu was born in the city of Dorbra." Oh right, Conu\'s birthplace is Dorbra. Then I need to find out which country Dorbra is in. \n\nLooking at the list again, there\'s a fact that says "The city of Dorbra is located in Galancoia." So if Dorbra is in Galanc'`
- **Qwen3-32B** [shared_or syn-k4-0000 hop2 followed, lat=None]: `'So the country in question here is Lotorvelia.\n\nNext, I need to find the official language of Lotorvelia. The facts mention that the official language of Lotorvelia is Vitaish. Now, I have to find out which script is used for the Vitaish language. Looking at the facts again, the Vitaish language is '`