"""Assumption check demo: the particle model needs a lithium diffusion coefficient D that a paper may not give.
A plausible default is 1e-14 m2/s; values reported for LFP span several orders of magnitude.
Conclusion tested: 'at 1C the particle delivers at least 90% of its theoretical capacity'."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import codes
rows = []
for D in [1e-16, 1e-15, 1e-14, 1e-13]:
    r = codes.particle(c_rate=1.0, D=D)
    frac = r["capacity_mAh_g"] / r["theoretical_mAh_g"]
    rows.append(dict(D=D, capacity_mAh_g=round(r["capacity_mAh_g"], 1), fraction=round(frac, 3), conclusion_holds=bool(frac >= 0.9)))
held = [x["conclusion_holds"] for x in rows]
verdict = "pass" if all(held) else ("fail" if not any(held) else "cannot tell: conclusion depends on the assumed D")
json.dump(dict(rows=rows, verdict=verdict), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "assumption_demo.json"), "w"), indent=1)
for x in rows: print(x)
print(verdict)
