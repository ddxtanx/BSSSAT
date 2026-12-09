# Scratch driver (not for commit). Run from the worktree root so "src" is the fixed code:
#   cd .worktrees/breaktime && .venv/bin/python ../../session_tools/drive_with_old_facts.py 28 LOG
# Repeatedly: solve at max_N, find the lowest N (<= max_N - 2) with undetermined
# differentials, add ONE fact from the old CSV for a stuck source (preferring facts whose
# diff.xlsx reason is not "only possibility"), and re-solve. Records discrepancies.
import sys, csv, re, time, logging, collections
logging.disable(logging.WARNING)
sys.path.insert(0, "src")
sys.path.insert(0, "/home/ebelmont/BSSSAT/session_tools")
from pysat.formula import Formula
from sat_solver import E1CsvParser, Ext, ExtClass, SATSolver, Differential
from sat_solver.ext_class import ZeroClass, Undefined
from read_xlsx import read

MAXN = int(sys.argv[1])
LOG = open(sys.argv[2], "a")
def log(*a):
    print(*a, flush=True); print(*a, file=LOG, flush=True)

OLD = "/home/ebelmont/other/Dropbox/ExtAR/public-data/bockstein-diff.csv"
SHEET = "/home/ebelmont/Dropbox/ExtAR/Bockstein tables/diff.xlsx"
deg = lambda r: (int(r["stem"]), int(r["Adams filtration"]), int(r["weight"]))
trad = {r["name"]: deg(r) for r in csv.DictReader(open("ext_data/Adams-motivic-E2.csv"))}
mach_meta = {r["name"]: (deg(r), int(r["tautorsion"])) for r in csv.DictReader(open("ext_data/Adams-motivic-E2-machine.csv"))}

E1 = E1CsvParser("ext_data/Adams-motivic-E2-machine.csv", MAXN, only_one_N=False)
def chart_names_at(d):
    return [e["name"] for e in E1.sfw_dict.get(d, [])]
def cls(name):
    for d, basis in E1.sfw_dict.items():
        for i, e in enumerate(basis):
            if e["name"] == name:
                return ExtClass(d, [j == i for j in range(len(basis))])
    return None
def to_machine(tname, fallback_deg):
    m = re.fullmatch(r"t(?:\^(\d+))? (.+)", tname.strip())
    k, base = (int(m.group(1) or 1), m.group(2)) if m else (0, tname.strip())
    d = None
    if base in trad:
        s, f, w = trad[base]; d = (s, f, w - k)
    elif fallback_deg is not None:
        d = fallback_deg
    if d is None: return None
    names = chart_names_at(d)
    return names[0] if len(names) == 1 else None

reasons = {}
for r in read(SHEET)["xl/worksheets/sheet1.xml"][1:]:
    if r.get("A"): reasons[r["A"].strip()] = r.get("L", "").replace("\n", " ")

old_facts = {}   # machine source name -> (r, machine target name or None for permanent, trad source, trad target)
for row in csv.DictReader(open(OLD)):
    row = {k: (v or "").strip() for k, v in row.items()}
    N = int(row["s+f-w"]); r = int(row["diff length"])
    if N > MAXN: continue
    ts, tf, tw = int(row["s"]), int(row["f"]), int(row["s"]) - int(row["s-w"])
    sdeg = (ts - (r - 1), tf - 1, tw - r) if r else (ts, tf, tw)
    src = to_machine(row["source"], sdeg)
    if src is None: continue
    tgt = to_machine(row["target"], (ts, tf, tw)) if r else None
    # tgt None with r > 0: target name ambiguous on the chart; use "d_r(src) is nonzero" only
    old_facts[src] = (r, tgt, row["source"], row["target"])

ext = Ext(E1, "yoneda_data/products_all.txt")
k = 0
while 2**k <= MAXN:
    r = 2**k; tp = 0 if k == 0 else 2**(k-1)
    tgt = ExtClass.create_class_from_basis_name(E1, (r-1, 1, 0), f"tau^{tp} {{1-{k}}}")
    ext.add_known_differentials([Differential(ExtClass((0, 0, -r), [True]), tgt, r)])
    k += 1

nonzero_facts = []   # (ExtClass, r): d_r(x) is nonzero (target not identified)
class Solver(SATSolver):
    def create_known_differential_clauses(self):
        ids = super().create_known_differential_clauses()
        for x, r in nonzero_facts:
            for y in (ZeroClass, Undefined):
                i = self.literal_manager.get_differential_id(Differential(x, y, r))
                if i is not None:
                    ids.append(-i)
        return ids

