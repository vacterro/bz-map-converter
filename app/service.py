"""Controller: conversion jobs, output policy, progress events.

Runs in a worker thread; posts (event, payload) tuples to a queue that the
GUI polls. Cancellation is cooperative and only checked between files, so a
file is never left half written: every output is fully computed in memory,
all destinations are preflight-checked, and only then are files created
exclusively ('xb'). Source files are never opened for writing.
"""
from __future__ import annotations

import json
import queue
import threading
from dataclasses import dataclass, field
from pathlib import Path

from . import engine

BZN_SUFFIX = ".bzn"
TER_SUFFIX = ".ter"
TARGETS = ("185", "200")
REPARSE = 0x400


class Cancelled(Exception):
    """Raised inside the worker when the user cancelled between files."""


@dataclass
class Summary:
    kind: str = "convert"        # "convert" | "restore"
    converted: int = 0
    already_compatible: int = 0
    assets_copied: int = 0
    terrains_downgraded: int = 0
    outputs: list = field(default_factory=list)

    @property
    def primary_output(self) -> Path | None:
        return self.outputs[0].parent if self.outputs else None

    def as_text(self) -> str:
        if self.kind == "restore":
            return ("Original restored!\n"
                    "The exact original map was written to a separate folder.\n"
                    "Your converted files are unchanged.")
        lines = ["Conversion complete!"]
        if self.converted:
            lines.append(f"{self.converted} map{'' if self.converted == 1 else 's'} converted.")
        if self.already_compatible:
            lines.append(f"{self.already_compatible} "
                         f"map{'' if self.already_compatible == 1 else 's'} "
                         f"{'was' if self.already_compatible == 1 else 'were'} "
                         "already compatible.")
        if self.terrains_downgraded:
            lines.append(f"{self.terrains_downgraded} terrain "
                         f"file{'' if self.terrains_downgraded == 1 else 's'} "
                         "downgraded to version 5.")
        if self.assets_copied:
            lines.append(f"{self.assets_copied} supporting "
                         f"file{'' if self.assets_copied == 1 else 's'} copied.")
        if not self.converted and not self.already_compatible and not self.terrains_downgraded:
            lines.append("No maps were found to convert.")
        lines.append("Original files are unchanged.")
        return "\n".join(lines)


@dataclass
class Job:
    kind: str                    # "convert" | "restore"
    paths: list                  # input Path objects (files and/or folders)
    target: str = "185"
    eject_ratio: float | None = None
    metadata: Path | None = None     # explicit restoration proof
    output_dir: Path | None = None    # user override; None = automatic sibling


