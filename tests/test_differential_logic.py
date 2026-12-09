"""
Small hand-checked charts for the differential constraints in SATSolver.

Each test builds a toy E1 page, runs the solver, and compares against the
spectral sequences that actually exist on that chart (worked out by hand in
the docstring). Every real spectral sequence should appear as exactly one
model, so model counts catch both duplicates and wrongly accepted/rejected
patterns.

Queries are phrased so they mean the same thing whether a literal
"d_r(x) = y" is read as an exact E1 vector or as "d_r(x) is congruent to y
modulo classes hit on earlier pages":
    d_is(m, x, r, y)   -- the literal d_r(x) = y is true in model m
    d_is(m, x, r, Z)   -- d_r(x) is zero on the E_r page
    d_is(m, x, r, U)   -- x does not survive to E_r

Layout: all charts live on the line N = s + f - w = 0. In filtration 0 the
degree (a, 0, a) is called S_a; in filtration 1 the degree (c, 1, c+1) is
called T_c. A d_r from S_a lands in T_{a+r-1}, so a source can only reach
targets at the same stem or higher, with r = (target stem) - (source stem) + 1.

Run from the repository root with:
    .venv/bin/python -m unittest discover tests -v
"""

import contextlib
import io
import itertools
import unittest

from pysat.formula import Formula

from sat_solver import Differential, Ext, ExtClass, SATSolver
from sat_solver.ext_class import Undefined as U
from sat_solver.ext_class import ZeroClass as Z


def S(a):
    return (a, 0, a)


def T(c):
    return (c, 1, c + 1)


def vec(deg, bits):
    """vec((1, 1, 2), "10") is the first basis element of that degree."""
    return ExtClass(deg, [c == "1" for c in bits])


def all_vectors(deg, dim):
    return [
        ExtClass(deg, list(v))
        for v in itertools.product([False, True], repeat=dim)
        if any(v)
    ]


def make_solver(dims, known=()):
    """
    Builds the chart {degree: dimension}, with every nonzero vector as a
    class, and returns a SATSolver for it.
    """
    # pysat keeps a global atom pool; reset it so literal ids start at 1.
    Formula.cleanup()
    ext = Ext()
    for deg, dim in dims.items():
        ext.add_classes(all_vectors(deg, dim))
    ext.add_known_differentials(list(known))
    return SATSolver(ext)


def solve(dims, known=()):
    """Returns the solver's models as sets of true differentials."""
    with contextlib.redirect_stdout(io.StringIO()):
        models = make_solver(dims, known).run_sat_solver()
    return [frozenset(m) for m in models]


def forced(dims, known=()):
    with contextlib.redirect_stdout(io.StringIO()):
        solver = make_solver(dims, known)
        return set(solver.find_forced_differentials(solver.find_backbone()))


def d_is(model, source, r, target):
    return Differential(source, target, r) in model


def is_nonzero(model, source, r):
    return not d_is(model, source, r, Z) and not d_is(model, source, r, U)


