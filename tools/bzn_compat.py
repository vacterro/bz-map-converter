"""Convert BZN map craft records between public 185 and later layouts.

Python 3.10+, standard library only. Inputs are never overwritten. The JSON
sidecar allows exact restoration, including the removed float's original bits.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import shutil
import struct
import sys
from dataclasses import dataclass
from pathlib import Path


class ConversionError(ValueError):
    """The input cannot be converted without guessing its structure."""


@dataclass(frozen=True)
class Record:
    offset: int
    kind: int
    declared: int
    payload: bytes
    end: int


@dataclass(frozen=True)
class Craft:
    ordinal: int
    name: str
    sequence: int
    insertion: int
    modern: bool
    ratio_bytes: bytes


HEADER = re.compile(
    rb"\Aversion \[1\] =\r?\n(\d+)\r?\n"
    rb"saveType \[1\] =\r?\n(\d+)\r?\n"
    rb"binarySave \[1\] =\r?\n(true|false)\r?\n"
)
FLOAT = struct.Struct("<f")
MAX_MAP_BYTES = 64 * 1024 * 1024
SIDECAR_SUFFIX = ".compat.json"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def header(data: bytes) -> tuple[int, bool]:
    if len(data) > MAX_MAP_BYTES:
        raise ConversionError("Map exceeds the 64 MiB inspection limit.")
    match = HEADER.match(data)
    if not match:
        raise ConversionError("Expected a BZN version/saveType/binarySave header.")
    if int(match[1]) not in (1196, 1197, 1200, 1203) or int(match[2]) != 0:
        raise ConversionError("Only reviewed BZN versions 1196, 1197, 1200 and 1203 (saveType 0) are supported.")
    return match.end(), match[3] == b"true"


def records(data: bytes, start: int) -> list[Record]:
    result: list[Record] = []
    offset = start
    while offset < len(data):
        if len(data) - offset < 3:
            raise ConversionError(f"Truncated record header at byte {offset}.")
        kind, count = struct.unpack_from("<BH", data, offset)
        if kind > 14:
            raise ConversionError(f"Unknown record type {kind} at byte {offset}.")
        begin = offset + 3
        if kind == 13:
            # This native record stores a NUL-terminated string. Its header
            # records the buffer capacity rather than its current length.
            zero = data.find(b"\0", begin, min(len(data), begin + count))
            if zero < 0:
                raise ConversionError(f"Unterminated string record at byte {offset}.")
            end = zero + 1
        else:
            end = begin + count
        if end > len(data):
            raise ConversionError(f"Truncated record payload at byte {offset}.")
        result.append(Record(offset, kind, count, data[begin:end], end))
        offset = end
    return result


def is_record(items: list[Record], index: int, kind: int, size: int) -> bool:
    return index < len(items) and items[index].kind == kind and len(items[index].payload) == size


def string_at(items: list[Record], index: int) -> tuple[bytes, int] | None:
    if not is_record(items, index, 2, 1):
        return None
    length = items[index].payload[0]
    if length == 0:
        if is_record(items, index + 1, 2, 0):
            return b"", index + 2
        return b"", index + 1
    if not is_record(items, index + 1, 2, length):
        return None
    return items[index + 1].payload, index + 2


def object_headers(items: list[Record]) -> list[tuple[int, bytes, int]]:
    """Return each verified object's body index, class name, and native sequence."""
    result = []
    for index in range(len(items)):
        found = string_at(items, index)
        if found is None:
            continue
        name, cursor = found
        if not name or b"\0" in name or len(name) > 127:
            continue
        if not is_record(items, cursor, 4, 4):
            continue
        sequence = struct.unpack("<I", items[cursor].payload)[0]
        cursor += 1
        if not (is_record(items, cursor, 2, 1) or is_record(items, cursor, 4, 4)):
            continue
        cursor += 1
        # A non-automatic label is serialized before isUser. Labels are not
        # present when the native sequence carries its unnamed-object flag.
        if not sequence & 0x800000:
            label = string_at(items, cursor)
            if label is None:
                continue
            _, cursor = label
        if not is_record(items, cursor, 1, 1):
            continue
        cursor += 1
        if not is_record(items, cursor, 8, 4):
            continue
        cursor += 1
        if not is_record(items, cursor, 12, 64):
            continue
        cursor += 1
        result.append((cursor, name, sequence))
    return result


