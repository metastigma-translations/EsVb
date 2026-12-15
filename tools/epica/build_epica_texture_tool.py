#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild the P2-aware EPICA texture tool and its golden test fixture."""
from __future__ import annotations

import base64
import binascii
import hashlib
import sys
import zipfile
from io import BytesIO
from zipfile import ZIP_DEFLATED
from pathlib import Path

HERE = Path(__file__).resolve().parent
PYZ_PARTS = [*(HERE / "p2_payload" / f"part{i:02d}.b64" for i in range(8)), HERE / "p2_payload" / "part08_09.b64"]
PYZ_SIZE = 17_718
PYZ_SHA256 = "9b061dc0ae2c02faae7a19877c5dad9aa5aae268277e16133fd7639944439b18"
TESTS = HERE / "tests"
FIXTURE_PARTS = [TESTS / "fixture_b64" / f"part{i:02d}.b64" for i in range(5)]
FIXTURE_SIZE = 8_548
FIXTURE_SHA256 = "6607ffc6467afa0bf9661f74e3658146c95cd321555dc74ee5b91157b00ed2ab"
PATCHED_PYZ_SIZE = 18_669
PATCHED_PYZ_SHA256 = "7901d780c0ec657e91a4d3ac717aa76baa5392df7c1a4fc6c15dadad9434c26f"


def decode_parts(paths: list[Path], label: str) -> bytes:
    missing = [str(path) for path in paths if not path.is_file()]
    if missing:
        raise FileNotFoundError(f"{label}: missing Base64 part(s): {', '.join(missing)}")
    encoded = "".join(path.read_text(encoding="ascii").strip() for path in paths)
    try:
        return base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise ValueError(f"{label}: invalid Base64 fragment sequence") from exc


def verify(data: bytes, size: int, digest: str, label: str) -> None:
    actual = hashlib.sha256(data).hexdigest()
    if len(data) != size or actual != digest:
        raise ValueError(f"{label}: integrity mismatch; size={len(data)} (expected {size}), sha256={actual} (expected {digest})")


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_bytes(data)
    temp.replace(path)


