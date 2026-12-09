# HANDOFF

## Goal
Determine rho-Bockstein differentials with a SAT solver
(`src/sat_solver/sat_solver.py`), using Leibniz constraints built from the
Yoneda product table `yoneda_data/products_all.txt` (parsed in
`src/sat_solver/ext.py`), and find where outside input is still needed.

## Current state (2026-12-09)
- v3 pushed at 542775c. Uncommitted in main checkout: user's main.py (argv N).
- BREAKTIME work (user away) in worktree `.worktrees/breaktime`, branch
  `breaktime-fixes`, UNCOMMITTED (needs user OK): E1=None guard (toy tests
  15/15 pass incl. 2 new), known nonzero differential forces d_r(x) != 0,
  find_unknown_differentials reports only real unknowns, empty-chart crash
  guard, main.py stops printing coset duplicates. Details: notes "BREAKTIME".
  In the worktree run things with PYTHONPATH=src (editable install = main src).
- Results: with 4 old-file facts (only 1 Massey-based) + 1 guess at N=27,
  all of N<=27 determined (~7 min solve at max_N=30). Stuck at N=28; old file
  has nothing there. 2 disagreements with old file at N=27, likely old-file
  errors. Solver adds nothing substantive vs old file at N<=26 (notes).
  Rerun with the other N=27 choice -> session_tools/drive30c.log.
- Old work: ~/other/Dropbox/ExtAR/public-data/bockstein-diff.csv (diffs),
  ~/Dropbox/ExtAR/Bockstein tables/diff.xlsx (reasons).

## Older history
- Coset reading, HitBefore, backbone, toy tests: NOTES_session_2026-10-29_part1.md.
- 12-08/12-09 incl. END OF SESSION SUMMARY + BREAKTIME: NOTES_session_2026-12-08.md.
- Associativity closure: tested, adds nothing at max_N=26 (notes).

## Reproduce
    cd .worktrees/breaktime && PYTHONPATH=src .venv/bin/python -m unittest discover tests
    cd .worktrees/breaktime && .venv/bin/python ../../session_tools/drive_with_old_facts.py 30 LOG  # SEED env = facts FORCED_OUT
    python3 session_tools/compare_old.py FORCED_OUT 26

## Next step if this session ends
1. Read drive30c.log; `compare_old.py session_tools/drive30c_forced.log 27`:
   do the 2 N=27 disagreements survive the other guess?
2. Ask before committing the worktree fixes (one commit per fix). Be gentle.
3. Speed: build is ~all the time (notes SPEED PROFILE); SAT <1s.
4. Untested idea: add new product generators (e1, m, ...) to the table.
5. Longer term: "hidden rho-extension" constraints need Massey products.
