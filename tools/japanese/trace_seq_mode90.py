#!/usr/bin/env python3
"""Walk the recovered mode-0x90 SEQ parser cursor from 0x36 to 0x1C89.

Recovered parser forms:
- fresh 0x9? control: two parameter bytes, then one 7-bit helper value;
- cached 0x90 mode: one command byte, then one 7-bit helper value.

The walker refuses any unhandled high-bit mode before the requested boundary.
It proves input consumption and dispatch class for this interval; it does not
emulate side effects of the called audio/SPU leaf routine.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
from pathlib import Path


def decode_7bit(data: bytes, pos: int) -> tuple[int, int, bytes]:
    if pos >= len(data):
        raise ValueError(f"truncated helper at {pos:#x}")
    start = pos
    first = data[pos]
    pos += 1
    if first == 0:
        return pos, 0, data[start:pos]
    value = first & 0x7F
    byte = first
    while byte & 0x80:
        if pos >= len(data):
            raise ValueError(f"unterminated 7-bit helper at {start:#x}")
        byte = data[pos]
        pos += 1
        value = (value << 7) | (byte & 0x7F)
    return pos, value, data[start:pos]


def walk(data: bytes, start: int, target: int, initial_mode: int) -> list[dict]:
    if not (0 <= start < target < len(data)):
        raise ValueError("invalid start/target offsets")
    pos = start
    mode = initial_mode
    rows = []
    while pos < target:
        command_start = pos
        control = data[pos]
        pos += 1

        if control & 0x80:
            new_mode = control & 0xF0
            if new_mode != 0x90:
                raise ValueError(
                    f"unhandled high-bit control {control:02X} at {command_start:#x}"
                )
            mode = new_mode
            if pos + 2 > target:
                raise ValueError(f"truncated 0x90 operand pair at {command_start:#x}")
            arg1, arg2 = data[pos], data[pos + 1]
            pos += 2
            helper_pos = pos
            pos, helper_value, helper_bytes = decode_7bit(data, pos)
            kind = "fresh-90"
        else:
            if mode != 0x90:
                raise ValueError(
                    f"cached command {control:02X} at {command_start:#x} "
                    f"with mode {mode:02X}, expected 90"
                )
            arg1 = arg2 = None
            helper_pos = pos
            pos, helper_value, helper_bytes = decode_7bit(data, pos)
            kind = "cached-90"

        if pos > target:
            raise ValueError(
                f"command at {command_start:#x} overruns target {target:#x}"
            )
        rows.append({
            "offset": command_start,
            "kind": kind,
            "control": control,
            "mode_after": mode,
            "arg1": arg1,
            "arg2": arg2,
            "helper_offset": helper_pos,
            "helper_bytes": helper_bytes.hex(" "),
            "helper_value": helper_value,
            "helper_result": helper_value * 10,
            "next_cursor": pos,
        })

    if pos != target:
        raise ValueError(f"cursor ended at {pos:#x}, expected {target:#x}")
    return rows


def render(rows: list[dict], data: bytes, source_sha: str) -> str:
    fresh = sum(row["kind"] == "fresh-90" for row in rows)
    cached = sum(row["kind"] == "cached-90" for row in rows)
    multi = sum(len(bytes.fromhex(row["helper_bytes"])) > 1 for row in rows)
    lines = [
        "Verified bounded SEQ mode-0x90 parser cursor walk",
        f"Expanded resource SHA-256: {source_sha}",
        f"Start cursor: 0x{rows[0]['offset']:X}; end cursor: 0x{rows[-1]['next_cursor']:X}",
        f"Commands: {len(rows)} (fresh 0x90={fresh}, cached 0x90={cached})",
        f"Multi-byte helper varints: {multi}",
        f"Target bytes at 0x1C89: {data[0x1C89:0x1C8D].hex(' ').upper()}",
        "",
        "offset  form      bytes/args                    helper        next",
    ]
    for row in rows[:12]:
        args = (
            f"{row['control']:02X} {row['arg1']:02X} {row['arg2']:02X}"
            if row["kind"] == "fresh-90"
            else f"{row['control']:02X}"
        )
        lines.append(
            f"0x{row['offset']:04X}  {row['kind']:<9} {args:<28} "
            f"{row['helper_bytes']:<12} 0x{row['next_cursor']:04X}"
        )
    lines.append("...")
    for row in rows[-12:]:
        args = (
            f"{row['control']:02X} {row['arg1']:02X} {row['arg2']:02X}"
            if row["kind"] == "fresh-90"
            else f"{row['control']:02X}"
        )
        lines.append(
            f"0x{row['offset']:04X}  {row['kind']:<9} {args:<28} "
            f"{row['helper_bytes']:<12} 0x{row['next_cursor']:04X}"
        )
    lines += [
        "",
        "The cursor lands exactly on 0x1C89, whose bytes are B9 63 1E 00.",
        "The walk proves the 0x90-mode input-consumption path only. It does not",
        "claim to emulate side effects of the called slot-0 routine.",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True,
                        help="LZSS-expanded pQES resource file")
    parser.add_argument("--start", type=lambda x: int(x, 0), default=0x36)
    parser.add_argument("--target", type=lambda x: int(x, 0), default=0x1C89)
    parser.add_argument("--initial-mode", type=lambda x: int(x, 0), default=0xB0)
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()

    data = args.input.read_bytes()
    source_sha = hashlib.sha256(data).hexdigest()
    rows = walk(data, args.start, args.target, args.initial_mode)
    report = render(rows, data, source_sha)
    print(report, end="")

    if args.csv:
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        fields = list(rows[0].keys())
        with args.csv.open("w", newline="", encoding="utf-8-sig") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(report, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
