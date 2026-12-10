# Control 8.5 — Wake continuity and evidence-gated assertions

This reference expands core rules 38–45. Read it before declaring any stop, ceiling or block,
before scheduling or ending wakes/loops/heartbeats, and before asserting any finding about a
mission's primary material — code, binaries, data, documents, systems or measurements — in any
long-running project. Reverse engineering and decompilation are worked examples here, not the
scope: the rules bind every governed mission.

## Why these rules exist

Two recurring failure modes motivated 8.5:

1. **Self-declared "honest ceilings."** Governed sessions stopped work and parked their wakes by
   declaring that an "honest ceiling" had been reached — while the mission's acceptance criteria
   were still unmet and open units remained. The declaration sounded humble, but it was a closure
   claim without evidence: nothing in the store demonstrated that no further method could advance
   the mission. Humility about the *current method* was silently converted into a verdict about
   the *whole project*, and the wakes that existed to keep the project moving were used to do
   nothing.
2. **Assertions without a verified chain.** Sessions asserted findings without the evidence the
   claim needed. In decompilation projects: function purposes, structure layouts and constant
   meanings asserted from name similarity, resemblance to another binary, or plausibility —
   without the decoded instruction chain or executed trace that would demonstrate them. The same
   failure appears in every domain: a bug "diagnosed" because the symptom resembles a known
   pattern, without reading the code path or reproducing it; a figure reported from memory of a
   similar dataset, without executing the query; a source "summarized" from its title or from a
   secondary mention, without reading the passage. Each such guess, once recorded as a fact,
   contaminated every dependent conclusion and eventually forced cascading retractions.

Both are claim-inflation failures already prohibited in spirit by the claim ceiling; 8.5 makes
the prohibition explicit, imperative and unrenamable.

## The ceiling prohibition in practice

A "ceiling" is any formulation that converts difficulty into permission to stop: honest ceiling,
plateau, saturation, exhaustion, diminishing returns, "practical limit", "nothing left worth
doing", "further progress unlikely". Renaming it does not change what it is. While acceptance is
unmet:

- Do not record it as a mission state, do not end the wake schedule because of it, and retract it
  on sight if a previous session recorded one.
- Convert it into what it actually is: a hypothesis — "method M, as applied so far, no longer
  yields progress on units U" — with the evidence that supports *that bounded statement* only.
- Then attack the hypothesis. The step-back ladder, in escalating order of change:
  1. Re-read the registered references, failed approaches and retractions (recover-before-repeat);
  2. Change the representation of the problem (different projection, different granularity,
     different intermediate artifact);
  3. Decompose the obstacle into smaller decodable/testable pieces;
  4. Build or improve tooling that makes the blocked step cheap (a decoder, a diffing script, a
     cross-referencer, an emulated harness);
  5. Switch to a different open unit whose solution may unblock the stuck one;
  6. Change method entirely (static → dynamic, byte-level → structural, manual → solver-assisted,
     or the reverse).
- Each wake picks the next untried rung and executes it, or executes authorized work directly.
  The wake report names the unit attacked, the rung used, and the next concrete step.

Worked example (disassembly mission): all easy functions are promoted; the session wants to
declare a ceiling. Instead it must enumerate what remains — e.g., 412 unpromoted functions, of
which 300 blocked on an unresolved jump table, 80 on unknown struct layouts, 32 on an unidentified
compiler idiom — and point the next wakes at those blockers: write a jump-table resolver, decode
one representative struct from its allocation and access sites, collect and decode three instances
of the idiom. The wakes keep serving promotions, elucidations and semantics; they never serve as
a parking lot.

## Legitimate stops (unchanged from the core)

Wake continuity does not manufacture fake urgency or forbid honest status:

- **Verified closure**: acceptance criteria pass with current evidence.
- **Explicit block**: a named unit blocked on a named external dependency or a pending *user*
  decision, with attempted alternatives listed. A block gates only the dependent work; wakes
  continue on everything else, or on reducing the blocker itself.
- **User pause/cancel**: the user said stop. Respect it immediately; record status and next step.
- **Exhausted declared budget**: a timebox/attempt/cost budget adopted in the mission ran out.
  Record it; do not silently reset it; ask the user before extending.

