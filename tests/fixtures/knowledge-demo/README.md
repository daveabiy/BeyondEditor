# Keep the retrieval benchmark reproducible

Use this frozen copy when comparing retrieval results across changes. The
[retrieval evaluator](../../../scripts/evaluate_retrieval.py) relies on fixed
source spans and benchmark cases in the synthetic LaTeX and bibliography
snapshot from commit `e112959`.

Leave this fixture unchanged when refreshing the [live demo](../../../demo/README.md).
If you intentionally change the benchmark, review the expected source spans
and record the new baseline before comparing results.
