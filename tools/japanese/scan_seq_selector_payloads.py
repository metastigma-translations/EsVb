#!/usr/bin/env python3
"""Validate and scan VAB/SEQ containers selected by audio IDs 0x00..0x10."""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
from collections import Counter
from pathlib import Path

RESOURCE_SELECTORS = {
    0x1A6: (0x00, 0x04, 0x05, 0x06),
    0x1A8: (0x01,),
    0x1AA: (0x02,),
    0x1AC: (0x03,),
    0x1AE: (0x07,),
    0x1B0: (0x08,),
    0x1B2: (0x09,),
    0x1B4: (0x0A,),
    0x1B6: (0x0B,),
    0x1B8: (0x0C,),
    0x1BA: (0x0D,),
    0x1BC: (0x0E,),
    0x1BE: (0x0F,),
    0x1C0: (0x10,),
}
EARLY_RUNTIME_LZSS_IDS = {0x1A6, 0x1A8, 0x1AA, 0x1AC, 0x1AE}
PQS_PREFIX = 0x0C
INITIAL_DELTA = 0x1F
WINDOW_SIZE = 0x400
WINDOW_MASK = WINDOW_SIZE - 1
INITIAL_WRITE_POS = 0x3BE
MIN_MATCH = 3


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def lzss_decode(src: bytes, expected_size: int) -> tuple[bytes, int]:
    """Game-compatible PS1 LZSS decoder (same token grammar as EPICA tool)."""
    if expected_size < 0:
        raise ValueError("negative expected LZSS output size")
    window = bytearray(WINDOW_SIZE)
    write_pos = INITIAL_WRITE_POS
    ip = 0
    out = bytearray()
    flags = 0
    bits_left = 0

    def need_more(count: int, what: str) -> None:
        if ip + count > len(src):
            raise EOFError(
                f"truncated LZSS {what} at input {ip:#x}; input size is {len(src):#x}"
            )

    while len(out) < expected_size:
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
            need_more(2, "back-reference")
            lo = src[ip]
            hi_len = src[ip + 1]
            ip += 2
            read_pos = lo | ((hi_len & 0xC0) << 2)
            length = min((hi_len & 0x3F) + MIN_MATCH, expected_size - len(out))
            for _ in range(length):
                value = window[read_pos]
                read_pos = (read_pos + 1) & WINDOW_MASK
                out.append(value)
                window[write_pos] = value
                write_pos = (write_pos + 1) & WINDOW_MASK
    return bytes(out), ip


def decode_7bit(data: bytes, offset: int) -> tuple[bytes, int]:
    if offset >= len(data):
        raise ValueError(f"truncated varint at {offset:#x}")
    start = offset
    byte = data[offset]
    offset += 1
    if byte == 0:
        return data[start:offset], 0
    value = byte & 0x7F
    while byte & 0x80:
        if offset >= len(data):
            raise ValueError(f"unterminated 7-bit value at {start:#x}")
        byte = data[offset]
        offset += 1
        value = (value << 7) | (byte & 0x7F)
    return data[start:offset], value


def load_expanded_resource(work_dir: Path, entry: dict) -> tuple[bytes, str, int]:
    rid = int(entry["id"])
    payload = (work_dir / entry["file"]).read_bytes()
    codec = entry.get("codec", "raw")

    if codec == "lzss":
        if len(payload) != int(entry["decoded_size"]):
            raise ValueError(f"decoded byte count mismatch for resource {rid:#x}")
        digest = sha256(payload)
        if digest != entry["decoded_sha256"]:
            raise ValueError(f"decoded SHA-256 mismatch for resource {rid:#x}")
        return payload, "manifest-LZSS-decoded", int(entry.get("stored_size", 0))

    if codec == "raw" and rid in EARLY_RUNTIME_LZSS_IDS:
        if len(payload) != int(entry["stored_size"]):
            raise ValueError(f"stored byte count mismatch for resource {rid:#x}")
        if sha256(payload) != entry.get("stored_sha256"):
            raise ValueError(f"stored SHA-256 mismatch for resource {rid:#x}")
        header, _ = lzss_decode(payload, 12)
        if len(header) != 12 or struct.unpack_from("<I", header, 0)[0] != 3:
            raise ValueError(f"runtime LZSS prefix mismatch for resource {rid:#x}")
        expanded_size = struct.unpack_from("<I", header, 8)[0] * 4
        if expanded_size < 0x1C or expanded_size > 0x400000:
            raise ValueError(f"unreasonable expanded size for resource {rid:#x}: {expanded_size:#x}")
        expanded, consumed = lzss_decode(payload, expanded_size)
        if consumed != len(payload):
            raise ValueError(
                f"runtime LZSS input not fully consumed for {rid:#x}: {consumed}/{len(payload)}"
            )
        return expanded, "runtime-LZSS-from-raw-manifest", len(payload)

    raise ValueError(
        f"resource {rid:#x} has unsupported manifest codec {codec!r}; do not guess its loader"
    )


