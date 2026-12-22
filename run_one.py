"""Run llama-debug with --tensor-hash and append one JSON line to OUT/runs.jsonl.

usage: python -I run_one.py --bin DIR --model FILE --prompt FILE --name NAME --out DIR [--args ...]
Writes OUT/NAME.log (tensor hashes) and OUT/NAME.out (stdout+stderr). Extra args after --args go to llama-debug.
"""
import argparse
import datetime
import hashlib
import json
import os
import subprocess
import sys

HEAD = 64 * 1024 * 1024  # shortcut: model hash covers only the first 64 MB, upgrade if models differ only later


def sha256(path, limit=None):
    h, left = hashlib.sha256(), limit
    with open(path, "rb") as f:
        while left is None or left > 0:
            b = f.read(1 << 20 if left is None else min(1 << 20, left))
            if not b:
                break
            h.update(b)
            if left is not None:
                left -= len(b)
    return h.hexdigest()


def cached_model_hash(model):
    cache = model + ".sha256_first64MB"
    if os.path.exists(cache):
        return open(cache).read().strip()
    h = sha256(model, HEAD)
    try:
        open(cache, "w").write(h)
    except OSError:
        pass
    return h


def detect_device(out_text):
    if "failed to initialize CUDA" in out_text or "no usable GPU" in out_text:
        return "CPU_FALLBACK"
    return "GPU" if "CUDA" in out_text else "UNKNOWN"


def main():
    ap = argparse.ArgumentParser()
    for k in ("bin", "model", "prompt", "name", "out"):
        ap.add_argument("--" + k, required=True)
    ap.add_argument("--args", nargs=argparse.REMAINDER, default=[])
    a = ap.parse_args()
    exe = os.path.join(a.bin, "llama-debug.exe" if os.name == "nt" else "llama-debug")
    log, outf = (os.path.join(a.out, a.name + e) for e in (".log", ".out"))
    cmd = [exe, "-m", a.model, "-f", a.prompt, "--tensor-hash", log] + a.args
    os.makedirs(a.out, exist_ok=True)
    with open(outf, "wb") as f:
        code = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT).returncode
    nlines = sum(1 for _ in open(log, encoding="utf-8")) if os.path.exists(log) else None
    rec = {
        "name": a.name,
        "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "cmd": cmd,
        "exit_code": code,
        "device": detect_device(open(outf, encoding="utf-8", errors="replace").read()),
        "exe_sha256": sha256(exe),
        "model_sha256_first64MB": cached_model_hash(a.model),
        "prompt_sha256": sha256(a.prompt),
        "log_lines": nlines,
    }
    with open(os.path.join(a.out, "runs.jsonl"), "a") as f:
        f.write(json.dumps(rec) + "\n")
    print(json.dumps(rec))
    return code


if __name__ == "__main__":
    sys.exit(main())
