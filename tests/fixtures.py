"""Synthetic BZN/TER fixture builders shared by the test suite.

The binary map replicates the reviewed grammar exactly: mission string,
three mission records, object count, then GameObjects with a craft prefix
(7 or 8 physics floats = legacy/modern) and the reviewed common-object
prefix carrying isDamped. Text maps use the reviewed text sections.
"""
import struct


def rec(kind: int, payload: bytes) -> bytes:
    return struct.pack("<BH", kind, len(payload)) + payload


def string(value: str) -> bytes:
    raw = value.encode("latin-1")
    return rec(2, bytes([len(raw)])) + rec(2, raw)


def vec(x=0.0, y=0.0, z=0.0) -> bytes:
    return rec(9, struct.pack("<3f", x, y, z))


def float_rec(value: float) -> bytes:
    return rec(5, struct.pack("<f", value))


def header(version: int) -> bytes:
    return (f"version [1] =\r\n{version}\r\nsaveType [1] =\r\n0\r\n"
            f"binarySave [1] =\r\ntrue\r\n").encode("ascii")


def text_header(version: int) -> bytes:
    return (f"version [1] =\r\n{version}\r\nsaveType [1] =\r\n0\r\n"
            f"binarySave [1] =\r\nfalse\r\n").encode("ascii")


def game_object(ordinal_seq: int, modern: bool, name: bytes = b"ivscout",
                with_damped: bool = True) -> bytes:
    physics = 8 if modern else 7
    parts = [
        string(name.decode("latin-1")),
        rec(4, struct.pack("<I", ordinal_seq | 0x800000)),
        rec(2, b"\x00"),
        rec(1, b"\x01"),
        rec(8, struct.pack("<i", 7)),
        rec(12, b"\x00" * 64),
        rec(4, struct.pack("<f", 1.0)),
        float_rec(1.0) * 3,
        string("pilot"),
        float_rec(0.5) * physics,
        vec() * 3,
        string("label"),
    ]
    if with_damped:
        parts += [
            rec(2, b"\x01"),                # isVisible
            rec(3, b"\x00\x00"),            # mask
            rec(3, b"\x00\x00"),            # isDamped (removed to 185)
            rec(4, b"\x01\x00\x00\x00"),    # EffectsMask
            rec(3, b"\x00\x00"),
        ]
    return b"".join(parts)


def binary_map(version: int = 1196, objects: int = 1, modern: bool = True,
               damped: bool = True) -> bytes:
    parts = [header(version), string("sample.bzn"),
             rec(0, b"\x00") * 3,
             rec(4, struct.pack("<I", objects))]
    for index in range(objects):
        parts.append(game_object(0x158 + index, modern, with_damped=damped))
    return b"".join(parts)


def text_map(version: int = 1196, modern: bool = True) -> bytes:
    ratio = "ejectRatio [1] =\r\n5.000000e-01\r\n" if modern else ""
    section = (
        b"[GameObject]\r\n"
        b"objClass = ivscout\r\n"
        b"seqno [1] =\r\n9e\r\n"
        b"curPilot = pilot\r\n" + ratio.encode("ascii") +
        b"illumination [1] =\r\n0.5\r\n")
    if version in (1197, 1200):
        section += (b"isVisible [1] =\r\n1\r\n"
                    b"isDamped [1] =\r\n0\r\n"
                    b"EffectsMask [1] =\r\n1\r\n")
    return text_header(version) + b"[Mission]\r\n" + section


def ter_v6(clusters: int = 64, bounds=(-64, -64, 64, 64)) -> bytes:
    cluster = (bytes([0x00]) + struct.pack("<f", 100.0) + b"\xc8\xf9\xc8"
               + b"\x00" * 4 + b"\x41\x39\x01\x01" + b"\x00" * 4)
    head = b"TERR" + struct.pack("<I", 6) + struct.pack("<4h", *bounds)
    return head + cluster * clusters


def ter_v5(clusters: int = 64, bounds=(-64, -64, 64, 64)) -> bytes:
    cluster = (bytes([0x00]) + struct.pack("<f", 100.0) + b"\xc8\xf9\xc8"
               + b"\x00" * 4 + b"\x41\x39\x01\x01")
    head = b"TERR" + struct.pack("<I", 5) + struct.pack("<4h", *bounds)
    return head + cluster * clusters
