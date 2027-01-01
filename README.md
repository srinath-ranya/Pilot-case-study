# Physics-checks pilot

A small, reproducible pilot for a Research Software Catalyst Fund application. See RESULTS.md for what it found and how to rerun it.

- `codes.py`: three small simulation codes, each with eight switchable planted bugs.
- `run_pilot.py`: runs the generic and physics test suites against the correct and buggy codes; writes `results.json`.
- `assumption_demo.py`: sweeps an input that papers often omit and reports whether a conclusion survives; writes `assumption_demo.json`.
- `make_record_and_cases.py`: writes the case dataset (`cases/`) and the reasoning record (`ro-crate-metadata.json`).

Licence: BSD-3-Clause.
