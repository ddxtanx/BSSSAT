import sys
from collections import defaultdict
from pathlib import Path

# these imports are only for test run.
# from types import SimpleNamespace

# from pysat.solvers import Solver

# from sat_solver.ext import UnknownProductError
# from sat_solver.ext_class import ZeroClass
#####################


# Allow this file to be run directly even when the editable install is unavailable.
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from sat_solver import E1CsvParser, Ext, ExtClass, SATSolver, Differential

ZeroClass: ExtClass = ExtClass(None, [True])
Undefined: ExtClass = ExtClass(None, [False])

max_N = 4


#this is only for test run.
# class ToyExt(Ext):
#     def __init__(self):
#         super().__init__()

#         # create_Leibniz_clauses_for_source reads E1.max_N
#         self.E1 = SimpleNamespace(max_N=3)

#         # The product table maps pairs of ExtClass objects to their product.
#         self.manual_products = {}

#     def set_product(self, left, right, result):
#         self.manual_products[(left, right)] = result
#         self.manual_products[(right, left)] = result

#     def multiply_classes(self, left, right):
#         if left == ZeroClass or right == ZeroClass:
#             return ZeroClass

#         product = self.manual_products.get((left, right))

#         if product is None:
#             raise UnknownProductError(
#                 f"No toy product specified for {left} * {right}"
#             )

#         return product
# ########################

def main():
    E1 = E1CsvParser("ext_data/Adams-motivic-E2-machine.csv", max_N, only_one_N = False)  # s+f-w = 2
    print(E1.sfw_dict)
    all_classes = E1.make_all_lin_combs()
    ext_classes = [ExtClass(*x) for x in all_classes]
    print("number of E1 classes: ", len(ext_classes))
    for x in ext_classes:
        print(x.class_name(E1), x.get_classdegree())
    ext = Ext(E1, "yoneda_data/products_all.txt")

    # comment out these four lines if you want to try a different N = s+f-w
    # t2, t1h0, h02, th1 = ext_classes
    # print("\nAdding known differential d_2(t^2) = t h1")
    # diff1 = Differential(t2, th1, 2)
    # ext.add_known_differentials([diff1])

    # Add Known differential for tau-multiple:
    k = 0
    while 2**k <= max_N:
        r = 2**k
        source_degree = (0, 0, -r)
        source_name = f"tau^{r} {{0-0}}"
        source = ExtClass(source_degree, [True])

        taupower = 0 if k == 0 else 2**(k-1)
        target_degree = (r-1, 1, 0)
        target_name = f"tau^{taupower} {{1-{k}}}"
        target= ExtClass.create_class_from_basis_name(E1, target_degree, target_name)
        diff2 = Differential(source, target, r)
        ext.add_known_differentials([diff2])
        k += 1

  


    iteration = 0
    while True:
        iteration += 1
        sat_solver = SATSolver(ext)
        backbone = sat_solver.find_backbone()
        forced = sat_solver.find_forced_differentials(backbone)
        known_differentials = set(ext.get_known_differentials())
        newly_forced = [
            differential
            for differential in forced
            if differential.source != ZeroClass
            and differential not in known_differentials
        ]
        if not newly_forced:
            print(
                f"\nSAT iteration {iteration}: no new forced differentials; stopping."
            )
            break

        ext.add_known_differentials(newly_forced)
        print(
            f"\nSAT iteration {iteration}: added {len(newly_forced)} "
            "newly forced differentials; rerunning."
        )

    unknown = sat_solver.find_unknown_differentials(backbone)
    print("\nnumber of SAT variables: ", len(sat_solver.literal_manager.variables))

    print("\nForced differentials:")
    forced = [d for d in forced if d.source != ZeroClass]
    for diff in sorted(forced, key=lambda d: (d.degree_of_differential, d.source.get_classdegree())):
        r = diff.degree_of_differential
        print(f"d_{r}: ", diff.source.class_name(E1), " -> ", diff.target.class_name(E1))

    print("\nnumber of unknown differentials: ", len(unknown))
    unknown_by_page = defaultdict(list)
    for source, r in unknown:
        unknown_by_page[r].append(source)
    for r in sorted(unknown_by_page):
        sources = sorted(unknown_by_page[r], key=lambda x: x.get_classdegree())
        print(f"d_{r}: {len(sources)} unknown, e.g.", ", ".join(x.class_name(E1) for x in sources[:5]))

#test run
# def toy_leibniz_example():
#     a = ExtClass((1, 0, 0), [True])
#     b = ExtClass((2, 0, 0), [True])

#     # Possible d_2 targets
#     y = ExtClass((2, 1, 2), [True])
#     z = ExtClass((3, 1, 2), [True])

#     # c = a*b
#     c = ExtClass((3, 0, 0), [True])

#     # u = y*b and v = a*z.
#     # Both products belong to degree (4, 1, 2).
#     u = ExtClass((4, 1, 2), [True, False])
#     v = ExtClass((4, 1, 2), [False, True])

#     # Over F_2, u + v has vector [True, True].
#     u_plus_v = u + v

#     ext = ToyExt()

#     ext.add_classes([a,b,y,z,c,u,v,u_plus_v])

