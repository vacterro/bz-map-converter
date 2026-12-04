# BZN Map Compatibility Converter

![Application screenshot](docs/screenshot.png)

**Makes newer Battlezone Combat Commander maps work on the public 2.0.185
game version — and restores the exact originals afterwards.**

A standalone Windows program for players and map creators. No Python, no
installation, no internet.

## How to use

1. Extract the release ZIP.
2. Open `BZN_Map_Compatibility_Converter.exe`.
3. Drag your map (`.bzn`) or your whole map folder into the window.
4. Click **CONVERT MAP**.
5. Click **OPEN OUTPUT FOLDER**.

Your original files are never modified. Converted copies appear in a new
folder next to the input (`MyMap.bzn` → `MyMap_185\`), keeping the original
map filenames and all terrain, sky, water and texture assets.

Map folders saved by newer game builds (terrain version 6) are downgraded
automatically to the terrain version 185 understands; the downgrade removes
only the newer per-cluster field, which is zero-filled in every reviewed
map, so nothing visible is lost.

## Restore the original

Select the converted map and click **Restore Original**. The exact original
bytes are written to a separate folder, verified against the recorded
SHA-256. Keep the small `.bzn.compat.json` next to the converted map: it is
the restoration key. A map edited after conversion is refused, because
stale offsets would corrupt it.

## What it converts

- Battlezone `.bzn` maps, versions 1196, 1197 and 1200 (`saveType = 0`),
  binary and text
- The later-only `ejectRatio` and reviewed `isDamped` fields
- Single maps and complete map packs (folders), recursively
- Terrain version 6 → version 5 downgrade for 2.0.206+ saves
- Already-compatible maps are reported honestly as unchanged

Unsupported formats are refused safely — the converter never guesses.

## Advanced (collapsed)

The later layout target (engine schema 200) and an explicit ejection ratio
(0.0–1.0) for genuinely old maps. Ordinary 185 conversion never needs them.

## For developers

- Conversion engine: `tools/bzn_compat.py` (reviewed implementation, also
  usable as a CLI), terrain downgrade: `tools/ter_v6_to_v5.py`
- Source layout: `app/` (engine bridge, service, Win32 drag-and-drop, GUI),
  `tests/` (engine parity, filesystem safety, GUI), `scripts/` (build)
- Build: `pwsh scripts/Build-Release.ps1` — runs the suite, builds the
  onefile exe, assembles and hashes the portable ZIP
- Verify the packaged release: `pwsh scripts/Test-Release.ps1`
- Release evidence: `dist/build-receipt.json`, `dist/test-receipt.json`

The executable is not signed; Windows SmartScreen may show its usual
prompt for unknown publishers. The program makes no network connections
and stores no settings outside its own output folders.
