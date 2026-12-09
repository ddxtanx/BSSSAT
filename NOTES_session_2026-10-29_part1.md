# Session notes — 2026-10-29 (differential-logic review)

## Finding: targets are compared as exact E1 vectors, not modulo earlier hits
On page r a target is only defined modulo B_r (everything hit before page r in
that degree). `sat_solver.py` treats every nonzero E1 vector as a distinct
class on every page. Effects:
- Duplicate models: "d2(y)=b" and "d2(y)=a+b" are the same thing once a is hit.
- Wrongly accepted: d1(x)=a, d2(y)=b, d3(w)=a+b passes, because the
  "hit once" rule (rule 5 below) only blocks the exact vectors a and b.
- Wrongly rejected (the bigger practical effect): the "every class is
  involved" rule needs each vector literally hit or supporting. After
  d1(x)=a, d2(y)=b the vector a+b is neither, so a real spectral sequence
  becomes UNSAT. This is probably the "matching doesn't work out" symptom.
- The source-side version (b and a+b supporting differentials with the same
  target) is fine: linearity + square-zero already handle it.

## Current rules (as of commit df9f595)
1 known diffs as assumptions; 2 exactly one value per (source, r);
3 linearity on same-degree pairs; 4 square-zero (target has d=0 at every r);
5 hit once (exact vector, later r only); 6 nonzero ⇒ Undefined later;
7 defined when previous d was 0; 8 every vector hit or supports (at least one).
Leibniz commented out.

## Rejected idea: canonical coset representatives
Banning non-canonical targets breaks linearity (y+y' may be banned), rule 8
(non-canonical vectors never count as hit) and known differentials written
with another representative.

## Proposed fix: coset reading (not implemented yet)
"d_r(x)=y" means d_r(x) ≡ y mod B_r; all coset members are true at once.
- New variables "v ∈ B_r" per target degree, defined page by page:
  B_next(v) ⇔ B_r(v) ∨ OR_x d_r(x)=v. Determined, so no spurious models.
  Closure under addition is automatic given linearity.
- Replace rule 2: at least one of {Undefined, values}; Undefined excludes
  values; d_r(x)=y ⇒ (d_r(x)=y' ⇔ B_r(y+y')). Same as exactly-one where B_r=0.
- Delete rule 5: it contradicts the new rule 2 (a zero differential into a
  degree containing a hit vector a is also "= a") and is subsumed.
- Rule 8: "supports" must be "not the zero literal" (a nonzero-vector literal
  may be ≡ 0 now). "Is hit" half works unchanged.
- Rules 1, 3, 4, 6, 7 unchanged. Argument that this is exact: linearity gives
  Z_r subspace, 6+7 give Z_{r+1}=ker d_r, square-zero + linearity give
  well-definedness mod boundaries, rule 8 per vector is Z_inf ⊆ B_inf.
- Caveats: chart-edge classes are forced to die by rule 8 (pre-existing);
  rule 2 costs ~|src|·|tgt|² clauses per page; print one representative only
  at display time; Leibniz (when re-enabled) only on defined factors.

## Tests (branch diff-solver-tests)
`tests/test_differential_logic.py`, 11 tests on toy charts on the line
s+f-w=0. Expected counts cross-checked with an independent brute-force
enumerator (scratchpad brute.py, not committed): all 10 charts agree.
Current code: 5 pass, 6 fail (0 vs 3, 6 vs 0, 0 vs 9, 6 vs 15, 0 vs 1 ×2).
Gotcha: pysat keeps a global atom pool; call `Formula.cleanup()` before each
SATSolver or LiteralManager's id check raises.
Gotcha: main_toy.py calls SATSolver(ext, 2, 2) but __init__ takes 2 args.