#     ext.set_product(a, b, c)
#     ext.set_product(y, b, u)
#     ext.set_product(a, z, v)

#     print("a*b =", ext.multiply_classes(a, b))
#     print("y*b =", ext.multiply_classes(y, b))
#     print("a*z =", ext.multiply_classes(a, z))

#     right_hand_side = (ext.multiply_classes(y, b) + ext.multiply_classes(a, z))

#     print("yb + az =", right_hand_side)
#     print("Expected u + v:", right_hand_side == u_plus_v)

#     sat = SATSolver(ext)
#     sat.create_literals()
#     leibniz_formula = sat.create_Leibniz_clauses_for_source(a, 2)

#     print("Leibniz formula:")
#     #print(leibniz_formula)

# #test 1
#     # Retrieve the SAT atoms for the three relevant statements.
#     a_to_y = sat.literal_manager.get_differential_atom(Differential(a, y, 2))

#     b_to_z = sat.literal_manager.get_differential_atom(Differential(b, z, 2))

#     c_to_sum = sat.literal_manager.get_differential_atom(Differential(c, u_plus_v, 2))

#     # Convert the Leibniz formula into SAT clauses.
#     leibniz_formula.clausify()

#     solver = Solver()
#     solver.append_formula(leibniz_formula)

#     print("\nTesting ordinary d_2 Leibniz rule...")

#     # First make sure the premise itself is possible.
#     premise_is_possible = solver.solve(
#         assumptions=[a_to_y.name,b_to_z.name,])

#     print("Premise is possible:", premise_is_possible)

#     assert premise_is_possible, ("The premise d_2(a)=y and d_2(b)=z is unexpectedly inconsistent.")

#     # Now try to violate the expected Leibniz conclusion.
#     violation_is_possible = solver.solve(
#         assumptions=[a_to_y.name,b_to_z.name,-c_to_sum.name,])

#     print("Leibniz violation is possible:",violation_is_possible)

#     assert not violation_is_possible, ("Leibniz did not force d_2(c)=u+v.")

#     print("Test 1 passed: d_2(c)=u+v is forced.")

# #test 2
#     print("\nTesting Leibniz when d_2(a)=0...")

#     a_to_zero = sat.literal_manager.get_differential_atom(Differential(a, ZeroClass, 2))

#     c_to_v = sat.literal_manager.get_differential_atom(Differential(c, v, 2))

#     # Check that the premise d_2(a)=0 and d_2(b)=z is possible.
#     premise_is_possible = solver.solve(assumptions=[a_to_zero.name,b_to_z.name,])

#     print("Premise is possible:", premise_is_possible)

#     assert premise_is_possible, ("The premise d_2(a)=0 and d_2(b)=z is unexpectedly inconsistent.")

#     # Since d_2(a)=0, Leibniz should give:
#     # d_2(ab) = d_2(a)b + a*d_2(b)= 0*b + a*z = v
#     # Try to make d_2(c)=v false.
#     violation_is_possible = solver.solve(assumptions=[a_to_zero.name,b_to_z.name,-c_to_v.name,])

#     print("Leibniz violation is possible:",violation_is_possible)

#     assert not violation_is_possible, ("Leibniz did not force d_2(c)=v when d_2(a)=0.")

#     print("Test 2 passed: d_2(c)=v is forced.")

# #test 3
#     print("\nTesting Leibniz when d_2(b)=0...")

#     b_to_zero = sat.literal_manager.get_differential_atom(
#         Differential(b, ZeroClass, 2))

#     c_to_u = sat.literal_manager.get_differential_atom(
#         Differential(c, u, 2))

#     # Check that the premise d_2(a)=y and d_2(b)=0 is possible.
#     premise_is_possible = solver.solve(assumptions=[a_to_y.name,b_to_zero.name, ] )

#     print("Premise is possible:", premise_is_possible)

#     assert premise_is_possible, ("The premise d_2(a)=y and d_2(b)=0 is unexpectedly inconsistent.")

#     # Since d_2(b)=0, Leibniz should give:
#     # d_2(ab) = d_2(a)b + a*d_2(b)= y*b + a*0 = u
#     # Try to make d_2(c)=u false.
#     violation_is_possible = solver.solve(assumptions=[a_to_y.name,b_to_zero.name, -c_to_u.name,])
#     print("Leibniz violation is possible:", violation_is_possible)

#     assert not violation_is_possible, ("Leibniz did not force d_2(c)=u when d_2(b)=0." )
#     print("Test 3 passed: d_2(c)=u is forced.")    
# ####################################








def print_model_diffs(all_models, idx1, idx2):
    """ all_models[i] is a list of differentials that are true in model i """
    if len(all_models) > max(idx1, idx2):
        m1 = all_models[idx1]
        m2 = all_models[idx2]
        print(f"\nIn model {idx1} but not model {idx2}: ")
        for x in m1:
            if x not in m2:
                print(x)
        print(f"\nIn model {idx2} but not model {idx1}: ")
        for x in m2:
            if x not in m1:
                print(x)
    else:
        print("not enough solutions")


if __name__ == "__main__":
  main()
    # toy_leibniz_example()