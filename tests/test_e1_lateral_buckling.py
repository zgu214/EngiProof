"""E1 lateral buckling, phase 1 (G1 effective force, G2 Hobbs)."""
import importlib.util
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
E1 = ROOT / "engineering" / "E1"
sys.path.insert(0, str(ROOT / "src"))


def _load(name):
    spec = importlib.util.spec_from_file_location(f"e1_{name}", E1 / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


hd = _load("hobbs_derivation")
hp = _load("hobbs_published")
ef = _load("effective_force")
MANIFEST = json.loads((E1 / "case.json").read_text(encoding="utf-8"))


class HobbsDerivationTests(unittest.TestCase):
    """The INDEPENDENT derivation, checked against closed forms that do not use the published table."""

    @classmethod
    def setUpClass(cls):
        cls.d = hd.derive_all()

    def test_mode1_wavenumber_is_first_root_of_tan_z_equals_z(self):
        z = self.d["1"]["nL_over_pi"] * math.pi / 2
        self.assertAlmostEqual(math.tan(z), z, places=9)
        self.assertAlmostEqual(z, 4.493409457909064, places=12)

    def test_mode1_k2_matches_closed_form_integral(self):
        e = 4.493409457909064
        A = -1 / math.cos(e)
        G = A * A * (e / 2 - math.sin(2 * e) / 4) + 2 * A * (math.sin(e) - e * math.cos(e)) + e ** 3 / 3
        self.assertAlmostEqual(self.d["1"]["k2"], 4 * G / (2 * e) ** 7, delta=1e-12)

    def test_mode2_and_infinite_mode_have_nL_equal_2pi(self):
        for m in ("2", "inf"):
            self.assertAlmostEqual(self.d[m]["nL_over_pi"], 2.0, places=10)
            self.assertAlmostEqual(self.d[m]["k1"], 4 * math.pi ** 2, places=9)

    def test_infinite_mode_amplitude_closed_form(self):
        # lobe length L, nL = 2 pi: v(0) = q L^4 / EI * (2/(2 pi)^4 + 1/(32 pi^2))
        self.assertAlmostEqual(self.d["inf"]["k4"], 2 / (2 * math.pi) ** 4 + 1 / (32 * math.pi ** 2), places=12)

    def test_every_mode_solves_its_eigen_conditions_with_consistent_friction(self):
        for m, r in self.d.items():
            self.assertLess(r["eigen_residual"], 1e-12, m)
            self.assertTrue(r["friction_sign_consistent"], m)

    def test_seeds_give_the_lowest_two_segment_solutions(self):
        for m in (3, 4):
            lowest = hd.scan_two_segment_modes(m, na=8, ne=14)[0]
            g, _, _, _ = hd.solve_mode(m)
            self.assertAlmostEqual(g[1], lowest[1], places=6, msg=f"mode {m}")

    def test_mode3_and_mode4_lobe_geometry(self):
        self.assertAlmostEqual(self.d["3"]["total_length_over_L"], 2 * self.d["3"]["k3"], places=12)
        self.assertAlmostEqual(self.d["4"]["total_length_over_L"], 2 * self.d["4"]["k3"], places=12)
        self.assertAlmostEqual(self.d["3"]["side_lobe_over_L"], 0.79373753, places=7)
        self.assertAlmostEqual(self.d["4"]["side_lobe_over_L"], 0.60904910, places=7)


class HobbsPublishedTests(unittest.TestCase):
    def test_printed_values_are_kept_exactly(self):
        self.assertEqual(hp.PRINTED["4"]["k5"], "0.1483")
        self.assertEqual(hp.PRINTED["1"]["k2"], "6.391 x 10^-5")
        self.assertEqual(hp.PRINTED["inf"]["k3"], "4.705 x 10^-5")
        self.assertAlmostEqual(hp.CONSTANTS["2"]["k1"], 4 * math.pi ** 2, places=12)
        self.assertAlmostEqual(hp.CONSTANTS["3"]["k4"], 1.032e-2, places=15)

    def test_published_tools_never_use_derived_constants_by_default(self):
        derived = {m: {k: 1.0 for k in ("k1", "k2", "k3", "k4", "k5")} for m in hp.PRINTED}
        a = hp.restrained_force_N(1, 60.0, 3e7, 4e9, 1400.0, 0.5, 0.7)
        b = hp.restrained_force_N(1, 60.0, 3e7, 4e9, 1400.0, 0.5, 0.7, constants=derived)
        self.assertNotEqual(a, b)
        self.assertEqual(a, hp.restrained_force_N(1, 60.0, 3e7, 4e9, 1400.0, 0.5, 0.7))

    def test_restrained_force_exceeds_buckle_force(self):
        for m in ("1", "2", "3", "4", "inf"):
            P = hp.buckle_force_N(m, 50.0, 3e7)
            self.assertGreater(hp.restrained_force_N(m, 50.0, 3e7, 4e9, 1400.0, 0.5, 0.7), P)

    def test_minimum_is_interior_and_a_minimum(self):
        P0, L = hp.minimum_restrained_force(1, 3.17e7, 4.09e9, 1396.0, 0.5, 0.7)
        for dL in (-0.5, 0.5):
            self.assertGreater(hp.restrained_force_N(1, L + dL, 3.17e7, 4.09e9, 1396.0, 0.5, 0.7), P0)

    def test_unknown_mode_is_rejected(self):
        with self.assertRaises(KeyError):
            hp.buckle_force_N(5, 10.0, 1.0)


class EffectiveForceTests(unittest.TestCase):
    D, t, E, nu, a = 0.2731, 0.0254, 207e9, 0.3, 1.17e-5

    def test_lame_equals_dnv_for_thick_wall(self):
        A = ef.areas_m2(self.D, self.t)
        for dp, dT in ((250e5, 0.0), (200e5, 116.0), (0.0, 50.0)):
            dnv = ef.dnv_fully_restrained_N(0.0, dp, A["A_i"], self.nu, A["A_s"], self.E, self.a, dT)
            lame = ef.lame_fully_restrained_N(0.0, self.D, self.t, self.E, self.nu, self.a, dp, dT)
            self.assertAlmostEqual(lame, dnv, delta=1e-9 * max(1.0, abs(dnv)))

    def test_hydrotest_force_value(self):
        A = ef.areas_m2(self.D, self.t)
        self.assertAlmostEqual(ef.dnv_fully_restrained_N(0.0, 250e5, A["A_i"], self.nu, A["A_s"], self.E, self.a, 0.0),
                               -0.4 * 250e5 * math.pi / 4 * (self.D - 2 * self.t) ** 2, places=6)

    def test_thin_wall_shortcut_underestimates_pressure_compression(self):
        exact = ef.lame_fully_restrained_N(0.0, self.D, self.t, self.E, self.nu, self.a, 250e5, 0.0)
        thin = ef.thin_wall_fully_restrained_N(0.0, self.D, self.t, self.E, self.nu, self.a, 250e5, 0.0)
        self.assertAlmostEqual(thin / exact, 0.6376369485255, places=10)

    def test_external_pressure_change_enters_with_1_minus_2nu(self):
        A = ef.areas_m2(self.D, self.t)
        base = ef.lame_fully_restrained_N(0.0, self.D, self.t, self.E, self.nu, self.a, 200e5, 100.0)
        shifted = ef.lame_fully_restrained_N(0.0, self.D, self.t, self.E, self.nu, self.a, 200e5, 100.0, dp_e_Pa=26e5)
        self.assertAlmostEqual(shifted - base, (1 - 2 * self.nu) * 26e5 * A["A_e"], delta=1e-6)

    def test_friction_limited_profile(self):
        x = [-2100.0, 0.0, 2100.0, 1000.0]
        s = ef.friction_limited_profile_N(-5.8e6, 0.5, 1400.0, 4200.0, x)
        self.assertEqual(float(s[0]), 0.0)
        self.assertAlmostEqual(float(s[1]), -0.5 * 1400.0 * 2100.0, places=6)
        self.assertAlmostEqual(float(s[3]), -0.5 * 1400.0 * 1100.0, places=6)
        self.assertEqual(ef.max_available_compression_N(-1e5, 0.5, 1400.0, 4200.0), 1e5)


class CaseEvidenceTests(unittest.TestCase):
    def _json(self, name):
        return json.loads((E1 / "results" / name).read_text(encoding="utf-8"))

    def test_manifest_boundaries(self):
        self.assertEqual(MANIFEST["qualification"], "NOT_GRANTED")
        self.assertEqual(MANIFEST["evidence_status"], "CONDITIONAL")
        self.assertFalse(MANIFEST["registered_in_framework"])
        classes = {t["evidence_class"] for t in MANIFEST["tools"]}
        self.assertEqual(classes, {"PUBLISHED", "INDEPENDENT"})
        for rel in [MANIFEST["runner"], MANIFEST["source_contract"], *MANIFEST["result_files"], *MANIFEST["inputs"]]:
            self.assertTrue((ROOT / rel).is_file(), rel)

    def test_every_result_is_not_qualified(self):
        for rel in MANIFEST["result_files"]:
            if rel.endswith(".json"):
                self.assertEqual(json.loads((ROOT / rel).read_text(encoding="utf-8"))["qualification"], "NOT_GRANTED", rel)

    def test_constants_statuses_match_manifest(self):
        c = self._json("hobbs_constants_comparison.json")
        self.assertEqual(c["status_counts"], {"REPRODUCED": 15, "COMPARED": 9, "NOT_APPLICABLE": 1})
        m = next(x for x in MANIFEST["comparisons"] if x["id"] == "E1-C001")["metrics"]
        self.assertEqual((m["reproduced_within_printed_precision"], m["compared_beyond_printed_precision"]), (15, 9))
        flagged = {(r["mode"], r["constant"]) for r in c["rows"] if r.get("discrepancy") == "E1-D001"}
        self.assertEqual(flagged, {("1", "k2"), ("3", "k1"), ("3", "k2"), ("3", "k4"),
                                   ("4", "k1"), ("4", "k2"), ("4", "k3"), ("4", "k4"), ("4", "k5")})

    def test_published_values_in_results_are_the_printed_ones(self):
        c = self._json("hobbs_constants_comparison.json")
        for r in c["rows"]:
            self.assertEqual(r["published_printed"], hp.PRINTED[r["mode"]][r["constant"]])

    def test_discrepancies_are_open_and_proposed_only(self):
        for d in MANIFEST["discrepancies"]:
            self.assertEqual(d["status"], "OPEN")
            self.assertIn("PROPOSED", d["proposed_taxonomy"]["review"])
            self.assertNotIn("taxonomy", d)  # an approved label needs human review

    def test_no_absolute_paths_in_results(self):
        for rel in MANIFEST["result_files"]:
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertNotIn(str(ROOT), text)
            self.assertNotRegex(text, r"[A-Za-z]:\\\\")

    def test_runner_reproduces_frozen_results_without_writing_them(self):
        from engiproof.isolation import reproduce_against_frozen, sandbox
        manifest = {"paper_id": "E1", "runner": MANIFEST["runner"], "result_files": MANIFEST["result_files"],
                    "verification_tolerance": MANIFEST["verification_tolerance"]}
        before = {rel: (ROOT / rel).read_bytes() for rel in MANIFEST["result_files"]}
        with sandbox(ROOT) as box:
            rep = reproduce_against_frozen(ROOT, manifest, box)
        self.assertEqual(rep["status"], "PASS", json.dumps(rep, indent=1)[:3000])
        self.assertEqual(rep["material_artifacts"], 0)
        self.assertEqual(before, {rel: (ROOT / rel).read_bytes() for rel in MANIFEST["result_files"]})


if __name__ == "__main__":
    unittest.main()


class HobbsShootingReviewTests(unittest.TestCase):
    """Phase-1 review: a second INDEPENDENT route (shooting) must agree with hobbs_derivation."""

    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location(
            "e1_review_shooting", E1 / "review" / "hobbs_shooting_check.py")
        cls.sc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.sc)

    def test_modes_1_to_4_agree_with_closed_form_derivation(self):
        for mode in (1, 2, 3, 4):
            shot = self.sc.constants(mode, h=2e-3)
            ref = hd.derive_mode(mode)
            for k in ("k1", "k2", "k3", "k4", "k5"):
                with self.subTest(mode=mode, k=k):
                    self.assertLess(abs(shot[k] - ref[k]) / abs(ref[k]), 1e-6)
