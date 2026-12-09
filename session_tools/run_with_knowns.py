# usage: run_with_knowns.py max_N out_forced_log [src|r|tgt ...]   (names like "tau^13 {4-3}")
# Real solver code + main.py's tau knowns + extra knowns. Reports REAL unknowns by N
# (zero/undef literal open, or nonzero with no target forced) and writes the forced list.
import sys, time, logging, collections
logging.disable(logging.WARNING)
sys.path.insert(0, "src")
from sat_solver import E1CsvParser, Ext, ExtClass, SATSolver, Differential
from sat_solver.ext_class import ZeroClass, Undefined
N, out = int(sys.argv[1]), sys.argv[2]
E1 = E1CsvParser("ext_data/Adams-motivic-E2-machine.csv", N, only_one_N=False)
ext = Ext(E1, "yoneda_data/products_all.txt")
k = 0
while 2**k <= N:
    r = 2**k; tp = 0 if k == 0 else 2**(k-1)
    tgt = ExtClass.create_class_from_basis_name(E1, (r-1, 1, 0), f"tau^{tp} {{1-{k}}}")
    ext.add_known_differentials([Differential(ExtClass((0, 0, -r), [True]), tgt, r)])
    k += 1
def by_name(name):
    for deg, basis in E1.sfw_dict.items():
        for i, e in enumerate(basis):
            if e["name"] == name:
                return ExtClass(deg, [j == i for j in range(len(basis))])
    raise KeyError(name)
for spec in sys.argv[3:]:
    s, r, t = spec.split("|")
    ext.add_known_differentials([Differential(by_name(s), by_name(t), int(r))])
    print("added known:", spec)
t0 = time.time()
sat = SATSolver(ext)
bb = sat.find_backbone()
lm = sat.literal_manager
st = lambda i: True if i in bb else False if -i in bb else None
real = collections.defaultdict(list)
for src in ext.get_classes():
    for r in ext.r_with_nonzero_target(src.get_classdegree()):
        z = st(lm.get_differential_id(Differential(src, ZeroClass, r)))
        u = st(lm.get_differential_id(Differential(src, Undefined, r)))
        bad = z is None or u is None
        if not bad and not z and not u:
            bad = not any(st(lm.get_differential_id(Differential(src, y, r))) for y in ext.get_possible_differential_targets(src, r))
        if bad:
            s_, f_, w_ = src.get_classdegree()
            real[s_ + f_ - w_].append(f"d{r}({src.class_name(E1)})")
print("solver's own count (find_unknown_differentials):", len(sat.find_unknown_differentials(bb)))
name = lambda c: c.class_name(E1)
with open(out, "w") as fh:
    for d in sat.find_forced_differentials(bb):
        if d.source != ZeroClass:
            print(f"d_{d.degree_of_differential}:  {name(d.source)}  ->  {name(d.target) if d.target not in (ZeroClass, Undefined) else ('0' if d.target == ZeroClass else 'Undef')}", file=fh)
print(f"max_N={N}: {sum(len(v) for v in real.values())} really undetermined, {time.time()-t0:.0f}s")
for n in sorted(real):
    print(f"  N={n}: " + ", ".join(sorted(real[n])))
