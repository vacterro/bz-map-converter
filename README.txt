BZN MAP COMPATIBILITY CONVERTER v0.0.2
======================================

Makes newer Battlezone Combat Commander maps work on the public
2.0.185 game version - and restores the exact originals afterwards.

HOW TO USE
----------

1. Extract this ZIP anywhere you like.
2. Open BZN_Map_Compatibility_Converter.exe.
3. Drag your map (.bzn file) or your whole map folder into the window.
4. Click CONVERT MAP.
5. Click OPEN OUTPUT FOLDER.

Your original files are never modified. The converted copy appears in a
new folder next to your map (for example  MyMap.bzn  ->  MyMap_185\).
If the map folder contains terrain saved by a newer game build
(terrain version 6), it is downgraded automatically to the version
185 understands.

RESTORE THE ORIGINAL
--------------------

1. Select the converted .bzn map (drag it into the window).
2. Click RESTORE ORIGINAL.
3. The exact original map is written to a separate folder.

Keep the small .bzn.compat.json file next to the converted map - it is
the restoration key. If it is missing, use the file picker to select it.

ALREADY-COMPATIBLE MAPS
----------------------

If a map already works on 2.0.185, the converter tells you so and does
not claim any changes.

ADVANCED (optional)
------------------

The Advanced link reveals the later layout target (engine schema 200)
and an ejection-ratio field used only when adding ejectRatio to a
genuinely old map. Ordinary 185 conversion never needs these.

SYSTEM REQUIREMENTS
-------------------

Windows 10 or 11, 64-bit. No installation, no Python, no internet,
no administrator rights. The program works completely offline.

SUPPORT
-------

If a map fails to convert, use "Show Technical Details" and send the
copied text to the map community. Nothing about your original files
can be damaged by this tool: it never writes to them.
