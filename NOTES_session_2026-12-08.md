# Session notes — from 2026-12-08

Earlier notes (coset fix, performance, Leibniz reviews, product-data checks,
merge plan up to 2026-12-08): NOTES_session_2026-10-29_part1.md

## 2026-12-09: user's merge attempt on v3 (local only, not pushed)
User cherry-picked 4507715 (-> 41c4210), then `git pull origin Prerna_code_`;
pull.rebase=true, so it started REBASING v3's 4 commits (4507715, f2f5153,
e723062, 41c4210) onto 6417a31. It stopped at the ext.py conflict; user then
ran `git checkout v3` (and to Prerna_code_ and back) mid-rebase, reattaching
HEAD to v3, so the remaining picks were built on v3 itself; final ref update
failed ("cannot lock ref ... expected 41c4210"). Result, v3 = 42116df:
 5662275 = merge of 41c4210 + 6417a31 (but titled with Shuhang's message),
 9503805 revert + 42116df re-add (cancel exactly). Tree = intended result
 (cherry-pick + merge, conflict kept Shuhang's product_table annotation);
 new yoneda data present. .git/rebase-merge still exists.
Suggested cleanup: git rebase --quit; git reset --hard 5662275;
git commit --amend -m "Merge origin/Prerna_code_ into v3".
- 2026-12-09 later: user ran rebase --quit + reset to 5662275 themselves; at
  their request I then reset v3 to 41c4210 (data + cherry-pick of 4507715, no
  Prerna merge). Sandbox couldn't delete .vscode/settings.json (came from
  Prerna_code_), now untracked; user must remove it before re-merging. rerere
  has the ext.py conflict resolution recorded.
- 2026-12-09: v3 = c233e6a (Prerna merge redone). multiply_classes (ext.py
  ~229-266) looks up the table entry, then places the *bare* product at its own
  degree in sfw_dict (line ~256); if that degree is Chow 0 (h1, h1h3={2-5}, ...)
  it raises UnknownProductError even though the pair is in the table. Agreed
  fix with user: add tau powers first, look up (base_name, taupower) at the
  final product degree; "unknown" only when the pair is missing from the table;
  off-chart (N > max_N) final product should raise, not return ZeroClass.
  On v3 it currently crashes earlier (line 253: table values are lists now).
- 2026-12-09: user wants Leibniz with Chow-0 multipliers: d_r(a x) = a d_r(x)
  for a Chow 0 (permanent cycle, no SAT literal). Chow-0 left generators in
  product table (8): {1-1}h1 {1-2}h2 {1-3}h3 {1-4}h4 {1-5}h5 {1-6}h6,
  {3-10}(19,3,11), {4-17}(32,4,18). Plan: split multiply_classes into a
  name-level multiply (lists of (base_name,taupower)) + ExtClass wrapper; new
  clause builder: d_r(x)=z => d_r(a x)=a z; if a x = 0 then a z must be
  HitBefore r (as in create_Leibniz_clauses_for_source). Open math check:
  are Chow-0 classes ever hit? (believed no: rho-periodic part).
- 2026-12-09: user replaced the ExtClass detour in multiply_classes (old ext.py
  249-291) with a direct loop over the table's list of terms. Checked with
  scratch mult_check.py (run with .venv/bin/python, max_N=12): t h1*t h3 =
  t^2{2-5}, both orders, t*t h1, h0*h0, h0*t h1=0, t h1*t^2 h1 all correct.
  Remaining: tau^a*tau^b fails ({0-0}*{0-0} not in table -> unit rule needed);
  off-chart product still silently 0 (sfw_dict.get(product_degree, [])).
- 2026-12-09: user added unit rule ({0-0} on either side -> one-term list
  [{base_name: other, taupower: 0}]); mult_check all 9 pass incl t^2*t^2=t^4.
  main.py (max_N=4) now runs end to end: 0 unknown differentials, d_2(t^2)=t h1,
  d_4(t^4)=t^2 h2 present. multiply_classes fix uncommitted.
- 2026-12-09: "product table read but never used" was about shuhang_code alone
  (old multiply_classes took a callback nobody passed). On v3 (after Prerna
  merge + user's fix) the solver does use it: main.py N=4 makes 164
  multiply_classes calls (100 nonzero, 62 zero, 2 unknown = {2-0}*{2-0},
  neither factor a table generator; would need associativity). Scratch:
  count_calls.py.
- 2026-12-09: tau-Leibniz twisted rule is active on v3: main.py N=4 builds
  tau-Leibniz clauses on pages 1 and 2 using known d_1(t)=h0, d_2(t^2)=t h1
  (scratch tau_check.py); d_2(t^3 h1) = t^2 h1^2 comes out forced, matching
  d_2(t^2 . t h1) = t h1 . t h1 + t^2 d_2(t h1). Page 4 makes none at N=4
  (needs source N=0). General all-pairs Leibniz covers the same relation too.
- 2026-12-09: duplication: create_Leibniz_clauses_for_source loops over ALL
  chart classes (get_classes()), incl. pure tau powers tau^k{0-0} at (0,0,-k);
  multiply_classes handles those (unit rule, and earlier via g*{0-0} rows), so
  pairs (tau^k, y) duplicate the tau-Leibniz function. Proposed: skip pure tau
  powers (degree (0,0,w)) as source/other in the general function. Supported by
  the 10-29 experiment (general adds nothing over tau, N<=20).
- 2026-12-09: Leibniz modes with FULL products_all.txt (scratch leib_modes.py N mode out;
  one SAT pass, no rerun loop; outputs scratch modes/). Unknown diffs / time:
  N=8  none 167 | tau 0 (0.1s) | gen 0 (0.3s) | tau+gen_notau 0 | both 0
  N=12 tau 0 (0.6s) | gen 0 (2.7s) | tau+gen_notau 0 (2.3s) | both 0 (2.6s)
  N=16 tau 89 (1.9s) | gen 71 (13.8s) | tau+gen_notau 71 (10.7s) | both 71 (16.6s)
  Forced sets: gen == tau+gen_notau == both; tau alone misses 15 (e.g. d5
  tau^4{4-8} -> tau{5-14}). So with the full table non-tau products DO add
  info (unlike Oct test with h0..h3 only); dropping tau pairs from the general
  function loses nothing. gen_notau alone at N=8: 63 unknown (needs tau fn).
  Bare h1..h6 etc. still never used as factors (off chart) -> Chow-0 rule.
- 2026-12-09: EXPERIMENT Chow-0 Leibniz rule d_r(a x) = a d_r(x) for
  a in {1-1..1-6},{3-10},{4-17} (scratch leib_modes.py, 4th arg "h"; bare-name
  multiply + same zero/HitBefore handling as tau fn; ASSUMES these a are never
  hit). Unknown diffs / time at N=16:
    tau 89 (1.9s) -> tau+h 15 (2.6s)
    tau+gen_notau 71 (10.7s) -> tau+gen_notau+h 0 (11.3s)
  N=8,12: unchanged (already 0). No UNSAT; h-versions are strict supersets
  (+65 forced each). Never hit an unknown table product.
- 2026-12-09: IMPLEMENTED on v3 (uncommitted, on top of user's multiply_classes
  fix + user's main.py edits max_N=9 / no rerun loop):
  ext.py: OffChartProductError(UnknownProductError) when product N > max_N;
  multiply_classes now delegates to _multiply_terms(left_terms, right_terms,
  degree) with terms = (base_name, taupower); _base_product(a, b) = table
  lookup (unit rule, both orders); multiply_by_base_class(name, x) for bare
  off-chart classes; chow_zero_generators property (8 names, from table left
  factors with s+f-2w=0); _class_metadata(name) from all_csv_classes.
  sat_solver.py: nested add_implication -> _add_leibniz_implication method
  (shared); create_chow0_leibniz_clauses_for_source; _base_class_product
  cache; general Leibniz skips pure tau powers (_is_tau_power); build_solver
  calls the chow0 builder. User confirmed Chow-0 classes are never source or
  target of a differential.
  Verified: forced sets identical to prototype at N=8,12,16 (N=16: 0 unknown,
  11.1s); mult_check 9/9; main.py runs. Pre-edit copies: scratch
  ext_before_edit.py, sat_before_edit.py.
- 2026-12-09: user committed own multiply_classes fix as 383f62e; git diff now
  = my changes only (+ user's main.py). Reviewing with user file by file
  (ext.py shown; sat_solver.py next). Offered to revert purely cosmetic edits
  in the moved loop (one-line product_indices, dropped result_key, blank lines,
  comment "for example because" -> "because"). _class_metadata is new (mine);
  duplicates parse_products' local classes_by_name.
- 2026-12-09: committed as 67c529d on v3 (cosmetic edits kept; user didn't ask
  to revert). User's own commits: 383f62e (multiply_classes fix), a9e1411
  (main.py: remove SAT rerun loop). Nothing pushed.
- 2026-12-09: main.py at max_N=20 (user set it): 12 unknown diffs (log scratch
  main20.log). First: tau^7{4-12}, {4-12} = h2*{3-10} = h2 c1 at (22,4,13),
  Chow 0. Unknown: d_9 -> tau{5-20} or d_10 -> tau{5-21}/{5-22}/sum (dead by
  d_12). Why the h2 rule can't help: d_4(tau^7 c1) = tau^5 h2 c1 (from
  d_4(tau^4)=tau^2 h2), so tau^7 c1 is gone after E_4, and tau^7 h2 c1
  survives only because h2 * tau^5 h2 c1 = 0. On E_9 it is not h2 times a
  surviving class (nor c1 * tau^7 h2: d_1(tau^7 h2) = tau^6 h0 h2 != 0), so
  no Leibniz relation through products reaches it. Needs other input
  (Massey-product-style / external knowledge). Other unknowns: tau^9{4-10},
  tau^8{4-9} (d13/d14), tau^13{4-4} (d22/23), tau^13{4-3} (d24/25).
- 2026-12-09: factorization check (scratch factor_fates.py): every table
  factorization of the N=20 unknowns has a chart factor that supports an
  earlier differential (e.g. tau^9{4-10} = h1 tau^9{3-8} (d7), h2 tau^8{3-7}
  (d4), h4 tau^9 h1^3 (d7), h0 tau^8{3-9} (d6), ...; tau^8{4-9} has no
  factorization). Note "hit" factors are still fine for Leibniz (only rho^r y
  dies), only "supports" kills a factor. KEY: all 5 unknown sources have
  N = 20 = max_N; h0/h1/h2-multiples land at N>20, off chart. Running
  max_N=22,24 (scratch unknown_by_N.py -> unknown_22_24.log) to test.
- 2026-12-09: max_N=22/24 runs: N=20 unknowns persist (edge-of-chart idea
  wrong); new unknowns only at even top N (22, 24).
- 2026-12-09: REPORTING ARTIFACT: find_unknown_differentials flags (x, r) if
  ANY value literal is open, incl. coset literals "d_r(x)=y" whose truth just
  tracks HitBefore(y, r). At N=20: tau^9{4-10}, tau^8{4-9}, sum, tau^13{4-4}
  have d=0 TRUE in backbone (determined zero). Real open question = one binary
  choice: (A) d9(t^7 h2c1)=t{5-20} & d25(t^13 h0^3h3)=t{5-21}, or
  (B) d10(t^7 h2c1)=t{5-21} & d24(t^13 h0^3h3)=t{5-20}. (scratch
  unknown_detail.py). Suggested fix: unknown iff zero- or Undef-literal open,
  or value nonzero with no nonzero literal TRUE.
- 2026-12-09: compared with user's old hand/semi-automatic computation
  ~/other/Dropbox/ExtAR/public-data/bockstein-diff.csv (traditional names;
  s,f,s-w columns are the TARGET's degree for r>0; no d1 rows). Scratch
  compare_old.py (name map via ext_data/Adams-motivic-E2.csv by degree).
  N<=20: 213 differentials + 34 permanent agree, 0 disagreements; old file
  picks option (B) (n={5-21}, h0^3h4^2={5-20}). Not comparable: 271 d1's
  (old file omits d1), 12 d3's on classes absent from the traditional chart
  (e.g. P h1^5 (13,9,9)), 2 Chow-0 rows (h2 d1, h1^4 h5).
- 2026-12-09: dead-code removal (uncommitted, user asked): AST scan of
  src/sat_solver/*.py + main.py (incl. transitive). Removed: Ext.max_differential_r,
  Ext.product_basis_length, ExtClass.get_tau_torsion, ExtClass.get_coweight,
  latex_utils.py (convert_to_latex; whole module unused), main.print_model_diffs.
  Kept: SATSolver.run_sat_solver (used by tests/). Not package code, left
  alone: src/product_of_tau_multiple.py (unused module, superseded by
  multiply_classes), src/sat_solver/yoneda_table.py and
  src/check_for_hidden_tau_torsion (standalone scripts), stray CSVs in
  src/sat_solver. Checks after: mult_check 9/9, N=12 0 unknown, tests same
  18 pre-existing errors (toy E1=None -> .max_N). User's own uncommitted
  main.py edit (argv max_N inside main()) has a bug: assigning max_N inside
  main() makes it local -> UnboundLocalError when no argument is given.
- 2026-12-09: + removed commented-out code (user: keep useful comments): debug
  prints in sat_solver.py, ExtClass.__mul__ placeholder (stub `pass`), test
  stub in differential.py, toy Leibniz test + ToyExt + test-only imports in
  main.py (commented), bare '#' lines, false "# not used" on
  LiteralManager.get_differential_by_id. Script: scratch cleanup_comments.py.
  Commit version of main.py = HEAD cleaned (scratch main_staged.py) so the
  user's uncommitted argv/max_N edit stays out. Checks unchanged; main.py 6 runs.
- 2026-12-09: product data survey: 44263 lines, no malformed lines, 1 "?" row
  ({1-0}*{48-0}), no duplicate pairs; 43 raw x*y vs y*x mismatches all vanish
  after dropping tau-torsion terms (program writes such terms out).
  REWROTE Ext.parse_products (uncommitted): terms now (base_name, taupower)
  tuples (was 7-key dicts); drops tau-torsion terms, skips "?", cancels repeats
  mod 2; every other anomaly (malformed line, unknown class, bad term, wrong
  degree, pair repeated with different product, x*y != y*x) collected and
  raised as one ValueError with file:line. _base_product/_multiply_terms
  adapted; logging import removed. N=16 forced set identical, 11s -> 7s.
  Corrupted-input tests all caught (scratch good.txt/case.txt).
- 2026-12-09: user did NOT want the parser rewrite ("just wanted some basic
  checks removed"). Reverted to the original parse_products and made a minimal
  edit instead: removed [PROF] handling, skip counters and the summary warning
  (+ logging import); malformed row / unknown class / invalid term / wrong
  degree now raise ValueError(file:line) instead of being skipped; tau-torsion
  terms still dropped, "?" rows skipped. Record format unchanged. Checks pass,
  N=16 identical. Rewrite kept in scratch ext_parser_rewrite.py (not used).
  Lesson: when asked to "clean up", make the minimal edit, don't restructure.
- 2026-12-09: committed ce927f3 (remove unused fns + commented code) and
  542775c (parser raises on bad data). User's main.py argv edit uncommitted.
- 2026-12-09: old reasons spreadsheet ~/Dropbox/ExtAR/Bockstein tables/diff.xlsx
  (sheets diff/E1/E2; read with scratch read_xlsx.py, no openpyxl; p = rho).
  diff sheet col L = reason. Reason kinds (rough): 91 "only possibility",
  30 rho-power ("p^k . y = 0"), 19 Leibniz, 5 Dugger-Isaksen, 5 Massey.
  N=20 rows: t^7 h2 c1 -> d10 t n, reason "only possibility" (follows from
  the other row); t^13 h0^3 h3 -> d24 t h0^3 h4^2, reason: Massey shuffle
  h1 . t h0^3 h4^2 = <p, h0, h0^3h4^2> h1 = p <h0, h0^3h4^2, h1> = p q, and
  p^23 q != 0, so p^22 . t h0^3 h4^2 != 0 (not hit by d9) -> option B.
  Generalizable as "hidden rho-extension" constraints: if h0 y = 0 = h1 y then
  h1 . t y = rho <h0, y, h1>, so tower(t y) >= tower(q) - 1; needs C-motivic
  Massey products (not in product table). Rows flagged XX in sheet:
  t^6 h2 c1 (solver agrees d10 -> n), t g, t^6 h1 e0, t^2 d0^2, ...
- 2026-12-09: KNOWN-DIFFERENTIAL GOTCHA: adding known d24(t^13{4-3}) = t{5-20}
  changed nothing, because with coset reading that literal is TRUE in both
  options (in A, t{5-20} is hit before 24 so it equals 0's coset). A known
  nonzero differential should also assert its target is NOT already hit
  (not HitBefore(y, r)); create_known_differential_clauses doesn't. Worked
  around by adding d10(t^7{4-12}) = t^1{5-21} (option B) instead. Scratch
  run_with_knowns.py N out [src|r|tgt ...] reports only REAL unknowns.
  Results with option B known: max_N=24: N<=23 all determined, N=24 has 10;
  max_N=26: N<=24 all determined, unknowns at N=25 (24) and N=26 (16).
  N<=24 vs old file: 394 diffs + 48 perm agree, 0 disagreements (compare_old.py
  now takes LOG MAXN "unknown;srcs"). max_N=28 run started (run28.txt).
- 2026-12-09: N=25 undetermined (max_N=26 run) vs old data. Names: {6-12}=h0h2e0,
  {4-18}=p, {7-17}=j, {3-11}=h2^2h4, {4-21}=e1, {7-25}=D h1^2h3, {7-24}=l,
  {6-18}=h2^2 g. Old CSV: d7(t^11 h0h2e0)=t^6 j, d13(t^13 h2^2h4)=t^6 p,
  d7(t^9 h2^2 g)=t^4 l, d4(t^4 e1)=t^2 h1 f1, d5(t^3 D h1^2h3)=t^2 e0 g.
  Sheet reasons: t^9 h2^2 g: "p^4 d0 is h1-divisible, so p^4 d0 . t^4 g =
  p^4 (t^2 e0)^2 is h1-divisible. t^4 l must survive" (hidden h1-divisibility
  in Ext_R); t^11 h0^2 g [sheet's name for that source]: "A(2) detects that
  h1^3 . t^10 h1 g must be non-zero. t^6 j must survive" (comparison to
  R-motivic Ext over A(2)); t^13 h2^2h4: only possibility. e1, D h1^2h3 rows
  not in sheet (sheet thins out past N~28 too).
- 2026-12-09: max_N=28 (option B known): N=25 unknowns IDENTICAL to max_N=26
  -> genuine, need outside input. N=26 down to 6 (t^14{3-11}, t^16{3-8}),
  N=27: t^9{4-17}, t^16{4-10}; N=28 many (top row). Output scratch run28.txt.

## 2026-12-09 END OF SESSION SUMMARY
Commits on v3 this session (user pushed all; origin/v3 = 542775c): 383f62e (user: multiply_classes
tau-first + unit rule), a9e1411 (user: single solve), 67c529d (Chow-0 Leibniz,
tau skip in general Leibniz, off-chart error), ce927f3 (remove unused fns +
commented-out code), 542775c (parser raises on bad data). Uncommitted: user's
main.py (N from argv, required).
Scratch tools copied to session_tools/ (untracked, NOT for commit):
  run_with_knowns.py N out_forced_log ["src|r|tgt" ...]  real-unknowns-by-N +
      forced list; e.g. "tau^7 {4-12}|10|tau^1 {5-21}" (= option B at N=20)
  compare_old.py LOG MAXN "unknown;srcs"  vs ~/other/Dropbox/ExtAR/public-data/
      bockstein-diff.csv (needs ext_data/Adams-motivic-E2.csv for names)
  read_xlsx.py FILE [nrows]  (no openpyxl here; reads diff.xlsx)
  unknown_detail.py (per-literal status at N=20), factor_fates.py (needs a
  main.py-style log), leib_modes.py N mode out [h], mult_check.py.
  run28.txt / forced28_k.log = max_N=28 output with option B known.
Open items, in rough priority:
 1. Known nonzero differentials should also assert target not hit before r
    (create_known_differential_clauses); otherwise "d24(x)=y" is vacuous when
    y may be hit earlier (coset reading).
 2. find_unknown_differentials over-reports (coset literals); real rule in
    run_with_knowns.py: unknown iff zero- or Undef-literal open, or nonzero
    with no target literal TRUE. main.py's forced printout has the same quirk.
 3. N=25 genuinely stuck; old sheet uses hidden h1-divisibility and A(2)
    comparison. Candidate next experiment: add d7(t^9{6-18})=t^4{7-24} and
    d7(t^11{6-12})=t^6{7-17} as knowns, see how far it gets.
 4. Generalizable constraint family ("hidden rho-extension"): if h0 y = 0 =
    h1 y then h1 . t y = rho <h0, y, h1>; needs C-motivic Massey products.
 5. Leftovers: toy tests crash on E1.max_N (18 errors); products where
    neither factor is a table generator are skipped; {8-122} basis question;
    src/product_of_tau_multiple.py unused (someone else's; user's call).
- 2026-12-09 (late): MORE PRODUCTS / ASSOCIATIVITY TEST. Table generators (28):
  h0..h6, c0, Ph1, Ph2, d0, e0, f0, c1, tg, Pc0, i, j, k, D h2^2, n, d1,
  D h1h3, l, p, T, x, h1T (no e1, m, r, t, y, ...). At max_N=26 (option B
  known) the solver requests 4328 distinct bare products the table lacks
  (mostly decomposables like h0^2, h1^2 times things); 16 land in a stuck
  N=25 class's degree, 138 have a stuck class as factor. Prototype
  session_tools/assoc_run.py fills missing x*y = g*(x'*y) recursively when
  the table has x = g*x' exactly (t^0 single term), dropping tau-torsion
  terms: filled all 7759 requests, solver stays consistent, but forced set
  IDENTICAL (16199) and N=25 unknowns unchanged. So associativity closure
  (decomposables) adds nothing here; new GENERATORS (e.g. e1) not tested.
- 2026-12-09 BREAKTIME (user away, autonomous): worktree ../BSSSAT-breaktime on
  new branch breaktime-fixes (from v3 542775c); tests/ copied in, .venv is a
  symlink. NOTE: .venv's editable install points at the MAIN repo's src, so in
  the worktree run with PYTHONPATH=src (scratch scripts insert "src" relative
  to cwd, fine if cwd = worktree). Plan: (1) toy tests crash on E1=None,
  (2) known nonzero diff must force d_r(x) != 0, (3) real-unknown reporting,
  (4) push N as far as possible with old-sheet facts. No commits w/o user.
- 2026-12-09 BREAKTIME results so far (worktree .worktrees/breaktime, branch
  breaktime-fixes, uncommitted; worktree moved INSIDE repo because sandbox
  can't write outside it; .worktrees/ added to .git/info/exclude):
  (1) Leibniz builders return None when E1 is None -> toy tests 13/13 pass
      (were 18 errors).
  (2) create_known_differential_clauses: known d_r(x)=y with y nonzero also
      assumes NOT(d_r(x)=0). Real data: known d24(t^13{4-3})=t{5-20} now
      settles N=20 (0 unknown at max_N=20); before it changed nothing.
  (3) find_unknown_differentials: unknown iff zero/Undef literal open, or
      nonzero with no target literal forced. max_N=20: 4 (was 12).
  (4) build_solver: no crash (pysat empty And) when a chart has no clauses;
      now raises the normal "No spectral sequence" ValueError.
  New toy tests (tests/ is untracked; copy in worktree): KnownDifferentials
  (fails on old code: 2 models vs 1) and UnknownDifferentials (vs brute force;
  passes on old code too: no toy chart up to 11 degrees x dim<=1 shows the
  over-report; evidence for (3) is the real N=20 run). 15/15 pass.
- 2026-12-09 BREAKTIME: session_tools/drive_with_old_facts.py MAXN LOG (run from
  worktree root): loop solve -> lowest stuck N (<= MAXN-2) -> add ONE old-CSV
  fact for a stuck source (prefers sheet reason != "only possibility"; checks
  the fact isn't already ruled out = discrepancy detector) -> re-solve.
  Smoke test max_N=22: picks d24(t^13 h0^3h3) = t h0^3h4^2 (Massey-shuffle
  reason), N=20 then fully determined. Full run max_N=28 -> session_tools/drive28.log.
- 2026-12-09 BREAKTIME: (5) main.py (worktree copy) no longer prints
  "d_r(x) -> y" when d_r(x) = 0 is forced (y was already hit; coset reading).
  Example sanity: d2(t^2 h1^2) -> 0 is right since t h1^3 = h0^2 h2 is hit by
  d1(t h0 h2). This main.py edit is in a different hunk from the user's
  uncommitted argv change in the main checkout.
- 2026-12-09 BREAKTIME driver run 1 (max_N=28, session_tools/drive28_first.log):
  facts added in order: d24(t^13 h0^3h3)=t h0^3h4^2 (N=20; Massey shuffle);
  d7(t^11 h0h2e0)=t^6 j (sheet calls it t^11 h0^2 g; A(2) reason);
  d7(t^9 h2^2 g)=t^4 l (hidden h1-divisibility); d13(t^13 h2^2h4)=t^6 p
  ("only possibility" in sheet, but solver still needed it). Then N<=25 all
  determined, NO discrepancy with old facts. Stopped at N=26 (t^14 h2^2h4,
  t^16 h1^2h4) because old targets t^5 e1 / t^4 f1 are in 2-class degrees
  (name mapping ambiguous). Driver now adds "d_r(x) nonzero" facts in that
  case (subclass adds -zero/-Undef assumptions) and dumps final forced list;
  rerun -> session_tools/drive28.log, drive28_forced.log.
- 2026-12-09 BREAKTIME driver run 2 (max_N=28, drive28.log, drive28_forced.log):
  with nonzero-only facts, N<=26 fully determined using 5 old facts; vs old
  CSV up to N=26: 495 diffs + 54 permanent agree, 0 disagreements (9 more
  agree on page with ambiguous target names; solver's targets suggest
  f1 ~ {4-24}(+{4-25}), h1^2h3h5 ~ {4-25}, h1h5c0 ~ {5-31}).
  MINIMAL OUTSIDE FACTS (session_tools/try_facts.py, parallel runs):
   N=20: 1 (d24(t^13 h0^3h3)=t h0^3h4^2, or equivalently d10(t^7 h2c1)=t n).
   N=25: no single fact suffices (best: d5(t^3 D h1^2h3) nonzero, 24->7);
     2 suffice: {d5(t^3 D h1^2h3)!=0, d4(t^4 e1)!=0} or
     {d5(t^3 D h1^2h3)!=0, d13(t^13 h2^2h4)=t^6 p}.
   N=26: 1 suffices: d18(t^14 h2^2h4)!=0 or d24(t^16 h1^2h4)!=0.
  With those 4 facts at max_N=30: N=27: 6 undetermined, N=28: 15. Driver
  (now takes SEED env of facts) running at max_N=30 -> drive30.log.
- 2026-12-09 BREAKTIME max_N=30 (drive30.log): with the 4 minimal facts, N<=26
  determined; N=27 stuck on t^16{4-10}=t^16 h1^3h4 and t^9{4-17}=t^9 d1. Old
  CSV has NO row for either (t^9 d1 absent from old file entirely; neighbours:
  d8(t^8 d1)=t^4 h1e1, d24(t^16 h1^2h4)=t^4 f1). {5-33}=h1 f1. Binary choice
  (both consistent, each alone settles N=27): (1) d24(t^16 h1^3h4)=t^4 h1f1
  (= h1 times the N=26 fact, valid only if t^4 h1f1 not hit earlier) or
  (2) d10(t^9 d1)=t^4 h1f1. Best guess (1) seeded; driver continuing to N=28
  -> drive30b.log (results past N=27 depend on this guess).
- 2026-12-09 BREAKTIME N=28 (drive30b.log, option (1) at N=27): stuck on
  t^11 h1h4^2 ({3-13}), t^4 g2 ({4-27}), t^6 f1 ({4-24}/{4-25} = f1,
  h1^2h3h5 in some order); old CSV has no rows for these -> stop (old data
  exhausted at N=28).
  Comparison with old CSV through N=27 (drive30b_forced.log): 537 diffs + 55
  permanent agree, 2 DISAGREE, both at N=27, both look like OLD-FILE errors:
   * old d4(t^8 n) = t^6 h2 n. But t^8 is a d4-cycle and n is a cycle (old
     file: n hit by d10(t^6 h2c1)), so d4(t^8 n) = 0 by Leibniz. Solver: t^8 n
     is hit by d10(t^14 h2c1).
   * old d14(t^11 h2^2 g) = t^4 c1 g. Old file's own pattern d6(t^k . t h1 g) =
     t^(k-2) h2^2 g (k=5,6,7) times tau^8 (d6-cycle) gives d6(t^13 . t h1g) =
     t^11 h2^2 g, so t^11 h2^2 g is hit -> permanent. Old file has no row for
     t^13 t h1 g. Solver agrees with the Leibniz argument.
  Option (2) at N=27 rerun -> drive30c.log to see if these depend on the guess.
- 2026-12-09 BREAKTIME follow-up (user back): drive30c (option 2 at N=27) died
  at session handover with no output; relaunched (same SEED, from worktree).
  Reasons for the 4 file facts (diff.xlsx): N=20 d24(t^13 h0^3h3) = Massey
  shuffle; N=26 d18(t^14 h2^2h4)=t^5 e1 = "p^18 t^5 e1 = Sq0(p^9 t^2 e0) = 0"
  (Sq0, not Massey); alt N=26 d24(t^16 h1^2h4)=t^4 f1 = "only possibility";
  N=25 facts d5(t^3 D h1^2h3), d4(t^4 e1) not in sheet (CSV only); alt N=25
  d13(t^13 h2^2h4)=t^6 p = "only possibility". So 1 of 4 is Massey-based.
  A(2) fact d7(t^11 h0h2e0)=t^6 j: with only the Massey N=20 fact
  (forced28_k.log vs old CSV to N=26) it stays OPEN, and the other
  Massey-reason sheet rows (t^2 g, t^3 h0^3h4^2, t^2 m, t^2 g^2) are already
  forced/agree there, so sheet's Massey facts + our constraints do NOT give
  it. It DOES follow once the 4-fact set is in (drive30 agrees with old file).
  Untested: new product generators (e1, m, ...) for the table.
- 2026-12-09 What solver has that old file lacks (drive30b_forced, N<=27, sources
  without "+"; scratch $TMPDIR/newstuff.py reuses compare_old.py): 649 d1s
  (old file has no r=1 rows at all, starts at d2); 41 d3s + 7 d7s on tau^0
  high-filtration classes {9-3}..{16-3}, {10-8}.., {13-7}..{19-7} (no trad
  names; old file omits them); 9 at N=27 where old file has no row (t^12
  h1h4c0 d21, t^13 th1g d6 -> t^11 h2^2g, t^14 h2c1 d10 -> t^8 n, t^16 h1^3h4
  d24 [the guess], t^4 h0f1 d7, t^6 h2n d6, t^7 h2d1 d4, t^8 h1d1 d8,
  t^9 d1 d14), these depend on the N=27 guess. Nothing new of substance N<=26.
- 2026-12-09 SPEED PROFILE (cProfile, max_N=24, worktree code, $TMPDIR/prof.py;
  profiler inflates ~2-3x, ran alongside drive30c): find_backbone 359s total,
  of which build_solver 358s; actual SAT calls < 1s. Inside build:
  create_Leibniz_clauses_for_source 239s cum (85s self: for every (source, r)
  it loops over EVERY chart class as `other`; 63M _is_tau_power calls),
  pysat Formula construction/hashing via repr ~100s, And(...).simplified() 72s,
  append_formula (Tseitin) 33s. Vars 39k, clauses 46k + 55k cardinality.
  Fix ideas (not done, propose to user): (1) only visit `other` classes that
  can have a nonzero product with source (index by product table / skip by N
  early); (2) emit int clauses, drop Formula objects + .simplified() (the
  2026-11-03 recommendation, still not done).
