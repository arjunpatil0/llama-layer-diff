# xh Gate 2: miss rule v2 (replaces the miss rule in FAULTS.md; fault list unchanged)

Status: written AFTER seeing the first class-S data (see "Honesty note"). Its SHA-256 goes in `FAULTS_v2.sha256`. Any edit means a new version and a new hash.

## Why v1 is replaced
v1 said a detector "catches" a fault when its number leaves the range seen across repeat controls. On the GPU, 5 repeat controls were exactly identical (KL 0, top-1 100%, same perplexity). A zero-width range means ANY difference counts as caught by every detector, so v1 only tests "did anything change".

## Two columns, both reported for every fault
1. Any-change: the hash differs, or the KL / top-1 / perplexity value differs at all from the controls. (This is v1. It is not a measure of harm.)
2. Material change: a change that would matter to a user. Fixed bounds:
   - perplexity: the absolute perplexity of the test run differs from the control's by more than 0.5%;
   - top-1 agreement (teacher-forced, same text): below 99.0%;
   - mean KL divergence: above 0.001.
   A fault is "hash-only" when the hash differs and none of the three material bounds is crossed.

## Rules that stay
- Every test run changes exactly one setting or one planted change from its baseline.
- Controls N1 (5 repeats), N2, N3 as in FAULTS.md. If controls disagree on hashes, the study stops.
- Report every fault, including ones no detector catches. Use Wilson intervals for counts.
- Perplexity is read from the test run's own absolute value, not from the reference tool's "change versus base" line, which carries a bias from its 16-bit stored logits.

## Honesty note
The bounds above were chosen after seeing class-S results (top-1 97.7% to 98.3%, mean KL 0.0015 to 0.0024, perplexity changes of 0.1% or less). They are therefore not blind. They are round, defensible numbers, but outside testers should be allowed to set their own bounds and rerun. Faults F07-F12 have not been run, so those results are blind to these bounds.

## Known limits
- A short prompt (9 tokens) can place the first difference at token 8, while a long prompt differs from token 0. Localization depends on prompt length.
- Hash runs and soft runs use the same text but different tools. The first ~2,000 characters were hashed, and the full text was scored.
- One model, one laptop, Q8_0 only.
