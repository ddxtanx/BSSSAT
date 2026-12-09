# Compare old bockstein-diff.csv (traditional names) with solver forced list (main20.log), N <= 20.
import csv, re, collections, sys
OLD = "/home/ebelmont/other/Dropbox/ExtAR/public-data/bockstein-diff.csv"
LOG = sys.argv[1] if len(sys.argv) > 1 else "/tmp/claude-1000/s/483352421073/scratchpad/main20.log"
MAXN = int(sys.argv[2]) if len(sys.argv) > 2 else 20
deg = lambda r: (int(r["stem"]), int(r["Adams filtration"]), int(r["weight"]))
trad = {r["name"]: deg(r) for r in csv.DictReader(open("ext_data/Adams-motivic-E2.csv"))}
mach_by_deg = collections.defaultdict(list)
for r in csv.DictReader(open("ext_data/Adams-motivic-E2-machine.csv")):
    mach_by_deg[deg(r)].append(r["name"])
def split_tau(name):
    m = re.fullmatch(r"t(?:\^(\d+))? (.+)", name)
    if m: return int(m.group(1) or 1), m.group(2)
    return 0, name
mach_meta = {}
for r in csv.DictReader(open("ext_data/Adams-motivic-E2-machine.csv")):
    mach_meta[r["name"]] = (deg(r), int(r["tautorsion"]))
def chart_classes_at(d):
    s, f, w = d
    out = []
    for n, ((s2, f2, w2), tt) in mach_meta.items():
        if s2 == s and f2 == f and w2 >= w:
            k = w2 - w
            if (tt == 0 or k < tt) and s + f - 2 * w2 != 0 or (k > 0 and (tt == 0 or k < tt)):
                out.append(f"tau^{k} {n}")
    return out
def by_degree(d):
    c = chart_classes_at(d)
    return (c[0], d) if len(c) == 1 else (None, f"{len(c)} chart classes at {d}: {c}")
def to_machine(name):
    """'t^k X' -> ('tau^k {a-b}', degree) or (None, reason)"""
    k, base = split_tau(name.strip())
    if base not in trad: return None, f"unknown trad name {base!r}"
    s, f, w = trad[base]
    cands = mach_by_deg[(s, f, w)]
    if len(cands) != 1: return None, f"{base} at {(s,f,w)} has {len(cands)} machine classes {cands}"
    return f"tau^{k} {cands[0]}", (s, f, w - k)
# solver results
zero = collections.defaultdict(set); nonzero = collections.defaultdict(dict); undef = {}
for line in open(LOG):
    m = re.match(r"d_(\d+):\s+(.+?)\s+->\s+(.+?)\s*$", line)
    if not m: continue
    r, src, tgt = int(m.group(1)), m.group(2), m.group(3)
    if tgt == "0": zero[src].add(r)
    elif tgt == "Undef": undef[src] = min(r, undef.get(src, 99))
    else: nonzero[src].setdefault(r, []).append(tgt)
unknown_srcs = set(sys.argv[3].split(";")) if len(sys.argv) > 3 else set()
def solver_diff(src):
    """first page with a genuinely nonzero differential (nonzero forced, zero not forced)"""
    for r in sorted(nonzero[src]):
        if r not in zero[src]:
            return r, nonzero[src][r]
    return None
stats = collections.Counter(); issues = []
for row in csv.DictReader(open(OLD)):
    N = int(row["s+f-w"])
    if N > MAXN: continue
    r_old = int(row["diff length"])
    ts, tf, tw = int(row["s"]), int(row["f"]), int(row["s"]) - int(row["s-w"])
    src, sdeg = to_machine(row["source"])
    if src is None:
        src, sdeg = by_degree((ts - (r_old - 1), tf - 1, tw - r_old) if r_old else (ts, tf, tw))
        if src is not None: stats["source matched by degree"] += 1
    if src is None:
        stats["unmapped source"] += 1; issues.append(f"UNMAPPED source {row['source']}: {sdeg}"); continue
    if src in unknown_srcs:
        stats["solver undetermined"] += 1; issues.append(f"undetermined in solver: {row['source']} = {src}; old: d{r_old} -> {row['target']}"); continue
    mine = solver_diff(src)
    if r_old == 0:
        if mine is None: stats["agree (permanent)"] += 1
        else: stats["DISAGREE"] += 1; issues.append(f"DISAGREE {row['source']} = {src}: old permanent, solver d{mine[0]} -> {mine[1]}")
        continue
    tgt, tdeg = to_machine(row["target"])
    if tgt is None:
        tgt, tdeg = by_degree((ts, tf, tw))
        if tgt is not None: stats["target matched by degree"] += 1
    if mine is None:
        stats["DISAGREE"] += 1; issues.append(f"DISAGREE {row['source']} = {src}: old d{r_old} -> {row['target']}, solver: no nonzero differential"); continue
    if mine[0] != r_old:
        stats["DISAGREE"] += 1; issues.append(f"DISAGREE {row['source']} = {src}: old d{r_old} -> {row['target']} ({tgt}), solver d{mine[0]} -> {mine[1]}"); continue
    if tgt is None:
        stats["same page, target unmapped"] += 1; issues.append(f"same page, can't map old target {row['target']} ({tdeg}); solver {mine[1]}"); continue
    if tgt in mine[1]: stats["agree (differential)"] += 1
    else: stats["same page, target differs"] += 1; issues.append(f"TARGET? {row['source']} = {src}: d{r_old} old {row['target']} = {tgt}, solver {mine[1]}")
print(dict(stats))
for i in issues: print(" ", i)
# reverse direction: solver nonzero differentials whose source isn't a source row in the old file
old_srcs = set()
for row in csv.DictReader(open(OLD)):
    if int(row["s+f-w"]) > MAXN: continue
    r_old = int(row["diff length"]); ts, tf, tw = int(row["s"]), int(row["f"]), int(row["s"]) - int(row["s-w"])
    src, _ = to_machine(row["source"])
    if src is None: src, _ = by_degree((ts - (r_old - 1), tf - 1, tw - r_old) if r_old else (ts, tf, tw))
    old_srcs.add(src)
missing = []
for src in set(nonzero) | set(zero):
    if "+" in src: continue
    d = solver_diff(src)
    if d and src not in old_srcs: missing.append(f"{src}: solver d{d[0]} -> {d[1]}")
print("solver differentials with no source row in old file:", len(missing))
import collections as C; print(C.Counter(int(m.split(" d")[1].split()[0]) for m in missing)); [print("  ", m) for m in sorted(missing) if int(m.split(" d")[1].split()[0]) >= 2]
