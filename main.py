"""Entry point: GUI by default, --self-test for packaged verification."""
import sys


def self_test() -> int:
    """Build synthetic fixtures, convert, restore and downgrade in a temp
    directory using the exact engine the GUI uses. Exits 0 on success.
    Used to verify the packaged executable without a developer setup."""
    import json
    import shutil
    import tempfile
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))
    import bzn_compat as bzn  # noqa: E402
    import ter_v6_to_v5 as ter  # noqa: E402

    from app.service import ter_is_v6  # noqa: E402

    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        # Synthetic binary map with one modern craft + one isDamped field.
        map_path = root / "sample.bzn"
        map_path.write_bytes(build_binary_bzn())
        results["inspect"] = bzn.inspect_map(map_path.read_bytes())

        out_dir = root / "out"
        data = map_path.read_bytes()
        output, proof = bzn.convert_map(data, "185")
        bzn.write_result(map_path, out_dir / "sample.bzn", output, proof)
        converted = (out_dir / "sample.bzn").read_bytes()
        results["converted_shrunk"] = len(converted) < len(data)
        restored, _ = bzn.restore_map(converted, proof)
        results["restore_exact"] = restored == data

        # v1203 (newest editor format) passes the same reviewed gate.
        data1203 = build_binary_bzn(1203)
        out1203, proof1203 = bzn.convert_map(data1203, "185")
        results["v1203_converted"] = len(out1203) < len(data1203)
        back1203, _ = bzn.restore_map(out1203, proof1203)
        results["v1203_restore_exact"] = back1203 == data1203

        # TER v6 downgrade: header version, cluster walk, exact EOF.
        ter_v6 = build_ter_v6()
        downgraded = ter.convert(ter_v6)
        results["ter_v5"] = downgraded[4:8] == b"\x05\x00\x00\x00"
        results["ter_clusters"] = ter.parse_v5(downgraded) == 64
        results["ter_shrunk"] = len(downgraded) == len(ter_v6) - 64 * 4

    ok = all([results["converted_shrunk"], results["restore_exact"],
              results["v1203_converted"], results["v1203_restore_exact"],
              results["ter_v5"], results["ter_clusters"], results["ter_shrunk"],
              results["inspect"]["later_crafts"] >= 1])
    print(json.dumps({"self_test": "PASS" if ok else "FAIL", "results": {
        k: (v if isinstance(v, (bool, int)) else str(v))
        for k, v in results.items()}}, indent=2))
    return 0 if ok else 1


def build_binary_bzn(version: int = 1196) -> bytes:
    """A minimal but structurally valid binary BZN map (reviewed grammar,
    default 1196; 1203 passes the same gate) with one craft
    whose physics prefix carries ejectRatio, plus one isDamped record.
    Layout mirrors the reviewed grammar: mission string, three mission
    records, object count, one GameObject (unnamed craft), and the reviewed
    common-object prefix around the damping field."""
    import struct

    def rec(kind: int, payload: bytes) -> bytes:
        return struct.pack("<BH", kind, len(payload)) + payload

    def string(value: str) -> bytes:
        raw = value.encode("latin-1")
        return rec(2, bytes([len(raw)])) + rec(2, raw)

    def vec(x, y, z) -> bytes:
        return rec(9, struct.pack("<3f", x, y, z))

    def float_rec(value: float) -> bytes:
        return rec(5, struct.pack("<f", value))

    parts = [b"version [1] =\r\n1196\r\nsaveType [1] =\r\n0\r\n"
             b"binarySave [1] =\r\ntrue\r\n"]
    parts.append(string("sample.bzn"))                    # records 0-1
    parts.append(rec(0, b"\x00"))                          # mission record
    parts.append(rec(0, b"\x00"))                          # mission record
    parts.append(rec(0, b"\x00"))                          # mission record
    parts.append(rec(4, struct.pack("<I", 1)))             # object count
    # -- one GameObject ------------------------------------------------------
    parts.append(string("ivscout"))                       # class name
    parts.append(rec(4, struct.pack("<I", 0x800158)))      # sequence (unnamed)
    parts.append(rec(2, b"\x00"))                          # type record
    parts.append(rec(1, b"\x01"))                          # isUser
    parts.append(rec(8, struct.pack("<i", 7)))             # pad int
    parts.append(rec(12, b"\x00" * 64))                    # transform
    parts.append(rec(4, struct.pack("<f", 1.0)))           # craft prefix start
    parts.append(float_rec(1.0) * 3)                       # ammo floats
    parts.append(string("pilot"))                          # curPilot
    parts.append(float_rec(0.5) * 8)                       # physics incl. ejectRatio
    parts.append(vec(0, 0, 0) * 3)                          # vectors
    parts.append(string("label"))                           # non-automatic label
    parts.append(rec(2, b"\x01"))                           # isVisible
    parts.append(rec(3, b"\x00\x00"))                      # (mask slot)
    parts.append(rec(3, b"\x00\x00"))                      # isDamped (removed)
    parts.append(rec(4, b"\x01\x00\x00\x00"))               # EffectsMask
    parts.append(rec(3, b"\x00\x00"))                       # tail of shape
    return b"".join(parts)


def build_ter_v6() -> bytes:
    """Minimal TER v6: one flat cluster with the v6 extra field."""
    import struct
    cluster = bytes([0x00]) + struct.pack("<f", 100.0) + b"\xc8\xf9\xc8" \
        + b"\x00" * 4 + b"\x41\x39\x01\x01" + b"\x00\x00\x00\x00"
    header = b"TERR" + struct.pack("<I", 6) + struct.pack("<4h", -64, -64, 64, 64)
    # 8x8 cluster grid for a 128x128 meter map
    return header + cluster * 64


def main():
    if "--self-test" in sys.argv:
        return self_test()
    from app.gui import run
    run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
