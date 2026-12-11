#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Detect and decode the inner LZSS layer in Japanese EPICA resources.

The outer EPICA directory may label these resources raw. That label only says
that no outer container-level codec was recognized. This pass probes the
resource payload itself: the first LZSS-decoded u32 is a dynamic header size,
the remaining header u32s are ascending segment end offsets, and the final
boundary is the exact expanded size.

Classification is accepted only when:
- the header size is sane and self-consistent;
- the segment boundaries are strictly increasing and in range;
- decoding to the final boundary consumes the entire compressed payload;
- the header-only decode matches the prefix of the full decode.

For the supplied Japanese EPICA.BIN, exactly 192 resources satisfy all checks.
The list is pinned as a regression guard. This tool does not interpret script
commands, but the existing jp_text_tool.py nested LE32/LE16 inserter can rebuild their structured string banks and both pointer levels before epica_tool.py pack recompresses changed resources.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import struct
import sys
from pathlib import Path
from typing import Any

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
MAX_HEADER_SIZE = 0x100
MAX_DECODED_SIZE = 0x02000000
MODE_NAME = "dynamic-header-final-boundary"
FORMAT_NAME = "EPICA resource LZSS / dynamic segment directory"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_epica_module(script_path: Path):
    spec = importlib.util.spec_from_file_location("epica_tool", script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load EPICA codec module: {script_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def probe_header_and_decode(compressed: bytes, codec: Any) -> tuple[bytes, dict[str, Any], int]:
    """Decode a dynamic-header LZSS resource, rejecting false positives firmly."""
    if len(compressed) < 8:
        raise ValueError("resource is too short for the inner LZSS stream")

    # There is deliberately no compressed-byte magic/signature test here:
    # flags and back-reference tokens vary. The decoded header and exact
    # segment-directory/full-consumption checks are the classifier.
    first_word, _ = codec.lzss_decode(compressed, 4)
    header_size = struct.unpack_from("<I", first_word, 0)[0]
    if header_size < 0x14 or header_size > MAX_HEADER_SIZE or header_size % 4:
        raise ValueError(f"invalid decoded directory/header size: {header_size:#x}")

    header, header_consumed = codec.lzss_decode(compressed, header_size)
    if len(header) != header_size or struct.unpack_from("<I", header, 0)[0] != header_size:
        raise ValueError("resource LZSS header does not decode consistently")

    boundary_count = (header_size - 4) // 4
    boundaries = list(struct.unpack_from("<" + "I" * boundary_count, header, 4))
    if len(boundaries) < 4:
        raise ValueError("resource directory has too few segment boundaries")
    if boundaries[0] < header_size:
        raise ValueError("first segment boundary overlaps the header")
    if boundaries != sorted(boundaries) or len(set(boundaries)) != len(boundaries):
        raise ValueError("resource segment boundaries are not strictly increasing")

    decoded_size = boundaries[-1]
    if not header_size <= decoded_size <= MAX_DECODED_SIZE:
        raise ValueError(f"decoded final boundary is unreasonable: {decoded_size:#x}")

    decoded, consumed = codec.lzss_decode(compressed, decoded_size)
    if len(decoded) != decoded_size or consumed != len(compressed):
        raise ValueError(
            "resource LZSS stream does not terminate at the declared boundary: "
            f"decoded={len(decoded):#x}/{decoded_size:#x}, "
            f"consumed={consumed:#x}/{len(compressed):#x}"
        )
    if decoded[:header_size] != header:
        raise RuntimeError("header-only and full decodes differ")

    info = {
        "format": FORMAT_NAME,
        "header_size": header_size,
        "header_size_field_offset": 0,
        "segment_boundary_field_offsets": list(range(4, header_size, 4)),
        "segment_boundaries": boundaries,
        "segment_count": len(boundaries),
        "final_decoded_boundary": decoded_size,
        "compressed_bytes_consumed": consumed,
        "compressed_tail_size": 0,
        "decode_mode": MODE_NAME,
    }
    return decoded, info, header_consumed


def process_workdir(workdir: Path, epica_script: Path, verify_only: bool = False) -> dict[str, Any]:
    manifest_path = workdir / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"EPICA manifest not found: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("format") != "EPICA.BIN resource directory":
        raise ValueError("workdir is not an EPICA resource extraction")

    codec = load_epica_module(epica_script)
    entries = {int(entry["id"]): entry for entry in manifest.get("entries", [])}
    found: dict[int, tuple[bytes, dict[str, Any], str]] = {}
    already_decoded: dict[int, tuple[bytes, dict[str, Any], str]] = {}
    rejections: dict[int, str] = {}

    for rid, entry in sorted(entries.items()):
        source = workdir / entry["file"]
        if entry.get("inner_lzss", {}).get("format") == FORMAT_NAME:
            decoded = source.read_bytes()
            if sha256(decoded) != entry.get("decoded_sha256"):
                raise ValueError(f"ID{rid:03d}: already-decoded file SHA-256 does not match manifest")
            info = entry["inner_lzss"]
            already_decoded[rid] = (decoded, info, entry.get("stored_sha256", ""))
            continue

        stored = source.read_bytes()
        try:
            decoded, info, _ = probe_header_and_decode(stored, codec)
        except (ValueError, EOFError, struct.error) as exc:
            rejections[rid] = str(exc)
            continue
        found[rid] = (decoded, info, sha256(stored))

    all_resources = dict(already_decoded)
    all_resources.update(found)
    found_ids = tuple(sorted(all_resources))
    missing_expected = sorted(set(EXPECTED_INNER_LZSS_IDS) - set(found_ids))
    unexpected_ids = sorted(set(found_ids) - set(EXPECTED_INNER_LZSS_IDS))
    if missing_expected:
        raise RuntimeError(
            "validated inner-LZSS resources are missing or failed validation: "
            + ", ".join(str(rid) for rid in missing_expected)
        )
    if unexpected_ids:
        raise RuntimeError(
            "new inner-LZSS candidates require manual review before classification: "
            + ", ".join(str(rid) for rid in unexpected_ids)
        )

    if not verify_only:
        for rid, (decoded, info, stored_hash) in found.items():
            entry = entries[rid]
            source = workdir / entry["file"]
            stored_size = source.stat().st_size
            entry["pre_inner_codec"] = entry.get("codec", "unknown")
            entry["codec"] = "lzss"
            entry["decode_mode"] = MODE_NAME
            entry["note"] = (
                "Verified resource-level LZSS stream with a dynamic LE32 segment directory. "
                "epica_tool.py pack can recompress edited payloads when the directory is valid; "
                "the existing jp_text_tool.py nested LE32/LE16 builder rebuilds string-bank pointers and segment boundaries before inner LZSS recompression."
            )
            entry["stored_size"] = stored_size
            entry["stored_sha256"] = stored_hash
            entry["decoded_size"] = len(decoded)
            entry["decoded_sha256"] = sha256(decoded)
            entry["decoder_consumed"] = info["compressed_bytes_consumed"]
            entry["tail_file"] = None
            entry["tail_size"] = 0
            entry["inner_lzss"] = info
            source.write_bytes(decoded)

        manifest["inner_lzss_postprocess"] = {
            "tool": "unpack_resource_lzss.py",
            "mode": MODE_NAME,
            "resource_count": len(all_resources),
            "resource_ids": list(found_ids),
            "note": (
                "EPICA container unpack is followed by a resource-level LZSS decode. "
                "All listed resources passed dynamic-header, ascending-boundary, "
                "exact-size and full-input-consumption checks. The companion packer supports "
                "recompression after edits when the dynamic segment directory is valid."
            ),
        }
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    return {
        "resource_count": len(all_resources),
        "resource_ids": list(found_ids),
        "total_compressed_bytes": sum(int(entries[rid]["stored_size"]) for rid in found_ids),
        "total_decoded_bytes": sum(len(all_resources[rid][0]) for rid in found_ids),
        "missing_expected": missing_expected,
        "unexpected_ids": unexpected_ids,
        "verify_only": verify_only,
        "rejection_count": len(rejections),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Decode inner LZSS-compressed Japanese EPICA resource payloads")
    parser.add_argument("--workdir", required=True, help="directory produced by epica_tool.py unpack")
    parser.add_argument("--epica-tool", default=None, help="path to epica_tool.py (defaults beside this script)")
    parser.add_argument("--verify-only", action="store_true", help="validate all resources without modifying the work directory")
    args = parser.parse_args()
    try:
        script = Path(args.epica_tool) if args.epica_tool else Path(__file__).with_name("epica_tool.py")
        result = process_workdir(Path(args.workdir), script, args.verify_only)
        print(f"Inner LZSS resources: {result['resource_count']}")
        print("IDs:", ", ".join(map(str, result["resource_ids"])))
        print(f"Compressed total: {result['total_compressed_bytes']:,} bytes")
        print(f"Decoded total:    {result['total_decoded_bytes']:,} bytes")
        print(f"Rejected non-matches: {result['rejection_count']}")
        print("Mode:", "verified only" if args.verify_only else "decoded; manifest codec corrected to LZSS")
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
