import sys
def rows(p):
    return [l.rstrip("\n") for l in open(p, encoding="utf-8") if len(l.split()) == 5 and l.split()[0] != "0"]
a, b = rows(sys.argv[1]), rows(sys.argv[2])
for i, (x, y) in enumerate(zip(a, b)):
    if x != y:
        print("prev:", a[i-1] if i else "(none)"); print("A:", x); print("B:", y); break
else:
    print("no difference" if len(a) == len(b) else f"no difference in common rows; lengths {len(a)} vs {len(b)}")
