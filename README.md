<div align="center">

# BZN Map Compatibility Converter

**Newer Battlezone maps. Classic public build. No command line.**

A portable Windows utility for converting supported Battlezone Combat Commander maps to **2.0.185**.

![Platform](https://img.shields.io/badge/Windows-10%20%2F%2011-75663D?style=flat-square&logo=windows&logoColor=white)
![Architecture](https://img.shields.io/badge/Architecture-x64-75663D?style=flat-square)
![Target](https://img.shields.io/badge/BZCC-2.0.185-D4C89A?style=flat-square)
![Portable](https://img.shields.io/badge/Portable-No%20installation-4B6948?style=flat-square)
![Offline](https://img.shields.io/badge/Offline-100%25-4B6948?style=flat-square)

**[Downloads / Releases](https://github.com/vacterro/bz-map-converter/releases)** · [Quick start](#quick-start) · [Compatibility](#compatibility) · [Report an issue](https://github.com/vacterro/bz-map-converter/issues)

<img src="docs/screenshot.png" alt="BZN Map Compatibility Converter desktop application" />

*Drop a map. Convert it. Play.*

</div>

---

## What is this?

Maps saved in newer builds of Battlezone Combat Commander can contain fields that the public **2.0.185** game does not understand. Even if two maps report the same format version, their internal layouts may differ.

This tool converts the supported newer layouts into the format understood by 2.0.185, without editing your original files. It is designed for **players and map makers**, not programmers.

- **Drag and drop** a single `.bzn` file or an entire map folder.
- **Convert complete map packs**, including supported terrain downgrades.
- **Keep your originals** untouched; the program writes separate copies.
- **Restore original BZN bytes** using the generated restoration metadata.
- **Run offline** with no installation, Python, administrator rights or internet connection required.

## Quick start

> [!TIP]
> Most users only need the five steps below. Leave Advanced settings alone.

| Step | What to do |
| :---: | --- |
| **01** | Open the [Releases page](https://github.com/vacterro/bz-map-converter/releases) and download the portable ZIP when available. |
| **02** | Extract the ZIP and open **BZN_Map_Compatibility_Converter.exe**. |
| **03** | Drag your `.bzn` file or your complete map folder into the window. |
| **04** | Leave the target set to **Battlezone 2.0.185 (Public)** and click **CONVERT MAP**. |
| **05** | Click **OPEN OUTPUT FOLDER** to find your converted files. |

If there is no portable ZIP on the Releases page yet, a packaged download has not been confirmed there. Developers can build it using the instructions below.

### Where are my files?

The converter creates a separate output folder next to your input. For example:

```text
Before                          After
Maps/                           Maps/
└── MyMap/                      ├── MyMap/          (original, untouched)
    ├── MyMap.bzn               └── MyMap_185/      (converted copy)
    ├── MyMap.ter                   ├── MyMap.bzn
    └── textures/                   ├── MyMap.bzn.compat.json
                                    ├── MyMap.ter
                                    └── textures/
```

The example shows a complete map-folder conversion. Original filenames and the relative directory structure are retained.

> [!IMPORTANT]
> For maps with custom terrain, textures, sky, water or other supporting files, select the **whole map folder**, not just the BZN. Single-file conversion does not automatically collect external assets. Use the converted copy in your normal Battlezone map installation or distribution workflow.

## Compatibility

| Format / feature | Support |
| --- | --- |
| Game target | **Battlezone Combat Commander 2.0.185 (Public)** |
| BZN map versions | 1196, 1197, 1200, 1203 (reviewed layouts only) |
| Save type | `saveType = 0` |
| BZN encoding | Binary and text |
| Later craft fields | `ejectRatio` and reviewed `isDamped` layouts |
| Terrain | Supported version 6 → version 5 downgrade |
| Input | Individual BZN files and recursive map folders |
| Already compatible maps | Reported as unchanged |
| Other layouts / unsupported formats | Rejected rather than guessed |

The terrain downgrade addresses newer terrain files such as those saved by 2.0.206+ builds. It removes the newer per-cluster field, which is zero-filled in the reviewed samples. This is not a general-purpose converter for every possible terrain layout.

The BZN converter preserves unrelated map data, including geometry, transforms, paths, object identifiers, terrain references and the mission DLL name. It does not convert arbitrary mission DLLs, mods or missing game assets, and format compatibility alone does not guarantee every custom mission will run.

## Restore an original map

1. Select the converted `.bzn` file.
2. Keep its matching `.bzn.compat.json` file beside it, or select that file when prompted.
3. Click **RESTORE ORIGINAL**.
4. Find the restored map in the separate output folder.

The restoration process verifies the original BZN bytes against the recorded SHA-256 checksum. Modified converted maps are refused when their recorded restoration data no longer matches.

> [!WARNING]
> The restoration key is specific to the converted BZN. Keep it with the map. Restoration does not undo an entire map-folder conversion or reverse a terrain downgrade; keep your original map pack as well.

## Troubleshooting

<details>
<summary><b>Windows SmartScreen shows a warning</b></summary>

The executable is currently unsigned. Windows may show an unknown-publisher warning. Only run a copy obtained from a source you trust; verify the release checksum when provided.

</details>

<details>
<summary><b>The converter says my map is already compatible</b></summary>

No BZN format change was needed. This is a valid result, not a conversion failure.

</details>

<details>
<summary><b>The map fails to convert</b></summary>

Use **Show Technical Details** and copy the error into a [GitHub issue](https://github.com/vacterro/bz-map-converter/issues). Include the source game version, target and whether you selected an individual map or a folder. Unsupported layouts are rejected rather than modified blindly.

</details>

<details>
<summary><b>The converted map still does not load in the game</b></summary>

Make sure you converted the complete map folder and have all required mods, mission DLLs and assets installed. The utility converts supported file layouts; it cannot supply missing dependencies.

</details>

<details>
<summary><b>What are the Advanced settings?</b></summary>

Advanced exposes the later layout target (engine schema 200) and an explicit ejection ratio between 0.0 and 1.0, used when adding the field to a genuinely old map. Neither option is needed for ordinary 185 conversion.

</details>

## System requirements

| | |
| --- | --- |
| Operating system | Windows 10 or Windows 11 |
| Architecture | 64-bit |
| Installation | None |
| Internet / administrator rights | Not required |
| Python | Not required for the packaged EXE |

## For developers

<details>
<summary><b>Source code, build and verification</b></summary>

| Path | Purpose |
| --- | --- |
| [app/](app/) | Desktop GUI, drag-and-drop, service and engine bridge |
| [tools/bzn_compat.py](tools/bzn_compat.py) | BZN conversion and restoration engine; also usable as a CLI |
| [tools/ter_v6_to_v5.py](tools/ter_v6_to_v5.py) | Terrain downgrade |
| [tests/](tests/) | Conversion, filesystem safety and GUI tests |
| [scripts/](scripts/) | Release build and verification |

Build on Windows with Python, PyInstaller and PowerShell available:

```powershell
pwsh scripts/Build-Release.ps1
pwsh scripts/Test-Release.ps1
```

The build script runs the test suite by default, creates the standalone executable, packages the portable ZIP and records SHA-256 checksums. Build and verification receipts are generated in `dist/`.

The application version in the current source is **0.0.1**.

</details>

---

<div align="center">

**VRV Tools · [VACTERRO](https://github.com/vacterro)**

Made for the Battlezone community.

[Releases](https://github.com/vacterro/bz-map-converter/releases) · [Issues](https://github.com/vacterro/bz-map-converter/issues) · [Source code](https://github.com/vacterro/bz-map-converter)

</div>