def binary_crafts(data: bytes, start: int) -> tuple[list[Craft], int]:
    items = records(data, start)
    headers = object_headers(items)
    mission = string_at(items, 0)
    count_index = mission[1] + 3 if mission is not None else len(items)
    if (not is_record(items, count_index, 4, 4)
            or struct.unpack("<I", items[count_index].payload)[0] != len(headers)):
        raise ConversionError("Declared object count does not match complete GameObject records.")
    crafts: list[Craft] = []
    for ordinal, (body, name, sequence) in enumerate(headers, 1):
        end = headers[ordinal][0] if ordinal < len(headers) else len(items)
        # The map-only Craft prefix is abandoned, current/max/add ammo,
        # curPilot. Other object classes use a different prefix. A craft
        # class may save its own fields first (turrets, scavengers, the
        # constructor, pilots, the APC, Scion spires), so the prefix is
        # found where its physics follow it.
        for start in range(body, end):
            if not is_record(items, start, 4, 4):
                continue
            if not all(is_record(items, start + 1 + offset, 5, 4) for offset in range(3)):
                continue
            pilot = string_at(items, start + 4)
            if pilot is None:
                continue
            first_float = cursor = pilot[1]
            while is_record(items, cursor, 5, 4):
                cursor += 1
            float_count = cursor - first_float
            physics = float_count in (7, 8) and all(
                is_record(items, cursor + offset, 9, 12) for offset in range(3))
            if not physics:
                # Only the plain prefix is certain enough to refuse on.
                if start == body:
                    raise ConversionError(
                        f"Unrecognized craft physics sequence for {name!r}, sequence {sequence:x}: "
                        f"{float_count} floats before vectors; conversion refused."
                    )
                continue
            modern = float_count == 8
            ratio = data[items[first_float].offset:items[first_float].end] if modern else b""
            crafts.append(Craft(ordinal, name.decode("latin-1"), sequence,
                                items[first_float].offset, modern, ratio))
            break
    return crafts, len(headers)


TEXT_OBJECT = re.compile(rb"(?m)^\[GameObject\]\r?\n")
TEXT_RATIO = re.compile(rb"(?m)^ejectRatio \[1\] =\r?\n[^\r\n]+\r?\n")
TEXT_PILOT = re.compile(rb"(?m)^curPilot =[^\r\n]*\r?\n")
TEXT_NAME = re.compile(rb"(?m)^objClass = ([^\r\n]+)\r?\n")
TEXT_SEQUENCE = re.compile(rb"(?m)^seqno \[1\] =\r?\n([0-9a-fA-F]+)\r?\n")
TEXT_DAMPED = re.compile(rb"(?m)^isDamped \[1\] =\r?\n[^\r\n]+\r?\n")


def damped_changes(data: bytes, start: int, binary: bool) -> list[dict]:
    """Locate the newer team damping mask only in a complete common-object prefix."""
    changes = []
    if binary:
        items = records(data, start)
        headers = object_headers(items)
        for ordinal, (body, name, sequence) in enumerate(headers, 1):
            end = headers[ordinal][0] if ordinal < len(headers) else len(items)
            matches = []
            for index in range(body, end):
                if not all(is_record(items, index + k, 9, 12) for k in range(3)):
                    continue
                label = string_at(items, index + 3)
                if not label:
                    continue
                _, cursor = label
                shape = ((2, 1), (3, 2), (3, 2), (4, 4), (3, 2))
                if cursor + len(shape) > end or not all(
                    is_record(items, cursor + k, kind, size)
                    for k, (kind, size) in enumerate(shape)
                ):
                    continue
                field = items[cursor + 2]
                matches.append((field.offset, data[field.offset:field.end]))
            if len(matches) > 1:
                raise ConversionError(f"Ambiguous isDamped field in object {name!r}.")
            for offset, removed in matches:
                changes.append({"offset": offset, "removed": removed.hex(), "inserted": "",
                                "object": {"ordinal": ordinal, "class": name.decode("latin-1"),
                                           "sequence": sequence}, "field": "isDamped"})
    else:
        sections = list(TEXT_OBJECT.finditer(data, start))
        for ordinal, section in enumerate(sections, 1):
            end = sections[ordinal].start() if ordinal < len(sections) else len(data)
            block = data[section.end():end]
            fields = list(TEXT_DAMPED.finditer(block))
            if not fields:
                continue
            name, sequence = TEXT_NAME.search(block), TEXT_SEQUENCE.search(block)
            if len(fields) != 1 or not name or not sequence:
                raise ConversionError("Ambiguous or unidentified text isDamped field.")
            field = fields[0]
            if (not re.search(rb"isVisible \[1\] =\r?\n[^\r\n]+\r?\n\Z", block[:field.start()])
                    or not block[field.end():].startswith(b"EffectsMask [1] =")):
                raise ConversionError("isDamped does not follow the reviewed visibility prefix.")
            changes.append({"offset": section.end() + field.start(), "removed": field[0].hex(),
                            "inserted": "", "object": {"ordinal": ordinal,
                            "class": name[1].decode("latin-1"), "sequence": int(sequence[1], 16)},
                            "field": "isDamped"})
    return changes


