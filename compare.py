"""Compare two tensor-hash logs. usage: python -I compare.py A.log B.log [--out-a A.out --out-b B.out]

Log line: <graph> <name> <nrows> <row> <hash>. Rows are keyed by (token position, tensor name); positions are
counted across graphs >= 1 (as in tensor_hash_diff.py) so runs with different -ub still line up.
Graph 0 (warm-up) is not compared but its fingerprint is printed.
Exit code: 0 SAME, 1 DIFFERENT, 2 INVALID.
"""
import argparse
import hashlib
import sys


def load(path):
    graphs, warm, order = {}, [], {}  # order: tensor name -> position of first appearance (the order the model ran them)
    with open(path, encoding="utf-8") as f:
        for line in f:
            p = line.split()
            if len(p) != 5:
                continue
            if p[0] == "0":
                warm.append(line.strip())
            else:
                order.setdefault(p[1], len(order))
                graphs.setdefault(int(p[0]), []).append((p[1], int(p[2]), int(p[3]), p[4]))
    rows, base = {}, 0
    for g in sorted(graphs):
        rs = graphs[g]
        ntok = max((n for name, n, _, _ in rs if name == "l_out-0"), default=max(n for _, n, _, _ in rs))
        for name, n, r, h in rs:
            rows[(base + ntok - n + r, name)] = h
        base += ntok
    fp = hashlib.sha256("\n".join(warm).encode()).hexdigest()[:16] if warm else "none"
    return rows, base, fp, order


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--out-a")
    ap.add_argument("--out-b")
    args = ap.parse_args()
    a, na, fa, order = load(args.a)
    b, nb, fb, _ = load(args.b)
    shared = sorted(set(a) & set(b), key=lambda k: (k[0], order[k[1]]))
    only_a, only_b = len(set(a) - set(b)), len(set(b) - set(a))
    diff = [k for k in shared if a[k] != b[k]]
    print(f"token positions: {na} vs {nb}")
    print(f"shared {len(shared)}, only-in-A {only_a}, only-in-B {only_b}, "
          f"identical {len(shared) - len(diff)}, different {len(diff)}")
    print(f"graph-0 fingerprint: A {fa}, B {fb}" + ("  ** GRAPH 0 DIFFERS **" if fa != fb else ""))

    reasons = []
    if not shared:
        reasons.append("no shared rows")
    if only_a or only_b:
        reasons.append(f"rows present in only one log (A {only_a}, B {only_b})")
    for label, path in (("A", args.out_a), ("B", args.out_b)):
        if path and "failed to initialize CUDA" in open(path, encoding="utf-8", errors="replace").read():
            reasons.append(f"{label} fell back to CPU (failed to initialize CUDA)")
    if reasons:
        print("INVALID: " + "; ".join(reasons))
        return 2
    if diff:
        print(f"DIFFERENT: first differing token position {diff[0][0]}, {diff[0][1]}; {len(diff)} of {len(shared)} differ")
        return 1
    print("SAME")
    return 0


sys.exit(main())
