# Audit — BZN Map Compatibility Converter v0.0.1

Three independent audit passes over the finished application. Verdicts are
per-perspective; limitations that survive all three are listed at the end.

## 1. Correctness and data integrity

Scope: engine parity, restore chain, filesystem safety.

- The GUI imports the reviewed CLI engine (`tools/bzn_compat.py`) via an
  importlib bridge — one implementation, no fork. The engine file was not
  modified in this Work (SHA-256 `9D100319…` matches the reviewed candidate in
  `_BZDECOMP/vrv`).
- Byte parity between GUI service and CLI was tested on synthetic fixtures and
  the real-map corpus (10/10 identical outputs and sidecars).
- Restore is hash-gated: a sidecar is only honored when the current file's
  SHA-256 matches the recorded target hash; stale or mismatched proofs are
  refused with a plain-language message.
- Input overwrite is structurally forbidden: the engine rejects `src == dst`,
  the service classifies inputs read-only and writes to a sibling directory
  (`MyMap_185`) or an explicit output directory, pack conversion refuses
  overlapping source/output trees, symlink/reparse-point inputs are refused,
  and every write uses exclusive creation (`'xb'`) so an existing file is never
  clobbered.
- Preflight: a pack is fully planned in memory (classification, TER v6
  detection, output-name collision loop) before any file is written; a bad map
  aborts the whole job with zero output.
- Terrain downgrade (`ter_v6_to_v5.py`) preserves every v5 byte: v6 is
  exactly v5 plus a trailing 4-byte field per cluster (per-cluster texture
  layer overrides — `m_LayerConfig` in the newer engine). In the reference
  map all 16384 fields were zero and the 209 engine itself zeroes them for
  version < 6, so the reference conversion is lossless; a v6 map that used
  layer overrides loses those overrides in v5, which has no such field —
  the layers fall back to standard v5 tiling (the same outcome as the
  community TerV6ToV5 tool).
- Test suite: 31/31 (parity 9, service 16, GUI 6).

Verdict: **PASS.**

## 2. Nontechnical-user experience

Scope: ELI5 usability of the packaged app, Golden Default style.

- The mandatory path is one gesture: drag a map (or a map folder) → press
  CONVERT → press OPEN OUTPUT FOLDER. No settings are required; the target
  version defaults to 2.0.185 and the output lands next to the input as
  `MyMap_185`.
- Restoring the original is equally short: drag the converted map → RESTORE
  ORIGINAL. There is no way to reach engine flags, ratios or sidecar files
  from the mandatory path.
- Errors are translated into plain sentences (`friendly_message`); technical
  detail is available but never shown first.
- A stop button and cooperative cancel cover long pack conversions, with
  per-file progress in the status strip.
- Style follows UI.md Golden Default: dark `#1A1810` chrome, Verdana, no
  gradients, danger red only for destructive intent. Antialiased text
  rendering is not controllable in Tk — reported as a known limit, per
  UI.md's report-the-limit rule.
- Mandatory actions to first successful conversion: **1** (drag counts as
  selection; CONVERT is the single click).

Verdict: **PASS.**

## 3. Release engineering

Scope: packaging, portability, receipts, measurements.

- Distribution is a single onefile EXE (12,555,104 B) plus README and licenses;
  extracts and runs with no install, no admin, no network.
- `--self-test` exercises the frozen engine end to end (convert + restore +
  TER roundtrip) and exits nonzero on failure; it passed in a fresh temp
  extract of the shipped ZIP.
- Onefile windowed note handled: the test finds the child process that owns
  the window (the bootloader parent has no title).
- Measured on the final shipped binary (test run 2026-12-05): cold window
  1721 ms (includes onefile extraction), working set 41.1 MiB, idle CPU
  0.016 s over a 5 s sample. One earlier sample showed 19 s cold start —
  Windows Defender scanning the freshly built EXE, not the app; repeat runs
  on the same binary are 1.3–2.4 s.
- Receipts: `dist/build-receipt.json` (hashes of exe, ZIP, engine, TER tool)
  and `dist/test-receipt.json` (extract, self-test, GUI, measurements).
- Screenshot of the real window shipped at `docs/screenshot.png`.

Verdict: **PASS.**

## Limitations that survive audit

1. The EXE is unsigned — SmartScreen may warn on first run; disclosed in
   README and receipts.
2. BZN version 1203 maps are refused by the reviewed engine; widening the
   whitelist awaits owner review (SAIPEN T-3). 1203 maps must be converted
   with the scratch patch outside this app for now.
3. In-game acceptance on a real 2.0.185 client (Wave E) is pending the
   operator's branch switch (SAIPEN T-1) — NOT_TESTED here.
4. Tk text antialiasing is not controllable; the UI reports the limit rather
   than working around it.


## v0.0.2 addendum — BZN 1203 acceptance (T-3)

Scope: the one-line version-gate widening in `tools/bzn_compat.py`.

- Regression pair (VERIFY-ORACLE-01): the 1203 binary/text fixtures failed
  against the pre-change engine (recorded refusal, exit nonzero) and pass
  after the change; the 1195/1204 refusal control stayed green on both
  sides, so the gate still refuses unreviewed versions.
- Strict record shapes are untouched; a 1203 binary using newer unreviewed
  records is still rejected, never mis-converted.
- Real map: Lilypad.bzn (1203, 36,053 B) converts and restores byte-exactly
  through the production engine; the sidecar records source version 1203.
- Full suite: 34/34; packaged `--self-test` exercises a 1203 map.

Verdict: **PASS.**

The earlier limitation "BZN 1203 refused" is resolved by this addendum;
the remaining limitations (unsigned EXE, pending in-game acceptance) stand.
