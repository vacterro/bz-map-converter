# Map Compatibility Converter

**Make newer Battlezone maps readable by the public 2.0.185 game version.**

## 1. What does this tool do?

Think of a map as a box of LEGO pieces with an instruction sheet. Newer game builds put a few extra instructions in the box. Version 2.0.185 does not understand those instructions and can read the rest of the map incorrectly.

This tool makes a separate copy of the map and removes only the recognized extra fields (`ejectRatio` and, where present, `isDamped`). It saves the removed information in a small JSON file so the original map can be restored exactly.

- Your original map is never overwritten.
- The converted map keeps its original filename.
- Terrain, geometry, objects, paths and other unrelated map data are preserved.
- You can convert a single map or a complete map pack.
- Both text and binary BZN versions 1196, 1197, 1200 and 1203 are supported (`saveType = 0`). Other versions are rejected.

## 2. What do I need?

- Windows and PowerShell (the examples below use Windows paths).
- Python 3.10 or newer: https://www.python.org/downloads/
- A `.bzn` map or a folder containing maps.

No additional Python packages are needed. Regular Workshop players do **not** need Python or this converter to play the prepared maps. The tool is for map makers and package maintainers.

## 3. First-time setup

1. Extract this ZIP into `C:\MapConverter` (or any folder you prefer).
2. Install Python if you do not already have it. If the installer offers **Add Python to PATH**, enable it.
3. Open the extracted `MapConverter` folder in File Explorer. You should see `README.md` and the `tools` folder.
4. Click the File Explorer address bar, type `powershell`, and press Enter.
5. Run:

   ```powershell
   python --version
   ```

   If the result is Python 3.10 or newer, you are ready. If `python` is not recognized or opens the Microsoft Store, try `py --version`. If that reports a suitable version, replace `python` with `py` in the commands below. Otherwise, install Python and reopen PowerShell.

## 4. Convert one map to 2.0.185 (the usual workflow)

Create a folder named `input` inside your extracted converter folder. Copy your original map into it. In this example the map is named `MyMap.bzn`.

Your folder should look like this:

```text
MapConverter/
  README.md
  tools/
    bzn_compat.py
  input/
    MyMap.bzn
```

Optional: check what the converter recognizes in the map. This does not change anything:

```powershell
python tools/bzn_compat.py inspect "input/MyMap.bzn"
```

Now convert it:

```powershell
python tools/bzn_compat.py convert "input/MyMap.bzn" --to 185 --output-dir "output"
```

The tool creates the output folder automatically. After a successful conversion:

```text
MapConverter/
  input/
    MyMap.bzn                   <- untouched original
  output/
    MyMap.bzn                   <- converted map for 2.0.185
    MyMap.bzn.compat.json       <- restoration information
```

**Keep both output files.** The `.compat.json` file is the key to restoring the original map. The game itself does not need this JSON file to read the converted map.

Use the converted `.bzn` in the appropriate game map folder, together with the map's original terrain and other required assets. Do not rename the BZN casually: the game may use the mission filename stored inside it. If you have a complete map folder, the next method is easier.

## 5. Convert an entire map pack (recommended for complete map folders)

Suppose your original pack is in `C:\Maps\OriginalPack`. Run:

```powershell
python tools/bzn_compat.py convert-pack "C:/Maps/OriginalPack" --to 185 --output-dir "C:/Maps/ConvertedPack"
```

That's it. The converter walks the folder and its subfolders, converts the supported `.bzn` files, and copies other asset files without changing their contents. Restoration JSON files are produced or retained for the converted maps.

Use the resulting `ConvertedPack` as your converted copy. Keep the original pack as a backup.

Important:

- The source and destination must be separate, non-overlapping folders. Do not put `ConvertedPack` inside `OriginalPack` (or vice versa).
- Prefer a new, empty destination folder. Different existing output files will not be overwritten.
- If an unsupported or malformed map is detected during preflight, the pack conversion refuses to start writing results. This is not a promise of atomic writes if a disk or permissions error occurs later.
- External dependencies not present in the source folder are not downloaded or created by this command.

## 6. Restore the exact original map

If you converted a map and want its original bytes back, keep the converted map and its matching JSON file together:

```powershell
python tools/bzn_compat.py restore "output/MyMap.bzn" --output-dir "restored"
```

