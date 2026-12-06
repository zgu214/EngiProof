"""Second INDEPENDENT route for the Hobbs mode constants of modes 1-4 (E1 phase-1 review).

hobbs_derivation.py assembles the piecewise closed-form solution into one linear system.
This module uses a different method: initial-value shooting from the buckle centre with
fourth-order Runge-Kutta, zero-crossing refinement by bisection, and Newton iteration on
the three end conditions v = v' = v'' = 0. It shares no code with hobbs_derivation.py and
does not read the published constants.

Dimensionless: EI = 1, P = 1 (wavenumber 1), q = mu_L w = 1, so

    v'''' = -v'' - sign(v)

Centre conditions: symmetric modes (1, 3) v' = v''' = 0; antisymmetric modes (2, 4)
v = v'' = 0. Unknowns: the two free centre values and the half length x_e.

Length conventions (L in k1 = P L^2 / EI), chosen to match the printed table layout:
mode 1: L = whole buckle; mode 2: L = one lobe; mode 3: L = central lobe;
mode 4: L = one of the two central lobes. k3 = (total length) / (2 L).

The infinite mode is not checked here: it needs a closure choice (see SOURCE.md).
NumPy only.
"""
from __future__ import annotations

import numpy as np

# Newton starting points (a, b, x_e). They were found by random multistart searches
# over wide ranges and are kept so the check is deterministic. They are search seeds,
# not results: Newton converges from them to residuals below 1e-12.
SEEDS = {
    1: (True, (-15.6987, 5.6033, 4.4934)),
    2: (False, (-6.2832, 3.1416, 6.2832)),
    3: (True, (11.9318, -4.8850, 7.5510)),
    4: (False, (6.0920, -3.0460, 8.5387)),
}


def _f(y, s):
    return np.array([y[1], y[2], y[3], -y[2] - s])


def _rk4(y, s, h):
    k1 = _f(y, s)
    k2 = _f(y + h / 2 * k1, s)
    k3 = _f(y + h / 2 * k2, s)
    k4 = _f(y + h * k3, s)
    return y + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)


def _y0(u, sym):
    return [u[0], 0.0, u[1], 0.0] if sym else [0.0, u[0], 0.0, u[1]]


def shoot(y0, xe, h):
    """Integrate from x = 0 to x = xe. Returns end state, interior zeros, max|v|, max|v''|, int v'^2."""
    n = max(int(np.ceil(xe / h)), 1)
    h = xe / n
    y = np.array(y0, float)
    s = np.sign(y[0]) if y[0] != 0 else np.sign(y[1])
    x, zeros, vmax, mmax, g = 0.0, [], abs(y[0]), abs(y[2]), 0.0
    for _ in range(n):
        yn = _rk4(y, s, h)
        if yn[0] != 0 and np.sign(yn[0]) == -s:
            lo, hi = 0.0, h
            for _ in range(60):
                mid = (lo + hi) / 2
                if np.sign(_rk4(y, s, mid)[0]) == s:
                    lo = mid
                else:
                    hi = mid
            yc = _rk4(y, s, hi)
            ym = _rk4(y, s, hi / 2)
            g += hi / 6 * (y[1] ** 2 + 4 * ym[1] ** 2 + yc[1] ** 2)
            zeros.append(x + hi)
            s = -s
            ym = _rk4(yc, s, (h - hi) / 2)
            yn = _rk4(yc, s, h - hi)
            g += (h - hi) / 6 * (yc[1] ** 2 + 4 * ym[1] ** 2 + yn[1] ** 2)
        else:
            ym = _rk4(y, s, h / 2)
            g += h / 6 * (y[1] ** 2 + 4 * ym[1] ** 2 + yn[1] ** 2)
        y = yn
        x += h
        vmax = max(vmax, abs(y[0]))
        mmax = max(mmax, abs(y[2]))
    return y, [z for z in zeros if z < xe - 1e-6], vmax, mmax, g


def solve(mode, h=1e-3, tol=1e-12, max_iter=40):
    sym, u = SEEDS[mode]
    u = np.array(u, float)

    def res(u):
        return shoot(_y0(u, sym), u[2], h)[0][:3]

    for _ in range(max_iter):
        r = res(u)
        if np.max(np.abs(r)) < tol:
            break
        jac = np.zeros((3, 3))
        for j in range(3):
            du = np.zeros(3)
            du[j] = 1e-6 * max(1.0, abs(u[j]))
            jac[:, j] = (res(u + du) - r) / du[j]
        u = u - np.linalg.solve(jac, r)
    else:
        raise RuntimeError(f"mode {mode}: Newton did not converge")
    return sym, u


def constants(mode, h=1e-3) -> dict:
    sym, u = solve(mode, h)
    _, zeros, vmax, mmax, half_int = shoot(_y0(u, sym), u[2], h)
    expected_zeros = {1: 0, 2: 0, 3: 1, 4: 1}[mode]
    if len(zeros) != expected_zeros:
        raise RuntimeError(f"mode {mode}: found {len(zeros)} lobe junctions, expected {expected_zeros}")
    xe = float(u[2])
    length = {1: 2 * xe, 2: xe, 3: 2 * zeros[0] if zeros else None, 4: zeros[0] if zeros else None}[mode]
    k3 = (2 * xe) / (2 * length)
    c = half_int / length ** 7  # G = 1/2 int over whole buckle = int over half domain
    return {
        "mode": mode,
        "k1": length ** 2,
        "k2": c / k3 ** 2,
        "k3": k3,
        "k4": vmax / length ** 4,
        "k5": mmax / length ** 2,
        "half_length": xe,
        "lobe_junctions": zeros,
        "step": h,
    }


if __name__ == "__main__":
    for m in (1, 2, 3, 4):
        print(constants(m))
