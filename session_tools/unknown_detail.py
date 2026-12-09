import sys, logging
logging.disable(logging.WARNING)
sys.path.insert(0, "src")
from sat_solver import E1CsvParser, Ext, ExtClass, SATSolver, Differential
from sat_solver.ext_class import ZeroClass, Undefined
N = 20
E1 = E1CsvParser("ext_data/Adams-motivic-E2-machine.csv", N, only_one_N=False)
ext = Ext(E1, "yoneda_data/products_all.txt")
k = 0
while 2**k <= N:
    r = 2**k; tp = 0 if k == 0 else 2**(k-1)
    tgt = ExtClass.create_class_from_basis_name(E1, (r-1, 1, 0), f"tau^{tp} {{1-{k}}}")
    ext.add_known_differentials([Differential(ExtClass((0, 0, -r), [True]), tgt, r)])
    k += 1
sat = SATSolver(ext)
bb = sat.find_backbone()
name = lambda c: "0" if c == ZeroClass else "Undef" if c == Undefined else c.class_name(E1)
for src, r in sat.find_unknown_differentials(bb):
    vals = [ZeroClass, Undefined] + ext.get_possible_differential_targets(src, r)
    out = []
    for y in vals:
        i = sat.literal_manager.get_differential_id(Differential(src, y, r))
        st = "TRUE" if i in bb else "false" if -i in bb else "open"
        out.append(f"{name(y)}:{st}")
    print(f"d{r}({name(src)}): " + ", ".join(out))
