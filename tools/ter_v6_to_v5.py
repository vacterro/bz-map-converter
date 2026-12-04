"""BZCC terrain .TER v6 -> v5 downgrade converter (for public 2.0.185).

Recovered layout (185 loader sub_1042FD0 / dump public-2.0.185-live.exe):
  header: 'TERR' + int32 version + int16 minX, minZ, maxX, maxZ
  clusters (row-major, Z outer, X inner) over the visible range:
      clusterX = (bound + 2048) >> 4
  per cluster:
      flags byte
      heights: 1024B if f&0x01 else 4B
      colors:   768B if f&0x02 else 3B
      alpha0:   256B if f&0x04 else 1B
      alpha1:   256B if f&0x08 else 1B
      alpha2:   256B if f&0x10 else 1B
      extra:    256B if f&0x20 else 1B
      tail:       4B
      v6-only:    4B   <- removed by this converter (variant A)

Evidence for variant A: the v6 flat-cluster unit is
  00 | <float h> | <rgb> | 00 00 00 00 | 41 39 01 01 | 00 00 00 00
and v5 tails (braveliltoaster.TER) look like `00 00 01 01` -- same
`.. 01 01` family, so `41 39 01 01` is the v5 tail slot and the trailing
`00 00 00 00` is the new v6 field appended after it.

Variant B (fallback): the 4 new bytes sit BEFORE the tail.

The walk is validated end-to-end: the v6 file must parse to exact EOF over
the full cluster grid, and the produced v5 file must re-parse to exact EOF.
"""
import struct
import sys
from pathlib import Path

HEADER_SIZE = 16


def cluster_fields(flags):
    """(offset_delta_from_block_start, size) list in read order, v5 core."""
    size = 1
    yield 0, 1
    yield size, 1024 if flags & 1 else 4
    size += 1024 if flags & 1 else 4
    yield size, 768 if flags & 2 else 3
    size += 768 if flags & 2 else 3
    for bit in (4, 8, 16, 32):
        yield size, 256 if flags & bit else 1
        size += 256 if flags & bit else 1
    yield size, 4  # v5 tail
    size += 4
    total_v5 = size
    yield size, 4  # v6-only field (variant A)
    size += 4
    if flags & 0x40 or flags & 0x80:
        raise ValueError(f"unexpected high flag bits: {flags:#x}")
    return size


def convert(data: bytes, variant: str = "A") -> bytes:
    assert data[:4] == b"TERR"
    version = struct.unpack_from("<I", data, 4)[0]
    if version != 6:
        raise ValueError(f"not a v6 terrain: version {version}")
    min_x, min_z, max_x, max_z = struct.unpack_from("<4h", data, 8)
    rows = ((max_z + 2048) >> 4) - ((min_z + 2048) >> 4)
    cols = ((max_x + 2048) >> 4) - ((min_x + 2048) >> 4)

    out = bytearray()
    out += data[:HEADER_SIZE]
    struct.pack_into("<I", out, 4, 5)  # version 6 -> 5

    off = HEADER_SIZE
    for _ in range(rows * cols):
        flags = data[off]
        fields = list(cluster_fields(flags))
        v5_len = sum(size for _, size in fields[:-1])
        block = data[off:off + v5_len]
        if variant == "A":
            # keep v5 fields (incl. tail), drop the trailing 4B v6 field
            out += block
        else:
            # variant B: drop 4B before the tail
            out += block[:v5_len - 8] + data[off + v5_len - 4:off + v5_len + 4]
        off += v5_len + 4
    if off != len(data):
        raise ValueError(f"v6 walk mismatch: ended at {off} of {len(data)}")
    return bytes(out)


def parse_v5(data: bytes) -> int:
    """Validate a v5 file end-to-end; return cluster count."""
    assert data[:4] == b"TERR"
    version = struct.unpack_from("<I", data, 4)[0]
    assert version == 5, version
    min_x, min_z, max_x, max_z = struct.unpack_from("<4h", data, 8)
    rows = ((max_z + 2048) >> 4) - ((min_z + 2048) >> 4)
    cols = ((max_x + 2048) >> 4) - ((min_x + 2048) >> 4)
    off = HEADER_SIZE
    count = 0
    for _ in range(rows * cols):
        flags = data[off]
        size = 1
        size += 1024 if flags & 1 else 4
        size += 768 if flags & 2 else 3
        for bit in (4, 8, 16, 32):
            size += 256 if flags & bit else 1
        size += 4
        off += size
        count += 1
        if off > len(data):
            raise ValueError("v5 overflow")
    if off != len(data):
        raise ValueError(f"v5 leftover {len(data) - off}")
    return count


def main():
    src = Path(sys.argv[1])
    dst = Path(sys.argv[2])
    variant = sys.argv[3] if len(sys.argv) > 3 else "A"
    data = src.read_bytes()
    out = convert(data, variant)
    count = parse_v5(out)
    dst.write_bytes(out)
    print(f"OK {src} -> {dst} variant {variant}: "
          f"{len(data)} -> {len(out)} bytes, {count} clusters validated, "
          f"version 6 -> 5")


if __name__ == "__main__":
    main()
