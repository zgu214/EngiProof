"""INDEPENDENT derivation of the lateral-buckling mode constants k1..k5 (E1, gate G2).

This module does not read the published constants. It solves the governing
beam-column equation for each lateral mode and derives the constants from the
solution, so that the published table (hobbs_published.py) can be checked
against an independent calculation.

Model (the idealisation Hobbs (1984) describes; the equations below are written
out here, not transcribed):

    EI v'''' + P v'' = -mu_L w sign(v)      inside the buckle
    v = v' = v'' = 0                         where the buckle meets straight pipe

Lateral friction is rigid-plastic with constant magnitude q = mu_L w, opposing
the lateral displacement, so its sign changes where v changes sign. Inside the
buckle the axial force is P; outside it rises to P0 over slip zones where axial
friction mu_A w acts. Axial compatibility per buckle:

    Delta^2 / (EA mu_A w) + Delta L_t / EA = G,   Delta = P0 - P,   G = 1/2 int v'^2 dx

(first term: feed-in from the two slip zones; second: elastic extension over
the buckled length L_t). Writing L_t = 2 k3 L and G = c q^2 L^7 / EI^2 gives
the closed form used by the published method with k2 = c / k3^2.

Infinite mode: a periodic train of equal, alternating lobes with no slip zones,
so Delta = EA G / L per lobe (k2 = c). The lobe-junction condition v = v'' = 0
leaves the wavelength free; this derivation closes it with zero transverse
shear, v''' = 0, at the junction. That closure is a choice made here and is
recorded as an assumption in engineering/E1/SOURCE.md.

Everything is solved in dimensionless form: EI = 1, P = 1 (so the wavenumber
n = sqrt(P/EI) = 1) and q = 1. Only NumPy is used.
"""
from __future__ import annotations

import numpy as np

MODES = (1, 2, 3, 4, "inf")

# Starting points for the Newton solve, found by scanning the residual over
# (a, e) in [0.5, 8] x [1, 14] (see scan_two_segment_modes); kept here so the
# runner is deterministic and fast. They are search seeds, not results.
_SEEDS = {1: (4.5,), 2: (6.3,), "inf": (3.1,), 3: (2.9, 7.5), 4: (5.3, 8.5)}


def _row(x: float, s: int, k: int) -> tuple[np.ndarray, float]:
    """k-th derivative of v = a sin x + b cos x + c x + d - s x^2/2: coefficient row and particular part."""
    S, C = np.sin(x), np.cos(x)
    rows = ([S, C, x, 1.0], [C, -S, 1.0, 0.0], [-S, -C, 0.0, 0.0], [-C, S, 0.0, 0.0])
    part = (-s * x * x / 2.0, -s * x, -float(s), 0.0)
    return np.array(rows[k], float), part[k]


def _segments(mode, geom) -> list[tuple[float, float, int]]:
    """Half-domain segments (x0, x1, sign of v) from the symmetry/antisymmetry point x = 0."""
    if mode in (1, 2, "inf"):
        return [(0.0, float(geom[0]), +1)]
    a, e = float(geom[0]), float(geom[1])
    return [(0.0, a, +1), (a, e, -1)]


def _system(mode, geom):
    segs = _segments(mode, geom)
    ns = len(segs)
    M, f = [], []

    def add(seg, x, k, other=None):
        r = np.zeros(4 * ns)
        b, p = _row(x, segs[seg][2], k)
        r[4 * seg:4 * seg + 4] = b
        rhs = -p
        if other is not None:
            b2, p2 = _row(x, segs[other][2], k)
            r[4 * other:4 * other + 4] -= b2
            rhs += p2
        M.append(r)
        f.append(rhs)

    symmetric = mode in (1, 3, "inf")
    for k in ((1, 3) if symmetric else (0, 2)):   # v' = v''' = 0 (symmetric) or v = v'' = 0 (antisymmetric) at x = 0
        add(0, 0.0, k)
    for i in range(ns - 1):                        # sign change: v = 0 and continuity of v..v'''
        x = segs[i][1]
        add(i, x, 0)
        for k in range(4):
            add(i, x, k, other=i + 1)
    end = segs[-1][1]
    for k in ((0, 2, 3) if mode == "inf" else (0, 1, 2)):
        add(ns - 1, end, k)
    return np.array(M), np.array(f), segs


def _residual(mode, geom):
    M, f, segs = _system(mode, geom)
    n = M.shape[1]
    coef = np.linalg.solve(M[:n], f[:n])
    return M[n:] @ coef - f[n:], coef, segs


