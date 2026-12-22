"""Run llama-debug twice (A, B) with --tensor-hash and print one verdict line. Reuses run_one.py and compare.py.
usage: python -I xh_check.py --bin DIR --model M.gguf --text F.txt --out OUTDIR [--args-a S] [--args-b S] [--env-a K=V] [--env-b K=V] [--filter RE]
          [--bin-b DIR] [--detail] [--sweep "ARGS1|ARGS2|..."] [--invariance]
   or: python -I xh_check.py --log-a A.log --log-b B.log     (saved logs, no model run, no GPU)
Exit: 0 SAME, 1 DIFFERENT, 2 INVALID."""
import argparse, json, os, re, shlex, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = "-ngl 99 -ub 512 -fa on"
EXE = "llama-debug.exe" if os.name == "nt" else "llama-debug"
DETAIL_FILTER = r"((attn_norm|[QKV]cur|[QK]cur_normed|kqv_out|ffn_[a-z]+|l_out)-[0-9]+|result_[a-z]+)$"
TIMEOUT = 300  # seconds per run (default; --timeout overrides)


def py(script, *a, env=None, timeout=TIMEOUT):
    p = subprocess.Popen([sys.executable, "-I", os.path.join(HERE, script), *a], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
    try:
        out, err = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)  # also kills llama-debug
        else:
            p.kill()  # shortcut: llama-debug itself may keep running, upgrade if that matters
        raise RuntimeError(f"{script} took more than {timeout:g} s")
    return subprocess.CompletedProcess(p.args, p.returncode, out, err)


def bad_file(p):
    """None if p is a file, else the reason it is not."""
    return None if os.path.isfile(p) else ("not a file: " if os.path.isdir(p) else "file not found: ") + p


def bad_log(p):
    """INVALID RUN text if p is not a tensor-hash log (5 fields per line, hex hash last), else None."""
    n = 0
    with open(p, encoding="utf-8", errors="replace") as f:
        for n, line in enumerate(f, 1):
            q = line.split()
            if q and not (len(q) == 5 and re.fullmatch(r"[0-9a-fA-F]+", q[4])):
                return f"INVALID RUN: {p} is not a tensor-hash log (line {n})"
    return None if n else f"INVALID RUN: {p} is not a tensor-hash log (empty file)"


def rows(path):
    """Log rows in file order, graph 0 (warm-up) skipped: (graph, name, nrows, row, hash)."""
    with open(path, encoding="utf-8") as f:
        for line in f:
            p = line.split()
            if len(p) == 5 and p[0] != "0":
                yield p


def locate(la, lb):
    """First differing row in log order. Returns None if none, else (name, row, last_equal or None, lined_up)."""
    prev, cur = None, None  # prev: last tensor name before the current one
    for x, y in zip(rows(la), rows(lb)):
        if x[:4] != y[:4]:
            return x[1], x[3], None, False
        if x[1] != cur:
            prev, cur = cur, x[1]
        if x[4] != y[4]:
            return x[1], x[3], prev, True
    return None


