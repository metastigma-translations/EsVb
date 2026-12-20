#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EPICA.BIN resource-container extractor/repacker and PS1 LZSS codec.

No third-party packages are required. Python 3.9+.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import struct
import sys
import tempfile
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

DIR_SIZE = 0x1800
DIR_SLOTS = DIR_SIZE // 8
DATA_ALIGN = 0x800
WINDOW_SIZE = 0x400
WINDOW_MASK = WINDOW_SIZE - 1
INITIAL_WRITE_POS = 0x3BE
MAX_MATCH = 66
MIN_MATCH = 3
TOOL_VERSION = "1.1.1"


def parse_int(value: str) -> int:
    return int(value, 0)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def align_up(value: int, alignment: int) -> int:
    return (value + alignment - 1) & ~(alignment - 1)


def read_u32(data: bytes | bytearray, offset: int) -> int:
    if offset < 0 or offset + 4 > len(data):
        raise ValueError(f"u32 field at {offset:#x} is outside the resource ({len(data):#x} bytes)")
    return struct.unpack_from("<I", data, offset)[0]


def write_u32(data: bytearray, offset: int, value: int) -> None:
    if offset < 0 or offset + 4 > len(data):
        raise ValueError(f"u32 field at {offset:#x} is outside the resource ({len(data):#x} bytes)")
    if not 0 <= value <= 0xFFFFFFFF:
        raise ValueError(f"value does not fit u32: {value}")
    struct.pack_into("<I", data, offset, value)


# Verified LZSS profiles for the supplied EPICA.BIN. Profiles are based on
# executable loader evidence or strict, repeatable output-size/signature/full-
# consumption checks. Unclassified entries are preserved as stored; this is
# not a claim that their payloads are globally uncompressed.
def builtin_lzss_specs() -> Dict[int, dict]:
    specs: Dict[int, dict] = {
        5: {"codec": "lzss", "decode_mode": "u32@0x14", "note": "SCSFONT bank; expanded byte count at +0x14"},
        6: {"codec": "lzss", "decode_mode": "u32@0x08", "note": "W_FONT bank; expanded byte count at +0x08"},
    }
    # Startup IDs 7/8 use the runtime LZSS loader 0x800148FC.
    # IDs 9/10 use raw loader 0x8001479C and a custom graphics descriptor parser.
    for rid in (7, 8):
        specs[rid] = {"codec": "lzss", "decode_mode": "eof", "note": "startup graphics; runtime LZSS loader 0x800148FC"}
    specs[16] = {"codec": "lzss", "decode_mode": "eof", "note": "stage TIM + map grid; full stream consumed"}
    for rid in range(0xB0, 0xD7):
        specs[rid] = {"codec": "lzss", "decode_mode": "u32x4@0x08", "note": "compressed graphics/image-set family"}
    for rid in range(422, 475, 2):
        specs[rid] = {"codec": "lzss", "decode_mode": "u32x4@0x08", "note": "compressed pQES/pBAV sequence container"}
    for rid in (476, 477):
        specs[rid] = {"codec": "lzss", "decode_mode": "u32x4@0x08", "note": "fixed compressed event/state resource"}
    return specs

BUILTIN_SPECS = builtin_lzss_specs()

# Known raw resources with a dedicated runtime loader/format. Preserve their
# exact payload bytes; do not infer LZSS merely from a permissive EOF-mode trial.
BUILTIN_RAW_SPECS: Dict[int, dict] = {
    9: {
        "codec": "raw",
        "decode_mode": None,
        "note": "custom startup graphics descriptor; raw loader 0x8001479C",
    },
    10: {
        "codec": "raw",
        "decode_mode": None,
        "note": "custom startup graphics descriptor; raw loader 0x8001479C",
    },
}


def lzss_decode(src: bytes, expected_size: Optional[int] = None, allow_ff_padding: bool = False) -> Tuple[bytes, int]:
    """Decode the game's LZSS stream.

    Flags are LSB-first: 0=literal, 1=two-byte back-reference. The dictionary
    is 1024 zeroed bytes and its initial write cursor is 0x3BE. A reference is
    encoded as low8(source), high2(source) in token[1].bits7..6, and
    (length-3) in token[1].bits5..0.

    If expected_size is None, decode tokens until all compressed bytes have
    been consumed. This is used for concatenated resource streams whose output
    length is not stored in a single header field.
    """
    if expected_size is not None and expected_size < 0:
        raise ValueError("expected_size must be non-negative")
    window = bytearray(WINDOW_SIZE)
    write_pos = INITIAL_WRITE_POS
    ip = 0
    out = bytearray()
    flags = 0
    bits_left = 0

    def need_more(n: int, what: str) -> None:
        if ip + n > len(src):
            raise EOFError(f"truncated LZSS {what} at input {ip:#x}; input size is {len(src):#x}")

    while (len(out) < expected_size) if expected_size is not None else (ip < len(src)):
        if bits_left == 0:
            need_more(1, "flag byte")
            flags = src[ip]
            ip += 1
            bits_left = 8

        is_reference = flags & 1
        flags >>= 1
        bits_left -= 1

        if not is_reference:
            need_more(1, "literal")
            value = src[ip]
            ip += 1
            out.append(value)
            window[write_pos] = value
            write_pos = (write_pos + 1) & WINDOW_MASK
        else:
            if ip + 2 > len(src):
                # A small number of indexed payloads include 0xFF alignment
                # fill after the final complete token. Treat only an all-FF
                # remainder as padding in EOF mode; never relax exact-size decode.
                if allow_ff_padding and ip < len(src) and all(v == 0xFF for v in src[ip:]):
                    break
                need_more(2, "back-reference")
            lo = src[ip]
            hi_len = src[ip + 1]
            ip += 2
            read_pos = lo | ((hi_len & 0xC0) << 2)
            length = (hi_len & 0x3F) + MIN_MATCH
            if expected_size is not None:
                length = min(length, expected_size - len(out))
            for _ in range(length):
                value = window[read_pos]
                read_pos = (read_pos + 1) & WINDOW_MASK
                out.append(value)
                window[write_pos] = value
                write_pos = (write_pos + 1) & WINDOW_MASK

    return bytes(out), ip


