#!/usr/bin/env python3
"""Match original EPICA FaceNN frame slots to DuckStation texupload PNG dumps."""
from __future__ import annotations

import argparse
import binascii
import csv
import hashlib
import json
import struct
import sys
import zlib
from dataclasses import dataclass
from pathlib import Path

EXPECTED_SHA256 = "cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e"
DIRECTORY_SIZE = 0x1800
FIRST_FACE_ID = 215
FACE_COUNT = 50
MAGIC = 0x00078005
WIDTH, HEIGHT = 40, 48
INDEX_BYTES = WIDTH * HEIGHT


class AuditError(ValueError):
    pass


@dataclass(frozen=True)
class DumpKey:
    path: Path
    mode: str
    texture_hash: str
    palette_hash: str
    source_words: int
    source_height: int
    x: int
    y: int
    width: int
    height: int
    palette_min: int
    palette_max: int


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_resource(epica: bytes, rid: int) -> bytes:
    if len(epica) < DIRECTORY_SIZE or not 0 <= rid < DIRECTORY_SIZE // 8:
        raise AuditError("invalid EPICA directory or resource ID")
    offset, size = struct.unpack_from("<II", epica, rid * 8)
    if offset < DIRECTORY_SIZE or size == 0 or offset + size > len(epica):
        raise AuditError(f"resource {rid}: invalid bounds")
    return epica[offset:offset + size]


def parse_pack(data: bytes, face: int) -> tuple[tuple[int, ...], tuple[int, ...], tuple[bytes, ...]]:
    if len(data) < 0x50:
        raise AuditError(f"Face{face:02d}: truncated header")
    offsets = tuple(struct.unpack_from("<8H", data, 0))
    if offsets[:2] != (0x10, 0x50) or offsets[-1] != len(data):
        raise AuditError(f"Face{face:02d}: invalid offset envelope")
    if offsets != tuple(sorted(offsets)) or any(x > len(data) for x in offsets):
        raise AuditError(f"Face{face:02d}: non-monotonic/out-of-range offsets")
    palette = tuple(struct.unpack_from("<32H", data, 0x10))
    blocks = tuple(data[offsets[i + 1]:offsets[i + 2]] for i in range(6))
    for slot, block in enumerate(blocks):
        if len(block) < 8 or struct.unpack_from("<I", block, 0)[0] != MAGIC:
            raise AuditError(f"Face{face:02d} slot {slot}: invalid block")
    return offsets, palette, blocks


def decode_block(block: bytes) -> bytes:
    bit_limit = (len(block) & ~3) * 8 - 32
    bit_pos = 0
    history = bytearray(256)
    output = bytearray()

    def bit() -> int:
        nonlocal bit_pos
        if bit_pos >= bit_limit:
            raise AuditError(f"Face stream exhausted after {len(output)}/{INDEX_BYTES} indices")
        word_at = 4 + (bit_pos >> 5) * 4
        word = struct.unpack_from("<I", block, word_at)[0]
        value = (word >> (31 - (bit_pos & 31))) & 1
        bit_pos += 1
        return value

    def bits(count: int) -> int:
        value = 0
        for _ in range(count):
            value = (value << 1) | bit()
        return value

    while len(output) < INDEX_BYTES:
        if bit() == 0:
            value = bits(5)
            history[(len(output) + 0xEE) & 255] = value
            output.append(value)
        else:
            source, length = bits(8), bits(4) + 3
            for i in range(length):
                if len(output) == INDEX_BYTES:
                    break
                value = history[(source + i) & 255]
                history[(len(output) + 0xEE) & 255] = value
                output.append(value)
    if any(v > 31 for v in output):
        raise AuditError("Face block contains an index outside 0..31")
    return bytes(output)