None of these is a "ceiling", and none may be fabricated to simulate one (declaring a vague block
or inventing a budget after the fact to stop working is the same violation renamed).

## Evidence-gated assertions in practice

The unit of belief is the **verified chain**: the primary material actually inspected, what the
inspection yielded, and how that yield entails the claim. What counts as the chain follows the
domain's primary material — a decoded instruction/data sequence, an executed test, trace or
reproduction, an executed query/computation on identified inputs, a read source passage or code
path, an inspected configuration, log or dataset. Bind the chain to concrete identities
(addresses, offsets, hashes, file+line, query text, URL+date, sample IDs, log timestamps) so a
later session can re-verify or invalidate it.

| Basis | Status it supports |
| --- | --- |
| Decoded instruction/data chain bound to exact addresses | Fact (link the chain) |
| Executed trace / test / differential execution on the artifact | Fact, bounded by the inputs exercised |
| Executed query/computation on identified inputs | Fact, bounded by those inputs and that method |
| Read code path / source passage / inspected config or log, cited exactly | Fact about what the material says, not about untested runtime behavior |
| Reproduced measurement or experiment with recorded conditions | Fact, bounded by the conditions |
| Name, string or symbol similarity | Hypothesis |
| Resemblance to another version/binary/case/dataset | Hypothesis |
| Symptom matching a known failure pattern | Hypothesis until the path is read or reproduced |
| Memory of similar projects, secondary summaries, titles | Hypothesis |
| Plausibility, convention, frequency, "obviously" | Hypothesis |
| Output of an unverified tool pass | Hypothesis until spot-checked against the material |

Rules of use:

- A hypothesis is welcome — record it with its specific basis and a plan to decode it. What is
  prohibited is *presenting* it as a finding, promoting it by repetition, or letting report
  formatting blur the distinction.
- Facts list their chain; hypotheses list their basis; unknowns say "unknown". A report that mixes
  the three without marking them contains unmarked guesses and fails review (core rule 44).
- Dependencies matter: register what each fact rests on. When a chain is invalidated (bytes
  changed, decoding corrected), its dependents are invalidated through the declared dependency
  graph, exactly as in the retraction rules.
- Confidence percentages still require an explicitly adopted method (claim ceiling rules); "90%
  sure" without one is decoration, not evidence.

Worked examples across domains:

- **Decompilation**: `sub_4F20` is named `crc32_update` in a leaked symbol file and its loop
  "looks like" CRC. That supports only a hypothesis. To assert it: decode the loop (addresses, the
  table load, the xor/shift chain), verify the 256-entry table at its bound address matches the
  CRC-32 polynomial table, or execute it against known vectors. Until then the report says:
  "hypothesis: CRC32 update (basis: symbol name + loop shape); decoding scheduled."
- **Debugging**: intermittent 500s "look like" the connection-pool exhaustion seen last quarter.
  That is a hypothesis. To assert the cause: read the handler's code path and pool configuration,
  and reproduce the failure or find the exhaustion in the identified logs (timestamps linked).
  Until then: "hypothesis: pool exhaustion (basis: symptom similarity); reproduction scheduled."
- **Data work**: "revenue grew ~12% in Q3" remembered from a draft or similar report is a
  hypothesis. To assert it: execute the query on the identified tables/files and link query text,
  inputs and result. Until then the report carries no figure, only the scheduled computation.
- **Research/documents**: "the standard requires X" based on a blog post or the section title is a
  hypothesis. To assert it: read the passage and cite it exactly (document, version, section).
  Secondary mentions support only "source S claims the standard requires X".

## Interaction with the rest of the harness

- These rules add gates; they remove none. Claim ceilings, coverage denominators, preservation,
  measurement policies, periodic review and the explicit user-authority boundary all continue to
  apply unchanged.
- Wake continuity never justifies weakening acceptance to make progress appear, inventing cycles
  for simple questions, exceeding budgets, or bypassing the mission-revision gate. It removes
  exactly one option: stopping by decree.
- The executor cannot observe every host wake or authenticate natural-language honesty; these are
  governing rules for the session. Where the host exposes wake/loop scheduling, the session must
  apply them to that scheduling itself (e.g., never schedule a wake whose planned outcome is
  "hold"/"no-op" while acceptance is unmet and unblocked work or an unclimbed step-back rung
  exists).