def lzss_encode(data: bytes) -> bytes:
    """Greedy longest-match encoder compatible with the game's decoder.

    Candidate starts are indexed by their first three dictionary bytes. This
    avoids scanning every occurrence of a common first byte in large buffers.
    Distances 0, 1 and 2 are checked separately because their match can overlap
    the bytes being produced.
    """
    if not data:
        return b""

    window = bytearray(WINDOW_SIZE)
    write_pos = INITIAL_WRITE_POS
    seq_buckets: Dict[int, set[int]] = {}

    def key_at(start: int) -> int:
        return (
            window[start]
            | (window[(start + 1) & WINDOW_MASK] << 8)
            | (window[(start + 2) & WINDOW_MASK] << 16)
        )

    for start in range(WINDOW_SIZE):
        seq_buckets.setdefault(key_at(start), set()).add(start)

    def put_window(value: int) -> None:
        nonlocal write_pos
        affected = (
            write_pos,
            (write_pos - 1) & WINDOW_MASK,
            (write_pos - 2) & WINDOW_MASK,
        )
        # Remove stale three-byte keys before overwriting the ring byte.
        for start in affected:
            old_key = key_at(start)
            bucket = seq_buckets.get(old_key)
            if bucket is not None:
                bucket.discard(start)
                if not bucket:
                    seq_buckets.pop(old_key, None)
        window[write_pos] = value
        # Restore keys using the updated ring contents.
        for start in affected:
            seq_buckets.setdefault(key_at(start), set()).add(start)
        write_pos = (write_pos + 1) & WINDOW_MASK

    out = bytearray()
    pos = 0
    data_len = len(data)

    while pos < data_len:
        flag_pos = len(out)
        out.append(0)
        group_count = 0

        while group_count < 8 and pos < data_len:
            max_len = min(MAX_MATCH, data_len - pos)
            best_len = 0
            best_pos = 0
            key = data[pos] | ((data[pos + 1] if pos + 1 < data_len else 0) << 8) | ((data[pos + 2] if pos + 2 < data_len else 0) << 16)

            def test_candidate(candidate: int) -> None:
                nonlocal best_len, best_pos
                distance = (write_pos - candidate) & WINDOW_MASK
                match_len = 0
                while match_len < max_len:
                    if distance == 0 or match_len < distance:
                        predicted = window[(candidate + match_len) & WINDOW_MASK]
                    else:
                        predicted = data[pos + match_len - distance]
                    if predicted != data[pos + match_len]:
                        break
                    match_len += 1
                if match_len > best_len:
                    best_len = match_len
                    best_pos = candidate

            # Overlapping distances cannot be indexed using the first-three-byte
            # key from the current ring: test those three possible sources first.
            for distance in (0, 1, 2):
                candidate = (write_pos - distance) & WINDOW_MASK
                test_candidate(candidate)
                if best_len == max_len:
                    break

            if best_len < max_len:
                for candidate in tuple(seq_buckets.get(key, ())):
                    if ((write_pos - candidate) & WINDOW_MASK) < 3:
                        continue
                    test_candidate(candidate)
                    if best_len == max_len:
                        break

            if best_len >= MIN_MATCH:
                out[flag_pos] |= 1 << group_count
                out.append(best_pos & 0xFF)
                out.append((((best_pos >> 8) & 0x03) << 6) | ((best_len - MIN_MATCH) & 0x3F))
                for value in data[pos:pos + best_len]:
                    put_window(value)
                pos += best_len
            else:
                value = data[pos]
                out.append(value)
                put_window(value)
                pos += 1
            group_count += 1

    return bytes(out)


def resolve_decode_mode(mode: str, src: bytes) -> Optional[int]:
    if mode == "eof":
        return None
    if mode == "u32@0x08":
        return read_u32(lzss_decode(src, 24)[0], 0x08)
    if mode == "u32@0x14":
        return read_u32(lzss_decode(src, 24)[0], 0x14)
    if mode == "u32x4@0x08":
        value = read_u32(lzss_decode(src, 12)[0], 0x08)
        if value > 0x3FFFFFFF:
            raise ValueError(f"expanded dword count is unreasonable: {value:#x}")
        return value * 4
    raise ValueError(f"unsupported LZSS decode mode: {mode}")


def decode_with_mode(src: bytes, mode: str) -> Tuple[bytes, int]:
    expected = resolve_decode_mode(mode, src)
    return lzss_decode(src, expected, allow_ff_padding=(mode == "eof"))


def patch_size_field(data: bytes, mode: str) -> bytes:
    result = bytearray(data)
    if mode == "eof":
        return bytes(result)
    if mode == "u32@0x08":
        value, offset = len(result), 0x08
    elif mode == "u32@0x14":
        value, offset = len(result), 0x14
    elif mode == "u32x4@0x08":
        if len(result) & 3:
            raise ValueError("resource length must be divisible by 4 for u32x4@0x08 size field")
        value, offset = len(result) // 4, 0x08
    else:
        raise ValueError(f"unsupported LZSS decode mode: {mode}")
    write_u32(result, offset, value)
    return bytes(result)


