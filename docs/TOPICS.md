# EngiProof — Topic Map

Status: working structure, proposed 6 December 2026. Studies keep their IDs
(P08…P45, E1…) and their folders; this map only groups them. Moving or renaming
a frozen study would change recorded paths and hashes, so it is not done.

Every topic follows the same EngiProof rules (AGENTS.md): PUBLISHED /
INDEPENDENT / SOLVER_NEW kept apart, verification is not qualification, and
qualification stays NOT_GRANTED unless the owner decides otherwise.

| Topic | Scope | Studies / work | State |
|---|---|---|---|
| **LB — Lateral buckling & walking** | Global (lateral/upheaval) buckling, effective axial force, pipeline walking, single pipe and pipe-in-pipe | P08, P12, P16, P41; E1 (branch `e1/lateral-buckling-phase1`, G1–G2 done, G3–G5 open) | Active |
| **PB — Propagation buckling & collapse** | Buckle propagation, collapse, cross-over, pipe-in-pipe under external pressure | P36, P38, P40 | Frozen evidence |
| **FP — Flexible pipe** | Unbonded flexible pipe: tension–bending, armour stick–slip, axisymmetric response, local mechanics | P42 | Active, to extend |
| **RL — Reel lay & installation** | Reeling strain, ovality and strain concentration, reeling cycles (DNV-ST-F101 reeling), straightening; later J-tube pull-in and other installation analyses | none yet | New |
| **RI — Risers** | Riser eigenvalues, riser–drillstring contact, nonlinear riser dynamics | P43, P44, P45 | Frozen evidence |
| **VS — Vibration & free spans** | Pipe-in-pipe vibration control, free-span VIV (DNV-RP-F105) | P29; E2 (planned) | Planned |
| **FW — Framework & publications** | Runtime, ingestion, evidence graph, MCP server, Paper A | `src/engiproof`, `publication/` | Paper A: needs new journal after AES desk rejection |

## Rules for new work

- A new study gets the next free ID (P46…, or E-series for engineering cases
  that test the owner's own solver workflows) and one primary topic here.
- Each topic keeps its own short backlog below; WORK_QUEUE.md stays the
  repository-wide queue.

## Topic backlogs

### LB
1. Open a PR for E1 phase 1 and run the independent review that did not run in September.
2. G3: FE straight pipe with imperfection vs Hobbs (SOLVER_NEW vs PUBLISHED).
3. G4: open-source beam-on-friction second path.

### FP
1. Inventory the owner's local flexible-pipe library against P42 (read-only).
2. Pick the next flexible-pipe source (e.g. armour wire stresses in bending) with a different mechanism from P42.

### RL
1. Choose 1–2 published reeling sources with tabulated results.
2. Phase 1: source contract, selected targets, independent strain/ovality check.
