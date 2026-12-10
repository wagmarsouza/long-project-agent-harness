# VeriMission Control 8.6 — Preview 1

The `skill-harness-v8-6` skill preserves the 8.5 mission and YAML store while adding
opt-in executable wakes and a candidate-bound review gate. No installed skill or existing
mission adopts these policies automatically.

- `wake_policy` pins approved local runners by script SHA-256, argv prefix, effect and
  timeout. `wake-register` records physical units and input identities; `wake-execute`
  runs one ready primary action or technical prerequisite and records pending, observed,
  failed or unknown outcomes. Pending human decisions block only their own unit.
- Repeated identical units are refused. Failed methods lead to a different registered
  prerequisite; timeouts remain uncertain until reconciled with evidence. An observed
  command does not certify semantic truth.
- Optional `audit_policy` pins candidate files and criterion-specific controls.
  `audit-bundle`, `audit-import` and `audit-preview` support a distinct reviewer and a
  fail-closed verified closure gate. Reviewer separation is recorded but cannot be
  cryptographically authenticated by this CLI.
- Prior missions without either policy keep the earlier commands and gates. Policy
  changes in an existing mission use the native mission revision process.

The [wake contract](../skills/skill-harness-v8-6/references/v86-wakes.md) and
[audit contract](../skills/skill-harness-v8-6/references/v86-audit.md) define schemas and
limits. The [Decompile 5.0 skill](https://github.com/wagmarsouza/disasmledger/tree/main/skills/decompile)
supplies one domain adapter for physical decode actions; the core remains domain neutral.

The release package is `skill-harness-v8_6.zip`, built with `python -B tasks/package_v86.py
--output NEW_DIRECTORY`. GitHub default-branch discovery uses
`skills/skill-harness-v8-6/SKILL.md`; the archive includes a verified resource manifest.
