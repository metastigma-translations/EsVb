#!/usr/bin/env python3
"""Extract exact glyph crops from 168x256 source charts.

The native table orientation is 16 rows x 7 columns. It is never transposed.
Wide glyphs are 16 pixels wide by 15 pixels high, with a 16px row pitch.
Narrow glyphs are 8 pixels wide by 16 pixels high, also with a 16px row pitch.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import shutil
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

SOURCE_SIZE = (168, 256)
ROWS = 16
COLUMNS = 7
ROW_PITCH = 16


def load_source(path: Path) -> Image.Image:
    if not path.is_file():
        raise FileNotFoundError(f"Source image not found: {path}")
    with Image.open(path) as image:
        image.load()
        if image.size != SOURCE_SIZE:
            raise ValueError(f"Expected 168x256 image, got {image.size}: {path}")
        return image.convert("RGB")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def extract_region(source, folder, prefix, x0, width, height, language, region):
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True, exist_ok=True)

    records = []
    crops = []
    for row in range(ROWS):
        y = ROW_PITCH * row
        for column in range(COLUMNS):
            x = x0 + width * column
            crop = source.crop((x, y, x + width, y + height))
            if crop.size != (width, height):
                raise RuntimeError(
                    f"Unexpected crop size at row={row}, column={column}: {crop.size}"
                )

            filename = f"{prefix}_r{row:02}_c{column:02}.png"
            path = folder / filename
            crop.save(path, format="PNG", optimize=False)

            with Image.open(path) as saved:
                saved.load()
                if saved.size != (width, height):
                    raise RuntimeError(f"Wrong saved dimensions: {path} {saved.size}")
                if ImageChops.difference(saved.convert("RGB"), crop).getbbox() is not None:
                    raise RuntimeError(f"Pixel mismatch after saving: {path}")

            records.append({
                "language": language,
                "region": region,
                "file": path.as_posix(),
                "source_row": row,
                "source_column": column,
                "x": x,
                "y": y,
                "crop_width": width,
                "crop_height": height,
                "row_pitch": ROW_PITCH,
            })
            crops.append((row, column, crop))

    return records, crops


def make_contact_sheet(crops, path, title, crop_width, crop_height):
    """Render the original 16-row x 7-column order; do not transpose."""
    scale = 4
    gap_x = 8
    gap_y = 4
    left = 32
    top = 26
    tile_width = crop_width * scale + gap_x
    tile_height = ROW_PITCH * scale + gap_y

    sheet_width = left + COLUMNS * tile_width + 8
    sheet_height = top + ROWS * tile_height + 8
    sheet = Image.new("RGB", (sheet_width, sheet_height), (20, 20, 20))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    draw.text((4, 6), title, fill=(245, 245, 245), font=font)

    for row, column, crop in crops:
        x = left + column * tile_width
        y = top + row * tile_height
        enlarged = crop.resize(
            (crop_width * scale, crop_height * scale),
            Image.Resampling.NEAREST,
        )
        sheet.paste(enlarged, (x, y))
        draw.rectangle(
            (x, y, x + crop_width * scale - 1, y + crop_height * scale - 1),
            outline=(125, 125, 125),
            width=1,
        )
        # The wide crop ends at 15px, leaving the 16th pitch row empty.
        draw.text(
            (x, y + ROW_PITCH * scale + 1),
            f"r{row:02} c{column}",
            fill=(220, 220, 100),
            font=font,
        )

    sheet.save(path, format="PNG", optimize=False)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ru", required=True, type=Path, help="Russian/pirate 168x256 chart")
    parser.add_argument("--english", required=True, type=Path, help="English 168x256 chart")
    parser.add_argument("--output", required=True, type=Path, help="Output folder")
    args = parser.parse_args()

    russian = load_source(args.ru)
    english = load_source(args.english)

    output = args.output.resolve()
    source_root = output / "Pirate_RU_Source"
    if source_root.exists():
        shutil.rmtree(source_root)

    wide_folder = source_root / "wide_16x15"
    narrow_folder = source_root / "narrow_8x16"
    english_wide_folder = source_root / "english_reference" / "wide_16x15"
    english_narrow_folder = source_root / "english_reference" / "narrow_8x16"
    contact_folder = source_root / "contact_sheets_16rows"
    for folder in (
        wide_folder, narrow_folder, english_wide_folder,
        english_narrow_folder, contact_folder,
    ):
        folder.mkdir(parents=True, exist_ok=True)

    all_records = []
    sheets = {}
    configs = (
        ("wide", 0, 16, 15, "W", "ENG_W", wide_folder, english_wide_folder),
        ("narrow", 112, 8, 16, "N", "ENG_N", narrow_folder, english_narrow_folder),
    )

    for language, source in (("ru", russian), ("en", english)):
        for region, x0, width, height, ru_prefix, en_prefix, ru_dir, en_dir in configs:
            folder = ru_dir if language == "ru" else en_dir
            prefix = ru_prefix if language == "ru" else en_prefix
            records, crops = extract_region(
                source, folder, prefix, x0, width, height, language, region
            )
            all_records.extend(records)
            sheets[(language, region)] = crops

    # Assert all four groups and their true dimensions, including English files.
    expected = {
        ("ru", "wide"): (112, 16, 15),
        ("ru", "narrow"): (112, 8, 16),
        ("en", "wide"): (112, 16, 15),
        ("en", "narrow"): (112, 8, 16),
    }
    for key, (expected_count, expected_width, expected_height) in expected.items():
        selected = [r for r in all_records if (r["language"], r["region"]) == key]
        assert len(selected) == expected_count, (key, len(selected))
        assert all(
            (r["crop_width"], r["crop_height"]) == (expected_width, expected_height)
            for r in selected
        ), key

    labels = {
        "ru": "Russian/pirate",
        "en": "English reference",
    }
    for language in ("ru", "en"):
        for region, width, height in (("wide", 16, 15), ("narrow", 8, 16)):
            make_contact_sheet(
                sheets[(language, region)],
                contact_folder / f"{language}_{region}_16rows.png",
                f"{labels[language]} {region}: 16 rows x 7 columns; crop {width}x{height}; pitch 16",
                width,
                height,
            )

    manifest_path = source_root / "cell_manifest_16rows.csv"
    fields = [
        "language", "region", "file", "source_row", "source_column",
        "x", "y", "crop_width", "crop_height", "row_pitch",
    ]
    with manifest_path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(all_records)

    report = [
        "Verified source-table extraction — native orientation preserved",
        "Source dimensions: 168x256.",
        "Grid: 16 rows x 7 columns. No row/column transposition.",
        "Wide: 16x15 pixels per crop; 16px row pitch.",
        "Wide crop uses y=16*r through y=16*r+14; y=16*r+15 is excluded.",
        "Narrow: 8x16 pixels per crop; 16px row pitch.",
        "Source coordinates: r=0..15, c=0..6.",
        f"Russian source SHA-256: {sha256(args.ru)}",
        f"English source SHA-256: {sha256(args.english)}",
        "All 448 saved crops were reopened and checked for dimensions and exact pixel equality.",
    ]
    (source_root / "SPLIT_REPORT_16ROWS_7COLS.txt").write_text(
        "\n".join(report) + "\n", encoding="utf-8"
    )

    print("Validated 448 crops:")
    print("  Russian wide: 112 files, each 16x15")
    print("  Russian narrow: 112 files, each 8x16")
    print("  English wide: 112 files, each 16x15")
    print("  English narrow: 112 files, each 8x16")
    print("  Grid: 16 rows x 7 columns; row pitch: 16px")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
