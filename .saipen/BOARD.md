# Board

<!-- Ticket shape is RFC § 1.2's, exactly: a checkbox, the T-### id, a
     description, then only the fields that apply, space-pipe separated.
     Shown here WITHOUT its leading "- " on purpose (see below):

       [ ] T-001 short description | verify: pytest -q

     Other legal fields (RFC § 1.2): the dependency one, taking a
     comma-separated list of T-### this ticket waits on; owner and
     claim_time for claims (§ 1.4); blocker for facts + dead ends; verify as
     shown above. Named rather than shown here on purpose -- see below.

     A real line starts with "- ". Checkbox: [ ] open, [/] in progress
     (## DOING), [x] done (## DONE). A status change MOVES the line between
     sections -- cut and paste, never copy, or the same id ends up under two
     headings. All four headings below are required, even while empty.

     Why the example is de-fanged: neither validator skips HTML comments, so
     anything ticket-shaped in here is read as a real ticket on a brand-new,
     untouched board. Two separate traps, both hit for real while writing
     this very file: a full checkbox line parses as a live ticket, and the
     dependency field followed by an id is flagged as a dangling reference
     even without a leading dash -- tests/validate.sh scans for that field
     across the whole file, not only ticket lines, making it stricter here
     than tools/validate.py. So: no leading dash on any example, and never
     write that field name next to a concrete id anywhere in this file. -->

## DOING

## TODO

## DONE
- [x] T-2 [P2] # SAIHANDOFF | verify: the requested change is present and demonstrated against the user own description of it | request_witness: model_supplied | source_receipts: SRC-002 | owner: saipen | claim_time: 2026-12-05T02:19:31Z | closure_mode: own_patch | publication_state: pending

## BLOCKED
- [ ] T-3 [P2] Engine: widen reviewed BZN whitelist with 1203 (newest 2.0.206+ editors) -- evidence: strict parse of Lilypad.bzn clean (kinds 0-12 identical to 1196 corpus), byte-exact roundtrip via sidecar, live 2.0.185 log parsed bzn 1203 through to terrain; needs owner review + regression fixtures (tools/bzn_compat.py is the reviewed engine) | regression: required | verify: engine converts a real 1203 map to 185 with byte-exact restoration and the full suite stays green | blocker: owner decision required: widen reviewed engine whitelist with 1203 (one-line gate tools/bzn_compat.py:63 + regression fixtures). Decision brief with evidence, risk both ways and the exact YES/NO consequences: docs/DECISION-1203.md. Blocking because the engine is reviewed code and the acceptance set is the owner's call | blocker_scope: ticket
- [ ] T-1 [P2] Lilypad 185 fix: reverse TER v6->v5 (dumps 185/200), convert Lilypad.TER, install, verify | verify: the requested change is present and demonstrated against the user own description of it | request_witness: model_supplied | source_receipts: SRC-001 | owner: saipen | claim_time: 2026-12-04T20:06:05Z | blocker: external acceptance pending: in-game 185 load test needs Steam branch switch (human-only); machine verification done (exact-EOF, lossless, hashes); converter installed in project+addon; docs+tool propagated to _BZDECOMP/vrv | blocker_scope: ticket
