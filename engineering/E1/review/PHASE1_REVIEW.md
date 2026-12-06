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

## Change made during the review: minimum location (6 December 2026)

CI on macOS arm64 (Python 3.13, NumPy 2.5.5) and Linux Python 3.10 failed the sandboxed
rerun. Two causes, both numerical, neither physical:

1. `lame_minus_dnv_N` is round-off noise (the two G1 routes are identical), so its
   regenerated value moves between 0 and about 2e-9 N across platforms. A path-scoped
   recomputation tolerance (abs 1e-6 N) is declared for that field only in `case.json`.
2. `minimum_restrained_force` located the minimum of P0(L) by golden section on P0 alone.
   A flat minimum fixes L only loosely that way, so L_at_min and the values evaluated at it
   (P in buckle, amplitude, moment) moved across platforms. The location is now refined as
   the root of the analytic slope dP0/dL by bisection, which is well conditioned.
   The frozen screening results were regenerated once for this: L_at_min, P_in_buckle,
   amplitude and moment changed by at most 4e-8 relative; P0_min and every ratio changed by less
   than 1e-15 relative, and every
   governing mode and every screening result are unchanged.