You will get `restored/MyMap.bzn`, which is checked against the original SHA-256 hash and size. The tool also creates a new companion JSON file. Your converted map remains untouched.

If the JSON file is stored somewhere else, point to it explicitly:

```powershell
python tools/bzn_compat.py restore "output/MyMap.bzn" --output-dir "restored" --metadata "proofs/MyMap.bzn.compat.json"
```

For packaged VRV maps, look for the matching proof under `VRV Documents/MapCompatibility/<folder>/`. Replace `proofs/MyMap.bzn.compat.json` with the actual path.

**Do not edit or resave the converted map before attempting an exact restoration.** Even a small change invalidates the stored hash. The tool deliberately refuses to apply old restoration offsets to a changed file.

## 7. Convert a genuinely old map to a later layout (advanced)

If you have the original compatibility JSON from a newer map, use `restore` instead of guessing its old settings.

If the map really was made in the old layout and never had an `ejectRatio`, you must choose a value from 0 to 1 when adding that field. Example:

```powershell
python tools/bzn_compat.py convert "input/MyMap.bzn" --to 200 --eject-ratio 0.5 --output-dir "later"
```

`200` is the converter's label for the later craft layout. `0.5` is an example, not a universal recommended gameplay setting. This command does not synthesize missing `isDamped` data or implement every feature of a newer engine. It is not a guarantee of compatibility with every later game build.

## 8. How do I know it worked?

A successful command prints a JSON result in PowerShell, including information such as:

| Field | What it means |
| --- | --- |
| `file` | The path to the output map (or inspected input). |
| `schema` | `185` = recognized old craft layout; `200` = recognized later fields; `mixed` = mixed craft layouts; `shared` = no distinguishing recognized fields. |
| `later_crafts` | Number of recognized craft records still containing the newer ejection field. |
| `damping_fields` | Number of recognized newer damping mask fields. |
| `changed_fields` | Number of recorded field changes in the conversion proof. A repeated conversion can retain the original proof. |
| `sha256` | A fingerprint of the output file. |

For an output converted to 185, `later_crafts` and `damping_fields` should both be zero. A `shared` result can also be valid. Inspect the result again if you want to check:

```powershell
python tools/bzn_compat.py inspect "output/MyMap.bzn"
```

Then test the actual map in public 2.0.185. Loading successfully is not the same as proving that every mission or multiplayer feature behaves correctly. For multiplayer maps, test with two clients as well.

## 9. Something went wrong?

| Problem | What to do |
| --- | --- |
| `python` is not recognized | Install Python 3.10+ and reopen PowerShell, or try `py`. |
| `can't open file ... bzn_compat.py` | Open PowerShell in the extracted folder containing `tools`. |
| File not found | Check the map path and extension. Keep quotation marks around paths containing spaces. |
| Existing different output will not be overwritten | Use a new output folder, e.g. `output2`. |
| Input overwrite is forbidden | Choose an output folder different from the source map's folder. |
| Source and output pack directories must not overlap | Put them in separate sibling folders. |
| Only reviewed BZN versions ... supported | This map format is outside the supported range. Do not force it. |
| Unrecognized craft physics sequence / other record errors | The layout could not be safely recognized. Keep the original and report the error to the maintainer. |
| Restoration requires the compatibility sidecar | Locate the matching `.bzn.compat.json` and use `--metadata` if needed. |
| Input changed after conversion | Use the untouched converted copy that matches the JSON, or convert the original again. Do not bypass the hash check. |
| Adding ejectRatio ... requires ... explicit value | Use the matching sidecar or, for a genuinely old map, choose an explicit `--eject-ratio`. |
| Map still fails to load | Check terrain, textures, ODFs, mission DLLs and other dependencies. The converter does not repair unrelated map or game problems. |

For built-in help:

```powershell
python tools/bzn_compat.py --help
```

## 10. For Workshop players

If you are simply playing the prepared VRV Workshop item, you do not need to follow the conversion steps above. The supplied native startup preparation is intended to prepare runtime copies automatically. The compatibility metadata is for maintainers and restoration, not a separate player installation step.

---

**Remember:** Original map = backup. Converted map = playable copy for the older layout. JSON file = exact restoration key. Keep all three.