def patch_catalog_source(source: bytes) -> bytes:
    """Apply verified catalog, import and runtime-view fixes to the pinned source."""
    text = source.decode("utf-8")

    def replace_once(old: str, new: str, label: str) -> None:
        nonlocal text
        count = text.count(old)
        if count != 1:
            raise ValueError(f"texture tool source patch {label}: expected one anchor, found {count}")
        text = text.replace(old, new, 1)

    replace_once(
        'EXPECTED_TIM_COUNT = 213\n',
        'EXPECTED_TIM_COUNT = 213\n'
        'EXPECTED_OUTER_LZSS_COUNT = 73\n'
        '# IDs 9/10 are raw custom startup graphics descriptors, not standard TIM resources.\n'
        'NON_STANDARD_TIM_SIGNATURE_IDS = {9, 10}\n',
        "verified inventory constants",
    )
    replace_once(
        'def build_catalog(workdir: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:\n',
        'def catalog_tims_for_resource(\n'
        '    rid: int, data: bytes, entry: dict[str, Any]\n'
        ') -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:\n'
        '    """Separate standard TIMs from signature-only hits in custom startup resources."""\n'
        '    candidates = tim_records_for_resource(rid, data, entry)\n'
        '    if rid in NON_STANDARD_TIM_SIGNATURE_IDS:\n'
        '        return [], candidates\n'
        '    return candidates, []\n\n\n'
        'def build_catalog(workdir: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:\n',
        "TIM signature classifier",
    )
    replace_once(
        '    resources: list[dict[str, Any]] = []\n'
        '    image_sets: list[dict[str, Any]] = []\n',
        '    resources: list[dict[str, Any]] = []\n'
        '    excluded_tim_candidates: list[dict[str, Any]] = []\n'
        '    image_sets: list[dict[str, Any]] = []\n',
        "catalog candidate list",
    )
    replace_once(
        '        tims = tim_records_for_resource(rid, data, entry)\n'
        '        textures.extend(tims)\n',
        '        tims, excluded = catalog_tims_for_resource(rid, data, entry)\n'
        '        textures.extend(tims)\n'
        '        for candidate in excluded:\n'
        '            excluded_tim_candidates.append({\n'
        '                "resource_id": rid,\n'
        '                "offset": candidate["offset"],\n'
        '                "bpp": candidate["bpp"],\n'
        '                "pixel_width": candidate["pixel_width"],\n'
        '                "height": candidate["height"],\n'
        '                "flags": candidate["flags"],\n'
        '                "reason": "custom startup graphics; not standard TIM",\n'
        '            })\n',
        "TIM signature candidates",
    )
    replace_once(
        '            "tim_count": len(tims),\n'
        "            \"tim_offsets\": \";\".join(f\"0x{t['offset']:X}\" for t in tims),\n",
        '            "tim_count": len(tims),\n'
        '            "tim_signature_candidate_count": len(tims) + len(excluded),\n'
        '            "excluded_nonstandard_tim_candidate_count": len(excluded),\n'
        "            \"tim_offsets\": \";\".join(f\"0x{t['offset']:X}\" for t in tims),\n",
        "resource TIM audit fields",
    )
    replace_once(
        '    if len(outer_ids) != 75:\n'
        '        raise RuntimeError(f"expected 75 outer-LZSS resources, found {len(outer_ids)}")\n',
        '    if len(outer_ids) != EXPECTED_OUTER_LZSS_COUNT:\n'
        '        raise RuntimeError(\n'
        '            f"expected {EXPECTED_OUTER_LZSS_COUNT} outer-LZSS resources, found {len(outer_ids)}"\n'
        '        )\n',
        "outer LZSS count",
    )
    replace_once(
        '        "tim_bpp_counts": dict(Counter(str(t["bpp"]) for t in textures)),\n',
        '        "tim_bpp_counts": dict(Counter(str(t["bpp"]) for t in textures)),\n'
        '        "excluded_nonstandard_tim_candidates": excluded_tim_candidates,\n',
        "catalog TIM exclusion report",
    )

    # Keep the no-op passthrough required by the two-BAT merge pipeline.
    replace_once(
        'def cmd_graphics_import(args: argparse.Namespace) -> int:\n',
        'def copy_workdir_for_noop_import(workdir: Path, output: Path, message: str) -> int:\n'
        '    """Preserve the source workdir when an import has no user edits."""\n'
        '    shutil.copytree(workdir, output)\n'
        '    print(message)\n'
        '    print(f"Prepared unchanged workdir: {output}")\n'
        '    return 0\n\n\n'
        'def cmd_graphics_import(args: argparse.Namespace) -> int:\n',
        "no-op import helper",
    )
    replace_once(
        '    if not changed_ids:\n'
        '        raise ValueError("no edited root CLUT, root tile, or decoded P2 block was found")\n',
        '    if not changed_ids:\n'
        '        return copy_workdir_for_noop_import(\n'
        '            workdir, output, "No P0/P1/P2 or CLUT edits detected; original graphics preserved."\n'
        '        )\n',
        "no-op custom graphics import",
    )
    replace_once(
        '    if not changed:\n'
        '        raise ValueError("no edited image_data.bin, indices.png, or clut_data.bin files were found")\n',
        '    if not changed:\n'
        '        return copy_workdir_for_noop_import(\n'
        '            workdir, output, "No TIM image or CLUT edits detected; original textures preserved."\n'
        '        )\n',
        "no-op TIM import",
    )

    # 102 TIM headers say 8bpp but use a 48/64-word CLUT bank, exposing a 4bpp
    # palette-group layout. Retain the header fields and original data bytes,
    # but report and render the runtime sampling geometry. ID7's selected CBA
    # is known exactly from the HUD draw packet.
    replace_once(
        'def tim_records_for_resource(rid: int, data: bytes, entry: dict[str, Any]) -> list[dict[str, Any]]:\n'
        '    records = []\n'
        '    for index, tim in enumerate(find_tims(data)):\n',
        'def runtime_tim_view(rid: int, parsed: dict[str, Any]) -> dict[str, Any]:\n'
        '    """Return game-facing geometry while retaining the original TIM header facts."""\n'
        '    tim = dict(parsed)\n'
        '    clut = tim.get("clut")\n'
        '    tim["tim_header_mode"] = tim["mode"]\n'
        '    tim["tim_header_bpp"] = tim["bpp"]\n'
        '    tim["tim_header_pixel_width"] = tim["pixel_width"]\n'
        '    tim["runtime_bpp_inferred"] = False\n'
        '    if tim["mode"] == 1 and clut and clut["w_words"] in (48, 64):\n'
        '        tim["mode"] = 0\n'
        '        tim["bpp"] = 4\n'
        '        tim["pixel_width"] = tim["image"]["w_words"] * 4\n'
        '        tim["runtime_bpp_inferred"] = True\n'
        '        tim["runtime_bpp_reason"] = (\n'
        '            f"TIM flag mode=1 but CLUT width is {clut[\\'w_words\\']} VRAM words; "\n'
        '            "4bpp palette-group runtime view"\n'
        '        )\n'
        '        tim["preview_palette_data_offset"] = clut["data_offset"]\n'
        '        tim["preview_palette_entries"] = 16\n'
        '        tim["preview_palette_selection"] = "first 16-word palette bank; runtime selection may vary"\n'
        '        if rid == 7 and tim["offset"] == 0:\n'
        '            # CBA 0x3F38 selects VRAM (896,252), resource offset +0x114.\n'
        '            tim["preview_palette_data_offset"] = 0x114\n'
        '            tim["preview_palette_entries"] = 16\n'
        '            tim["preview_palette_selection"] = "CBA 0x3F38; VRAM (896,252); resource +0x114"\n'
        '    return tim\n\n\n'
        'def tim_records_for_resource(rid: int, data: bytes, entry: dict[str, Any]) -> list[dict[str, Any]]:\n'
        '    records = []\n'
        '    for index, parsed in enumerate(find_tims(data)):\n'
        '        tim = runtime_tim_view(rid, parsed)\n',
        "runtime TIM mode and dimensions",
    )

    # PS1 STP is a draw-state flag, not PNG alpha.
    replace_once(
        '    a = 128 if word & 0x8000 else 255\n'
        '    return r, g, b, a\n',
        '    # Bit 15 is PS1 STP (semi-transparency enable), not PNG opacity.\n'
        '    # The GPU applies the selected ABR blend mode at draw time.\n'
        '    return r, g, b, 255\n',
        "PS1 STP is not PNG alpha",
    )

    # No indices.png sidecars: previews are display-only; import uses exact .bin blocks.
    replace_once(
        'def render_tim_preview(data: bytes, tim: dict[str, Any], out_path: Path, indices_path: Path) -> None:\n',
        'def render_tim_preview(data: bytes, tim: dict[str, Any], out_path: Path) -> None:\n',
        "TIM preview signature",
    )
    replace_once(
        '        idx = Image.new("L", (width, height))\n'
        '        idx.putdata(pixels[:width * height])\n'
        '        idx.save(indices_path)\n'
        '        if tim["clut"]:\n'
        '            clut = tim["clut"]\n'
        '            clut_raw = data[clut["data_offset"]:clut["data_offset"] + clut["data_size"]]\n'
        '            palette_limit = 16 if mode == 0 else 256\n'
        '            palette_count = min(palette_limit, len(clut_raw) // 2)\n',
        '        if tim["clut"]:\n'
        '            clut = tim["clut"]\n'
        '            palette_offset = tim.get("preview_palette_data_offset", clut["data_offset"])\n'
        '            palette_limit = tim.get("preview_palette_entries", 16 if mode == 0 else 256)\n'
        '            clut_raw = data[palette_offset:palette_offset + palette_limit * 2]\n'
        '            palette_count = min(palette_limit, len(clut_raw) // 2)\n',
        "remove indices output and select preview palette",
    )
    replace_once(
        'def render_root_tile_preview(raw: bytes, clut_raw: bytes, indices_path: Path, preview_path: Path) -> None:\n',
        'def render_root_tile_preview(raw: bytes, clut_raw: bytes, preview_path: Path) -> None:\n',
        "root tile preview signature",
    )
    replace_once(
        '    indices = root_tile_indices(raw)\n'
        '    idx = Image.new("L", (24, 24))\n'
        '    idx.putdata(indices)\n'
        '    idx.save(indices_path)\n',
        '    indices = root_tile_indices(raw)\n',
        "remove root tile indices output",
    )
    replace_once(
        '            render_root_tile_preview(raw, clut_data_by_resource[rid], folder / "indices.png", folder / "preview.png")\n',
        '            render_root_tile_preview(raw, clut_data_by_resource[rid], folder / "preview.png")\n',
        "root tile preview call",
    )
    replace_once(
        '        metadata = dict(tim)\n'
        '        metadata["preview_palette"] = "first CLUT palette only; runtime palette selection may vary"\n',
        '        metadata = dict(tim)\n'
        '        metadata["preview_palette"] = tim.get(\n'
        '            "preview_palette_selection", "first CLUT palette only; runtime palette selection may vary"\n'
        '        )\n',
        "TIM metadata palette note",
    )
    replace_once(
        '        render_tim_preview(resource, tim, folder / "preview.png", folder / "indices.png")\n',
        '        render_tim_preview(resource, tim, folder / "preview.png")\n',
        "TIM preview call",
    )
    replace_once(
        '        parsed = parse_tim(resource, int(tim["offset"]))\n'
        '        if not parsed:\n'
        '            raise ValueError(f"ID{rid:03d} TIM at {tim[\\'offset\\']:#x} no longer parses")\n'
        '        if parsed["bpp"] != tim["bpp"] or parsed["pixel_width"] != tim["pixel_width"] or parsed["height"] != tim["height"]:\n'
        '            raise ValueError(f"ID{rid:03d} TIM geometry differs from catalog")\n'
        '        image_path = folder / "image_data.bin"\n'
        '        indices_path = folder / "indices.png"\n'
        '        image_candidates: list[tuple[str, bytes]] = []\n',
        '        parsed = parse_tim(resource, int(tim["offset"]))\n'
        '        if not parsed:\n'
        '            raise ValueError(f"ID{rid:03d} TIM at {tim[\\'offset\\']:#x} no longer parses")\n'
        '        parsed = runtime_tim_view(rid, parsed)\n'
        '        if parsed["bpp"] != tim["bpp"] or parsed["pixel_width"] != tim["pixel_width"] or parsed["height"] != tim["height"]:\n'
        '            raise ValueError(f"ID{rid:03d} TIM runtime geometry differs from catalog")\n'
        '        image_path = folder / "image_data.bin"\n'
        '        image_candidates: list[tuple[str, bytes]] = []\n',
        "TIM import runtime geometry",
    )
    replace_once(
        '        if indices_path.is_file() and tim["mode"] in (0, 1):\n'
        '            png_candidate = import_indices_png(indices_path, tim)\n'
        '            if sha256(png_candidate) != baseline_image_hash:\n'
        '                image_candidates.append(("indices.png", png_candidate))\n'
        '        if len(image_candidates) > 1 and image_candidates[0][1] != image_candidates[1][1]:\n'
        '            raise ValueError(f"{folder}: both image_data.bin and indices.png changed; keep only one edited representation")\n',
        '        # preview.png is display-only; import remains byte-exact via image_data.bin.\n',
        "TIM importer ignores preview PNG",
    )
    replace_once(
        '            raw_path = folder / "image_data.bin"\n'
        '            png_path = folder / "indices.png"\n'
        '            candidates: list[tuple[str, bytes]] = []\n',
        '            raw_path = folder / "image_data.bin"\n'
        '            candidates: list[tuple[str, bytes]] = []\n',
        "root tile importer inputs",
    )
    replace_once(
        '            if png_path.is_file():\n'
        '                replacement = import_root_tile_indices_png(png_path)\n'
        '                if sha256(replacement) != baseline:\n'
        '                    candidates.append(("indices.png", replacement))\n'
        '            if len(candidates) > 1 and candidates[0][1] != candidates[1][1]:\n'
        '                raise ValueError(f"{folder}: both image_data.bin and indices.png changed; keep only one edited representation")\n',
        '            # preview.png is display-only; import uses exact image_data.bin bytes.\n',
        "root tile importer ignores preview PNG",
    )

    patched = text.encode("utf-8")
    compile(patched, "epica_texture_tool.py", "exec")
    return patched


