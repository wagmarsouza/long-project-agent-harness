# Control 8.6: executable wakes

Adopt `wake_policy` at mission initialization or through the existing authorized mission
revision. The policy names a domain, a positive `max_wakes`, and one or more approved runners.
Each runner pins an exact command prefix, local script file SHA-256, effect class and timeout.
An optional `target_sha256` binds domain actions to a particular input. Adoption is not implied
by installation. Existing missions without this field keep their previous behavior.

Register physical units with `wake-register --input entry.json`. A unit declares `kind`
(`primary` or `prerequisite`), runner, argv, input and output paths, subject, dependencies,
and optionally a local `human_pending` flag. The harness snapshots input hashes and mission
identity. `wake-plan` is read only; `wake-execute` claims and performs one ready unit, giving
primary units priority. A pending human decision blocks only that unit; other ready primary
units continue. When no primary unit is ready, execute a prerequisite that enables one.

Every action has a pending receipt written before launch and an observed, failed or unknown
outcome afterward. `observed` means the command ran successfully, inputs stayed fixed, and
fresh output was present; it does not assert semantic truth. A timeout or changed input is
unknown. Reconcile such a run with `wake-reconcile --input` and retained evidence before
dependent work relies on its status. A failed or uncertain action cannot be registered again
with the same runner, argv, subject and input hashes; change the method or input.

An alleged ceiling is an engineering problem: identify the physical unit, the failed method,
and a different technical prerequisite. Register and execute that prerequisite in a subsequent
wake. In disassembly the primary action is decoding actual bytes, while mode probes, table
inspection and tool repair are prerequisites. Other missions specify their own primary action.
Never use a pending review, an unverified status report, or a repeated plan as the wake result.
The host must continue invoking wakes; this CLI does not create a schedule by itself.

`wake-status` exposes unit and run records for a host. Policy changes use the same mission
revision gate as other contract changes. They do not infer permission from human silence and
do not halt previously authorized actions. Budgets are explicit; if no registered authorized
action is ready, register a concrete prerequisite rather than claiming a terminal ceiling.
