"""Three small simulation codes used in the pilot. Each takes `bug=None` for the correct code,
or a bug label that plants one realistic physics mistake. Only numpy is needed."""
import numpy as np

# ---------------- A. 1D heat equation, explicit finite differences ----------------
def heat1d(nx=41, L=1.0, alpha=1.0, t_end=0.05, ic="sine", bug=None):
    """Solve T_t = alpha T_xx on [0, L], T=0 at both ends. Returns x, T(t_end)."""
    dx = L / nx if bug == "A4_grid_spacing" else L / (nx - 1)
    x = np.linspace(0, L, nx)
    T = np.sin(np.pi * x / L) if ic == "sine" else np.where(np.abs(x - L/2) < L/4, 1.0, 0.0)
    a = 1.0 / alpha if bug == "A7_inverse_diffusivity" else alpha
    dt = 0.4 * dx**2 / alpha
    n = int(round(t_end / dt)); dt = t_end / n
    steps = n - 1 if bug == "A5_one_step_short" else n
    for _ in range(steps):
        if bug == "A8_in_place_update":
            for i in range(1, nx - 1):
                T[i] = T[i] + a * dt / dx**2 * (T[i+1] - 2*T[i] + T[i-1])
        else:
            lap = np.zeros_like(T)
            if bug == "A1_sign_flip":
                lap[1:-1] = -(T[2:] - 2*T[1:-1] + T[:-2]) / dx**2
            elif bug == "A2_missing_square":
                lap[1:-1] = (T[2:] - 2*T[1:-1] + T[:-2]) / dx
            elif bug == "A6_one_sided_stencil":
                lap[1:-1] = (T[2:] - T[1:-1]) / dx**2
            else:
                lap[1:-1] = (T[2:] - 2*T[1:-1] + T[:-2]) / dx**2
            T = T + a * dt * lap
        if bug == "A3_wrong_boundary":
            T[0], T[-1] = T[1], T[-2]
        else:
            T[0] = T[-1] = 0.0
    return x, T

# ---------------- B. Tight-binding chain, ground state by exact diagonalisation ----------------
def chain(L=12, N=6, t=1.0, periodic=True, bug=None):
    """Spinless electrons hopping on L sites. Returns ground-state energy and site densities."""
    H = np.zeros((L, L))
    last = L - 2 if bug == "B8_missing_bond" else L - 1
    hop = 2 * t if bug == "B5_double_counted_hop" else t
    for i in range(last):
        H[i, i+1] = -hop
        if bug != "B2_missing_conjugate":
            H[i+1, i] = -hop
    if periodic and bug != "B3_missing_wrap":
        H[0, L-1] = -hop
        if bug != "B2_missing_conjugate":
            H[L-1, 0] = -hop
    if bug == "B2_missing_conjugate":
        w, v = np.linalg.eigh(H)   # eigh reads only the lower triangle by default
    else:
        w, v = np.linalg.eigh(H)
    order = np.argsort(w)[::-1] if bug == "B6_highest_states" else np.argsort(w)
    k = N + 1 if bug == "B4_one_extra_state" else N
    occ = order[:k]
    E = w[occ].sum()
    dens = (np.abs(v[:, occ]) if bug == "B7_amplitude_not_square" else np.abs(v[:, occ])**2).sum(axis=1)
    return E, dens

# ---------------- C. Lithium removal from one spherical particle at constant current ----------------
F = 96485.0
def particle(c_rate=0.1, D=1e-14, R=5e-6, c_max=22806.0, nr=15, M=157.82, bug=None):
    """Spherical LFP-like particle, initially full (c = c_max, mol/m3), delithiated at a C-rate by a
    uniform surface flux until the surface empties. Finite volumes in r. M is molar mass in g/mol.
    Returns capacity (mAh/g), lithium removed (mol), charge passed (C), profile, theoretical capacity."""
    r = np.linspace(0, R, nr + 1)
    vol_true = (4/3) * np.pi * (r[1:]**3 - r[:-1]**3)
    rc = 0.5 * (r[1:] + r[:-1])
    vol = 4*np.pi*rc**2*(r[1:]-r[:-1]) if bug == "C1_midpoint_volume" else vol_true
    area = 4*np.pi*r*R if bug == "C5_wrong_face_area" else 4*np.pi*r**2
    c = np.full(nr, c_max)
    n0 = (c*vol_true).sum()
    Mg = M/1000.0 if bug == "C8_molar_mass_units" else M
    mass_g = n0*Mg
    I = c_rate*n0*F/3600.0
    j_area = area[-1]/(4*np.pi) if bug == "C2_missing_4pi" else area[-1]
    dr = r[1]-r[0]; dt = 0.2*dr**2/D
    if bug == "C4_time_in_hours":
        dt_q = dt/3600.0
    else:
        dt_q = dt
    q = 0.0; steps = 0
    while True:
        J = np.zeros(nr+1)
        J[1:-1] = -D*(c[1:]-c[:-1])/dr
        js = I/(F*j_area)
        J[-1] = -js if bug == "C3_flux_sign" else js
        c = c - (area[1:]*J[1:]-area[:-1]*J[:-1])/vol*dt
        q += I*dt_q; steps += 1
        edge = c[0] if bug == "C6_stop_on_centre" else c[-1]
        if edge <= 0 or c.max() > 2*c_max or steps > 2_000_000:
            break
    if bug == "C7_extra_step":
        q += I*dt
    removed = n0-(c*vol_true).sum()
    return dict(capacity_mAh_g=q/3.6/mass_g, removed_mol=removed, charge_C=q, profile=c, rc=rc,
                n0=n0, theoretical_mAh_g=F/M/3.6, c_max=c_max)
