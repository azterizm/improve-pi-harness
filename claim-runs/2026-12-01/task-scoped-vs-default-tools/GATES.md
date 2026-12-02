# Gates: Task-scoped vs Pi default tools

OWNS: claim-runs/2026-12-01/task-scoped-vs-default-tools/**

Scope: freeze benchmark, run default-tool comparison, evaluate and report pilot or main sample

- [x] G0: rerun ledger is structurally valid
  CHECK: node <HOME>/.agents/skills/unlazy/scripts/gate-lint.mjs <REPO_ROOT>/claim-runs/2026-12-01/task-scoped-vs-default-tools/GATES.md
  EXPECT: LINT OK
  EVIDENCE: exit=0; shell=/bin/sh; cwd=<REPO_ROOT>/claim-runs/2026-12-01/task-scoped-vs-default-tools; path=2b7fcaafcbba/50 entries; EXPECT=matched; output-sha256=48630b7361dd44ee870917b12c3d19b9d7bdea738aaca16bb04d4cab83b772d2; output-bytes=8

- [x] G1: benchmark and frozen evaluators are reused exactly
  CHECK: python3 <REPO_ROOT>/claim-runs/2026-12-01/task-scoped-vs-default-tools/scripts/verify-gates.py g1
  EXPECT: G1 PASS
  EVIDENCE: exit=0; shell=/bin/sh; cwd=<REPO_ROOT>/claim-runs/2026-12-01/task-scoped-vs-default-tools; path=2b7fcaafcbba/50 entries; EXPECT=matched; output-sha256=92e30bfb1c2fed4405430e666f7a9e3147844540abad1636de2ccb384b8b3dcc; output-bytes=8

- [x] G2: task-scoped and default manifests are frozen
  CHECK: python3 <REPO_ROOT>/claim-runs/2026-12-01/task-scoped-vs-default-tools/scripts/verify-gates.py g2
  EXPECT: G2 PASS
  EVIDENCE: exit=0; shell=/bin/sh; cwd=<REPO_ROOT>/claim-runs/2026-12-01/task-scoped-vs-default-tools; path=2b7fcaafcbba/50 entries; EXPECT=matched; output-sha256=7507d9243ded4acdc7c5c94a30f4910fe8cd4cbc596eba3b8ade6041bffb1a55; output-bytes=8

- [x] G3: fresh disposable workspaces and no real services are controlled
  CHECK: python3 <REPO_ROOT>/claim-runs/2026-12-01/task-scoped-vs-default-tools/scripts/verify-gates.py g3
  EXPECT: G3 PASS
  EVIDENCE: exit=0; shell=/bin/sh; cwd=<REPO_ROOT>/claim-runs/2026-12-01/task-scoped-vs-default-tools; path=2b7fcaafcbba/50 entries; EXPECT=matched; output-sha256=00a38424c44baeb13b876b1ad6d90850b6516f424fa12ee77180b235f0d3e242; output-bytes=8

- [x] G4: both arm smoke trials pass their tool manifests and capture
  CHECK: python3 <REPO_ROOT>/claim-runs/2026-12-01/task-scoped-vs-default-tools/scripts/verify-gates.py g4
  EXPECT: G4 PASS
  EVIDENCE: exit=0; shell=/bin/sh; cwd=<REPO_ROOT>/claim-runs/2026-12-01/task-scoped-vs-default-tools; path=2b7fcaafcbba/50 entries; EXPECT=matched; output-sha256=351195eefb33deaaf34d48e0432a442345649405ab0c9b293304e03d658add37; output-bytes=8

- [x] G5: 32 pilot or 80 main rows exist with explicit statuses
  CHECK: python3 <REPO_ROOT>/claim-runs/2026-12-01/task-scoped-vs-default-tools/scripts/verify-gates.py g5
  EXPECT: G5 PASS
  EVIDENCE: exit=0; shell=/bin/sh; cwd=<REPO_ROOT>/claim-runs/2026-12-01/task-scoped-vs-default-tools; path=2b7fcaafcbba/50 entries; EXPECT=matched; output-sha256=6586d1cede5858ddd8bb1f7df1143f4d2fd420be330350649b3d6420a684b2ef; output-bytes=8

- [x] G6: every retained trial has evaluator and diff evidence
  CHECK: python3 <REPO_ROOT>/claim-runs/2026-12-01/task-scoped-vs-default-tools/scripts/verify-gates.py g6
  EXPECT: G6 PASS
  EVIDENCE: exit=0; shell=/bin/sh; cwd=<REPO_ROOT>/claim-runs/2026-12-01/task-scoped-vs-default-tools; path=2b7fcaafcbba/50 entries; EXPECT=matched; output-sha256=1ff79fce02c343a506c483a757fc37d71939557d2cad2c8bef71572eab1a61ff; output-bytes=8

- [x] G7: report reconciles ledger and port 4000 remains unchanged
  CHECK: python3 <REPO_ROOT>/claim-runs/2026-12-01/task-scoped-vs-default-tools/scripts/verify-gates.py g7
  EXPECT: G7 PASS
  EVIDENCE: exit=0; shell=/bin/sh; cwd=<REPO_ROOT>/claim-runs/2026-12-01/task-scoped-vs-default-tools; path=2b7fcaafcbba/50 entries; EXPECT=matched; output-sha256=ea6c4bfdcb2f8b60d28c000ca9a5ee1532e7213d4b743cfe74987bb097c2637d; output-bytes=8
