"""Effective axial force of a pipe on the seabed (E1, gate G1).

Three routes, kept separate:

* dnv_fully_restrained_N             PUBLISHED  the fully restrained effective axial force
                                                 S0 = H - dp_i A_i (1 - 2 nu) - A_s E alpha dT
                                                 (DNV-RP-F110 / DNV-ST-F101 form; source not in hand)
* lame_fully_restrained_N            INDEPENDENT thick-wall (Lamé) stresses integrated over the wall
                                                 with zero change of axial strain; no DNV formula used
* thin_wall_fully_restrained_N       comparison  the same derivation with the thin-wall hoop stress
                                                 p_i (D - t) / (2 t); kept to quantify the error of that
                                                 shortcut for a thick pipe, not as evidence

and one INDEPENDENT force profile for a pipe too short to reach full restraint:

* friction_limited_profile_N         S(x) = max(S0, -mu_A w (L/2 - |x|)) for a straight pipe with free ends,
                                                 axial friction mu_A w, no buckle.

Sign convention: tension positive, compression negative. Pressures are changes
relative to the as-laid state; the external pressure is unchanged after laying
unless a change is passed explicitly.
"""
from __future__ import annotations

import math

import numpy as np


def areas_m2(D_m: float, t_m: float) -> dict:
    Di = D_m - 2 * t_m
    return {"A_i": math.pi / 4 * Di ** 2, "A_e": math.pi / 4 * D_m ** 2, "A_s": math.pi / 4 * (D_m ** 2 - Di ** 2),
            "I": math.pi / 64 * (D_m ** 4 - Di ** 4)}


def dnv_fully_restrained_N(H_N, dp_i_Pa, A_i_m2, nu, A_s_m2, E_Pa, alpha_per_C, dT_C) -> float:
    """PUBLISHED: S0 = H - dp_i A_i (1 - 2 nu) - A_s E alpha dT."""
    return H_N - dp_i_Pa * A_i_m2 * (1 - 2 * nu) - A_s_m2 * E_Pa * alpha_per_C * dT_C


def _lame_axial_force_change_N(D_m, t_m, E_Pa, nu, alpha_per_C, dp_i_Pa, dp_e_Pa, dT_C, n_gauss=16):
    """Change of true wall force for zero change of axial strain, from Lamé stresses integrated over the wall."""
    ri, re = D_m / 2 - t_m, D_m / 2
    xg, wg = np.polynomial.legendre.leggauss(n_gauss)
    r = 0.5 * (re - ri) * xg + 0.5 * (re + ri)
    w = 0.5 * (re - ri) * wg
    k = (dp_i_Pa * ri ** 2 - dp_e_Pa * re ** 2) / (re ** 2 - ri ** 2)
    m = (dp_i_Pa - dp_e_Pa) * ri ** 2 * re ** 2 / (re ** 2 - ri ** 2)
    sig_r = k - m / r ** 2
    sig_h = k + m / r ** 2
    # generalised plane strain, eps_z change = 0: sig_z = nu (sig_r + sig_h) - E alpha dT
    sig_z = nu * (sig_r + sig_h) - E_Pa * alpha_per_C * dT_C
    return float(np.sum(w * sig_z * 2 * math.pi * r))


def lame_fully_restrained_N(H_N, D_m, t_m, E_Pa, nu, alpha_per_C, dp_i_Pa, dT_C, dp_e_Pa=0.0) -> float:
    """INDEPENDENT: S = H + dN - dp_i A_i + dp_e A_e with dN from the Lamé wall-stress integral."""
    a = areas_m2(D_m, t_m)
    dN = _lame_axial_force_change_N(D_m, t_m, E_Pa, nu, alpha_per_C, dp_i_Pa, dp_e_Pa, dT_C)
    return H_N + dN - dp_i_Pa * a["A_i"] + dp_e_Pa * a["A_e"]


def thin_wall_fully_restrained_N(H_N, D_m, t_m, E_Pa, nu, alpha_per_C, dp_i_Pa, dT_C) -> float:
    """Comparison only: hoop stress dp_i (D - t)/(2t) on a thin wall of mean diameter D - t, radial stress ignored."""
    a = areas_m2(D_m, t_m)
    sig_h = dp_i_Pa * (D_m - t_m) / (2 * t_m)
    A_thin = math.pi * (D_m - t_m) * t_m
    dN = (nu * sig_h - E_Pa * alpha_per_C * dT_C) * A_thin
    return H_N + dN - dp_i_Pa * a["A_i"]


def friction_limited_profile_N(S0_N: float, mu_axial: float, w_N_per_m: float, length_m: float, x_m):
    """INDEPENDENT: effective force along a straight pipe with free ends (S = 0 at the ends) and no buckle.

    Axial friction mu_A w builds compression inwards from each end until it meets the fully restrained
    value S0; x is measured from mid-length.
    """
    x = np.asarray(x_m, float)
    ramp = -mu_axial * w_N_per_m * (length_m / 2 - np.abs(x))
    return np.maximum(S0_N, ramp) if S0_N < 0 else np.minimum(S0_N, -ramp)


def max_available_compression_N(S0_N: float, mu_axial: float, w_N_per_m: float, length_m: float) -> float:
    """Largest compressive effective force the pipe can carry without buckling, as a positive number."""
    return float(min(-S0_N, mu_axial * w_N_per_m * length_m / 2)) if S0_N < 0 else 0.0
