import sys
sys.path.insert(0, "src")
from sat_solver import E1CsvParser, Ext, ExtClass
from sat_solver.ext_class import ZeroClass
from sat_solver.ext import UnknownProductError
E1 = E1CsvParser("ext_data/Adams-motivic-E2-machine.csv", 12, only_one_N=False)
ext = Ext(E1, "yoneda_data/products_all.txt")

def cls(base, k):
    for deg, basis in E1.sfw_dict.items():
        for i, e in enumerate(basis):
            if e["base_name"] == base and e["taupower"] == k:
                return ExtClass(deg, [j == i for j in range(len(basis))])
    raise KeyError((base, k))

def show(c):
    if c == ZeroClass: return "0"
    b = E1.sfw_dict[c.get_classdegree()]
    return " + ".join(f"t^{e['taupower']}{e['base_name']}" for e, v in zip(b, c.get_vector()) if v) + f" @{c.get_classdegree()}"

tests = [(("{1-1}",1),("{1-3}",1)), (("{1-3}",1),("{1-1}",1)), (("{0-0}",1),("{1-1}",1)),
         (("{1-1}",1),("{0-0}",1)), (("{1-1}",1),("{1-1}",1)), (("{1-0}",0),("{1-1}",1)),
         (("{1-0}",0),("{1-0}",0)), (("{0-0}",2),("{0-0}",2)), (("{1-1}",1),("{1-1}",2))]
for (a, b) in tests:
    try:
        x, y = cls(*a), cls(*b)
    except KeyError as e:
        print(a, b, "not on chart:", e); continue
    try:
        print(f"t^{a[1]}{a[0]} * t^{b[1]}{b[0]} =", show(ext.multiply_classes(x, y)))
    except UnknownProductError as e:
        print(f"t^{a[1]}{a[0]} * t^{b[1]}{b[0]} = UNKNOWN:", e)