def text_crafts(data: bytes, start: int) -> tuple[list[Craft], int]:
    sections = list(TEXT_OBJECT.finditer(data, start))
    if not sections:
        raise ConversionError("No text GameObject sections were recognized.")
    crafts: list[Craft] = []
    for index, section in enumerate(sections):
        end = sections[index + 1].start() if index + 1 < len(sections) else len(data)
        block = data[section.end():end]
        pilot = TEXT_PILOT.search(block)
        ratio = TEXT_RATIO.search(block)
        if pilot is None:
            if ratio:
                raise ConversionError("ejectRatio outside a recognized Craft prefix.")
            continue
        name = TEXT_NAME.search(block)
        sequence = TEXT_SEQUENCE.search(block)
        if not name or not sequence:
            raise ConversionError("Incomplete text Craft identity.")
        insertion = section.end() + (ratio.start() if ratio else pilot.end())
        if ratio and ratio.start() != pilot.end():
            raise ConversionError("ejectRatio is not immediately after curPilot.")
        tail = block[ratio.end() if ratio else pilot.end():]
        if not tail.startswith(b"illumination [1] ="):
            raise ConversionError("Unrecognized text Craft continuation.")
        crafts.append(Craft(index + 1, name[1].decode("latin-1"), int(sequence[1], 16),
                            insertion, ratio is not None, ratio[0] if ratio else b""))
    return crafts, len(sections)


def inspect_map(data: bytes) -> dict:
    start, binary = header(data)
    crafts, objects = binary_crafts(data, start) if binary else text_crafts(data, start)
    modern = sum(c.modern for c in crafts)
    damping = len(damped_changes(data, start, binary))
    return {
        "version": int(HEADER.match(data)[1]), "binary": binary, "objects": objects,
        "crafts": len(crafts), "later_crafts": modern,
        "legacy_crafts": len(crafts) - modern, "damping_fields": damping,
        "schema": "mixed" if modern and modern != len(crafts) else
                  "200" if modern or damping else "185" if crafts else "shared",
    }


def apply_changes(data: bytes, changes: list[dict]) -> bytes:
    parts: list[bytes] = []
    previous = 0
    for change in changes:
        offset = change["offset"]
        removed = bytes.fromhex(change["removed"])
        inserted = bytes.fromhex(change["inserted"])
        if offset < previous or data[offset:offset + len(removed)] != removed:
            raise ConversionError("Change positions do not match the input bytes.")
        parts.extend((data[previous:offset], inserted))
        previous = offset + len(removed)
    parts.append(data[previous:])
    return b"".join(parts)


def inverse_changes(changes: list[dict]) -> list[dict]:
    result = []
    delta = 0
    for change in changes:
        result.append({**change, "offset": change["offset"] + delta,
                       "removed": change["inserted"], "inserted": change["removed"]})
        delta += len(bytes.fromhex(change["inserted"])) - len(bytes.fromhex(change["removed"]))
    return result


def sidecar(data: bytes, output: bytes, target: str, changes: list[dict]) -> dict:
    return {
        "format": "vrv-bzn-compat", "format_version": 1,
        "source_sha256": digest(data), "target_sha256": digest(output),
        "source_size": len(data), "target_size": len(output),
        "source_info": inspect_map(data), "target_info": inspect_map(output),
        "target_engine_schema": target, "changes": changes,
    }