def render_rgba(indices: bytes, palette: tuple[int, ...], semi: bool, force_alpha: bool = False) -> bytes:
    out = bytearray(len(indices) * 4)
    for i, index in enumerate(indices):
        colour = palette[index]
        r, g, b = colour & 31, (colour >> 5) & 31, (colour >> 10) & 31
        alpha = 255 if force_alpha else 0 if colour == 0 else 143 if semi and colour & 0x8000 else 255
        p = i * 4
        out[p:p + 4] = bytes(((r * 255 + 15) // 31,
                              (g * 255 + 15) // 31,
                              (b * 255 + 15) // 31, alpha))
    return bytes(out)


def paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    da, db, dc = abs(p - a), abs(p - b), abs(p - c)
    return a if da <= db and da <= dc else b if db <= dc else c


def read_png(path: Path) -> tuple[int, int, bytes]:
    raw = path.read_bytes()
    if not raw.startswith(b"\x89PNG\r\n\x1a\n"):
        raise AuditError(f"{path.name}: invalid PNG signature")
    pos, width, height, depth, colour_type, interlace = 8, 0, 0, 0, 0, 0
    compressed = bytearray()
    while pos + 12 <= len(raw):
        length = struct.unpack_from(">I", raw, pos)[0]
        kind, start, end = raw[pos + 4:pos + 8], pos + 8, pos + 8 + length
        if end + 4 > len(raw):
            raise AuditError(f"{path.name}: truncated PNG chunk")
        payload = raw[start:end]
        crc = struct.unpack_from(">I", raw, end)[0]
        if (binascii.crc32(kind + payload) & 0xFFFFFFFF) != crc:
            raise AuditError(f"{path.name}: PNG CRC mismatch")
        if kind == b"IHDR":
            width, height, depth, colour_type, _c, _f, interlace = struct.unpack(">IIBBBBB", payload)
        elif kind == b"IDAT":
            compressed.extend(payload)
        elif kind == b"IEND":
            break
        pos = end + 4
    if depth != 8 or colour_type not in (2, 6) or interlace != 0:
        raise AuditError(f"{path.name}: expected non-interlaced 8-bit RGB/RGBA")
    bpp = 4 if colour_type == 6 else 3
    stride = width * bpp
    scan = zlib.decompress(bytes(compressed))
    if len(scan) != height * (stride + 1):
        raise AuditError(f"{path.name}: PNG data length mismatch")
    rows, previous, cursor = [], bytearray(stride), 0
    for _ in range(height):
        filt = scan[cursor]
        cursor += 1
        row = bytearray(scan[cursor:cursor + stride])
        cursor += stride
        if filt > 4:
            raise AuditError(f"{path.name}: unsupported PNG filter")
        for i in range(stride):
            left = row[i - bpp] if i >= bpp else 0
            above = previous[i]
            upper_left = previous[i - bpp] if i >= bpp else 0
            predictor = (0 if filt == 0 else left if filt == 1 else above if filt == 2
                         else (left + above) // 2 if filt == 3 else paeth(left, above, upper_left))
            row[i] = (row[i] + predictor) & 255
        rows.append(row)
        previous = row
    rgba = bytearray(width * height * 4)
    for y, row in enumerate(rows):
        for x in range(width):
            a, b = x * bpp, (y * width + x) * 4
            rgba[b:b + 3] = row[a:a + 3]
            rgba[b + 3] = row[a + 3] if bpp == 4 else 255
    return width, height, bytes(rgba)


def parse_dump_key(path: Path) -> DumpKey | None:
    p = path.stem.split("-")
    if len(p) != 10 or p[0].lower() != "texupload":
        return None
    mode = p[1].upper()
    if mode not in ("P8", "STP8") or len(p[2]) != 16 or len(p[3]) != 16:
        return None
    try:
        sw, sh = map(int, p[4].split("x"))
        x, y = int(p[5]), int(p[6])
        w, h = map(int, p[7].split("x"))
        pmin, pmax = int(p[8][1:]), int(p[9])
        int(p[2], 16); int(p[3], 16)
    except (ValueError, IndexError):
        return None
    if (sw, sh) != (20, 48) or x % 2 or w % 2 or w <= 0 or h <= 0:
        return None
    if x + w > 40 or y + h > 48 or not 0 <= pmin <= pmax <= 31:
        return None
    return DumpKey(path, mode, p[2].upper(), p[3].upper(), sw, sh, x, y, w, h, pmin, pmax)


def crop_rgba(full: bytes, key: DumpKey) -> bytes:
    out = bytearray(key.width * key.height * 4)
    for y in range(key.height):
        a = ((key.y + y) * 40 + key.x) * 4
        b = y * key.width * 4
        out[b:b + key.width * 4] = full[a:a + key.width * 4]
    return bytes(out)


def build_dump_candidates(dump_dir: Path) -> tuple[list[tuple[DumpKey, bytes]], int]:
    candidates, ignored = [], 0
    for path in sorted(dump_dir.rglob("*.png")):
        key = parse_dump_key(path)
        if key is None:
            ignored += 1
            continue
        try:
            w, h, rgba = read_png(path)
        except (OSError, AuditError, zlib.error):
            ignored += 1
            continue
        if (w, h) != (key.width, key.height):
            ignored += 1
            continue
        candidates.append((key, rgba))
    return candidates, ignored


def correlate(epica: bytes, dump_dir: Path) -> dict[str, Any]:
    digest = sha256(epica)
    if digest != EXPECTED_SHA256:
        raise AuditError(f"EPICA SHA-256 mismatch: {digest}")
    if not dump_dir.is_dir():
        raise AuditError(f"texture dump directory not found: {dump_dir}")
    candidates, ignored = build_dump_candidates(dump_dir)
    rows = []
    for face in range(FACE_COUNT):
        payload = read_resource(epica, FIRST_FACE_ID + face)
        offsets, palette, blocks = parse_pack(payload, face)
        for slot, block in enumerate(blocks):
            indices = decode_block(block)
            imin, imax = min(indices), max(indices)
            matches = []
            for key, rgba in candidates:
                # The dump's Pmin-max is computed from texels actually used by
                # draw commands. It need not span every index in the full upload
                # canvas or even every unused pixel inside the union crop.
                regular = render_rgba(indices, palette, semi=False)
                if crop_rgba(regular, key) == rgba:
                    alpha_match = "native-p8"
                elif key.mode == "STP8" and crop_rgba(render_rgba(indices, palette, semi=True), key) == rgba:
                    alpha_match = "native-stp8"
                elif key.mode == "P8" and crop_rgba(render_rgba(indices, palette, semi=False, force_alpha=True), key) == rgba:
                    alpha_match = "force-alpha"
                else:
                    continue
                matches.append({
                    "png": str(key.path),
                    "mode": key.mode,
                    "texture_hash": key.texture_hash,
                    "palette_hash": key.palette_hash,
                    "source_words": key.source_words,
                    "source_height": key.source_height,
                    "crop": [key.x, key.y, key.width, key.height],
                    "palette_range": [key.palette_min, key.palette_max],
                    "alpha_match": alpha_match,
                })
            rows.append({
                "face_index": face,
                "face_resource_id": FIRST_FACE_ID + face,
                "slot": slot,
                "block_offset": offsets[slot + 1],
                "block_size": len(block),
                "palette_index_range": [imin, imax],
                "match_count": len(matches),
                "matches": matches,
            })
    matched = sum(1 for row in rows if row["match_count"])
    return {
        "source_epica_sha256": digest,
        "face_pack_count": FACE_COUNT,
        "decoded_frame_count": len(rows),
        "dump_directory": str(dump_dir),
        "candidate_texupload_png_count": len(candidates),
        "ignored_png_count": ignored,
        "matched_frame_slots": matched,
        "unmatched_frame_slots": len(rows) - matched,
        "total_exact_matches": sum(row["match_count"] for row in rows),
        "format": "40x48 palette-index canvas; 20x48 VRAM words; P8; 32 RGB555 entries used",
        "frames": rows,
    }


def write_csv(path: Path, result: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["face_index", "face_resource_id", "slot", "block_offset",
                         "palette_index_min", "palette_index_max", "png", "mode",
                         "texture_hash", "palette_hash", "source_words", "source_height",
                         "crop_x", "crop_y", "width", "height", "palette_min", "palette_max",
                         "alpha_match"])
        for row in result["frames"]:
            if not row["matches"]:
                writer.writerow([row["face_index"], row["face_resource_id"], row["slot"],
                                 row["block_offset"], *row["palette_index_range"]])
            for match in row["matches"]:
                writer.writerow([row["face_index"], row["face_resource_id"], row["slot"],
                                 row["block_offset"], *row["palette_index_range"],
                                 match["png"], match["mode"], match["texture_hash"],
                                 match["palette_hash"], match["source_words"], match["source_height"],
                                 *match["crop"], *match["palette_range"], match["alpha_match"]])


def make_test_block(indices: bytes) -> bytes:
    bits = []
    for value in indices:
        bits.append(0)
        bits.extend((value >> shift) & 1 for shift in range(4, -1, -1))
    output = bytearray()
    for start in range(0, len(bits), 32):
        chunk = bits[start:start + 32] + [0] * (32 - len(bits[start:start + 32]))
        word = 0
        for bit_value in chunk:
            word = (word << 1) | bit_value
        output.extend(struct.pack("<I", word))
    return struct.pack("<I", MAGIC) + bytes(output)


def write_test_png(path: Path, width: int, height: int, rgba: bytes) -> None:
    def chunk(kind: bytes, data: bytes) -> bytes:
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", binascii.crc32(body) & 0xFFFFFFFF)
    scan = bytearray()
    for y in range(height):
        scan.append(0)
        scan.extend(rgba[y * width * 4:(y + 1) * width * 4])
    data = bytearray(b"\x89PNG\r\n\x1a\n")
    data.extend(chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)))
    data.extend(chunk(b"IDAT", zlib.compress(bytes(scan), 9)))
    data.extend(chunk(b"IEND", b""))
    path.write_bytes(data)


def self_test() -> None:
    import tempfile
    indices_data = bytearray(INDEX_BYTES)
    for y in range(HEIGHT):
        for x in range(WIDTH):
            # The captured crop (x=4..39, y=2..45) uses only indices 0..15.
            # Unused border texels use 16..31, so the full-frame range is wider
            # than the DuckStation P0-15 range emitted for the actual draw.
            value = (x + y) & 15 if x >= 4 and 2 <= y < 46 else 16 + ((x + y) & 15)
            indices_data[y * WIDTH + x] = value
    indices = bytes(indices_data)
    palette = tuple(0 if i == 0 else (0x8000 if i == 1 else 0) |
                    ((i * 3) & 31) | (((i * 5) & 31) << 5) | (((i * 7) & 31) << 10)
                    for i in range(32))
    block = make_test_block(indices)
    if decode_block(block) != indices:
        raise AssertionError("Face block decoder fixture failed")
    full = render_rgba(indices, palette, semi=False)
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "texupload-P8-0123456789ABCDEF-FEDCBA9876543210-20x48-4-2-36x44-P0-15.png"
        crop = bytearray(36 * 44 * 4)
        for y in range(44):
            start = ((y + 2) * 40 + 4) * 4
            crop[y * 36 * 4:(y + 1) * 36 * 4] = full[start:start + 36 * 4]
        write_test_png(path, 36, 44, bytes(crop))
        key = parse_dump_key(path)
        if key is None:
            raise AssertionError("DuckStation filename parser fixture failed")
        w, h, readback = read_png(path)
        if (w, h) != (36, 44) or crop_rgba(full, key) != readback:
            raise AssertionError("P8 exact partial-crop PNG match failed")
        stp = render_rgba(indices, palette, semi=True)
        stp_path = Path(temp) / "texupload-STP8-0123456789ABCDEF-0123456789ABCDEF-20x48-4-2-36x44-P0-15.png"
        stp_crop = bytearray(36 * 44 * 4)
        for y in range(44):
            start = ((y + 2) * 40 + 4) * 4
            stp_crop[y * 36 * 4:(y + 1) * 36 * 4] = stp[start:start + 36 * 4]
        write_test_png(stp_path, 36, 44, bytes(stp_crop))
        stp_key = parse_dump_key(stp_path)
        sw, sh, stp_readback = read_png(stp_path)
        if stp_key is None or (sw, sh) != (36, 44) or crop_rgba(stp, stp_key) != stp_readback:
            raise AssertionError("STP8 alpha fixture failed")
    print("Self-test: PASS (Face codec, P8/STP8 palette expansion, Duck filename, PNG decode, crop matching)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("epica", type=Path, nargs="?", help="exact original Japanese EPICA.BIN")
    parser.add_argument("--dump-dir", type=Path, help="DuckStation texture dump directory")
    parser.add_argument("--json-out", type=Path, help="correlation JSON output")
    parser.add_argument("--csv-out", type=Path, help="flat correlation CSV output")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.self_test:
            self_test()
            if args.epica is None:
                return 0
        if args.epica is None or args.dump_dir is None:
            parser.error("epica and --dump-dir are required unless self-test is used alone")
        result = correlate(args.epica.read_bytes(), args.dump_dir)
        if args.json_out:
            args.json_out.parent.mkdir(parents=True, exist_ok=True)
            args.json_out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if args.csv_out:
            write_csv(args.csv_out, result)
        print(f"EPICA SHA-256: {result['source_epica_sha256']}")
        print(f"Face packs: {result['face_pack_count']}; decoded frames: {result['decoded_frame_count']}")
        print(f"Candidate P8 texupload PNGs: {result['candidate_texupload_png_count']}")
        print(f"Exactly matched frame slots: {result['matched_frame_slots']}/300")
        print(f"Unmatched frame slots: {result['unmatched_frame_slots']}")
        print(f"Total exact PNG matches: {result['total_exact_matches']}")
        return 0
    except (OSError, AuditError, struct.error, zlib.error) as exc:
        print(f"Face texture correlator: ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
