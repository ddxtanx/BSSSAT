# usage (from worktree root): try_facts.py max_N label "src|r|tgt" or "src|r|nonzero" ...
# Prints real undetermined counts by N with the tau knowns + the given facts.
import sys, time, logging, collections
logging.disable(logging.WARNING)
sys.path.insert(0, "src")
from pysat.formula import Formula
from sat_solver import E1CsvParser, Ext, ExtClass, SATSolver, Differential
from sat_solver.ext_class import ZeroClass, Undefined
N, label = int(sys.argv[1]), sys.argv[2]
E1 = E1CsvParser("ext_data/Adams-motivic-E2-machine.csv", N, only_one_N=False)
ext = Ext(E1, "yoneda_data/products_all.txt")
k = 0
while 2**k <= N:
    r = 2**k; tp = 0 if k == 0 else 2**(k-1)
    ext.add_known_differentials([Differential(ExtClass((0, 0, -r), [True]),
        ExtClass.create_class_from_basis_name(E1, (r-1, 1, 0), f"tau^{tp} {{1-{k}}}"), r)])
    k += 1
def cls(name):
    for d, basis in E1.sfw_dict.items():
        for i, e in enumerate(basis):
            if e["name"] == name:
                return ExtClass(d, [j == i for j in range(len(basis))])
    raise KeyError(name)
nonzero = []
for spec in sys.argv[3:]:
    s, r, t = spec.split("|")
    if t == "nonzero": nonzero.append((cls(s), int(r)))
    else: ext.add_known_differentials([Differential(cls(s), cls(t), int(r))])
class Solver(SATSolver):
    def create_known_differential_clauses(self):
        ids = super().create_known_differential_clauses()
        for x, r in nonzero:
            for y in (ZeroClass, Undefined):
                ids.append(-self.literal_manager.get_differential_id(Differential(x, y, r)))
        return ids
t0 = time.time()
sat = Solver(ext)
try:
    bb = sat.find_backbone()
except ValueError:
    print(f"{label}: NO SOLUTION"); sys.exit()
by_N = collections.Counter()
for src, r in sat.find_unknown_differentials(bb):
    s, f, w = src.get_classdegree(); by_N[s + f - w] += 1
print(f"{label}: undetermined by N {dict(sorted(by_N.items()))} ({time.time()-t0:.0f}s)", flush=True)