class SanityChecks(unittest.TestCase):
    def test_single_differential(self):
        """
        x in S_0, t in T_0. The only option is d1(x) = t.
        """
        x, t = vec(S(0), "1"), vec(T(0), "1")
        models = solve({S(0): 1, T(0): 1})
        self.assertEqual(len(models), 1)
        self.assertTrue(d_is(models[0], x, 1, t))

    def test_kernel_of_short_differential_supports_longer_one(self):
        """
        S_0 is 2-dimensional, T_0 and T_1 are 1-dimensional.
        d1: S_0 -> T_0 must be onto (3 choices of nonzero functional). Its
        kernel is one vector, which must then support d2 to T_1; the other
        two vectors are no longer cycles, so their d2 is Undefined.
        3 spectral sequences.
        """
        src = all_vectors(S(0), 2)
        t1 = vec(T(1), "1")
        models = solve({S(0): 2, T(0): 1, T(1): 1})
        self.assertEqual(len(models), 3)
        for m in models:
            kernel = [x for x in src if d_is(m, x, 1, Z)]
            self.assertEqual(len(kernel), 1)
            self.assertTrue(d_is(m, kernel[0], 2, t1))
            for x in src:
                if x != kernel[0]:
                    self.assertTrue(d_is(m, x, 2, U))

    def test_hit_class_cannot_also_support(self):
        """
        Chain x -> t -> w with x in S_0, t in T_0, w in (0, 2, 2).
        t can't be both hit and support a differential, so either x or w
        survives. No spectral sequences.
        """
        models = solve({S(0): 1, T(0): 1, (0, 2, 2): 1})
        self.assertEqual(len(models), 0)

    def test_class_cannot_be_hit_twice(self):
        """
        x in S_1, y in S_0, t in T_1, u in T_2 (all 1-dimensional).
        x can hit t (d1) or u (d2); y can hit t (d2) or u (d3).
          - d1(x) = t: then t is gone, d2(y) must be zero, d3(y) = u.
          - d2(x) = u: then d2(y) = t.
        2 spectral sequences, and d2(y) never hits t after d1(x) = t.
        """
        x, y = vec(S(1), "1"), vec(S(0), "1")
        t = vec(T(1), "1")
        models = solve({S(1): 1, S(0): 1, T(1): 1, T(2): 1})
        self.assertEqual(len(models), 2)
        for m in models:
            if d_is(m, x, 1, t):
                self.assertTrue(d_is(m, y, 2, Z))

    def test_zero_differential_into_hit_class_does_not_kill_source(self):
        """
        x in S_1, y in S_0, t in T_1. d1(x) = t is forced, after which d2(y)
        can only be zero, so y survives. No spectral sequences.
        (Guards against counting "d2(y) = t" as y supporting a differential
        once t is already hit.)
        """
        models = solve({S(1): 1, S(0): 1, T(1): 1})
        self.assertEqual(len(models), 0)


class HitVectorAndSourceShareADegree(unittest.TestCase):
    def test_b_and_a_plus_b_support_differentials_with_same_target(self):
        """
        z in S_0 (1-dim), D = T_0 (2-dim, basis a, b), w in (1, 2, 3).
        d1(z) hits one vector v of D (3 choices). The other two vectors are
        the same class on E2, so both must have d2 = w, and d2(v) = 0.
        3 spectral sequences.
        """
        z, w = vec(S(0), "1"), vec((1, 2, 3), "1")
        D = all_vectors(T(0), 2)
        models = solve({S(0): 1, T(0): 2, (1, 2, 3): 1})
        self.assertEqual(len(models), 3)
        for m in models:
            hit = [v for v in D if d_is(m, z, 1, v)]
            self.assertEqual(len(hit), 1)
            for v in D:
                expected = Z if v == hit[0] else w
                self.assertTrue(d_is(m, v, 2, expected))