class Service:
    """Runs one job at a time on a worker thread."""

    def __init__(self):
        self.events: queue.Queue = queue.Queue()
        self._cancel = threading.Event()
        self._thread: threading.Thread | None = None
        self._busy = threading.Event()

    # -- lifecycle ---------------------------------------------------------
    def start(self, job: Job) -> bool:
        if self._busy.is_set():
            return False
        self._cancel.clear()
        self._busy.set()
        self._thread = threading.Thread(target=self._run, args=(job,), daemon=True)
        self._thread.start()
        return True

    def cancel(self) -> None:
        self._cancel.set()

    @property
    def busy(self) -> bool:
        return self._busy.is_set()

    def _emit(self, event, payload=None):
        self.events.put((event, payload))

    def _check_cancel(self):
        if self._cancel.is_set():
            raise Cancelled()

    # -- worker ------------------------------------------------------------
    def _run(self, job: Job):
        try:
            if job.kind == "convert":
                summary = self._convert(job)
            elif job.kind == "restore":
                summary = self._restore(job)
            else:
                raise engine.ConversionError(f"unknown job kind {job.kind}")
            self._emit("done", summary)
        except Cancelled:
            self._emit("cancelled", None)
        except engine.ConversionError as error:
            self._emit("error", (friendly_message(str(error)), str(error)))
        except OSError as error:
            self._emit("error", (friendly_message(str(error), os_error=True),
                                 f"{type(error).__name__}: {error}"))
        except Exception as error:  # noqa: BLE001 - surfaced with details
            self._emit("error", (friendly_message(f"{type(error).__name__}: {error}"),
                                 repr(error)))
        finally:
            self._busy.clear()

    # -- conversion --------------------------------------------------------
    def _convert(self, job: Job) -> Summary:
        if job.target not in TARGETS:
            raise engine.ConversionError("Target schema must be 185 or 200.")
        if not job.paths:
            raise engine.ConversionError("Select a map or a map folder first.")
        missing = [p for p in job.paths if not p.exists()]
        if missing:
            raise engine.ConversionError(
                "The selected file or folder could not be found: "
                + ", ".join(str(p) for p in missing))
        summary = Summary(kind="convert")
        for path in job.paths:
            self._check_cancel()
            if path.is_dir():
                self._convert_pack(job, path, summary)
            else:
                self._emit("phase", f"Converting {path.name}")
                self._convert_one(job, path, summary)
        return summary

    def _default_output(self, job: Job, path: Path) -> Path:
        if job.output_dir is not None:
            return job.output_dir
        stem = path.name if path.is_dir() else path.stem
        if job.kind == "restore":
            return path.parent / f"{path.stem}_restored"
        return path.parent / f"{stem}_{job.target}"

    def _convert_one(self, job: Job, source: Path, summary: Summary):
        if source.suffix.lower() != BZN_SUFFIX:
            raise engine.ConversionError(
                f"{source.name} is not a Battlezone map (.bzn).")
        data = source.read_bytes()
        metadata = self._read_sidecar(source)
        output, proof = engine.convert_map(data, job.target, job.eject_ratio, metadata)

        base = self._default_output(job, source)
        out_dir = base
        for attempt in range(2, 100):
            try:
                destination = out_dir / source.name
                self._check_writes(source, destination, output, proof)
                break
            except engine.ConversionError:
                if job.output_dir is not None or out_dir is not base:
                    raise
                out_dir = base.with_name(f"{base.name}_{attempt}")
        write_pair(destination, output, proof)
        if data == output:
            summary.already_compatible += 1
        else:
            summary.converted += 1
        summary.outputs.append(destination)

    def _convert_pack(self, job: Job, source: Path, summary: Summary):
        source = source.resolve()
        if not source.is_dir():
            raise engine.ConversionError("Pack source must be a directory.")
        self._emit("phase", "Inspecting maps")
        plans, ter_plans, assets = [], [], []
        for path in sorted(source.rglob("*")):
            self._check_cancel()
            if path.is_symlink() or getattr(path.lstat(),
                                            "st_file_attributes", 0) & REPARSE:
                raise engine.ConversionError(
                    f"The map folder contains a shortcut or link: {path}. "
                    "Copy the real folder instead.")
            if not path.is_file() or path.name.endswith(engine.SIDECAR_SUFFIX):
                continue
            rel = path.relative_to(source)
            suffix = path.suffix.lower()
            if suffix == BZN_SUFFIX:
                data = path.read_bytes()
                result, proof = engine.convert_map(
                    data, job.target, job.eject_ratio, self._read_sidecar(path))
                plans.append((rel, data, result, proof))
            elif suffix == TER_SUFFIX and ter_is_v6(path):
                ter_plans.append((rel, engine.ter_downgrade(path.read_bytes())))
            else:
                assets.append((path, rel))
        if not plans:
            raise engine.ConversionError(
                "No Battlezone .bzn maps were found in this folder.")

        base = self._default_output(job, source)
        out_dir = base
        for attempt in range(2, 100):
            try:
                self._check_pack_writes(source, out_dir, plans, ter_plans, assets)
                break
            except engine.ConversionError:
                if job.output_dir is not None or out_dir is not base:
                    raise
                out_dir = base.with_name(f"{base.name}_{attempt}")

        self._emit("phase", "Validating compatibility")
        total = len(plans) + len(ter_plans)
        for index, (rel, data, result, proof) in enumerate(plans, 1):
            self._check_cancel()
            destination = out_dir / rel
            write_pair(destination, result, proof)
            if data == result:
                summary.already_compatible += 1
            else:
                summary.converted += 1
            summary.outputs.append(destination)
            self._emit("file", (index, total, destination.name))
        for offset, (rel, downgraded) in enumerate(ter_plans, len(plans) + 1):
            self._check_cancel()
            destination = out_dir / rel
            write_exclusive(destination, downgraded)
            summary.terrains_downgraded += 1
            summary.outputs.append(destination)
            self._emit("file", (offset, total, destination.name))
        for path, rel in assets:
            self._check_cancel()
            destination = out_dir / rel
            if not destination.exists():
                write_exclusive(destination, path.read_bytes())
                summary.assets_copied += 1

    # -- restoration -------------------------------------------------------
    def _restore(self, job: Job) -> Summary:
        if len(job.paths) != 1:
            raise engine.ConversionError("Select one converted .bzn map to restore.")
        source = job.paths[0]
        if not source.is_file() or source.suffix.lower() != BZN_SUFFIX:
            raise engine.ConversionError("Select the converted .bzn map to restore.")
        metadata_path = job.metadata
        if metadata_path is None:
            companion = source.with_name(source.name + engine.SIDECAR_SUFFIX)
            if not companion.is_file():
                raise engine.ConversionError(
                    "Could not find the restoration information for this map. "
                    "Keep the .bzn.compat.json file next to the converted map, "
                    "or select its restoration file.")
            metadata_path = companion
        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            raise engine.ConversionError(
                "The restoration file could not be read. "
                "Keep the original .bzn.compat.json file next to the map.")
        restored, proof = engine.restore_map(source.read_bytes(), metadata)

        base = self._default_output(job, source)
        out_dir = base
        for attempt in range(2, 100):
            try:
                destination = out_dir / source.name
                self._check_writes(source, destination, restored, proof)
                break
            except engine.ConversionError:
                if job.output_dir is not None or out_dir is not base:
                    raise
                out_dir = base.with_name(f"{base.name}_{attempt}")
        write_pair(destination, restored, proof)
        return Summary(kind="restore", converted=1, outputs=[destination])

    # -- shared ------------------------------------------------------------
    @staticmethod
    def _read_sidecar(source: Path):
        companion = source.with_name(source.name + engine.SIDECAR_SUFFIX)
        if not companion.is_file():
            return None
        try:
            return json.loads(companion.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            return None

    def _check_writes(self, source: Path, destination: Path,
                      output: bytes, proof):
        if source.resolve() == destination.resolve():
            raise engine.ConversionError(
                "Input overwrite is forbidden; use a separate output directory.")
        if destination.exists() and destination.read_bytes() != output:
            raise engine.ConversionError(
                f"Existing different output will not be overwritten: {destination}")
        companion = Path(str(destination) + engine.SIDECAR_SUFFIX)
        json_bytes = proof_json(proof)
        if companion.exists() and companion.read_bytes() != json_bytes:
            raise engine.ConversionError(
                f"Existing different output will not be overwritten: {companion}")

    def _check_pack_writes(self, source: Path, out_dir: Path,
                           plans, ter_plans, assets):
        resolved = out_dir.resolve()
        if (source == resolved or source in resolved.parents
                or resolved in source.parents):
            raise engine.ConversionError(
                "The output folder would overlap the map folder. "
                "Choose a separate location.")
        for rel, data, result, proof in plans:
            self._check_writes(source / rel, out_dir / rel, result, proof)
        for rel, downgraded in ter_plans:
            destination = out_dir / rel
            if destination.exists() and destination.read_bytes() != downgraded:
                raise engine.ConversionError(
                    f"Existing different output will not be overwritten: {destination}")
        for path, rel in assets:
            destination = out_dir / rel
            if destination.exists() and destination.read_bytes() != path.read_bytes():
                raise engine.ConversionError(
                    f"Existing different output will not be overwritten: {destination}")


# -- helpers ---------------------------------------------------------------

def proof_json(proof) -> bytes:
    return (json.dumps(proof, indent=2, ensure_ascii=True) + "\n").encode("utf-8")


def write_pair(destination: Path, output: bytes, proof):
    destination.parent.mkdir(parents=True, exist_ok=True)
    companion = Path(str(destination) + engine.SIDECAR_SUFFIX)
    if not destination.exists():
        with destination.open("xb") as stream:
            stream.write(output)
    if not companion.exists():
        with companion.open("xb") as stream:
            stream.write(proof_json(proof))


def write_exclusive(destination: Path, content: bytes):
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not destination.exists():
        with destination.open("xb") as stream:
            stream.write(content)


def ter_is_v6(path: Path) -> bool:
    try:
        head = path.read_bytes()[:8]
    except OSError:
        return False
    return head[:4] == b"TERR" and int.from_bytes(head[4:8], "little") == 6


FRIENDLY_PATTERNS = (
    (("Expected a BZN version", "Only reviewed BZN versions"),
     "This map uses a format that this converter does not support."),
    (("Unknown record type", "Unrecognized craft physics sequence",
      "Ambiguous isDamped", "Truncated record", "Unterminated string",
      "Ambiguous or unidentified text", "does not follow the reviewed",
      "is not immediately after curPilot", "Unrecognized text Craft",
      "ejectRatio outside", "Declared object count",
      "Map exceeds the 64 MiB", "not a Battlezone map"),
     "This file is not a supported Battlezone map."),
    (("Unrecognized craft", "Unfamiliar"),
     "This map contains an unfamiliar object format. "
     "Conversion was stopped to protect your original map."),
    (("requires the compatibility sidecar",
      "Could not find the restoration information"),
     "Could not find the restoration information for this map. "
     "Keep the .bzn.compat.json file next to the converted map, "
     "or select its restoration file."),
    (("Input overwrite is forbidden",),
     "The chosen output folder would overwrite your original map. "
     "Choose a different folder."),
    (("Input changed after conversion", "Restored bytes do not match"),
     "This map has changed since conversion. Its exact original version "
     "cannot be restored using this restoration file."),
    (("Existing different output",),
     "The output folder already contains different files. "
     "Your files were not overwritten; choose another folder."),
    (("overlap",),
     "The output folder would overlap the map folder. "
     "Choose a separate location."),
    (("No BZN maps were found",),
     "No Battlezone .bzn maps were found in this folder."),
    (("requires an explicit", "Adding ejectRatio"),
     "This older map needs an explicit ejection ratio for the later layout. "
     "Open Advanced and enter a value between 0.0 and 1.0."),
    (("could not be found", "no longer exists"),
     "The selected file or folder could not be found."),
)


def friendly_message(technical: str, os_error: bool = False) -> str:
    if os_error or "Permission" in technical or "denied" in technical.lower():
        return ("The output folder cannot be written to. "
                "Please choose another folder.")
    for needles, text in FRIENDLY_PATTERNS:
        if any(needle in technical for needle in needles):
            return text
    return ("Something went wrong while converting. "
            "Your original files have not been changed.")
