# Control 8.6: candidate-bound audit

An optional mission `audit_policy` names the candidate files, the executor actor/session,
and a control for every criterion (`kind`: bug, feature, research, or maintenance;
`negative_control`: boolean). Adopt it at initialization or through an authorized mission
revision. Existing missions without this policy keep the previous closure gate.

After executing the selected checks, run `audit-bundle --cycle N`. The read-only bundle pins
the mission, cycle, selected criteria, latest check identities, policy and candidate file
hashes. It has a SHA-256 identity independent of store revision, so work on another unit
does not invalidate the review. Give that exact bundle and a frozen candidate copy to a
different reviewer. An external host may supply stronger isolation; a prompt alone does
not make a reviewer independent. The CLI requires a different declared actor and session
but records `independence_authenticated: false`, because it cannot authenticate people.

Import a JSON receipt with `audit-import --input receipt.json`. It supplies `cycle`,
`bundle_sha256`, `reviewer_actor`, `reviewer_session`, `isolation`, `findings`, and a
`criteria` map for every selected criterion. Each assessment has `status` (pass, fail,
missing, skipped, timeout, stale, inconclusive, not-applicable), `check_id`, a nonempty
list of project-relative `evidence` files, `red_before`, and `negative_control` (each
pass, fail or not-applicable). Evidence file hashes are retained. Findings have severity,
description and resolved status. The reviewer should inspect the actual candidate and
executed path; an imported declaration alone cannot establish technical truth.

`audit-preview --cycle N` reports whether this review gate currently passes. Verified
`close` requires the latest matching review, unchanged evidence, passing assessment for
each selected criterion, no unresolved critical/high finding, red-before evidence for
bug criteria, and passing negative control for criteria marked critical. A new candidate
hash requires a new review. The existing executed check, preservation, timebox and other
gates still apply. A pending review blocks that candidate's verified closure only; it
does not stop wakes, other criteria or technical prerequisites.

The red-before and negative-control fields are reviewer attestations in this preview.
They need review evidence files but this CLI does not replay a baseline or mutation itself.
Describe the actual execution and limitations in the evidence; do not promote an
unexecuted declaration to proof that a test discriminates the intended defect.
