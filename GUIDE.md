# xh_check: where do two runs of the same engine start to differ?

## What it is
A small Python script. It runs one llama.cpp binary twice on the same model and text,
once with setting A and once with setting B, and compares fingerprints (hashes) of the
numbers inside the model, tensor by tensor. It says whether they match and, if not,
where they first differ. It compares an engine with ITSELF under two settings, not two
different engines (by default one `--bin`; `--bin-b` below compares two builds).

## Try it in 1 minute with no GPU
Two saved logs of ours are in `demo/` (no model needed). Run from this folder:

    python3 -I xh_check.py --log-a demo/demo_same_a.log --log-b demo/demo_same_b.log
    SAME

    python3 -I xh_check.py --log-a demo/demo_diff_a.log --log-b demo/demo_diff_b.log
    DIFFERENT: first difference is in layer 0 (a layer-0 problem or a settings change; cannot tell which)

(The second pair is `-ub 8` against `-ub 512`.) Each run also prints a reminder line.
Windows accepts forward slashes too. If `python3` is not found on Windows, use `python`
(I ran these two commands with `python` on Windows; `python3` was not available there).

## What you need for a real run
- A patched llama.cpp `llama-debug` with `--tensor-hash FILE` (optional `--tensor-filter REGEX`).
  No binary is shipped. Build it yourself from `patch/tensor_hash_option.diff`
  (adds `--tensor-hash`). It is made for llama.cpp commit 3432cc9 (`patch/PINNED_COMMIT.txt`); apply it with `git apply`.
  CPU-only build steps are in `BUILD.md` (about two minutes on our machine). A CUDA build was not tested by a follower.
- A small GGUF model, which you supply (tested: Qwen3-1.7B Q8_0, about 1.7 GB), a plain text file, Python 3 (standard library only, run with `-I`).

## The one command
    python3 -I xh_check.py --bin path/to/bin --model path/to/model.gguf --text path/to/text.txt --out path/to/outdir

CPU-only build (see BUILD.md), a command that worked for us:

    python3 -I xh_check.py --cpu --bin llama_work/build/bin --model Qwen3-1.7B-Q8_0.gguf --text text.txt --out outdir --args-a="-ngl 0 -ub 512 -fa on" --args-b="-ngl 0 -ub 512 -fa on"

Options: `--env-a K=V`, `--env-b K=V`, `--filter "REGEX"` (quote the regex for your shell; in cmd.exe use double quotes), `--timeout SECONDS` (per live run, default 300),
`--args-a=ARGS`, `--args-b=ARGS`, `--allow-unknown-device`, `--cpu` (for CPU-only builds; also pass `-ngl 0` in --args-a/--args-b). `--args-*` REPLACE the defaults
(`-ngl 99 -ub 512 -fa on`); a note line says so. With no options A and B are identical, which
tests repeatability: run A against A on your machine first. Exit code: 0 SAME, 1 DIFFERENT, 2 INVALID.

## The verdicts
- `SAME`: every compared fingerprint matches (by default layer outputs and final results, prompt only;
  the warm-up graph is not compared).
- `DIFFERENT: first differs at tensor NAME, row R (layer L); last equal tensor: NAME2`: the first
  differing row in log order. R is the row inside that tensor, not necessarily a token. Add `--filter "(ffn_out|l_out)-"`
  to log more tensor types, else "last equal" is the previous layer's output. Shown on 4 planted faults (Qwen3-1.7B) and on one real bug (a hybrid Nemotron model, CPU only; see the README).
- `DIFFERENT: first difference is in layer 0 (a layer-0 problem or a settings change; cannot tell which)`.
- `INVALID RUN: <reason>`: missing file or a file that is not a tensor-hash log, failed or timed-out (300 s) run, unknown device, logs that do not match,
  or a known CPU fallback. Ignore any numbers; fix the cause.
- `(warm-up graph also differs)` may follow a verdict.

DIFFERENT is not a bug report.

## Examples (seen in the self-test; one model, one laptop, one text)
1. Same settings twice: `SAME`
2. `-fa on` vs `-fa off`: the layer-0 line above.
3. Fault build with `--env-a XH_CASE=0 --env-b XH_CASE=5 --filter "(ffn_out|l_out)-"`:
   `DIFFERENT: first differs at tensor l_out-23, row 0 (layer 23); last equal tensor: ffn_out-23`.
   This used a fault build I did not publish, so it cannot be reproduced.

## Three optional extras
- `--bin-b DIR`: side B uses this build folder instead of `--bin`, to compare a build before and after a code change. A large upgrade changes almost everything from layer 0 (cannot locate); small changes can be located.
  Example: `python3 -I xh_check.py --bin old/bin --bin-b new/bin --model m.gguf --text t.txt --out out`
- `--detail`: when the first differing tensor is located (not the layer-0 case), prints one more line, `operation hint (a guess from tensor names, not a diagnosis): ...`; live runs rerun both sides with a wider tensor filter (`out/detail_a.log`, `detail_b.log`).
  Example: `python3 -I xh_check.py --log-a long_a.log --log-b long_b.log --detail` (logs made with a wide `--filter`)
- `--sweep "ARGS1|ARGS2|..."`: runs the baseline (`--args-a` or the defaults) once and each variant as side B, one line per variant (logs in `out/base`, `out/v1`, ...). Live mode only; exit 0 all SAME, 1 any DIFFERENT, 2 any INVALID. It shows where bits change, not whether the change matters.
  Example: `python3 -I xh_check.py --bin bin --model m.gguf --text t.txt --out out --sweep "-ngl 99 -ub 8 -fa on|-ngl 99 -ub 512 -fa off"`
- `--invariance`: one-command preset on `--sweep`: runs the baseline plus a repeat, `-ub 8/32/128`, and `-fa off` (or `-t 1`/`-t 4` with `--cpu`), then says YES/NO for repeatable, batch-size invariant and flash attention/threads. Live mode only; same exit codes as `--sweep`. On our laptop (one model, one text) a GPU run was repeatable, and the batch-size and flash-attention variants changed the numbers.
  Example: `python3 -I xh_check.py --bin bin --model m.gguf --text t.txt --out out --invariance`

## What this does NOT tell you
- Different bits do not mean the output is wrong. Ordinary settings changes also change bits:
  batch size, flash attention, KV-cache type.
- On our laptop repeats were identical; run A against A on yours first.
- Locating only works when everything else is identical on both sides.
- Only two known CUDA fallback messages are detected; check the `.out` files yourself.
- The evidence is one model (Qwen3-1.7B Q8_0), one laptop, a few texts.
