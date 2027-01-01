"""Pilot: do physics checks catch planted physics bugs that generic tests miss?
Three small codes (codes.py), eight planted bugs each. Two suites:
  generic  - the kind of tests an assistant typically writes: runs, finite, shape, loose bounds,
             boundary values, total particle number, deterministic, plus a snapshot test
             recorded from the code under test.
  physics  - checks written from the physics, never from the code: exact solutions, limits,
             conservation, symmetry, convergence order, metamorphic relations, a published value.
A bug counts as caught by a suite if any check in that suite fails. Results go to results.json and results.md.
"""
import json, sys, time, traceback
import numpy as np
sys.path.insert(0, __file__.rsplit('/', 1)[0])
import codes

BUGS = {
 "heat": ["A1_sign_flip", "A2_missing_square", "A3_wrong_boundary", "A4_grid_spacing",
          "A5_one_step_short", "A6_one_sided_stencil", "A7_inverse_diffusivity", "A8_in_place_update"],
 "chain": ["B1_open_instead_of_periodic", "B2_missing_conjugate", "B3_missing_wrap", "B4_one_extra_state",
           "B5_double_counted_hop", "B6_highest_states", "B7_amplitude_not_square", "B8_missing_bond"],
 "particle": ["C1_midpoint_volume", "C2_missing_4pi", "C3_flux_sign", "C4_time_in_hours",
              "C5_wrong_face_area", "C6_stop_on_centre", "C7_extra_step", "C8_molar_mass_units"],
}
DESCR = {
 "A1_sign_flip": "Sign of the diffusion term flipped",
 "A2_missing_square": "Grid spacing not squared in the second derivative",
 "A3_wrong_boundary": "Zero-flux boundary used where fixed temperature was specified",
 "A4_grid_spacing": "Grid spacing computed as L/n instead of L/(n-1)",
 "A5_one_step_short": "Time loop stops one step early",
 "A6_one_sided_stencil": "One-sided difference used for the second derivative",
 "A7_inverse_diffusivity": "Diffusivity entered as its inverse",
 "A8_in_place_update": "Array updated in place, mixing old and new values",
 "B1_open_instead_of_periodic": "Open ends used where a ring (periodic) was specified",
 "B2_missing_conjugate": "Only half the hopping matrix filled in",
 "B3_missing_wrap": "Bond closing the ring left out",
 "B4_one_extra_state": "One state too many filled",
 "B5_double_counted_hop": "Hopping counted twice",
 "B6_highest_states": "Highest-energy states filled instead of lowest",
 "B7_amplitude_not_square": "Density summed from amplitudes, not their squares",
 "B8_missing_bond": "Last bond of the chain left out",
 "C1_midpoint_volume": "Shell volumes approximated at the midpoint radius",
 "C2_missing_4pi": "Surface area missing its factor of 4 pi in the current",
 "C3_flux_sign": "Surface flux sign reversed (lithium added, not removed)",
 "C4_time_in_hours": "Charge accumulated with time in hours, not seconds",
 "C5_wrong_face_area": "Face areas scale with r instead of r squared",
 "C6_stop_on_centre": "Stop condition tests the centre, not the surface",
 "C7_extra_step": "One extra time step of charge counted after stopping",
 "C8_molar_mass_units": "Molar mass used in kg/mol where g/mol was expected",
}

def run_code(code, bug, **kw):
    if code == "heat":
        return codes.heat1d(bug=bug, **kw)
    if code == "chain":
        if bug == "B1_open_instead_of_periodic":
            return codes.chain(periodic=False, **{k: v for k, v in kw.items() if k != "periodic"})
        return codes.chain(bug=bug, **kw)
    return codes.particle(bug=bug, **kw)

# ---------------- generic suite ----------------
SNAP = {}
def snapshot(code, bug):
    """A snapshot (golden-output) test recorded from the code under test: it passes by construction."""
    key = (code, bug)
    out = run_code(code, bug)
    val = out[1] if code == "heat" else (out[0] if code == "chain" else out["capacity_mAh_g"])
    SNAP.setdefault(key, np.array(val, dtype=float))
    return np.allclose(SNAP[key], np.array(val, dtype=float))

def generic(code, bug):
    res = {}
    if code == "heat":
        x, T = run_code(code, bug)
        res["runs, finite output"] = bool(np.all(np.isfinite(T)))
        res["output shape matches grid"] = T.shape == x.shape == (41,)
        res["values within 0 and 1"] = bool(T.min() >= -1e-12 and T.max() <= 1 + 1e-12)
        res["peak lower than at start"] = bool(T.max() < 1.0)
        res["ends held at zero"] = bool(T[0] == 0 and T[-1] == 0)
        res["deterministic"] = bool(np.array_equal(T, run_code(code, bug)[1]))
    elif code == "chain":
        E, d = run_code(code, bug, N=5)
        res["runs, finite output"] = bool(np.isfinite(E) and np.all(np.isfinite(d)))
        res["ground-state energy negative"] = bool(E < 0)
        res["densities between 0 and 1"] = bool(d.min() >= -1e-12 and d.max() <= 1 + 1e-12)
        res["deterministic"] = bool(E == run_code(code, bug, N=5)[0])
    else:
        r = run_code(code, bug)
        cap = r["capacity_mAh_g"]
        res["runs, finite output"] = bool(np.isfinite(cap) and np.all(np.isfinite(r["profile"])))
        res["capacity positive"] = bool(cap > 0)
        res["capacity below 1000 mAh/g"] = bool(cap < 1000)
        res["concentrations not negative"] = bool(r["profile"].min() >= -1e-3 * r["c_max"])
        res["deterministic"] = bool(cap == run_code(code, bug)["capacity_mAh_g"])
    res["snapshot matches recorded output"] = snapshot(code, bug)
    return res

