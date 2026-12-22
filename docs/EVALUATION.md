# Phase 5: independent problem-discovery evaluation infrastructure (0.5)

## Scoring protocol

The versioned `principia.benchmark/0.5` manifest specifies a predeclared
check universe (case, domain, subject, property, expected value) and a digest
of the separate expected labels. The prediction runner does not read the
label file. It freezes baseline and candidate prediction receipts before a
separate scoring invocation reads and validates the labels. This prevents
accidentally evaluating a different roster or changed labels, not deliberate
label leakage or prior knowledge by fixture authors.

- Known defect + predicted mismatch = true positive.
- Known clean + predicted mismatch = false positive.
- Known defect + predicted pass = false clear.
- Known defect + absent check, unknown observation, conflict or blocked
  evaluation = unresolved miss. Recall uses **all known defects**, not just
  the checks the engine chose to execute.
- Known clean + no definite pass/mismatch = unresolved clean, not a true negative.
- Unknown ground truth is separately counted, including unknowns incorrectly
  or correctly flagged; no truth is manufactured. Precision and false positive
  rate use known labels only. Empty denominators are null, not 100%.
- Coverage uses definite pass/mismatch on known labels. Extra unscored
  requirements remain visible but are not assumed erroneous.
- Time saved, actual user review reduction and causal model effect remain
  unmeasured.

## Reproduce the public synthetic evaluation

```sh
python -m pip install .
python -m unittest discover -s tests
python -m benchmarks.run predict ./new_benchmark_output
python -m benchmarks.run score ./new_benchmark_output
```

Or run with `PYTHONPATH=. python benchmarks/run.py ...`. The committed
`benchmarks/fixtures/` contains the manifest, input/validation fixtures and
separate labels. The optional fixture authoring script recreates those
synthetic cases; do not rerun it to alter labels following measurement.
The checked-in `benchmarks/results/` contains both prediction receipts,
candidate-validation receipts and the score.

Four different synthetic domains (interface, document, data, workflow)
each have one seed review, four separately specified rule-validation
fixtures, and six distinct held-back subjects. Each evaluation target has
one existing explicit requirement and one potential candidate requirement.
There are 48 scored checks overall; 40 have known truth, including 12
defects. The 8 unknown-truth checks intentionally test absent/conflicting
observations. The scope near-misses stay unresolved without false warnings.

| Metric | Existing explicit checks only | Validated transfer |
|---|---:|---:|
| Known defects detected | 4/12 | 12/12 |
| False positives (known clean) | 0/28 | 0/28 |
| Missed known defects | 8 | 0 |
| Known-truth coverage | 24/40 | 36/40 |
| Known clean unresolved | 8 | 4 |
| Unknown truth | 8 | 8 |

This measures transfer on designer-authored synthetic acceptance examples.
It is not a comparison against a fully specified checklist or an independently
blinded human review, and does not imply general 100% recall. The rule generator
does not tune on these targets. A person/adapter still supplies the structured
inputs, original review interpretation and expected outcomes. Real historical
application comparisons and their private data are stored outside this repo.

## Remaining validation

Conduct independently authored, genuinely unseen application-design tasks with
held-back acceptance requirements, actual measured outputs and external review
of semantic mappings. Compare against both the pre-review engine and properly
specified alternative approaches. Track total review interventions and elapsed
time from matched workflow logs. The current implementation is ready for those
experiments, not production certification.
