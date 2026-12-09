# For each undetermined tau^k X at max_N=20, list factorizations from the product table
# and when each chart-class factor dies (supports a nonzero d_r, or is Undef from page r).
import re, sys, collections
LOG = "/tmp/claude-1000/s/483352421073/scratchpad/main20.log"
csv = {}
for line in open("ext_data/Adams-motivic-E2-machine.csv").read().splitlines()[1:]:
    p = line.split(",")
    csv[p[0]] = dict(s=int(p[1]), f=int(p[2]), w=int(p[3]), tt=int(p[4]))
chow0 = lambda n: csv[n]["s"] + csv[n]["f"] - 2 * csv[n]["w"] == 0
# fates of chart classes (single basis elements only) from the forced list
death = {}   # name -> (page, how)
hit = {}
for line in open(LOG):
    m = re.match(r"d_(\d+):\s+(.+?)\s+->\s+(.+?)\s*$", line)
    if not m: continue
    r, src, tgt = int(m.group(1)), m.group(2), m.group(3)
    if "+" in src: continue
    if tgt == "Undef":
        if src not in death or death[src][0] > r - 1: death[src] = (r - 1, "dead by")
    elif tgt != "0":
        if src not in death or death[src][0] >= r: death[src] = (r, f"supports d_{r} ->{tgt}")
        if "+" not in tgt: hit.setdefault(tgt, r)
prods = collections.defaultdict(list)  # X -> [(A, B, t)]
for line in open("yoneda_data/products_all.txt"):
    p = line.rstrip("\n").split("\t")
    if len(p) < 5 or p[4] in ("0", "?"): continue
    for term in p[4].split("+"):
        m = re.fullmatch(r"t\^(\d+)(\{\d+-\d+\})", term.strip())
        if m: prods[m.group(2)].append((p[0], p[2], int(m.group(1))))
def fate(name):
    d = death.get(name); h = hit.get(name)
    s = d[1] + (f" (page {d[0]})" if d[1] == "dead by" else "") if d else "alive to end"
    return s + (f"; hit on page {h}" if h else "")
targets = [("{4-12}", 7, "9/10"), ("{4-10}", 9, "13/14"), ("{4-9}", 8, "13/14"), ("{4-4}", 13, "22/23"), ("{4-3}", 13, "24/25")]
for X, k, pages in targets:
    print(f"\n== tau^{k} {X}  (unknown d_{pages}); {X} Chow {csv[X]['s']+csv[X]['f']-2*csv[X]['w']}")
    seen = set()
    for A, B, t in prods[X]:
        if (B, A) in seen: continue
        seen.add((A, B))
        rest = k - t
        if rest < 0: continue
        for a_side, b_side in ((A, B), (B, A)):
            # tau powers distributed between the factors; bare Chow-0 factor gets none
            for i in range(rest + 1):
                j = rest - i
                fa = f"tau^{i} {a_side}"; fb = f"tau^{j} {b_side}"
                if chow0(a_side) and i == 0:
                    print(f"  {a_side} (Chow 0, permanent) * {fb}: {fb}: {fate(fb)}")
                elif not chow0(a_side) and not chow0(b_side) and a_side <= b_side:
                    print(f"  {fa} * {fb}: {fa}: {fate(fa)} | {fb}: {fate(fb)}")
