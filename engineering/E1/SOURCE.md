# E1 source contract (phase 1)

E1 is an engineering case, not a paper study. It rests on two published methods and
one synthetic input file. No source PDF is stored in the repository.

## Published methods

| ID | What is used | Primary in hand? | How it entered the repository |
|---|---|---|---|
| HOBBS-1984 | Lateral buckling modes 1-4 and infinite: equations for P, P0, amplitude and moment; constants k1..k5 | No | Constants transcribed from two open secondary documents (below). Equation structure as commonly reproduced; the independent derivation confirms that this structure and the printed constants belong together (15 of 24 constants agree to printed precision, the rest within 0.71%). |
| DNV-EFF-FORCE | Fully restrained effective axial force S0 = H - dp_i A_i (1 - 2 nu) - A_s E alpha dT | No | Written in its widely published form (DNV-RP-F110; DNV-ST-F101). The owner holds both standards; clause and edition to be confirmed. |

Hobbs, R.E. (1984). In-service buckling of heated pipelines. *Journal of Transportation
Engineering*, 110(2), 175-189. DOI 10.1061/(ASCE)0733-947X(1984)110:2(175) (DOI string
recorded; not resolved in this session).

### Secondary documents used for the transcription

- **SEC-TECNICO-THESIS**: *A Comparative Study of Subsea Pipelines Lateral Buckling due to
  Thermal Expansion in HTHP Environments*, MSc thesis, Instituto Superior Técnico
  (author not captured in the reading). Table 2-1, p. 14, modes 1-4 and infinite.
- **SEC-KHAIR-2015**: Abdul Khair J., *Buckling Criteria for Subsea Pipeline*, Journal of
  Subsea and Offshore Science and Engineering, Vol. 2, June 2015. Table 1, modes 1-4.
  It prints the same values without citing Hobbs.

Both were read online through an automated text reader and are not stored. For modes 1-4
the two readings agree digit for digit. The infinite mode comes from SEC-TECNICO-THESIS
only. The transcription is kept exactly as printed in `hobbs_published.py` (`PRINTED`).

## Independent derivation (INDEPENDENT)

`hobbs_derivation.py` solves EI v'''' + P v'' = -mu_L w sign(v) piecewise for each mode,
with v = v' = v'' = 0 where the buckle meets straight pipe, continuity of v..v''' and v = 0
at the lobe junctions, and symmetry (modes 1, 3, infinite) or antisymmetry (modes 2, 4)
about the buckle centre. The constants follow from the solution and from the axial
compatibility condition written out in the module docstring. It uses no published
constant.

One closure is a choice made here, not transcribed: for the infinite mode the wavelength
is fixed by zero transverse shear, v''' = 0, at the lobe junctions. With it the derived
infinite-mode k1, k2, k4 and k5 all agree with the printed values to printed precision.

## Reference case (synthetic)

`reference_case.json` labels every value:

- `OWNER_E1_DECK`: generic pipe values from the owner's E1 working presentation (outer
  diameter, wall thickness, concrete thickness, E, nu, alpha, hydrotest and operation
  pressure and temperature). The presentation itself is private and not in the repository.
- `ASSUMED`: synthetic choices (densities, ambient temperature, length, friction bounds,
  water depth).

Excluded on purpose: route, bathymetry, soil reports, KP positions, sleeper layout and any
FE result. Those belong to a private overlay (gate G5), not to the public repository.

## Evidence boundary

- PUBLISHED values stay as printed. Derived values never replace them.
- Differences are recorded (E1-D001, E1-D002) with no cause asserted.
- Status stays CONDITIONAL until the primary sources are checked.
- Qualification: NOT_GRANTED.
