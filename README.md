# x-hash: find the first layer where two llama.cpp runs differ

x-hash (short for cross-hash) finds where two llama.cpp runs first produce different numbers. It hashes each layer's output in two runs of the same model (two builds, a different batch size, flash attention on or off) and reports the first layer where the hashes differ. A difference means the numbers changed bit for bit. It does not say the difference is harmful. It is not a bug detector, not a hash function and not a security tool: the hashes only test for exact equality. The script is `xh_check.py` (xh is short for x-hash).

On llama.cpp issue [#29774](https://github.com/ggml-org/llama.cpp/issues/29774) (CPU flash attention overflowing to NaN on long prompts), the buggy and fixed builds first differ at layer 12. The issue's authors report the first NaN at layer 32, twenty layers later.

![Animated diagram: the two builds first differ at layer 12; the first non-finite value is at layer 32, twenty layers later.](assets/first-break.svg)

## Try it in a minute, no GPU

You need Python 3 and git. The two logs hold the attention-layer rows from my runs of the buggy and fixed builds on CPU (the full logs are 117 MB each):

```
git clone https://github.com/arjunpatil0/llama-layer-diff
cd llama-layer-diff
python -I xh_check.py --log-a demo/real_bug_buggy.log --log-b demo/real_bug_fixed.log
DIFFERENT: first differs at tensor kqv_out-12, row 1 (layer 12); last equal tensor: attn_norm-12
```

Use `python3` if `python` is not found. A reminder line follows the verdict: different bits do not mean the output is wrong. The exit code is 1 for DIFFERENT, 0 for SAME and 2 if the logs cannot be compared. Comparing the buggy log with itself prints `SAME`. This replay only re-compares logs I made, so it shows layer 12 and not the NaN at layer 32, which is the issue authors' report.

If you ran it, please reply in the discussion thread or open an issue with your OS, your Python version and the output line, whether it worked or not.

Running x-hash on your own model needs a patched llama.cpp, which is a bigger step: see BUILD.md. The write-up of what these tests do and do not show is in [NOTE.md](NOTE.md).

## The real-bug replay

llama.cpp issue #29774: on CPU, flash attention kept its V sum in 16-bit floats and overflowed to NaN on long prompts. Someone else found it and fixed it ([PR #29810](https://github.com/ggml-org/llama.cpp/pull/29810)). The issue's authors saw the first NaN in the layer-32 attention op.

I built llama.cpp just before and just after the fix, added the patch, and ran Nemotron-3-Nano-4B on an 8,196-token prompt. Before looking, I wrote down my prediction and a scoring rule. x-hash said:

```
DIFFERENT: first differs at tensor kqv_out-12 (layer 12); last equal tensor: attn_norm-12
operation hint: attention computation or output projection
```

The operation hint matches the fix, which changed the attention kernel. The layer is not the one in the issue. The buggy kernel runs in every attention layer, so the numbers first differ at the first one (layer 12), long before anything overflows. I did not test whether rounding is the cause. Layer 12 is where the numbers first differ, not proof of where harm starts. As a control I also ran llama.cpp's `llama-eval-callback`, which prints each tensor's sum: 189 tensors with non-finite sums on the buggy build, none on the fixed one.

## Settings changes

The same check on one model with one setting changed. The run below took about 30 seconds. This is real output from my laptop (Qwen3-1.7B Q8_0, RTX 4070). `-ub` is llama.cpp's micro-batch size and `-fa` is flash attention:

```
-ngl 99 -ub 512 -fa on: SAME
-ngl 99 -ub 8   -fa on: DIFFERENT, layer 0
-ngl 99 -ub 32  -fa on: DIFFERENT, layer 0
-ngl 99 -ub 128 -fa on: DIFFERENT, layer 0
-ngl 99 -ub 512 -fa off: DIFFERENT, layer 0
Repeatable (same settings twice): YES
Batch-size invariant: NO: -ub 8, 32, 128
```

On this machine the GPU gave the same numbers when I ran the same settings twice, and changing the batch size changed them from the very first layer. I did not measure output quality.

![Animated diagram: two runs are hashed tensor by tensor and compared in order until the first mismatch.](assets/how-it-works.svg)

## Planted faults

I planted faults in llama.cpp and asked a fresh AI model to find them without saying where they were. It found the layer and the operation in 4 of 4 cases, with no false alarm on 2 clean controls. The test is small, and a plain first-difference script finds the same tensor.

One of the planted faults was an epsilon change in layer 5's norm. It moved the layer output by about 4e-11 (normalised squared error), far below any tolerance I would normally set, and the hashes caught it.

## Size did not separate settings from faults

I tested whether the size of a difference separates harmless settings changes from faults. It did not. I wrote the pass rule down and hashed it before running anything. Ordinary settings changes came out at 2.3e-05 to 3.4e-04. Planted faults ranged from 4e-11 to 2.8e-02. The ranges overlap, so x-hash prints no size verdict. Numbers are in `results/mag/STAGE2.md`.

![Animated chart: harmless settings and planted faults on one log scale. No tolerance catches all four faults and flags none of the three settings.](assets/size-test.svg)

## Related tools

[heterodyne](https://github.com/zaydmulani09/heterodyne) also compares two llama.cpp runs layer by layer. As its README describes it, it measures how much the outputs differ (KL divergence) and swaps activations between runs to test which layers carry the difference. x-hash only tests for exact equality and names the first layer that differs. I have not used heterodyne.

## Limits

- Two models, one laptop: Qwen3-1.7B for the settings changes and planted faults, Nemotron-3-Nano-4B (CPU only) for the real bug. Windows and WSL Ubuntu.
- Your own runs need a patched llama.cpp (a `--tensor-hash` option for `llama-debug`), pinned to one commit. The replay above needs none of that.
- One real bug. The other faults were planted by me, and that test was not fully blind: the case switch was readable as a string inside a build file on the same machine, and the report on the planted faults told me, not the agent that did the finding, which two cases were clean.
- The tool did not locate a planted fault when the two runs also differed in settings, and after an upgrade across many llama.cpp commits everything differed from layer 0.
- The operation hint worked here because of the tensor name `kqv_out`. It was built from Qwen3 tensor names and is not general.
- Hashing makes llama.cpp compute the graph node by node, so a hashed run may not take exactly the path of a normal run (the patch's own documentation says so).
- The row hash is a 64-bit FNV-1a with a mistyped starting value (`1469598103934665603`, the standard one ends in `6037`). It still compares two runs correctly, and I left it so the published hashes stay valid.
- `patch/tensor_hash_option.diff` modifies llama.cpp and contains excerpts of it (MIT, Copyright (c) 2023-2026 The ggml authors). x-hash is not affiliated with llama.cpp, Qwen or NVIDIA.
- Nobody but me has used it yet.

## Run it on your own model

```
python -I xh_check.py --invariance --bin <llama build bin> --model <model.gguf> --text <text file> --out <folder>
```

Other modes (`--sweep`, `--log-a/--log-b`, `--cpu`) are in GUIDE.md. Build steps are in BUILD.md. Reports of runs, working or broken, are welcome.