## 2026-11-03: tests committed
Branch `tests`, commit a95c3d1 (parent df9f595). Built with a temporary
GIT_INDEX_FILE + commit-tree so HEAD (`Prerna_code_`, with the user's
uncommitted sat_solver.py edits) wasn't touched. Temporary branch
`diff-solver-tests` deleted.
Gotchas: `rm` in this shell is aliased to an interactive confirm prompt
(hangs non-interactive commands), so avoid rm. The sandbox can't write
.git/config, so branch config updates warn, but refs still update.

## 2026-11-03: performance review (no code changed)
Degree dimensions in Adams-motivic-E2-machine.csv stay tiny: max_N=16 -> all
dims <= 2; max_N=48 -> 12856 degrees, dims <= 4 (5 degrees of dim 4), 16562
vectors. So 2^dim blowup (one-hot targets, pairwise linearity) is NOT the
bottleneck in this range.
Real scaling problems, worst first:
1. One combined solve over all N + enumerate every model. No constraint
   crosses N = s+f-w lines (no Leibniz yet), so the model count is the
   PRODUCT of per-N counts. Fix: solve each N separately, and compute which
   literals are forced (backbone via incremental solver + assumptions)
   instead of enumerating.
2. Clauses built as pysat Formula objects (Implies/And/Neg, .simplified(),
   Tseitin aux vars), all kept in a global table; live print() calls inside
   the literal and linearity loops. Fix: emit int clauses directly.
3. Rules quadratic in the number of pages: hit-once (5), nonzero=>later
   Undefined (6), square-zero (4, consequent repeated per incoming diff).
   Fix: aux vars ("v is hit", "x is dead by page r" chain). The coset fix's
   B variables already provide "is hit"; rule 5 is deleted by that fix.

## 2026-11-03: user's in-progress work on branch v3 (uncommitted)
User renamed LiteralManager.differentials -> variables, added HitBefore class
(hitbefore.py) + add_hitbefore_literal/get_hitbefore_id, replaced exactly-one
with at-least-one + "Undefined excludes other values", filtered models to
Differential objects. Two bugs found (not yet fixed, awaiting approval):
- sat_solver.py:498 and main.py:52 still use .differentials -> AttributeError.
- [-undef_id, -diff_id] appended to cardinality_constraints, which is fed to
  s.append_formula (expects a list of clauses) -> TypeError. Wrap as [[...]].
Agreed design for hit-before: per vector v, pages = sorted
r_with_nonzero_source(deg v); HitBefore(v, r1) is constant false (no var);
HitBefore(v, next) <=> HitBefore(v, r) or OR_z d_r(z)=v; after the last page
use r_k+1, which means "hit ever". No max_differential needed (it only fed
unused d_r(0)=0 variables).
User wants small diffs shown for approval before applying, no extra comments.
- Applied (approved): .differentials -> .variables fixes; [[...]] wrapping;
  create_hitbefore_clauses() (chain definition) called from run_sat_solver.
  Model counts unchanged by the helpers (20,8,2,10,2,48,8,8,100,24,288 vs
  expected 3,2,0,3,1,0,1,1,15,3,9): inflated because at-least-one is in but the
  coset rule isn't yet. Next: coset rule, delete hit-once, fix rule 8,
  square zero via hit-ever.