def validate_dynamic_header_resource(data: bytes) -> bytes:
    """Validate an edited resource with its dynamic LE32 segment directory.

    The first dword is the header byte size. Remaining dwords in that header
    are strictly increasing segment end offsets; the last one must equal the
    decoded resource length. This does not guess how to relocate script
    pointers when a text edit changes the size of an earlier segment.
    """
    if len(data) < 0x14:
        raise ValueError("dynamic-header resource is shorter than its minimum header")
    header_size = read_u32(data, 0)
    if not 0x14 <= header_size <= 0x100 or (header_size & 3):
        raise ValueError(f"invalid dynamic header size: {header_size:#x}")
    if header_size > len(data):
        raise ValueError("dynamic header extends beyond the decoded resource")

    boundaries = [read_u32(data, offset) for offset in range(4, header_size, 4)]
    if len(boundaries) < 4:
        raise ValueError("dynamic header has too few segment boundaries")

    previous = header_size
    for index, boundary in enumerate(boundaries):
        if boundary <= previous or boundary > 0x02000000:
            raise ValueError(
                f"invalid segment boundary {index}: {boundary:#x} "
                f"(previous={previous:#x})"
            )
        previous = boundary

    if boundaries[-1] != len(data):
        raise ValueError(
            "dynamic-header final boundary does not match decoded resource size: "
            f"{boundaries[-1]:#x} != {len(data):#x}; rebuild the segment directory "
            "and dependent offsets before packing"
        )
    return data


def encode_dynamic_lzss_resource(data: bytes) -> bytes:
    """Compress a validated dynamic-header resource and verify full round-trip."""
    prepared = validate_dynamic_header_resource(data)
    payload = lzss_encode(prepared)
    decoded, consumed = lzss_decode(payload, len(prepared))
    if decoded != prepared or consumed != len(payload):
        raise RuntimeError("dynamic-header LZSS encoder round-trip failed")
    return payload


class EpicaContainer:
    def __init__(self, path: Path):
        self.path = path
        self.data = path.read_bytes()
        if len(self.data) < DIR_SIZE:
            raise ValueError(f"file is too small to contain the 0x1800-byte directory: {path}")
        self.records: List[Tuple[int, int]] = [struct.unpack_from("<II", self.data, i * 8) for i in range(DIR_SLOTS)]
        self.active: List[dict] = []
        self.terminator_id: Optional[int] = None
        self._parse()

    def _parse(self) -> None:
        previous_offset = DIR_SIZE
        for rid, (offset, size) in enumerate(self.records):
            if size == 0:
                if offset >= DIR_SIZE:
                    self.terminator_id = rid
                # The remaining directory slots are zero-filled, except the
                # single EOF marker (offset=file_size, size=0).
                continue
            if offset < DIR_SIZE:
                raise ValueError(f"resource {rid}: payload offset {offset:#x} overlaps directory")
            end = offset + size
            if end > len(self.data):
                raise ValueError(f"resource {rid}: payload range {offset:#x}+{size:#x} exceeds file size {len(self.data):#x}")
            if offset < previous_offset:
                raise ValueError(f"resource {rid}: directory offsets are not ascending")
            if self.active:
                previous = self.active[-1]
                previous_end = previous["offset"] + previous["stored_size"]
                if offset < previous_end:
                    raise ValueError(
                        f"resource {rid}: payload overlaps resource {previous['id']} "
                        f"(offset {offset:#x} < previous end {previous_end:#x})"
                    )
            previous_offset = offset
            self.active.append({"id": rid, "offset": offset, "stored_size": size})

        if not self.active:
            raise ValueError("no active resource records found")
        # The supplied EPICA.BIN has one final zero-size EOF marker immediately
        # after its 702 payload entries. Keep that structure when rebuilding.
        expected_ids = list(range(len(self.active)))
        actual_ids = [r["id"] for r in self.active]
        if actual_ids != expected_ids:
            raise ValueError("active resource IDs are not contiguous from zero; refusing unsafe rebuild")

    def payload(self, rid: int) -> bytes:
        if rid < 0 or rid >= len(self.active) or self.active[rid]["id"] != rid:
            raise IndexError(f"resource ID out of range: {rid}")
        r = self.active[rid]
        return self.data[r["offset"]:r["offset"] + r["stored_size"]]


def default_spec_for(rid: int) -> dict:
    if rid in BUILTIN_SPECS:
        return dict(BUILTIN_SPECS[rid])
    if rid in BUILTIN_RAW_SPECS:
        return dict(BUILTIN_RAW_SPECS[rid])
    return {"codec": "raw", "decode_mode": None, "note": "not auto-classified; preserved as stored bytes"}


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    tmp.replace(path)


def cmd_inspect(args: argparse.Namespace) -> int:
    container = EpicaContainer(Path(args.container))
    known = sum(1 for r in container.active if r["id"] in BUILTIN_SPECS)
    print(f"Container: {container.path}")
    print(f"File size: {len(container.data):,} bytes ({len(container.data):#x})")
    print(f"Directory: {DIR_SLOTS} records / {DIR_SIZE:#x} bytes")
    print(f"Active resources: {len(container.active)} (IDs 0..{len(container.active)-1})")
    print(f"Built-in LZSS resources: {known}")
    print(f"EOF marker: {container.terminator_id}")
    print("\nID      OFFSET      STORED     CODEC       MODE")
    for r in container.active:
        rid = r["id"]
        spec = default_spec_for(rid)
        print(f"{rid:03d}  {r['offset']:08X}  {r['stored_size']:08X}  {spec['codec']:10s}  {spec.get('decode_mode') or '-'}")
    return 0