def restore_map(data: bytes, metadata: dict) -> tuple[bytes, dict]:
    if metadata.get("format") != "vrv-bzn-compat" or metadata.get("format_version") != 1:
        raise ConversionError("Unsupported compatibility sidecar.")
    if digest(data) != metadata.get("target_sha256") or len(data) != metadata.get("target_size"):
        raise ConversionError("Input changed after conversion; exact restoration refused.")
    changes = inverse_changes(metadata["changes"])
    output = apply_changes(data, changes)
    if digest(output) != metadata.get("source_sha256") or len(output) != metadata.get("source_size"):
        raise ConversionError("Restored bytes do not match the original hash and size.")
    return output, sidecar(data, output, metadata["source_info"]["schema"], changes)


def convert_map(data: bytes, target: str, ratio: float | None = None,
                metadata: dict | None = None) -> tuple[bytes, dict]:
    if target not in ("185", "200"):
        raise ConversionError("Target schema must be 185 or 200.")
    if metadata is not None and metadata.get("source_info", {}).get("schema") == target:
        return restore_map(data, metadata)
    if (metadata is not None and metadata.get("target_info", {}).get("schema") == target
            and digest(data) == metadata.get("target_sha256")):
        # Repeating a conversion must retain the original restoration proof.
        return data, metadata
    if ratio is not None and (not math.isfinite(ratio) or not 0 <= ratio <= 1):
        raise ConversionError("Explicit ejection ratio must be finite and between 0 and 1.")
    start, binary = header(data)
    crafts, _ = binary_crafts(data, start) if binary else text_crafts(data, start)
    changes: list[dict] = []
    if target == "185":
        changes.extend(damped_changes(data, start, binary))
    newline = b"\r\n" if b"\r\n" in data[:start] else b"\n"
    for craft in crafts:
        if craft.modern == (target == "200"):
            continue
        if target == "185":
            removed, inserted = craft.ratio_bytes, b""
        else:
            if ratio is None:
                raise ConversionError(
                    "Adding ejectRatio to an old map requires its matching sidecar "
                    "or an explicit --eject-ratio value."
                )
            removed = b""
            inserted = b"\x05\x04\x00" + FLOAT.pack(ratio) if binary else (
                b"ejectRatio [1] =" + newline + format(ratio, ".9e").encode("ascii") + newline
            )
        changes.append({
            "offset": craft.insertion, "removed": removed.hex(), "inserted": inserted.hex(),
            "object": {"ordinal": craft.ordinal, "class": craft.name, "sequence": craft.sequence},
            "field": "ejectRatio",
        })
    changes.sort(key=lambda change: change["offset"])
    output = apply_changes(data, changes)
    return output, sidecar(data, output, target, changes)