# ---------------- physics suite ----------------
def physics(code, bug):
    res = {}
    if code == "heat":
        a, t = 1.0, 0.05
        x, T = run_code(code, bug, alpha=a, t_end=t)
        exact = np.exp(-np.pi**2 * a * t) * np.sin(np.pi * x)
        res["exact solution (sine mode decay)"] = bool(np.max(np.abs(T - exact)) < 2e-3)
        errs = []
        for n in (21, 41, 81):
            xx, TT = run_code(code, bug, nx=n, alpha=a, t_end=t)
            errs.append(np.max(np.abs(TT - np.exp(-np.pi**2 * a * t) * np.sin(np.pi * xx))))
        order = np.log2(errs[1] / errs[2]) if errs[2] > 0 else 0
        res["second-order convergence"] = bool(1.7 < order < 2.3)
        xs, Ts = run_code(code, bug, ic="step")
        res["mirror symmetry for symmetric start"] = bool(np.max(np.abs(Ts - Ts[::-1])) < 1e-10)
        res["maximum principle"] = bool(Ts.max() <= 1 + 1e-12 and Ts.min() >= -1e-12)
        _, T1 = run_code(code, bug, alpha=2.0, t_end=0.025)
        _, T2 = run_code(code, bug, alpha=1.0, t_end=0.05)
        res["metamorphic: double alpha, half time"] = bool(np.max(np.abs(T1 - T2)) < 2e-3)
    elif code == "chain":
        L, N, t = 12, 5, 1.0
        E, d = run_code(code, bug, L=L, N=N, t=t)
        k = 2 * np.pi * np.arange(L) / L
        exact = np.sort(-2 * t * np.cos(k))[:N].sum()
        res["exact ring energy (closed shell)"] = bool(abs(E - exact) < 1e-10)
        res["particle number conserved"] = bool(abs(d.sum() - N) < 1e-10)
        res["translation symmetry: uniform density"] = bool(np.max(np.abs(d - N / L)) < 1e-10)
        E2, _ = run_code(code, bug, L=L, N=N, t=2 * t)
        res["metamorphic: double hopping doubles energy"] = bool(abs(E2 - 2 * E) < 1e-10)
        Es, _ = run_code(code, bug, L=2, N=1, t=t, periodic=False) if bug != "B1_open_instead_of_periodic" else run_code(code, bug, L=2, N=1, t=t)
        res["exact two-site answer (-t)"] = bool(abs(Es + t) < 1e-12)
        Eh, _ = run_code(code, bug, L=L, N=L - N, t=t)
        res["particle-hole relation E(N)=E(L-N) on bipartite ring"] = bool(abs(Eh - E) < 1e-10)
    else:
        r = run_code(code, bug)
        F = 96485.0
        res["lithium conserved: moles removed x F = charge"] = bool(abs(r["removed_mol"] * F / r["charge_C"] - 1) < 1e-6)
        res["capacity not above theoretical"] = bool(r["capacity_mAh_g"] <= r["theoretical_mAh_g"] * (1 + 1e-9))
        res["published value: LFP theoretical capacity 170 mAh/g within 1%"] = bool(abs(r["theoretical_mAh_g"] - 170) / 170 < 0.01 and abs(r["capacity_mAh_g"] / 170 - 1) < 0.05)
        lo = run_code(code, bug, c_rate=0.02)
        res["low-rate limit: capacity within 1% of theoretical"] = bool(abs(lo["capacity_mAh_g"] / lo["theoretical_mAh_g"] - 1) < 0.01)
        hi = run_code(code, bug, c_rate=2.0)
        res["capacity falls as current rises"] = bool(hi["capacity_mAh_g"] <= r["capacity_mAh_g"] + 1e-9)
        p = r["profile"]
        res["profile rises towards the centre during delithiation"] = bool(np.all(np.diff(p) <= 1e-9 * r["c_max"]))
        fine = run_code(code, bug, nr=30)
        res["grid convergence: 15 vs 30 shells within 1%"] = bool(abs(fine["capacity_mAh_g"] / r["capacity_mAh_g"] - 1) < 0.01)
    return res

def safe(fn, code, bug):
    try:
        return fn(code, bug), None
    except Exception as e:
        return None, f"{type(e).__name__}: {e}"

def main():
    out = {"correct": {}, "bugs": []}
    for code in BUGS:
        g, ge = safe(generic, code, None); p, pe = safe(physics, code, None)
        out["correct"][code] = {"generic": g, "physics": p, "errors": [ge, pe]}
    for code, bugs in BUGS.items():
        for b in bugs:
            t0 = time.time()
            g, ge = safe(generic, code, b); p, pe = safe(physics, code, b)
            g_fail = ["crashed: " + ge] if ge else [k for k, v in g.items() if not v]
            p_fail = ["crashed: " + pe] if pe else [k for k, v in p.items() if not v]
            out["bugs"].append(dict(code=code, bug=b, description=DESCR[b], generic_failed=g_fail, physics_failed=p_fail,
                                    generic_caught=bool(g_fail), physics_caught=bool(p_fail), seconds=round(time.time() - t0, 1)))
            print(code, b, len(g_fail), len(p_fail), flush=True)
    import os; json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json"), "w"), indent=1, default=str)

if __name__ == "__main__":
    main()
