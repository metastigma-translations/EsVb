#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EPICA resource, TIM and custom image-set inventory/export/import tool.

Workflow:
  1. epica_tool.py unpack EPICA.BIN -o EPICA_work
  2. epica_texture_tool.pyz prepare --workdir EPICA_work
  3. epica_texture_tool.pyz export --workdir EPICA_work --outdir EPICA_TEXTURES
  4. epica_texture_tool.pyz graphics-export --workdir EPICA_work --outdir EPICA_GRAPHICS
  5. edit fixed-size TIM/root blocks or decoded 288-byte P2 tiles
  6. epica_texture_tool.pyz import ... (standard TIMs)
  7. epica_texture_tool.pyz graphics-import ... (root/CLUT/P2 image-set data)
  8. epica_tool.py pack the resulting workdir using --base EPICA.BIN

Unknown resource payloads are never declared uncompressed by this tool. Inner
LZSS promotion is limited to the exact, regression-pinned 192-resource set and
requires a valid dynamic segment directory plus full input consumption. The
39 custom image sets are parsed as P0/P1/P2; P2 colour depth remains unknown,
so P2 blocks are exported/imported as raw decoded bytes without PNG inference.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import shutil
import struct
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Optional

EXPECTED_SOURCE_SHA256 = "cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e"
EXPECTED_INNER_LZSS_IDS = (
    481, 482, 483, 484, 485, 486, 487, 490, 491, 493, 495, 496,
    497, 498, 499, 500, 501, 502, 503, 504, 506, 507, 508, 511,
    512, 513, 514, 515, 516, 517, 518, 519, 521, 522, 523, 524,
    525, 526, 529, 530, 531, 532, 536, 540, 541, 544, 545, 546,
    547, 548, 549, 550, 552, 553, 554, 555, 556, 557, 558, 559,
    560, 561, 562, 564, 566, 567, 568, 569, 571, 572, 574, 576,
    577, 578, 579, 581, 582, 583, 585, 586, 587, 588, 589, 590,
    592, 593, 594, 595, 596, 597, 598, 599, 600, 601, 602, 603,
    604, 605, 606, 607, 608, 609, 610, 611, 612, 613, 614, 615,
    616, 617, 618, 619, 620, 621, 622, 623, 624, 625, 626, 627,
    628, 629, 630, 631, 632, 633, 634, 635, 636, 637, 638, 639,
    640, 641, 642, 643, 644, 645, 646, 647, 648, 649, 650, 651,
    652, 653, 654, 655, 656, 657, 658, 659, 660, 661, 662, 663,
    664, 665, 666, 667, 668, 669, 670, 671, 672, 673, 674, 675,
    676, 677, 678, 679, 680, 681, 682, 683, 684, 685, 686, 687,
    688, 689, 690, 691, 692, 693, 694, 695, 696, 697, 698, 699,
)
INNER_MODE = "dynamic-header-final-boundary"
FORMAT_NAME = "EPICA resource LZSS / dynamic segment directory"
EXPECTED_TIM_COUNT = 213
EXPECTED_OUTER_LZSS_COUNT = 73
# IDs 9/10 are raw custom startup graphics descriptors, not standard TIM resources.
NON_STANDARD_TIM_SIGNATURE_IDS = {9, 10}