def write_result(source: Path, destination: Path, output: bytes, metadata: dict) -> None:
    if (source.resolve() == destination.resolve()
            or (destination.exists() and source.samefile(destination))):
        raise ConversionError("Input overwrite is forbidden; use a separate output directory.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    companion = destination.with_name(destination.name + SIDECAR_SUFFIX)
    json_bytes = (json.dumps(metadata, indent=2, ensure_ascii=True) + "\n").encode("utf-8")
    for path, content in ((destination, output), (companion, json_bytes)):
        if path.exists() and path.read_bytes() != content:
            raise ConversionError(f"Existing different output will not be overwritten: {path}")
    # Validate both destinations before writing either one. Partial pairs can
    # be reproduced from the untouched source; no original file is replaced.
    for path, content in ((destination, output), (companion, json_bytes)):
        if not path.exists():
            with path.open("xb") as stream:
                stream.write(content)


def convert_pack(source: Path, destination: Path, target: str,
                 ratio: float | None = None) -> list[dict]:
    """Prepare a separate pack, preserving terrain and all non-map assets."""
    source, destination = source.resolve(), destination.resolve()
    if (source == destination or source in destination.parents or destination in source.parents):
        raise ConversionError("Source and output pack directories must not overlap.")
    if not source.is_dir():
        raise ConversionError("Pack source must be a directory.")
    plans, assets = [], []
    for path in sorted(source.rglob("*")):
        if path.is_symlink() or getattr(path.lstat(), "st_file_attributes", 0) & 0x400:
            raise ConversionError(f"Pack contains a filesystem link: {path}")
        if not path.is_file() or path.name.endswith(SIDECAR_SUFFIX):
            continue
        out = destination / path.relative_to(source)
        if path.suffix.lower() == ".bzn":
            companion = path.with_name(path.name + SIDECAR_SUFFIX)
            metadata = json.loads(companion.read_text(encoding="utf-8")) if companion.exists() else None
            result, proof = convert_map(path.read_bytes(), target, ratio, metadata)
            plans.append((path, out, result, proof))
        else:
            assets.append((path, out))
    if not plans:
        raise ConversionError("No BZN maps found in the pack.")
    # Check every existing destination before writing anything. A malformed map
    # later in the pack cannot leave an apparently complete earlier conversion.
    outputs = [(out, result) for _, out, result, _ in plans]
    outputs += [(out.with_name(out.name + SIDECAR_SUFFIX),
                 (json.dumps(proof, indent=2, ensure_ascii=True) + "\n").encode("utf-8"))
                for _, out, _, proof in plans]
    for out, content in outputs:
        if out.exists() and out.read_bytes() != content:
            raise ConversionError(f"Existing different output will not be overwritten: {out}")
    for path, out in assets:
        if out.exists() and digest(out.read_bytes()) != digest(path.read_bytes()):
            raise ConversionError(f"Existing different asset will not be overwritten: {out}")
    for path, out, result, proof in plans:
        write_result(path, out, result, proof)
    for path, out in assets:
        out.parent.mkdir(parents=True, exist_ok=True)
        if not out.exists():
            with path.open("rb") as original, out.open("xb") as copy:
                shutil.copyfileobj(original, copy)
    return [{"file": str(out), "sha256": digest(result), "changed_fields": len(proof["changes"]),
             **proof["target_info"]} for _, out, result, proof in plans]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    show = sub.add_parser("inspect", help="Inspect BZN map record shapes without changing files.")
    show.add_argument("input", type=Path, nargs="+")
    convert = sub.add_parser("convert", help="Convert to an engine layout; keep original bytes in a sidecar.")
    convert.add_argument("input", type=Path)
    convert.add_argument("--to", choices=("185", "200"), required=True)
    convert.add_argument("--output-dir", type=Path, required=True)
    convert.add_argument("--eject-ratio", type=float)
    convert.add_argument("--metadata", type=Path)
    pack = sub.add_parser("convert-pack", help="Convert a map directory and preserve its terrain/assets.")
    pack.add_argument("input", type=Path)
    pack.add_argument("--to", choices=("185", "200"), required=True)
    pack.add_argument("--output-dir", type=Path, required=True)
    pack.add_argument("--eject-ratio", type=float)
    restore = sub.add_parser("restore", help="Restore the exact original bytes from a matching sidecar.")
    restore.add_argument("input", type=Path)
    restore.add_argument("--output-dir", type=Path, required=True)
    restore.add_argument("--metadata", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "inspect":
            for source in args.input:
                info = inspect_map(source.read_bytes())
                print(json.dumps({"file": str(source), **info}, ensure_ascii=True))
            return 0
        if args.command == "convert-pack":
            for result in convert_pack(args.input, args.output_dir, args.to, args.eject_ratio):
                print(json.dumps(result))
            return 0
        source = args.input
        data = source.read_bytes()
        companion = args.metadata or source.with_name(source.name + SIDECAR_SUFFIX)
        metadata = json.loads(companion.read_text(encoding="utf-8")) if companion.exists() else None
        if args.command == "restore":
            if metadata is None:
                raise ConversionError("Restoration requires the compatibility sidecar.")
            output, proof = restore_map(data, metadata)
        else:
            output, proof = convert_map(data, args.to, args.eject_ratio, metadata)
        destination = args.output_dir / source.name
        write_result(source, destination, output, proof)
        print(json.dumps({"file": str(destination), "sha256": digest(output),
                          "changed_fields": len(proof["changes"]), **proof["target_info"]}))
        return 0
    except (OSError, ValueError, KeyError, TypeError, struct.error) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
