#!/usr/bin/env python3
"""Validate and sequentially scan selector-table entries 0x11..0x1F.

Resources 0x1C2..0x1DA are marked raw by the generic EPICA manifest, but
the runtime lookup caller sends triplet[0] through compressed loader
0x800148FC. This tool verifies stored hashes, expands them with the verified
game LZSS decoder, validates pQES/pBAV boundaries, and reuses the established
sequential parser walker.

Resources 0x1DC/0x1DD are already expanded by the manifest. They have pQES
prefixes but no pBAV at the declared VAB offset (and no pBAV signature
anywhere), so they are reported separately and excluded from the pQES/pBAV
parser corpus.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from scan_seq_selector_payloads import lzss_decode
from scan_seq_counter_producers import walk_stream

SELECTOR_RESOURCES = {
    0x11: 0x1C2,
    0x12: 0x1C4,
    0x13: 0x1C6,
    0x14: 0x1C8,
    0x15: 0x1CA,
    0x16: 0x1CC,
    0x17: 0x1CE,
    0x18: 0x1D0,
    0x19: 0x1D2,
    0x1A: 0x1D4,
    0x1B: 0x1D6,
    0x1C: 0x1D8,
    0x1D: 0x1DA,
    0x1E: 0x1DC,
    0x1F: 0x1DD,
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_tail_resource(work: Path, entry: dict) -> tuple[bytes, int, str]:
    rid = int(entry["id"])
    payload = (work / entry["file"]).read_bytes()
    stored_size = int(entry["stored_size"])

    if entry.get("codec") == "lzss":
        # EPICA_work stores expanded output for codec=lzss. stored_* refers
        # to the original EPICA bytes, not this already-expanded file.
        expected = int(entry["decoded_size"])
        if len(payload) != expected or sha256(payload) != entry["decoded_sha256"]:
            raise ValueError(f"{rid:#x}: manifest LZSS-expanded bytes fail integrity")
        return payload, stored_size, "manifest-decoded-LZSS"

    if len(payload) != stored_size:
        raise ValueError(f"{rid:#x}: stored size {len(payload)} != manifest {stored_size}")
    if sha256(payload) != entry["stored_sha256"]:
        raise ValueError(f"{rid:#x}: stored SHA-256 mismatch")

    # Runtime lookup triplet[0] goes through compressed loader 0x800148FC.
    prefix, _ = lzss_decode(payload, 12)
    if len(prefix) != 12 or struct.unpack_from("<I", prefix, 0)[0] != 3:
        raise ValueError(f"{rid:#x}: compressed prefix is not u32x4 kind 3")
    expanded_size = struct.unpack_from("<I", prefix, 8)[0] * 4
    data, consumed = lzss_decode(payload, expanded_size)
    if consumed != len(payload):
        raise ValueError(f"{rid:#x}: LZSS consumed {consumed}/{len(payload)} bytes")
    if len(data) != expanded_size:
        raise ValueError(f"{rid:#x}: decoded size does not match header")
    return data, consumed, "runtime-LZSS-from-raw-manifest"


def inspect_container(data: bytes, rid: int) -> dict:
    if len(data) < 0x20:
        raise ValueError(f"{rid:#x}: container shorter than 0x20 bytes")
    declared_vab = struct.unpack_from("<I", data, 4)[0] * 4
    declared_size = struct.unpack_from("<I", data, 8)[0] * 4
    pBAV_offsets = [
        i for i in range(len(data) - 3) if data[i:i + 4] == b"pBAV"
    ]
    return {
        "pQES": data[0x0C:0x10] == b"pQES",
        "pBAV_at_declared": (
            declared_vab + 4 <= len(data)
            and data[declared_vab:declared_vab + 4] == b"pBAV"
        ),
        "declared_vab": declared_vab,
        "declared_vab_bytes": data[declared_vab:declared_vab + 4],
        "declared_size_matches": declared_size == len(data),
        "initializer_byte_11": data[0x11],
        "initial_helper": data[0x1F],
        "pBAV_offsets": pBAV_offsets,
    }


def render(results: list[dict], special: list[dict]) -> str:
    totals = {
        "stored": 0, "decoded": 0, "items": 0, "c14": 0, "c1e": 0,
        "b06": 0, "d": 0, "e": 0, "co": 0, "raw": 0, "exec_c": 0,
        "false": 0,
    }
    false_pairs: list[tuple[int, int]] = []
    lines = [
        "Selector table tail — 0x11..0x1F",
        "Source table: PS-X EXE VA 0x8005AB28 (file offset 0x4B328), 32 LE halfwords.",
        "The first item of a lookup triplet is passed to compressed loader 0x800148FC.",
        "The 55-row caller table at VA 0x80057DAC (file offset 0x485AC), stride 0x1C, uses only 0x08..0x10.",
        "Selectors 0x11..0x1F are table entries; the current static direct callers do not prove them dynamically reached.",
        "",
        "selector base  pQES pBAV stored decoded consumed items c/14 c/1E B0/06 d e c-other rawB63 execC falseB63 terminal decoded-SHA256",
    ]
    for r in results:
        sec = r["secondary"]
        c14 = sum(x["selector"] == 0x63 and x["argument"] == 0x14 for x in sec)
        c1e = sum(x["selector"] == 0x63 and x["argument"] == 0x1E for x in sec)
        b06 = sum(x["selector"] == 0x06 for x in sec)
        d = sum(x["selector"] == 0x64 for x in sec)
        e = sum(x["selector"] == 0x65 for x in sec)
        co = sum(
            x["selector"] == 0x63 and x["argument"] not in (0x14, 0x1E)
            for x in sec
        )
        raw_count = len(r["raw_b63_candidates"])
        exec_c = len(r["parser_c_offsets"])
        false_count = len(r["raw_b63_unexecuted"])
        t = r["terminal"]
        term = f"{t['kind']}@0x{t['offset']:X}"
        lines.append(
            f"0x{r['selector']:02X} 0x{r['resource_id']:03X} yes yes "
            f"{r['stored']:6d} {r['decoded']:7d} {r['consumed']:7d} "
            f"{len(r['commands']):5d} {c14:4d} {c1e:4d} {b06:5d} "
            f"{d:1d} {e:1d} {co:7d} {raw_count:6d} {exec_c:5d} "
            f"{false_count:8d} {term} {r['decoded_sha256']}"
        )
        for key, value in (
            ("stored", r["stored"]), ("decoded", r["decoded"]),
            ("items", len(r["commands"])), ("c14", c14),
            ("c1e", c1e), ("b06", b06), ("d", d), ("e", e),
            ("co", co), ("raw", raw_count), ("exec_c", exec_c),
            ("false", false_count),
        ):
            totals[key] += value
        false_pairs.extend(
            (r["resource_id"], offset) for offset in r["raw_b63_unexecuted"]
        )

    lines += [
        "",
        "Totals across 13 valid pQES/pBAV containers:",
        f"  stored={totals['stored']}, decoded={totals['decoded']}, parser items={totals['items']}.",
        f"  c/14={totals['c14']}, c/1E={totals['c1e']}, cached-B0/06={totals['b06']},",
        f"  d={totals['d']}, e={totals['e']}, c-other={totals['co']}.",
        f"  raw B?63={totals['raw']}, parser-dispatched c={totals['exec_c']}, unexecuted raw B?63={totals['false']}.",
        "",
        "False raw B?63 pairs, consumed within cached-0x90 helper/command bytes:",
    ]
    for rid, offset in false_pairs:
        lines.append(f"  0x{rid:03X} @0x{offset:X}")

    lines += [
        "",
        "Selector entries 0x1E and 0x1F — pQES prefix exists, but declared VAB offset is not a pBAV header:",
    ]
    for r in special:
        lines.append(
            f"  selector 0x{r['selector']:02X} base 0x{r['resource']:03X}: "
            f"stored={r['stored']} decoded={r['decoded']} SHA256={r['sha256']}; "
            f"pQES={r['pQES']} declared_offset=0x{r['vab_offset']:X} "
            f"bytes={r['vab_bytes'].hex(' ').upper()} pBAV_offsets={r['pBAV_offsets']}"
        )
    lines += [
        "  These two decoded resources are excluded from the pQES/pBAV parser census.",
        "  EXE fixed loads: resource 0x1DC at 0x80018630 into $23+0x8C3B4;",
        "  resource 0x1DD at 0x80018644 into $23+0x913B4. Their role is not assigned.",
        "",
        "Evidence boundary: absence of 0x11..0x1F in the 55-row dynamic caller table is a static corpus fact,",
        "not proof that no indirect or generated runtime selector can ever reach these lookup entries.",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--manifest", type=Path, required=True)
    ap.add_argument("--report", type=Path)
    ap.add_argument("--csv", type=Path)
    args = ap.parse_args()

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    entries = {int(x["id"]): x for x in manifest["entries"]}
    results, special = [], []

    for selector, rid in SELECTOR_RESOURCES.items():
        entry = entries[rid]
        data, consumed, decode_path = load_tail_resource(args.work, entry)
        info = inspect_container(data, rid)
        if not info["pQES"] or not info["declared_size_matches"]:
            raise ValueError(f"selector {selector:#x}/resource {rid:#x}: invalid container prefix")

        if selector <= 0x1D:
            if not info["pBAV_at_declared"] or info["initializer_byte_11"] != 0:
                raise ValueError(
                    f"selector {selector:#x}/resource {rid:#x}: expected pQES/pBAV parser variant"
                )
            parsed = walk_stream(data, rid)
            parsed.update({
                "selector": selector,
                "stored": int(entry["stored_size"]),
                "decoded": len(data),
                "consumed": consumed,
                "decode_path": decode_path,
            })
            results.append(parsed)
        else:
            special.append({
                "selector": selector,
                "resource": rid,
                "stored": int(entry["stored_size"]),
                "decoded": len(data),
                "sha256": sha256(data),
                "pQES": info["pQES"],
                "vab_offset": info["declared_vab"],
                "vab_bytes": info["declared_vab_bytes"],
                "pBAV_offsets": info["pBAV_offsets"],
            })

    report = render(results, special)
    print(report, end="")
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(report, encoding="utf-8")
    if args.csv:
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        with args.csv.open("w", newline="", encoding="utf-8-sig") as stream:
            writer = csv.writer(stream)
            writer.writerow([
                "selector", "resource", "offset", "form", "secondary_selector",
                "argument", "helper_bytes", "next_cursor",
            ])
            for r in results:
                for x in r["secondary"]:
                    writer.writerow([
                        f"0x{r['selector']:02X}", f"0x{r['resource_id']:03X}",
                        f"0x{x['offset']:X}", x["form"],
                        f"0x{x['selector']:02X}", f"0x{x['argument']:02X}",
                        x["helper_bytes"], f"0x{x['next_cursor']:X}",
                    ])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
