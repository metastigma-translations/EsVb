#!/usr/bin/env python3
"""Audit paired EPICA FaceNN packs and their 68-entry selector maps."""
from __future__ import annotations
import argparse, csv, hashlib, json, struct, sys
from collections import Counter
from pathlib import Path
EXPECTED = "cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e"
FIRST_FACE, FIRST_MAP, COUNT = 215, 357, 50
FACE_MAGIC, SELECTORS, TABLE_BYTES, DIRECTORY = 0x00078005, 68, 0x88, 0x1800
class AuditError(ValueError): pass
def sha256(data: bytes) -> str: return hashlib.sha256(data).hexdigest()
def resource(data: bytes, rid: int) -> bytes:
    if len(data) < DIRECTORY or not 0 <= rid < DIRECTORY // 8: raise AuditError(f'bad resource id {rid}')
    off, size = struct.unpack_from('<II', data, rid * 8)
    if off < DIRECTORY or size == 0 or off + size > len(data): raise AuditError(f'resource {rid}: bad bounds')
    return data[off:off + size]
def face_blocks(data: bytes, label: str) -> list[dict]:
    if len(data) < 0x50: raise AuditError(f'{label}: truncated Face pack')
    offsets = list(struct.unpack_from('<8H', data, 0))
    if offsets[:2] != [0x10, 0x50] or offsets[-1] != len(data) or offsets != sorted(offsets): raise AuditError(f'{label}: invalid offset envelope')
    out = []
    for slot in range(6):
        start, end = offsets[slot + 1], offsets[slot + 2]
        if end - start < 8 or struct.unpack_from('<I', data, start)[0] != FACE_MAGIC: raise AuditError(f'{label}: invalid slot {slot}')
        out.append({'slot': slot, 'start': start, 'end': end, 'size': end - start})
    return out
def selector_map(data: bytes, label: str) -> tuple[list[int], list[int]]:
    if len(data) < TABLE_BYTES: raise AuditError(f'{label}: short selector resource')
    offsets = [int.from_bytes(data[i*2:i*2+2], 'big') for i in range(SELECTORS)]
    if offsets[0] != TABLE_BYTES or offsets != sorted(offsets): raise AuditError(f'{label}: invalid BE16 offset table')
    if any(x < TABLE_BYTES or x >= len(data) for x in offsets): raise AuditError(f'{label}: selector offset out of range')
    slots = [data[x] for x in offsets]
    if any(x > 5 for x in slots): raise AuditError(f'{label}: frame slot outside 0..5')
    return offsets, slots
def audit(data: bytes) -> dict:
    digest = sha256(data)
    if digest != EXPECTED: raise AuditError(f'EPICA SHA-256 mismatch: {digest}')
    rows, totals = [], Counter()
    for face in range(COUNT):
        rid, mid = FIRST_FACE + face, FIRST_MAP + face
        f, m = resource(data, rid), resource(data, mid)
        blocks = face_blocks(f, f'Face{face:02d}')
        offsets, slots = selector_map(m, f'Face{face:02d} selector map')
        counts = Counter(slots); totals.update(counts)
        rows.append({'face_index': face, 'face_resource_id': rid, 'selector_resource_id': mid, 'face_resource_size': len(f), 'selector_resource_size': len(m), 'face_sha256': sha256(f), 'selector_sha256': sha256(m), 'selector_offsets_be16': offsets, 'selector_to_frame_slot': slots, 'slot_counts': {str(i): counts[i] for i in range(6)}, 'face_frame_blocks': blocks})
    return {'source_sha256': digest, 'face_resource_range': [FIRST_FACE, FIRST_FACE+COUNT-1], 'selector_resource_range': [FIRST_MAP, FIRST_MAP+COUNT-1], 'paired_face_count': len(rows), 'logical_selectors_per_face': SELECTORS, 'total_selector_entries': COUNT*SELECTORS, 'global_frame_slot_counts': {str(i): totals[i] for i in range(6)}, 'records': rows}
def self_test() -> None:
    data = bytearray(TABLE_BYTES + SELECTORS); expected = [i % 6 for i in range(SELECTORS)]
    for i, slot in enumerate(expected): data[i*2:i*2+2] = (TABLE_BYTES+i).to_bytes(2,'big'); data[TABLE_BYTES+i] = slot
    offsets, slots = selector_map(bytes(data), 'synthetic')
    if offsets[0] != 0x88 or slots != expected: raise AssertionError('synthetic selector map failed')
    print('Self-test: PASS (68 BE16 offsets, bounds, and slot IDs 0..5)')
def write_csv(path: Path, result: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f); w.writerow(['face_index','face_resource_id','selector_resource_id','logical_selector','descriptor_offset','frame_slot'])
        for row in result['records']:
            for i, (off, slot) in enumerate(zip(row['selector_offsets_be16'], row['selector_to_frame_slot'])): w.writerow([row['face_index'],row['face_resource_id'],row['selector_resource_id'],i,off,slot])
def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('epica', type=Path, nargs='?'); p.add_argument('--json-out', type=Path); p.add_argument('--csv-out', type=Path); p.add_argument('--self-test', action='store_true'); a = p.parse_args(argv)
    try:
        if a.self_test: self_test()
        if a.epica is None:
            if a.self_test: return 0
            p.error('epica is required unless --self-test is used')
        r = audit(a.epica.read_bytes())
        if a.json_out: a.json_out.parent.mkdir(parents=True, exist_ok=True); a.json_out.write_text(json.dumps(r, indent=2)+'\n', encoding='utf-8')
        if a.csv_out: write_csv(a.csv_out, r)
        print(f"EPICA SHA-256: {r['source_sha256']}"); print(f"Paired Face/selector resources: {r['paired_face_count']}"); print(f"Logical selectors per Face: {r['logical_selectors_per_face']}"); print(f"Selector entries audited: {r['total_selector_entries']}"); print('Frame-slot totals: ' + ', '.join(f'{k}={v}' for k,v in r['global_frame_slot_counts'].items())); return 0
    except (OSError, AuditError, struct.error) as e: print(f'Face selector audit: ERROR: {e}', file=sys.stderr); return 2
if __name__ == '__main__': raise SystemExit(main())