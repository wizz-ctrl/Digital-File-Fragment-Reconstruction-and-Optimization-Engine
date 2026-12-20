# Project Progress

## Sprint 3 handoff

- **Taimoor** ran the three experimental sweeps with three seeds per setting. The 222 trials, core and heuristic report, and reproducible figures are in `results/sprint3.csv` and `report/`.
- **Meerab** has 50 seeded exact-solver agreements recorded in `results/exact-verification.csv`, with complexity, trade-offs, and viva material in the report.
- **Adeenah** has the React dashboard with graph, step replay and comparison, experiments and complexity views, plus install instructions and the demo materials.

The group rehearsal, independent clean-machine check, and final submission tag are team sign-off steps.

- **Taimoor**: Sprint 1 & Sprint 2 complete — `contract.py`, `registry.py`, `core/fragmenter.py`, `core/overlap.py`, `core/benchmark.py`, `algos/greedy.py`, and `algos/graph_based.py` implemented and verified (`tests/test_sprint1.py`, `tests/test_exact.py`, `tests/test_sprint2.py`: 32/32 passing; `results/results.csv` generated with all 5 algorithms).
- **Meerab**: Sprint 1 complete. Implemented the exact solvers `algos/brute_force.py`, `algos/dp.py`, and `algos/branch_bound.py`, added the sample files `data/sample_text.txt`, `data/sample_image.jpg`, and `data/sample_document.pdf`, and wrote `tests/test_exact.py`: every solver matches `contract.trusted_optimal_solve` on 20 generated instances, is cross-checked against the other exact solvers at larger sizes, and reconstructs each sample file byte for byte. Reports `report/02_exact_algorithms.md` and `report/03_complexity.md` document the designs, verification, and measured complexity. All 24 project tests pass.
- **Adeenah**: Sprint 1 deliverables complete — `dashboard/app.py` implemented and manually tested with synthetic instance generation and file upload; performance graphs, comparison table, and overlap matrix verified. `report/00_main.md`, `report/04_dashboard.md`, `Adeenah_Project_Presentation.pptx`, and README documentation completed. All 5 existing project tests pass.
