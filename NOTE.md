# Numerical divergence in llama.cpp: settings, error size and a real bug

Notes from three checks, each with its rules written down before the runs

## Why I ran these

When two runs of the same model give different numbers, the usual next step is to change one setting at a time and look at the output. I wanted a faster way to say where in the network two runs first part ways. I wrote a small tool for that (x-hash, in this repo) and then spent most of my time testing what it can and cannot tell you. This note covers those tests.

Everything here ran on one laptop (RTX 4070 Laptop GPU), mostly on Qwen3-1.7B Q8_0, with one hybrid model (Nemotron-3-Nano-4B Q8_0) for the real-bug replay.

## 1. Ordinary settings change the numbers from layer 0

Repeating the same run on the GPU gave bit-identical hashes every time. Changing the micro-batch size (`-ub 8`, `32`, `128` against `512`), turning flash attention off, or quantising the KV cache to q8_0 each changed the numbers, and in every case the first difference was at layer 0. A tolerance for "the same numbers" would therefore fire on settings most people consider harmless.

## 2. The size of a difference did not separate settings from faults

I expected harmless changes to be rounding-sized and real faults to be larger. I wrote the pass rule down and hashed it before running anything (`evidence/MAGNITUDE_PLAN_v2.md`, SHA-256 `3b3890f30b3723d6f7f98adf039b1204ea070f8c81ade35aad3c2550fe57c0c5`). I hold both the plan and the hash, so this shows the order of events and is not independent verification. The rule needed the smallest planted fault to be at least 10 times the largest harmless change, measured as normalised squared error at the first layer that differed.

It failed. At the first differing layer, the three harmless settings measured 2.3e-05 (`-ub 8`), 3.6e-05 (flash attention off) and 3.4e-04 (KV cache q8_0). The planted faults were 4.0e-11 (a changed norm epsilon in layer 5), 3.6e-04 (RoPE base in layer 12), 1.0e-02 (a residual add in layer 23) and 2.8e-02 (K-norm weights in layer 19). The smallest fault was about seven orders of magnitude below the largest harmless change. To take depth out of it, I also added constants at layer 0, where the settings differ too. A constant of 1e-2 came out only 2.4 times the largest harmless change, short of the 10 times the rule needed. A constant of 1 was far above it. All 37 runs, the validity checks and the numbers are in `results/mag/`.

I did not search the data for another threshold afterwards. The tool prints no size verdict.

## 3. The first difference is earlier than the first break

To try the tool on a bug I did not plant, I used llama.cpp issue #29774. On CPU, the one-chunk flash-attention kernel kept its V sum in 16-bit floats and overflowed to NaN on long prompts. It was fixed in PR #29810. The issue's authors report the first non-finite tensor as the flash-attention op in layer 32.

I built the commit before the fix and the fix itself, added the fingerprint patch to both, and ran both on an 8,196-token prompt with the same flags (`-fa on`). I wrote my prediction and the scoring rule down first (`evidence/REPLAY_PLAN.md`, SHA-256 `56bf2d0330906577dbfeda5e859a7ed35147013160742f2a5c051cdb6f8646e7`). The issue's own tool confirmed the bug here: 189 non-finite sums on the buggy build and none on the fixed one.

x-hash reported the first difference at `kqv_out-12`, with `attn_norm-12` as the last equal tensor. That is the right operation, and the fix changed that kernel. It is the first attention layer in this hybrid model, not layer 32. The buggy kernel runs in every attention layer, so the numbers first differ at the first one, long before the overflow. I did not test whether rounding is the cause. In this case the first difference is twenty layers earlier than the first non-finite value.

## What this does not show

- A plain script that walks two hash logs in order finds the same tensor. The tool adds presets and some readability, not a new method.
- Four planted faults and two clean controls, found by one fresh model, is a small test. One real bug, one model, CPU only, is also small.
- All of this is one laptop. I do not know how it behaves on other GPUs, other engines or other model families.
- Different bits do not mean the output is worse. I did not measure harm.

## Reproducing it

The repo has the patch (pinned to a llama.cpp commit; I make no promise it applies to later ones), the tool, demo logs you can compare without a GPU, and every plan, hash and result file mentioned here.