- Applied (approved, 2026-11-03): coset rule (pairs of values for the same
  d_r(source): both true => HitBefore(y+y', r); y true and HitBefore => y' true;
  missing HitBefore var = first page = false), deleted hit-once rule, rule 8 now
  [hit-ever] + [not d_r(x)=0 for each r]. All 11 tests pass. main.py at
  max_N=4 runs: 117 vars, 16 models (count is a product over N lines).
  Remaining (performance only): square zero via hit-ever, rule 6 as a chain,
  drop max_differential + d_r(0)=0 variables, per-N solving + forced-literal
  checks instead of enumeration.
- main.py (max_N=4) 16 models = 1·1·4·4: lines N=1, N=2 unique; N=3 and N=4
  each have 4 solutions. Varying: N=3 tau^3 {0-0} (no known diff; Leibniz
  d1(tau^3) = tau^2·d1(tau) would fix it), tau {1-2}, tau^2 {1-0}, tau^2 {1-1};
  N=4 the tau^3/tau^2/tau multiples in filtration 1-2. Script:
  scratchpad main_ambig.py (lists per-differential value sets per model).
- Applied (approved): build_solver() split out of run_sat_solver (which still
  enumerates; dropped redundant s.solve before enum_models);
  find_forced_differentials() = backbone over Differential literals, raises
  ValueError when UNSAT. Checked vs intersection of enumerated models on 7 test
  charts + main.py setup (16 models, 19 forced): all match. Next: test for it,
  then main.py printing forced differentials.
- B2 test applied (13 tests pass). Proposed D1 (not applied yet): find_backbone()
  over signed differential literals + find_forced_differentials(backbone) +
  find_unknown_differentials(backbone); unknown = some value literal of (x, r)
  neither forced true nor forced false (forced-true alone misses coset cases).
- pysat ships pysat.examples.bbscan.BBScan (added Sep 2025; installed 1.9.dev5):
  'iter' algorithm == our loop; also chunking and core-based algorithms (Janota
  et al. 2015) that may be faster. Needs a formula object (not a built Solver),
  knowns as unit clauses (its solve() takes no outside assumptions), a solver
  that accepts our native cardinality constraints, and focus_on=differential
  literals. Worth trying if the backbone step gets slow.
- Applied D1 + main.py (approved). find_unknown_differentials matches the
  enumeration ground truth on main.py setup (16 unknown). main.py now prints
  forced differentials and unknown counts per page (first 5 sources each).
  Gotcha: d_r(0)=0 entries have tridegree None, so filter them before sorting.
  Display quirk: a differential can be both "forced" (d_3(tau^2 {1-0}) ->
  tau^1 {2-1}, i.e. ≡ that class in all models) and "unknown" (whether that
  class was already hit, making it zero, varies).
- max_differential: only feeds d_r(0)=0 variables (asserted true). Unused by
  current rules: with max_differential=0 all 13 tests pass and main.py output is
  identical. Their purpose was the disabled Leibniz rule: create_leibniz_differentials
  builds Differential(x*y, d(x)y + x d(y), r), whose source is ZeroClass when
  x*y = 0, so it needs a "d_r(0) = 0" variable. Plan when re-enabling Leibniz:
  handle x*y = 0 directly (target 0 -> no clause; target nonzero -> forbid the
  pair of premises), no variables or page bound needed.
- Applied (approved): removed max_differential; SATSolver(ext) now collects
  self.pages (all r on the chart) in create_literals and makes/asserts
  d_r(0)=0 only for those (kept for Leibniz zero products). main.py,
  main_toy.py, tests updated. 13 tests pass; main.py output unchanged.

## 2026-11-03: review of Ext.multiply_classes (Prerna, 5feb96b; not called yet)
- Product names missing from the E1 basis are silently dropped, and an absent
  product degree gives ZeroClass. Missing has several causes: tau-torsion
  (dropping correct), product N = N(x)+N(y) > max_N (NOT zero, just outside the
  chart; with only_one_N=True almost every product is), rho-periodic classes
  that the parser skips (s+f-2w=0; dropping changes the class).
- base_product returns base names, but C-motivic products can carry a tau
  factor (h0 h2^2 = tau h1^3), so it needs to return (tau power, base name).

## 2026-11-03: timing (no Leibniz), scratchpad profile_n.py / profile_build.py
N<=8: 819 vars, 3.4k clauses, ~0.1s total. N<=16: 8.6k vars, 49k clauses,
build 0.8s, backbone 0.7s. N<=20: 17.8k vars (35k solver vars: half are Tseitin
helpers from pysat Formula), 109k clauses, build 3.3s, backbone 5.2s.
Backbone: 726 calls found a model (3.7s total, ~5ms each, growing with size),
1332 calls proved forced (~0s: settled by propagation). So the cost is the
uncertainty, not the forced checks: Leibniz should cut it.
Build profile (N=20): almost all time in pysat Formula machinery (simplified,
__new__, hashing via __repr__, 887k repr calls). Adding Leibniz through Formula
objects would blow up build; emit int clauses instead.

## 2026-11-03: PERFORMANCE SUMMARY (where the time goes, what to do)
State measured: branch v3 working tree (coset fix, hit-before helpers, forced /
unknown differentials via find_backbone), no Leibniz, main.py known
differentials (tau powers), all N lines up to max_N in one problem.

### Measurements
| N <= | our vars | solver vars | clauses | build | backbone |
| 8    | 819      | 1.3k        | 3.4k    | 0.1s  | 0.0s     |
| 16   | 8.6k     | 16.5k       | 49k     | 0.8s  | 0.7s     |
| 20   | 17.8k    | 35.2k       | 109k    | 3.3s  | 5.2s     |
Total grows ~x5-7 per +4 in N. "Solver vars" ~2x ours: the extra half are
Tseitin helpers pysat adds when converting Formula objects to clauses.
How measured: time build_solver(), then the find_backbone loop by hand,
counting calls that returned a model vs. calls that proved a literal forced.

### Solving: cost = uncertainty
N=20 backbone: 726 calls found a model (3.7s, ~5ms each, per-call cost grows
with formula size); 1332 calls proved a literal forced (~0s total, settled by
propagation). More constraints (Leibniz) turn unknowns into forced literals,
replacing expensive calls with nearly free ones. So adding constraints should
help solving, as long as they are built cheaply.

### Building: cost = pysat Formula objects, not the rules
cProfile of build_solver at N=20 (shares; profiler inflates absolute times):
  43%  And(*all_clauses).simplified()  (one call over all Formula objects)
  23%  append_formula                  (clausify: Tseitin conversion)
   9%  building linearity + square-zero Implies/And objects
  ~7%  building rule 6/7 Implies(Neg(..), And(..)) objects
   5%  create_literals
   3%  create_hitbefore_clauses        (already int clauses)
  <1%  CardEnc atleast/atmost          (NOT a problem)
Formula objects are interned by a key built from their string repr
(~900k __repr__ calls at N=20), which is why this is slow.

### Recommendations, in order
1. Emit plain int clauses ([-a, -b, c]) for linearity, square zero, rules 6
   and 7; drop And/Implies/Neg and the final .simplified(). Removes ~2/3 of
   build time and the ~17k Tseitin helper vars (cheaper solver calls too).
   Build Leibniz as int clauses from the start.
2. Add Leibniz (should cut the expensive "found a model" calls).
3. Asymptotic cleanups: square zero once per vector via hit-ever; rule 6 as a
   chain (one clause per page).
4. If backbone is still slow: pysat.examples.bbscan.BBScan chunking/core-based
   algorithms (see earlier note on what using it requires).

## 2026-11-03: Leibniz size estimate (scratchpad leibniz_count.py)
Counted clauses = sum over multiplier vector m, class vector x (m*x on chart),
page r (any of m, x, mx has variables) of (#values d_r(m)) * (#values d_r(x)).
Multipliers 1, h0..h3 ({0-0},{1-0..3}) with all tau multiples:
  N<=20 ~0.23M, N<=30 ~1.7M, N<=40 ~7.8M, N<=50 ~29M (grows ~N^5).
  "All vectors vs basis pairs" adds only 5-10% (dims mostly 1).
Per multiplier at N<=50 (all tau multiples): tau-powers of 1: 8.7M,
  h0 7.8M, h1 4.9M, h2 4.2M, h3 3.3M. => ~5M per extra generator.
Saving via associativity tau^a g x = tau^a (g x): use only tau^a (unit) and
  bare g as multipliers. Bare h0: 0.5M at N<=50. Bare h1, h2, h3 are Chow
  degree 0 (rho-periodic), so not on the chart and permanent cycles: Leibniz
  becomes d(h_i x) = h_i d(x), cheap. Sound; may lose deductions when g*x
  dies earlier but tau^a*g*x survives (tau-torsion).
- User: d_{2^r}(tau^{2^r}) = tau^{2^{r-1}} h_r. Via Leibniz this gives every tau
  power: a = 2^k m (m odd) => d_r(tau^a)=0 for r<2^k, d_{2^k}(tau^a) =
  tau^{a-2^{k-1}} h_k (k=0: tau^{a-1} h0). Adding all of these as knowns
  (scratchpad tau_knowns.py), no Leibniz: unknown differentials N<=4 16->8,
  N<=12 696->639 (of 747), N<=20 4162->4052 (of 4302). Small on its own; the
  value is with Leibniz: tau^a multipliers have fixed d_r, so only one value on
  the multiplier side (fewer, stronger clauses), and d1(tau^a x) =
  (a odd) tau^{a-1} h0 x + tau^a d1(x) makes the d1 stage nearly explicit.

## 2026-11-03: PROTOTYPE tau-Leibniz (scratchpad leibniz_tau_proto.py; NOT real code)
CSV products: h{k}target = single name with tau power in h{k}info, or a sum
written inline "t^2{8-19}+{8-20}" (info empty); 15325 single entries all match
degree check; empty target = 0 (CSV covers stems <= 130). No h4 products.
Prototype: subclass SATSolver, after build add int clauses for multiplier
tau^a (a = 2^k m): pages r < 2^k: d_r(tau^a x) = tau^a d_r(x); page 2^k:
+ tau^{a-2^{k-1}} (h_k x). x over all vectors; x with no vars at page r uses
"alive" = zero literal at its last earlier page; z = tau^a x with no vars or
z = 0 forces RHS = 0; unknown products (off chart, past stem 130, h4) skipped.
Also all tau-power differentials as knowns.
Results (unknown differentials / total):
  N<=4: 8 -> 0 / 28 (33 clauses); N<=8: 140 -> 0 / 202; N<=12: 639 -> 0 / 747
  N<=16: 1920 -> 89 / 2091 (4.6k clauses); N<=20: 4052 -> 198 / 4302 (10.9k
  clauses), and faster: 9.0s -> 3.7s.
Soundness check: every literal forced without Leibniz is still forced with it
(lost 0 at N=12,16,20). Remaining unknowns at N<=20 are all on lines N>=14
(e.g. tau^k {3-6}, {3-7}, {3-8}, {4-9..11}); some at N>=16 likely from the
missing h4 products (d16 of tau^16 x).

## 2026-11-05: dead-code cleanup check (user deleting unused functions)
Checked the user's uncommitted deletions (E1_csv_parser.py, ext.py):
- E1_csv_parser.py: only blank lines + commented-out code removed. Safe.
- ext.py: removed min/max_{stem,filtration,weight} attributes,
  get_classes_in_fixed_N, get_rho_periodic_elements, is_rho_periodic.
  No remaining references anywhere (py/md/toml; .orig files ignored).
  All modules import; 13 tests pass (`.venv/bin/python -m unittest discover tests`;
  pytest and uv are not usable here).
Remaining never-called functions (AST scan, script in session scratchpad; no
vulture/pyflakes installed). Only the user deletes, I just list them:
- src/product_of_tau_multiple.py: product_of_tau_multiple (+ its helpers, only
  used by it; the file is not imported by anything)
- Differential.is_cycle; Ext.num_nonzero; Ext.multiply_classes (reviewed
  2026-11-03, intended for later Leibniz work); ExtClass.get_coweight and
  get_tau_torsion; latex_utils.convert_to_latex (whole module unused);
  SATSolver.create_leibniz_differentials (only mentioned in commented-out code).

## 2026-12-03: Leibniz status and remaining work
State of branches: pk_code2 (Pengkun, 12-02, includes Prerna_code_) has the
Leibniz clauses (SATSolver.create_Leibniz_clauses_for_source, _leibniz_atom,
_product) and Prerna's Ext.multiply_classes. shuhang_code has the only parser
for yoneda_data/products_all.txt, in a format pk_code2 doesn't use. v3 = pre-
Shuhang state. Prerna's planned pair-specific Leibniz function (tau^a,
tau^b x) is not on any branch or stash.
Reviewed and OK: Leibniz clause logic (each pair once; _leibniz_atom falls back
to the last page with a literal; ab = 0 -> HitBefore(target)); multiply_classes
looks up (x,y) and (y,x); table is commutative once tau-torsion terms dropped.

Work to do:
1. Product parser (pk_code2 Ext.parse_products is a `pass` stub, so main.py
   crashes at the first product). Use Shuhang's parser, but drop a WHOLE row if
   any term is unreadable, names an unknown class, or has the wrong degree
   (he drops just the term, which turns a truncated sum into a wrong product;
   23 rows are cut by interleaved "[PROF]" lines). Until the user's fixed file
   arrives (on the HPC cluster, user's own todo), also drop rows whose product
   has t(x)+t(y) > 100: those rows are garbage.
2. multiply_classes (general version is on a team member's todo): it stores
   each table product (tau power 0) as an ExtClass at the base degree, but
   Chow-degree-0 classes ({0-0}, h1, h2, h3, ...) are not on the chart, so
   every product of two such base classes (tau^a*tau^b, tau h1*tau^4, ...)
   becomes unknown. Fix: keep table values as sets of (taupower, base_name);
   add left+right taupower; look up in the PRODUCT degree's basis (absent =>
   tau-torsion, zero). Also make an off-chart product degree raise
   UnknownProductError: today sfw_dict.get(deg, []) returns ZeroClass, safe
   only because the Leibniz caller filters N first.
3. Unit rule {0-0}*y = y (user thinks unneeded, but tau^a is stored as
   tau^a {0-0}, so tau^a * x needs it; missing => unknown, not zero).
4. Tests: Leibniz code reads E1_page.E1.max_N, so all 13 toy tests (E1=None)
   crash. Guard it.
5. Speed: build Leibniz as int clauses instead of pysat Formulas; consider
   basis pairs only and a dedicated tau^a-multiplier pass (Nov prototype:
   N<=20 in 3.7s vs 47s all-pairs).
6. Data question for the user: h0*{8-122} is tau^2{9-136} in the CSV, 0 in
   products_all.txt (only h0..h3 disagreement in valid rows; not file
   corruption). Both agree h0*{8-124} = tau{9-136}, and degree (77,8,41) has
   basis {8-122}, tau{8-124}. So likely the table's {8-122} = CSV's {8-122} +
   tau{8-124}: a basis-choice mismatch, not wrong math. h1..h3 can't tell the
   two apart; other same-degree mismatches could hide where h0..h3 agree.
   Chart CSV (ext_data/Adams-motivic-E2.csv, Isaksen names) sides with the
   table: x77,8 (77,8,41) has h0*x77,8 = 0; h0 m1 (77,8,42) has h0 * = tau
   h1 d1 g2. So machine-CSV {8-122} looks like x77,8 + tau h0 m1, while the
   product program's {8-122} = x77,8. The machine CSV's generator is the odd one.
   User: products_all.txt is a fresh run of the program they believe made both
   CSVs, basis assumed deterministic. {8-122} is indecomposable in the table
   (appears in no product answer with t <= 100), so associativity can't decide.
   Open: which run/settings produced the machine CSV's h0 column.
Minor: shuhang_code main.py loop (re-add forced diffs, rerun) can never find
anything new; Ext.max_differential_r is unused.

Evidence for 2+3 (scratchpad leibniz_try.py, mode terms_unit = fixes applied;
knowns d_{2^k}(tau^{2^k})), undetermined differentials without -> with Leibniz:
N<=8 167 -> 0, N<=12 696 -> 0, N<=16 1995 -> 71, N<=20 4162 -> 153 (7s -> 47s).
pk_code2 multiplication as-is: N<=8 -> 56, N<=12 -> 223. No differential forced
without Leibniz is lost (N = 4..20).

## 2026-12-08: review of Prerna's tau-Leibniz (8e8a121, 6417a31 on Prerna_code_)
New SATSolver.create_tau_leibniz_clauses_for_source(x, r), called in
build_solver next to the general Leibniz. For each d_r(x) = y it adds
 (a) d_r(tau^c x) = tau^c y, c = smallest power of 2 > r (a d_r-cycle);
 (b) if a known d_r(tau^r) exists (only r = 2^k): d_r(tau^r x) =
     d_r(tau^r) x + tau^r y.  Unknown products => clause skipped (sound).
Chaining (a) and (b) over sources tau^b x gives the rule for every surviving
tau^a. main.py change is only commented-out toy test code.
Branch as-is: main.py and all 13 tests crash (parse_products is still a stub,
product_table None -> TypeError in multiply_classes). Gaps 1-4 of 12-03 still open.
Also checked: {0-0}, h1, h2, h3 base degrees ((0,0,0),(1,1,1),(3,1,2),(7,1,4))
are off the chart, so branch multiply_classes can't do tau^a*tau^b or tau*h_i.
Experiment (scratchpad tau_leib_try.py; Ext subclass: {0-0} unit, tau powers
add, h0..h3 from machine-CSV columns, absent-on-chart = 0, off-chart = unknown;
one process per run: LiteralManager has shared state, 2nd SATSolver in the
same process crashes in create_literals). Unknown diffs / time:
  N<=8  none 167 | general 0 (0.5s) | tau 0 (0.1s) | both 0
  N<=12 none 696 | general 0 (3.5s) | tau 0 (0.5s) | both 0
  N<=16 none 1995| general 89 (13s) | tau 89 (1.4s)| both 89 (10s)
  N<=20 none 4162| general 198 (34s)| tau 198 (4.6s)| both 198 (48s)
Forced sets identical for general/tau/both; nothing forced without Leibniz lost.
So the tau function's logic is right and 7x cheaper; with only h0..h3 products
the general function adds nothing on top. (Full products_all.txt untested.)

## 2026-12-08: can Shuhang's parser (shuhang_code c4fc1a1) plug into Prerna_code_?
Not as-is. His parse_products returns pair -> list of basis dicts
(name, base_name, taupower, ...); Prerna's multiply_classes expects pair ->
ExtClass (calls .get_classdegree()/.get_vector(), compares to ZeroClass).
His parser also needs E1.all_csv_classes (his E1_csv_parser change). His own
multiply_classes takes an unfinished base_product callback (FIX ME) and ignores
the parsed result taupowers. Fix that does items 1+2 at once: keep his parser
(drop whole rows, not terms), and have multiply_classes add left+right+result
taupower and look up (base_name, taupower) in the product degree's basis.
products_all.txt: 107k rows; left factors are only 28 generators ({1-0}..{1-6},
{3-4},{3-10},{4-6},{4-8},{4-9},{4-11},{4-17},{4-18},{5-3},{5-5},{5-21},{5-27},
{6-21},{6-24},{6-27},{7-8},{7-14},{7-17},{7-20},{7-24},{7-27}) x all classes.
{0-0} only appears as g*{0-0} = g: no {0-0}*x, no {0-0}*{0-0}. So the unit
rule (item 3) is required for any tau^a * tau^b x product.

## 2026-12-08: product data is bad well below t=100 (products_all.txt)
User says the data is wrong only for t>100. Degree check of each row against
machine-CSV names (all terms must land in deg(left)+deg(right)), by product stem:
 t<50: 0 bad of ~4k; 50s: 22/4.2k; 60s: 694/6.7k; 70s: 4105/8.2k;
 80s: 8363/9.4k; 90s: 10036/10.1k; >=100: all bad.
Not a consistent renaming: even within one per-generator file (products_1_0,
1_1, 4_6) the same target name implies different degrees in different rows.
Example: h0*{7-136} = {8-159} in the chart's h0 column; the file says
t^3{8-152}+t^1{8-156} ({8-152} is stem 89, should be 93). Told user; open.
Shuhang's parser on its own branch logs 804k skipped "degree mismatch" terms.
Also: his main.py loop works because the same Ext recreates literals in the
same order (pysat Atom ids are global); my earlier "2nd SATSolver crashes" is
only when the chart differs. The loop's 2nd pass can never find anything new.

## 2026-12-08: NEW products_all.txt (user's fresh HPC run, yoneda2_100_*.out)
products_all.txt = product lines of the 28 .out files; 44,263 rows, no [PROF].
Check script: scratchpad check_products.py <chart csv> <products file>.
- Degree check: 0 bad rows at any stem; every term name has one degree.
- "t" in "t <= 100" = stem + Adams filtration. Present: all pairs with product
  t <= 100 except 514, all with product filtration >= 50 (right factor
  filtration capped at 48; {1-0}*{48-0} = "?", the only ? row).
- 372 pairs listed both ways: all agree.
- vs chart h0..h3 columns: 13,574 agree, 1 disagrees: h0*{8-122} (file 0,
  chart tau^2{9-136}) = the old basis-choice question (12-03 item 6).
- Tau-torsion: 8,396 terms (7,352 rows; 5,694 rows entirely) are t^k X with
  k >= tautorsion(X), i.e. zero (user: {7-11} nonzero, tau{7-11} = 0). The
  chart's own h-columns have 4,210 such entries too. Not removed from the data,
  but harmless: the chart reader never creates tau^k X past torsion, so
  multiply_classes (both versions) skips them as absent = 0, and Shuhang's
  parser drops them explicitly. Comparisons above drop them on both sides.
- Old vs new file: all 44,259 pairs present in both have IDENTICAL text; new
  = old restricted to t = stem+filtration <= 100, plus 4 pairs the old file
  lacked ({1-0}*{37-34}, {1-4}*{0-0}, {1-5}*{0-0}, {4-11}*{33-1}). So the
  zero tau-torsion terms (same 8,396) were in the old file too, and my earlier
  "bad from stem ~55" used stem, not t: the user was right that only t > 100
  was bad.
- Old per-generator files (products_<g>.txt, committed) vs new
  yoneda2_100_<g>.out: same line format and same order (right factor by
  (filtration, index)); new = old's lines with t <= 100, in order, minus the
  [PROF] profiler lines, plus the 4 extra pairs above. Only code reference:
  shuhang_code main.py reads yoneda_data/products_all.txt (name unchanged).

## 2026-12-08: plan to combine Prerna_code_ + Shuhang into v3 (trial merges only)
v3 now e723062 (user committed new yoneda data). All checks via git merge-tree,
no refs or files touched.
- Merging origin/Prerna_code_ into v3: clean.
- Merging shuhang_code: add/add conflicts in every file (incl. products_all.txt):
  its merge base is fa2b6ab; c4fc1a1 "Restore full v3 snapshot" swapped 59 files
  and would bring back the OLD products_all.txt + products_<g>.txt.
- Cherry-picking a29ed2d: made in the old layout, adds whole files -> conflicts.
- Shuhang's real work = 4507715, already in v3 history (reverted by f2f5153);
  diff 9a3539d..4507715 == diff 9a3539d..shuhang_code exactly. cherry-pick
  4507715 onto v3: clean, doesn't touch yoneda_data. Then merging Prerna_code_:
  one conflict, the product_table type annotation in ext.py (= the format
  mismatch); code still needs multiply_classes adapted to run.
- Work outside v3 + Prerna_code_ + shuhang_code: guozhen_correlation_script
  (Spencer, June, name-correlation scripts), eva_july_20 (Eva, July differential
  rework), AGENTS.md on llm_test/v3_test, tests (a95c3d1, toy tests).
  Shuhang's June commits (03f62e5, 71689e1) were old-layout and he dropped them
  himself (8797bd2 "use Prerna's ext_class.py"). Garrett's work is in v3.
