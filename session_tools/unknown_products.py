# Which products does the solver need but can't get? max_N from argv; adds option B at N=20.
import sys, collections, runpy, re
sys.path.insert(0, "src")
from sat_solver.ext import Ext, UnknownProductError, OffChartProductError
from sat_solver.ext_class import ZeroClass
missing = collections.Counter()   # (left base, right base) bare pairs
by_N = collections.Counter()
orig = Ext._base_product
def wrapped(self, a, b):
    try:
        return orig(self, a, b)
    except UnknownProductError:
        missing[tuple(sorted((a, b)))] += 1
        raise
Ext._base_product = wrapped
sys.argv = ["run_with_knowns.py", sys.argv[1], "/tmp/claude-1000/s/483352421073/scratchpad/forced_up.log", "tau^7 {4-12}|10|tau^1 {5-21}"]
try:
    runpy.run_path("/tmp/claude-1000/s/483352421073/scratchpad/run_with_knowns.py", run_name="__main__")
finally:
    import csv, pickle
    pickle.dump(dict(missing), open("/tmp/claude-1000/s/483352421073/scratchpad/missing_pairs.pkl", "wb"))
    print("distinct missing bare products:", len(missing), " total requests:", sum(missing.values()))
