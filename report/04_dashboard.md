# Dashboard Implementation and Evaluation

## Purpose

The final interface is File Forge, a React frontend served by `python -m web.server`. The Streamlit dashboard is available as a legacy entry point. Both use the same Python solvers.

## Final File Forge workflow

Select an upload, a repository sample, or synthetic fragments. Set the fragment count, overlap, seed, and optional noise. After a run, inspect the labeled strips, graph, heatmap, and metrics. Use the graph filter to hide small overlaps. Replay Greedy's accepted joins or the order returned by another solver. Compare two reconstructed orders and export files or CSV data from the results table.

The Benchmarks section reads the Sprint 3 CSV and offers fragment-count, file-size, and overlap-size sweeps. The Complexity view covers the matching stage and all five solvers. Large exact runs have a 15-second time limit per solver and report timeouts alongside any completed results.

The dashboard is the interactive experiment interface for the Digital File Fragment Reconstruction and Optimization Engine. It connects the shared registry and execution contract to a visual interface, so users can run available solvers on a common instance and inspect their outputs.

## User workflow

1. Select either file upload or synthetic instance generation.
2. Configure fragment count, overlap size, random seed, and noise for synthetic tests.
3. Run the reconstruction experiment.
4. Inspect the algorithm comparison table and visual summaries.
5. Review the directed overlap matrix.
6. Expand an algorithm result to inspect its recovered order and download the reconstructed bytes.
7. Export the comparison table as a CSV file.

## Implementation

The application is implemented in `dashboard/app.py` using Streamlit and Pandas. It imports `contract.py` and `registry.py` from the repository root. The registry supplies the algorithm functions and core fragment-generation utilities. Every solver is invoked through `contract.run_algo`, preserving consistent timing, memory tracking, permutation validation, and metric calculation.

The application does not implement a second copy of the reconstruction algorithms. This keeps algorithm logic in the team-owned modules and limits the dashboard to orchestration, presentation, and export.

## Visual components

- **Experiment overview:** fragment count, input size, number of registered algorithms, and number of successful outputs.
- **Comparison table:** runtime, peak memory, total overlap, nodes explored, accuracy, exact match, demo status, and skipped status.
- **Charts:** runtime, total overlap, peak memory, and position accuracy.
- **Overlap matrix:** a labelled table of directed pairwise overlap weights.
- **Output downloads:** reconstructed binary payloads for valid returned orders.
- **CSV export:** downloadable experiment measurements.

## Correctness and interpretation safeguards

The dashboard displays a warning whenever the registry uses a demo stand-in. Demo rows are not evidence of the named algorithm's performance. The dashboard also distinguishes evaluation accuracy from the overlap objective. Accuracy is calculated against the known generated order and should not be treated as available for arbitrary uploads when ground truth is unknown.

The output is assembled using the shared `contract.merge_fragments` helper and the same overlap matrix supplied to the solver. This avoids inconsistencies between the solver's objective and the reconstruction step.

## Testing checklist

After placing this folder in the complete repository:

- Install `streamlit` and `pandas` in the project environment.
- Run the existing unit tests from the repository root.
- Launch with `streamlit run dashboard/app.py`.
- Test a synthetic instance with a fixed seed.
- Test a small uploaded file after confirming the core fragmenter and overlap modules are present.
- Confirm that missing algorithms are labelled as demo.
- Confirm that each successful output downloads as a binary file.
- Compare output bytes with the source file for a known test case.
- Export the results CSV and verify that its columns match the shared result contract.

## Current status and dependencies

This dashboard is written against the public `registry.py` and `contract.py` interface. The complete repository and teammate-owned modules were not available in the working environment during preparation, so end-to-end execution has not been independently verified. Final validation must be performed after merging the current core and algorithm implementations.