def cmd_unpack(args: argparse.Namespace) -> int:
    source = Path(args.container).resolve()
    output = Path(args.output).resolve()
    if output.exists() and any(output.iterdir()) and not args.force:
        raise FileExistsError(f"output directory is not empty: {output} (use --force to overwrite)")
    output.mkdir(parents=True, exist_ok=True)
    resources_dir = output / "resources"
    resources_dir.mkdir(exist_ok=True)
    container = EpicaContainer(source)

    manifest = {
        "format": "EPICA.BIN resource directory",
        "tool_version": TOOL_VERSION,
        "source_file": str(source),
        "source_sha256": sha256(container.data),
        "source_size": len(container.data),
        "directory_slots": DIR_SLOTS,
        "directory_size": DIR_SIZE,
        "data_alignment": DATA_ALIGN,
        "active_resource_count": len(container.active),
        "eof_marker_id": container.terminator_id,
        "prefix_file": "container_prefix.bin",
        "entries": [],
    }
    atomic_write(output / "container_prefix.bin", container.data[:DIR_SIZE])

    for record in container.active:
        rid = record["id"]
        stored = container.payload(rid)
        spec = default_spec_for(rid)
        mode = spec.get("decode_mode")
        if spec["codec"] == "lzss":
            decoded, consumed = decode_with_mode(stored, mode)
            if mode != "eof" and consumed != len(stored):
                raise ValueError(
                    f"resource {rid}: {mode} decoded {len(decoded):#x} bytes but consumed {consumed:#x}/{len(stored):#x}; "
                    "check the codec preset before extracting"
                )
            contents = decoded
            tail_file = None
            tail_size = 0
            if consumed < len(stored):
                tail_file = f"resources/{rid:04d}.tail.bin"
                tail = stored[consumed:]
                atomic_write(output / tail_file, tail)
                tail_size = len(tail)
        else:
            contents = stored
            consumed = len(stored)
            tail_file = None
            tail_size = 0

        resource_file = f"resources/{rid:04d}.bin"
        atomic_write(output / resource_file, contents)
        entry = {
            "id": rid,
            "offset": record["offset"],
            "stored_size": record["stored_size"],
            "codec": spec["codec"],
            "decode_mode": mode,
            "note": spec.get("note", ""),
            "file": resource_file,
            "decoded_size": len(contents),
            "decoded_sha256": sha256(contents),
            "stored_sha256": sha256(stored),
            "decoder_consumed": consumed,
            "tail_file": tail_file,
            "tail_size": tail_size,
        }
        manifest["entries"].append(entry)

    atomic_write(output / "manifest.json", (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    print(f"Extracted {len(container.active)} resources to: {output}")
    print(f"LZSS decoded: {sum(1 for e in manifest['entries'] if e['codec']=='lzss')}")
    print(f"Raw/stored: {sum(1 for e in manifest['entries'] if e['codec']=='raw')}")
    print(f"Manifest: {output / 'manifest.json'}")
    return 0


def load_manifest(workdir: Path) -> dict:
    path = workdir / "manifest.json"
    if not path.is_file():
        raise FileNotFoundError(f"manifest not found: {path}")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if manifest.get("format") != "EPICA.BIN resource directory":
        raise ValueError("not an EPICA.BIN resource manifest")
    if len(manifest.get("entries", [])) != manifest.get("active_resource_count"):
        raise ValueError("manifest entry count does not match active_resource_count")
    return manifest



EVENT120_SCROLL_RESOURCE_ID = 1
EVENT120_SCROLL_STEP_RESOURCE_OFFSET = 0x26A70
EVENT120_SCROLL_COUNT_RESOURCE_OFFSET = 0x26A80
EVENT120_SCROLL_STEP_OLD = struct.pack("<I", 0x24120002)
EVENT120_SCROLL_STEP_NEW = struct.pack("<I", 0x24120010)
EVENT120_SCROLL_COUNT_OLD = struct.pack("<I", 0x24150008)
EVENT120_SCROLL_COUNT_NEW = struct.pack("<I", 0x24150001)

# Extend only Event120 event-state record 0's glyph packet ring. The second
# 70-slot row is intentionally unchanged. These are Resource-1-relative
# instruction offsets, guarded by the two allocator callsites below.
EVENT120_DIALOGUE_RING_FIRST_CAP_OFFSET = 0x26A30
EVENT120_DIALOGUE_RING_FIRST_CALL_OFFSET = 0x26A5C
EVENT120_DIALOGUE_RING_SECOND_CAP_OFFSET = 0x26AD0
EVENT120_DIALOGUE_RING_SECOND_CALL_OFFSET = 0x26AE4
EVENT120_DIALOGUE_RING_CAP_OLD = struct.pack("<I", 0x24040046)  # addiu a0,zero,70
EVENT120_DIALOGUE_RING_CAP_NEW = struct.pack("<I", 0x240400A0)  # addiu a0,zero,160
EVENT120_DIALOGUE_RING_SECOND_CAP = struct.pack("<I", 0x24040046)
EVENT120_DIALOGUE_RING_ALLOCATOR_CALL = struct.pack("<I", 0x0C007FA2)  # jal 0x8001FE88


def _event120_dialogue_ring_locations(data: bytes) -> Tuple[int, int, int, int, int, int]:
    if len(data) < DIR_SIZE:
        raise ValueError("EPICA directory is truncated")
    offset, size = struct.unpack_from("<II", data, EVENT120_SCROLL_RESOURCE_ID * 8)
    required = max(
        EVENT120_DIALOGUE_RING_FIRST_CAP_OFFSET,
        EVENT120_DIALOGUE_RING_FIRST_CALL_OFFSET,
        EVENT120_DIALOGUE_RING_SECOND_CAP_OFFSET,
        EVENT120_DIALOGUE_RING_SECOND_CALL_OFFSET,
    ) + 4
    if offset < DIR_SIZE or size < required or offset + size > len(data):
        raise ValueError("Resource-1 range is invalid for Event120 dialogue-ring patch")
    return (
        offset,
        size,
        offset + EVENT120_DIALOGUE_RING_FIRST_CAP_OFFSET,
        offset + EVENT120_DIALOGUE_RING_FIRST_CALL_OFFSET,
        offset + EVENT120_DIALOGUE_RING_SECOND_CAP_OFFSET,
        offset + EVENT120_DIALOGUE_RING_SECOND_CALL_OFFSET,
    )


def patch_event120_dialogue_ring_bytes(data: bytes) -> Tuple[bytes, dict]:
    resource_offset, resource_size, first_cap, first_call, second_cap, second_call = (
        _event120_dialogue_ring_locations(data)
    )
    out = bytearray(data)

    # Refuse to patch if the original Event120 allocator sequence has moved or
    # if the independently allocated second row no longer has capacity 70.
    if bytes(out[first_call:first_call + 4]) != EVENT120_DIALOGUE_RING_ALLOCATOR_CALL:
        raise ValueError(
            "Event120 first child allocator callsite mismatch at "
            f"{first_call:#x}: {bytes(out[first_call:first_call + 4]).hex()}"
        )
    if bytes(out[second_cap:second_cap + 4]) != EVENT120_DIALOGUE_RING_SECOND_CAP:
        raise ValueError(
            "Event120 second child capacity mismatch at "
            f"{second_cap:#x}: {bytes(out[second_cap:second_cap + 4]).hex()}"
        )
    if bytes(out[second_call:second_call + 4]) != EVENT120_DIALOGUE_RING_ALLOCATOR_CALL:
        raise ValueError(
            "Event120 second child allocator callsite mismatch at "
            f"{second_call:#x}: {bytes(out[second_call:second_call + 4]).hex()}"
        )

    current = bytes(out[first_cap:first_cap + 4])
    changed = []
    if current == EVENT120_DIALOGUE_RING_CAP_OLD:
        out[first_cap:first_cap + 4] = EVENT120_DIALOGUE_RING_CAP_NEW
        changed.append(first_cap)
    elif current != EVENT120_DIALOGUE_RING_CAP_NEW:
        raise ValueError(
            "Event120 first child capacity mismatch at "
            f"{first_cap:#x}: {current.hex()} "
            f"(expected {EVENT120_DIALOGUE_RING_CAP_OLD.hex()} or "
            f"{EVENT120_DIALOGUE_RING_CAP_NEW.hex()})"
        )

    result = bytes(out)
    verify_event120_dialogue_ring_bytes(result)
    return result, {
        "resource_file_offset": resource_offset,
        "resource_size": resource_size,
        "first_capacity_offset": first_cap,
        "first_capacity": 160,
        "first_range": [0, 160],
        "second_capacity_offset": second_cap,
        "second_capacity": 70,
        "second_range": [160, 230],
        "combined_capacity": 230,
        "draw_record_pool_capacity": 288,
        "changed_offsets": changed,
    }


def verify_event120_dialogue_ring_bytes(data: bytes) -> dict:
    _, _, first_cap, first_call, second_cap, second_call = (
        _event120_dialogue_ring_locations(data)
    )
    first = bytes(data[first_cap:first_cap + 4])
    second = bytes(data[second_cap:second_cap + 4])
    if first != EVENT120_DIALOGUE_RING_CAP_NEW:
        raise ValueError(f"Event120 first dialogue ring is not 160: {first.hex()}")
    if second != EVENT120_DIALOGUE_RING_SECOND_CAP:
        raise ValueError(f"Event120 second child row must remain 70: {second.hex()}")
    if bytes(data[first_call:first_call + 4]) != EVENT120_DIALOGUE_RING_ALLOCATOR_CALL:
        raise ValueError("Event120 first allocator callsite changed")
    if bytes(data[second_call:second_call + 4]) != EVENT120_DIALOGUE_RING_ALLOCATOR_CALL:
        raise ValueError("Event120 second allocator callsite changed")
    return {
        "first_capacity_offset": first_cap,
        "first_capacity": 160,
        "first_range": [0, 160],
        "second_capacity_offset": second_cap,
        "second_capacity": 70,
        "second_range": [160, 230],
        "combined_capacity": 230,
        "draw_record_pool_capacity": 288,
    }


def cmd_verify_event120_dialogue_ring(args: argparse.Namespace) -> int:
    container = EpicaContainer(Path(args.container))
    result = verify_event120_dialogue_ring_bytes(container.data)
    print("PASS: Event120 dialogue ring is 160 slots; second row remains 70.")
    print(f"Record-0 packet range: [{result['first_range'][0]}, {result['first_range'][1]})")
    print(f"Second packet range: [{result['second_range'][0]}, {result['second_range'][1]})")
    print(
        f"Combined Event120 slots: {result['combined_capacity']} / "
        f"{result['draw_record_pool_capacity']} draw records."
    )
    return 0


def _event120_scroll_locations(data: bytes) -> Tuple[int, int, int]:
    if len(data) < DIR_SIZE:
        raise ValueError("EPICA directory is truncated")
    offset, size = struct.unpack_from("<II", data, EVENT120_SCROLL_RESOURCE_ID * 8)
    required = max(EVENT120_SCROLL_STEP_RESOURCE_OFFSET, EVENT120_SCROLL_COUNT_RESOURCE_OFFSET) + 4
    if offset < DIR_SIZE or size < required or offset + size > len(data):
        raise ValueError("Resource-1 range is invalid for Event120 patch")
    return offset, size, offset + EVENT120_SCROLL_STEP_RESOURCE_OFFSET


def patch_event120_atomic_scroll_bytes(data: bytes) -> Tuple[bytes, dict]:
    resource_offset, resource_size, step_pos = _event120_scroll_locations(data)
    count_pos = resource_offset + EVENT120_SCROLL_COUNT_RESOURCE_OFFSET
    out = bytearray(data)
    changed = []
    for pos, old, new, label in (
        (step_pos, EVENT120_SCROLL_STEP_OLD, EVENT120_SCROLL_STEP_NEW, "step"),
        (count_pos, EVENT120_SCROLL_COUNT_OLD, EVENT120_SCROLL_COUNT_NEW, "count"),
    ):
        current = bytes(out[pos:pos + 4])
        if current == new:
            continue
        if current != old:
            raise ValueError(
                f"Event120 {label} instruction mismatch at {pos:#x}: "
                f"{current.hex()} (expected {old.hex()} or {new.hex()})"
            )
        out[pos:pos + 4] = new
        changed.append(pos)
    result = bytes(out)
    verify_event120_atomic_scroll_bytes(result)
    return result, {
        "resource_file_offset": resource_offset,
        "resource_size": resource_size,
        "step_offset": step_pos,
        "count_offset": count_pos,
        "changed_offsets": changed,
    }


def verify_event120_atomic_scroll_bytes(data: bytes) -> dict:
    resource_offset, resource_size, step_pos = _event120_scroll_locations(data)
    count_pos = resource_offset + EVENT120_SCROLL_COUNT_RESOURCE_OFFSET
    step = data[step_pos:step_pos + 4]
    count = data[count_pos:count_pos + 4]
    if step != EVENT120_SCROLL_STEP_NEW or count != EVENT120_SCROLL_COUNT_NEW:
        raise ValueError(
            f"Event120 atomic scroll patch missing: step={step.hex()}, count={count.hex()}"
        )
    return {"step_offset": step_pos, "count_offset": count_pos,
            "step_word": step.hex(), "count_word": count.hex()}


def cmd_verify_event120_scroll(args: argparse.Namespace) -> int:
    container = EpicaContainer(Path(args.container))
    result = verify_event120_atomic_scroll_bytes(container.data)
    print("PASS: Event120 atomic 16px line scroll is present.")
    print(f"Step: EPICA+{result['step_offset']:#x} = {result['step_word']}")
    print(f"Count: EPICA+{result['count_offset']:#x} = {result['count_word']}")
    return 0


def cmd_set_codec(args: argparse.Namespace) -> int:
    workdir = Path(args.workdir).resolve()
    manifest = load_manifest(workdir)
    rid = args.id
    if rid < 0 or rid >= len(manifest["entries"]):
        raise IndexError(f"resource ID out of range: {rid}")
    entry = manifest["entries"][rid]
    path = workdir / entry["file"]
    if not path.is_file():
        raise FileNotFoundError(path)
    compressed = path.read_bytes()
    decoded, consumed = decode_with_mode(compressed, args.mode)
    if args.mode != "eof" and consumed != len(compressed):
        raise ValueError(f"decoded {len(decoded):#x} bytes but consumed {consumed:#x}/{len(compressed):#x}; mode may be wrong")
    tail = compressed[consumed:]
    tail_file = None
    if tail:
        tail_file = f"resources/{rid:04d}.tail.bin"
        atomic_write(workdir / tail_file, tail)
    else:
        old_tail = entry.get("tail_file")
        if old_tail:
            try:
                (workdir / old_tail).unlink()
            except FileNotFoundError:
                pass
    atomic_write(path, decoded)
    entry["codec"] = "lzss"
    entry["decode_mode"] = args.mode
    entry["note"] = "user-added LZSS codec override"
    entry["decoded_size"] = len(decoded)
    entry["decoded_sha256"] = sha256(decoded)
    entry["decoder_consumed"] = consumed
    entry["stored_size"] = len(compressed)
    entry["stored_sha256"] = sha256(compressed)
    entry["tail_file"] = tail_file
    entry["tail_size"] = len(tail)
    (workdir / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Resource {rid} is now marked LZSS/{args.mode}; decoded {len(decoded):,} bytes.")
    return 0


def cmd_pack(args: argparse.Namespace) -> int:
    workdir = Path(args.workdir).resolve()
    output = Path(args.output).resolve()
    manifest = load_manifest(workdir)
    prefix_path = workdir / manifest.get("prefix_file", "container_prefix.bin")
    if not prefix_path.is_file():
        raise FileNotFoundError(f"directory prefix missing: {prefix_path}")
    prefix = prefix_path.read_bytes()
    if len(prefix) != DIR_SIZE:
        raise ValueError(f"container prefix must be exactly {DIR_SIZE:#x} bytes")

    base_path = Path(args.base).resolve() if args.base else Path(manifest.get("source_file", ""))
    base_container: Optional[EpicaContainer] = None
    base_matches = False
    if base_path and base_path.is_file():
        base_container = EpicaContainer(base_path)
        base_matches = sha256(base_container.data) == manifest.get("source_sha256")
        if not base_matches:
            print("WARNING: base container SHA-256 differs from the extraction source; unchanged original payload reuse is disabled.", file=sys.stderr)
    else:
        print("WARNING: original EPICA.BIN not found; all LZSS resources will be recompressed.", file=sys.stderr)

    payloads: List[bytes] = []
    changed_ids: List[int] = []
    for entry in manifest["entries"]:
        rid = int(entry["id"])
        path = workdir / entry["file"]
        if not path.is_file():
            raise FileNotFoundError(f"resource {rid} file missing: {path}")
        working = path.read_bytes()
        working_hash = sha256(working)
        unchanged = working_hash == entry.get("decoded_sha256")

        if unchanged and base_container is not None and base_matches:
            payload = base_container.payload(rid)
        else:
            if not unchanged:
                changed_ids.append(rid)
            if entry["codec"] == "raw":
                payload = working
            elif entry["codec"] == "lzss":
                mode = entry.get("decode_mode") or "eof"
                if mode == "dynamic-header-final-boundary":
                    payload = encode_dynamic_lzss_resource(working)
                else:
                    prepared = patch_size_field(working, mode)
                    payload = lzss_encode(prepared)
                    roundtrip, used = lzss_decode(payload, len(prepared))
                    if roundtrip != prepared or used != len(payload):
                        raise RuntimeError(f"resource {rid}: internal LZSS encoder round-trip failed")
                tail_name = entry.get("tail_file")
                if tail_name:
                    tail_path = workdir / tail_name
                    if not tail_path.is_file():
                        raise FileNotFoundError(f"resource {rid}: preserved tail missing: {tail_path}")
                    payload += tail_path.read_bytes()
            else:
                raise ValueError(f"resource {rid}: unknown codec {entry['codec']!r}")
        payloads.append(payload)

    if not changed_ids and base_container is not None and base_matches:
        if output.exists() and not args.force:
            raise FileExistsError(f"output exists: {output} (use --force to overwrite)")
        packed_data = base_container.data
        if args.event120_atomic_scroll:
            packed_data, report = patch_event120_atomic_scroll_bytes(packed_data)
            print(f"Event120 atomic scroll applied at {report['step_offset']:#x} and {report['count_offset']:#x}")
        if args.event120_dialogue_ring_160:
            packed_data, report = patch_event120_dialogue_ring_bytes(packed_data)
            print(
                "Event120 record-0 dialogue ring set to 160; "
                f"second row remains 70 at Resource-1+{report['second_capacity_offset'] - report['resource_file_offset']:#x}"
            )
        atomic_write(output, packed_data)
        print(f"No resource changes detected; output written to {output}")
        print(f"SHA-256: {sha256(packed_data)}")
        return 0

    if output.exists() and not args.force:
        raise FileExistsError(f"output exists: {output} (use --force to overwrite)")

    out = bytearray(prefix)
    for rid, payload in enumerate(payloads):
        new_offset = align_up(len(out), DATA_ALIGN)
        if new_offset > len(out):
            out.extend(b"\x00" * (new_offset - len(out)))
        new_size = len(payload)
        if new_offset + new_size > 0xFFFFFFFF or new_size > 0xFFFFFFFF:
            raise ValueError(f"resource {rid} exceeds 32-bit directory limits")
        struct.pack_into("<II", out, rid * 8, new_offset, new_size)
        out.extend(payload)

    final_size = align_up(len(out), DATA_ALIGN)
    if final_size > len(out):
        out.extend(b"\x00" * (final_size - len(out)))

    eof_id = manifest.get("eof_marker_id")
    if eof_id is not None and 0 <= int(eof_id) < DIR_SLOTS:
        struct.pack_into("<II", out, int(eof_id) * 8, len(out), 0)

    # Any directory slots beyond active resources and the EOF marker remain
    # zero in the extracted prefix. The source format uses 768 entries total.
    for rid in range(len(payloads) + 1, DIR_SLOTS):
        if rid == eof_id:
            continue
        struct.pack_into("<II", out, rid * 8, 0, 0)

    packed_data = bytes(out)
    if args.event120_atomic_scroll:
        packed_data, report = patch_event120_atomic_scroll_bytes(packed_data)
        print(f"Event120 atomic scroll applied at {report['step_offset']:#x} and {report['count_offset']:#x}")
    if args.event120_dialogue_ring_160:
        packed_data, report = patch_event120_dialogue_ring_bytes(packed_data)
        print(
            "Event120 record-0 dialogue ring set to 160; "
            f"second row remains 70 at Resource-1+{report['second_capacity_offset'] - report['resource_file_offset']:#x}"
        )
    atomic_write(output, packed_data)
    check = EpicaContainer(output)
    if args.event120_atomic_scroll:
        verify_event120_atomic_scroll_bytes(check.data)
    if args.event120_dialogue_ring_160:
        verify_event120_dialogue_ring_bytes(check.data)
    print(f"Repacked {len(payloads)} resources to: {output}")
    print(f"Changed resources: {', '.join(map(str, changed_ids)) if changed_ids else '(none)'}")
    print(f"Final size: {len(out):,} bytes ({len(out):#x})")
    print(f"Directory check: {len(check.active)} active resources; EOF marker {check.terminator_id}")
    print(f"SHA-256: {sha256(packed_data)}")
    return 0


def cmd_decode(args: argparse.Namespace) -> int:
    src = Path(args.input).read_bytes()
    if args.mode == "exact":
        if args.size is None:
            raise ValueError("--size is required for mode=exact")
        decoded, consumed = lzss_decode(src, args.size)
    else:
        decoded, consumed = decode_with_mode(src, args.mode)
    atomic_write(Path(args.output), decoded)
    print(f"Decoded {len(decoded):,} bytes; consumed {consumed:,}/{len(src):,} compressed bytes.")
    return 0


def cmd_encode(args: argparse.Namespace) -> int:
    src = Path(args.input).read_bytes()
    encoded = lzss_encode(src)
    decoded, used = lzss_decode(encoded, len(src))
    if decoded != src or used != len(encoded):
        raise RuntimeError("encoder self-check failed")
    atomic_write(Path(args.output), encoded)
    ratio = (len(encoded) / len(src)) if src else 0.0
    print(f"Encoded {len(src):,} -> {len(encoded):,} bytes ({ratio:.1%} of input). Round-trip OK.")
    return 0


def cmd_selftest(args: argparse.Namespace) -> int:
    container = EpicaContainer(Path(args.container))
    tested = 0
    total_in = 0
    total_out = 0
    for rid, spec in sorted(BUILTIN_SPECS.items()):
        if rid >= len(container.active):
            raise ValueError(f"built-in resource ID {rid} is missing from this container")
        stored = container.payload(rid)
        decoded, consumed = decode_with_mode(stored, spec["decode_mode"])
        if spec["decode_mode"] != "eof" and consumed != len(stored):
            raise RuntimeError(f"resource {rid}: preset consumed {consumed:#x}/{len(stored):#x}")
        encoded = lzss_encode(decoded)
        roundtrip, used = lzss_decode(encoded, len(decoded))
        if roundtrip != decoded or used != len(encoded):
            raise RuntimeError(f"resource {rid}: compressor round-trip failed")
        tested += 1
        total_in += len(stored)
        total_out += len(decoded)
        print(f"OK {rid:03d}: stored={len(stored):7,} decoded={len(decoded):7,} new_lzss={len(encoded):7,}")
    print(f"\nPASS: {tested} known LZSS resources; {total_in:,} stored -> {total_out:,} expanded bytes.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="EPICA.BIN unpacker/repacker and compatible PS1 LZSS compressor/decompressor",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python epica_tool.py inspect EPICA.BIN\n"
            "  python epica_tool.py unpack EPICA.BIN -o EPICA_work\n"
            "  python epica_tool.py pack EPICA_work -o EPICA_TRANSLATED.BIN --base EPICA.BIN\n"
            "  python epica_tool.py set-codec EPICA_work --id 123 --codec lzss --mode eof\n"
            "  python epica_tool.py selftest EPICA.BIN\n"
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("inspect", help="show EPICA.BIN directory and known codecs")
    p.add_argument("container")
    p.set_defaults(func=cmd_inspect)

    p = sub.add_parser("unpack", help="extract all resources; decode built-in LZSS resource families")
    p.add_argument("container")
    p.add_argument("-o", "--output", required=True)
    p.add_argument("--force", action="store_true", help="allow extraction into a non-empty output directory")
    p.set_defaults(func=cmd_unpack)

    p = sub.add_parser("pack", help="rebuild EPICA.BIN from an unpacked work directory")
    p.add_argument("workdir")
    p.add_argument("-o", "--output", required=True)
    p.add_argument("--base", help="original EPICA.BIN (used to preserve unchanged compressed bytes)")
    p.add_argument("--force", action="store_true", help="overwrite output file")
    p.add_argument("--event120-atomic-scroll", action="store_true",
                   help="apply one 16px Event120 row shift per update")
    p.add_argument("--event120-dialogue-ring-160", action="store_true",
                   help="extend only Event120 record-0 packet ring from 70 to 160 slots")
    p.set_defaults(func=cmd_pack)

    p = sub.add_parser("verify-event120-scroll", help="verify the Event120 atomic scroll patch")
    p.add_argument("container")
    p.set_defaults(func=cmd_verify_event120_scroll)

    p = sub.add_parser("verify-event120-dialogue-ring",
                       help="verify the 160-slot first Event120 dialogue ring")
    p.add_argument("container")
    p.set_defaults(func=cmd_verify_event120_dialogue_ring)

    p = sub.add_parser("set-codec", help="decode an additional resource and mark it as LZSS in manifest")
    p.add_argument("workdir")
    p.add_argument("--id", type=parse_int, required=True)
    p.add_argument("--codec", choices=["lzss"], default="lzss")
    p.add_argument("--mode", choices=["eof", "u32@0x08", "u32@0x14", "u32x4@0x08"], required=True)
    p.set_defaults(func=cmd_set_codec)

    p = sub.add_parser("decode", help="decode one standalone LZSS file")
    p.add_argument("input")
    p.add_argument("-o", "--output", required=True)
    p.add_argument("--mode", choices=["eof", "u32@0x08", "u32@0x14", "u32x4@0x08", "exact"], default="eof")
    p.add_argument("--size", type=parse_int, help="expanded byte count when --mode exact")
    p.set_defaults(func=cmd_decode)

    p = sub.add_parser("encode", help="compress one standalone file with the game's LZSS format")
    p.add_argument("input")
    p.add_argument("-o", "--output", required=True)
    p.set_defaults(func=cmd_encode)

    p = sub.add_parser("selftest", help="test all built-in EPICA LZSS presets and compressor round-trips")
    p.add_argument("container")
    p.set_defaults(func=cmd_selftest)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (OSError, ValueError, EOFError, IndexError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())