# Build the patched llama-debug from scratch (CPU-only)

Tested once, CPU-only, Windows 11, one machine. A CUDA build was NOT tested.
"Kit folder" = the folder that holds xh_check.py. Run every command below from the kit folder.

## What you need
- git, and Visual Studio BuildTools 18 (C++ tools; its cmake and ninja are used)
- Python 3 (only for xh_check.py)
- The patch `patch\tensor_hash_option.diff` in the kit (made for llama.cpp commit 3432cc9; see `patch\PINNED_COMMIT.txt`)
- A model: any small GGUF file. We tested Qwen3-1.7B Q8_0 (about 1.7 GB). You supply it; no download link is given here.
  Put it in the kit folder as `Qwen3-1.7B-Q8_0.gguf`, and any plain text file as `text.txt`.

## Steps (times are what I measured)
1. Get the exact commit (11 s, shallow):
   ```
   mkdir llama_work\src
   cd llama_work\src
   git init -q .
   git remote add origin https://github.com/ggml-org/llama.cpp
   git fetch --depth 1 origin 3432cc9afa7624e8ce6bf6d6da65f7cf05a40f41
   git config core.longpaths true
   git checkout -q FETCH_HEAD
   ```
   Run `git config core.longpaths true` before checkout: one stranger run had no "Filename too long" error with it (one run).
2. Apply only the tensor-hash patch (seconds; it changes 6 files and adds `examples/debug/tensor-hash-diff.py`):
   ```
   git apply --check ..\..\patch\tensor_hash_option.diff
   git apply ..\..\patch\tensor_hash_option.diff
   cd ..\..
   ```
3. Save this as `llama_work\build_cpu.bat` (outside `src`):
   ```
   call "C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
   cd /d %~dp0src
   cmake -S . -B ..\build -G Ninja -DCMAKE_BUILD_TYPE=Release -DGGML_CUDA=OFF -DGGML_NATIVE=ON -DLLAMA_CURL=OFF
   if errorlevel 1 exit /b 1
   cmake --build ..\build --target llama-debug -j 4
   ```
   Run it from PowerShell: `cmd /c "llama_work\build_cpu.bat"`
   Run it from cmd: `llama_work\build_cpu.bat`
   Configure about 24 s, build 146 steps in 82 s (about 106 s total). Output: `llama_work\build\bin\llama-debug.exe`.
   A "ccache not found" warning is harmless.
4. Run twice and compare (11 s and 5 s):
   ```
   llama_work\build\bin\llama-debug.exe -m Qwen3-1.7B-Q8_0.gguf -f text.txt -ngl 0 -ub 512 --tensor-hash run_a.log
   llama_work\build\bin\llama-debug.exe -m Qwen3-1.7B-Q8_0.gguf -f text.txt -ngl 0 -ub 512 --tensor-hash run_b.log
   python -I xh_check.py --log-a run_a.log --log-b run_b.log
   ```
   Result: `SAME` (exit 0). Both logs were 437133 bytes.

## Live mode on a CPU-only build
The build prints a "no usable GPU" line, so xh_check.py says INVALID unless you pass `--cpu` (and `-ngl 0` in both `--args`):
```
python -I xh_check.py --cpu --bin llama_work\build\bin --model Qwen3-1.7B-Q8_0.gguf --text text.txt --out outdir --args-a="-ngl 0 -ub 512 -fa on" --args-b="-ngl 0 -ub 512 -fa on"
```
It printed `SAME` (exit 0). With `--args-a="-ngl 0 -ub 8"` it printed
`DIFFERENT: first difference is in layer 0 (a layer-0 problem or a settings change; cannot tell which)` (exit 1). One model, one laptop, one run each.

## Errors I hit
- `cmake` once failed with `CheckSourceRuns.cmake:95 (try_run): ... could not be removed: The process cannot access the file because it is being used by another process.`
  A one-off file lock (cause not confirmed). Running the same command again worked.

## Linux
Run end to end once on WSL Ubuntu, CPU-only, one model, one machine: fetch 32 s, configure 5 s, build 95 s (`-j 4`).
Prerequisites: git, cmake, ninja, g++, python3.
Do steps 1 and 2 with `/` in paths (`git config core.longpaths true` is Windows-only; skip it). Then from `llama_work/src`:
```
cmake -S . -B ../build -G Ninja -DCMAKE_BUILD_TYPE=Release -DGGML_CUDA=OFF -DGGML_NATIVE=ON -DLLAMA_CURL=OFF
cmake --build ../build --target llama-debug -j 4
```
Output: `llama_work/build/bin/llama-debug`; use `--bin llama_work/build/bin` (add `--cpu`, as above).
Copy the model onto the Linux disk (for example `~/models`), not `/mnt/c`: reading it from the Windows disk made a run take 240 s, close to the default timeout; raise it with `--timeout 900` if needed.
On WSL, `-ub 8` against `-ub 512` took 179 s and printed the layer-0 line (DIFFERENT, exit 1); A against A printed SAME (240 s, model on `/mnt/c`).

## CUDA
A GPU build needs extra flags (at least `-DGGML_CUDA=ON` and the CUDA toolkit). Not tried by a follower. The numbers in the CUDA README were made on an older commit (2d8d00393).
