"""E1 phase 1 runner: writes every E1 result artifact from code and inputs in this folder.

    python engineering/E1/run_case.py

Outputs (engineering/E1/results/):
    hobbs_constants_comparison.json / .csv   G2: published constants vs independent derivation
    effective_force_reference_case.json      G1: fully restrained force, three routes; short-pipe profile
    hobbs_screening_reference_case.json      G2: minimum sustaining force per mode vs available compression
    summary.json                             statuses, discrepancies raised, qualification

Deterministic; no network, no randomness, no absolute paths. Verification is not
qualification: every artifact carries qualification NOT_GRANTED.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import effective_force as ef  # noqa: E402
import hobbs_derivation as hd  # noqa: E402
import hobbs_published as hp  # noqa: E402

RESULTS = HERE / "results"
QUAL = "NOT_GRANTED"
CASE_ID = "E1"
MODE_KEYS = ("1", "2", "3", "4", "inf")
CONSTANT_KEYS = ("k1", "k2", "k3", "k4", "k5")


def _text_sha256(p: Path) -> str:
    """SHA-256 of the file with line endings normalised to LF (stable across Git checkouts)."""
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def provenance() -> dict:
    files = ["run_case.py", "hobbs_derivation.py", "hobbs_published.py", "effective_force.py", "reference_case.json"]
    return {f"engineering/E1/{f}": _text_sha256(HERE / f) for f in files}


def _write_json(name: str, data: dict) -> None:
    (RESULTS / name).write_text(json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- G2: constants
def constants_comparison() -> dict:
    derived = hd.derive_all()
    rows = []
    for mode in MODE_KEYS:
        for k in CONSTANT_KEYS:
            printed = hp.PRINTED[mode][k]
            pub = hp.CONSTANTS[mode][k]
            der = derived[mode][k]
            row = {"mode": mode, "constant": k, "published_printed": printed, "published_value": pub,
                   "derived_value": der, "half_unit_of_last_printed_digit": hp.PRINTED_UNIT[mode][k] / 2}
            if der is None:
                row.update({"status": "NOT_APPLICABLE", "discrepancy": "E1-D002",
                            "note": "The infinite-mode equation has no k3 term; the printed entry is retained, not used."})
            else:
                diff = der - pub
                row["absolute_difference"] = diff
                row["relative_difference_percent"] = 100 * diff / pub
                tol = row["half_unit_of_last_printed_digit"]
                exact = tol == 0.0
                within = abs(diff) <= (1e-12 * abs(pub) if exact else tol * (1 + 1e-9))
                row["within_printed_precision"] = within
                row["status"] = "REPRODUCED" if within else "COMPARED"
                if not within:
                    row["discrepancy"] = "E1-D001"
            rows.append(row)
    counts = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    worst = max((r for r in rows if "relative_difference_percent" in r), key=lambda r: abs(r["relative_difference_percent"]))
    return {
        "schema_version": "engiproof.e1.hobbs_constants/0.1", "case_id": CASE_ID, "qualification": QUAL,
        "published": {"source": hp.SOURCE_ID, "transcribed_from": list(hp.TRANSCRIBED_FROM), "evidence_class": "PUBLISHED"},
        "derived": {"module": "engineering/E1/hobbs_derivation.py", "evidence_class": "INDEPENDENT",
                    "geometry": {m: {k: derived[m][k] for k in ("nL_over_pi", "total_length_over_L", "side_lobe_over_L",
                                                                 "eigen_residual", "friction_sign_consistent", "closure")}
                                 for m in MODE_KEYS}},
        "status_rule": "REPRODUCED when |derived - published| <= half a unit of the last printed digit (exact for 4π²); otherwise COMPARED with the residual reported.",
        "status_counts": counts,
        "largest_relative_difference": {k: worst[k] for k in ("mode", "constant", "published_printed", "derived_value", "relative_difference_percent")},
        "rows": rows,
    }


def derived_table(cmp: dict) -> dict:
    """Derived constants in the published table layout (k3 of the infinite mode is unused)."""
    out = {m: {} for m in MODE_KEYS}
    for r in cmp["rows"]:
        out[r["mode"]][r["constant"]] = r["derived_value"]
    return out


def write_constants_csv(cmp: dict) -> None:
    cols = ["mode", "constant", "published_printed", "published_value", "derived_value", "absolute_difference",
            "relative_difference_percent", "half_unit_of_last_printed_digit", "status", "discrepancy"]
    with open(RESULTS / "hobbs_constants_comparison.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in cmp["rows"]:
            w.writerow({c: (f"{r[c]:.10g}" if isinstance(r.get(c), float) else r.get(c, "")) for c in cols})


# ---------------------------------------------------------------- G1: effective force
def _v(d):
    return d["value"]


def reference_properties(case: dict) -> dict:
    p, env = case["pipe"], case["environment"]
    D, t, tc = _v(p["outer_diameter_m"]), _v(p["wall_thickness_m"]), _v(p["concrete_thickness_m"])
    a = ef.areas_m2(D, t)
    g, rho_w = _v(env["gravity_m_s2"]), _v(env["seawater_density_kg_m3"])
    A_conc = math.pi / 4 * ((D + 2 * tc) ** 2 - D ** 2)
    A_disp = math.pi / 4 * (D + 2 * tc) ** 2
    dry = _v(p["steel_density_kg_m3"]) * a["A_s"] + _v(p["concrete_density_kg_m3"]) * A_conc
    return {"D": D, "t": t, "E": _v(p["youngs_modulus_Pa"]), "nu": _v(p["poisson_ratio"]), "alpha": _v(p["thermal_expansion_per_C"]),
            **a, "EI": _v(p["youngs_modulus_Pa"]) * a["I"], "EA": _v(p["youngs_modulus_Pa"]) * a["A_s"],
            "dry_mass_kg_per_m": dry, "displaced_mass_kg_per_m": rho_w * A_disp,
            "submerged_weight_empty_N_per_m": (dry - rho_w * A_disp) * g,
            "p_e_Pa": rho_w * g * _v(env["water_depth_m"]), "g": g}


def effective_force(case: dict, props: dict) -> dict:
    H = _v(case["pipeline"]["residual_lay_tension_N"])
    T_amb = _v(case["environment"]["ambient_temperature_C"])
    length = _v(case["pipeline"]["length_m"])
    steps = []
    for st in case["load_steps"]:
        dp, dT = _v(st["internal_pressure_change_Pa"]), _v(st["temperature_C"]) - T_amb
        w = props["submerged_weight_empty_N_per_m"] + _v(st["content_density_kg_m3"]) * props["A_i"] * props["g"]
        dnv = ef.dnv_fully_restrained_N(H, dp, props["A_i"], props["nu"], props["A_s"], props["E"], props["alpha"], dT)
        lame = ef.lame_fully_restrained_N(H, props["D"], props["t"], props["E"], props["nu"], props["alpha"], dp, dT)
        thin = ef.thin_wall_fully_restrained_N(H, props["D"], props["t"], props["E"], props["nu"], props["alpha"], dp, dT)
        pressure_only_dnv = ef.dnv_fully_restrained_N(0.0, dp, props["A_i"], props["nu"], props["A_s"], props["E"], props["alpha"], 0.0)
        pressure_only_thin = ef.thin_wall_fully_restrained_N(0.0, props["D"], props["t"], props["E"], props["nu"], props["alpha"], dp, 0.0)
        by_friction = {}
        for key, mu_a in case["friction"]["axial"].items():
            by_friction[key] = {"mu_axial": mu_a,
                                "max_available_compression_N": ef.max_available_compression_N(dnv, mu_a, w, length),
                                "friction_capacity_half_length_N": mu_a * w * length / 2,
                                "reaches_full_restraint": mu_a * w * length / 2 >= -dnv}
        steps.append({
            "id": st["id"], "internal_pressure_change_Pa": dp, "temperature_change_C": dT, "submerged_weight_N_per_m": w,
            "S0_published_dnv_N": dnv, "S0_independent_lame_N": lame,
            "lame_minus_dnv_N": lame - dnv, "lame_relative_difference": (lame - dnv) / dnv if dnv else 0.0,
            "S0_thin_wall_comparison_N": thin,
            "pressure_term_thin_wall_over_exact": (pressure_only_thin / pressure_only_dnv) if pressure_only_dnv else None,
            "status": "REPRODUCED" if abs(lame - dnv) <= 1e-9 * max(1.0, abs(dnv)) else "COMPARED",
            "short_pipeline_check": by_friction,
        })
    return {
        "schema_version": "engiproof.e1.effective_force/0.1", "case_id": CASE_ID, "qualification": QUAL,
        "reference_case": "engineering/E1/reference_case.json",
        "sign_convention": "tension positive; pressures and temperatures are changes from the as-laid state",
        "routes": {"S0_published_dnv_N": "PUBLISHED (DNV form; source not in hand, see SOURCE.md)",
                   "S0_independent_lame_N": "INDEPENDENT (Lamé wall-stress integral, zero change of axial strain)",
                   "S0_thin_wall_comparison_N": "comparison only (thin-wall hoop stress shortcut)"},
        "section": {k: props[k] for k in ("A_i", "A_s", "A_e", "I", "EI", "EA", "dry_mass_kg_per_m", "displaced_mass_kg_per_m",
                                          "submerged_weight_empty_N_per_m")},
        "D_over_t": props["D"] / props["t"],
        "steps": steps,
    }


def external_pressure_term_check(case: dict, props: dict) -> dict:
    """The DNV form has no external-pressure term because p_e does not change after laying. The Lamé route
    carries p_e explicitly: a change dp_e must shift S by +(1 - 2 nu) dp_e A_e, and zero change gives the DNV value."""
    st = next(s for s in case["load_steps"] if s["id"] == "OPERATION")
    dp, dT = _v(st["internal_pressure_change_Pa"]), _v(st["temperature_C"]) - _v(case["environment"]["ambient_temperature_C"])
    base = ef.lame_fully_restrained_N(0.0, props["D"], props["t"], props["E"], props["nu"], props["alpha"], dp, dT)
    changed = ef.lame_fully_restrained_N(0.0, props["D"], props["t"], props["E"], props["nu"], props["alpha"], dp, dT, dp_e_Pa=props["p_e_Pa"])
    expected_change = (1 - 2 * props["nu"]) * props["p_e_Pa"] * props["A_e"]
    return {"S0_operation_N": base, "S0_if_external_pressure_also_changed_by_p_e_N": changed,
            "change_N": changed - base, "expected_change_(1-2nu)*dp_e*A_e_N": expected_change,
            "relative_error": (changed - base - expected_change) / expected_change}


# ---------------------------------------------------------------- G2: screening
def screening(case: dict, props: dict, ef_result: dict, derived_constants: dict) -> dict:
    op = next(s for s in ef_result["steps"] if s["id"] == "OPERATION")
    w = op["submerged_weight_N_per_m"]
    rows = []
    for ka, mu_a in case["friction"]["axial"].items():
        available = op["short_pipeline_check"][ka]["max_available_compression_N"]
        for kl, mu_l in case["friction"]["lateral"].items():
            per_mode = {}
            for m in MODE_KEYS:
                P0, L = hp.minimum_restrained_force(m, props["EI"], props["EA"], w, mu_a, mu_l)
                per_mode[m] = {"P0_min_N": P0, "L_at_min_m": L, "P_in_buckle_N": hp.buckle_force_N(m, L, props["EI"]),
                               "amplitude_at_min_m": hp.amplitude_m(m, L, props["EI"], w, mu_l),
                               "moment_at_min_Nm": hp.max_moment_Nm(m, L, w, mu_l)}
            gov = min(per_mode, key=lambda m: per_mode[m]["P0_min_N"])
            ratio = available / per_mode[gov]["P0_min_N"]
            # engineering effect of E1-D001: same published equations, independently derived constants
            eff = {m: hp.minimum_restrained_force(m, props["EI"], props["EA"], w, mu_a, mu_l, constants=derived_constants)[0]
                   for m in MODE_KEYS}
            gov_d = min(eff, key=eff.get)
            for m in MODE_KEYS:
                per_mode[m]["P0_min_with_derived_constants_N"] = eff[m]
                per_mode[m]["derived_minus_published_percent"] = 100 * (eff[m] - per_mode[m]["P0_min_N"]) / per_mode[m]["P0_min_N"]
            rows.append({"axial": ka, "lateral": kl, "mu_axial": mu_a, "mu_lateral": mu_l,
                         "available_compression_N": available, "governing_mode": gov,
                         "P0_min_governing_N": per_mode[gov]["P0_min_N"], "available_over_P0_min": ratio,
                         "screening_result": "BUCKLE_CAN_BE_SUSTAINED" if ratio >= 1 else "BELOW_HOBBS_MINIMUM",
                         "with_derived_constants": {"governing_mode": gov_d, "P0_min_governing_N": eff[gov_d],
                                                    "available_over_P0_min": available / eff[gov_d]},
                         "modes": per_mode})
    d001 = max(abs(r["modes"][m]["derived_minus_published_percent"]) for r in rows for m in MODE_KEYS)
    gov_changes = [f'{r["axial"]}/{r["lateral"]}' for r in rows if r["with_derived_constants"]["governing_mode"] != r["governing_mode"]]
    verdict_changes = [f'{r["axial"]}/{r["lateral"]}' for r in rows
                       if (r["with_derived_constants"]["available_over_P0_min"] >= 1) != (r["available_over_P0_min"] >= 1)]
    lowest = min(rows, key=lambda r: r["available_over_P0_min"])
    highest = max(rows, key=lambda r: r["available_over_P0_min"])
    return {
        "schema_version": "engiproof.e1.hobbs_screening/0.1", "case_id": CASE_ID, "qualification": QUAL,
        "load_step": "OPERATION", "method": "Hobbs (1984) published constants (hobbs_published.py); minimum of P0(L) located numerically",
        "evidence_class": "PUBLISHED method applied to a synthetic case",
        "interpretation": ("available_over_P0_min >= 1 means that, in the Hobbs idealisation, a buckle can be sustained once "
                           "triggered; it does not say that a buckle will form (that needs an imperfection or trigger) and it "
                           "is not a design check."),
        "limitations": ["Hobbs assumes a long, straight pipe with rigid-plastic friction; for a pipe that cannot reach full "
                        "restraint the slip zones are shorter than the method assumes, so the curve is indicative only.",
                        "Friction values are synthetic bounds, not DNV-RP-F114 values.",
                        "No lay imperfection, route curvature, sleeper or trigger is modelled."],
        "range": {"lowest_ratio": {k: lowest[k] for k in ("axial", "lateral", "available_over_P0_min", "governing_mode")},
                  "highest_ratio": {k: highest[k] for k in ("axial", "lateral", "available_over_P0_min", "governing_mode")}},
        "effect_of_E1_D001": {"max_abs_change_of_P0_min_percent": d001, "governing_mode_changes": gov_changes,
                              "screening_result_changes": verdict_changes,
                              "note": "Published equations evaluated with the independently derived constants instead of the printed ones."},
        "rows": rows,
    }


def main() -> int:
    RESULTS.mkdir(exist_ok=True)
    case = json.loads((HERE / "reference_case.json").read_text(encoding="utf-8"))
    props = reference_properties(case)
    cmp = constants_comparison()
    efr = effective_force(case, props)
    efr["external_pressure_term_check"] = external_pressure_term_check(case, props)
    scr = screening(case, props, efr, derived_table(cmp))
    _write_json("hobbs_constants_comparison.json", cmp)
    write_constants_csv(cmp)
    _write_json("effective_force_reference_case.json", efr)
    _write_json("hobbs_screening_reference_case.json", scr)
    summary = {
        "schema_version": "engiproof.e1.summary/0.1", "case_id": CASE_ID, "phase": "PHASE_1 (G1 effective force, G2 Hobbs)",
        "evidence_status": "CONDITIONAL", "qualification": QUAL,
        "why_conditional": ["Hobbs (1984) constants transcribed from secondary documents; primary source not checked.",
                            "DNV effective-force formula written from the standard's published form; standard not in hand.",
                            "Reference case is synthetic; no project data."],
        "constants": {"status_counts": cmp["status_counts"], "largest_relative_difference": cmp["largest_relative_difference"]},
        "effective_force": {s["id"]: {"S0_published_dnv_N": s["S0_published_dnv_N"], "status": s["status"],
                                      "thin_wall_pressure_term_ratio": s["pressure_term_thin_wall_over_exact"]} for s in efr["steps"]},
        "screening_range": scr["range"],
        "effect_of_E1_D001": scr["effect_of_E1_D001"],
        "discrepancies_raised": ["E1-D001", "E1-D002"],
        "provenance_sha256_lf": provenance(),
    }
    _write_json("summary.json", summary)
    print(json.dumps({"status": "OK", "constants": cmp["status_counts"], "screening": scr["range"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