def solve_mode(mode, seed=None, tol=1e-14, max_iter=100):
    """Newton solve of the eigen-conditions in the free geometric parameters."""
    g = np.array(seed if seed is not None else _SEEDS[mode], float)
    for _ in range(max_iter):
        r, _, _ = _residual(mode, g)
        if np.max(np.abs(r)) < tol:
            break
        J = np.zeros((len(r), len(g)))
        h = 1e-7
        for j in range(len(g)):
            gp = g.copy()
            gp[j] += h
            J[:, j] = (_residual(mode, gp)[0] - r) / h
        g = g - np.linalg.solve(J, r)
    r, coef, segs = _residual(mode, g)
    return g, coef, segs, float(np.max(np.abs(r)))


def _fields(x, s, c):
    a, b, cc, d = c
    S, C = np.sin(x), np.cos(x)
    v = a * S + b * C + cc * x + d - s * x * x / 2
    v1 = a * C - b * S + cc - s * x
    v2 = -a * S - b * C - s
    return v, v1, v2


def derive_mode(mode) -> dict:
    """Derive k1..k5 (and lobe geometry) for one mode. Returns plain floats."""
    g, coef, segs, resid = solve_mode(mode)
    xg, wg = np.polynomial.legendre.leggauss(20)
    half_integral = 0.0
    vmax = v2max = 0.0
    sign_violation = 0.0
    for i, (x0, x1, s) in enumerate(segs):
        c = coef[4 * i:4 * i + 4]
        edges = np.linspace(x0, x1, 401)
        for lo, hi in zip(edges[:-1], edges[1:]):
            x = 0.5 * (hi - lo) * xg + 0.5 * (hi + lo)
            half_integral += float(np.sum(wg * 0.5 * (hi - lo) * _fields(x, s, c)[1] ** 2))
        x = np.linspace(x0, x1, 200001)
        v, _, v2 = _fields(x, s, c)
        vmax = max(vmax, float(np.max(np.abs(v))))
        v2max = max(v2max, float(np.max(np.abs(v2))))
        sign_violation = max(sign_violation, float(np.max(-s * v[1:-1])))
    e = segs[-1][1]
    main_lobe = {1: 2 * e, 2: e, "inf": 2 * e, 3: 2 * g[0], 4: g[0]}[mode]
    L = float(main_lobe)
    G = half_integral  # 1/2 * integral over the full (symmetric or antisymmetric) domain
    out = {
        "mode": "inf" if mode == "inf" else int(mode),
        "k1": L ** 2,
        "k4": vmax / L ** 4,
        "k5": v2max / L ** 2,
        "nL_over_pi": L / np.pi,
        "eigen_residual": resid,
        "friction_sign_consistent": sign_violation < 1e-9,
        "max_sign_violation": sign_violation,
    }
    if mode == "inf":
        out.update({"k2": G / L ** 7, "k3": None, "total_length_over_L": None, "side_lobe_over_L": None,
                    "closure": "v''' = 0 at lobe junctions (zero transverse shear)"})
    else:
        Lt = 2 * e
        k3 = Lt / (2 * L)
        out.update({"k2": (G / L ** 7) / k3 ** 2, "k3": k3, "total_length_over_L": Lt / L,
                    "side_lobe_over_L": (e - g[0]) / L if mode in (3, 4) else None, "closure": None})
    return {k: (float(v) if isinstance(v, (np.floating, float)) else v) for k, v in out.items()}


def derive_all() -> dict:
    return {str(m): derive_mode(m) for m in MODES}


def scan_two_segment_modes(mode, a_range=(0.5, 8.0), e_range=(1.0, 14.0), na=16, ne=27):
    """Seed search used once to find _SEEDS for modes 3 and 4 (lowest sign-consistent solution)."""
    sols = set()
    for a in np.linspace(*a_range, na):
        for e in np.linspace(*e_range, ne):
            if e <= a + 0.2:
                continue
            try:
                g, coef, segs, r = solve_mode(mode, seed=(a, e))
            except np.linalg.LinAlgError:
                continue
            if not (np.all(np.isfinite(g)) and r < 1e-10 and g[0] > 0.1 and g[1] - g[0] > 0.1):
                continue
            ok = all(np.all(s * _fields(np.linspace(x0, x1, 401)[1:-1], s, coef[4 * i:4 * i + 4])[0] > -1e-12)
                     for i, (x0, x1, s) in enumerate(segs))
            if ok:
                sols.add((round(float(g[0]), 8), round(float(g[1]), 8)))
    return sorted(sols, key=lambda t: t[1])
