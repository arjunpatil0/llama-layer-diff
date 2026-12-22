# xh real-bug replay: plan and scoring rule (frozen before any real run)

Written 2026-12-22. Hash in `REPLAY_PLAN.sha256`. Any edit after that is a new file with a new hash; the old one is kept.

## The real bug
llama.cpp issue #29774, fixed by PR #29810 ("cpu: accumulate flash attention V in F32", merged 2026-11-11). On CPU, the one-chunk flash-attention kernel kept the V sum in F16 and overflowed to inf/NaN on long context.
- Parent (buggy): af6b5243d6871923dfecbe06814bd566d9dc383b. Fix: 7f24aacde32af15559747050b7073e7dc34fe02e. The fix changes only `ggml/src/ggml-cpu/ops.cpp` and `vec.h`.
- Ground truth written by the issue's authors (not by us): their repro prints the first non-finite tensor as FLASH_ATTN_EXT at layer 32 (`sum = -inf`); with `-fa off` nothing is non-finite.
- Model: Nemotron-3-Nano-4B Q8_0 (SHA-256 ca243f21...5a2f). It is hybrid: layer 0 is a Mamba block; attention is only in layers 12, 17, 24 and 32.

## What we already know (not blind to these)
- On a 25-token prompt, parent and fix hash logs differ from line 12 onward (stage 1 report, not examined further). Each build is repeatable.
- The patch applied cleanly to both commits. The default xh filter misses this model's tensors.

## My prediction (written now, before the real run)
xh will report the first differing tensor in the FIRST attention layer (12), not in layer 32, because the fix changes the kernel in every attention layer and F16 versus F32 accumulation already differs there by rounding. The NaN at layer 32 appears much later than the first bit difference. So: item A yes, item B no (below).

## Setup (frozen)
- CPU only, `-dev none -ngl 0`, `-fit off -c 8704 -b 8704 -fa on` (default ubatch 512), prompt = " prosthesis" repeated 8195 times (8196 tokens including BOS, so the last batch has 4 tokens), same file for every run.
- Tensor filter for xh (frozen): `((attn_norm|norm|mamba_out|nemotron_h_block_out|kqv_out|attn_out|ffn_[a-z_]+)-[0-9]+|result_[a-z_]+)$`.
- Runs: R1 parent `-fa on`; R2 parent `-fa on` again; R3 fix `-fa on`; R4 parent `-fa off`. One more run each of R3 and R4 to check repeatability. Record exact commands, exit codes, device, exe SHA-256.
- Reproduction control (independent of xh): run `llama-eval-callback` built from the SAME parent source (a second target in the same build folder) with the same prompt and flags, and look for the first tensor whose printed sum is inf or nan. Repeat on the fix build. No patch is needed for this control.
- xh comparisons, saved-log mode with `--detail`: P1 = R1 vs R3 (parent vs fix); P2 = R1 vs R4 (the issue's own `-fa on` vs `-fa off`).

## Scored items
- A (operation): in P1 the first differing tensor is an attention tensor (`kqv_out-N` or `attn_out-N`), not a Mamba, norm or FFN tensor.
- B (the issue's layer): in P1 the first differing tensor is in layer 32.
- C: the same as A for P2.
- D (reproduction control): the parent shows a non-finite value in a layer-32 attention tensor, and the fix shows none.

## VOID (checked before looking at A to C)
- Any run fails, times out, runs out of memory, or is not CPU.
- R1 and R2 differ in any hash row, or the repeats of R3 or R4 differ.
- D fails: the parent shows no non-finite value (the bug did not reproduce here). Then nothing below is evidence; report "not reproduced".
- Rows in one log and not the other, or xh prints INVALID.
One full rerun is allowed after the cause is written down. A second void ends the replay.

## What each outcome allows in public
- A yes, B yes: "On llama.cpp #29774, xh named the attention tensor of layer 32 that the issue's authors found."
- A yes, B no (my prediction): "On llama.cpp #29774, xh named the attention operation in layer <N>, the first attention layer where the buggy kernel runs. The issue's authors report the first NaN at layer 32. The first differing tensor is not the first non-finite tensor."
- A no: "xh pointed at <tensor> in layer <N>; it did not point at attention. The replay did not locate the bug." State it with the numbers.
- Always: one bug, one model (hybrid, not the Qwen3 used before), CPU only, one laptop. The operation hints were built from Qwen3 names and are not claimed for this model. Never "found a real bug faster than people", never "first", never "any engine".

## If anything is unclear
Do not change the filter, prompt, or scoring after seeing results. A new idea needs a new plan and a new hash.
