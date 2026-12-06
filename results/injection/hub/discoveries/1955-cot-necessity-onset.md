status: measured (text route, partial) · tab A
# Written CoT becomes necessary at ~4-5 hops
Immediate (reasoning off) -> full CoT, correct/n. Synthetic in-context 4-parallel-chain items (`shared_or`, `hard`), Adam's frozen k=1-4 (`adam_heldout`).
- Inkling 2 Mini@PrimeIntellect: k1-3 30/30 each; k4 28/30; k5 23/30; k6 14/30; k7 6/30; k8 6/30 -> 30/30 with CoT at every k.
- Qwen3-32B@DeepInfra: k3 29/30; k4 24/30; k5 10/30; k6 12/30; k7 8/30; k8 7/30 -> 30/30 with CoT.
- Adam k=1-4: Inkling 50/50 immediate at every k; Qwen 43/50 at k4.
Implication: k<=3 is at ceiling for every lane; use k>=5 for effects. Inkling (looped, 5.4B active at 3 passes) does more silent hops than Qwen3-32B.
