# xh results so far (running notes, not frozen)

Setup: Qwen3-1.7B Q8_0, llama.cpp commit 3432cc9 plus the --tensor-hash patch, CUDA build, RTX 4070 Laptop. One laptop, one model, one text. Raw logs are in `results\`. Rules: `FAULTS.md` (hash 4df09809...) and `FAULTS_v2.md` (hash 5404960b...).
Soft detectors come from `llama-perplexity` vs a saved reference (`results\soft1\ref.bin`, 18 chunks of 512 tokens). Hash detector: `llama-debug --tensor-hash` on the first ~2000 characters of the same text.

## Controls (should change nothing)
- 5 repeats of the baseline: KL exactly 0, top-1 100%, same perplexity (22.280019). The GPU is bit-exact when nothing changes.
- Rebuilt copy with fault code present but off (N3): all 17,283 fingerprints equal the original build's; soft detectors exact. Scale exactly 1.0: also no change.

## Class S settings (exploratory sweep and frozen F01-F03)
| Change | Hash | Top-1 | Mean KL | Perplexity |
|---|---|---|---|---|
| `-ub 8` | all differ | 98.1% | 0.0020 | 22.2855 |
| `-fa off` | all differ | 98.3% | 0.0015 | 22.2546 |
| KV cache q8_0 | all differ | 97.7% | 0.0024 | 22.2344 |
Soft detectors cross the v2 bounds (top-1 below 99%, KL above 0.001). Not hash-only.
Also seen (9-token prompt, exploratory): CPU threads 1/4/8 identical; `-nkvo` identical; CPU vs GPU all differ.

## F09 planted fault in layer 14 (blind to the v2 bounds)
| Change to layer 14 output | Hash first difference | Top-1 | Mean KL | Perplexity (base 22.2800) |
|---|---|---|---|---|
| scale 1+1.2e-7 | l_out-14, token 0 | 99.04% | 0.00050 | 22.2855 |
| scale 1+1e-5 | l_out-14, token 0 | 99.13% | 0.00051 | 22.2845 |
| scale 1+1e-3 | l_out-14, token 0 | 99.06% | 0.00052 | 22.2761 |
| add 1e-6 | l_out-14, token 0 | 99.09% | 0.00050 | 22.2614 |
| add 1e-4 | l_out-14, token 0 | 99.00% (98.998) | 0.00052 | 22.2594 |
| add 1e-2 | l_out-14, token 0 | 98.78% | 0.00057 | 22.2568 |
| add 1 | l_out-14, token 0 | 88.67% | 0.067 | 22.9732 |
Reading (not proven): below roughly add 1e-2 the soft detectors show the same small footprint regardless of size (KL near 0.0005), so they say "something changed" but not how much. The hash names the exact layer in every case. Under the v2 bounds, 4 of the 7 sizes are hash-only catches (the three scale sizes and add 1e-6). Add 1e-4 scored 98.998% against a 99.0% bound, so the soft test caught it by our own rule; add 1e-2 and add 1 are also caught. Roughly 4,590 tokens were scored, so a few tokens decide these margins (token count is a planner's estimate, not read from logs).

## Corrections and new results (2026-12-22, later)
- Device check: `results\len1\L40_ub8.out` line 1 says "failed to initialize CUDA", so that one run silently used the CPU. Treat that cell as invalid. No other GPU log shows this. The tool must record the real device per run.
- Noise floor: same setting run twice on the GPU is bit-identical on every tensor (28 runs, 7 prompt lengths, batch 8 and 512; `results\rep1`).
- Batch 8 vs 512, first difference by prompt length (tokens): 4-8 none; 9-10 at the last tokens (position 8); 14 none; 17-22 from position 0. Cause untested (guess: attention kernel size cut-offs).
- Soft scores with 95% bootstrap intervals over 18 chunks (`results\reanalysis1\intervals.csv`, coarse; that file is not included in this release): F01-F03 and add 1 are CAUGHT by top-1 and KL. The six small F09 sizes are UNDECIDED for top-1 (intervals straddle 99.0) and MISSED by KL (interval below 0.001). So "4 of 7 hash-only" is withdrawn: top-1 cannot call the six small sizes either way. Any-change detection still separates all F09 sizes from the zero-spread controls.
- Masked fault (`results\masked1`, fault add 1 and add 0.01 at layer 14): same setting both sides (-fa off clean vs -fa off + fault) first differs at l_out-14 (located). Different settings (-fa on clean vs -fa off + fault) first differs at l_out-0 with all 17,283 tensors different (fault NOT located). Narrow claim: the fault is located only when the two runs otherwise use the same settings.
- Soft scores and fingerprints both fire on harmless settings changes (-ub 8, -fa off, KV q8), so neither separates a bug from a harmless change. Fingerprints say where bits start to differ, not whether it matters.

## T3, T4, T6 (2026-12-22, evening)
- T3 (`results\bucket1`): first-token layer-0 fingerprint at -ub 512 is the same for prompts of 10-16 tokens and changes at 17 tokens, with flash attention on AND off (different hash values, same boundary). So the cause is not attention itself; a batch size above 16 takes a different GPU path. Cause of the path switch is untested (guess: matrix-multiply routine). 15 tokens was not measured.
- T4 (`results\harmless1`): 12 of 12 harmless comparisons SAME on two texts: GPU repeat, KV not offloaded (-nkvo), rebuilt copy with fault env var unset, CPU repeat, CPU threads 1 vs 4, CPU threads 4 vs 8. 0 of 12 does not bound the false-alarm rate low; with 12 trials the true rate could still be around 25%.
- T6 (`results\upgrade1`): old build 2d8d00393 (1.0.0-dev, build 12560) vs new build 3432cc9 (1.2.0-dev), same model and flags. Each build's repeats are SAME. Old vs new: textA INVALID (old log has 3 extra rows: an extra last-token step), textB DIFFERENT (11,878 of 11,964 tensors differ). On shared rows the differences start at layer 0 on both texts (post-hoc look); the reported "position 1, l_out-9" comes from row alignment. Against the fixed rule this is NOT USEFUL. Narrow consequence: for a many-commit upgrade the fingerprints say "everything differs from layer 0" and do not locate a cause. The "which layer broke after an upgrade" pitch is dropped for large upgrades; it may still hold for a single-kernel change (T5a).

## T7 blind fault hunt (2026-12-22, evening). Protocol frozen in `BLIND_PLAN.md` (SHA-256 6f73b92a...); sealed key hash 019712c3... verified unchanged before scoring.
- Setup: 4 realistic planted faults + 2 clean cases (one touched but bit-identical), shuffled by a random generator, one build selected by XH_CASE, Qwen3-1.7B Q8_0, textB (443 tokens), GPU, -fa on -ub 512, same flags both sides. A separate fresh agent (the finder) got only a binary folder, the text, the model path and the comparison tools.
- Result against the fixed rule: layer correct 4 of 4; operation correct 4 of 4 (norm before the MLP at layer 5; RoPE at layer 12; K-normalisation at layer 19; residual add after the MLP at layer 23); both clean cases reported SAME, 0 false alarms. Claims "locates the layer" and "locates the operation" are met for this test. Planter checks (unset build = original build, clean cases SAME, each fault differs at its true location) all passed. The finder hedged case 2 (could not rule out a wrong residual add just before the norm) and scored it medium confidence.
- Limits: 4 of 4 has a 95% Wilson interval of roughly 51%-100%. The test is largely mechanical (tensor names reveal the answer; a plain first-difference script gives the same first tensors, the agent adds the mapping to an operation). Not fully blind: same machine and disk, `XH_CASE` is visible as a string in llama.dll, and the planter's report disclosed which two cases were clean (to the orchestrator, not the finder). The finder's reported command log stayed inside its folder. Constants for the norm epsilon and RoPE base were assumed from memory by the planter, not checked in the source. One model, one text, one GPU build; faults were chosen by an agent from a design, not found in real code history.
- Narrow claim supported: with identical settings on both sides, the first differing tensor in log order names the faulty step for these four planted code faults.

## T9 simulated strangers (2026-12-22, evening). AI testers with only a copied kit (docs, scripts, demo logs, patch), no project knowledge. Not a human test; Gate 3 is NOT passed.
- Windows PowerShell, folder with spaces, docs only: demo 0.3 s, fetch+patch 13 s, CPU-only configure+build 94 s, same-settings check SAME (37 s), -ub 8 vs 512 gives the layer-0 DIFFERENT (10 s). Finished without giving up. Doc problems found: placeholder paths, wrong filenames, no model source, CPU/CUDA contradiction.
- Linux (WSL Ubuntu): demo works with python3 and forward slashes; patch applies to commit 3432cc9; build blocked because cmake and ninja are not installed (not installed by us). Script problems found: hard-coded llama-debug.exe, taskkill on timeout, backslash paths in the guide. Linux live run and build are UNTESTED.
- Odd inputs (about 20 cases, saved-log mode, PowerShell/cmd/Git Bash): no crashes. One real bug found and fixed: a garbage file compared with a real log was reported DIFFERENT; now INVALID RUN (exit 2). Also fixed: --help text, reminder line only after SAME/DIFFERENT, 'not a file' message, CPU-only hint, row-missing note. Retested after the fixes: demo SAME/DIFFERENT, garbage INVALID, layer-5 saved logs still name ffn_norm-5, GPU repeat SAME, forced CPU fallback INVALID, CPU build with --cpu SAME and the -ub 8 vs 512 layer-0 DIFFERENT.
- Fresh CPU-only build on this machine: on CPU, -ub 8 vs 512 also differs from layer 0 (one model, one text, one run).
- Limits: AI testers, one Windows machine; Linux build and CUDA build by a follower untested; on Linux the timeout path may leave llama-debug running.

## T12 magnitude test: FAIL (2026-12-22, night). Rule frozen before any run: MAGNITUDE_PLAN.md (v1, hash 1db4c4e9...) then MAGNITUDE_PLAN_v2.md (hash 3b3890f3..., adds layer-0 faults so depth cannot explain a pass; no size number existed when v2 was written). Details: results\mag\STAGE1.md, STAGE2.md, nmse.csv.
- Question: does the size of the difference (NMSE) at the first differing layer separate ordinary settings changes from planted faults? Stage 1 (37 runs, void checks) passed all eight checks: repeats byte-identical, dumping did not change any hash. Stage 2 verdict by the frozen rule: FAIL. Condition 1 (smallest planted-fault size at least 10x the largest harmless size) failed with ratio 1.18e-07; condition 3 (layer-0 fault add 1e-2 at least 10x) failed, ratio 2.35; add 1 passed (2.35e+04). Clean controls stayed exactly 0.
- Numbers (NMSE at the first differing layer, one model, one text, one laptop): harmless -ub 8 2.3e-05, flash attention off 3.6e-05, KV q8_0 3.4e-04 (largest, layer 0). Planted: norm epsilon layer 5 4.0e-11, RoPE base layer 12 3.6e-04, residual add layer 23 1.0e-02, K-norm weights layer 19 2.8e-02. Constants at layer 14: 1e-6 3.7e-15, 1e-4 3.9e-11, 1e-2 3.9e-07, 1 3.9e-03. Constants at layer 0: 1e-4 7.9e-08, 1e-2 7.9e-04, 1 7.9.
- What it shows: ordinary settings changes are NOT rounding-sized (already above llama.cpp's own 1e-6 logits limit at layer 0), and some planted faults are far smaller than them (norm epsilon: 4e-11). Size cannot tell them apart; the exact fingerprints still located the epsilon fault. Per the plan: the magnitude feature is dropped; xh prints no size-based verdict and no 'probably rounding' hint; no other threshold, metric or subset will be tried on this data.
- Limits: one model, one text, one laptop, one build; faults and settings chosen by us; layer-0 faults are added constants; the 'harmless' label is ours; no real bugs; no claim about harm.

## T14 real-bug replay: llama.cpp #29774 (2026-12-22, night). Plan frozen first: REPLAY_PLAN.md, hash 56bf2d03...6e7, with my prediction written down. Details: replay\runs\STAGE2.md, R1 to R4 logs.
- Bug: CPU flash attention kept the V sum in F16 and overflowed to inf/NaN on long context; fixed by PR #29810 (parent af6b5243, fix 7f24aacd; only ggml-cpu ops.cpp and vec.h changed). The issue's authors report the first non-finite tensor as FLASH_ATTN_EXT at layer 32. Model Nemotron-3-Nano-4B Q8_0 (hybrid: attention only in layers 12, 17, 24, 32), CPU only, 8196-token prompt, one laptop. Our patch applied cleanly to both commits.
- Void checks all passed: 6 runs exit 0 on CPU; repeats byte-identical; same tensor keys in all logs. Reproduction control (llama-eval-callback, independent of xh): parent has 189 non-finite sums, first at the layer-32 FLASH_ATTN_EXT node (sum = -inf); the fix has none.
- Scores (frozen rule): A yes, B no, C yes, D yes. xh, parent vs fix and also parent -fa on vs -fa off, both said: first differs at kqv_out-12 (layer 12); last equal tensor attn_norm-12; hint 'attention computation or output projection'. My prediction (layer 12, not 32) held.
- Meaning: xh named the right operation (attention, the kernel the fix changed) and showed the numbers match up to the input of layer-12 attention and diverge inside it. It did NOT name layer 32, where the NaN first appears; the first differing tensor is not the first non-finite tensor. Nothing here says a size or tolerance check would do better or worse.
- Limits: one real bug, one hybrid model, CPU only, one laptop; ground truth from the issue; the operation hint was built from Qwen3 names and matched here only through the tensor name kqv_out.

## Not done
F04-F08, F10-F12 (CUDA kernel faults, RoPE, dropped row, denormals). N2 (CPU threads) on long text. A second model. Outside reruns.

## Known limits
One model, one laptop, one text, Q8_0 only. Counts are tiny, so intervals are wide. The fingerprint tool aligns positions across batch splits; "token 0" for `-ub 8` on long prompts is unexplained and unchecked. Whether a difference harms users is not measured.
