# Changelog

## v0.0.2 — 2026-12-05

- BZN version 1203 (written by 2.0.206+ editors) is now accepted as a
  conversion source, next to 1196/1197/1200. Strict record shapes are
  unchanged: a 1203 binary that uses newer, unreviewed records is still
  refused, never silently mis-converted. Restore returns the exact 1203
  bytes via the sidecar (source version recorded).
- Regression pair recorded: the new 1203 fixtures failed against the
  previous engine and pass with the one-line gate change; 1195/1204 stay
  refused.
- Verified on the real map: Lilypad.bzn (1203, 36,053 B) converts and
  restores byte-exactly through the production engine.
- Packaged `--self-test` now exercises a 1203 map end to end.

## v0.0.1 — 2026-12-04

Initial release.

- Portable all-in-one Windows GUI (`BZN_Map_Compatibility_Converter.exe`):
  drag a `.bzn` file or a whole map folder, press CONVERT, open the output.
- Converts supported newer BZN layouts (1196/1197/1200, `saveType 0`, binary
  and text) for the public 2.0.185 build by removing the newer `ejectRatio`
  and reviewed `isDamped` craft fields; originals are never modified.
- Map folders: terrain version 6 is downgraded to version 5 for 185
  (v6-only per-cluster layer overrides are not representable in v5; reviewed
  maps did not use them).
- RESTORE ORIGINAL rebuilds the exact original bytes, hash-verified against
  the `.bzn.compat.json` sidecar.
- Byte parity with the reviewed developer CLI engine: 31 automated tests
  and a 10/10 real-map corpus check.
- Known limits: EXE is unsigned (SmartScreen may warn); BZN 1203 is refused
  pending an engine review decision; in-game acceptance on a 2.0.185 client
  is pending manual verification.
