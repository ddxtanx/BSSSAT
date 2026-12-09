# Scratch: fill missing bare products by associativity, x*y = g*(x'*y) when the table says x = g*x' exactly.
import sys, collections, runpy
sys.path.insert(0, "src")
from sat_solver.ext import Ext, UnknownProductError
stats = collections.Counter()
orig = Ext._base_product
def table_terms(self, a, b):
    return orig(self, a, b)
def decompositions(self):
    if not hasattr(self, "_decomp"):
        d = collections.defaultdict(list)
        for (g, x), terms in self.product_table.items():
            if len(terms) == 1 and terms[0]["taupower"] == 0:
                d[terms[0]["base_name"]].append((g, x))
        self._decomp = d
    return self._decomp
def alive(self, Z, k):
    t = self._class_metadata(Z)["tautorsion"]
    return t == 0 or k < t
def assoc_product(self, a, b, depth=0):
    try:
        return [(t["base_name"], t["taupower"]) if isinstance(t, dict) else t for t in orig(self, a, b)]
    except UnknownProductError:
        if depth > 12:
            raise
    for x, y in ((a, b), (b, a)):
        for g, xp in decompositions(self).get(x, []):
            try:
                inner = assoc_product(self, xp, y, depth + 1)          # x' * y
                acc = collections.Counter()
                for (Z, k) in inner:                                   # g * (tau^k Z)
                    if not alive(self, Z, k):
                        continue
                    for (W, j) in assoc_product(self, g, Z, depth + 1):
                        acc[(W, j + k)] ^= 1
                stats["filled"] += depth == 0
                return [t for t, v in acc.items() if v and alive(self, *t)]
            except UnknownProductError:
                continue
    stats["still missing"] += depth == 0
    raise UnknownProductError(f"{a} * {b}")
cache = {}
def cached(self, a, b):
    key = (a, b)
    if key not in cache:
        try:
            cache[key] = assoc_product(self, a, b)
        except UnknownProductError as e:
            cache[key] = e
    if isinstance(cache[key], Exception):
        raise cache[key]
    return [{"base_name": n, "taupower": k} for n, k in cache[key]]
Ext._base_product = cached
N = sys.argv[1]
sys.argv = ["run_with_knowns.py", N, f"/tmp/claude-1000/s/483352421073/scratchpad/forced_assoc{N}.log", "tau^7 {4-12}|10|tau^1 {5-21}"]
try:
    runpy.run_path("/tmp/claude-1000/s/483352421073/scratchpad/run_with_knowns.py", run_name="__main__")
finally:
    print("associativity:", dict(stats))