def patch_texture_tool_zip(original_pyz: bytes) -> tuple[bytes, bytes]:
    with zipfile.ZipFile(BytesIO(original_pyz), "r") as archive:
        bad = archive.testzip()
        if bad:
            raise ValueError(f"source ZIP CRC failure in {bad}")
        infos = {item.filename: item for item in archive.infolist()}
        required = {"epica_texture_tool.py", "__main__.py"}
        if not required.issubset(infos):
            raise ValueError(f"source ZIP members missing: {sorted(required - set(infos))}")
        source = patch_catalog_source(archive.read("epica_texture_tool.py"))
        main_module = archive.read("__main__.py")

    output = BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr(infos["epica_texture_tool.py"], source, compress_type=ZIP_DEFLATED, compresslevel=9)
        archive.writestr(infos["__main__.py"], main_module, compress_type=ZIP_DEFLATED, compresslevel=9)
    patched_pyz = output.getvalue()
    verify(patched_pyz, PATCHED_PYZ_SIZE, PATCHED_PYZ_SHA256, "patched EPICA texture tool ZIP")
    with zipfile.ZipFile(BytesIO(patched_pyz), "r") as archive:
        bad = archive.testzip()
        if bad:
            raise ValueError(f"patched ZIP CRC failure in {bad}")
        if archive.read("epica_texture_tool.py") != source:
            raise ValueError("patched ZIP source differs from the verified patched source")
    return patched_pyz, source


def main() -> int:
    try:
        pyz = decode_parts(PYZ_PARTS, "EPICA texture tool ZIP")
        verify(pyz, PYZ_SIZE, PYZ_SHA256, "EPICA texture tool ZIP")
        patched_pyz, source = patch_texture_tool_zip(pyz)
        atomic_write(HERE / "epica_texture_tool.pyz", patched_pyz)
        atomic_write(HERE / "epica_texture_tool.py", source)

        fixture = decode_parts(FIXTURE_PARTS, "Resource176 golden fixture")
        verify(fixture, FIXTURE_SIZE, FIXTURE_SHA256, "Resource176 golden fixture")
        atomic_write(TESTS / "fixtures" / "id176_decoded.bin", fixture)

        print(f"Verified source payload ({len(pyz):,} bytes) and built patched epica_texture_tool.pyz ({len(patched_pyz):,} bytes; SHA-256 verified)")
        print("Extracted Python source and generated the patched EPICA texture pyz")
        print(f"Restored Resource176 golden fixture ({len(fixture):,} bytes; SHA-256 verified)")
        return 0
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
