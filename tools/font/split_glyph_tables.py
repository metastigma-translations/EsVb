#!/usr/bin/env python3
"""Split 168x256 font tables into 7-row x 16-column glyph packs.

Source grid: 7 positions across by 16 vertical scan rows.
Delivery order is transposed only: display_row=source_column,
display_column=source_row. Pixel coordinates and glyph orientation are unchanged.

Wide: crop 16x15, x=16*source_column, y=16*source_row, row pitch 16.
Narrow: crop 8x16, x=112+8*source_column, y=16*source_row, row pitch 16.
No scaling, filtering, thresholding, or pixel transformations are applied.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import shutil
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

SOURCE_SIZE = (168, 256)
SOURCE_COLUMNS = 7
SOURCE_ROWS = 16
ROW_PITCH = 16
WIDE_SIZE = (16, 15)
NARROW_SIZE = (8, 16)
NARROW_X = 112


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def open_source(path: Path, label: str) -> Image.Image:
    if not path.is_file():
        raise FileNotFoundError(f"{label} source image not found: {path}")
    with Image.open(path) as image:
        image.load()
        if image.size != SOURCE_SIZE:
            raise ValueError(
                f"{label} source must be {SOURCE_SIZE[0]}x{SOURCE_SIZE[1]}, "
                f"got {image.width}x{image.height}: {path}"
            )
        return image.convert("RGB")


def make_overlay(source: Image.Image) -> Image.Image:
    scale = 4
    preview = source.resize(
        (source.width * scale, source.height * scale),
        Image.Resampling.NEAREST,
    )
    draw = ImageDraw.Draw(preview)
    x_lines = [16 * i for i in range(8)] + [112 + 8 * i for i in range(8)]
    for x in x_lines:
        draw.line((x * scale, 0, x * scale, preview.height - 1),
                  fill=(255, 220, 0), width=1)
    for row in range(SOURCE_ROWS + 1):
        y = row * ROW_PITCH * scale
        draw.line((0, y, preview.width - 1, y), fill=(255, 40, 40), width=1)
    return preview


def make_contact_sheet(cells, cell_size, label, scale=4):
    """Build 7 rows x 16 columns; display row=source column."""
    cell_w, cell_h = cell_size
    margin_x, margin_y = 2, 15
    pad = 2
    tile_w = cell_w * scale + pad * 2
    tile_h = cell_h * scale + pad * 2
    width = margin_x * 2 + 16 * tile_w
    height = margin_y * 2 + 7 * (tile_h + 10)
    sheet = Image.new("RGB", (width, height), (25, 25, 25))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    draw.text((margin_x, 1), label, fill=(255, 220, 0), font=font)

    for source_col, source_row, crop in cells:
        display_row = source_col
        display_col = source_row
        x = margin_x + display_col * tile_w + pad
        y = margin_y + display_row * (tile_h + 10) + pad
        enlarged = crop.resize(
            (cell_w * scale, cell_h * scale),
            Image.Resampling.NEAREST,
        )
        sheet.paste(enlarged, (x, y))
        draw.rectangle(
            (x, y, x + cell_w * scale - 1, y + cell_h * scale - 1),
            outline=(90, 90, 90),
        )
        draw.text(
            (x, y + cell_h * scale + 1),
            f"r{display_row:02}_c{display_col:02}",
            fill=(255, 220, 0),
            font=font,
        )
    return sheet


def split_one(source, language, source_root, manifest_rows):
    if language == "ru":
        dirs = {
            "wide": source_root / "wide_16x15",
            "narrow": source_root / "narrow_8x16",
        }
        prefixes = {"wide": "W", "narrow": "N"}
        names = {
            "wide": "Pirate_RU_Source/wide_16x15",
            "narrow": "Pirate_RU_Source/narrow_8x16",
        }
    elif language == "en":
        dirs = {
            "wide": source_root / "english_reference" / "wide_16x15",
            "narrow": source_root / "english_reference" / "narrow_8x16",
        }
        prefixes = {"wide": "ENG_W", "narrow": "ENG_N"}
        names = {
            "wide": "Pirate_RU_Source/english_reference/wide_16x15",
            "narrow": "Pirate_RU_Source/english_reference/narrow_8x16",
        }
    else:
        raise ValueError(f"Unsupported language key: {language}")

    for folder in dirs.values():
        if folder.exists():
            shutil.rmtree(folder)
        folder.mkdir(parents=True, exist_ok=True)

    result = {"wide": [], "narrow": []}
    for source_col in range(SOURCE_COLUMNS):
        for source_row in range(SOURCE_ROWS):
            display_row = source_col
            display_col = source_row
            y = ROW_PITCH * source_row
            wide_x = 16 * source_col
            narrow_x = NARROW_X + 8 * source_col
            crops = (
                ("wide", source.crop((wide_x, y, wide_x + 16, y + 15)),
                 WIDE_SIZE, wide_x),
                ("narrow", source.crop((narrow_x, y, narrow_x + 8, y + 16)),
                 NARROW_SIZE, narrow_x),
            )
            for region, crop, size, x in crops:
                filename = (
                    f"{prefixes[region]}_r{display_row:02}_c{display_col:02}.png"
                )
                path = dirs[region] / filename
                crop.save(path, format="PNG", optimize=False)
                with Image.open(path) as saved:
                    saved.load()
                    if (saved.size != size or
                        ImageChops.difference(
                            saved.convert("RGB"), crop.convert("RGB")
                        ).getbbox() is not None):
                        raise RuntimeError(f"Pixel verification failed: {path}")
                result[region].append((source_col, source_row, crop))
                manifest_rows.append({
                    "language": language,
                    "region": region,
                    "file": f"{names[region]}/{filename}",
                    "display_row": display_row,
                    "display_column": display_col,
                    "source_column": source_col,
                    "source_row": source_row,
                    "x": x,
                    "y": y,
                    "crop_width": size[0],
                    "crop_height": size[1],
                    "row_pitch": ROW_PITCH,
                })
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ru", required=True, type=Path,
                        help="168x256 Russian glyph table")
    parser.add_argument("--english", required=True, type=Path,
                        help="168x256 English reference table")
    parser.add_argument("--output", required=True, type=Path,
                        help="Output directory")
    args = parser.parse_args()

    ru = open_source(args.ru, "Russian")
    english = open_source(args.english, "English")
    output = args.output.resolve()
    source_root = output / "Pirate_RU_Source"
    source_root.mkdir(parents=True, exist_ok=True)

    manifest_rows = []
    ru_cells = split_one(ru, "ru", source_root, manifest_rows)
    en_cells = split_one(english, "en", source_root, manifest_rows)

    contact_dir = source_root / "contact_sheets_7rows"
    if contact_dir.exists():
        shutil.rmtree(contact_dir)
    contact_dir.mkdir(exist_ok=True)
    for lang, cells, label in (
        ("pirate_ru", ru_cells, "Russian"),
        ("english", en_cells, "English reference"),
    ):
        for region, size in (("wide", WIDE_SIZE), ("narrow", NARROW_SIZE)):
            title = (
                f"{label} {region}: 7 rows x 16 columns; "
                f"crop {size[0]}x{size[1]}"
            )
            make_contact_sheet(cells[region], size, title).save(
                contact_dir / f"{lang}_{region}_7rows.png",
                optimize=False,
            )

    make_overlay(ru).save(
        source_root / "russian_source_grid_overlay_4x.png", optimize=False
    )
    make_overlay(english).save(
        source_root / "english_source_grid_overlay_4x.png", optimize=False
    )

    manifest_path = source_root / "cell_manifest_7rows.csv"
    fields = [
        "language", "region", "file", "display_row", "display_column",
        "source_column", "source_row", "x", "y",
        "crop_width", "crop_height", "row_pitch",
    ]
    with manifest_path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(manifest_rows)

    expected = SOURCE_COLUMNS * SOURCE_ROWS
    counts = {
        "ru_wide": len(ru_cells["wide"]),
        "ru_narrow": len(ru_cells["narrow"]),
        "en_wide": len(en_cells["wide"]),
        "en_narrow": len(en_cells["narrow"]),
    }
    if any(count != expected for count in counts.values()):
        raise RuntimeError(f"Unexpected crop counts: {counts}")

    report = [
        "Verified glyph-table slicing",
        "Source images: 168x256 px each.",
        "Delivery layout: 7 rows x 16 columns (112 crops per region).",
        "Source addressing: 7 positions across x 16 vertical scan rows.",
        "Wide: x=16*source_column, y=16*source_row, crop=16x15, row pitch=16.",
        "Narrow: x=112+8*source_column, y=16*source_row, crop=8x16, row pitch=16.",
        "Display row = source column; display column = source row.",
        "No scaling, filtering, interpolation, thresholding, or pixel shifts.",
        f"Counts: {counts}",
        f"Russian source SHA-256: {sha256(args.ru)}",
        f"English source SHA-256: {sha256(args.english)}",
    ]
    (source_root / "SPLIT_REPORT_7ROWS.txt").write_text(
        "\n".join(report) + "\n", encoding="utf-8"
    )
    print("\n".join(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
