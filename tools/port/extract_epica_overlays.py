#!/usr/bin/env python3
"""Extract the four fixed-base EPICA code overlays for native-port analysis.

The source EPICA.BIN is read-only. Extracted game-code payloads and the
manifest go under inputs/ (ignored by Git) and must remain untracked.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

DIRECTORY_SLOTS = 768
DIRECTORY_RECORD_SIZE = 8
DIRECTORY_SIZE = DIRECTORY_SLOTS * DIRECTORY_RECORD_SIZE
OVERLAY_LOAD_ADDRESS = 0x8006BDB8
EXPECTED_EPICA_SHA256 = "cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e"


@dataclass(frozen=True)
class OverlaySpec:
    resource_id: int
    file_offset: int
    stored_size: int
    sha256: str


REFERENCE_OVERLAYS = (
    OverlaySpec(0, 0x1800, 0x23F88,
                "d75fcaa72eba7ebed44565663aa4dc2a41d7d35ea65f911b080a81330a3a0424"),
    OverlaySpec(1, 0x25800, 0x2C648,
                "75e138f35a9a7ba83654eb0fda7cec96b009fc9e3f1c5545878e01e6a45c20d2"),
    OverlaySpec(2, 0x52000, 0x15C74,
                "e6d10cd04cfa54ae4d960a9f81539991b39601ef4dcd88602aee8a333ce9b618"),
    OverlaySpec(3, 0x68000, 0x1A438,
                "ee7a8a03d5e09b1f3aad94a4379e11b41b391d872e915ced7ce85f3bf13dee5a"),
)


@dataclass(frozen=True)
class DirectoryStats:
    slots: int
    payload_entries: int
    terminal_entries: int
    empty_entries: int


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_directory(data: bytes) -> tuple[list[tuple[int, int]], DirectoryStats]:
    """Read and validate the 768-entry {u32 offset,u32 stored_size} directory."""
    if len(data) < DIRECTORY_SIZE:
        raise ValueError(
            f"EPICA is too short for its {DIRECTORY_SLOTS}-entry directory "
            f"({len(data)} < {DIRECTORY_SIZE} bytes)"
        )

    records = [
        struct.unpack_from("<II", data, index * DIRECTORY_RECORD_SIZE)
        for index in range(DIRECTORY_SLOTS)
    ]
    spans: list[tuple[int, int, int]] = []
    payload_entries = terminal_entries = empty_entries = 0

    for resource_id, (offset, size) in enumerate(records):
        if offset == 0 and size == 0:
            empty_entries += 1
            continue
        if offset == 0:
            raise ValueError(
                f"resource {resource_id}: nonzero size with a zero file offset"
            )
        if offset < DIRECTORY_SIZE:
            raise ValueError(
                f"resource {resource_id}: payload offset 0x{offset:X} overlaps "
                f"the directory ending at 0x{DIRECTORY_SIZE:X}"
            )
        if offset > len(data):
            raise ValueError(
                f"resource {resource_id}: file offset 0x{offset:X} exceeds "
                f"EPICA size 0x{len(data):X}"
            )
        if size == 0:
            terminal_entries += 1
            continue
        end = offset + size
        if end > len(data):
            raise ValueError(
                f"resource {resource_id}: payload [0x{offset:X},0x{end:X}) "
                f"exceeds EPICA size 0x{len(data):X}"
            )
        spans.append((offset, end, resource_id))
        payload_entries += 1

    spans.sort()
    for previous, current in zip(spans, spans[1:]):
        if previous[1] > current[0]:
            raise ValueError(
                "overlapping EPICA payloads: "
                f"resource {previous[2]} [0x{previous[0]:X},0x{previous[1]:X}) "
                f"and resource {current[2]} [0x{current[0]:X},0x{current[1]:X})"
            )

    return records, DirectoryStats(
        DIRECTORY_SLOTS, payload_entries, terminal_entries, empty_entries
    )


def validate_reference(
    data: bytes,
    records: list[tuple[int, int]],
    *,
    require_reference: bool = True,
) -> list[dict[str, object]]:
    archive_sha = sha256_bytes(data)
    if require_reference and archive_sha != EXPECTED_EPICA_SHA256:
        raise ValueError(
            "EPICA.BIN SHA-256 does not match the verified Japanese reference: "
            f"{archive_sha}"
        )

    overlays = []
    for spec in REFERENCE_OVERLAYS:
        offset, size = records[spec.resource_id]
        if (offset, size) != (spec.file_offset, spec.stored_size):
            raise ValueError(
                f"resource {spec.resource_id}: directory entry is "
                f"(0x{offset:X},0x{size:X}), expected "
                f"(0x{spec.file_offset:X},0x{spec.stored_size:X})"
            )
        digest = sha256_bytes(data[offset : offset + size])
        if require_reference and digest != spec.sha256:
            raise ValueError(
                f"resource {spec.resource_id}: payload SHA-256 mismatch: {digest}"
            )
        overlays.append({
            "resource_id": spec.resource_id,
            "file_offset": offset,
            "stored_size": size,
            "load_address": OVERLAY_LOAD_ADDRESS,
            "sha256": digest,
        })
    return overlays


def extract_overlays(
    epica_path: Path,
    output_dir: Path,
    manifest_path: Path | None = None,
    *,
    require_reference: bool = True,
) -> dict[str, object]:
    data = epica_path.read_bytes()
    archive_sha = sha256_bytes(data)
    if require_reference and archive_sha != EXPECTED_EPICA_SHA256:
        raise ValueError(
            "EPICA.BIN SHA-256 does not match the verified Japanese reference: "
            f"{archive_sha}"
        )

    records, stats = parse_directory(data)
    overlay_items = validate_reference(
        data, records, require_reference=require_reference
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    files: list[dict[str, object]] = []
    for item in overlay_items:
        resource_id = int(item["resource_id"])
        offset = int(item["file_offset"])
        size = int(item["stored_size"])
        filename = f"epica_resource_{resource_id:03d}.bin"
        payload = data[offset : offset + size]
        destination = output_dir / filename
        destination.write_bytes(payload)
        if sha256_bytes(destination.read_bytes()) != item["sha256"]:
            raise OSError(f"post-write verification failed for {destination}")
        files.append({**item, "path": filename})

    manifest: dict[str, object] = {
        "schema": "esvb-epica-fixed-overlay-inputs-v1",
        "source_file": epica_path.name,
        "source_size": len(data),
        "source_sha256": archive_sha,
        "directory": asdict(stats),
        "overlay_load_address": OVERLAY_LOAD_ADDRESS,
        "overlay_images": files,
        "notes": [
            "Resources 0-3 are distinct code images mapped to the same guest RAM base.",
            "Never merge these images into one composite address-space dump.",
            "Extracted binaries and this manifest are local inputs and must remain untracked.",
        ],
    }
    if manifest_path is None:
        manifest_path = output_dir / "manifest.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return manifest


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--epica", type=Path, default=Path("inputs/EPICA.BIN"))
    parser.add_argument("--out", type=Path, default=Path("inputs/overlays"))
    parser.add_argument("--manifest", type=Path, default=None)
    parser.add_argument(
        "--allow-nonreference", action="store_true",
        help="skip SHA-256 identity checks (overlay directory entries must still match)",
    )
    args = parser.parse_args(list(argv) if argv is not None else None)
    try:
        manifest = extract_overlays(
            args.epica, args.out, args.manifest,
            require_reference=not args.allow_nonreference,
        )
    except (OSError, ValueError, struct.error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    directory = manifest["directory"]
    print(
        f"Extracted {len(manifest['overlay_images'])} verified overlay images "
        f"at 0x{OVERLAY_LOAD_ADDRESS:08X}; EPICA directory: "
        f"{directory['payload_entries']} payloads, "
        f"{directory['terminal_entries']} terminal records, "
        f"{directory['empty_entries']} empty slots."
    )
    print(f"Manifest: {(args.manifest or (args.out / 'manifest.json')).resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