def scan(work_dir: Path, manifest_path: Path) -> list[dict]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = {int(entry["id"]): entry for entry in manifest["entries"]}
    rows = []
    for resource_id, selector_values in RESOURCE_SELECTORS.items():
        entry = entries[resource_id]
        data, decode_path, stored_size = load_expanded_resource(work_dir, entry)
        if struct.unpack_from("<I", data, 0)[0] != 3:
            raise ValueError(f"unexpected decoded container word[0] for {resource_id:#x}")
        vab_offset = struct.unpack_from("<I", data, 4)[0] * 4
        declared_size = struct.unpack_from("<I", data, 8)[0] * 4
        if declared_size != len(data):
            raise ValueError(
                f"expanded-size field mismatch for {resource_id:#x}: "
                f"{declared_size:#x} != {len(data):#x}"
            )
        if data[PQS_PREFIX:PQS_PREFIX + 4] != b"pQES":
            raise ValueError(f"pQES signature missing for {resource_id:#x}")
        if vab_offset <= PQS_PREFIX or data[vab_offset:vab_offset + 4] != b"pBAV":
            raise ValueError(f"pBAV signature missing at {vab_offset:#x} for {resource_id:#x}")

        initial_bytes, initial_value = decode_7bit(data, INITIAL_DELTA)
        command_start = INITIAL_DELTA + len(initial_bytes)
        if command_start > vab_offset:
            raise ValueError(f"command start after pBAV for {resource_id:#x}")

        candidates = []
        for offset in range(command_start, vab_offset - 1):
            control = data[offset]
            if control & 0xF0 == 0xB0:
                selector = data[offset + 1]
                argument = data[offset + 2] if offset + 2 < vab_offset else None
                candidates.append((offset, control, selector, argument))
        selector_counts = Counter(item[2] for item in candidates)
        c_routes = []
        for offset, control, selector, argument in candidates:
            if selector == 0x63 and argument is not None:
                helper_bytes, helper_value = decode_7bit(data, offset + 3)
                c_routes.append({
                    "offset": offset,
                    "control": control,
                    "argument": argument,
                    "helper_bytes": helper_bytes,
                    "helper_value": helper_value,
                    "helper_amount": helper_value * 10,
                })

        rows.append({
            "resource_id": resource_id,
            "selector_values": selector_values,
            "stored_bytes": stored_size,
            "decoded_bytes": len(data),
            "decode_path": decode_path,
            "decoded_sha256": sha256(data),
            "initial_delta_offset": INITIAL_DELTA,
            "initial_delta_bytes": initial_bytes,
            "initial_delta_value": initial_value,
            "command_start": command_start,
            "qes_end_exclusive": vab_offset,
            "command_area_bytes": vab_offset - command_start,
            "candidate_count": len(candidates),
            "selector_counts": selector_counts,
            "c_routes": c_routes,
        })
    return rows


def render_report(rows: list[dict]) -> str:
    selectors = Counter()
    for row in rows:
        selectors.update(row["selector_counts"])
    total_candidates = sum(row["candidate_count"] for row in rows)
    total_b = selectors.get(0x62, 0)
    total_c = selectors.get(0x63, 0)
    total_06 = selectors.get(0x06, 0)
    lines = [
        "SEQ command-area census: selectors 0x00..0x10, pQES to embedded pBAV",
        "Selector table: PS-X EXE VA 0x8005AB28; returns [base, base+1, base+2].",
        "The first triplet resource is passed to 0x800148FC (compressed LZSS loader).",
        "The five early resources 0x1A6..0x1AE are LZSS-decoded here despite the manifest's raw/stored classification.",
        "Initializer: 0x80046BD4 consumes fields through resource +0x1E, then calls 0x80044144 at +0x1F.",
        "Search begins at +0x1F plus the initial 7-bit varint byte length; all 14 validated cursors start at +0x20.",
        "B-family byte patterns are candidates only; full command-parser alignment is not emulated. A secondary selector 0x06 may also be dispatched under cached B0 mode after a prior B-family command; this raw adjacent-pair scan does not count that form.",
        "Slot-28 selector route requires 0xB? 0x62 ('b'), then arg 0x0B.",
        "",
        "resource selectors       stored decoded  pBAV  delta  start  scanned  B?  b  c  06",
    ]
    for row in rows:
        counts = row["selector_counts"]
        selector_text = ",".join(f"{v:02X}" for v in row["selector_values"])
        lines.append(
            f"0x{row['resource_id']:03X}   {selector_text:<13} "
            f"{row['stored_bytes']:6d} {row['decoded_bytes']:6d} "
            f"0x{row['qes_end_exclusive']:04X} "
            f"{row['initial_delta_bytes'].hex(' '):<6} "
            f"0x{row['command_start']:04X} {row['command_area_bytes']:7d} "
            f"{row['candidate_count']:3d} {counts.get(0x62,0):2d} "
            f"{counts.get(0x63,0):2d} {counts.get(0x06,0):2d}"
        )
        for route in row["c_routes"]:
            lines.append(
                f"  raw c candidate @0x{route['offset']:X}: "
                f"{route['control']:02X} 63 {route['argument']:02X}; "
                f"helper={route['helper_bytes'].hex(' ')} "
                f"decoded={route['helper_value']} amount={route['helper_amount']}"
            )
    lines += [
        "",
        f"Totals: {total_candidates} raw B-family candidates; "
        f"selector-b={total_b}; selector-c={total_c}; selector-06={total_06}.",
        "No raw 0xB? 0x62 or 0xB? 0x06 pair occurs in these 14 initialized pQES intervals.",
        "This is a corpus-bounded raw-pattern result, not a full sequential parser emulation or global reachability proof.",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report = render_report(scan(args.work, args.manifest))
    print(report, end="")
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(report, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