def run_side(a, tag, outdir, name, binp, args, filt):
    """Run one side live. Returns (log path, None) or (None, INVALID RUN text)."""
    env = os.environ.copy()
    k, _, v = (getattr(a, "env_" + tag) or "=").partition("=")
    if k:
        env[k] = v
    extra = shlex.split(args) + (["--tensor-filter", filt] if filt else [])
    r = py("run_one.py", "--bin", binp, "--model", a.model, "--prompt", a.text, "--name", name, "--out", outdir, "--args", *extra, env=env, timeout=a.timeout)
    try:
        rec = json.loads(r.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        return None, f"INVALID RUN: run_one failed for {tag.upper()}: {(r.stderr.strip().splitlines() or ['no output'])[-1]}"
    if rec["exit_code"] != 0 or not rec["log_lines"]:
        return None, f"INVALID RUN: llama-debug failed for {tag.upper()} (exit {rec['exit_code']}, see {name}.out)"
    if rec["device"] == "CPU_FALLBACK" and not a.cpu:
        txt = open(os.path.join(outdir, name + ".out"), encoding="utf-8", errors="replace").read()
        if "no usable GPU" in txt and "failed to initialize CUDA" not in txt:  # no CUDA attempted: no GPU support in the build
            return None, f"INVALID RUN: {tag.upper()} fell back to CPU (no usable GPU); this looks like a CPU-only build; pass --cpu and -ngl 0 in --args-a/--args-b"
        return None, f"INVALID RUN: {tag.upper()} fell back to CPU"
    if rec["device"] == "UNKNOWN" and not (a.allow_unknown_device or a.cpu):
        return None, f"INVALID RUN: could not tell which device {tag.upper()} ran on (use --allow-unknown-device to accept)"
    return os.path.join(outdir, name + ".log"), None


def bin_of(a, tag):
    return (a.bin_b if tag == "b" else None) or a.bin


def check_live(a):
    """INVALID RUN text if the live inputs are missing, else None."""
    for k in ("bin", "model", "text", "out"):
        if not getattr(a, k):
            return f"INVALID RUN: --{k} is required (or use --log-a and --log-b)"
    for what, p in (("--bin", os.path.join(a.bin, EXE)), ("--bin-b", os.path.join(bin_of(a, "b"), EXE)), ("--model", a.model), ("--text", a.text)):
        if bad_file(p):
            return f"INVALID RUN: {what}: " + bad_file(p)
    os.makedirs(a.out, exist_ok=True)


def compare_logs(la, lb, outs):
    """Returns (code, line, located): located is None or (la, lb, name, lined_up) for a DIFFERENT verdict."""
    for p in (la, lb):  # check the content before comparing
        if bad_log(p):
            return 2, bad_log(p), None
    c = py("compare.py", la, lb, *outs)
    if c.returncode == 2:
        why = (re.findall(r"INVALID: (.*)", c.stdout) or [c.stderr.strip()[-200:] or "compare.py failed"])[-1]
        loc = locate(la, lb) if "only one log" in why else None
        if loc and not loc[3]:  # logs stop lining up: name where
            why += f"; the logs first stop lining up at tensor {loc[0]}, row {loc[1]} (as seen in A)"
        return 2, "INVALID RUN: " + why, None
    if c.returncode not in (0, 1):
        return 2, "INVALID RUN: compare.py failed", None
    note = "\n(warm-up graph also differs)" if "GRAPH 0 DIFFERS" in c.stdout else ""
    if c.returncode == 0:
        return 0, "SAME" + note, None
    loc = locate(la, lb)
    if not loc:
        return 2, "INVALID RUN: could not locate the first differing row", None
    name, row, last, ok = loc
    lay = re.search(r"-(\d+)$", name)
    if lay and lay.group(1) == "0":
        return 1, "DIFFERENT: first difference is in layer 0 (a layer-0 problem or a settings change; cannot tell which)" + note, (la, lb, name, ok)
    if not ok:
        return 1, f"DIFFERENT: first difference at tensor {name}, row {row}; rows do not line up, so no last equal tensor" + note, (la, lb, name, ok)
    return 1, f"DIFFERENT: first differs at tensor {name}, row {row}" + (f" (layer {lay.group(1)})" if lay else "") + \
        f"; last equal tensor: {last or 'none'}" + note, (la, lb, name, ok)


def verdict(a):
    if a.log_a or a.log_b:
        if not (a.log_a and a.log_b):
            return 2, "INVALID RUN: give both --log-a and --log-b", None
        la, lb, outs = a.log_a, a.log_b, []
        for p in (la, lb):
            if bad_file(p):
                return 2, "INVALID RUN: " + bad_file(p), None
    else:
        if check_live(a):
            return 2, check_live(a), None
        logs = []
        for tag in "ab":
            log, err = run_side(a, tag, a.out, tag, bin_of(a, tag), getattr(a, "args_" + tag) or DEFAULT, a.filter)
            if err:
                return 2, err, None
            logs.append(log)
        la, lb = logs
        outs = ["--out-a", os.path.join(a.out, "a.out"), "--out-b", os.path.join(a.out, "b.out")]
    return compare_logs(la, lb, outs)


def hint(la, lb, name):
    """Operation guess from the first differing tensor name (and which sibling tensors are equal)."""
    m = re.fullmatch(r"(.+)-(\d+)", name)
    if not m:
        return "cannot name an operation"
    base, layer = m.groups()

    def equal(n):  # tensor n of this layer: same hashes in both logs
        h = [[r[4] for r in rows(p) if r[1] == f"{n}-{layer}"] for p in (la, lb)]
        return bool(h[0]) and h[0] == h[1]
    fixed = {"attn_norm": "normalisation before attention", "Vcur": "V projection", "kqv_out": "attention computation or output projection",
             "ffn_inp": "residual add after attention", "ffn_norm": "normalisation before the MLP", "ffn_out": "MLP output"}
    if base in fixed:
        return fixed[base]
    if base in ("Qcur_normed", "Kcur_normed"):
        return f"per-head {base[0]} normalisation"
    if base in ("Qcur", "Kcur"):
        return "rotary position encoding (RoPE) on Q/K" if equal(base + "_normed") else "Q/K projection"
    if base.startswith("ffn_"):
        return f"MLP step {base}"
    if base == "l_out":
        return "residual add after the MLP" if equal("ffn_out") else "layer output (the default filter hides which step); rerun with --detail"
    return "cannot name an operation"


def hint_line(a, located, dir_a, args_a, dir_b, args_b):
    """The --detail line for a located DIFFERENT verdict, or None when not applicable."""
    if not a.detail or not located or not located[3] or re.search(r"-0$", located[2]):
        return None
    la, lb = located[:2]
    try:
        if not (a.log_a or a.log_b):  # live: rerun with the detail filter (the baseline once)
            for tag, d, ar in (("a", dir_a, args_a), ("b", dir_b, args_b)):
                p = os.path.join(d, f"detail_{tag}.log")
                if tag == "b" or p not in a.dcache:
                    p, err = run_side(a, tag, d, f"detail_{tag}", bin_of(a, tag), ar or DEFAULT, DETAIL_FILTER)
                    if err:
                        return "operation hint unavailable: " + err.replace("INVALID RUN: ", "")
                    a.dcache[p] = 1
                la, lb = (p, lb) if tag == "a" else (la, p)
            loc = locate(la, lb)
            if not loc:
                return "operation hint unavailable: the detail rerun shows no difference"
            located = (la, lb, loc[0], loc[3])
        return "operation hint (a guess from tensor names, not a diagnosis): " + hint(la, lb, located[2])
    except Exception as e:
        return f"operation hint unavailable: {type(e).__name__}: {e}"


def sweep(a):
    """Baseline once, then each variant on side B. Returns (code, lines)."""
    if a.log_a or a.log_b:
        return 2, ["INVALID RUN: --sweep needs a live run"]
    if check_live(a):
        return 2, [check_live(a)]
    base = os.path.join(a.out, "base")
    log_a, err = run_side(a, "a", base, "a", a.bin, a.args_a or DEFAULT, a.filter)
    if err:
        return 2, [err]
    code, lines = 0, []
    for i, v in enumerate(a.sweep.split("|"), 1):
        d = os.path.join(a.out, f"v{i}")
        log_b, err = run_side(a, "b", d, "b", bin_of(a, "b"), v, a.filter)
        if err:
            c, line, located = 2, err, None
        else:
            c, line, located = compare_logs(log_a, log_b, ["--out-a", os.path.join(base, "a.out"), "--out-b", os.path.join(d, "b.out")])
        if c == 1:
            name = located[2]
            lay = re.search(r"-(\d+)$", name)
            line = ("DIFFERENT, layer 0 (cannot tell if a problem or the setting)" if lay and lay.group(1) == "0"
                    else f"DIFFERENT, first at tensor {name}" + (f" (layer {lay.group(1)})" if lay else ""))
        lines.append(f"{v}: {line}")
        h = hint_line(a, located, base, a.args_a, d, v) if c == 1 else None
        if h:
            lines.append(h)
        code = 2 if (code == 2 or c == 2) else max(code, c)
    return code, lines


def invariance(a):
    """Preset on sweep(): repeat, batch sizes, then -fa off (GPU) or -t 1/-t 4 (--cpu). Returns (code, lines)."""
    if a.log_a or a.log_b:
        return 2, ["INVALID RUN: --invariance needs a live run"]
    base = a.args_a or DEFAULT
    ub = [n for n in ("8", "32", "128") if not re.search(rf"-ub\s+{n}\b", base)]
    batch = [re.sub(r"-ub\s+\d+", f"-ub {n}", base) if re.search(r"-ub\s+\d+", base) else f"{base} -ub {n}" for n in ub]
    other = [base + " -t 1", base + " -t 4"] if a.cpu else [re.sub(r"-fa\s+on", "-fa off", base)] if re.search(r"-fa\s+on", base) else []
    a.sweep = "|".join([base] + batch + other)
    code, lines = sweep(a)
    res = {v: l[len(v) + 2:] for v in [base] + batch + other for l in lines if l.startswith(v + ": ")}
    if base not in res:  # baseline invalid or inputs missing: sweep's own message
        return code, lines

    def yes(vs):  # YES if all SAME, NO if any DIFFERENT, else a run was INVALID
        s = [res.get(v, "INVALID") for v in vs]
        return "NO" if any(x.startswith("DIFFERENT") for x in s) else "YES" if all(x.startswith("SAME") for x in s) else "UNKNOWN: a run was INVALID"
    r = yes([base])
    lines.append("Repeatable (same settings twice): " + (r + ": the same settings gave different numbers, so nothing below can be trusted" if r == "NO" else r))
    b = yes(batch)
    bad = [n for n, v in zip(ub, batch) if not res.get(v, "INVALID").startswith("SAME")]
    lines.append(f"Batch-size invariant (-ub {'/'.join(ub)} vs {base}): " + (f"NO: -ub {', '.join(bad)}" if b == "NO" else b))
    if other:
        lines.append(f"Same numbers with {'other thread counts' if a.cpu else 'flash attention off'}: " + yes(other))
    return code, lines


def main():
    ap = argparse.ArgumentParser(
        description="Compare the tensor-hash fingerprints of two llama.cpp runs and say whether, and where, they first differ. "
                    "Two modes: live (runs llama-debug twice: --bin --model --text --out) and saved-log (--log-a --log-b, no model run). "
                    "Exit codes: 0 SAME, 1 DIFFERENT, 2 INVALID.")
    for k, h in (("bin", "live: folder holding llama-debug (llama-debug.exe on Windows)"),
                 ("model", "live: model file (.gguf)"),
                 ("text", "live: plain text file used as the prompt"),
                 ("bin-b", "live: folder holding llama-debug for run B (default: same as --bin); compare a build before and after a code change"),
                 ("sweep", 'live: "ARGS1|ARGS2|..." compare the baseline (--args-a or defaults, run once) with each variant as run-B options; one line per variant'),
                 ("out", "live: output folder for a.log, b.log, a.out, b.out"),
                 ("args-a", "live: replaces the default llama-debug options for run A (default: " + DEFAULT + ")"),
                 ("args-b", "live: replaces the default llama-debug options for run B (default: " + DEFAULT + ")"),
                 ("env-a", "live: environment variable for run A, as K=V"),
                 ("env-b", "live: environment variable for run B, as K=V"),
                 ("filter", "live: regex of extra tensor names to log (passed as --tensor-filter)"),
                 ("log-a", "saved-log: tensor-hash log of run A"),
                 ("log-b", "saved-log: tensor-hash log of run B")):
        ap.add_argument("--" + k, help=h)
    ap.add_argument("--timeout", type=float, default=TIMEOUT, metavar="SECONDS", help=f"live: seconds allowed for each run (default: {TIMEOUT}); raise it for a slow disk or model")
    ap.add_argument("--allow-unknown-device", action="store_true", help="live: accept a run whose device (GPU or CPU) cannot be told")
    ap.add_argument("--detail", action="store_true", help="when the first differing tensor is located, add one line guessing the operation from tensor names (live: reruns both sides with a wider tensor filter)")
    ap.add_argument("--invariance", action="store_true", help="live: preset on --sweep; baseline (--args-a or defaults) vs a repeat, -ub 8/32/128, and -fa off (GPU) or -t 1/-t 4 (--cpu); prints YES/NO summary lines; exit 0 all SAME, 1 any DIFFERENT, 2 any INVALID")
    ap.add_argument("--cpu", action="store_true", help="live: CPU-only build; do not treat CPU as a fallback (also pass -ngl 0 in --args-a/--args-b)")
    argv = sys.argv[1:]
    for i, t in enumerate(argv[:-1]):  # "--args-a -fa" -> "--args-a=-fa" so values may start with '-'
        if t in ("--args-a", "--args-b"):
            argv[i:i + 2] = [t + "=" + argv[i + 1], ""]
    a = ap.parse_args([t for t in argv if t != ""])
    try:
        if a.args_a or a.args_b:
            print(f"note: --args replaces the defaults ({DEFAULT})")
        a.dcache = {}
        if a.invariance and a.sweep:
            ap.error("--invariance and --sweep cannot be combined")
        if a.invariance or a.sweep:
            code, lines = invariance(a) if a.invariance else sweep(a)
            line = "\n".join(lines)
            code_show = any(": SAME" in l or ": DIFFERENT" in l for l in lines)
        else:
            code, line, located = verdict(a)
            code_show = code in (0, 1)
            h = hint_line(a, located, a.out, a.args_a, a.out, a.args_b) if code == 1 else None
            line += "\n" + h if h else ""
    except Exception as e:
        code, line, code_show = 2, f"INVALID RUN: {type(e).__name__}: {e}", False
    print(line)
    if code_show:
        print("Different bits do not mean the output is wrong; they mean the numbers are not the same.")
        if a.invariance:
            print("NO here means the numbers depend on that setting, not that something is broken.")
    return code


sys.exit(main())
