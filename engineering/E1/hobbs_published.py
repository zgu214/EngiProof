"""PUBLISHED lateral-buckling method of Hobbs (1984) (E1, gate G2).

Constants and equation structure are transcribed, not derived. The primary
source (Hobbs 1984) is not in hand in this repository; the table below was
transcribed from two open secondary documents that reproduce it (see
engineering/E1/SOURCE.md). The printed strings are kept exactly; the numeric
values are their direct reading. Nothing here is corrected or rounded.

Notation (SI units throughout):
    EI     bending stiffness [N m^2]      EA   axial stiffness [N]
    w      submerged weight [N/m]         mu_A, mu_L  axial / lateral friction coefficients
    L      buckle length of the main lobe [m]
    P      axial compressive force inside the buckle [N]
    P0     compressive force far from the buckle (the force that sustains the buckle) [N]

Modes 1-4:
    P    = k1 EI / L^2
    P0   = P + k3 mu_A w L [ (1 + k2 EA mu_L^2 w L^5 / (mu_A EI^2))^0.5 - 1 ]
    ymax = k4 mu_L w L^4 / EI
    Mmax = k5 mu_L w L^2
Infinite mode:
    P    = k1 EI / L^2
    P0   = P + k2 EA (mu_L w)^2 L^6 / EI^2
    ymax, Mmax as above.
"""
from __future__ import annotations

import math

SOURCE_ID = "HOBBS-1984"
TRANSCRIBED_FROM = ("SEC-TECNICO-THESIS", "SEC-KHAIR-2015")

# Printed values exactly as they appear in the secondary documents (identical in both for modes 1-4;
# the infinite mode appears in SEC-TECNICO-THESIS only).
PRINTED = {
    "1":   {"k1": "80.76", "k2": "6.391 x 10^-5", "k3": "0.500", "k4": "2.407 x 10^-3", "k5": "0.06938"},
    "2":   {"k1": "4π²",   "k2": "1.743 x 10^-4", "k3": "1.000", "k4": "5.532 x 10^-3", "k5": "0.1088"},
    "3":   {"k1": "34.06", "k2": "1.668 x 10^-4", "k3": "1.294", "k4": "1.032 x 10^-2", "k5": "0.1434"},
    "4":   {"k1": "28.20", "k2": "2.144 x 10^-4", "k3": "1.608", "k4": "1.047 x 10^-2", "k5": "0.1483"},
    "inf": {"k1": "4π²",   "k2": "4.705 x 10^-5", "k3": "4.705 x 10^-5", "k4": "4.4495 x 10^-3", "k5": "0.05066"},
}
# SEC-KHAIR-2015 prints k3 for modes 1 and 2 as "0.5" and "1.0"; the value is the same.
# The infinite-mode k3 entry is printed in SEC-TECNICO-THESIS but the infinite-mode equation has
# no k3 term; it is retained as printed and recorded as discrepancy E1-D002, not used.


def _parse(s: str) -> float:
    if s == "4π²":
        return 4 * math.pi ** 2
    if " x 10^" in s:
        m, e = s.split(" x 10^")
        return float(m) * 10.0 ** int(e)
    return float(s)


def _last_digit_unit(s: str) -> float:
    """Half of this is the rounding tolerance implied by the printed value (0 for the exact 4π²)."""
    if s == "4π²":
        return 0.0
    mant, exp = (s.split(" x 10^") + ["0"])[:2]
    dec = len(mant.split(".")[1]) if "." in mant else 0
    return 10.0 ** (-dec) * 10.0 ** int(exp)


CONSTANTS = {mode: {k: _parse(v) for k, v in row.items()} for mode, row in PRINTED.items()}
PRINTED_UNIT = {mode: {k: _last_digit_unit(v) for k, v in row.items()} for mode, row in PRINTED.items()}


def _k(mode, constants=None) -> dict:
    """Published constants for a mode; ``constants`` substitutes another table (used only to measure
    the engineering effect of a constants discrepancy, never as published evidence)."""
    key = str(mode)
    table = CONSTANTS if constants is None else constants
    if key not in table:
        raise KeyError(f"Hobbs mode must be one of 1, 2, 3, 4, 'inf'; got {mode!r}")
    return table[key]


def buckle_force_N(mode, L_m: float, EI_Nm2: float, constants=None) -> float:
    """P = k1 EI / L^2."""
    return _k(mode, constants)["k1"] * EI_Nm2 / L_m ** 2


