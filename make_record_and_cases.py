"""Extends the pilot to the reasoning record and the failure-case dataset.
1. ro-crate-metadata.json (the pilot folder is the crate): a sample reasoning record of the pilot's own runs, drafted after the
   Workflow Run RO-Crate profiles (RO-Crate 1.1): each result file is linked to the code that made it,
   the inputs that were assumed, the checks that ran and who approved, with SHA-256 hashes of every file.
2. cases/pilot_cases.csv and cases/data_dictionary.csv: the 24 planted bugs written up in the failure-case
   template, as a demonstration of the dataset format. They are planted bugs, not real cases.
Run after run_pilot.py and assumption_demo.py."""
import csv, hashlib, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "results.json"))); A = json.load(open(os.path.join(HERE, "assumption_demo.json")))
def sha(p): return hashlib.sha256(open(os.path.join(HERE, p), "rb").read()).hexdigest()

# ---------------- failure-case dataset ----------------
TYPE = {"A1_sign_flip": "wrong physics", "A2_missing_square": "units", "A3_wrong_boundary": "wrong physics",
        "A4_grid_spacing": "numerical", "A5_one_step_short": "numerical", "A6_one_sided_stencil": "numerical",
        "A7_inverse_diffusivity": "wrong physics", "A8_in_place_update": "data handling",
        "B1_open_instead_of_periodic": "wrong physics", "B2_missing_conjugate": "silent library default",
        "B3_missing_wrap": "wrong physics", "B4_one_extra_state": "data handling", "B5_double_counted_hop": "wrong physics",
        "B6_highest_states": "data handling", "B7_amplitude_not_square": "wrong physics", "B8_missing_bond": "data handling",
        "C1_midpoint_volume": "numerical", "C2_missing_4pi": "wrong physics", "C3_flux_sign": "wrong physics",
        "C4_time_in_hours": "units", "C5_wrong_face_area": "wrong physics", "C6_stop_on_centre": "data handling",
        "C7_extra_step": "numerical", "C8_molar_mass_units": "units"}
CODE = {"heat": ("Heat transfer", "1D heat equation, explicit finite differences (Python, numpy)"),
        "chain": ("Condensed matter", "Tight-binding ring solved by exact diagonalisation (Python, numpy)"),
        "particle": ("Batteries", "Lithium removal from a spherical LFP-like particle, finite volumes (Python, numpy)")}
FIELDS = [("case_id", "Identifier"), ("field", "Research area"), ("code", "Type of code, language and main libraries"),
          ("what_was_asked", "The task, in the requester's words"), ("what_went_wrong", "The mistake in the code"),
          ("symptom", "What the output looked like"), ("caught_by_generic_tests", "Whether generic tests of the kind AI assistants usually write caught it"),
          ("caught_by_physics_checks", "Whether checks written from the physics caught it"),
          ("earliest_check", "The first check that caught it, in the order the checks run"),
          ("failure_type", "Coded type: wrong physics, numerical, units, silent input default, no comparison with measurement, tests share the mistake, data handling, silent library default, version drift"),
          ("cost", "Time, computing or results lost"), ("verification_level", "Reproduced, partly reproduced or as reported"),
          ("consent_level", "Named, anonymous or private"), ("source", "Where the case came from")]
ASK = {"heat": "Write a solver for heat diffusion in a rod with both ends held at zero temperature.",
       "chain": "Find the ground-state energy and site densities of spinless electrons on a ring of 12 sites.",
       "particle": "Model the capacity of an LFP particle charged at constant current."}
