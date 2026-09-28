# E1 — Lateral buckling

E1 is the first EngiProof engineering case. It puts a ladder of independent checks under a
lateral-buckling FE workflow, so that every FE number can later be traced to a result that
does not depend on the FE scripts themselves.

**Status:** phase 1 (G1, G2) done. Evidence status CONDITIONAL. Qualification NOT_GRANTED.

## Check ladder

| Gate | What | Status |
|---|---|---|
| G0 | Read-only inventory of the owner's FE scripts | waiting for folder access |
| G1 | Fully restrained effective axial force: DNV form (PUBLISHED) vs Lamé wall-stress integral (INDEPENDENT); short-pipeline force profile | done: identical to 5e-16 |
| G2 | Hobbs (1984) modes 1-4 and infinite: printed constants (PUBLISHED) vs derivation from the governing equation (INDEPENDENT); screening of the reference pipe | done: 15 of 24 constants to printed precision, 9 within 0.71% (E1-D001) |
| G3 | Owner FE workflow (SOLVER_NEW) on the same straight pipe with an imperfection, compared with G2 | not started |
| G4 | Independent open-source beam-on-friction model on the same case | not started |
| G5 | Project cases (rogue / sleeper) on a common step and location basis, private overlay | not started |

The independent references (G1, G2, G4) are built before the owner's scripts are read, so
they cannot be shaped by them.

## Phase-1 findings (reference case, synthetic)

1. **The DNV fully restrained force is exact for a thick wall.** It equals the Lamé
   wall-stress integral to machine precision. The common thin-wall shortcut (hoop stress
   p (D - t)/2t) gives only 64% of the pressure-induced compression at D/t = 10.75: for a
   250 bar hydrotest, -247 kN instead of -388 kN.
2. **The reference pipe never reaches full restraint in operation.** The fully restrained
   force is -5.86 MN; over 4.2 km, axial friction limits the compression to 0.88-2.35 MN
   (axial friction 0.3-0.8).
3. **Hobbs screening.** The available compression divided by the lowest Hobbs sustaining
   force ranges from 0.84 to 2.52 over the nine friction combinations. A ratio above 1
   means that a buckle, once triggered, can be sustained in the Hobbs idealisation. It is
   not a design check.
4. **Modes 3 and 4 are nearly tied.** Their minimum sustaining forces differ by about 0.1%,
   less than the effect of E1-D001, so which one governs is not meaningful.

## Files

- `hobbs_published.py`: PUBLISHED constants (printed strings kept) and equations
- `hobbs_derivation.py`: INDEPENDENT derivation of the constants
- `effective_force.py`: G1 routes and the short-pipeline profile
- `reference_case.json`: synthetic inputs, every value labelled
- `run_case.py`: writes `results/`
- `case.json`: manifest, comparisons, discrepancies, limitations
- `SOURCE.md`: source contract

Run: `python engineering/E1/run_case.py`. Tests: `python -m unittest tests.test_e1_lateral_buckling`
(includes a sandboxed rerun that must reproduce the committed results without writing to them).
