#!/usr/bin/env python3
"""Extract one ISO-9660 file from a PlayStation CUE/BIN without modifying the disc.

Supports MODE1/2048, MODE1/2352, MODE2/2048, MODE2/2352 and 2448-byte raw
sectors. ISO extents are resolved relative to the first data track's INDEX 01.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import struct
import sys
from dataclasses import dataclass
from pathlib import Path

SECTOR_DATA = 2048
EXPECTED_EPICA_SHA256 = "cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e"
EXPECTED_EPICA_SIZE = 46_120_960


@dataclass(frozen=True)
class Track:
    path: Path
    mode: str
    index01_frames: int


def _frames(value: str) -> int:
    m = re.fullmatch(r"(\d+):(\d{2}):(\d{2})", value.strip())
    if not m:
        raise ValueError(f"Invalid CUE time: {value}")
    mm, ss, ff = map(int, m.groups())
    if ss >= 60 or ff >= 75:
        raise ValueError(f"Invalid CUE time: {value}")
    return (mm * 60 + ss) * 75 + ff


def parse_cue(cue: Path) -> Track:
    # abspath normalizes the caller's path without resolving a CUE symlink.
    # The CUE and its BIN links are intentionally colocated beside the BATs;
    # resolving the CUE itself would jump back to the archive workstation.
    cue = Path(os.path.abspath(os.fspath(cue)))
    current_file: Path | None = None
    tracks: list[Track] = []
    current_mode: str | None = None
    current_index: int | None = None
    current_track_file: Path | None = None
    for raw in cue.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        line = raw.strip()
        m = re.match(r'^FILE\s+(?:"([^"]+)"|(\S+))\s+(\S+)', line, re.I)
        if m:
            name = m.group(1) or m.group(2)
            named = Path(name)
            if named.is_absolute():
                # Older CUEs can retain an absolute FILE path from the source
                # workstation. Prefer a same-named sibling link supplied beside
                # this CUE; otherwise retain the explicit absolute target.
                sibling = cue.parent / named.name
                current_file = sibling if sibling.is_file() else named
            else:
                current_file = cue.parent / named
            if not current_file.is_file():
                raise FileNotFoundError(f"CUE FILE track is missing (including sibling link): {current_file}")
            continue
        m = re.match(r"^TRACK\s+\d+\s+(\S+)", line, re.I)
        if m:
            if current_mode and current_track_file and current_index is not None:
                tracks.append(Track(current_track_file, current_mode.upper(), current_index))
            if current_file is None:
                raise ValueError("CUE TRACK appears before FILE")
            current_mode = m.group(1).upper()
            current_track_file = current_file
            current_index = None
            continue
        m = re.match(r"^INDEX\s+01\s+(\d+:\d{2}:\d{2})", line, re.I)
        if m and current_mode and current_track_file:
            current_index = _frames(m.group(1))
    if current_mode and current_track_file and current_index is not None:
        tracks.append(Track(current_track_file, current_mode, current_index))
    for t in tracks:
        if t.mode.startswith("MODE1/") or t.mode.startswith("MODE2/"):
            if t.mode not in ("MODE1/2048", "MODE1/2352", "MODE2/2048", "MODE2/2352"):
                raise ValueError(f"Unsupported data-track mode {t.mode}; expected MODE1/2048, MODE1/2352, MODE2/2048 or MODE2/2352")
            return t
    raise ValueError("No MODE1 or MODE2 data track with INDEX 01 found in CUE")


class SectorReader:
    def __init__(self, track: Track):
        self.track = track
        self.f = track.path.open("rb")
        size = track.path.stat().st_size
        if track.mode.endswith("/2048"):
            self.stride = 2048
            self.user_offset = 0
        else:
            # Some rips include 96 subchannel bytes (2448 stride) even when
            # the CUE declares the 2352-byte main-channel sector.
            if size % 2448 == 0 and size % 2352 != 0:
                self.stride = 2448
            elif size % 2352 == 0:
                self.stride = 2352
            else:
                raise ValueError(f"Data track size is not divisible by 2352 or 2448: {size}")
            self.user_offset = 16 if track.mode.startswith("MODE1/") else 24
        self.track_start = track.index01_frames * self.stride
        if self.track_start >= size:
            raise ValueError("CUE INDEX 01 points beyond the data track file")

    def close(self) -> None:
        self.f.close()

    def sector(self, lba: int) -> bytes:
        if lba < 0:
            raise ValueError("Negative ISO LBA")
        self.f.seek(self.track_start + lba * self.stride)
        raw = self.f.read(self.stride)
        if len(raw) != self.stride:
            raise ValueError(f"Disc image ended while reading LBA {lba}")
        if self.stride == 2048:
            return raw
        main = raw[:2352]
        if main[15] != (1 if self.track.mode.startswith("MODE1/") else 2):
            raise ValueError(f"Unexpected CD sector mode at LBA {lba}: {main[15]}")
        if self.track.mode.startswith("MODE2/"):
            # ISO payload sectors should be Form 1 (2048-byte user data).
            if main[18] & 0x20:
                raise ValueError(f"Mode 2 Form 2 sector encountered in ISO metadata at LBA {lba}")
            if main[16:20] != main[20:24]:
                raise ValueError(f"Mode 2 subheader copies differ at LBA {lba}")
        return main[self.user_offset:self.user_offset + SECTOR_DATA]

    def read_extent(self, lba: int, size: int) -> bytes:
        chunks: list[bytes] = []
        remain = size
        while remain:
            block = self.sector(lba)
            take = min(remain, SECTOR_DATA)
            chunks.append(block[:take])
            remain -= take
            lba += 1
        return b"".join(chunks)


def _pvd(reader: SectorReader) -> tuple[int, int]:
    for lba in range(16, 48):
        block = reader.sector(lba)
        if block[1:6] != b"CD001" or block[6] != 1:
            continue
        if block[0] == 255:
            break
        if block[0] == 1:
            root = block[156:190]
            if len(root) < 34:
                break
            return struct.unpack_from("<I", root, 2)[0] + root[1], struct.unpack_from("<I", root, 10)[0]
    raise ValueError("Primary Volume Descriptor not found at ISO sector 16..47")


def _directory_entries(reader: SectorReader, lba: int, size: int):
    data = reader.read_extent(lba, size)
    pos = 0
    while pos < len(data):
        rec_len = data[pos]
        if rec_len == 0:
            pos = ((pos // SECTOR_DATA) + 1) * SECTOR_DATA
            continue
        if rec_len < 34 or pos + rec_len > len(data):
            break
        rec = data[pos:pos + rec_len]
        ext_attr = rec[1]
        extent = struct.unpack_from("<I", rec, 2)[0] + ext_attr
        data_len = struct.unpack_from("<I", rec, 10)[0]
        flags = rec[25]
        unit = rec[26]
        gap = rec[27]
        name_len = rec[32]
        name_bytes = rec[33:33 + name_len]
        if name_bytes not in (b"\x00", b"\x01"):
            try:
                name = name_bytes.decode("ascii", errors="strict")
            except UnicodeDecodeError:
                name = name_bytes.decode("ascii", errors="replace")
            name = name.split(";", 1)[0].rstrip(".")
            yield name, extent, data_len, bool(flags & 0x02), bool(flags & 0x80), unit, gap
        pos += rec_len


def find_file(reader: SectorReader, wanted: str) -> tuple[list[tuple[int, int]], str]:
    root_lba, root_size = _pvd(reader)
    pending = [(root_lba, root_size, "")]
    seen: set[tuple[int, int]] = set()
    target = wanted.casefold()
    while pending:
        dir_lba, dir_size, prefix = pending.pop()
        key = (dir_lba, dir_size)
        if key in seen:
            continue
        seen.add(key)
        entries = list(_directory_entries(reader, dir_lba, dir_size))
        i = 0
        while i < len(entries):
            name, extent, size, is_dir, multi, unit, gap = entries[i]
            path = f"{prefix}/{name}" if prefix else name
            if is_dir:
                pending.append((extent, size, path))
            else:
                if unit or gap:
                    raise ValueError(f"Interleaved ISO file is unsupported: {path}")
                pieces = [(extent, size)]
                # ISO multi-extent sequence: consecutive records with same name.
                while multi:
                    if i + 1 >= len(entries) or entries[i + 1][0].casefold() != name.casefold():
                        raise ValueError(f"Incomplete ISO multi-extent sequence: {path}")
                    i += 1
                    n2, e2, s2, d2, multi, u2, g2 = entries[i]
                    if d2 or u2 or g2:
                        raise ValueError(f"Invalid multi-extent file sequence: {path}")
                    pieces.append((e2, s2))
                if name.casefold() == target:
                    return pieces, path
            i += 1
    raise FileNotFoundError(f"{wanted} was not found in the ISO-9660 data track")


def extract(cue: Path, filename: str, output: Path, expected_sha: str | None) -> None:
    track = parse_cue(cue)
    reader = SectorReader(track)
    try:
        extents, path = find_file(reader, filename)
        size = sum(extent_size for _lba, extent_size in extents)
        if size <= 0:
            raise ValueError(f"ISO file is empty: {path}")
        output.parent.mkdir(parents=True, exist_ok=True)
        tmp = output.with_suffix(output.suffix + ".tmp")
        h = hashlib.sha256()
        with tmp.open("wb") as f:
            chunk_sectors = 128
            for lba, extent_size in extents:
                remain = extent_size
                pos = lba
                while remain:
                    count = min(chunk_sectors, (remain + SECTOR_DATA - 1) // SECTOR_DATA)
                    data = b"".join(reader.sector(pos + x) for x in range(count))
                    block = data[:remain]
                    f.write(block)
                    h.update(block)
                    remain -= len(block)
                    pos += count
        digest = h.hexdigest()
        if expected_sha and digest.lower() != expected_sha.lower():
            tmp.unlink(missing_ok=True)
            raise ValueError(f"SHA-256 mismatch for {path}: expected {expected_sha}, got {digest}")
        if filename.casefold() == "epica.bin" and size != EXPECTED_EPICA_SIZE:
            tmp.unlink(missing_ok=True)
            raise ValueError(f"EPICA.BIN size mismatch: expected {EXPECTED_EPICA_SIZE}, got {size}")
        tmp.replace(output)
        print(f"Extracted {path}: {size:,} bytes, SHA-256 {digest}")
        print(f"Output: {output.resolve()}")
    finally:
        reader.close()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cue", required=True, type=Path)
    ap.add_argument("--file", default="EPICA.BIN")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--sha256", default="",
                    help="expected SHA-256; set empty to disable")
    args = ap.parse_args()
    try:
        extract(args.cue, args.file, args.out, args.sha256.strip() or None)
    except (OSError, ValueError, struct.error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())