# Resource 7 is sampled by the game through a 4bpp TPAGE, despite its TIM header mode=8bpp.
TIM_RUNTIME_VIEW_OVERRIDES = {(7, 0): {
    "view_mode": 0,
    "view_bpp": 4,
    "view_interpretation": "game 4bpp TPAGE; TIM header flags remain 0x09",
    "view_note": "Renderer 0x80081060 uses 4bpp 8x8 glyph cells; 64 VRAM words per row therefore expose 256 pixels. Raw 25,600-byte image block and TIM flags are preserved.",
    "view_evidence": {"renderer_va": "0x80081060", "direct_jal_callsites": 52, "tpage": "4bpp", "clut": "0x3F38"},
}}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_epica_tool(path: Path):
    spec = importlib.util.spec_from_file_location("epica_tool", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load epica_tool.py: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def probe_dynamic_lzss(src: bytes, codec: Any) -> tuple[bytes, dict[str, Any]]:
    """Strictly validate the nested dynamic-header LZSS format."""
    if len(src) < 8:
        raise ValueError("resource too short for an inner LZSS stream")
    first, _ = codec.lzss_decode(src, 4)
    header_size = struct.unpack_from("<I", first, 0)[0]
    if not 0x14 <= header_size <= 0x100 or header_size & 3:
        raise ValueError(f"invalid dynamic header size {header_size:#x}")
    header, _ = codec.lzss_decode(src, header_size)
    if len(header) != header_size or struct.unpack_from("<I", header, 0)[0] != header_size:
        raise ValueError("dynamic header-only decode is inconsistent")
    count = (header_size - 4) // 4
    if count < 4:
        raise ValueError("too few segment boundaries")
    boundaries = list(struct.unpack_from("<" + "I" * count, header, 4))
    if boundaries[0] < header_size or any(a >= b for a, b in zip(boundaries, boundaries[1:])):
        raise ValueError("segment boundaries are not strictly increasing")
    decoded_size = boundaries[-1]
    if not header_size <= decoded_size <= 0x02000000:
        raise ValueError(f"decoded final boundary out of range: {decoded_size:#x}")
    decoded, consumed = codec.lzss_decode(src, decoded_size)
    if len(decoded) != decoded_size or consumed != len(src) or decoded[:header_size] != header:
        raise ValueError(
            f"inner LZSS did not validate exactly (decoded={len(decoded):#x}/{decoded_size:#x}, "
            f"consumed={consumed:#x}/{len(src):#x})"
        )
    return decoded, {
        "format": FORMAT_NAME,
        "header_size": header_size,
        "segment_boundaries": boundaries,
        "segment_count": len(boundaries),
        "final_decoded_boundary": decoded_size,
        "compressed_bytes_consumed": consumed,
        "compressed_tail_size": 0,
        "decode_mode": INNER_MODE,
    }


def prepare_inner_resources(workdir: Path, epica_tool: Path) -> dict[str, Any]:
    """Decode the known inner-LZSS family and record it in manifest.json."""
    manifest_path = workdir / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"EPICA manifest missing: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("format") != "EPICA.BIN resource directory":
        raise ValueError("workdir is not an EPICA extraction")
    if len(manifest.get("entries", [])) != 702:
        raise ValueError("workdir does not contain the expected 702 EPICA resources")
    codec = load_epica_tool(epica_tool)
    entries = {int(e["id"]): e for e in manifest["entries"]}
    found: dict[int, tuple[bytes, dict[str, Any], str]] = {}
    already: set[int] = set()
    candidates: dict[int, str] = {}

    for rid, entry in sorted(entries.items()):
        path = workdir / entry["file"]
        if entry.get("inner_lzss", {}).get("format") == FORMAT_NAME:
            data = path.read_bytes()
            accepted_hashes = {entry.get("decoded_sha256"), entry.get("texture_working_sha256")}
            if sha256(data) not in accepted_hashes:
                raise ValueError(f"ID{rid:03d}: previously decoded inner resource hash mismatch")
            already.add(rid)
            continue
        if entry.get("codec") != "raw":
            continue
        stored = path.read_bytes()
        try:
            decoded, info = probe_dynamic_lzss(stored, codec)
        except (ValueError, EOFError, struct.error) as exc:
            candidates[rid] = str(exc)
            continue
        found[rid] = (decoded, info, sha256(stored))

    found_ids = set(found) | already
    expected = set(EXPECTED_INNER_LZSS_IDS)
    unexpected = sorted(found_ids - expected)
    missing = sorted(expected - found_ids)
    if unexpected or missing:
        raise RuntimeError(
            "inner-LZSS classification differs from the verified set; "
            f"unexpected={unexpected}, missing={missing}. No resources were changed."
        )

    if found:
        for rid, (decoded, info, stored_hash) in found.items():
            entry = entries[rid]
            path = workdir / entry["file"]
            stored_size = path.stat().st_size
            entry["pre_inner_codec"] = entry.get("codec", "unknown")
            entry["codec"] = "lzss"
            entry["decode_mode"] = INNER_MODE
            entry["note"] = (
                "Verified nested LZSS with dynamic LE32 segment directory; "
                "the decoded resource can be recompressed after edits."
            )
            entry["stored_size"] = stored_size
            entry["stored_sha256"] = stored_hash
            entry["decoded_size"] = len(decoded)
            entry["decoded_sha256"] = sha256(decoded)
            entry["decoder_consumed"] = info["compressed_bytes_consumed"]
            entry["tail_file"] = None
            entry["tail_size"] = 0
            entry["inner_lzss"] = info
            path.write_bytes(decoded)
        manifest["inner_lzss_postprocess"] = {
            "tool": "epica_texture_tool.pyz",
            "mode": INNER_MODE,
            "resource_count": len(found_ids),
            "resource_ids": sorted(found_ids),
            "note": "Pinned dynamic-header resources passed full-input-consumption and exact-size validation.",
        }
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    return {
        "count": len(found_ids),
        "decoded_now": len(found),
        "already_decoded": len(already),
        "ids": sorted(found_ids),
    }


def parse_tim(data: bytes, offset: int) -> Optional[dict[str, Any]]:
    """Parse one standard PS1 TIM at offset; validate exact block geometry."""
    if offset < 0 or offset + 8 > len(data):
        return None
    magic, flags = struct.unpack_from("<II", data, offset)
    if magic != 0x10 or flags & ~0xF:
        return None
    mode = flags & 7
    has_clut = bool(flags & 8)
    if mode not in (0, 1, 2, 3):
        return None
    pos = offset + 8

    def parse_block(at: int) -> Optional[dict[str, int]]:
        if at + 12 > len(data):
            return None
        size, x, y, w_words, height = struct.unpack_from("<IHHHH", data, at)
        expected = 12 + w_words * height * 2
        if size != expected or size < 12 or at + size > len(data) or not w_words or not height:
            return None
        return {
            "header_offset": at,
            "size": size,
            "x": x,
            "y": y,
            "w_words": w_words,
            "height": height,
            "data_offset": at + 12,
            "data_size": size - 12,
        }

    clut = None
    if has_clut:
        clut = parse_block(pos)
        if clut is None:
            return None
        pos += clut["size"]
    image = parse_block(pos)
    if image is None:
        return None
    row_bytes = image["w_words"] * 2
    if mode == 0:
        bpp, pixel_width = 4, image["w_words"] * 4
    elif mode == 1:
        bpp, pixel_width = 8, image["w_words"] * 2
    elif mode == 2:
        bpp, pixel_width = 16, image["w_words"]
    else:
        bpp, pixel_width = 24, (row_bytes * 2) // 3
    return {
        "offset": offset,
        "flags": flags,
        "mode": mode,
        "bpp": bpp,
        "has_clut": has_clut,
        "clut": clut,
        "image": image,
        "pixel_width": pixel_width,
        "height": image["height"],
        "row_bytes": row_bytes,
        "end_offset": image["header_offset"] + image["size"],
    }


def find_tims(data: bytes) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    pos = 0
    needle = b"\x10\x00\x00\x00"
    while True:
        pos = data.find(needle, pos)
        if pos < 0:
            break
        tim = parse_tim(data, pos)
        if tim:
            found.append(tim)
        pos += 1
    return found



class P2BitReader:
    """P2 bitstream reader: LE32 words, bits consumed from MSB to LSB."""
    def __init__(self, data: bytes):
        self.data = data
        self.pos = 0
        self.word = 0
        self.mask = 0

    def read(self, count: int) -> int:
        value = 0
        for _ in range(count):
            if self.mask == 0:
                if self.pos + 4 > len(self.data):
                    raise EOFError(f"P2 bitstream ended at byte {self.pos:#x}")
                self.word = int.from_bytes(self.data[self.pos:self.pos + 4], "little")
                self.pos += 4
                self.mask = 0x80000000
            value = (value << 1) | int(bool(self.word & self.mask))
            self.mask >>= 1
        return value

    def padding_is_zero(self) -> bool:
        if self.mask == 0:
            return True
        return (self.word & (self.mask | (self.mask - 1))) == 0


def decode_p2_lzw(src: bytes, expected_size: int = 0x120) -> bytes:
    """Decode the game's P2 LZW-like tile stream; require exact output and input bounds."""
    if not src or len(src) & 3:
        raise ValueError("P2 compressed interval must contain whole LE32 words")
    bits = P2BitReader(src)
    width = 9
    next_code = 0x103
    dictionary: dict[int, bytes] = {}
    previous: Optional[bytes] = None
    output = bytearray()
    saw_end = False
    for _ in range(10000):
        code = bits.read(width)
        if code == 0x100:
            saw_end = True
            break
        if code == 0x101:
            width += 1
            if width > 12:
                raise ValueError("P2 code width exceeds 12 bits")
            continue
        if code == 0x102:
            dictionary.clear()
            next_code = 0x103
            width = 9
            previous = None
            continue
        if code < 0x100:
            phrase = bytes((code,))
        elif code in dictionary:
            phrase = dictionary[code]
        elif code == next_code and previous is not None:
            phrase = previous + previous[:1]
        else:
            raise ValueError(f"invalid P2 code {code:#x} (next={next_code:#x}, width={width})")
        output.extend(phrase)
        if len(output) > expected_size:
            raise ValueError(f"P2 tile expands beyond {expected_size:#x} bytes")
        if previous is not None and next_code < 0x1000:
            dictionary[next_code] = previous + phrase[:1]
            next_code += 1
        previous = phrase
    if not saw_end:
        raise ValueError("P2 stream has no end-of-stream code")
    if len(output) != expected_size:
        raise ValueError(f"P2 stream expands to {len(output)} bytes, expected {expected_size}")
    if bits.pos != len(src) or not bits.padding_is_zero():
        raise ValueError(f"P2 stream did not consume its complete aligned interval ({bits.pos}/{len(src)} bytes)")
    return bytes(output)


class P2BitWriter:
    def __init__(self):
        self.bits: list[int] = []

    def write(self, code: int, width: int) -> None:
        for shift in range(width - 1, -1, -1):
            self.bits.append((code >> shift) & 1)

    def finish(self) -> bytes:
        self.bits.extend([0] * ((-len(self.bits)) % 32))
        out = bytearray()
        for start in range(0, len(self.bits), 32):
            word = 0
            for i, bit in enumerate(self.bits[start:start + 32]):
                if bit:
                    word |= 1 << (31 - i)
            out.extend(word.to_bytes(4, "little"))
        return bytes(out)


def encode_p2_lzw(data: bytes) -> bytes:
    """Encode a P2 tile. Output is aligned to LE32 words and self-decoded."""
    if not data:
        raise ValueError("cannot encode an empty P2 tile")
    codes: list[tuple[int, int]] = []
    width = 9
    next_code = 0x103
    dictionary = {bytes((i,)): i for i in range(256)}
    phrase = bytes((data[0],))
    for value in data[1:]:
        one = bytes((value,))
        combined = phrase + one
        if combined in dictionary:
            phrase = combined
            continue
        codes.append((dictionary[phrase], width))
        if next_code < 0x1000:
            dictionary[combined] = next_code
            next_code += 1
            if next_code == (1 << width) and width < 12:
                codes.append((0x101, width))
                width += 1
            elif next_code >= 0x1000:
                codes.append((0x102, width))
                width = 9
                next_code = 0x103
                dictionary = {bytes((i,)): i for i in range(256)}
        phrase = one
    codes.append((dictionary[phrase], width))
    codes.append((0x100, width))
    writer = P2BitWriter()
    for code, code_width in codes:
        writer.write(code, code_width)
    encoded = writer.finish()
    if decode_p2_lzw(encoded, len(data)) != data:
        raise RuntimeError("P2 LZW encoder round-trip failed")
    return encoded


def parse_secondary_image_set(data: bytes, resource_id: int) -> dict[str, Any]:
    """Parse one outer-decoded 176–214 P0/P1/P2 graphics resource."""
    if not 176 <= resource_id <= 214:
        raise ValueError(f"ID{resource_id:03d} is not in the graphics/image-set family")
    if len(data) < 12 or len(data) & 3:
        raise ValueError(f"ID{resource_id:03d}: decoded image-set size/header is invalid")
    image_start_words, image_len_words, aux_start_words, aux_len_words, total_words, reserved = struct.unpack_from("<6H", data, 0)
    if total_words * 4 != len(data):
        raise ValueError(f"ID{resource_id:03d}: total word count {total_words:#x} != file size {len(data):#x}")
    image_start = image_start_words * 4
    image_size = image_len_words * 4
    aux_start = aux_start_words * 4
    aux_size = aux_len_words * 4
    if image_start < 12 or image_start + image_size > aux_start or aux_start + aux_size != len(data):
        raise ValueError(f"ID{resource_id:03d}: image/auxiliary section bounds are invalid")
    if image_size != 0x1220:
        raise ValueError(f"ID{resource_id:03d}: root image section size {image_size:#x}, expected 0x1220")
    if aux_size < 6:
        raise ValueError(f"ID{resource_id:03d}: auxiliary header is truncated")
    p0_rel, p1_rel, p2_rel = struct.unpack_from("<3H", data, aux_start)
    if not (6 <= p0_rel < p1_rel < p2_rel < aux_size):
        raise ValueError(f"ID{resource_id:03d}: P0/P1/P2 relative roots are invalid")
    p0 = aux_start + p0_rel
    p1 = aux_start + p1_rel
    p2 = aux_start + p2_rel

    # P0: four subregions of counted three-byte records.
    if p0 + 8 > p1:
        raise ValueError(f"ID{resource_id:03d}: P0 header is truncated")
    p0_offsets = list(struct.unpack_from("<4H", data, p0))
    if p0_offsets[0] != 8 or p0_offsets != sorted(p0_offsets) or p0_offsets[-1] >= p1 - p0:
        raise ValueError(f"ID{resource_id:03d}: P0 subregion offsets are invalid")
    p0_records: list[dict[str, int]] = []
    p0_subregions: list[dict[str, int]] = []
    p0_end_offsets = p0_offsets[1:] + [p1 - p0]
    for subregion_index, (relative, next_relative) in enumerate(zip(p0_offsets, p0_end_offsets)):
        pos = p0 + relative
        if pos >= p0 + next_relative:
            raise ValueError(f"ID{resource_id:03d}: P0 subregion {subregion_index} is empty/truncated")
        count = data[pos]
        records_start = pos + 1
        records_end = records_start + count * 3
        region_end = p0 + next_relative
        if records_end > region_end:
            raise ValueError(f"ID{resource_id:03d}: P0 subregion {subregion_index} record count overflows")
        padding = data[records_end:region_end]
        if any(padding):
            raise ValueError(f"ID{resource_id:03d}: P0 subregion {subregion_index} has nonzero trailing padding")
        p0_subregions.append({"index": subregion_index, "offset": relative, "record_count": count, "padding_size": len(padding)})
        for i in range(count):
            group, packed_hold, xor_modifier = data[records_start + i * 3:records_start + i * 3 + 3]
            p0_records.append({"subregion": subregion_index, "index": i, "p1_group": group, "packed_hold": packed_hold, "helper_pass_count": packed_hold >> 1, "xor_modifier": xor_modifier})

    # P1: table of (halfword offset, tuple count) descriptors.
    if p1 + 2 > p2:
        raise ValueError(f"ID{resource_id:03d}: P1 directory is truncated")
    directory_halfwords = struct.unpack_from("<H", data, p1)[0]
    if directory_halfwords & 1:
        raise ValueError(f"ID{resource_id:03d}: P1 directory halfword span is not even")
    p1_group_count = directory_halfwords // 2
    directory_bytes = p1_group_count * 4
    if p1 + directory_bytes > p2:
        raise ValueError(f"ID{resource_id:03d}: P1 descriptors extend beyond P2")
    p1_groups: list[dict[str, Any]] = []
    raw_tuples: list[dict[str, int]] = []
    last_offset = -1
    p2_reference_counts = [0] * 28
    expanded_tuple_count = 0
    expanded_p2_reference_count = 0
    for group_index in range(p1_group_count):
        tuple_offset_halfwords, tuple_count = struct.unpack_from("<HH", data, p1 + group_index * 4)
        if tuple_offset_halfwords < directory_halfwords or tuple_offset_halfwords < last_offset:
            raise ValueError(f"ID{resource_id:03d}: P1 group {group_index} has invalid tuple offset")
        last_offset = tuple_offset_halfwords
        tuple_pos = p1 + tuple_offset_halfwords * 2
        tuple_end = tuple_pos + tuple_count * 4
        if tuple_end > p2:
            raise ValueError(f"ID{resource_id:03d}: P1 group {group_index} tuples overlap P2")
        group_tuples = []
        for tuple_index in range(tuple_count):
            x_raw, y_raw, flags, selector = data[tuple_pos + tuple_index * 4:tuple_pos + tuple_index * 4 + 4]
            x_offset = x_raw - 256 if x_raw >= 128 else x_raw
            y_offset = y_raw - 256 if y_raw >= 128 else y_raw
            record = {"resource_id": resource_id, "p1_group": group_index, "tuple_index": tuple_index, "x_offset": x_offset, "y_offset": y_offset, "flags": flags, "image_selector": selector}
            group_tuples.append(record)
            raw_tuples.append(record)
            if selector >= 16:
                p2_index = selector - 16
                if not 0 <= p2_index < 28:
                    raise ValueError(f"ID{resource_id:03d}: tuple selects invalid P2 index {p2_index}")
                p2_reference_counts[p2_index] += 1
        p1_groups.append({"group_index": group_index, "tuple_offset_halfwords": tuple_offset_halfwords, "tuple_count": tuple_count, "tuples": group_tuples})
    group_lookup = {g["group_index"]: g for g in p1_groups}
    for record in p0_records:
        if record["p1_group"] not in group_lookup:
            raise ValueError(f"ID{resource_id:03d}: P0 references absent P1 group {record['p1_group']}")
        group = group_lookup[record["p1_group"]]
        expanded_tuple_count += group["tuple_count"]
        expanded_p2_reference_count += sum(1 for t in group["tuples"] if t["image_selector"] >= 16)

    # P2: 28 streams addressed by 29 relative offsets.
    if p2 + 0x3C > aux_start + aux_size:
        raise ValueError(f"ID{resource_id:03d}: P2 directory is truncated")
    p2_offsets = list(struct.unpack_from("<29H", data, p2))
    if p2_offsets[0] != 0x3C or p2_offsets != sorted(p2_offsets) or p2_offsets[-1] != aux_size - p2_rel:
        raise ValueError(f"ID{resource_id:03d}: P2 offset directory is invalid")
    p2_tiles: list[dict[str, Any]] = []
    for index in range(28):
        start = p2 + p2_offsets[index]
        end = p2 + p2_offsets[index + 1]
        if end <= start or end > len(data):
            raise ValueError(f"ID{resource_id:03d}: P2 tile {index} interval is invalid")
        compressed = data[start:end]
        decoded = decode_p2_lzw(compressed, 0x120)
        p2_tiles.append({
            "graphic_id": f"ID{resource_id:03d}_P2_{index:02d}",
            "resource_id": resource_id,
            "index": index,
            "graphic_type": "p2_tile",
            "resource_sha256": sha256(data),
            "resource_size": len(data),
            "resource_offset": start,
            "compressed_size": len(compressed),
            "decoded_size": len(decoded),
            "decoded_sha256": sha256(decoded),
            "codec": "P2-LZW-like",
            "pixel_format": "PS1 4bpp indexed; 24x24 inferred from 0x120 decoded bytes and shared P1 selector pool",
            "bpp": 4, "pixel_width": 24, "height": 24,
            "vram_words_w": 6, "vram_h": 24,
            "clut_id": f"ID{resource_id:03d}_ROOT_CLUT",
            "format_confidence": "structural inference; TPAGE sampling not yet independently proven",
            "p1_reference_count": p2_reference_counts[index],
            "decoded_data": decoded,
            "folder": f"ID{resource_id:03d}_P2_{index:02d}",
        })

    ordinal = resource_id - 176
    clut_data_offset = image_start
    clut_data = data[clut_data_offset:clut_data_offset + 0x20]
    root_clut = {
        "graphic_id": f"ID{resource_id:03d}_ROOT_CLUT",
        "resource_id": resource_id,
        "graphic_type": "root_clut",
        "resource_sha256": sha256(data),
        "resource_size": len(data),
        "resource_offset": clut_data_offset,
        "data_size": 0x20,
        "data_sha256": sha256(clut_data),
        "codec": "raw",
        "pixel_format": "PS1 16-entry 4bpp CLUT",
        "bpp": 4,
        "palette_entries": 16,
        "vram_x": 0x2C0 + 16 * (ordinal % 12),
        "vram_y": 0xF0 + ordinal // 12,
        "folder": f"ID{resource_id:03d}_ROOT_CLUT",
        "data": clut_data,
    }
    root_tiles: list[dict[str, Any]] = []
    root_tiles_base = image_start + 0x20
    for index in range(16):
        offset = root_tiles_base + index * 0x120
        tile_data = data[offset:offset + 0x120]
        if len(tile_data) != 0x120:
            raise ValueError(f"ID{resource_id:03d}: root tile {index} is truncated")
        root_tiles.append({
            "graphic_id": f"ID{resource_id:03d}_ROOT_{index:02d}",
            "resource_id": resource_id,
            "index": index,
            "graphic_type": "root_tile",
            "resource_sha256": sha256(data),
            "resource_size": len(data),
            "resource_offset": offset,
            "data_size": len(tile_data),
            "data_sha256": sha256(tile_data),
            "codec": "raw",
            "pixel_format": "PS1 4bpp indexed; root TPAGE TPF=0 confirmed",
            "bpp": 4,
            "pixel_width": 24,
            "height": 24,
            "vram_words_w": 6,
            "vram_h": 24,
            "clut_id": root_clut["graphic_id"],
            "folder": f"ID{resource_id:03d}_ROOT_{index:02d}",
            "data": tile_data,
        })

    graphics = [root_clut] + root_tiles + p2_tiles
    return {
        "resource_id": resource_id,
        "resource_sha256": sha256(data),
        "resource_size": len(data),
        "image_start_offset": image_start,
        "image_section_size": image_size,
        "aux_start_offset": aux_start,
        "aux_section_size": aux_size,
        "p0_offset": p0,
        "p1_offset": p1,
        "p2_offset": p2,
        "p0_record_count": len(p0_records),
        "p0_subregions": p0_subregions,
        "p1_group_count": p1_group_count,
        "p1_tuple_count": len(raw_tuples),
        "expanded_tuple_count": expanded_tuple_count,
        "expanded_p2_reference_count": expanded_p2_reference_count,
        "p2_directory_offsets": p2_offsets,
        "p2_tile_count": len(p2_tiles),
        "p2_referenced_index_count": sum(1 for n in p2_reference_counts if n),
        "p2_unreferenced_indices": [i for i,n in enumerate(p2_reference_counts) if n == 0],
        "root_clut": {k: v for k,v in root_clut.items() if k != "data"},
        "root_tiles": [{k:v for k,v in t.items() if k != "data"} for t in root_tiles],
        "p2_tiles": [{k:v for k,v in t.items() if k != "decoded_data"} for t in p2_tiles],
        "graphics": graphics,
        "p0_records": p0_records,
        "p1_groups": p1_groups,
        "p2_tiles_internal": p2_tiles,
    }


def root_tile_indices(raw: bytes) -> bytes:
    if len(raw) != 0x120:
        raise ValueError("root 4bpp tile must be exactly 288 bytes")
    result = bytearray()
    for value in raw:
        result.append(value & 0x0F)
        result.append((value >> 4) & 0x0F)
    return bytes(result)


def rebuild_p2_resource(data: bytes, parsed: dict[str, Any], replacements: dict[int, bytes]) -> bytes:
    """Replace decoded P2 tiles, re-encode streams and rebuild P2 offsets/word sizes."""
    if not replacements:
        return data
    p2 = int(parsed["p2_offset"])
    original_offsets = parsed["p2_directory_offsets"]
    streams: list[bytes] = []
    for index in range(28):
        if index in replacements:
            tile = replacements[index]
            if len(tile) != 0x120:
                raise ValueError(f"P2 tile {index} must be exactly 288 bytes")
            streams.append(encode_p2_lzw(tile))
        else:
            start = p2 + original_offsets[index]
            end = p2 + original_offsets[index + 1]
            streams.append(data[start:end])
    cursor = 0x3C
    offsets = [cursor]
    for stream in streams:
        cursor += len(stream)
        if cursor > 0xFFFF:
            raise ValueError("rebuilt P2 directory exceeds 16-bit relative offset range")
        offsets.append(cursor)
    p2_directory = struct.pack("<29H", *offsets)
    # The 29 halfwords occupy 0x3A bytes; the original P2 payload begins at
    # relative offset 0x3C, so preserve the two-byte zero pad before streams.
    new_bytes = p2_directory + b"\x00\x00" + b"".join(streams)
    result = bytearray(data[:p2] + new_bytes)
    aux_start = struct.unpack_from("<H", result, 4)[0] * 4
    new_aux_size = len(result) - aux_start
    if len(result) & 3 or new_aux_size & 3:
        raise RuntimeError("P2 rebuild must preserve word-aligned resource and auxiliary sizes")
    if new_aux_size // 4 > 0xFFFF or len(result) // 4 > 0xFFFF:
        raise ValueError("P2 rebuild exceeds 16-bit root header size limits")
    struct.pack_into("<H", result, 6, new_aux_size // 4)
    struct.pack_into("<H", result, 8, len(result) // 4)
    # Validate that the rebuilt resource reparses and all 28 blocks still decode.
    checked = parse_secondary_image_set(bytes(result), int(parsed["resource_id"]))
    if checked["p2_directory_offsets"] != offsets:
        raise RuntimeError("rebuilt P2 offsets did not survive parser validation")
    return bytes(result)

def resource_family(rid: int, entry: dict[str, Any], tims: list[dict[str, Any]]) -> tuple[str, str, str]:
    if rid in (1, 2, 3):
        return "code/data overlay", "Confirmed resource family", "Executable overlay or runtime data; detailed substructure is documented elsewhere."
    if rid == 4:
        return "XA extent/index metadata", "Confirmed resource family", "CD-XA extent index and stream setup metadata."
    if rid == 5:
        return "SCSFONT font bank", "Confirmed resource family", "Font lookup and glyph records."
    if rid == 6:
        return "W_FONT font bank", "Confirmed resource family", "Second font lookup and glyph bank."
    if rid == 7:
        return "battle text/UI TIM atlas", "Confirmed TIM; runtime 4bpp", "The TIM header flags are 0x09 (8bpp), but the battle renderer 0x80081060 samples the VRAM page as 4bpp. Its 64-word row is therefore 256 pixels wide; raw TIM bytes and header flags are unchanged."
    if rid == 8:
        return "startup TIM graphics", "Confirmed TIM", "Standard 4bpp TIM at offset zero; loaded during startup."
    if rid in (9, 10):
        return "startup graphics descriptors/data", "Loader-confirmed graphics; custom format open", "Passed to the startup image loader; not standard TIM by signature scan."
    if rid in (11, 12, 13, 14):
        return "VAB sound-bank header/body", "Confirmed audio resource family", "SSE/DSE sound-bank header/body inputs; not image data."
    if rid == 16:
        return "stage TIM + map grid", "Confirmed TIM + map", "TIM at +0x18 followed by a 20x14 grid and 280 ten-byte cell records."
    if 0xB0 <= rid <= 0xD6:
        return "P0/P1/P2 graphics image-set", "Confirmed LZSS + custom P2 LZW-like", "39 resources parsed: per-resource 4bpp CLUT/root tiles, P0/P1 geometry and 28 P2 6x24 blocks; P2 colour depth remains Open."
    if 265 <= rid <= 355 and rid % 2 == 1:
        return "TIM image/texture family", "Confirmed TIM", "Indexed TIM asset at offset zero; runtime role/texture-set mapping open."
    if 420 <= rid <= 421:
        return "alternate VAB sound-bank header/body", "Confirmed audio resource family", "Dynamic DSE VAB header/body pair."
    if 422 <= rid <= 474 and rid % 2 == 0:
        return "compressed pQES/pBAV sequence container", "Confirmed LZSS + pQES/pBAV", "Even-ID sequence container; paired odd-ID body relationship is documented."
    if 423 <= rid <= 475 and rid % 2 == 1:
        return "VAB/SEQ companion body", "Confirmed audio payload family", "PS1 SPU ADPCM-sized body payload; detailed voice/sequence mapping open."
    if rid in (476, 477):
        return "compressed event/state resource", "Confirmed LZSS family", "Fixed compressed state/event resources."
    if rid == 478:
        return "small indexed TIM texture", "Confirmed TIM", "Small 4bpp TIM image at offset zero."
    if rid in EXPECTED_INNER_LZSS_IDS:
        if tims:
            return "nested-LZSS script/resource with embedded TIM", "Confirmed inner LZSS + TIM", "Dynamic-header LZSS resource containing one or more embedded TIM images."
        return "nested-LZSS script/resource", "Confirmed inner LZSS", "Dynamic-header LZSS resource; non-TIM segments need format-specific parsing."
    if tims:
        return "TIM texture/resource", "Confirmed TIM", "Contains a structurally validated embedded TIM."
    if entry.get("codec") == "lzss":
        return "compressed resource; content parser open", "Confirmed LZSS; content open", "Compressed payload decoded, but its internal structure is not classified."
    return "unclassified resource", "Open", "No supported content/codec classification yet; do not assume globally uncompressed."


def ps1_color(word: int) -> tuple[int, int, int, int]:
    """Convert a PS1 BGR555/STP word to an editable PNG RGBA pixel.

    PS1 bit 15 is STP (semi-transparency enable), not a 50% alpha value.
    Actual blending is selected by the GPU draw mode and the destination pixel,
    so it cannot be represented as a fixed PNG opacity. Only 0000h is
    transparent; every other RGB555/STP word is shown opaque in the preview.
    """
    if word == 0:
        return 0, 0, 0, 0
    r = (word & 0x1F) * 255 // 31
    g = ((word >> 5) & 0x1F) * 255 // 31
    b = ((word >> 10) & 0x1F) * 255 // 31
    return r, g, b, 255


def render_tim_preview(data: bytes, tim: dict[str, Any], out_path: Path) -> None:
    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("Pillow is required to export PNG previews; raw TIM blocks remain available without it") from exc
    im = tim["image"]
    width = int(tim.get("view_pixel_width", tim["pixel_width"]))
    height = int(tim.get("view_height", tim["height"]))
    mode = int(tim.get("view_mode", tim["mode"]))
    raw = data[im["data_offset"]:im["data_offset"] + im["data_size"]]
    if mode in (0, 1):
        pixels = []
        row_bytes = im["w_words"] * 2
        if mode == 0:
            for y in range(height):
                row = raw[y * row_bytes:(y + 1) * row_bytes]
                for value in row:
                    pixels.append(value & 0x0F)
                    pixels.append((value >> 4) & 0x0F)
        else:
            pixels = list(raw)
        if tim["clut"]:
            clut = tim["clut"]
            clut_raw = data[clut["data_offset"]:clut["data_offset"] + clut["data_size"]]
            palette_limit = 16 if mode == 0 else 256
            palette_count = min(palette_limit, len(clut_raw) // 2)
            if palette_count <= 0:
                raise ValueError(f"TIM at {tim['offset']:#x}: CLUT has no color entries")
            palette = [ps1_color(struct.unpack_from("<H", clut_raw, i * 2)[0]) for i in range(palette_count)]
            rgba = Image.new("RGBA", (width, height))
            # Some TIM CLUT rectangles intentionally contain fewer than 16/256
            # entries; preserve their exact CLUT bytes and mark out-of-range
            # preview indices magenta rather than inventing palette colours.
            rgba.putdata([palette[v] if v < len(palette) else (255, 0, 255, 255) for v in pixels[:width * height]])
            rgba.save(out_path)
        return
    if mode == 2:
        rgba = []
        for y in range(height):
            row = raw[y * width * 2:(y + 1) * width * 2]
            for x in range(width):
                rgba.append(ps1_color(struct.unpack_from("<H", row, x * 2)[0]))
        image = Image.new("RGBA", (width, height))
        image.putdata(rgba)
        image.save(out_path)
        return
    if mode == 3:
        rgba = []
        row_bytes = im["w_words"] * 2
        for y in range(height):
            row = raw[y * row_bytes:(y + 1) * row_bytes]
            for x in range(width):
                base = x * 3
                rgba.append((row[base], row[base + 1], row[base + 2], 255))
        image = Image.new("RGBA", (width, height))
        image.putdata(rgba)
        image.save(out_path)


def apply_tim_runtime_view(rid: int, tim: dict[str, Any]) -> dict[str, Any]:
    """Keep original TIM header intact and infer the game pixel view separately.

    An 8bpp header with a CLUT row narrower than 256 words cannot hold a
    contiguous 256-entry palette; widths divisible by 16 describe 4bpp banks.
    """
    result = dict(tim)
    clut = tim.get("clut")
    result.update({
        "view_mode": tim["mode"], "view_bpp": tim["bpp"],
        "view_pixel_width": tim["pixel_width"], "view_height": tim["height"],
        "view_interpretation": "TIM header mode",
        "view_note": "Runtime view follows the TIM header; no contradictory CLUT geometry was found.",
        "view_evidence": None, "view_palette_banks_per_row": None,
    })
    override = TIM_RUNTIME_VIEW_OVERRIDES.get((rid, tim["offset"]))
    if override:
        result.update(override)
        result["view_pixel_width"] = tim["image"]["w_words"] * (4 if result["view_mode"] == 0 else 2)
        result["view_height"] = tim["image"]["height"]
        result["view_palette_banks_per_row"] = (clut["w_words"] // 16) if clut and result["view_mode"] == 0 else None
    elif tim["mode"] == 1 and clut:
        clut_words = int(clut["w_words"])
        if 16 <= clut_words < 256 and clut_words % 16 == 0:
            banks = clut_words // 16
            result.update({
                "view_mode": 0, "view_bpp": 4,
                "view_pixel_width": tim["image"]["w_words"] * 4,
                "view_height": tim["image"]["height"],
                "view_interpretation": "4bpp runtime view inferred from CLUT geometry",
                "view_note": f"TIM header mode=8bpp retained; CLUT width is {clut_words} VRAM words ({banks} banks of 16 colours), narrower than the 256-word CLUT row required for one 8bpp palette. Runtime 4bpp view is used; source flags and all raw TIM blocks remain unchanged.",
                "view_evidence": {"rule": "8bpp header + CLUT width 16..255 words divisible by 16 => 4bpp runtime view", "clut_width_words": clut_words, "palette_banks_per_row": banks, "source": "TIM CLUT block geometry", "confidence": "structural"},
                "view_palette_banks_per_row": banks,
            })
    return result


def tim_records_for_resource(rid: int, data: bytes, entry: dict[str, Any]) -> list[dict[str, Any]]:
    records = []
    for index, raw_tim in enumerate(find_tims(data)):
        tim = apply_tim_runtime_view(rid, raw_tim)
        folder = f"ID{rid:03d}_OFF{tim['offset']:08X}"
        record = {
            "texture_id": f"ID{rid:03d}_OFF{tim['offset']:08X}",
            "resource_id": rid,
            "resource_file": entry["file"],
            "resource_sha256": sha256(data),
            "resource_size": len(data),
            "folder": folder,
            "image_header_offset": tim["image"]["header_offset"],
            "image_data_offset": tim["image"]["data_offset"],
            "image_data_size": tim["image"]["data_size"],
            "image_vram_x": tim["image"]["x"],
            "image_vram_y": tim["image"]["y"],
            "image_vram_w_words": tim["image"]["w_words"],
            "clut_header_offset": tim["clut"]["header_offset"] if tim["clut"] else None,
            "clut_data_offset": tim["clut"]["data_offset"] if tim["clut"] else None,
            "clut_data_size": tim["clut"]["data_size"] if tim["clut"] else None,
            "clut_vram_x": tim["clut"]["x"] if tim["clut"] else None,
            "clut_vram_y": tim["clut"]["y"] if tim["clut"] else None,
            **tim,
        }
        records.append(record)
    return records


def catalog_tims_for_resource(
    rid: int, data: bytes, entry: dict[str, Any]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Separate standard TIMs from signature-only hits in custom startup resources."""
    candidates = tim_records_for_resource(rid, data, entry)
    if rid in NON_STANDARD_TIM_SIGNATURE_IDS:
        return [], candidates
    return candidates, []


def build_catalog(workdir: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    manifest = json.loads((workdir / "manifest.json").read_text(encoding="utf-8"))
    if len(manifest.get("entries", [])) != 702:
        raise ValueError("catalog source does not contain the expected 702 EPICA resources")
    textures: list[dict[str, Any]] = []
    resources: list[dict[str, Any]] = []
    excluded_tim_candidates: list[dict[str, Any]] = []
    image_sets: list[dict[str, Any]] = []
    graphics: list[dict[str, Any]] = []
    inner_ids = set()
    outer_ids = set()
    p0_total = p1_group_total = p1_tuple_total = expanded_tuple_total = expanded_p2_total = 0
    all_p2_used: set[int] = set()
    for entry in manifest["entries"]:
        rid = int(entry["id"])
        data = (workdir / entry["file"]).read_bytes()
        if entry.get("inner_lzss", {}).get("format") == FORMAT_NAME:
            inner_ids.add(rid)
        elif entry.get("codec") == "lzss":
            outer_ids.add(rid)
        tims, excluded = catalog_tims_for_resource(rid, data, entry)
        textures.extend(tims)
        for candidate in excluded:
            excluded_tim_candidates.append({
                "resource_id": rid,
                "offset": candidate["offset"],
                "bpp": candidate["bpp"],
                "pixel_width": candidate["pixel_width"],
                "height": candidate["height"],
                "flags": candidate["flags"],
                "reason": "custom startup graphics; not standard TIM",
            })
        image_set = None
        if 176 <= rid <= 214:
            image_set = parse_secondary_image_set(data, rid)
            image_sets.append({k: v for k, v in image_set.items() if k not in ("graphics", "p2_tiles_internal")})
            graphics.extend({k: v for k, v in g.items() if k not in ("data", "decoded_data")} for g in image_set["graphics"])
            p0_total += image_set["p0_record_count"]
            p1_group_total += image_set["p1_group_count"]
            p1_tuple_total += image_set["p1_tuple_count"]
            expanded_tuple_total += image_set["expanded_tuple_count"]
            expanded_p2_total += image_set["expanded_p2_reference_count"]
            all_p2_used.update(i for i, count in enumerate([sum(1 for g in image_set["p1_groups"] for t in g["tuples"] if t["image_selector"] == 16 + j) for j in range(28)]) if count)
        family, status, note = resource_family(rid, entry, tims)
        resources.append({
            "resource_id": rid,
            "archive_offset": entry.get("offset"),
            "stored_size": entry.get("stored_size"),
            "decoded_size": len(data),
            "decoded_sha256": sha256(data),
            "codec": entry.get("codec"),
            "decode_mode": entry.get("decode_mode"),
            "outer_lzss": rid in outer_ids,
            "inner_lzss": rid in inner_ids,
            "content_family": family,
            "classification": status,
            "tim_count": len(tims),
            "tim_signature_candidate_count": len(tims) + len(excluded),
            "excluded_nonstandard_tim_candidate_count": len(excluded),
            "tim_offsets": ";".join(f"0x{t['offset']:X}" for t in tims),
            "tim_formats": ";".join(f"{t['bpp']}bpp" for t in tims),
            "tim_dimensions": ";".join(f"{t['pixel_width']}x{t['height']}" for t in tims),
            "tim_view_formats": ";".join(f"{t.get('view_bpp', t['bpp'])}bpp" for t in tims),
            "tim_view_dimensions": ";".join(f"{t.get('view_pixel_width', t['pixel_width'])}x{t.get('view_height', t['height'])}" for t in tims),
            "root_clut_count": 1 if image_set else 0,
            "root_tile_count": len(image_set["root_tiles"]) if image_set else 0,
            "p2_tile_count": len(image_set["p2_tiles"]) if image_set else 0,
            "p2_expanded_reference_count": image_set["expanded_p2_reference_count"] if image_set else 0,
            "note": note,
        })
    if len(resources) != 702:
        raise RuntimeError(f"expected 702 resource rows, got {len(resources)}")
    if len(textures) != EXPECTED_TIM_COUNT:
        raise RuntimeError(f"expected {EXPECTED_TIM_COUNT} TIM images, found {len(textures)}")
    if len(inner_ids) != 192:
        raise RuntimeError(f"expected 192 validated inner-LZSS resources, found {len(inner_ids)}")
    if len(outer_ids) != EXPECTED_OUTER_LZSS_COUNT:
        raise RuntimeError(
            f"expected {EXPECTED_OUTER_LZSS_COUNT} outer-LZSS resources, found {len(outer_ids)}"
        )
    if len(image_sets) != 39 or len(graphics) != 1755:
        raise RuntimeError(f"expected 39 image sets / 1,755 graphics records, found {len(image_sets)} / {len(graphics)}")
    if (p0_total, p1_group_total, p1_tuple_total, expanded_tuple_total, expanded_p2_total) != (1084, 709, 2934, 4510, 1318):
        raise RuntimeError("P0/P1/P2 aggregate structure counts differ from the verified corpus")
    catalog = {
        "format": "EPICA resource, TIM and custom graphics catalog",
        "catalog_version": 2,
        "source_file": manifest.get("source_file"),
        "source_sha256": manifest["source_sha256"],
        "source_size": manifest["source_size"],
        "resource_count": len(resources),
        "outer_lzss_count": len(outer_ids),
        "inner_lzss_count": len(inner_ids),
        "resource_ids_with_lzss": len(outer_ids | inner_ids),
        "unclassified_count": sum(1 for r in resources if r["classification"] == "Open"),
        "resource_ids_without_proven_lzss": 702 - len(outer_ids | inner_ids),
        "tim_count": len(textures),
        "tim_bpp_counts": dict(Counter(str(t["bpp"]) for t in textures)),
        "tim_view_bpp_counts": dict(Counter(str(t.get("view_bpp", t["bpp"])) for t in textures)),
        "excluded_nonstandard_tim_candidates": excluded_tim_candidates,
        "image_set_count": len(image_sets),
        "root_clut_count": sum(1 for g in graphics if g["graphic_type"] == "root_clut"),
        "root_tile_count": sum(1 for g in graphics if g["graphic_type"] == "root_tile"),
        "p2_tile_count": sum(1 for g in graphics if g["graphic_type"] == "p2_tile"),
        "graphics_record_count": len(graphics),
        "p0_record_count": p0_total,
        "p1_group_count": p1_group_total,
        "p1_tuple_count": p1_tuple_total,
        "p0_expanded_tuple_count": expanded_tuple_total,
        "p2_expanded_reference_count": expanded_p2_total,
        "p2_referenced_index_union": sorted(all_p2_used),
        "resources": resources,
        "textures": textures,
        "image_sets": image_sets,
        "graphics": graphics,
    }
    return catalog, resources

def write_catalog(catalog: dict[str, Any], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "resource_catalog.json").write_text(json.dumps({k: v for k, v in catalog.items() if k not in ("textures", "image_sets", "graphics")}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / "texture_catalog.json").write_text(json.dumps({k: v for k, v in catalog.items() if k not in ("resources", "image_sets", "graphics")}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / "image_set_catalog.json").write_text(json.dumps({k: v for k, v in catalog.items() if k not in ("resources", "textures", "graphics")}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / "graphics_catalog.json").write_text(json.dumps({k: v for k, v in catalog.items() if k not in ("resources", "textures", "image_sets")}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    resource_fields = [
        "resource_id", "archive_offset", "stored_size", "decoded_size", "decoded_sha256",
        "codec", "decode_mode", "outer_lzss", "inner_lzss", "content_family",
        "classification", "tim_count", "tim_offsets", "tim_formats", "tim_dimensions",
        "tim_view_formats", "tim_view_dimensions",
        "root_clut_count", "root_tile_count", "p2_tile_count", "p2_expanded_reference_count", "note",
    ]
    with (out_dir / "resource_catalog.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=resource_fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(catalog["resources"])
    texture_fields = [
        "texture_id", "resource_id", "resource_file", "resource_sha256", "resource_size",
        "folder", "offset", "flags", "mode", "bpp", "has_clut", "pixel_width", "height",
        "image_header_offset", "image_data_offset", "image_data_size", "image_vram_x", "image_vram_y", "image_vram_w_words",
        "clut_header_offset", "clut_data_offset", "clut_data_size", "clut_vram_x", "clut_vram_y",
        "end_offset", "row_bytes", "view_mode", "view_bpp", "view_pixel_width", "view_height",
        "view_interpretation", "view_note", "view_palette_banks_per_row",
    ]
    with (out_dir / "texture_catalog.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=texture_fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(catalog["textures"])
    image_set_fields = [
        "resource_id", "resource_sha256", "resource_size", "image_start_offset", "image_section_size",
        "aux_start_offset", "aux_section_size", "p0_offset", "p1_offset", "p2_offset",
        "p0_record_count", "p1_group_count", "p1_tuple_count", "expanded_tuple_count",
        "expanded_p2_reference_count", "p2_tile_count", "p2_referenced_index_count", "p2_unreferenced_indices",
        "p2_directory_offsets",
    ]
    image_set_rows = []
    for row in catalog["image_sets"]:
        out = {k: row.get(k) for k in image_set_fields}
        out["p2_unreferenced_indices"] = ";".join(map(str, row.get("p2_unreferenced_indices", [])))
        out["p2_directory_offsets"] = ";".join(map(str, row.get("p2_directory_offsets", [])))
        image_set_rows.append(out)
    with (out_dir / "image_set_catalog.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=image_set_fields)
        writer.writeheader()
        writer.writerows(image_set_rows)
    graphics_fields = [
        "graphic_id", "resource_id", "index", "graphic_type", "resource_sha256", "resource_size",
        "resource_offset", "data_size", "data_sha256", "compressed_size", "decoded_size",
        "codec", "pixel_format", "bpp", "pixel_width", "height", "vram_words_w", "vram_h",
        "palette_entries", "vram_x", "vram_y", "clut_id", "format_confidence", "p1_reference_count", "decoded_sha256", "folder",
    ]
    with (out_dir / "graphics_catalog.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=graphics_fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(catalog["graphics"])
    geometry_fields = [
        "resource_id", "record_type", "subregion", "record_index", "p1_group", "packed_hold",
        "helper_pass_count", "xor_modifier", "group_index", "tuple_index", "tuple_offset_halfwords",
        "x_offset", "y_offset", "flags", "image_selector", "root_tile_index", "p2_index",
    ]
    geometry_rows = []
    p1_group_rows = []
    for image_set in catalog["image_sets"]:
        rid = image_set["resource_id"]
        for record in image_set.get("p0_records", []):
            geometry_rows.append({
                "resource_id": rid, "record_type": "P0", "subregion": record["subregion"],
                "record_index": record["index"], "p1_group": record["p1_group"],
                "packed_hold": record["packed_hold"], "helper_pass_count": record["helper_pass_count"],
                "xor_modifier": record["xor_modifier"],
            })
        for group in image_set.get("p1_groups", []):
            p1_group_rows.append({
                "resource_id": rid, "group_index": group["group_index"],
                "tuple_offset_halfwords": group["tuple_offset_halfwords"], "tuple_count": group["tuple_count"],
            })
            for record in group.get("tuples", []):
                selector = record["image_selector"]
                geometry_rows.append({
                    "resource_id": rid, "record_type": "P1", "group_index": group["group_index"],
                    "tuple_index": record["tuple_index"], "tuple_offset_halfwords": group["tuple_offset_halfwords"],
                    "x_offset": record["x_offset"], "y_offset": record["y_offset"], "flags": record["flags"],
                    "image_selector": selector,
                    "root_tile_index": selector if selector < 16 else None,
                    "p2_index": selector - 16 if selector >= 16 else None,
                })
    with (out_dir / "geometry_catalog.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=geometry_fields)
        writer.writeheader()
        writer.writerows(geometry_rows)
    with (out_dir / "p1_group_catalog.csv").open("w", encoding="utf-8-sig", newline="") as f:
        fields = ["resource_id", "group_index", "tuple_offset_halfwords", "tuple_count"]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(p1_group_rows)


def render_root_tile_preview(raw: bytes, clut_raw: bytes, preview_path: Path) -> None:
    """Export a known-4bpp root tile using its own 16-entry resource CLUT."""
    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("Pillow is required for root-tile PNG export") from exc
    if len(raw) != 0x120 or len(clut_raw) != 0x20:
        raise ValueError("root tile/CLUT sizes must be 0x120/0x20 bytes")
    indices = root_tile_indices(raw)
    palette = [ps1_color(struct.unpack_from("<H", clut_raw, i * 2)[0]) for i in range(16)]
    preview = Image.new("RGBA", (24, 24))
    preview.putdata([palette[index] for index in indices])
    preview.save(preview_path)


def _load_graphics_catalog(workdir: Path, catalog_arg: Optional[str] = None) -> dict[str, Any]:
    catalog_path = Path(catalog_arg).resolve() if catalog_arg else workdir / "catalog" / "graphics_catalog.json"
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    if catalog.get("source_sha256") != EXPECTED_SOURCE_SHA256:
        raise ValueError("graphics catalog source hash is not the verified original EPICA")
    if catalog.get("graphics_record_count") != 1755 or len(catalog.get("graphics", [])) != 1755:
        raise ValueError("graphics catalog is incomplete; expected 1,755 records")
    return catalog


def cmd_graphics_export(args: argparse.Namespace) -> int:
    """Export 39 CLUTs, 624 known 4bpp root tiles and 1,092 raw P2 tiles."""
    workdir = Path(args.workdir).resolve()
    catalog = _load_graphics_catalog(workdir, args.catalog)
    outdir = Path(args.outdir).resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((workdir / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("source_sha256") != EXPECTED_SOURCE_SHA256:
        raise ValueError("workdir does not originate from the verified original EPICA")
    entries = {int(e["id"]): e for e in manifest["entries"]}
    parsed_by_resource: dict[int, dict[str, Any]] = {}
    clut_data_by_resource: dict[int, bytes] = {}
    for graphic in catalog["graphics"]:
        rid = int(graphic["resource_id"])
        entry = entries[rid]
        resource = (workdir / entry["file"]).read_bytes()
        if sha256(resource) != graphic["resource_sha256"]:
            raise ValueError(f"ID{rid:03d}: graphics catalog is stale; resource hash changed")
        if rid not in parsed_by_resource:
            parsed_by_resource[rid] = parse_secondary_image_set(resource, rid)
            clut = parsed_by_resource[rid]["root_clut"]
            cdata = resource[clut["resource_offset"]:clut["resource_offset"] + clut["data_size"]]
            clut_data_by_resource[rid] = cdata
        folder = outdir / graphic["folder"]
        folder.mkdir(parents=True, exist_ok=True)
        metadata = dict(graphic)
        metadata["edit_policy"] = "fixed decoded size; P2 compression and relative offsets are rebuilt by graphics-import"
        if graphic["graphic_type"] == "root_clut":
            raw = resource[graphic["resource_offset"]:graphic["resource_offset"] + graphic["data_size"]]
            if len(raw) != 0x20:
                raise ValueError(f"{graphic['graphic_id']}: root CLUT must be 32 bytes")
            metadata["data_sha256"] = sha256(raw)
            (folder / "clut_data.bin").write_bytes(raw)
        elif graphic["graphic_type"] == "root_tile":
            raw = resource[graphic["resource_offset"]:graphic["resource_offset"] + graphic["data_size"]]
            if len(raw) != 0x120:
                raise ValueError(f"{graphic['graphic_id']}: root tile must be 288 bytes")
            metadata["data_sha256"] = sha256(raw)
            (folder / "image_data.bin").write_bytes(raw)
            render_root_tile_preview(raw, clut_data_by_resource[rid], folder / "preview.png")
        elif graphic["graphic_type"] == "p2_tile":
            parsed = parsed_by_resource[rid]
            tile = parsed["p2_tiles_internal"][int(graphic["index"])]
            raw = tile["decoded_data"]
            if len(raw) != 0x120 or sha256(raw) != graphic["decoded_sha256"]:
                raise ValueError(f"{graphic['graphic_id']}: P2 decoded tile differs from catalog")
            metadata["decoded_data_sha256"] = sha256(raw)
            metadata["bpp"] = 4
            metadata["pixel_width"] = 24
            metadata["height"] = 24
            metadata["clut_id"] = f"ID{rid:03d}_ROOT_CLUT"
            metadata["format_confidence"] = "structural inference; TPAGE sampling not independently proven"
            metadata["pixel_format_note"] = ("4bpp indexed 24x24 view inferred: P2 expands to 0x120 bytes (6 VRAM words x 24 rows), and P2 selectors share the same 44-slot P1 tile pool as confirmed 24x24 4bpp root tiles; the image set supplies one 16-entry root CLUT. Original decoded bytes are preserved.")
            (folder / "decoded_data.bin").write_bytes(raw)
            render_root_tile_preview(raw, clut_data_by_resource[rid], folder / "preview.png")
        else:
            raise ValueError(f"{graphic['graphic_id']}: unsupported graphics record type {graphic['graphic_type']!r}")
        (folder / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Exported custom graphics: 39 CLUTs, 624 root 4bpp tiles, 1,092 decoded P2 tiles")
    print(f"Graphics directory: {outdir}")
    print("Edit preview.png only: TIM, root tiles and P2 tiles are quantized to their original CLUT; source indices are reconstructed from resource bytes in memory.")
    return 0


def cmd_graphics_import(args: argparse.Namespace) -> int:
    """Import fixed-size graphics and rebuild custom P2 compression/offsets."""
    workdir = Path(args.workdir).resolve()
    catalog = _load_graphics_catalog(workdir, args.catalog)
    graphics_dir = Path(args.graphics_dir).resolve()
    output = Path(args.output_workdir).resolve()
    if output.exists():
        raise FileExistsError(f"output workdir already exists: {output}")
    manifest_path = workdir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("source_sha256") != EXPECTED_SOURCE_SHA256:
        raise ValueError("workdir does not originate from the verified original EPICA")
    entries = {int(e["id"]): e for e in manifest["entries"]}
    buffers: dict[int, bytearray] = {}
    parsed_by_resource: dict[int, dict[str, Any]] = {}
    p2_replacements: dict[int, dict[int, bytes]] = {}
    changed_ids: set[int] = set()
    changed_counts = Counter()

    for graphic in catalog["graphics"]:
        folder = graphics_dir / graphic["folder"]
        if not folder.is_dir():
            continue
        rid = int(graphic["resource_id"])
        if rid not in buffers:
            entry = entries[rid]
            source = (workdir / entry["file"]).read_bytes()
            if sha256(source) != entry.get("decoded_sha256"):
                raise ValueError(f"ID{rid:03d}: workdir resource hash differs from its manifest")
            if sha256(source) != graphic["resource_sha256"]:
                raise ValueError(f"ID{rid:03d}: stale graphics catalog; resource hash differs")
            buffers[rid] = bytearray(source)
            parsed_by_resource[rid] = parse_secondary_image_set(source, rid)
        resource = buffers[rid]
        metadata_path = folder / "metadata.json"
        if not metadata_path.is_file():
            raise FileNotFoundError(f"graphics metadata missing: {metadata_path}")
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        for field in ("graphic_id", "resource_id", "resource_sha256", "graphic_type", "index", "resource_offset"):
            if metadata.get(field) != graphic.get(field):
                raise ValueError(f"{folder}: metadata field {field} does not match the catalog")

        kind = graphic["graphic_type"]
        offset = int(graphic["resource_offset"])
        if kind == "root_clut":
            # Palette binaries are retained as internal references. Visual edits
            # are quantized against the original CLUT through preview.png.
            continue

        elif kind == "root_tile":
            preview_path = folder / "preview.png"
            if preview_path.is_file():
                parsed = parsed_by_resource[rid]
                clut_info = parsed["root_clut"]
                clut_raw = bytes(resource[clut_info["resource_offset"]:clut_info["resource_offset"] + clut_info["data_size"]])
                original_raw = bytes(resource[offset:offset + 0x120])
                replacement = import_root_tile_preview_png(preview_path, clut_raw, original_raw)
                if replacement != original_raw:
                    resource[offset:offset + 0x120] = replacement
                    changed_ids.add(rid)
                    changed_counts["root_tile"] += 1

        elif kind == "p2_tile":
            preview_path = folder / "preview.png"
            if preview_path.is_file():
                parsed = parsed_by_resource[rid]
                p2_index = int(graphic["index"])
                original_raw = bytes(parsed["p2_tiles_internal"][p2_index]["decoded_data"])
                clut_info = parsed["root_clut"]
                clut_raw = bytes(resource[clut_info["resource_offset"]:clut_info["resource_offset"] + clut_info["data_size"]])
                replacement = import_root_tile_preview_png(preview_path, clut_raw, original_raw)
                if replacement != original_raw:
                    p2_replacements.setdefault(rid, {})[p2_index] = replacement
                    changed_counts["p2_tile"] += 1
        else:
            raise ValueError(f"{graphic['graphic_id']}: unsupported graphics type {kind!r}")

    # P2 changes alter compressed interval sizes. Rebuild the 29-entry offset
    # directory and root auxiliary/total word counts only after all edits validate.
    for rid, replacements in p2_replacements.items():
        current = bytes(buffers[rid])
        parsed = parse_secondary_image_set(current, rid)
        rebuilt = rebuild_p2_resource(current, parsed, replacements)
        if rebuilt != current:
            buffers[rid] = bytearray(rebuilt)
            changed_ids.add(rid)

    if not changed_ids:
        raise ValueError("no edited preview.png was found in the TIM/root/P2 texture folders")

    # Transactional output: do not copy/create the output workdir until all
    # source hashes, metadata and P2 offsets have been validated successfully.
    shutil.copytree(workdir, output)
    for rid in sorted(changed_ids):
        entry = entries[rid]
        (output / entry["file"]).write_bytes(buffers[rid])
    print("Changed image-set resource IDs:", ", ".join(map(str, sorted(changed_ids))))
    print(f"Edited graphics blocks: {dict(changed_counts)}")
    print(f"Prepared graphics-edited workdir: {output}")
    print("Run epica_tool.py pack on this directory; outer LZSS sizes are recalculated and round-trip checked.")
    return 0

def cmd_prepare(args: argparse.Namespace) -> int:
    workdir = Path(args.workdir).resolve()
    epica_tool = Path(args.epica_tool).resolve() if args.epica_tool else Path(__file__).with_name("epica_tool.py").resolve()
    inner = prepare_inner_resources(workdir, epica_tool)
    catalog, _ = build_catalog(workdir)
    catalog_dir = Path(args.catalog_dir).resolve() if args.catalog_dir else workdir / "catalog"
    write_catalog(catalog, catalog_dir)
    print(f"Prepared inner LZSS: {inner['count']} (decoded now {inner['decoded_now']}, already decoded {inner['already_decoded']})")
    print(f"Resources catalogued: {catalog['resource_count']}")
    print(f"Outer LZSS: {catalog['outer_lzss_count']}; inner LZSS: {catalog['inner_lzss_count']}; total IDs with LZSS: {catalog['resource_ids_with_lzss']}")
    print(f"TIM images: {catalog['tim_count']} (TIM header modes: {catalog['tim_bpp_counts']}; runtime views: {catalog['tim_view_bpp_counts']})")
    print(f"Custom image sets: {catalog['image_set_count']}; root CLUTs: {catalog['root_clut_count']}; root tiles: {catalog['root_tile_count']}; P2 tiles: {catalog['p2_tile_count']}")
    print(f"P0 records: {catalog['p0_record_count']}; P1 groups: {catalog['p1_group_count']}; P1 tuples: {catalog['p1_tuple_count']}; P2 references: {catalog['p2_expanded_reference_count']}")
    print(f"Catalog: {catalog_dir}")
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    workdir = Path(args.workdir).resolve()
    catalog_path = Path(args.catalog).resolve() if args.catalog else workdir / "catalog" / "texture_catalog.json"
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    if catalog.get("source_sha256") != EXPECTED_SOURCE_SHA256:
        raise ValueError("texture catalog source hash is not the verified original EPICA")
    outdir = Path(args.outdir).resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((workdir / "manifest.json").read_text(encoding="utf-8"))
    entries = {int(e["id"]): e for e in manifest["entries"]}
    for tim in catalog["textures"]:
        rid = int(tim["resource_id"])
        entry = entries[rid]
        resource = (workdir / entry["file"]).read_bytes()
        if sha256(resource) != tim["resource_sha256"]:
            raise ValueError(f"ID{rid:03d}: resource changed since texture catalog was built")
        folder = outdir / tim["folder"]
        folder.mkdir(parents=True, exist_ok=True)
        metadata = dict(tim)
        metadata["preview_palette"] = "first CLUT palette only; runtime palette selection may vary"
        image = tim["image"]
        image_bytes = resource[image["data_offset"]:image["data_offset"] + image["data_size"]]
        metadata["image_data_sha256"] = sha256(image_bytes)
        (folder / "image_data.bin").write_bytes(image_bytes)
        if tim["clut"]:
            clut = tim["clut"]
            clut_bytes = resource[clut["data_offset"]:clut["data_offset"] + clut["data_size"]]
            metadata["clut_data_sha256"] = sha256(clut_bytes)
            (folder / "clut_data.bin").write_bytes(clut_bytes)
        (folder / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        render_tim_preview(resource, tim, folder / "preview.png")
    print(f"Exported {len(catalog['textures'])} TIM images to {outdir}")
    return 0


def _nearest_palette_index(
    pixel: tuple[int, int, int, int],
    palette: list[tuple[int, int, int, int]],
    palette_stp: list[bool],
    preferred_stp: Optional[bool],
    cache: dict[tuple[tuple[int, int, int, int], Optional[bool]], int],
) -> int:
    """Quantize to the original CLUT, keeping transparency and STP separate.

    PNG alpha represents only transparent (0x0000) versus visible. For a
    recoloured visible texel, prefer the old texel's STP class; STP is retained
    in the selected original CLUT entry and is never represented as PNG alpha.
    """
    cache_key = (pixel, preferred_stp)
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    if pixel[3] == 0:
        candidates = [i for i, colour in enumerate(palette) if colour[3] == 0]
        if not candidates:
            raise ValueError("the original CLUT has no 0x0000 transparent entry")
    else:
        candidates = [i for i, colour in enumerate(palette) if colour[3] != 0]
        if not candidates:
            raise ValueError("the original CLUT has no visible colour entries")
        if preferred_stp is not None:
            same_stp = [i for i in candidates if palette_stp[i] is preferred_stp]
            if same_stp:
                candidates = same_stp

    r, g, b, _a = pixel
    best = min(
        candidates,
        key=lambda i: (
            (palette[i][0] - r) ** 2
            + (palette[i][1] - g) ** 2
            + (palette[i][2] - b) ** 2,
            i,
        ),
    )
    cache[cache_key] = best
    return best


def _reindex_preview_pixels(
    pixels: list[tuple[int, int, int, int]],
    original_indices: list[int],
    palette: list[tuple[int, int, int, int]],
    palette_stp: list[bool],
) -> list[int]:
    if len(pixels) != len(original_indices):
        raise ValueError("preview pixel count does not match the source texture")
    if not palette:
        raise ValueError("the source texture has no CLUT palette")
    if len(palette) != len(palette_stp):
        raise ValueError("CLUT colours and STP flags have different lengths")
    result = list(original_indices)
    cache: dict[tuple[tuple[int, int, int, int], Optional[bool]], int] = {}
    for pos, (pixel, old_index) in enumerate(zip(pixels, original_indices)):
        if old_index >= len(palette):
            raise ValueError(f"source pixel index {old_index} is outside the available CLUT")
        old_pixel = palette[old_index]
        # Preserve exact source indices on untouched pixels, including STP.
        if pixel == old_pixel:
            continue
        # When recolouring an existing visible texel, carry its original STP
        # class. A formerly transparent texel defaults to non-STP when filled.
        preferred_stp = None if pixel[3] == 0 else bool(palette_stp[old_index])
        if pixel[3] != 0 and old_pixel[3] == 0:
            preferred_stp = False
        result[pos] = _nearest_palette_index(pixel, palette, palette_stp, preferred_stp, cache)
    return result


def import_tim_preview_png(path: Path, resource: bytes | bytearray, tim: dict[str, Any]) -> bytes:
    """Import the edited full-colour preview while preserving the original CLUT.

    The PNG is quantized to the existing CLUT; unchanged visible pixels retain
    their exact original indices. TIM flags, headers, CLUT and block sizes are
    never changed by this function.
    """
    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("Pillow is required for preview.png import") from exc

    image = Image.open(path).convert("RGBA")
    mode = int(tim.get("view_mode", tim["mode"]))
    width = int(tim.get("view_pixel_width", tim["pixel_width"]))
    height = int(tim.get("view_height", tim["height"]))
    if image.size != (width, height):
        raise ValueError(f"{path.name}: expected {width}x{height}, got {image.width}x{image.height}")

    image_block = tim["image"]
    raw = bytes(resource[image_block["data_offset"]:image_block["data_offset"] + image_block["data_size"]])
    row_bytes = int(image_block["w_words"]) * 2
    if mode in (0, 1):
        clut = tim.get("clut")
        if not clut:
            raise ValueError(f"{path.name}: indexed TIM preview import requires its original CLUT")
        clut_raw = resource[clut["data_offset"]:clut["data_offset"] + clut["data_size"]]
        palette_limit = 16 if mode == 0 else 256
        palette_count = min(palette_limit, len(clut_raw) // 2)
        if palette_count <= 0:
            raise ValueError(f"{path.name}: source CLUT has no palette entries")
        palette_words = [struct.unpack_from("<H", clut_raw, i * 2)[0] for i in range(palette_count)]
        palette = [ps1_color(word) for word in palette_words]
        palette_stp = [bool(word & 0x8000) for word in palette_words]

        original_indices: list[int] = []
        if mode == 0:
            if width != row_bytes * 2 or len(raw) != row_bytes * height:
                raise ValueError(f"{path.name}: 4bpp preview geometry does not match its TIM image block")
            for y in range(height):
                row = raw[y * row_bytes:(y + 1) * row_bytes]
                for value in row:
                    original_indices.append(value & 0x0F)
                    original_indices.append((value >> 4) & 0x0F)
        else:
            if width != row_bytes or len(raw) != row_bytes * height:
                raise ValueError(f"{path.name}: 8bpp preview geometry does not match its TIM image block")
            original_indices = list(raw)

        new_indices = _reindex_preview_pixels(list(image.getdata()), original_indices, palette, palette_stp)
        if mode == 1:
            packed = bytes(new_indices)
        else:
            packed_out = bytearray()
            for y in range(height):
                row = new_indices[y * width:(y + 1) * width]
                for x in range(0, width, 2):
                    packed_out.append((row[x] & 0x0F) | ((row[x + 1] & 0x0F) << 4))
            packed = bytes(packed_out)
        if len(packed) != image_block["data_size"]:
            raise ValueError(f"{path.name}: preview import changed the fixed TIM image-block size")
        return packed

    if mode == 2:
        # Direct 16bpp TIM: convert edited RGBA back to PS1 BGR555 words.
        if width != int(image_block["w_words"]) or len(raw) != width * height * 2:
            raise ValueError(f"{path.name}: 16bpp preview geometry does not match its TIM image block")
        output = bytearray(raw)
        new_pixels = list(image.getdata())
        for pos, pixel in enumerate(new_pixels):
            old_word = struct.unpack_from("<H", raw, pos * 2)[0]
            if pixel == ps1_color(old_word) or (pixel[3] == 0 and ps1_color(old_word)[3] == 0):
                continue
            r, g, b, a = pixel
            if a == 0:
                word = 0
            else:
                r5 = max(0, min(31, round(r * 31 / 255)))
                g5 = max(0, min(31, round(g * 31 / 255)))
                b5 = max(0, min(31, round(b * 31 / 255)))
                word = r5 | (g5 << 5) | (b5 << 10)
                # STP is independent of PNG alpha. Carry it from the original
                # texel when recolouring; use 8000h for visible pure black,
                # because 0000h is the PS1 transparent colour.
                if old_word & 0x8000 or word == 0:
                    word |= 0x8000
            struct.pack_into("<H", output, pos * 2, word)
        return bytes(output)

    raise ValueError(f"{path.name}: preview import is not implemented for TIM mode {mode}")


def import_root_tile_preview_png(
    path: Path, clut_raw: bytes, original_raw: bytes, width: int = 24, height: int = 24
) -> bytes:
    """Quantize a root/P2 tile preview to its shared 16-colour CLUT."""
    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("Pillow is required for graphics preview import") from exc
    if len(original_raw) != 0x120 or len(clut_raw) != 0x20:
        raise ValueError("root/P2 tile and CLUT sizes must be 0x120 and 0x20 bytes")
    image = Image.open(path).convert("RGBA")
    if image.size != (width, height):
        raise ValueError(f"{path.name}: expected {width}x{height}, got {image.width}x{image.height}")
    palette_words = [struct.unpack_from("<H", clut_raw, i * 2)[0] for i in range(16)]
    palette = [ps1_color(word) for word in palette_words]
    palette_stp = [bool(word & 0x8000) for word in palette_words]
    original_indices = list(root_tile_indices(original_raw))
    new_indices = _reindex_preview_pixels(list(image.getdata()), original_indices, palette, palette_stp)
    output = bytearray()
    for i in range(0, len(new_indices), 2):
        output.append((new_indices[i] & 0x0F) | ((new_indices[i + 1] & 0x0F) << 4))
    if len(output) != 0x120:
        raise ValueError(f"{path.name}: preview import did not produce a fixed 0x120-byte tile")
    return bytes(output)

def cmd_import(args: argparse.Namespace) -> int:
    workdir = Path(args.workdir).resolve()
    catalog_path = Path(args.catalog).resolve() if args.catalog else workdir / "catalog" / "texture_catalog.json"
    texture_dir = Path(args.texture_dir).resolve()
    output = Path(args.output_workdir).resolve()
    if output.exists():
        raise FileExistsError(f"output workdir already exists: {output}")
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    if catalog.get("source_sha256") != EXPECTED_SOURCE_SHA256:
        raise ValueError("texture catalog source hash is not the verified original EPICA")
    manifest_path = workdir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("source_sha256") != EXPECTED_SOURCE_SHA256:
        raise ValueError("workdir does not originate from the verified EPICA")
    entries = {int(e["id"]): e for e in manifest["entries"]}
    buffers: dict[int, bytearray] = {}
    original_hashes: dict[int, str] = {}
    changed = set()

    for tim in catalog["textures"]:
        rid = int(tim["resource_id"])
        if rid not in buffers:
            entry = entries[rid]
            resource_path = workdir / entry["file"]
            source = resource_path.read_bytes()
            expected_hash = entry.get("decoded_sha256")
            if sha256(source) != expected_hash:
                raise ValueError(f"ID{rid:03d}: workdir resource hash differs from its manifest")
            if tim["resource_sha256"] != expected_hash:
                raise ValueError(f"ID{rid:03d}: stale texture catalog; resource hash does not match manifest")
            buffers[rid] = bytearray(source)
            original_hashes[rid] = expected_hash
        folder = texture_dir / tim["folder"]
        if not folder.is_dir():
            continue
        metadata_path = folder / "metadata.json"
        if not metadata_path.is_file():
            raise FileNotFoundError(f"texture metadata missing: {metadata_path}")
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        if metadata.get("resource_sha256") != tim["resource_sha256"] or metadata.get("offset") != tim["offset"]:
            raise ValueError(f"{folder}: metadata does not match the selected catalog record")
        resource = buffers[rid]
        parsed = parse_tim(resource, int(tim["offset"]))
        if not parsed:
            raise ValueError(f"ID{rid:03d} TIM at {tim['offset']:#x} no longer parses")
        if parsed["bpp"] != tim["bpp"] or parsed["pixel_width"] != tim["pixel_width"] or parsed["height"] != tim["height"]:
            raise ValueError(f"ID{rid:03d} TIM geometry differs from catalog")
        preview_path = folder / "preview.png"
        if preview_path.is_file():
            image_data = import_tim_preview_png(preview_path, resource, tim)
            begin = parsed["image"]["data_offset"]
            current_image = bytes(resource[begin:begin + parsed["image"]["data_size"]])
            if image_data != current_image:
                resource[begin:begin + len(image_data)] = image_data
                changed.add(rid)

    if not changed:
        raise ValueError("no edited preview.png was found in the TIM texture folders")
    shutil.copytree(workdir, output)
    for rid in sorted(changed):
        entry = entries[rid]
        (output / entry["file"]).write_bytes(buffers[rid])
    print("Changed resource IDs:", ", ".join(map(str, sorted(changed))))
    print(f"Prepared texture-edited workdir: {output}")
    print("Run epica_tool.py pack on this directory; changed TIM blocks remain fixed-size and the resource codec will be recompressed/round-trip checked.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("prepare", help="decode known inner LZSS resources and build 702-resource / TIM catalogs")
    p.add_argument("--workdir", required=True)
    p.add_argument("--epica-tool", default=None)
    p.add_argument("--catalog-dir", default=None)
    p.set_defaults(func=cmd_prepare)
    p = sub.add_parser("export", help="export all TIM blocks and PNG previews")
    p.add_argument("--workdir", required=True)
    p.add_argument("--catalog", default=None)
    p.add_argument("--outdir", required=True)
    p.set_defaults(func=cmd_export)
    p = sub.add_parser("import", help="import edited preview.png pixels into the original fixed-size TIM image blocks")
    p.add_argument("--workdir", required=True)
    p.add_argument("--catalog", default=None)
    p.add_argument("--texture-dir", required=True)
    p.add_argument("--output-workdir", required=True)
    p.set_defaults(func=cmd_import)
    p = sub.add_parser("graphics-export", help="export 39 custom image sets: CLUTs, root tiles and decoded P2 blocks")
    p.add_argument("--workdir", required=True)
    p.add_argument("--catalog", default=None)
    p.add_argument("--outdir", required=True)
    p.set_defaults(func=cmd_graphics_export)
    p = sub.add_parser("graphics-import", help="import edited preview.png root/P2 tiles, re-encode P2 and rebuild its offset directory")
    p.add_argument("--workdir", required=True)
    p.add_argument("--catalog", default=None)
    p.add_argument("--graphics-dir", required=True)
    p.add_argument("--output-workdir", required=True)
    p.set_defaults(func=cmd_graphics_import)
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (OSError, ValueError, EOFError, IndexError, json.JSONDecodeError, struct.error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
