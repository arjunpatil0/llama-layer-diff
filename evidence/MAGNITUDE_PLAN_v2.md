# xh magnitude test: plan and decision rule, v2 (frozen before any size number)

Written 2026-12-22. Replaces `MAGNITUDE_PLAN.md` (v1, SHA-256 1db4c4e9...), which is kept unchanged. This file's SHA-256 is in `MAGNITUDE_PLAN_v2.sha256`. Any later edit means a new version and a new hash.

## Why v2, and what existed when it was written
- Reason: v1's own limits say layer number alone separates the harmless group (layer 0) from the planted group (layers 5-23), so a v1 PASS would not show that size adds anything. v2 adds faults that begin at layer 0, the same layer as the harmless changes. All v1 conditions stay.
- No NMSE or other size number existed. The build agent may write verification dumps for `XH_CASE` 0 and 5 in `results\dump_test`, compared byte for byte only. That folder held no files when we last listed it, just before writing v2. We looked at no dump values.
- Those verification dumps are never used as data here. If they turn out to be unusable, the dump build is fixed and the byte checks repeated before run 1 of this plan. The rule, factor and run list stay the same. If the fix changes the file format or expected row counts described below, a v3 with a new hash is needed first.
- Source check (read only): in `faultsrc\src\models\qwen3.cpp`, lines 174-180, the add applies when `il == (l ? atoi(l) : 14)`, with no special case for 0. So `XH_LAYER=0` with `XH_ADD` adds the constant to `l_out-0`. The `faultsrc_dump` copy of that file is identical. This is from reading, not from a run.

## Hypothesis
The size of the numerical difference at the FIRST differing layer output separates rounding-sized harmless changes from real faults.

## What was already known when this was written (not blind to these)
- H1-H3 differ from layer 0 on earlier texts. The planted cases differ first at layers 5, 12, 23 and 19, and F09 at layer 14. Both clean cases were SAME by hash.
- H1-H3 moved the soft scores more (mean KL 0.0015-0.0024) than the six small F09 changes did (about 0.0005). "Harmless" is our label for ordinary settings. It is not a measured fact.
- Expected weak spot (a guess): case 2 (norm epsilon) and the smallest F09 sizes may be as small as rounding. Case 2 stays in the rule whatever it shows.

## Setup
- Model Qwen3-1.7B Q8_0. Text textB (443 tokens, SHA-256 cf29e517...). One laptop, RTX 4070 Laptop GPU, one local build (`faultsrc_dump`) for every run.
- Flags B: `-ngl 99 -ub 512 -fa on`, plus `--tensor-hash` with the default filter. The warm-up stays on.
- `XH_DUMP_DIR` points to a new, empty folder for each run. `XH_SCALE` is never set. `XH_LAYER` is set only for Z1-Z3. `XH_CASE` and `XH_ADD` are set only where listed.
- Record per run: full command, environment, exit code, device, and SHA-256 of the executable, its DLLs, and every dump file.

## Run list (37 runs)
| Name | Change from flags B | Runs |
|---|---|---|
| N0 | no dump folder, nothing else | 1 |
| BASE | none | 2 |
| C0 | `XH_CASE=0` | 2 |
| H1 | `-ub 8` instead of `-ub 512` | 2 |
| H2 | `-fa off` instead of `-fa on` | 2 |
| H3 | add `-ctk q8_0 -ctv q8_0` | 2 |
| P2, P3, P5, P6 | `XH_CASE=2`, `3`, `5`, `6` (norm epsilon layer 5, RoPE base layer 12, residual add layer 23, K-norm weights layer 19) | 2 each |
| C1, C4 | `XH_CASE=1`, `4` (clean controls) | 2 each |
| A1 to A4 | `XH_ADD=1e-6`, `1e-4`, `1e-2`, `1` (layer 14) | 2 each |
| Z1, Z2, Z3 | `XH_LAYER=0` with `XH_ADD=1e-4`, `1e-2`, `1` (layer 0) | 2 each |

- BASE is the reference for H1-H3, A1-A4 and Z1-Z3. C0 is the reference for P and C1, C4. C0 must be byte-identical to BASE, so there is really one reference.
- The FAULTS files do not list the F09 add sizes. The four above are the ones in `RESULTS.md`. The scale series is not part of this test.

## Reading the dumps
- Files are `g<graph>_l_out-<layer>.f32`. Join the graphs of a run in NUMERIC order (g2 before g10) along the token rows.
- Layers 0-26 must have 443 rows. Layer 27 keeps only the rows needed for output (expected: 1, the last token), so its number is not comparable with the others. The row size must be the model's embedding width, the same in every run.
- The warm-up graph (graph 0) is not used.

## Metrics
a = reference, b = variant, both float32, all sums in float64 over every element of the joined layer tensor.
- NMSE(L) = sum((a-b)^2) / sum(a^2). Same definition as llama.cpp's own logits check (`tools/results/results.cpp`, which fails above 1e-6). That limit is for final logits, so we show it for context only and never use it to decide.
- Secondary: R(L) = mean|a-b| / mean|a|. Reported for every run, never decides. If R orders the groups differently from NMSE, that goes in the same paragraph as the result.
- Not used: maximum relative error, because elements near zero inflate it.
- L1 = the lowest layer number where any element's 32 bits differ between a and b. It is found from the dumps. The hash logs must give the same L1.
- M = NMSE(L1). If no layer differs, L1 = none and M = 0.
- If a variant has NaN or infinity where the reference does not, M = infinity for a planted, F09 or Z run.
- Report NMSE(L) and R(L) for all 28 layers of every variant.

