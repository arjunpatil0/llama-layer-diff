# STAGE 2: magnitude test result (plan v2, SHA-256 3b3890f30b3723d6f7f98adf039b1204ea070f8c81ade35aad3c2550fe57c0c5 verified)

**VERDICT: FAIL**

- Hmax = 3.374144e-04 (from H3, first differs at layer 0); Pmin = 3.985383e-11; Pmin/Hmax = 1.181e-07
- Condition 1 (Pmin >= 10 x Hmax): FAILS (ratio 1.181e-07)
- Condition 2 (C1 and C4 NMSE exactly 0, no differing bit): HOLDS (C1 L1=None, C4 L1=None)
- Condition 3 (Z2, Z3 first differ at layer 0 and NMSE(0) >= 10 x Hmax; Hmax setting first differs at layer 0): FAILS
  - Z2: L1=0, NMSE(0)=7.939091e-04, ratio to Hmax = 2.353, < 10x
  - Z3: L1=0, NMSE(0)=7.939094e+00, ratio to Hmax = 2.353e+04, >= 10x
- v1 alone (conditions 1 and 2) would have failed.

## All variants (layer 27 is one row, not comparable with layers 0-26)

| Variant | Ref | L1 | M = NMSE(L1) | R(L1) | M/Hmax |
|---|---|---|---|---|---|
| C0 | BASE | none | 0.000000e+00 | n/a | 0 |
| H1 | BASE | 0 | 2.303613e-05 | 5.997908e-03 | 0.06827 |
| H2 | BASE | 0 | 3.558762e-05 | 7.641028e-03 | 0.1055 |
| H3 | BASE | 0 | 3.374144e-04 | 2.240499e-02 | 1 |
| P2 | C0 | 5 | 3.985383e-11 | 6.908802e-05 | 1.181e-07 |
| P3 | C0 | 12 | 3.649681e-04 | 1.185436e-01 | 1.082 |
| P5 | C0 | 23 | 1.025657e-02 | 1.417297e-01 | 30.4 |
| P6 | C0 | 19 | 2.781940e-02 | 3.132944e-01 | 82.45 |
| C1 | C0 | none | 0.000000e+00 | n/a | 0 |
| C4 | C0 | none | 0.000000e+00 | n/a | 0 |
| A1 | BASE | 14 | 3.691801e-15 | 4.139152e-07 | 1.094e-11 |
| A2 | BASE | 14 | 3.865102e-11 | 4.246455e-05 | 1.146e-07 |
| A3 | BASE | 14 | 3.865669e-07 | 4.246773e-03 | 0.001146 |
| A4 | BASE | 14 | 3.865649e-03 | 4.246762e-01 | 11.46 |
| Z1 | BASE | 0 | 7.938976e-08 | 4.702701e-04 | 0.0002353 |
| Z2 | BASE | 0 | 7.939091e-04 | 4.702735e-02 | 2.353 |
| Z3 | BASE | 0 | 7.939094e+00 | 4.702736e+00 | 2.353e+04 |

## Depth check (planted case M divided by the largest NMSE of H1-H3 at the same layer; does not decide)

| Case | L1 | M | max NMSE(H1-H3) at L1 | ratio |
|---|---|---|---|---|
| P2 | 5 | 3.985383e-11 | 3.874590e-06 | 1.029e-05 |
| P3 | 12 | 3.649681e-04 | 1.170922e-04 | 3.117 |
| P5 | 23 | 1.025657e-02 | 1.040507e-03 | 9.857 |
| P6 | 19 | 2.781940e-02 | 1.053206e-03 | 26.41 |

Depth-check minimum: 1.029e-05 (P2). Cases below 10: P2, P3, P5.
Required addition to the public sentence: "For the planted faults this did not hold when compared at the fault's own layer", naming the cases: P2, P3, P5.

## F09 and Z labels (separable if M >= 10 x Hmax; do not decide)

| Variant | L1 | M | M/Hmax | Label | Below Hmax? |
|---|---|---|---|---|---|
| A1 | 14 | 3.691801e-15 | 1.094e-11 | not separable | yes |
| A2 | 14 | 3.865102e-11 | 1.146e-07 | not separable | yes |
| A3 | 14 | 3.865669e-07 | 0.001146 | not separable | yes |
| A4 | 14 | 3.865649e-03 | 11.46 | separable | no |
| Z1 | 0 | 7.938976e-08 | 0.0002353 | not separable | yes |

## R versus NMSE ordering (R never decides)

Ascending by M (NMSE at L1): A1 < A2 < P2 < Z1 < A3 < H1 < H2 < H3 < P3 < Z2 < A4 < P5 < P6 < Z3
Ascending by R(L1): A1 < A2 < P2 < Z1 < A3 < H1 < H2 < H3 < Z2 < P3 < P5 < P6 < A4 < Z3
The orderings DIFFER (see the two lines above).
Group check: max R among H1-H3 = 2.240499e-02, min R among P2-P6 = 6.908802e-05.

## Permitted public text for this outcome (copied from plan)

FAIL allows: "Size at the first differing layer did not reliably separate our planted faults from ordinary settings changes in this test", naming the condition and the cases that missed. If only condition 3 failed, say that the later-layer faults separated but the same-layer test did not, so size was not shown to add anything to layer number. FAIL forbids showing only the cases that separated, or changing the factor, metric or case list and calling it this test.

If it FAILS: We drop the magnitude feature. The tool will not print a size-based verdict or hint that a difference is "probably rounding" or "probably a bug", and `RESULTS.md` and any public text will say that we tested the idea and it failed, with all the numbers. We will not search this data for another threshold, metric or layer that would have passed. A new idea needs a new plan, a new hash, and different faults or a different text.

On earlier work, only "we have not found ..." is allowed. Never "first", "only" or "any engine".

## Limits (copied from plan; repeat with any result)
- For P2-P6, layer number alone already separates them from the harmless changes. Only Z1-Z3 test size at the same layer.
- Z1-Z3 add one constant to every element of the finished layer-0 output. They are not realistic code faults, and their M is set mostly by the constant and the tensor's scale. A real fault inside layer 0 is still untested.
- A fault mixed with a settings change is not tested. There the first difference is at layer 0 and hides the fault.
- One model, one text, one laptop, one build. Three harmless settings, four planted code faults and three layer-0 constants, all chosen by us. No real bugs. Counts are too small for rates.
- Rounding noise may grow through the layers, so a layer-0 harmless number may understate harmless differences deeper in.
- NMSE depends on tensor scale. Layer outputs change scale with depth, and a few very large values can dominate sum(a^2) and hide a real change.
- H3 is lossy cache compression, so it is coarser than pure rounding. It stays in because users treat it as an ordinary setting.
- Identical repeats show that the GPU is repeatable here, not that the numbers are right.
- This does not show harm. A large difference may not hurt the output, and a small one may.

Notes: layer 27 has one row per graph; for H1 (56 graphs) the last graph's row is compared with BASE's single row. L1 values: C0=None, H1=0, H2=0, H3=0, P2=5, P3=12, P5=23, P6=19, C1=None, C4=None, A1=14, A2=14, A3=14, A4=14, Z1=0, Z2=0, Z3=0 (compare with STAGE1.md).
