#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lossless PNG export/import for the original EPICA full-width digit glyphs.

ID005/SCSFONT stores 12x13 one-bit glyphs; ID006/W_FONT stores 15x13.
Only full-width digits that are actually mapped by each bank are exported:
ID005: 0..9; ID006: 0..2. Import changes only those glyph bitmap records.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import struct
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

GLYPH_START = 0x3818
RECORD_SIZE = 26
LOOKUP_START = 0x18
FULLWIDTH_DIGIT_LOOKUP_START = 203  # CP932 824F..8258 => indices 203..212

ID5_OLD_HEADER = (0x18, 0x3818, 0xCD64, 0xCE7C, 0xD27C, 0xE6B4)
ID5_RU_HEADER = (0x18, 0x3818, 0xD418, 0xD708, 0xDB08, 0xEF40)
ID6_HEADER = (0x18, 0x3818, 0x6FF4, 0x6FF4, 0x6FF4, 0x6FF4)

BANKS: dict[int, dict[str, Any]] = {
    5: {
        "name": "SCSFONT",
        "width": 12,
        "height": 13,
        "glyph_ids": tuple(range(49, 59)),
        "allowed_headers": (ID5_OLD_HEADER, ID5_RU_HEADER),
        "description": "Основной шрифтовой банк SCSFONT",
    },
    6: {
        "name": "W_FONT",
        "width": 15,
        "height": 13,
        "glyph_ids": (19, 20, 21),
        "allowed_headers": (ID6_HEADER,),
        "description": "Второй шрифтовой банк W_FONT",
    },
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def resource_path(workdir: Path, rid: int) -> Path:
    path = workdir / "resources" / f"{rid:04d}.bin"
    if not path.is_file():
        raise FileNotFoundError(f"Не найден шрифтовой ресурс ID{rid:03d}: {path}")
    return path


def validate_bank(data: bytes, rid: int) -> tuple[dict[str, Any], int]:
    spec = BANKS[rid]
    if len(data) < 0x18:
        raise ValueError(f"ID{rid:03d}: ресурс слишком короткий.")
    header = struct.unpack_from("<6I", data, 0)
    if header not in spec["allowed_headers"]:
        raise ValueError(
            f"ID{rid:03d}: неизвестный заголовок шрифта {tuple(hex(x) for x in header)}. "
            "Импорт остановлен, чтобы не записать байты в неизвестную структуру."
        )
    if header[0] != LOOKUP_START or header[1] != GLYPH_START:
        raise ValueError(f"ID{rid:03d}: неожиданные смещения lookup/glyph table.")
    if len(data) != header[5]:
        raise ValueError(f"ID{rid:03d}: размер файла {len(data)} не совпадает с размером из заголовка {header[5]}.")
    glyph_end = header[2]
    if glyph_end < GLYPH_START or (glyph_end - GLYPH_START) % RECORD_SIZE:
        raise ValueError(f"ID{rid:03d}: граница таблицы глифов не кратна размеру записи.")
    glyph_count = (glyph_end - GLYPH_START) // RECORD_SIZE
    if glyph_end > len(data):
        raise ValueError(f"ID{rid:03d}: таблица глифов выходит за конец ресурса.")
    for gid in spec["glyph_ids"]:
        if gid >= glyph_count:
            raise ValueError(f"ID{rid:03d}: GID {gid} отсутствует в таблице глифов.")
    lookup_count = (GLYPH_START - LOOKUP_START) // 2
    if lookup_count <= FULLWIDTH_DIGIT_LOOKUP_START + 9:
        raise ValueError(f"ID{rid:03d}: таблица CP932 lookup слишком короткая.")
    for digit, gid in enumerate(spec["glyph_ids"]):
        lookup_index = FULLWIDTH_DIGIT_LOOKUP_START + digit
        actual = struct.unpack_from("<H", data, LOOKUP_START + lookup_index * 2)[0]
        if actual != gid:
            raise ValueError(
                f"ID{rid:03d}: CP932 full-width digit {digit} at lookup {lookup_index} "
                f"points to GID {actual}, expected GID {gid}."
            )
    # Verify the exact row packing assumptions for each selected glyph.
    width_mask = (1 << int(spec["width"])) - 1
    for gid in spec["glyph_ids"]:
        off = GLYPH_START + gid * RECORD_SIZE
        rows = struct.unpack_from("<13H", data, off)
        if any(row & ~width_mask for row in rows):
            raise ValueError(f"ID{rid:03d} GID {gid}: строка содержит биты вне ширины {spec['width']} px.")
    return spec, glyph_count


def decode_record(record: bytes, width: int) -> list[list[bool]]:
    if len(record) != RECORD_SIZE:
        raise ValueError(f"Ожидалась запись глифа размером {RECORD_SIZE} байт, получено {len(record)}.")
    rows = struct.unpack("<13H", record)
    mask = (1 << width) - 1
    pixels: list[list[bool]] = []
    for row in rows:
        if row & ~mask:
            raise ValueError(f"В записи глифа есть биты за пределами ширины {width}px.")
        pixels.append([bool(row & (1 << x)) for x in range(width)])
    return pixels


def encode_record(pixels: list[list[bool]], width: int) -> bytes:
    if len(pixels) != 13 or any(len(row) != width for row in pixels):
        raise ValueError(f"Ожидалась сетка {width}x13.")
    words: list[int] = []
    for row in pixels:
        word = 0
        for x, ink in enumerate(row):
            if ink:
                word |= 1 << x
        words.append(word)
    record = struct.pack("<13H", *words)
    if decode_record(record, width) != pixels:
        raise AssertionError("Глиф не прошёл внутреннюю проверку PNG-битовой упаковки.")
    return record


def png_from_record(record: bytes, width: int) -> Image.Image:
    pixels = decode_record(record, width)
    image = Image.new("RGBA", (width, 13), (0, 0, 0, 0))
    rgba = image.load()
    for y, row in enumerate(pixels):
        for x, ink in enumerate(row):
            if ink:
                rgba[x, y] = (255, 255, 255, 255)
    return image


def record_from_png(path: Path, width: int) -> bytes:
    with Image.open(path) as source:
        source.load()
        if source.size != (width, 13):
            raise ValueError(f"{path}: ожидается PNG {width}x13, получено {source.width}x{source.height}.")
        if "A" not in source.getbands() and "transparency" not in source.info:
            raise ValueError(f"{path}: PNG потерял прозрачный фон. Сохрани файл с alpha-каналом.")
        image = source.convert("RGBA")
        alpha = image.getchannel("A")
        alpha_values = set(alpha.tobytes())
        if not alpha_values.issubset({0, 255}):
            raise ValueError(f"{path}: обнаружена полупрозрачность. Нужны только полностью прозрачные/непрозрачные пиксели.")
        if alpha_values != {0, 255}:
            raise ValueError(f"{path}: требуется сохранить и прозрачный фон, и непрозрачные штрихи.")
        pixels = [[alpha.getpixel((x, y)) == 255 for x in range(width)] for y in range(13)]
    if not any(any(row) for row in pixels):
        raise ValueError(f"{path}: цифра полностью пустая; импорт отклонён.")
    return encode_record(pixels, width)


def cp932_index_for_fullwidth_digit(digit: int) -> tuple[str, str, int]:
    char = chr(0xFF10 + digit)
    encoded = char.encode("cp932")
    if len(encoded) != 2 or encoded[0] != 0x82:
        raise AssertionError(f"Unexpected CP932 encoding for {char!r}: {encoded.hex()}")
    lead, trail = encoded
    index = (lead - 0x81) * 188 + (trail - 0x40 - (1 if trail >= 0x80 else 0))
    expected = FULLWIDTH_DIGIT_LOOKUP_START + digit
    if index != expected:
        raise AssertionError(f"Unexpected CP932 lookup index for {char!r}: {index} != {expected}")
    return char, encoded.hex().upper(), index


def build_manifest(workdir: Path, export_root: Path) -> dict[str, Any]:
    manifest: dict[str, Any] = {
        "format": "EsVb EPICA font digit PNG set",
        "version": 1,
        "pixel_format": "RGBA PNG; opaque pixels are ink; transparent pixels are blank",
        "record_format": "13 little-endian uint16 rows; bit 0 is the leftmost pixel",
        "resources": {},
    }
    preview_items: dict[int, list[tuple[int, Image.Image, str]]] = {}
    for rid, spec in BANKS.items():
        raw = resource_path(workdir, rid).read_bytes()
        _, glyph_count = validate_bank(raw, rid)
        bank_dir = export_root / f"ID{rid:03d}_{spec['name']}"
        digit_dir = bank_dir / "digits"
        digit_dir.mkdir(parents=True, exist_ok=False)
        entries = []
        preview_items[rid] = []
        for digit, gid in enumerate(spec["glyph_ids"]):
            char, cp932_hex, lookup_index = cp932_index_for_fullwidth_digit(digit)
            offset = GLYPH_START + gid * RECORD_SIZE
            original_record = raw[offset:offset + RECORD_SIZE]
            file_name = f"digit_{digit}.png"
            png_path = digit_dir / file_name
            image = png_from_record(original_record, int(spec["width"]))
            image.save(png_path, format="PNG", optimize=False)
            # Reopen the emitted PNG and confirm exact glyph-record reconstruction.
            if record_from_png(png_path, int(spec["width"])) != original_record:
                raise AssertionError(f"PNG round-trip changed ID{rid:03d} GID {gid}.")
            entries.append({
                "digit": digit,
                "character": char,
                "cp932_hex": cp932_hex,
                "lookup_index": lookup_index,
                "glyph_id": gid,
                "png": f"ID{rid:03d}_{spec['name']}/digits/{file_name}",
                "width": int(spec["width"]),
                "height": 13,
                "source_record_sha256": sha256(original_record),
                "source_record_hex": original_record.hex(),
            })
            preview_items[rid].append((digit, image.copy(), f"{digit} / GID {gid}"))
        manifest["resources"][str(rid)] = {
            "name": spec["name"],
            "source_resource_sha256": sha256(raw),
            "source_size": len(raw),
            "source_header": [f"0x{x:X}" for x in struct.unpack_from("<6I", raw)],
            "glyph_count": glyph_count,
            "glyph_width": int(spec["width"]),
            "glyph_height": 13,
            "digits": entries,
        }
        save_preview(preview_items[rid], bank_dir / "preview.png", int(spec["width"]))
    return manifest


def save_preview(items: list[tuple[int, Image.Image, str]], path: Path, width: int) -> None:
    # Visual contact sheet only. The importer reads the individual 1:1 digit PNGs.
    scale, label_h, pad, gap = 8, 18, 8, 10
    cell_w = width * scale
    cell_h = 13 * scale
    columns = min(5, len(items))
    rows = (len(items) + columns - 1) // columns
    image = Image.new("RGB", (pad * 2 + columns * cell_w + (columns - 1) * gap,
                               pad * 2 + rows * (cell_h + label_h) + (rows - 1) * gap), (28, 28, 28))
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()
    for index, (_digit, glyph, label) in enumerate(items):
        col, row = index % columns, index // columns
        x = pad + col * (cell_w + gap)
        y = pad + row * (cell_h + label_h + gap)
        # Dark background is preview-only; editable PNGs retain transparent backgrounds.
        scaled = glyph.resize((cell_w, cell_h), Image.Resampling.NEAREST)
        image.paste(scaled, (x, y), scaled.getchannel("A"))
        draw.text((x, y + cell_h + 2), label, fill=(255, 220, 0), font=font)
    image.save(path, format="PNG", optimize=False)


def export_digits(workdir: Path, outdir: Path) -> dict[str, Any]:
    if not (workdir / "manifest.json").is_file():
        raise FileNotFoundError(f"Не найден manifest.json: {workdir}")
    if outdir.exists():
        raise FileExistsError(f"Каталог экспорта уже существует; ничего не перезаписано: {outdir}")
    outdir.parent.mkdir(parents=True, exist_ok=True)
    outdir.mkdir(parents=True, exist_ok=False)
    try:
        manifest = build_manifest(workdir, outdir)
        (outdir / "FONT_PNG_MANIFEST.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        (outdir / "README_RU.txt").write_text(
            "ЭКСПОРТ ЦИФР ИЗ ШРИФТОВ EPICA\n\n"
            "Редактируемые PNG находятся в папках ID005_SCSFONT и ID006_W_FONT, внутри digits.\n"
            "ID005: цифры 0..9, каждая картинка 12x13 px.\n"
            "ID006: цифры 0..2, каждая картинка 15x13 px.\n\n"
            "Фон PNG прозрачный; непрозрачный пиксель означает штрих глифа.\n"
            "Сохраняй PNG, исходные размеры, прозрачность и имя файла. Полупрозрачность и изменение размеров запрещены.\n"
            "preview.png — только увеличенная таблица для просмотра; она не импортируется.\n\n"
            "Неэкспортированные цифры ID006 3..9 не имеют назначенных глифов в исходной таблице W_FONT.\n"
            "Импортёр заменяет только изменённые bitmap-записи цифр; lookup, метрики, остальные глифы и ресурсы не меняются.\n",
            encoding="utf-8",
        )
        return manifest
    except Exception:
        shutil.rmtree(outdir, ignore_errors=True)
        raise


def import_digits(workdir: Path, font_dir: Path, output_workdir: Path, report_path: Path) -> dict[str, Any]:
    manifest_path = font_dir / "FONT_PNG_MANIFEST.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Не найден манифест PNG-шрифтов: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("format") != "EsVb EPICA font digit PNG set" or manifest.get("version") != 1:
        raise ValueError("Неизвестный формат FONT_PNG_MANIFEST.json.")
    resources = manifest.get("resources")
    if not isinstance(resources, dict) or set(resources) != {"5", "6"}:
        raise ValueError("Манифест должен содержать только шрифтовые ресурсы ID005 и ID006.")
    if output_workdir.exists():
        raise FileExistsError(f"Каталог результата уже существует; ничего не перезаписано: {output_workdir}")
    if output_workdir == workdir or output_workdir.is_relative_to(workdir) or workdir.is_relative_to(output_workdir):
        raise ValueError("Каталог результата должен быть отдельным от исходного workdir.")

    planned: dict[int, tuple[Path, bytes, list[dict[str, Any]]]] = {}
    changed_rows: list[dict[str, Any]] = []
    resource_rows: list[dict[str, Any]] = []
    merge_marker_path = workdir / "ru_font_merge.json"
    merge_marker: dict[str, Any] | None = None

    # When running in the normal 2-BAT build, the Russian ID5 overlay has
    # already been merged. Validate its recorded hash now; after digit import
    # the output copy's marker is updated to describe the final ID5 bytes.
    if merge_marker_path.is_file():
        merge_marker = json.loads(merge_marker_path.read_text(encoding="utf-8"))
        if (merge_marker.get("format") != "EsVb translated EPICA + Russian font merge"
                or merge_marker.get("resource_id") != 5):
            raise ValueError("ru_font_merge.json не описывает проверенное объединение ID5.")
        current_id5 = resource_path(workdir, 5).read_bytes()
        if merge_marker.get("patched_id5_sha256") != sha256(current_id5):
            raise ValueError("ID005 уже отличается от SHA в ru_font_merge.json; импорт PNG отменён.")

    # Complete validation before copying or changing any resource.
    for rid, spec in BANKS.items():
        manifest_resource = resources[str(rid)]
        if manifest_resource.get("name") != spec["name"]:
            raise ValueError(f"Манифест ID{rid:03d}: несовпадение имени шрифтового банка.")
        expected_source_header = ID5_OLD_HEADER if rid == 5 else ID6_HEADER
        expected_source_size = 0xE6B4 if rid == 5 else 0x6FF4
        expected_glyph_count = 1470 if rid == 5 else 550
        if (manifest_resource.get("glyph_width") != int(spec["width"])
                or manifest_resource.get("glyph_height") != 13
                or manifest_resource.get("source_size") != expected_source_size
                or manifest_resource.get("glyph_count") != expected_glyph_count
                or manifest_resource.get("source_header") != [f"0x{x:X}" for x in expected_source_header]
                or not isinstance(manifest_resource.get("source_resource_sha256"), str)
                or len(manifest_resource.get("source_resource_sha256", "")) != 64):
            raise ValueError(f"Манифест ID{rid:03d}: неверные метаданные размера, заголовка или SHA-256.")
        entries = manifest_resource.get("digits")
        if not isinstance(entries, list) or len(entries) != len(spec["glyph_ids"]):
            raise ValueError(f"Манифест ID{rid:03d}: неверное количество PNG-цифр.")

        source = resource_path(workdir, rid)
        current = source.read_bytes()
        _current_spec, _current_glyph_count = validate_bank(current, rid)  # Original or merged Russian ID5.
        current_header = struct.unpack_from("<6I", current, 0)
        source_sha = manifest_resource["source_resource_sha256"]
        if rid == 6 and (len(current) != manifest_resource["source_size"] or sha256(current) != source_sha):
            raise ValueError("ID006: W_FONT изменился после экспорта; импорт цифр остановлен.")
        if rid == 5 and current_header == ID5_OLD_HEADER and sha256(current) != source_sha:
            raise ValueError("ID005: исходный SCSFONT изменился после экспорта.")
        if rid == 5 and current_header == ID5_RU_HEADER and merge_marker is None:
            raise ValueError("ID005 уже расширен, но ru_font_merge.json отсутствует; импорт небезопасен.")

        patched = bytearray(current)
        local_changed: list[dict[str, Any]] = []
        for digit, gid in enumerate(spec["glyph_ids"]):
            entry = entries[digit]
            char, cp932_hex, lookup_index = cp932_index_for_fullwidth_digit(digit)
            relative = f"ID{rid:03d}_{spec['name']}/digits/digit_{digit}.png"
            expected_entry = {
                "digit": digit,
                "character": char,
                "cp932_hex": cp932_hex,
                "lookup_index": lookup_index,
                "glyph_id": gid,
                "png": relative,
                "width": int(spec["width"]),
                "height": 13,
            }
            for key, value in expected_entry.items():
                if entry.get(key) != value:
                    raise ValueError(f"Манифест ID{rid:03d}, цифра {digit}: неверное поле {key}.")

            original_record = bytes.fromhex(entry.get("source_record_hex", ""))
            if len(original_record) != RECORD_SIZE or sha256(original_record) != entry.get("source_record_sha256"):
                raise ValueError(f"Манифест ID{rid:03d}, цифра {digit}: исходная запись повреждена.")
            offset = GLYPH_START + gid * RECORD_SIZE
            current_record = bytes(patched[offset:offset + RECORD_SIZE])
            if current_record != original_record:
                raise ValueError(
                    f"ID{rid:03d} GID {gid}: целевой глиф уже отличается от исходного. "
                    "Импорт остановлен, чтобы не затереть стороннее изменение."
                )

            png_path = font_dir / relative
            if not png_path.is_file():
                raise FileNotFoundError(f"Не найден PNG цифры {digit}: {png_path}")
            replacement = record_from_png(png_path, int(spec["width"]))
            if replacement != original_record:
                patched[offset:offset + RECORD_SIZE] = replacement
                row = {
                    "resource_id": rid,
                    "bank": spec["name"],
                    "digit": digit,
                    "character": char,
                    "glyph_id": gid,
                    "png": relative,
                    "old_record_sha256": sha256(original_record),
                    "new_record_sha256": sha256(replacement),
                }
                local_changed.append(row)
                changed_rows.append(row)

        planned[rid] = (source, bytes(patched), local_changed)
        resource_rows.append({
            "resource_id": rid,
            "bank": spec["name"],
            "changed_digits": [row["digit"] for row in local_changed],
            "source_sha256": sha256(current),
            "result_sha256": sha256(bytes(patched)),
        })

    output_workdir.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(workdir, output_workdir)
    for rid, (source, patched, changes) in planned.items():
        if changes:
            destination = output_workdir / source.relative_to(workdir)
            destination.write_bytes(patched)

    if merge_marker is not None:
        final_id5 = (output_workdir / resource_path(workdir, 5).relative_to(workdir)).read_bytes()
        merge_marker["patched_id5_sha256"] = sha256(final_id5)
        merge_marker["digit_png_overrides"] = [
            {"digit": row["digit"], "glyph_id": row["glyph_id"], "png": row["png"]}
            for row in changed_rows if row["resource_id"] == 5
        ]
        merge_marker["digit_png_import_report"] = report_path.name
        (output_workdir / "ru_font_merge.json").write_text(
            json.dumps(merge_marker, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    report = {
        "status": "PASS",
        "format": "EsVb EPICA font PNG import report",
        "changed_resource_ids": sorted({row["resource_id"] for row in changed_rows}),
        "changed_glyph_count": len(changed_rows),
        "changed_glyphs": changed_rows,
        "resources": resource_rows,
        "only_glyph_bitmap_records_changed": True,
        "lookup_tables_metrics_headers_and_other_glyphs_preserved": True,
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"PNG-шрифты: изменено глифов {len(changed_rows)}; ресурсы {report['changed_resource_ids'] or '(нет изменений)'}.")
    print("Изменены только bitmap-записи цифр; lookup, метрики, заголовки и прочие байты сохранены.")
    print(f"Рабочая копия для упаковки: {output_workdir}")
    print(f"Отчёт: {report_path}")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    export_parser = sub.add_parser("export", help="export mapped full-width digit PNGs")
    export_parser.add_argument("--workdir", required=True, type=Path)
    export_parser.add_argument("--outdir", required=True, type=Path)
    import_parser = sub.add_parser("import", help="import edited digit PNGs into a build workdir")
    import_parser.add_argument("--workdir", required=True, type=Path)
    import_parser.add_argument("--font-dir", required=True, type=Path)
    import_parser.add_argument("--output-workdir", required=True, type=Path)
    import_parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    try:
        if args.command == "export":
            manifest = export_digits(args.workdir.resolve(), args.outdir.resolve())
            count = sum(len(row["digits"]) for row in manifest["resources"].values())
            print(f"Экспортировано {count} цифр: ID005 — 10, ID006 — 3.")
            print(f"PNG: {args.outdir.resolve()}")
        else:
            import_digits(args.workdir.resolve(), args.font_dir.resolve(),
                          args.output_workdir.resolve(), args.report.resolve())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
