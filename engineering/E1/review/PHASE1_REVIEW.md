# E1 phase 1 — independent review (6 December 2026)

The separate review planned for phase 1 in September did not run. This is that review.
It was done without changing any phase-1 code, input, result or discrepancy status.

## What was checked

1. **G2 Hobbs constants, modes 1-4, by a second method.**
   `hobbs_shooting_check.py` solves the same governing equation by initial-value shooting
   (RK4, bisection at lobe junctions, Newton on the end conditions). It shares no code with
   `hobbs_derivation.py` and does not read the printed constants. All 20 constants agree with
   `hobbs_derivation.py` to better than 1e-6 relative (test
   `HobbsShootingReviewTests`), and the converged lengths are the same
   (mode 1 half length 4.493409 = first root of tan z = z; mode 2 = 2π; mode 3 lobe junction
   2.91829, half length 7.55099; mode 4 junction 5.30670, half length 8.53874).
2. **G1 effective force, by hand.** With zero axial strain and Lamé stresses, the sum of hoop
   and radial stress is constant through the wall, so the wall axial force is
   2ν p_i A_i - A_s E α ΔT and the effective force is -p_i A_i (1 - 2ν) - A_s E α ΔT. This is
   the DNV form exactly, which confirms E1-C002 and the thick-wall finding in the README.
3. **Branch hygiene.** The branch was brought up to date with `develop` by a merge (no history
   rewrite); both handover sections were kept. Full test suite passes.

## What this means for E1-D001

Two independent solution methods now give the same constants, including the nine values that
differ from the printed table (largest: mode 4 k5, +0.71%). So the differences are not an
artefact of the phase-1 derivation code. They sit either in the printed values (secondary
transcriptions) or in Hobbs (1984) itself, or in a convention not stated in the secondary
sources. The cause is still not asserted, and E1-D001 stays OPEN: closing it needs the
primary paper, and the decision is the owner's.

## Not covered

- The infinite mode (needs the closure choice recorded in SOURCE.md).
- DNV clause and edition confirmation (needs the owner's copies of the standards).
- G3-G5.