class TargetsAreOnlyDefinedModuloEarlierHits(unittest.TestCase):
    """
    Charts where a later differential lands in a degree that an earlier
    differential already partly killed, so its target is only defined up to
    the earlier hit.
    """

    def test_short_then_long_differential_into_2dim_degree(self):
        """
        x in S_1, y in S_0, T_1 is 2-dimensional (basis a, b).
        d1(x) = v for any nonzero v (3 choices). On E2 the degree T_1 is
        1-dimensional, and d2(y) must hit its nonzero class; "v + w" and "w"
        are the same answer. 3 spectral sequences, one model each.
        """
        x, y = vec(S(1), "1"), vec(S(0), "1")
        models = solve({S(1): 1, S(0): 1, T(1): 2})
        self.assertEqual(len(models), 3)
        for m in models:
            self.assertTrue(is_nonzero(m, x, 1))
            self.assertTrue(is_nonzero(m, y, 2))

    def test_known_long_differential_can_name_either_representative(self):
        """
        Same chart. Given d1(x) = a, the statements d2(y) = b and
        d2(y) = a + b describe the same spectral sequence; either one, given
        as a known differential, should leave exactly that one model.
        """
        x, y = vec(S(1), "1"), vec(S(0), "1")
        a, b, ab = vec(T(1), "10"), vec(T(1), "01"), vec(T(1), "11")
        dims = {S(1): 1, S(0): 1, T(1): 2}
        for long_target in (b, ab):
            with self.subTest(long_target=long_target.vector):
                known = [Differential(x, a, 1), Differential(y, long_target, 2)]
                self.assertEqual(len(solve(dims, known)), 1)

    def test_class_already_killed_by_a_sum_cannot_be_hit_again(self):
        """
        x in S_2, y in S_1, w in S_0, all 1-dim; T_2 is 2-dim.
        x, y, w can hit T_2 by d1, d2, d3 respectively. Only two of them can
        kill something: after d1(x) = a and d2(y) = b, the vector a + b is
        already zero on E3, so "d3(w) = a + b" is not a real differential and
        w survives. No spectral sequences.
        """
        models = solve({S(2): 1, S(1): 1, S(0): 1, T(2): 2})
        self.assertEqual(len(models), 0)

    def test_third_source_has_zero_differential_then_dies_later(self):
        """
        Same as above plus u in T_3 (1-dim). Exactly one of x, y, w kills u
        (x by d2, y by d3, w by d4); the other two kill T_2, each case giving
        3 choices of the first hit vector times 1 class for the second.
        9 spectral sequences. Whenever x and y both hit T_2, d3(w) must be
        zero (T_2 is already fully killed) and w dies by d4.
        """
        x, y, w = vec(S(2), "1"), vec(S(1), "1"), vec(S(0), "1")
        u = vec(T(3), "1")
        models = solve({S(2): 1, S(1): 1, S(0): 1, T(2): 2, T(3): 1})
        self.assertEqual(len(models), 9)
        for m in models:
            if is_nonzero(m, x, 1) and is_nonzero(m, y, 2):
                self.assertTrue(d_is(m, w, 3, Z))
                self.assertTrue(d_is(m, w, 4, u))

    def test_linearity_across_representatives(self):
        """
        x in S_1 (1-dim), Y = S_0 (2-dim), T_1 (2-dim), u in T_2 (1-dim).
          - d2(x) = u (so d1(x) = 0): d2 from Y to T_1 must be an
            isomorphism, 6 choices.
          - d1(x) = v (3 choices): d2 from Y onto T_1 / v (3 choices of
            nonzero functional); its kernel vector must then hit u by d3.
            9 choices.
        15 spectral sequences. In the second case the two vectors of Y with
        nonzero d2 land on the same class, which as E1 vectors may be
        written differently; linearity has to accept that.
        """
        models = solve({S(1): 1, S(0): 2, T(1): 2, T(2): 1})
        self.assertEqual(len(models), 15)


class ForcedDifferentials(unittest.TestCase):
    def test_forced_is_true_in_every_model(self):
        charts = [
            {S(0): 2, T(0): 1, T(1): 1},
            {S(1): 1, S(0): 1, T(1): 1, T(2): 1},
            {S(0): 1, T(0): 2, (1, 2, 3): 1},
            {S(2): 1, S(1): 1, S(0): 1, T(2): 2, T(3): 1},
            {S(1): 1, S(0): 2, T(1): 2, T(2): 1},
        ]
        for dims in charts:
            with self.subTest(dims=dims):
                in_every_model = frozenset.intersection(*solve(dims))
                self.assertEqual(forced(dims), in_every_model)

    def test_no_model_raises(self):
        with self.assertRaises(ValueError):
            forced({S(1): 1, S(0): 1, T(1): 1})

if __name__ == "__main__":
    unittest.main()