rows = []
for i, b in enumerate(R["bugs"], 1):
    pf = b["physics_failed"]; gf = b["generic_failed"]
    earliest = ("generic test: " + gf[0]) if gf else (("physics check: " + pf[0]) if pf else "none in the pilot")
    if not gf and not pf: symptom = "Output indistinguishable from the correct code within every tolerance used"
    elif not gf: symptom = "Ran cleanly and gave plausible, finite, in-range output; passed every generic test"
    else: symptom = "Ran, but failed a generic test (" + gf[0] + ")"
    rows.append({"case_id": f"PILOT-{i:02d}", "field": CODE[b["code"]][0], "code": CODE[b["code"]][1], "what_was_asked": ASK[b["code"]],
                 "what_went_wrong": b["description"], "symptom": symptom, "caught_by_generic_tests": "yes" if b["generic_caught"] else "no",
                 "caught_by_physics_checks": "yes" if b["physics_caught"] else "no", "earliest_check": earliest, "failure_type": TYPE[b["bug"]],
                 "cost": "Not applicable (planted)", "verification_level": "Reproduced (planted bug, rerun by script)",
                 "consent_level": "Not applicable (planted demonstration, not a real case)", "source": "Pilot for this proposal"})
os.makedirs(os.path.join(HERE, "cases"), exist_ok=True)
with open(os.path.join(HERE, "cases", "pilot_cases.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=[k for k, _ in FIELDS]); w.writeheader(); w.writerows(rows)
with open(os.path.join(HERE, "cases", "data_dictionary.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["column", "meaning"]); w.writerows(FIELDS)
counts = {}
for r in rows:
    c = counts.setdefault(r["failure_type"], {"n": 0, "generic": 0, "physics": 0})
    c["n"] += 1; c["generic"] += r["caught_by_generic_tests"] == "yes"; c["physics"] += r["caught_by_physics_checks"] == "yes"
json.dump(counts, open(os.path.join(HERE, "cases", "summary.json"), "w"), indent=1)

# ---------------- reasoning record ----------------
files = ["codes.py", "run_pilot.py", "assumption_demo.py", "results.json", "assumption_demo.json", "cases/pilot_cases.csv", "cases/data_dictionary.csv", "cases/summary.json"]
def fileent(p, desc, kind):
    return {"@id": p, "@type": ["File", "SoftwareSourceCode"] if kind == "code" else "File", "name": os.path.basename(p), "description": desc,
            "sha256": sha(p), "encodingFormat": "text/x-python" if p.endswith(".py") else ("text/csv" if p.endswith(".csv") else "application/json")}
ASSUMED = [("D", "Lithium diffusion coefficient", "1e-14 m2/s", "assumed", "Swept 1e-16 to 1e-13 m2/s; conclusion 'at 1C, at least 90% of theoretical capacity' gives: " + A["verdict"]),
           ("R", "Particle radius", "5e-6 m", "assumed", "Not swept in the pilot"),
           ("c_max", "Maximum lithium concentration", "22806 mol/m3", "assumed (typical LFP value)", "Not swept in the pilot"),
           ("M", "Molar mass of LiFePO4", "157.82 g/mol", "sourced (formula weight)", "Checked against the published theoretical capacity, 170 mAh/g"),
           ("alpha", "Diffusivity in the heat solver", "1.0 (dimensionless)", "chosen for the test problem", "Exact solution known for any value")]
graph = [
 {"@id": "ro-crate-metadata.json", "@type": "CreativeWork", "conformsTo": {"@id": "https://w3id.org/ro/crate/1.1"}, "about": {"@id": "./"}},
 {"@id": "./", "@type": "Dataset", "name": "Reasoning record: physics-checks pilot",
  "description": "Sample reasoning record for the pilot's own runs, drafted after the Workflow Run RO-Crate profiles. It links each result to the code that made it, the inputs that were assumed, the checks that ran, the AI assistance used and who approved.",
  "license": {"@id": "https://creativecommons.org/licenses/by/4.0/"},
  "conformsTo": [{"@id": "https://w3id.org/ro/wfrun/process/0.5"}],
  "hasPart": [{"@id": p} for p in files], "mentions": [{"@id": "#run-pilot"}, {"@id": "#run-assumption"}, {"@id": "#run-cases"}]},
 {"@id": "https://w3id.org/ro/wfrun/process/0.5", "@type": "CreativeWork", "name": "Process Run Crate", "version": "0.5"},
 {"@id": "#ai-assistance", "@type": "PropertyValue", "name": "AI assistance",
  "value": "An AI assistant wrote all pilot code and both test suites at the lead's request. Model and version: [fill in]. The lead reviews and approves before publication.",
  "additionalProperty": [
    {"@type": "PropertyValue", "name": "intent", "value": "Test whether checks written from the physics catch planted physics bugs that generic tests miss; demonstrate an assumption check."},
    {"@type": "PropertyValue", "name": "linesWritten", "value": "All lines in codes.py, run_pilot.py, assumption_demo.py and make_record_and_cases.py"},
    {"@type": "PropertyValue", "name": "reasoningOutline", "value": "Three small codes with known exact answers or conservation laws; eight realistic bugs each; generic suite modelled on typical assistant-written tests; physics suite from limits, conservation, symmetry, convergence and a published value; one generic tolerance loosened once after a false alarm on correct code, disclosed in RESULTS.md."},
    {"@type": "PropertyValue", "name": "approvedBy", "value": "[Dr. Srinath Ranya, date]"},
    {"@type": "PropertyValue", "name": "redaction", "value": "None needed: no personal data or secrets in the pilot"}]},
 {"@id": "#assumed-inputs", "@type": "PropertyValue", "name": "Assumed inputs",
  "additionalProperty": [{"@type": "PropertyValue", "name": k, "description": d, "value": v, "valueReference": s, "measurementTechnique": n} for k, d, v, s, n in ASSUMED]},
 {"@id": "#run-pilot", "@type": "CreateAction", "name": "Run generic and physics suites on correct and buggy codes",
  "instrument": {"@id": "run_pilot.py"}, "object": [{"@id": "codes.py"}], "result": [{"@id": "results.json"}],
  "description": f"Generic suite caught {sum(b['generic_caught'] for b in R['bugs'])} of {len(R['bugs'])} bugs; physics suite caught {sum(b['physics_caught'] for b in R['bugs'])}; no false alarms on correct codes.",
  "additionalProperty": [{"@id": "#ai-assistance"}, {"@id": "#assumed-inputs"}]},
 {"@id": "#run-assumption", "@type": "CreateAction", "name": "Sweep the assumed diffusion coefficient",
  "instrument": {"@id": "assumption_demo.py"}, "object": [{"@id": "codes.py"}], "result": [{"@id": "assumption_demo.json"}],
  "description": "Verdict: " + A["verdict"], "additionalProperty": [{"@id": "#ai-assistance"}, {"@id": "#assumed-inputs"}]},
 {"@id": "#run-cases", "@type": "CreateAction", "name": "Write the planted bugs up in the failure-case template",
  "instrument": {"@id": "make_record_and_cases.py"}, "object": [{"@id": "results.json"}],
  "result": [{"@id": "cases/pilot_cases.csv"}, {"@id": "cases/data_dictionary.csv"}, {"@id": "cases/summary.json"}],
  "additionalProperty": [{"@id": "#ai-assistance"}]},
 fileent("codes.py", "Three small simulation codes with switchable planted bugs", "code"),
 fileent("run_pilot.py", "Generic and physics test suites and the comparison", "code"),
 fileent("assumption_demo.py", "Assumption check on the diffusion coefficient", "code"),
 fileent("results.json", "Per-bug results for both suites", "data"),
 fileent("assumption_demo.json", "Sweep results and verdict", "data"),
 fileent("cases/pilot_cases.csv", "The 24 planted bugs in the failure-case template (demonstration, not real cases)", "data"),
 fileent("cases/data_dictionary.csv", "Meaning of each column of the case dataset", "data"),
 fileent("cases/summary.json", "Counts by failure type", "data"),
]
# the script that writes this record cannot hash itself inside it; list it by name only
graph.append({"@id": "make_record_and_cases.py", "@type": ["File", "SoftwareSourceCode"], "name": "make_record_and_cases.py", "description": "Writes this record and the case dataset"})
json.dump({"@context": "https://w3id.org/ro/crate/1.1/context", "@graph": graph}, open(os.path.join(HERE, "ro-crate-metadata.json"), "w"), indent=1)
print(json.dumps(counts))
