#!/usr/bin/env python3
"""Create PSXRecomp v3 static-overlay inputs from verified EPICA code images.

This is a build-input adapter, not a runtime capture: it places only
instruction-backed static entry roots in static_discovery_entry_pcs and never
claims that those PCs were observed executing during a game session.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import struct
import sys
from pathlib import Path
from typing import Iterable

EXPECTED_EXE_SHA256 = "c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a"
EXPECTED_EXE_ENTRY = 0x80042D24
EXPECTED_EXE_LOAD = 0x80010000
EXPECTED_EXE_TEXT_SIZE = 0x54000
OVERLAY_BASE = 0x8006BDB8
OVERLAY_SPECS = {
    0: (0x23F88, "d75fcaa72eba7ebed44565663aa4dc2a41d7d35ea65f911b080a81330a3a0424", 6),
    1: (0x2C648, "75e138f35a9a7ba83654eb0fda7cec96b009fc9e3f1c5545878e01e6a45c20d2", 2),
    2: (0x15C74, "e6d10cd04cfa54ae4d960a9f81539991b39601ef4dcd88602aee8a333ce9b618", 2),
    3: (0x1A438, "ee7a8a03d5e09b1f3aad94a4379e11b41b391d872e915ced7ce85f3bf13dee5a", 7),
}
MANIFEST_SCHEMA = "esvb-epica-overlay-load-map-v1"
PSXRECOMP_SCHEMA = "psxrecomp overlay capture v3"
JR_RA = 0x03E00008


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verify_exe(path: Path) -> dict[str, object]:
    data = path.read_bytes()
    digest = sha256(data)
    if digest != EXPECTED_EXE_SHA256:
        raise ValueError(f"PS-X EXE SHA-256 mismatch: {digest}")
    if len(data) < 0x800 or data[:8] != b"PS-X EXE":
        raise ValueError("input is not a valid PS-X EXE")
    entry, load, size = (
        struct.unpack_from("<I", data, off)[0]
        for off in (0x10, 0x18, 0x1C)
    )
    if (entry, load, size) != (
        EXPECTED_EXE_ENTRY, EXPECTED_EXE_LOAD, EXPECTED_EXE_TEXT_SIZE
    ):
        raise ValueError(
            "PS-X EXE header mismatch: "
            f"entry=0x{entry:08X}, load=0x{load:08X}, text=0x{size:X}"
        )
    if len(data) < 0x800 + size:
        raise ValueError("PS-X EXE payload is truncated")
    return {
        "sha256": digest,
        "entry_pc": entry,
        "load_address": load,
        "text_size": size,
    }


def read_manifest(path: Path) -> dict[str, object]:
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read loader manifest {path}: {exc}") from exc
    if not isinstance(manifest, dict) or manifest.get("schema") != MANIFEST_SCHEMA:
        raise ValueError(f"unsupported loader manifest schema in {path}")
    identity = manifest.get("source_exe_identity")
    if not isinstance(identity, dict):
        raise ValueError("manifest is missing source_exe_identity")
    if identity.get("sha256") != EXPECTED_EXE_SHA256:
        raise ValueError("manifest is not tied to the verified reference EXE")
    overlays = manifest.get("overlays")
    if not isinstance(overlays, list) or len(overlays) != 4:
        raise ValueError("manifest must contain exactly four overlay images")
    return manifest


def _read_overlay_image(overlay_dir: Path, item: dict[str, object],
                        resource_id: int) -> bytes:
    expected_size, expected_hash, expected_roots = OVERLAY_SPECS[resource_id]
    if item.get("resource_id") != resource_id:
        raise ValueError(f"overlay order/identity mismatch for resource {resource_id}")
    if item.get("load_address") != OVERLAY_BASE:
        raise ValueError(f"resource {resource_id}: wrong overlay load address")
    manifest_size = item.get("size")
    stored_payload_size = item.get("stored_payload_size")
    if manifest_size is None:
        manifest_size = stored_payload_size
    elif stored_payload_size is not None and stored_payload_size != manifest_size:
        raise ValueError(
            f"resource {resource_id}: manifest size fields disagree"
        )
    if manifest_size != expected_size:
        raise ValueError(f"resource {resource_id}: manifest size mismatch")
    if item.get("sha256") != expected_hash:
        raise ValueError(f"resource {resource_id}: manifest hash mismatch")

    path = overlay_dir / f"epica_resource_{resource_id:03d}.bin"
    try:
        image = path.read_bytes()
    except OSError as exc:
        raise ValueError(f"cannot read {path}: {exc}") from exc
    if len(image) != expected_size:
        raise ValueError(f"resource {resource_id}: extracted image size mismatch")
    digest = sha256(image)
    if digest != expected_hash:
        raise ValueError(
            f"resource {resource_id}: extracted image SHA-256 mismatch: {digest}"
        )
    roots = item.get("entry_roots")
    if not isinstance(roots, list) or len(roots) != expected_roots:
        count = len(roots) if isinstance(roots, list) else "missing"
        raise ValueError(
            f"resource {resource_id}: expected {expected_roots} entry roots, found {count}"
        )
    return image


def build_captures(
    manifest: dict[str, object],
    overlay_dir: Path,
    exe_identity: dict[str, object],
    *,
    include_candidates: bool = True,
) -> list[dict[str, object]]:
    if manifest.get("source_exe_identity") != exe_identity:
        raise ValueError("manifest executable identity does not match the supplied EXE")
    items = manifest["overlays"]
    if [x.get("resource_id") for x in items] != [0, 1, 2, 3]:
        raise ValueError("overlay manifest must be ordered with resources 0,1,2,3")

    captures = []
    for resource_id, item in enumerate(items):
        if not isinstance(item, dict):
            raise ValueError(f"resource {resource_id}: overlay record must be an object")
        image = _read_overlay_image(overlay_dir, item, resource_id)
        seen: set[int] = set()
        selected_roots: list[int] = []
        root_provenance = []

        for root in item["entry_roots"]:
            if not isinstance(root, dict):
                raise ValueError(f"resource {resource_id}: entry root must be an object")
            if root.get("resource_id") != resource_id:
                raise ValueError(f"resource {resource_id}: root belongs to another image")
            status = root.get("status")
            if status not in ("confirmed", "candidate"):
                raise ValueError(f"resource {resource_id}: unsupported root status {status!r}")
            if status == "candidate" and not include_candidates:
                continue
            pc = root.get("entry_pc")
            image_offset = root.get("image_offset")
            if not isinstance(pc, int) or not isinstance(image_offset, int):
                raise ValueError(f"resource {resource_id}: root PC/offset must be integers")
            if pc & 3 or image_offset & 3:
                raise ValueError(f"resource {resource_id}: unaligned root 0x{pc:08X}")
            if image_offset != pc - OVERLAY_BASE:
                raise ValueError(f"resource {resource_id}: root PC/offset mismatch")
            if image_offset < 8 or image_offset + 4 > len(image):
                raise ValueError(f"resource {resource_id}: root outside image")
            previous = struct.unpack_from("<I", image, image_offset - 8)[0]
            if previous != JR_RA:
                raise ValueError(
                    f"resource {resource_id}: missing JR RA boundary before 0x{pc:08X}"
                )
            callers = root.get("entry_call_pcs")
            if not isinstance(callers, list) or not callers:
                raise ValueError(f"resource {resource_id}: root has no direct entry call")
            if pc not in seen:
                seen.add(pc)
                selected_roots.append(pc)
            root_provenance.append({
                "entry_pc": f"0x{pc:08X}",
                "status": status,
                "entry_call_pcs": [f"0x{x:08X}" for x in callers],
                "load_call_pcs": [
                    f"0x{x:08X}" for x in (root.get("load_call_pcs") or [])
                ],
                **({"note": root["note"]} if root.get("note") else {}),
            })

        if not selected_roots:
            raise ValueError(f"resource {resource_id}: no eligible static roots")

        # Static extraction evidence only. Runtime-observation fields are
        # deliberately absent; the compiler rechecks roots against image bytes.
        captures.append({
            "schema": PSXRECOMP_SCHEMA,
            "load_addr": f"0x{OVERLAY_BASE:08X}",
            "size": len(image),
            "bytes_b64": base64.b64encode(image).decode("ascii"),
            "guard_bytes": 0,
            "static_discovery_entry_pcs": [
                f"0x{x:08X}" for x in sorted(selected_roots)
            ],
            "esvb_resource_id": resource_id,
            "esvb_sha256": sha256(image),
            "esvb_root_provenance": root_provenance,
        })
    return captures


def prepare_captures(
    manifest_path: Path,
    overlay_dir: Path,
    exe_path: Path,
    output_path: Path,
    *,
    include_candidates: bool = True,
) -> list[dict[str, object]]:
    exe_identity = verify_exe(exe_path)
    manifest = read_manifest(manifest_path)
    captures = build_captures(
        manifest, overlay_dir, exe_identity,
        include_candidates=include_candidates,
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = output_path.with_suffix(output_path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(captures, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    temporary.replace(output_path)
    return captures


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--manifest", type=Path,
        default=Path("inputs/overlays/psxrecomp/loader_manifest.json"),
    )
    parser.add_argument("--overlays", type=Path, default=Path("inputs/overlays"))
    parser.add_argument("--exe", type=Path, default=Path("inputs/SLPS_014.65"))
    parser.add_argument(
        "--out", type=Path,
        default=Path("inputs/overlays/psxrecomp/overlay_captures.json"),
    )
    parser.add_argument(
        "--exclude-candidates", action="store_true",
        help="omit roots whose prior load event is not fully proven",
    )
    args = parser.parse_args(list(argv) if argv is not None else None)
    try:
        captures = prepare_captures(
            args.manifest, args.overlays, args.exe, args.out,
            include_candidates=not args.exclude_candidates,
        )
    except (OSError, ValueError, TypeError, KeyError, struct.error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    counts = [len(c["static_discovery_entry_pcs"]) for c in captures]
    print(
        "Prepared 4 PSXRecomp static overlay inputs at 0x8006BDB8; "
        f"entry roots by resource ID: {counts} (total {sum(counts)})."
    )
    print(f"No runtime-observed PCs were invented. Output: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