## DECISION RULE
Hmax = the largest M among H1, H2, H3. Pmin = the smallest M among P2, P3, P5, P6.

PASS only if all three hold:
1. Pmin >= 10 x Hmax.
2. C1 and C4 have no differing bit in any layer (NMSE exactly 0).
3. Z2 and Z3 each first differ at layer 0, and each has NMSE(0) >= 10 x Hmax, where the setting that gives Hmax also first differs at layer 0.

Otherwise FAIL. No rounding, no "nearly passed", no dropping a case. Conditions 1 and 2 are v1's rule. Report each condition separately, so a reader can see whether v1 alone would have passed.

Why 10 and not 3: NMSE is a squared quantity, so 3x is only 1.7x in typical error size, while 10x is about 3.2x.
Hmax comes from only three settings and probably understates the real harmless range, so a thin margin would mean little. Condition 3 uses the same factor so that the same-layer test is not easier.

The ratios Pmin / Hmax, Z2 / Hmax and Z3 / Hmax are always published. A ratio between 3 and 10 is a FAIL and is reported with its number.

## F09 sizes
Each size gets one label from the same rule: "separable" if M >= 10 x Hmax, otherwise "not separable". Publish all four with L1, M and M / Hmax, and say which fall below Hmax. They do not change PASS or FAIL.

## Z1
Z1 (add 1e-4 at layer 0) gets the same label by the same rule and is always published. It does not decide: we chose it as a probe of how small a layer-0 change can be and still stand out.

## Depth check (always reported, does not decide)
Harmless M comes from layer 0 and fault M from layers 5-23, so depth could explain a gap. For each planted case also report M divided by the largest NMSE of H1-H3 at that SAME layer. If this is below 10 for any case, the public sentence must add: "For the planted faults this did not hold when compared at the fault's own layer", naming the cases.

## VOID conditions (checked and written down BEFORE any NMSE is computed)
- Any run fails, times out, or lacks a complete set of dumps (missing layer, wrong row count or size).
- Any run's device is not recorded as GPU, including any CUDA start-up failure or CPU fallback.
- The two runs of ANY setting differ in any dump byte or in the hash log, or C0 differs from BASE.
- The hash log of N0 differs from BASE (dumping changed the numbers).
- The first differing layer from dumps and from hash logs disagree for any run.
- A planted, F09 or Z run differs at a layer BEFORE its planted layer.
- NaN or infinity in BASE, C0 or H1-H3.
- None of H1-H3 differs from BASE (Hmax = 0, so there is nothing to separate).
A void allows one full rerun of all 37 after the cause is fixed and written down. A second void ends the test with no result. A PASS or FAIL is never rerun. Void attempts are published.
If a harmless run starts at a layer other than 0, or a planted or Z case differs later than its layer or not at all, that is not void: use M as defined and report it.

## What each outcome allows in public
- PASS allows: "On one model, one text and one laptop, the four faults we planted gave a difference at the first differing layer at least 10x larger (NMSE) than three ordinary settings changes did. At the same layer (layer 0), adding a constant of 0.01 or 1 to the layer output also gave a difference at least 10x larger than those settings changes did." Plus the ratios, the Z1 and F09 labels and the depth check.
- PASS forbids: saying size separates faults in general at the same layer (only these two added constants were tested there), calling Hmax a general threshold, "detects bugs", any error or false-alarm rate, "harmful" or "safe", and any claim about other models, texts, GPUs or real bugs.
- FAIL allows: "Size at the first differing layer did not reliably separate our planted faults from ordinary settings changes in this test", naming the condition and the cases that missed. If only condition 3 failed, say that the later-layer faults separated but the same-layer test did not, so size was not shown to add anything to layer number. FAIL forbids showing only the cases that separated, or changing the factor, metric or case list and calling it this test.
- VOID allows only: "The test was invalid because ...". No size numbers may be used as evidence either way.
- On earlier work, only "we have not found ..." is allowed. Never "first", "only" or "any engine".

## If it FAILS
We drop the magnitude feature. The tool will not print a size-based verdict or hint that a difference is "probably rounding" or "probably a bug", and `RESULTS.md` and any public text will say that we tested the idea and it failed, with all the numbers. We will not search this data for another threshold, metric or layer that would have passed. A new idea needs a new plan, a new hash, and different faults or a different text.

## Limits (repeat with any result)
- For P2-P6, layer number alone already separates them from the harmless changes. Only Z1-Z3 test size at the same layer.
- Z1-Z3 add one constant to every element of the finished layer-0 output. They are not realistic code faults, and their M is set mostly by the constant and the tensor's scale. A real fault inside layer 0 is still untested.
- A fault mixed with a settings change is not tested. There the first difference is at layer 0 and hides the fault.
- One model, one text, one laptop, one build. Three harmless settings, four planted code faults and three layer-0 constants, all chosen by us. No real bugs. Counts are too small for rates.
- Rounding noise may grow through the layers, so a layer-0 harmless number may understate harmless differences deeper in.
- NMSE depends on tensor scale. Layer outputs change scale with depth, and a few very large values can dominate sum(a^2) and hide a real change.
- H3 is lossy cache compression, so it is coarser than pure rounding. It stays in because users treat it as an ordinary setting.
- Identical repeats show that the GPU is repeatable here, not that the numbers are right.
- This does not show harm. A large difference may not hurt the output, and a small one may.