added = []
tried = set()
import os
for spec in filter(None, os.environ.get("SEED", "").split(";")):   # "src|r|tgt" or "src|r|nonzero"
    a, r, t = spec.split("|")
    if t == "nonzero":
        nonzero_facts.append((cls(a), int(r)))
    else:
        ext.add_known_differentials([Differential(cls(a), cls(t), int(r))])
    tried.add(a)
    added.append("seed: " + spec)
iteration = 0
while True:
    iteration += 1
    Formula.cleanup()
    t0 = time.time()
    sat = Solver(ext)
    try:
        bb = sat.find_backbone()
    except ValueError:
        log(f"iter {iteration}: NO SOLUTION after adding {added[-1] if added else None}  <-- contradiction")
        break
    unknown = sat.find_unknown_differentials(bb)
    by_N = collections.defaultdict(set)
    for src, r in unknown:
        s, f, w = src.get_classdegree()
        by_N[s + f - w].add(src.class_name(E1))
    log(f"iter {iteration}: {len(unknown)} undetermined ({time.time()-t0:.0f}s); by N: " + ", ".join(f"{n}:{len(v)}" for n, v in sorted(by_N.items())))
    low = [n for n in sorted(by_N) if n <= MAXN - 2]
    if not low:
        log("nothing undetermined below the top two rows: done"); break
    n0 = low[0]
    stuck = sorted(by_N[n0])
    log(f"   lowest stuck N={n0}: {stuck}")
    lm = sat.literal_manager
    st = lambda i: True if i in bb else False if -i in bb else None
    # check every old fact at N <= n0 against the current backbone (discrepancy detector)
    cands = []
    for name in stuck:
        if name not in old_facts or name in tried: continue
        r, tgt, tsrc, ttgt = old_facts[name]
        x = cls(name)
        reason = reasons.get(tsrc, "")
        cands.append(("nly possibility" in reason, name, r, tgt, tsrc, ttgt, reason))
    if not cands:
        log(f"   no usable old fact for any stuck source at N={n0}: stop"); break
    cands.sort()
    _, name, r, tgt, tsrc, ttgt, reason = cands[0]
    tried.add(name)
    x = cls(name)
    if r == 0:
        new = [Differential(x, ZeroClass, q) for q in ext.r_with_nonzero_target(x.get_classdegree())]
        desc = f"{tsrc} = {name} permanent"
    elif tgt is None:
        zero = lm.get_differential_id(Differential(x, ZeroClass, r))
        if zero is None or st(zero) is True:
            log(f"   DISCREPANCY: old d{r}({tsrc}) nonzero is ruled out by the solver; skipping")
            continue
        nonzero_facts.append((x, r))
        desc = f"d{r}({tsrc}) = {ttgt}  [{name}: d{r} nonzero, target not named]"
        log(f"   adding old fact: {desc}   reason in sheet: {reason[:150] or '(no sheet row)'}")
        added.append(desc)
        continue
    else:
        y = cls(tgt)
        lit = lm.get_differential_id(Differential(x, y, r))
        zero = lm.get_differential_id(Differential(x, ZeroClass, r))
        if lit is None or st(lit) is False or st(zero) is True:
            log(f"   DISCREPANCY: old d{r}({tsrc}) = {ttgt} [{name} -> {tgt}] is ruled out by the solver; skipping")
            continue
        new = [Differential(x, y, r)]
        desc = f"d{r}({tsrc}) = {ttgt}  [{name} -> {tgt}]"
    log(f"   adding old fact: {desc}   reason in sheet: {reason[:150] or '(no sheet row)'}")
    ext.add_known_differentials(new)
    added.append(desc)

log("facts added: " + (" ; ".join(added) if added else "none"))
if len(sys.argv) > 3:   # write the final forced differentials (one value per (x, r)) for compare_old.py
    forced = [d for d in sat.find_forced_differentials(bb) if d.source != ZeroClass]
    fz = {(d.source, d.degree_of_differential) for d in forced if d.target == ZeroClass}
    with open(sys.argv[3], "w") as fh:
        for d in forced:
            if d.target == ZeroClass or (d.source, d.degree_of_differential) not in fz:
                t = "0" if d.target == ZeroClass else "Undef" if d.target == Undefined else d.target.class_name(E1)
                print(f"d_{d.degree_of_differential}:  {d.source.class_name(E1)}  ->  {t}", file=fh)
    log(f"forced list written to {sys.argv[3]}")
