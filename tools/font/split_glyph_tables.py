#!/usr/bin/env python3
"""Extract font glyphs without changing source order or pixel positions.

Source grid: 16 rows x 7 columns.
Wide: 16x15 crop, x pitch 16, y pitch 15; row starts at source pixels 1,16,31,...
Narrow: 8x16 crop, x pitch 8, y pitch 16; row starts at source pixels 1,17,33,...
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import shutil
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont

SIZE = (168, 256)
ROWS, COLS = 16, 7
WIDE = dict(x0=0, w=16, h=15, xp=16, yp=15)
NARROW = dict(x0=112, w=8, h=16, xp=8, yp=16)

def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def load_chart(path, name):
    with Image.open(path) as im:
        im.load()
        if im.size != SIZE:
            raise ValueError(f"{name} chart must be 168x256, got {im.size}")
        return im.convert("RGB")

def extract(chart, folder, prefix, lang, region, g):
    folder.mkdir(parents=True, exist_ok=True)
    records, cells = [], []
    for r in range(ROWS):
        y = r * g["yp"]
        for c in range(COLS):
            x = g["x0"] + c * g["xp"]
            crop = chart.crop((x, y, x + g["w"], y + g["h"]))
            assert crop.size == (g["w"], g["h"])
            name = f"{prefix}_r{r:02}_c{c:02}.png"
            target = folder / name
            crop.save(target, format="PNG", optimize=False)
            with Image.open(target) as saved:
                saved.load()
                assert saved.size == (g["w"], g["h"])
                assert ImageChops.difference(saved.convert("RGB"), crop).getbbox() is None
            records.append({
                "language": lang, "region": region, "file": name,
                "source_row_0based": r, "source_column_0based": c,
                "source_x_0based": x, "source_y_0based": y,
                "crop_width": g["w"], "crop_height": g["h"],
                "horizontal_pitch": g["xp"], "vertical_row_pitch": g["yp"],
                "row_start_1based_pixel": y + 1,
                "column_start_1based_pixel": x + 1,
            })
            cells.append((r, c, crop.copy()))
    assert len(records) == ROWS * COLS == 112
    return records, cells

def contact_sheet(cells, dest, title, w, h):
    # Rows and columns are kept in native source order: 16 x 7.
    s, ml, mt, gx, gy = 5, 28, 27, 8, 8
    tw, th = w*s + gx, h*s + gy + 14
    sheet = Image.new("RGB", (ml + COLS*tw + 8, mt + ROWS*th + 8), (18,18,18))
    d, font = ImageDraw.Draw(sheet), ImageFont.load_default()
    d.text((4,5), title, fill=(245,245,245), font=font)
    for r,c,crop in cells:
        x,y = ml+c*tw, mt+r*th
        sheet.paste(crop.resize((w*s,h*s), Image.Resampling.NEAREST), (x,y))
        d.rectangle((x,y,x+w*s-1,y+h*s-1), outline=(180,180,180))
        d.text((x,y+h*s+1), f"row {r+1} col {c+1}", fill=(255,225,0), font=font)
    sheet.save(dest, format="PNG", optimize=False)

def overlay(chart, dest):
    s = 4
    im = chart.resize((SIZE[0]*s,SIZE[1]*s), Image.Resampling.NEAREST)
    d = ImageDraw.Draw(im)
    for c in range(COLS+1):
        x = c*16*s
        d.line((x,0,x,im.height-1), fill=(255,220,0), width=2)
    for c in range(COLS+1):
        x = (112+c*8)*s
        d.line((x,0,x,im.height-1), fill=(40,220,255), width=2)
    for r in range(ROWS+1):
        yw = r*15*s
        yn = r*16*s
        if yw < im.height:
            d.line((0,yw,112*s-1,yw), fill=(255,40,40), width=2)
        if yn < im.height:
            d.line((112*s,yn,im.width-1,yn), fill=(60,255,90), width=2)
    im.save(dest, format="PNG", optimize=False)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ru", required=True, type=Path)
    p.add_argument("--english", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    a = p.parse_args()
    ru, en = load_chart(a.ru, "Russian"), load_chart(a.english, "English")
    out = a.output.resolve()
    if out.exists():
        shutil.rmtree(out)
    (out/"wide_16x15").mkdir(parents=True)
    (out/"narrow_8x16").mkdir(parents=True)
    (out/"english_reference"/"wide_16x15").mkdir(parents=True)
    (out/"english_reference"/"narrow_8x16").mkdir(parents=True)
    contacts = out/"contact_sheets_16rows"
    contacts.mkdir(parents=True)
    manifest, groups = [], {}
    specs = [
        ("ru","wide",ru,out/"wide_16x15","W",WIDE),
        ("ru","narrow",ru,out/"narrow_8x16","N",NARROW),
        ("en","wide",en,out/"english_reference"/"wide_16x15","ENG_W",WIDE),
        ("en","narrow",en,out/"english_reference"/"narrow_8x16","ENG_N",NARROW),
    ]
    for lang,region,chart,folder,prefix,g in specs:
        rec,cells = extract(chart,folder,prefix,lang,region,g)
        manifest.extend(rec)
        groups[(lang,region)] = cells
    for lang,region,title,w,h in [
        ("ru","wide","Russian wide: 16x15, Y pitch 15",16,15),
        ("ru","narrow","Russian narrow: 8x16, Y pitch 16",8,16),
        ("en","wide","English wide: 16x15, Y pitch 15",16,15),
        ("en","narrow","English narrow: 8x16, Y pitch 16",8,16),
    ]:
        contact_sheet(groups[(lang,region)], contacts/f"{lang}_{region}.png", title,w,h)
    overlay(ru,out/"russian_source_grid_overlay_region_pitches.png")
    overlay(en,out/"english_source_grid_overlay_region_pitches.png")
    fields=list(manifest[0].keys())
    with (out/"cell_manifest_pitch15.csv").open("w",newline="",encoding="utf-8-sig") as f:
        writer=csv.DictWriter(f,fieldnames=fields); writer.writeheader(); writer.writerows(manifest)
    report=[
        "Native grid: 16 rows x 7 columns; no transposition.",
        "Wide: crop 16x15; x pitch 16; y pitch 15.",
        "Wide row starts, 1-based: 1, 16, 31, 46, ...",
        "Wide zero-based y: row * 15.",
        "Narrow: crop 8x16; x pitch 8; y pitch 16.",
        "Narrow row starts, 1-based: 1, 17, 33, 49, ...",
        "Narrow zero-based y: row * 16.",
        "Counts: 112 Russian wide + 112 Russian narrow + 112 English wide + 112 English narrow = 448.",
        "All saved PNGs reopened; dimensions and every pixel compared to source rectangle.",
        "Russian SHA-256: " + sha256(a.ru),
        "English SHA-256: " + sha256(a.english),
    ]
    (out/"SPLIT_REPORT_REGION_PITCHES.txt").write_text("\n".join(report)+"\n",encoding="utf-8")
    print("\n".join(report))

if __name__ == "__main__":
    main()
