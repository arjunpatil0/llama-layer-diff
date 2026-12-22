# xh blind fault hunt: protocol and scoring (frozen before planting)

Extends FAULTS_v2.md to realistic code faults. The fault list and answer key are NOT in this file; they live in a sealed key whose SHA-256 is published before the hunt.

## Setup
- One build of the Qwen3 graph. Environment variable XH_CASE selects the case: unset or 0 = clean baseline; 1 to 6 = hidden cases.
- 4 cases contain a planted code fault; 2 cases are clean (one has no code change, one is a code change that must not change any bit). Case numbers are shuffled with a real random generator by the planter.
- Model Qwen3-1.7B Q8_0, text textB, always -ngl 99 -ub 512 -fa on, always with --tensor-hash. Same flags on both sides of every comparison.
- Planter and finder are separate agents. The finder gets a copied binary folder outside xh, the model, the text, run_one.py, compare.py and firstdiff.py. It must never see faultsrc or any llama.cpp source, build logs, this protocol's key, RESULTS.md, FAULTS*.md, memory notes, or the number of faults. An instruction is not a sandbox: the finder's command log is reviewed afterwards.

## Planter checks before sealing (any failure = fix, or the hunt is void)
- XH_CASE unset gives SAME against the original build's log for the same text and flags.
- The no-code-change clean case and the touched-clean case give SAME against case 0.
- Each planted case differs first at its recorded true location.

## Finder procedure
1. Run case 0 twice. If compare.py does not say SAME, stop (void).
2. Run cases 1 to 6 with the default filter; compare each with case 0.
3. Rerun case 0 and all six with the long tensor filter; run firstdiff.py on each.
4. Report per case: SAME or DIFFERENT, layer, first differing tensor, last equal tensor, one-line guess of the operation. Submit once; no edits after.

## Scoring (fixed now)
- Layer correct: exact layer number.
- Operation correct: must match the sealed operation name; "attention" alone does not count when the sealed operation is more specific.
- Claim "locates the layer" needs 4 of 4 layers and SAME on both clean cases. Otherwise report "x of 4 layers, y of 2 false alarms; layer claim not supported".
- Claim "locates the operation" needs at least 3 of 4 operations and the layer claim passing. Otherwise report "finds the layer only".
- INVALID gets one rerun, then counts as a miss.
- If the case 0 repeat fails or a planter check fails, the hunt is void, not a failure.
- Also score a plain firstdiff.py run with no agent as the baseline (the test is largely mechanical because tensor names reveal the answer).

## Known limits (stated now)
- Even 4 of 4 is thin: the 95% Wilson interval is roughly 51% to 100%.
- The result names the first differing step, not the cause.
- Hashing may change GPU op fusion, so fusion-only bugs could be invisible. One build with a runtime switch is not identical to separately built faulty binaries.
- Same machine and shared disk: leaks are possible; mitigation is a copied folder and a command-log review.
- One model, one laptop, one text.
