# usage: leib_modes.py N mode outfile ; modes: none tau gen gen_notau tau+gen_notau both
import sys, time, logging
logging.disable(logging.WARNING)
sys.path.insert(0, "src")
from sat_solver import E1CsvParser, Ext, ExtClass, SATSolver, Differential
from sat_solver.ext_class import ZeroClass
N, mode, out = int(sys.argv[1]), sys.argv[2], sys.argv[3]
use_h = len(sys.argv) > 4 and sys.argv[4] == "h"
is_tau = lambda c: c.get_classdegree()[:2] == (0, 0)
gen_orig = SATSolver.create_Leibniz_clauses_for_source
tau_orig = SATSolver.create_tau_leibniz_clauses_for_source
use_tau = mode in ("tau", "tau+gen_notau", "both")
use_gen = mode in ("gen", "gen_notau", "tau+gen_notau", "both")
notau = mode in ("gen_notau", "tau+gen_notau")
calls = {"gen_pairs": 0}
def gen(self, source, r):
    if not use_gen or (notau and is_tau(source)):
        return None
    if notau:
        orig_get = self.E1_page.get_classes
        self.E1_page.get_classes = lambda: [c for c in orig_get() if not is_tau(c)]
        try:
            return gen_orig(self, source, r)
        finally:
            self.E1_page.get_classes = orig_get
    return gen_orig(self, source, r)
SATSolver.create_Leibniz_clauses_for_source = gen
from sat_solver.hitbefore import HitBefore
from pysat.formula import And, Implies, Neg
CHOW0 = ["{1-1}", "{1-2}", "{1-3}", "{1-4}", "{1-5}", "{1-6}", "{3-10}", "{4-17}"]
hstats = {"clauses": 0, "unknown_products": 0}
def mult_name(self, a, x):
    """bare Chow-0 class named a times chart class x -> ExtClass, or None if unknown/off chart"""
    if x == ZeroClass:
        return ZeroClass
    E1 = self.E1_page.E1
    if not hasattr(self, "_meta"):
        self._meta = {e["name"]: e for e in E1.all_csv_classes}
    meta = self._meta[a]
    s, f, w = x.get_classdegree()
    deg = (s + meta["stem"], f + meta["Adams filtration"], w + meta["weight"])
    if deg[0] + deg[1] - deg[2] > E1.max_N:
        return None
    basis = E1.sfw_dict.get(deg, [])
    idx = {(e["base_name"], e["taupower"]): i for i, e in enumerate(basis)}
    vec = [False] * len(basis)
    for e, c in zip(E1.sfw_dict[x.get_classdegree()], x.get_vector()):
        if not c:
            continue
        b, k = e["base_name"], e["taupower"]
        if b == "{0-0}":
            terms = [{"base_name": a, "taupower": 0}]
        else:
            terms = self.E1_page.product_table.get((a, b), self.E1_page.product_table.get((b, a)))
        if terms is None:
            hstats["unknown_products"] += 1
            return None
        for t in terms:
            i = idx.get((t["base_name"], t["taupower"] + k))
            if i is not None:
                vec[i] ^= True
    return ExtClass(deg, vec) if any(vec) else ZeroClass
def chow0_clauses(self, source, r):
    clauses = []
    targets = [ZeroClass, *self.E1_page.get_possible_differential_targets(source, r)]
    atoms = [(t, self._leibniz_atom(source, t, r)) for t in targets]
    for a in CHOW0:
        ax = mult_name(self, a, source)
        if ax is None:
            continue
        for z, premise in atoms:
            az = mult_name(self, a, z)
            if az is None:
                continue
            if ax == ZeroClass:
                if az == ZeroClass:
                    continue
                incoming = sorted(self.E1_page.r_with_nonzero_source(az.get_classdegree()))
                if not incoming or r <= incoming[0]:
                    clauses.append(Neg(premise)); continue
                cp = next((q for q in incoming if q >= r), incoming[-1] + 1)
                clauses.append(Implies(premise, self.literal_manager.variables_to_ids[HitBefore(az, cp)]))
                continue
            cons = self.literal_manager.get_differential_atom(Differential(ax, az, r))
            if cons is None:
                if az == ZeroClass:
                    continue
                raise ValueError(f"missing atom {Differential(ax, az, r)}")
            clauses.append(Implies(premise, cons))
    hstats["clauses"] += len(clauses)
    return clauses
def tau_plus_h(self, s, r):
    parts = []
    if use_tau:
        f = tau_orig(self, s, r)
        if f is not None:
            parts.append(f)
    if use_h:
        parts += chow0_clauses(self, s, r)
    return And(*parts) if parts else None
SATSolver.create_tau_leibniz_clauses_for_source = tau_plus_h

E1 = E1CsvParser("ext_data/Adams-motivic-E2-machine.csv", N, only_one_N=False)
ext = Ext(E1, "yoneda_data/products_all.txt")
k = 0
while 2**k <= N:
    r = 2**k
    tp = 0 if k == 0 else 2**(k-1)
    tgt = ExtClass.create_class_from_basis_name(E1, (r-1, 1, 0), f"tau^{tp} {{1-{k}}}")
    ext.add_known_differentials([Differential(ExtClass((0, 0, -r), [True]), tgt, r)])
    k += 1
t0 = time.time()
sat = SATSolver(ext)
backbone = sat.find_backbone()
forced = [d for d in sat.find_forced_differentials(backbone) if d.source != ZeroClass]
unknown = sat.find_unknown_differentials(backbone)
dt = time.time() - t0
with open(out, "w") as fh:
    for d in sorted(f"d{d.degree_of_differential}: {d.source.class_name(E1)} -> {d.target.class_name(E1)}" for d in forced):
        print(d, file=fh)
print(f"N={N} {mode + ('+h' if use_h else ''):16s} hclauses={hstats['clauses']} hunknown={hstats['unknown_products']} unknown={len(unknown):5d} forced={len(forced):5d} time={dt:6.1f}s")
