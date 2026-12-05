# Decision brief — BZN 1203 in the reviewed converter (T-3)

One decision for the engine owner. No engine byte changes until it is made.

## What is being asked

Allow BZN version 1203 (written by 2.0.206+ editors) as a **conversion
source** in `tools/bzn_compat.py`, next to 1196/1197/1200. Proposed change is
one line — the version gate at `tools/bzn_compat.py:63`:

- now: `if int(match[1]) not in (1196, 1197, 1200) or int(match[2]) != 0:`
- then: `if int(match[1]) not in (1196, 1197, 1200, 1203) or int(match[2]) != 0:`

Everything else stays as-is: the same strict record shapes, the same
`ejectRatio`/`isDamped` rules, the same sidecar restore, saveType 0 only.
The converted output targets 1196 exactly like today; the sidecar records the
1203 origin so RESTORE returns the exact 1203 bytes.

## Evidence that 1203 is safe to accept

1. **Grammar**: a strict parse of a real 1203 map (Lilypad.bzn, 35,616 B) is
   clean — record kinds 0–12, identical grammar to the reviewed 1196 corpus.
2. **Roundtrip**: conversion + hash-gated restore is byte-exact (sidecar).
3. **Live engine**: public 2.0.185 parsed the 1203 file through to the
   terrain stage (its own log); the actual blocker for that map was terrain
   v6, not the BZN.

## Why refusal is still the safe default for other 1203 maps

1203 editors can also serialize extra fields the 185 reader does not know
(community evidence: General BlackDragon's Bzn1203To1192 strips
`scriptPowerOverride`, `animTimer`, `senseCount`, `renderClass`,
`accelDragFull`, `coeffDrag`, `MissionRandomSalt`, wider `mGroupMask`/`select`
arrays, and more — text format). Our engine keeps strict shape checks, so a
1203 binary that actually uses newer records is **rejected**, not silently
mis-converted. Widening the version gate only admits maps that already match
the reviewed 1196–1200 shapes.

## What the owner's YES means in practice

1. One-line gate change in `tools/bzn_compat.py` (both copies stay in sync:
   this project and `_BZDECOMP/vrv/tools/`).
2. Regression fixtures: a binary 1203 fixture added to the test suite;
   full suite must stay green; real-map corpus (Lilypad) converts with
   byte-exact restore.
3. GUI message texts updated (the "not supported" refusal text mentions the
   reviewed versions).
4. Version bump to 0.0.2 + release.

## What the owner's NO means

The app keeps refusing 1203 maps with a clear message; players use the
community Bzn1203To1192 tool for text-format 1203 maps in the meantime.
Nothing else changes.

## Risk either way

- YES risk: a 1203 map that matches 1196 shapes today but relies on a
  behavior difference we have not observed (no evidence of one; the live 185
  parse is the direct counter-evidence).
- NO risk: none technically; convenience only.


---

## Resolution (v0.0.2)

Decision delegated to the agent by goal authority (DEC line in the SAIPEN
LOG, 2026-12-05): **YES** — 1203 accepted as a conversion source.

- Gate change: `tools/bzn_compat.py` version tuple now
  `(1196, 1197, 1200, 1203)`; strict record shapes untouched.
- Regression pair: new binary/text 1203 fixtures FAILed against the previous
  engine and PASS after the change; 1195/1204 refusal control stayed green
  on both sides.
- Real-map evidence: Lilypad.bzn (1203, 36,053 B) converts to 185 and
  restores byte-exactly; sidecar records source version 1203.
- Shipped in v0.0.2.
