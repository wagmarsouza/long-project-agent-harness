# VeriMission Control 8.5 — Preview 1

Control 8.5 is a skill-governance update on the qualified Control 8.4 executor. It adds mandatory
wake continuity and evidence-gated assertions without changing executable runtime behavior, YAML
state, acceptance gates, measurement semantics or authority boundaries.

## Download and discovery

- [Skill 8.5](https://github.com/wagmarsouza/long-project-agent-harness/releases/download/v2.5.0-rc.1/skill-harness-v8_5.zip)
- [Complete sources](https://github.com/wagmarsouza/long-project-agent-harness/archive/refs/tags/v2.5.0-rc.1.zip)
- [skills.sh repository page](https://skills.sh/wagmarsouza/long-project-agent-harness)

Install only when explicitly desired:

```shell
npx skills add wagmarsouza/long-project-agent-harness --skill skill-harness-v8-5
```

Identifier: `skill-harness-v8-5`. Publishing and catalog discovery do not install, activate,
schedule or migrate the skill in any host or live mission.

## What changed

- An unmet acceptance criterion is proof that work remains. A session cannot declare an honest
  ceiling, plateau, saturation, exhaustion or equivalent reason to park future wakes.
- Every wake executes an authorized action on a named open unit or creates a concrete, previously
  untried attack plan for a named obstacle. Repeated no-progress wakes escalate via `step-back`.
- A real block names the exact missing external dependency or user decision and a concrete next
  step. Difficulty, low perceived value and unnamed blockers are not terminal states.
- Claims about code, binaries, data, documents or systems must link the evidence chain required by
  that primary material. Unsupported items remain explicit hypotheses or unknowns with verification work.
- Existing claim ceilings, preservation, measurements, periodic review, budgets and explicit
  user-authority gates remain in force. Continuity grants no new authority.

Read [the continuity guide](../skills/skill-harness-v8-5/references/v85-continuity.md) for the
operating contract and examples. The bundled executor remains byte-identical to Control 8.4.

## Qualification and limits

The release validator checks skill metadata, canonical manifests, runtime-resource parity and the
complete retained test suite. Hosted qualification runs on Ubuntu, Windows and macOS with Python
3.11 and 3.14; report only actual workflow results, not the declared matrix.

The continuity rules govern agent behavior but do not prove cognition, semantic truth or complete
observation. Hashes establish binding and freshness, not honest interpretation. The existing
reuse-license policy remains unchanged: no general reuse license has been selected.
