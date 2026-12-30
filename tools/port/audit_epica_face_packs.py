#!/usr/bin/env python3
"""Audit the original EPICA FaceNN.pack resource family (standard library only)."""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

EXPECTED_EPICA_SHA256 = "cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e"
DIRECTORY_BYTES = 0x1800
RESOURCE_FIRST = 215
RESOURCE_COUNT = 50
FACE_MAGIC = 0x00078005
SLOT_COUNT = 6


class AuditError(ValueError):
    pass


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def git_blob_sha1(data: bytes) -> str:
    header = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(header + data).hexdigest()


def directory_entry(epica: bytes, resource_id: int) -> tuple[int, int]:
    if len(epica) < DIRECTORY_BYTES:
        raise AuditError("EPICA is shorter than its 0x1800-byte resource directory")
    if not 0 <= resource_id < DIRECTORY_BYTES // 8:
        raise AuditError("resource ID is outside the 768-entry directory")
    offset, size = struct.unpack_from("<II", epica, resource_id * 8)
    if not offset or not size:
        raise AuditError(f"resource {resource_id}: empty directory entry")
    if offset < DIRECTORY_BYTES or offset + size > len(epica):
        raise AuditError(f"resource {resource_id}: payload bounds are invalid")
    return offset, size


def validate_face_pack(payload: bytes, label: str) -> list[dict[str, int]]:
    if len(payload) < 0x50:
        raise AuditError(f"{label}: shorter than the 0x50-byte Face header")
    offsets = list(struct.unpack_from("<8H", payload, 0))
    if offsets[0:2] != [0x10, 0x50]:
        raise AuditError(f"{label}: unexpected first offsets {offsets[:2]}")
    if offsets[-1] != len(payload):
        raise AuditError(f"{label}: terminal offset does not equal EOF")
    if offsets != sorted(offsets) or any(value > len(payload) for value in offsets):
        raise AuditError(f"{label}: non-monotonic or out-of-range offset table")

    frames: list[dict[str, int]] = []
    for slot in range(SLOT_COUNT):
        start, end = offsets[slot + 1], offsets[slot + 2]
        if end - start < 8:
            raise AuditError(f"{label}: slot {slot} is empty or truncated")
        marker = struct.unpack_from("<I", payload, start)[0]
        if marker != FACE_MAGIC:
            raise AuditError(
                f"{label}: slot {slot} marker 0x{marker:08X}, expected 0x{FACE_MAGIC:08X}"
            )
        frames.append({"slot": slot, "start": start, "end": end, "size": end - start})
    return frames


def audit(epica: bytes, reference_dir: Path | None = None,
          extract_dir: Path | None = None) -> dict:
    digest = sha256(epica)
    if digest != EXPECTED_EPICA_SHA256:
        raise AuditError(
            f"EPICA SHA-256 mismatch: expected {EXPECTED_EPICA_SHA256}, got {digest}"
        )

    rows = []
    spans: list[tuple[int, int, int]] = []
    compared = 0
    for resource_id in range(RESOURCE_FIRST, RESOURCE_FIRST + RESOURCE_COUNT):
        offset, size = directory_entry(epica, resource_id)
        end = offset + size
        for other_id, other_start, other_end in spans:
            if offset < other_end and other_start < end:
                raise AuditError(f"resource {resource_id} overlaps resource {other_id}")
        spans.append((resource_id, offset, end))

        payload = epica[offset:end]
        face_index = resource_id - RESOURCE_FIRST
        filename = f"Face{face_index:02d}.pack"
        frames = validate_face_pack(payload, filename)
        reference_match = None
        if reference_dir is not None:
            reference = reference_dir / filename
            if reference.is_file():
                if reference.read_bytes() != payload:
                    raise AuditError(f"{filename}: bytes differ from the EPICA resource")
                reference_match = True
                compared += 1
        if extract_dir is not None:
            extract_dir.mkdir(parents=True, exist_ok=True)
            (extract_dir / filename).write_bytes(payload)

        rows.append({
            "resource_id": resource_id,
            "face_index": face_index,
            "file": filename,
            "offset": f"0x{offset:X}",
            "size": size,
            "sha256": sha256(payload),
            "git_blob_sha1": git_blob_sha1(payload),
            "frame_count": len(frames),
            "frame_blocks": frames,
            "reference_match": reference_match,
        })

    return {
        "source_file": "EPICA.BIN",
        "source_size": len(epica),
        "source_sha256": digest,
        "resource_range": [RESOURCE_FIRST, RESOURCE_FIRST + RESOURCE_COUNT - 1],
        "face_pack_count": len(rows),
        "total_frame_blocks": sum(len(row["frame_blocks"]) for row in rows),
        "reference_files_compared": compared,
        "resources": rows,
    }


def synthetic_pack() -> bytes:
    blocks = [
        struct.pack("<I", FACE_MAGIC) + bytes([slot]) * (8 + slot)
        for slot in range(SLOT_COUNT)
    ]
    offsets = [0x10, 0x50]
    cursor = 0x50
    for block in blocks:
        cursor += len(block)
        offsets.append(cursor)
    result = bytearray(cursor)
    struct.pack_into("<8H", result, 0, *offsets)
    struct.pack_into("<32H", result, 0x10, *range(32))
    cursor = 0x50
    for block in blocks:
        result[cursor:cursor + len(block)] = block
        cursor += len(block)
    return bytes(result)


def self_test() -> None:
    pack = synthetic_pack()
    frames = validate_face_pack(pack, "synthetic")
    if len(frames) != 6 or frames[-1]["slot"] != 5:
        raise AssertionError("six-slot Face envelope test failed")
    test_archive = bytearray(0x1800 + len(pack))
    struct.pack_into("<II", test_archive, RESOURCE_FIRST * 8, 0x1800, len(pack))
    test_archive[0x1800:] = pack
    if directory_entry(bytes(test_archive), RESOURCE_FIRST) != (0x1800, len(pack)):
        raise AssertionError("EPICA directory-entry test failed")
    if git_blob_sha1(b"test") != "30d74d258442c7c65512eafab474568dd706c430":
        raise AssertionError("Git blob SHA-1 test failed")
    print("Self-test: PASS (EPICA directory entry, six-slot pack, marker, Git blob SHA-1)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("epica", type=Path, nargs="?", help="original EPICA.BIN")
    parser.add_argument("--reference-dir", type=Path, help="directory with Face00.pack..Face49.pack")
    parser.add_argument("--extract-dir", type=Path, help="output directory for validated pack copies")
    parser.add_argument("--json-out", type=Path, help="write the complete audit as JSON")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.self_test:
            self_test()
            if args.epica is None:
                return 0
        if args.epica is None:
            parser.error("epica is required unless --self-test is used")
        result = audit(
            args.epica.read_bytes(),
            reference_dir=args.reference_dir,
            extract_dir=args.extract_dir,
        )
        output = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
        if args.json_out:
            args.json_out.parent.mkdir(parents=True, exist_ok=True)
            args.json_out.write_text(output, encoding="utf-8")
        print(f"EPICA SHA-256: {result['source_sha256']}")
        print(f"Face packs: {result['face_pack_count']} (IDs 215..264)")
        print(f"Validated frame blocks: {result['total_frame_blocks']}")
        print(f"Reference files compared: {result['reference_files_compared']}")
        return 0
    except (OSError, AuditError, struct.error) as exc:
        print(f"Face resource audit: ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
