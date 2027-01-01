# Pilot: physics checks versus generic tests on planted physics bugs

Three small simulation codes (1D heat equation, tight-binding ring solved exactly, lithium removal from a spherical battery particle) with eight planted physics bugs each, 24 in all. Each bug was run against two test suites. One generic check (concentrations not negative) was loosened once, to 0.1% of the maximum, after it raised a false alarm on the correct particle code; nothing else was changed after the first run.

- **Generic suite:** the tests an AI assistant typically writes: the code runs, outputs are finite and the right shape, values sit inside loose bounds, boundary values, determinism, and a snapshot test recorded from the code under test.
- **Physics suite:** checks written from the physics, never from the code: exact solutions, limits, conservation, symmetry, convergence order, metamorphic relations and one published value (LFP theoretical capacity, 170 mAh/g).

## Results

- Generic suite caught 7 of 24 bugs; physics suite caught 23 of 24.
- Every bug the generic suite caught, the physics suite also caught. 16 bugs were caught only by physics checks.
- The snapshot test caught none, because it was recorded from the code it checks.
- Neither suite raised a false alarm on the three correct codes.
- Missed by both: the time loop stopping one step early (error below every tolerance).

| Code | Bug | Generic | Physics | Physics checks that failed |
|---|---|---|---|---|
| heat | Sign of the diffusion term flipped | caught | caught | exact solution (sine mode decay); second-order convergence; mirror symmetry for symmetric start; maximum principle |
| heat | Grid spacing not squared in the second derivative | missed | caught | exact solution (sine mode decay); second-order convergence |
| heat | Zero-flux boundary used where fixed temperature was specified | caught | caught | exact solution (sine mode decay); second-order convergence |
| heat | Grid spacing computed as L/n instead of L/(n-1) | missed | caught | exact solution (sine mode decay); second-order convergence |
| heat | Time loop stops one step early | missed | missed |  |
| heat | One-sided difference used for the second derivative | missed | caught | exact solution (sine mode decay); second-order convergence |
| heat | Diffusivity entered as its inverse | missed | caught | metamorphic: double alpha, half time |
| heat | Array updated in place, mixing old and new values | missed | caught | exact solution (sine mode decay); second-order convergence; mirror symmetry for symmetric start |
| chain | Open ends used where a ring (periodic) was specified | missed | caught | exact ring energy (closed shell); translation symmetry: uniform density |
| chain | Only half the hopping matrix filled in | caught | caught | exact ring energy (closed shell); translation symmetry: uniform density; exact two-site answer (-t) |
| chain | Bond closing the ring left out | missed | caught | exact ring energy (closed shell); translation symmetry: uniform density |
| chain | One state too many filled | missed | caught | particle number conserved; translation symmetry: uniform density; exact two-site answer (-t); particle-hole relation E(N)=E(L-N) on bipartite ring |
| chain | Hopping counted twice | missed | caught | exact ring energy (closed shell); exact two-site answer (-t) |
| chain | Highest-energy states filled instead of lowest | caught | caught | exact ring energy (closed shell); exact two-site answer (-t) |
| chain | Density summed from amplitudes, not their squares | caught | caught | particle number conserved; translation symmetry: uniform density |
| chain | Last bond of the chain left out | missed | caught | exact ring energy (closed shell); translation symmetry: uniform density; exact two-site answer (-t) |
| particle | Shell volumes approximated at the midpoint radius | missed | caught | lithium conserved: moles removed x F = charge |
| particle | Surface area missing its factor of 4 pi in the current | missed | caught | lithium conserved: moles removed x F = charge; published value: LFP theoretical capacity 170 mAh/g within 1%; low-rate limit: capacity within 1% of theoretical |
| particle | Surface flux sign reversed (lithium added, not removed) | missed | caught | lithium conserved: moles removed x F = charge; profile rises towards the centre during delithiation |
| particle | Charge accumulated with time in hours, not seconds | missed | caught | lithium conserved: moles removed x F = charge; published value: LFP theoretical capacity 170 mAh/g within 1%; low-rate limit: capacity within 1% of theoretical |
| particle | Face areas scale with r instead of r squared | missed | caught | published value: LFP theoretical capacity 170 mAh/g within 1%; low-rate limit: capacity within 1% of theoretical; capacity falls as current rises; profile rises towards the centre during delithiation; grid convergence: 15 vs 30 shells within 1% |
| particle | Stop condition tests the centre, not the surface | caught | caught | capacity not above theoretical; capacity falls as current rises |
| particle | One extra time step of charge counted after stopping | missed | caught | lithium conserved: moles removed x F = charge |
| particle | Molar mass used in kg/mol where g/mol was expected | caught | caught | capacity not above theoretical; published value: LFP theoretical capacity 170 mAh/g within 1%; low-rate limit: capacity within 1% of theoretical |

## Assumption check demonstration

The particle model needs a lithium diffusion coefficient D that papers often leave out. With the plausible default D = 1e-14 m2/s, the conclusion 'at 1C the particle delivers at least 90% of its theoretical capacity' holds. Swept over 1e-16 to 1e-13 m2/s:

| D (m2/s) | Capacity at 1C (mAh/g) | Fraction of theoretical | Conclusion holds |
|---|---|---|---|
| 1e-16 | 41.9 | 0.247 | no |
| 1e-15 | 110.1 | 0.648 | no |
| 1e-14 | 163.2 | 0.961 | yes |
| 1e-13 | 169.2 | 0.996 | yes |

Verdict: **cannot tell: conclusion depends on the assumed D**.


## Case dataset demonstration

`cases/pilot_cases.csv` writes the 24 planted bugs up in the failure-case template (they are planted bugs, not real cases), with `cases/data_dictionary.csv` explaining each column.

| Failure type | Bugs | Caught by generic tests | Caught by physics checks |
|---|---|---|---|
| wrong physics | 10 | 3 | 10 |
| units | 3 | 1 | 3 |
| numerical | 5 | 0 | 4 |
| data handling | 5 | 2 | 5 |
| silent library default | 1 | 1 | 1 |

## Reasoning record demonstration

`ro-crate-metadata.json` makes this folder an RO-Crate, drafted after the Workflow Run RO-Crate profiles. It links each result file to the code that made it (with SHA-256 hashes), the AI assistance used, the inputs that were assumed (with the diffusion sweep's verdict) and who approved. Two fields are left for the lead to fill: the AI model and version, and the approval.

## Limits of this pilot

The same person wrote the codes, the bugs and both suites, so the comparison is not blind, and 24 bugs in three small codes are not a representative sample. The funded study fixes this: bugs are written by people who never see the checks, the analysis is pre-registered, and the generic tests are written by AI assistants rather than by us.

## Reproduce

```
python3 run_pilot.py        # about 15 seconds, needs numpy only
python3 assumption_demo.py
python3 make_record_and_cases.py
```
