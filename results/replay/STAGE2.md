# STAGE 2 (runs + VOID checks only). Plan SHA-256 verified = 56bf2d03...f8646e7.

No xh_check.py comparison and no first-differing-tensor computation was done. Items A, B, C are not evaluated here.

Prompt: runs\prompt.txt = ' prosthesis' x 8195, no trailing newline, 90145 bytes, SHA-256 1a55c15a426054cf22826a7a170d9508607622c89b231f6943a3a129869d4fd8. Log shows 'Token ids (8196)' with BOS first. attn_norm-0 rows per ubatch graph: 16 x 512 then 4 (so the last ubatch has 4 tokens).

## Run table (env: none set; all exit codes 0; wall times from run.sh incl. startup)

| run | build | -fa | exit | wall s | device | exe SHA-256 | log lines | log SHA-256 (first 16) |
|---|---|---|---|---|---|---|---|---|
| R1 | parent | on | 0 | 140 | CPU (CPU_FALLBACK is run_one.py's label for the 'no usable GPU' warning; -dev none -ngl 0 forced) | 927272c86b835534c00f7a7d27c4938fa8a5b2261d90c7ae116a021e27635c67 | 2918494 | 74b9e535ae8d1261 |
| R2 | parent | on | 0 | 152 | CPU (CPU_FALLBACK is run_one.py's label for the 'no usable GPU' warning; -dev none -ngl 0 forced) | 927272c86b835534c00f7a7d27c4938fa8a5b2261d90c7ae116a021e27635c67 | 2918494 | 74b9e535ae8d1261 |
| R3 | fix | on | 0 | 147 | CPU (CPU_FALLBACK is run_one.py's label for the 'no usable GPU' warning; -dev none -ngl 0 forced) | c2df5802d455809634c6e722c1c5f5ebfb8651fff8252c06ad0d06c5f3a1f4f8 | 2918494 | f8cde9d4894f8c93 |
| R4 | parent | off | 0 | 136 | CPU (CPU_FALLBACK is run_one.py's label for the 'no usable GPU' warning; -dev none -ngl 0 forced) | 927272c86b835534c00f7a7d27c4938fa8a5b2261d90c7ae116a021e27635c67 | 2918494 | 05f8f7b4789f5d99 |
| R3b | fix | on | 0 | 145 | CPU (CPU_FALLBACK is run_one.py's label for the 'no usable GPU' warning; -dev none -ngl 0 forced) | c2df5802d455809634c6e722c1c5f5ebfb8651fff8252c06ad0d06c5f3a1f4f8 | 2918494 | f8cde9d4894f8c93 |
| R4b | parent | off | 0 | 139 | CPU (CPU_FALLBACK is run_one.py's label for the 'no usable GPU' warning; -dev none -ngl 0 forced) | 927272c86b835534c00f7a7d27c4938fa8a5b2261d90c7ae116a021e27635c67 | 2918494 | 05f8f7b4789f5d99 |

Exact command per run is in runs\runs.jsonl (field cmd). Model first-64MB SHA-256 caab0ba86d108944f89a37deccb3adff755ead9b33a3c990eb3f46e06d95f62c.

## VOID conditions

- Any run fails/times out/OOM/not CPU: PASS. All 6 runs exit 0, no error/OOM text in .out files, 'no usable GPU found' warning present, -dev none -ngl 0.
- R1 == R2 byte-identical: PASS (same size 117568009 B, same SHA-256 74b9e535ae8d1261...).
- Repeats of R3 and R4 identical: PASS (R3 == R3b f8cde9d4894f8c93...; R4 == R4b 05f8f7b4789f5d99...).
- Rows in one log only / INVALID: PASS. All six logs have 2918494 lines; the sorted (graph, tensor, count) key lists of R1, R3, R4 are equal pairwise. (xh not run.)
- D reproduction: PASS. Parent shows non-finite sums (189 lines with inf/nan); fix shows 0 (non-finite sums = 0 of the same 487480-line output).

## D: llama-eval-callback (same flags as runs, no filter; built from parent and fix source in the existing build folders)

- parent: exit 0, wall 230 s, exe SHA-256 954992dae1291d368051def23aa8352493a5f98c95b71bb322d12d0d591a8aed, 487480 output lines, non-finite sums: 189
- fix: exit 0, wall 240 s, exe SHA-256 2746e6d36107718d3f85d0c476818cd42f8c4e27b52ff3adf3d10428972b904d, 487480 output lines, non-finite sums: 0

First non-finite tensor, parent (output line 482782):
```
common_debug_cb_eval:                node_1013 = (f32) FLASH_ATTN_EXT(Qcur-32 (view) (permuted){128, 4, 40, 1}, cache_k_l32 (view) (permuted){128, 8448, 8, 1}}) = {128, 40, 4, 1}
    sum = -inf
```
Fix: no non-finite tensor.

Non-finite tensor whose name contains 32 and an attention op: the first non-finite tensor is a FLASH_ATTN_EXT node whose printed name is node_1013 (not numbered); its inputs are Qcur-32 and cache_k_l32, i.e. layer 32. The next-name match is kqv_out-32 (RESHAPE) at line 482792, sum = -inf. Of the 189 non-finite sum lines, 2 are -inf and 187 are nan (155 'nan', 32 '-nan(ind)').

Files: D_parent.* / D_fix.* (full output gzipped as .full.txt.gz, head/tail 200/50 lines, nonfinite.txt, summary.json). Note: only the last 4-token ubatch graph hits the first -inf.
