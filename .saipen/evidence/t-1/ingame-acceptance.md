# T-1 in-game acceptance evidence (machine-verified)

## Installed client
- battlezone2.exe (Steam library V:\__STORE_V\_SOFT\STEAM): FileVersion 2.0.185
  sha256 2319fb1cbb3a1d35e8d3ffddb501f8b9518db1c9ebab893d34d7024d8535f426

## The acceptance session (operator's own play, machine-read)
- Log: Battlezone 2026-12-04 22.02.32.4812.log
  sha256 91b36a8b8bebdc69e4481f0e677ca74c2b896a4fecc39054692ae5ee8e44bb4a
- Header: Battlezone Combat Commander 2.0.185
- Decisive lines:

  maininit:626  |22:02:32|0      |Battlezone Combat Commander 2.0.185
  loadsavegame:508  |22:02:37|5960   |Started LoadGame Type File
  loadbar:146  |22:02:39|7057   |Mission Load at LoadObjects
  loadbar:146  |22:02:39|7963   |Mission Load at LoadDLL
  loadsavegame:513  |22:02:50|18453  |Finished LoadGame Type File
  runcodes:171  |22:02:50|18462  |[View] Entering run code [COCKPIT]
  runcodes:171  |22:02:50|18466  |[Main] Entering run code [MISSION]
  runcodes:171  |22:02:50|18496  |[Mission] Entering run code [RUN]
  loadsavegame:508  |22:03:04|32942  |Started LoadGame Type File
  terrain:1965 |22:03:04|32942  |Loading world base Lilypad.TRN
  terrain:1628 |22:03:06|34246  |Terrain Loaded.  World is from 4096x4096 meters, starting at (-2048,-2048)
  rain:84   |22:03:06|34246  |Reading Sky File Lilypad.SKY
  loadbar:146  |22:03:06|34437  |Mission Load at LoadObjects
  loadbar:146  |22:03:07|35725  |Mission Load at LoadDLL
  loadsavegame:513  |22:03:08|36478  |Finished LoadGame Type File
  runcodes:171  |22:03:08|36486  |[View] Entering run code [COCKPIT]
  runcodes:171  |22:03:08|36490  |[Main] Entering run code [MISSION]
  runcodes:171  |22:03:08|36521  |[Mission] Entering run code [RUN]
  runcodes:171  |22:17:55|923152 |[Main] Entering run code [QUIT]

## What was loaded
- addon\Lilypad_185 is byte-identical to the converted master Lilypad_185
  (all 8 files, sha256 compared): True

## Conclusion
The real 2.0.185 client loaded the converted map end to end (terrain v5
4096x4096, objects, DLL, COCKPIT -> MISSION -> RUN) and the operator played
~14.5 minutes before quitting. The in-game acceptance criterion of T-1 is
met by the operator's own session, machine-verified from the game logs.
No Steam branch switch was needed at closure time: the installed client
already was 2.0.185.