def restrained_force_N(mode, L_m: float, EI_Nm2: float, EA_N: float, w_N_per_m: float, mu_axial: float, mu_lateral: float,
                       constants=None) -> float:
    """P0 for buckle length L (modes 1-4 and 'inf')."""
    k = _k(mode, constants)
    P = buckle_force_N(mode, L_m, EI_Nm2, constants)
    if str(mode) == "inf":
        return P + k["k2"] * EA_N * (mu_lateral * w_N_per_m) ** 2 * L_m ** 6 / EI_Nm2 ** 2
    root = math.sqrt(1.0 + k["k2"] * EA_N * mu_lateral ** 2 * w_N_per_m * L_m ** 5 / (mu_axial * EI_Nm2 ** 2))
    return P + k["k3"] * mu_axial * w_N_per_m * L_m * (root - 1.0)


def restrained_force_slope(mode, L_m: float, EI_Nm2: float, EA_N: float, w_N_per_m: float, mu_axial: float,
                           mu_lateral: float, constants=None) -> float:
    """dP0/dL of restrained_force_N, analytic (numerics for locating the minimum, not transcription)."""
    k = _k(mode, constants)
    dP = -2.0 * k["k1"] * EI_Nm2 / L_m ** 3
    if str(mode) == "inf":
        return dP + 6.0 * k["k2"] * EA_N * (mu_lateral * w_N_per_m) ** 2 * L_m ** 5 / EI_Nm2 ** 2
    B = k["k2"] * EA_N * mu_lateral ** 2 * w_N_per_m / (mu_axial * EI_Nm2 ** 2)
    root = math.sqrt(1.0 + B * L_m ** 5)
    return dP + k["k3"] * mu_axial * w_N_per_m * ((root - 1.0) + L_m * 5.0 * B * L_m ** 4 / (2.0 * root))


def amplitude_m(mode, L_m: float, EI_Nm2: float, w_N_per_m: float, mu_lateral: float, constants=None) -> float:
    return _k(mode, constants)["k4"] * mu_lateral * w_N_per_m * L_m ** 4 / EI_Nm2


def max_moment_Nm(mode, L_m: float, w_N_per_m: float, mu_lateral: float, constants=None) -> float:
    return _k(mode, constants)["k5"] * mu_lateral * w_N_per_m * L_m ** 2


def minimum_restrained_force(mode, EI_Nm2, EA_N, w_N_per_m, mu_axial, mu_lateral, L_lo=5.0, L_hi=1000.0, n=4000, constants=None):
    """Minimum of P0(L) on a log grid refined by golden-section search: the lowest force that sustains a buckle.

    Returns (P0_min [N], L_at_min [m]). The published method defines the curve; locating its
    minimum is ordinary numerics, not part of the transcription.
    """
    f = lambda L: restrained_force_N(mode, L, EI_Nm2, EA_N, w_N_per_m, mu_axial, mu_lateral, constants)
    grid = [L_lo * (L_hi / L_lo) ** (i / (n - 1)) for i in range(n)]
    vals = [f(L) for L in grid]
    i = min(range(n), key=vals.__getitem__)
    if i in (0, n - 1):
        raise ValueError("P0(L) minimum lies on the search boundary; widen L_lo/L_hi")
    a, b = grid[i - 1], grid[i + 1]
    g = (math.sqrt(5) - 1) / 2
    c, d = b - g * (b - a), a + g * (b - a)
    for _ in range(200):
        if f(c) < f(d):
            b = d
        else:
            a = c
        c, d = b - g * (b - a), a + g * (b - a)
    # The location of a flat minimum is ill-conditioned when found from f alone (golden section
    # fixes L only to ~1e-5 relative, which differs across platforms). Refine it as the root of
    # the analytic slope dP0/dL, which is well conditioned, by bisection inside the bracket.
    s = lambda L: restrained_force_slope(mode, L, EI_Nm2, EA_N, w_N_per_m, mu_axial, mu_lateral, constants)
    a, b = grid[i - 1], grid[i + 1]
    if not (s(a) < 0.0 < s(b)):
        raise ValueError("P0(L) slope does not change sign across the grid bracket")
    for _ in range(200):
        m = 0.5 * (a + b)
        if m in (a, b):
            break
        if s(m) < 0.0:
            a = m
        else:
            b = m
    L = 0.5 * (a + b)
    return f(L), L
