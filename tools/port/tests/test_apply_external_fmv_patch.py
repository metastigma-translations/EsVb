from __future__ import annotations

import base64
import gzip
import hashlib
import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "tools/port/apply_external_fmv_patch.py"
SPEC = importlib.util.spec_from_file_location("apply_external_fmv_patch", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ExternalFmvPatchTests(unittest.TestCase):
    def test_framework_revision_is_pinned(self):
        self.assertEqual(
            MODULE.EXPECTED_FRAMEWORK_REVISION,
            "b55dd44151ba76cc5c2d8ba8ee32cec34e527300",
        )

    def test_allow_list_contains_only_fmv_runtime_surfaces(self):
        self.assertEqual(
            MODULE.ALLOWED_PATHS,
            {
                "runtime/include/cdrom.h",
                "runtime/include/gpu_fmv_hd.h",
                "runtime/include/mdec.h",
                "runtime/include/psx_memory.h",
                "runtime/src/boot_state.c",
                "runtime/src/cdrom.c",
                "runtime/src/dma.c",
                "runtime/src/gpu_fmv_hd.c",
                "runtime/src/main.cpp",
                "runtime/src/mdec.c",
                "runtime/src/memory.c",
                "runtime/src/overlay_loader.c",
                "runtime/src/render_pass.c",
                "runtime/src/text_xlate.cpp",
                "runtime/tests/test_cdrom_boot_model.c",
                "runtime/tests/test_cdrom_busysts.c",
                "runtime/tests/test_cdrom_c_fixture_replay.c",
                "runtime/tests/test_cdrom_exception_hold.c",
                "runtime/tests/test_cdrom_explicit_seek.c",
                "runtime/tests/test_cdrom_getlocl.c",
                "runtime/tests/test_cdrom_getlocl_no_header.c",
                "runtime/tests/test_cdrom_implicit_seek.c",
                "runtime/tests/test_cdrom_implicit_seek_origin.c",
                "runtime/tests/test_cdrom_sector_fifo.c",
                "runtime/tests/test_cdrom_source_explicit_timing.c",
                "runtime/tests/test_cdrom_subq_position.c",
                "runtime/tests/test_gpu_fmv_hd.cpp",
                "runtime/tests/test_mdec_mono_packing.c",
                "runtime/tests/test_ps1b109_seekp_head.c",
                "runtime/tests/test_ps1b109_xa_eof_model.c",
                "runtime/tests/test_psx_ram_runtime_map.c",
            },
        )

    def test_real_patch_targets_only_allow_list(self):
        patch = ROOT / "patches/upstream/psxrecomp-external-fmv.patch"
        paths = MODULE.patch_paths(patch.read_text(encoding="utf-8"))
        self.assertEqual(paths, MODULE.ALLOWED_PATHS)

    def test_current_patch_digest_matches_both_layer_recognizers(self):
        patch_path = ROOT / "patches/upstream/psxrecomp-external-fmv.patch"
        patch_bytes = MODULE.normalize_patch_bytes(patch_path.read_bytes())
        actual = hashlib.sha256(patch_bytes).hexdigest()
        self.assertEqual(actual, MODULE.EXPECTED_EXTERNAL_FMV_PATCH_SHA256)

        overlay_script = ROOT / "tools/port/apply_overlay_validation_patch.py"
        overlay_spec = importlib.util.spec_from_file_location(
            "apply_overlay_validation_patch_for_digest_test", overlay_script
        )
        self.assertIsNotNone(overlay_spec)
        self.assertIsNotNone(overlay_spec.loader)
        overlay_module = importlib.util.module_from_spec(overlay_spec)
        overlay_spec.loader.exec_module(overlay_module)
        self.assertEqual(actual, overlay_module.EXPECTED_EXTERNAL_FMV_PATCH_SHA256)

    def test_indexless_lookup_covers_observed_setloc_pre_roll(self):
        patch = (ROOT / "patches/upstream/psxrecomp-external-fmv.patch").read_text(encoding="utf-8")
        gpu = patch.split("diff --git a/runtime/src/gpu_fmv_hd.c", 1)[1].split("diff --git ", 1)[0]
        capture_test = patch.split("diff --git a/runtime/tests/test_gpu_fmv_hd.cpp", 1)[1].split("diff --git ", 1)[0]
        self.assertIn("setloc_lba == starts[i] || setloc_lba == starts[i] - 1", gpu)
        self.assertIn("timeline.stream_lba, &source_start_lba", gpu)
        self.assertIn("source.stream_lba = 55409;", capture_test)
        self.assertIn("source_stream_start != timeline_stream_start", gpu)
        self.assertNotIn("source->stream_lba != timeline.stream_lba", gpu)
        self.assertIn("timeline = {1000, 1, 77, 0x5a5au, 55408, 55418, 9001u};", capture_test)
        self.assertIn("SetLoc 55408 pre-roll selects external MP4 frame zero without index.bin", capture_test)
        self.assertNotIn("SetLoc range reject", gpu)

    def test_stella_indexless_mp4_uses_15_over_2_guest_timeline(self):
        patch = (ROOT / "patches/upstream/psxrecomp-external-fmv.patch").read_text(encoding="utf-8")
        gpu = patch.split("diff --git a/runtime/src/gpu_fmv_hd.c", 1)[1].split("diff --git ", 1)[0]
        capture_test = patch.split("diff --git a/runtime/tests/test_gpu_fmv_hd.cpp", 1)[1].split("diff --git ", 1)[0]
        self.assertIn("Restore the previous 15/2 (7.5 fps)", gpu)
        self.assertIn("header->fps_num = 15u;", gpu)
        self.assertIn("header->fps_den = 2u;", gpu)
        self.assertIn("stella.fps_num == 15u && stella.fps_den == 2u", capture_test)
        self.assertNotIn("header->fps_den = 1u;", gpu)

    def test_external_fmv_trace_reports_source_and_guest_timing(self):
        provider = (ROOT / "runtime/external_fmv_media_foundation.cpp").read_text(encoding="utf-8")
        self.assertIn("GetPresentationAttribute(", provider)
        self.assertIn("MF_SOURCE_READER_MEDIASOURCE, MF_PD_DURATION", provider)
        self.assertIn("guest_display_ms=%llu mp4_duration_ms=%llu", provider)
        self.assertIn("mp4_first_sample_ms=%llu", provider)
        self.assertIn("target_ms=%llu mp4_duration_ms=%llu last_sample_ms=%llu", provider)
        self.assertIn("source_duration_ms=%llu expected_duration_ms=%llu", provider)

    def test_stella_mp4_pts_use_source_frame_ordinals_not_guest_fps(self):
        provider = (ROOT / "runtime/external_fmv_media_foundation.cpp").read_text(encoding="utf-8")
        self.assertIn("state->expected_video_frames = index->frames;", provider)
        self.assertIn("state->video_first_sample_pts_100ns", provider)
        self.assertIn("source_span / frame_count", provider)
        self.assertIn("mapping=%s", provider)
        self.assertIn("max_sample_lateness", provider)
        self.assertIn("sample_time - target_pts > max_sample_lateness", provider)
        self.assertIn("Flush(MF_SOURCE_READER_FIRST_VIDEO_STREAM)", provider)
        self.assertIn("video seek recovery", provider)

    def test_short_aac_is_rejected_before_full_decode(self):
        provider = (ROOT / "runtime/external_fmv_media_foundation.cpp").read_text(encoding="utf-8")
        self.assertIn('record_failure("short-presentation-duration", MF_E_END_OF_STREAM)', provider)
        preflight = provider.index('record_failure("short-presentation-duration"')
        decode_loop = provider.index("for (; read_iterations < 100000u;")
        self.assertLess(preflight, decode_loop)

    def test_patch_paths_and_subsets_accept_windows_crlf(self):
        patch = ROOT / "patches/upstream/psxrecomp-external-fmv.patch"
        windows_text = patch.read_bytes().replace(b"\n", b"\r\n").decode("utf-8")
        paths = MODULE.patch_paths(windows_text)
        self.assertEqual(paths, MODULE.ALLOWED_PATHS)
        subset = MODULE._patch_subset(windows_text, {"runtime/src/main.cpp"})
        self.assertIn("diff --git a/runtime/src/main.cpp b/runtime/src/main.cpp", subset)
        self.assertNotIn("diff --git a/runtime/src/dma.c b/runtime/src/dma.c", subset)

    def test_cmake_target_insertion_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temporary:
            framework = Path(temporary)
            runtime = framework / "runtime"
            runtime.mkdir()
            cmake = runtime / "CMakeLists.txt"
            anchor = "    set_tests_properties(gpu_fmv_hd_test PROPERTIES TIMEOUT 20)\n"
            cmake.write_text("if(BUILD_TESTING)\n" + anchor + "endif()\n", encoding="utf-8")
            self.assertTrue(MODULE.ensure_xa_external_test_target(framework))
            first = cmake.read_text(encoding="utf-8")
            self.assertIn("add_executable(xa_external_audio_cadence_test", first)
            self.assertIn("src/psx_sha256.c", first)
            self.assertFalse(MODULE.ensure_xa_external_test_target(framework))
            self.assertEqual(cmake.read_text(encoding="utf-8"), first)
            self.assertEqual(first.count("xa_external_audio_cadence_test"), 4)

    def test_cmake_target_insertion_refuses_missing_anchor(self):
        with tempfile.TemporaryDirectory() as temporary:
            framework = Path(temporary)
            runtime = framework / "runtime"
            runtime.mkdir()
            (runtime / "CMakeLists.txt").write_text("project(test)\n", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                MODULE.ensure_xa_external_test_target(framework)

    def test_patch_hunks_are_well_formed_for_default_git_apply(self):
        patch = (ROOT / "patches/upstream/psxrecomp-external-fmv.patch").read_text(encoding="utf-8")
        hunks = []
        current = None

        def finish_hunk():
            if current is not None:
                hunks.append(current)

        for line in patch.splitlines():
            if line.startswith("diff --git "):
                finish_hunk()
                current = None
                continue
            if line.startswith("@@ "):
                finish_hunk()
                import re
                match = re.match(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", line)
                self.assertIsNotNone(match, f"malformed hunk header: {line}")
                current = {
                    "header": line,
                    "old_declared": int(match.group(2) or 1),
                    "new_declared": int(match.group(4) or 1),
                    "old_actual": 0,
                    "new_actual": 0,
                    "context": 0,
                    "lines": [],
                }
                continue
            if current is None:
                continue
            if line == "" and (
                current["old_actual"] < current["old_declared"]
                or current["new_actual"] < current["new_declared"]
            ):
                self.fail(
                    "unprefixed blank line before hunk counts are complete: "
                    f"{current['header']}"
                )
            current["lines"].append(line)
            if line.startswith(" ") or line.startswith("-"):
                current["old_actual"] += 1
            if line.startswith(" ") or line.startswith("+"):
                current["new_actual"] += 1
            if line.startswith(" "):
                current["context"] += 1

        finish_hunk()
        self.assertTrue(hunks, "patch must contain hunks")
        for hunk in hunks:
            with self.subTest(header=hunk["header"]):
                self.assertGreater(hunk["context"], 0, "zero-context hunks are not allowed")
                self.assertEqual(hunk["old_declared"], hunk["old_actual"], "old hunk line count mismatch")
                self.assertEqual(hunk["new_declared"], hunk["new_actual"], "new hunk line count mismatch")
                changes = [
                    index for index, line in enumerate(hunk["lines"])
                    if line.startswith("+") or line.startswith("-")
                ]
                self.assertTrue(changes, "hunk must contain a change")
                first_change = changes[0]
                last_change = changes[-1]
                self.assertTrue(
                    any(line.startswith(" ") for line in hunk["lines"][:first_change]),
                    "hunk must have leading context for default git apply",
                )
                self.assertTrue(
                    any(line.startswith(" ") for line in hunk["lines"][last_change + 1:]),
                    "hunk must have trailing context for default git apply",
                )

    def test_no_bare_blank_line_between_hunks(self):
        patch = (ROOT / "patches/upstream/psxrecomp-external-fmv.patch").read_text(encoding="utf-8")
        lines = patch.splitlines()
        for index, line in enumerate(lines):
            if line != "":
                continue
            next_index = index + 1
            while next_index < len(lines) and lines[next_index] == "":
                next_index += 1
            if next_index < len(lines) and lines[next_index].startswith("@@ "):
                self.fail(
                    "unprefixed blank separator before a hunk header at "
                    f"patch line {next_index + 1}: {lines[next_index]}"
                )

    def test_external_xa_replacement_preserves_stream_cadence(self):
        patch = (ROOT / "patches/upstream/psxrecomp-external-fmv.patch").read_text(encoding="utf-8")
        self.assertIn("xa_stream_file = file;", patch)
        self.assertIn("xa_stream_channel = channel;", patch)
        self.assertIn("xa_stream_coding = coding;", patch)
        self.assertIn("xa_stream_active = 1;", patch)
        self.assertIn("xa_hist_l[0] = xa_hist_l[1] = 0;", patch)
        self.assertNotIn("+            xa_stream_active = 0;", patch)

    def test_presenter_uses_colour_only_decode_serial(self):
        patch = (ROOT / "patches/upstream/psxrecomp-external-fmv.patch").read_text(encoding="utf-8")
        self.assertIn("mdec_get_color_decode_count", patch)
        self.assertIn('#include "mdec.h"', patch)
        self.assertIn("g_mdec_color_decode_count++", patch)
        self.assertIn("luma-only 4/8-bit decodes", patch)

    def test_cdrom_fifo_regression_is_selected_and_fixture_stub_is_patched(self):
        workflow = (ROOT / ".github/workflows/overlay-validation-patch.yml").read_text(encoding="utf-8")
        patch = (ROOT / "patches/upstream/psxrecomp-external-fmv.patch").read_text(encoding="utf-8")
        self.assertIn("cdrom_sector_fifo_test", workflow)
        self.assertIn("cdrom_sector_fifo_test)$'", workflow)
        fixture_section = patch.split("diff --git a/runtime/tests/test_cdrom_sector_fifo.c", 1)[1]
        self.assertIn("gpu_fmv_hd_decode_external_audio_sector", fixture_section)
        self.assertEqual(workflow.count("- name: Link the standalone PSX runtime"), 1)
        self.assertEqual(workflow.count("- name: Upload CMake configuration and test logs"), 1)

    def test_all_direct_cdrom_fixtures_stub_capture_generation(self):
        patch = (ROOT / "patches/upstream/psxrecomp-external-fmv.patch").read_text(encoding="utf-8")
        fixtures = (
            "runtime/tests/test_ps1b109_xa_eof_model.c",
            "runtime/tests/test_cdrom_explicit_seek.c",
            "runtime/tests/test_cdrom_getlocl.c",
            "runtime/tests/test_cdrom_subq_position.c",
            "runtime/tests/test_cdrom_getlocl_no_header.c",
            "runtime/tests/test_ps1b109_seekp_head.c",
            "runtime/tests/test_cdrom_boot_model.c",
            "runtime/tests/test_cdrom_source_explicit_timing.c",
            "runtime/tests/test_cdrom_implicit_seek.c",
            "runtime/tests/test_cdrom_exception_hold.c",
            "runtime/tests/test_cdrom_busysts.c",
            "runtime/tests/test_cdrom_implicit_seek_origin.c",
            "runtime/tests/test_cdrom_c_fixture_replay.c",
        )
        for path in fixtures:
            with self.subTest(path=path):
                section = patch.split(f"diff --git a/{path} b/{path}", 1)[1]
                section = section.split("diff --git ", 1)[0]
                self.assertIn("gpu_fmv_hd_capture_stream_generation(void)", section)
                self.assertIn("return 0u;", section)

    def test_all_direct_ram_writers_invalidate_fmv_source_tags(self):
        patch = (ROOT / "patches/upstream/psxrecomp-external-fmv.patch").read_text(encoding="utf-8")
        required = (
            "psx_fmv_provenance_invalidate_physical_range(phys, 4u);",
            "psx_fmv_provenance_invalidate_physical_range(phys, 2u);",
            "psx_fmv_provenance_invalidate_physical_range(phys, 1u);",
            "psx_fmv_provenance_invalidate_physical_range(0u, 0x10u);",
            "psx_fmv_provenance_clear(); /* Restored RAM has no trusted CD DMA history. */",
            "psx_fmv_provenance_invalidate_physical_range(0u, s_ck.ram_bytes);",
            "psx_fmv_provenance_invalidate_physical_range(0u, SHADOW_RAM_SIZE);",
            "psx_fmv_provenance_invalidate_physical_range(pa, 1u);",
        )
        for source_hook in required:
            with self.subTest(source_hook=source_hook):
                self.assertIn(source_hook, patch)
        script = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("ensure_cosim_fmv_provenance_hook(framework)", script)
        self.assertNotIn("runtime/src/cosim_state.c", MODULE.patch_paths(patch))
        self.assertNotIn("runtime/tests/test_raw_ram_writers.py", patch)

    def test_external_fmv_ring_buffer_and_source_reader_worker_are_safe(self):
        def stock_source(previous_slots: int, newline: bytes = b"\r\n") -> bytes:
            lines = [
                b"#define FMV_RING         " + str(previous_slots).encode("ascii"),
                b"#define FMV_WORKERS      6",
                b"typedef struct Slot {",
                b"    uint64_t used;",
                b"    size_t bytes;",
                b"} Slot;",
                b"static uint64_t s_clock = 0;",
                b"static int worker(void *arg) {",
                b"    for (;;) {",
                b"        SDL_LockMutex(s_mutex);",
                b"        Slot *job = NULL;",
                b"        while (!job) {",
                b"            if (s_stopping) { SDL_UnlockMutex(s_mutex); return 0; }",
                b"            for (int i = 0; i < FMV_RING; ++i)",
                b"                if (s_ring[i].state == 1) { job = &s_ring[i]; break; }",
                b"            if (!job) SDL_CondWait(s_cond, s_mutex);",
                b"        }",
                b"    }",
                b"}",
                b"static Slot *slot_for(int movie, int frame, int request) {",
                b"    s->movie = movie; s->frame = frame; s->state = 1; s->used = ++s_clock;",
                b"    SDL_CondSignal(s_cond);",
                b"    return s;",
                b"}",
                b"static void reset_queue(void) {",
                b"    s_cur_since = s_shown_serial = s_clock = 0;",
                b"}",
            ]
            return newline.join(lines) + newline

        for previous_slots in (64, 128):
            for newline in (b"\n", b"\r\n"):
                with self.subTest(previous_slots=previous_slots, newline=newline):
                    with tempfile.TemporaryDirectory() as temporary:
                        framework = Path(temporary)
                        source = framework / "runtime" / "src" / "gpu_fmv_hd.c"
                        source.parent.mkdir(parents=True)
                        source.write_bytes(stock_source(previous_slots, newline))

                        self.assertTrue(MODULE.ensure_external_fmv_ring_buffer(framework))
                        configured = source.read_bytes()
                        self.assertIn(b"#define FMV_RING         32" + newline, configured)
                        self.assertIn(b"#define FMV_WORKERS      1" + newline, configured)
                        self.assertIn(b"    uint64_t queue_order;" + newline, configured)
                        self.assertIn(b"static uint64_t s_queue_clock = 0;" + newline, configured)
                        self.assertIn(b"candidate->queue_order < oldest_queue_order", configured)
                        self.assertIn(b"s->queue_order = ++s_queue_clock;" + newline, configured)
                        self.assertIn(b"s_clock = s_queue_clock = 0;", configured)
                        self.assertNotIn(
                            b"                if (s_ring[i].state == 1) "
                            b"{ job = &s_ring[i]; break; }",
                            configured,
                        )
                        self.assertFalse(MODULE.ensure_external_fmv_ring_buffer(framework))
                        self.assertEqual(source.read_bytes(), configured)

                        bad_ring = configured.replace(
                            b"#define FMV_RING         32",
                            b"#define FMV_RING         96",
                            1,
                        )
                        source.write_bytes(bad_ring)
                        with self.assertRaisesRegex(RuntimeError, "Unexpected FMV ring definition"):
                            MODULE.ensure_external_fmv_ring_buffer(framework)

                        bad_workers = configured.replace(
                            b"#define FMV_WORKERS      1",
                            b"#define FMV_WORKERS      4",
                            1,
                        )
                        source.write_bytes(bad_workers)
                        with self.assertRaisesRegex(RuntimeError, "Unexpected FMV worker definition"):
                            MODULE.ensure_external_fmv_ring_buffer(framework)

                        bad_scheduler = configured.replace(
                            b"candidate->queue_order",
                            b"candidate->wrong_order",
                            1,
                        )
                        source.write_bytes(bad_scheduler)
                        with self.assertRaisesRegex(
                            RuntimeError, "Unexpected FMV worker queue FIFO dequeue"
                        ):
                            MODULE.ensure_external_fmv_ring_buffer(framework)

        with tempfile.TemporaryDirectory() as temporary:
            framework = Path(temporary)
            source = framework / "runtime" / "src" / "gpu_fmv_hd.c"
            source.parent.mkdir(parents=True)
            source.write_bytes(stock_source(32))
            self.assertTrue(MODULE.ensure_external_fmv_ring_buffer(framework))
            configured = source.read_bytes()
            self.assertIn(b"#define FMV_RING         32\r\n", configured)
            self.assertIn(b"#define FMV_WORKERS      1\r\n", configured)
            self.assertFalse(MODULE.ensure_external_fmv_ring_buffer(framework))
            self.assertEqual(source.read_bytes(), configured)

        ring_bytes = 32 * 720 * 540 * 4
        self.assertEqual(ring_bytes, 49_766_400)
        self.assertLess(ring_bytes, 256 * 1024 * 1024)

    def test_external_video_trace_reports_bounded_mp4_frame_progress(self):
        provider = (ROOT / "runtime/external_fmv_media_foundation.cpp").read_text(encoding="utf-8")
        self.assertIn("call_number <= (capture_enabled ? 128u : 4u)", provider)
        self.assertIn("uint32_t video_request_count = 0;", provider)
        self.assertIn("uint32_t video_success_count = 0;", provider)
        self.assertIn("video decode failed request=%u", provider)
        self.assertIn("video frame decoded request=%u success=%u frame=%u", provider)
        self.assertIn("if (success_ordinal <= 128u)", provider)
        self.assertIn("delta_pts=%lld seek=%u", provider)

    def test_aac_decode_diagnostics_report_the_exact_failure_stage(self):
        provider = (ROOT / "runtime/external_fmv_media_foundation.cpp").read_text(encoding="utf-8")
        for stage in (
            "open-source-reader",
            "select-audio-stream",
            "configure-pcm-output",
            "ReadSample",
            "ConvertToContiguousBuffer",
            "IMFMediaBuffer-Lock",
            "pcm-block-alignment",
            "pcm-sample-count-overflow",
            "short-at-end-of-stream",
            "short-before-end-of-stream",
        ):
            with self.subTest(stage=stage):
                self.assertIn(f'"{stage}"', provider)
        self.assertIn("stage=%s HRESULT=0x%08lX", provider)
        self.assertIn("decoded_frames=%llu expected_frames=%llu", provider)
        self.assertIn("read_iterations=%u eos=%u", provider)
        self.assertIn("native XA audio will be used", provider)

    def test_fmv_pack_list_parsers_accept_utf8_bom_and_whitespace(self):
        patch = (ROOT / "patches/upstream/psxrecomp-external-fmv.patch").read_text(encoding="utf-8")
        provider = (ROOT / "runtime/external_fmv_media_foundation.cpp").read_text(encoding="utf-8")
        self.assertIn("memmove(txt, txt + 3, len - 2u)", patch)
        self.assertIn("while (*line == ' ' || *line == '\\t') ++line;", patch)
        self.assertIn("line.erase(0, 3u);", provider)
        self.assertIn("static_cast<unsigned char>(line[0]) == 0xEFu", provider)
        self.assertIn('const char list_line[] =', patch)

    def test_dma_to_mdec_provenance_is_opt_in_and_halfword_exact(self):
        patch = (ROOT / "patches/upstream/psxrecomp-external-fmv.patch").read_text(encoding="utf-8")
        dma = patch.split("diff --git a/runtime/src/dma.c", 1)[1]
        dma = dma.split("diff --git ", 1)[0]
        self.assertIn("cdrom_dma_read_with_source(&source_lba, &source_generation)", dma)
        self.assertIn("psx_fmv_provenance_mark_cdrom_word(", dma)
        self.assertEqual(dma.count("psx_fmv_provenance_take_word("), 2)
        self.assertIn("mdec_dma_write_word_with_source(value, &source)", dma)
        self.assertIn("addr_step == 4 && !capture_source_tags", dma)
        mdec = patch.split("diff --git a/runtime/src/mdec.c", 1)[1]
        mdec = mdec.split("diff --git ", 1)[0]
        self.assertIn("mdec_input_source_store(mdec.input_count, source)", mdec)
        self.assertIn("mdec_publish_color_source(pos)", mdec)
        self.assertIn("consumed_halfwords > s_mdec_input_source_cap", mdec)
        test = patch.split("diff --git a/runtime/tests/test_mdec_mono_packing.c", 1)[1]
        test = test.split("diff --git ", 1)[0]
        self.assertIn("mixed stream generations reject colour provenance", test)
        self.assertIn("decreasing source LBA rejects colour provenance", test)

    def test_fmvhd003_capture_requires_exact_mdec_and_cd_end_events(self):
        patch = (ROOT / "patches/upstream/psxrecomp-external-fmv.patch").read_text(encoding="utf-8")
        gpu = patch.split("diff --git a/runtime/src/gpu_fmv_hd.c", 1)[1].split("diff --git ", 1)[0]
        self.assertIn("PSX_FMV_HD_CAPTURE_DIR", gpu)
        self.assertIn("source->decode_serial!=s_capture.last_decode_serial+1u", gpu)
        self.assertIn("source->first_lba<=s_capture.last_consumed_lba", gpu)
        self.assertIn("source->delivered_lba<=s_capture.last_frame_lba", gpu)
        self.assertIn("f->index_lba=source->delivered_lba", gpu)
        self.assertIn("image_hash==prev->image_hash", gpu)
        self.assertIn("gpu_fmv_hd_capture_note_eof", gpu)
        self.assertIn("gpu_fmv_hd_capture_poll_stream_end", gpu)
        self.assertIn("s_capture.end_requested=1", gpu)
        self.assertIn("FMVHD003", gpu)
        main = patch.split("diff --git a/runtime/src/main.cpp", 1)[1].split("diff --git ", 1)[0]
        self.assertIn("mdec_get_last_color_decode_source(&decoded_source)", main)
        self.assertIn("decoded_source.stream_generation", main)
        self.assertIn("decoded_source.valid", main)
        self.assertIn('std::getenv("PSX_FMV_HD_CAPTURE_DIR")', main)
        self.assertIn("capture_pipeline_idle", main)
        self.assertIn("psx_memory.h", patch.split("diff --git a/runtime/src/main.cpp", 1)[1].split("diff --git ", 1)[0])
        self.assertIn("gpu_fmv_hd_capture_needs_drain()", main)
        self.assertIn("cdrom_fmv_capture_generation_pending(generation)", main)
        self.assertIn("psx_fmv_provenance_count_words(generation)", main)
        self.assertIn("gpu_fmv_hd_capture_poll_stream_end(capture_decode_serial, capture_pipeline_idle)", main)
        self.assertIn("psx_frontend_on_savestate_loaded", main)
        self.assertIn("psx_frontend_on_rb_snap_loaded", main)
        self.assertEqual(main.count("gpu_fmv_hd_capture_abort();"), 2)
        memory = patch.split("diff --git a/runtime/src/memory.c", 1)[1].split("diff --git ", 1)[0]
        self.assertIn("psx_fmv_provenance_take_word", memory)
        self.assertIn("psx_fmv_provenance_count_words", memory)
        dma = patch.split("diff --git a/runtime/src/dma.c", 1)[1]
        self.assertEqual(dma.count("psx_fmv_provenance_take_word"), 2)
        cd = patch.split("diff --git a/runtime/src/cdrom.c", 1)[1].split("diff --git ", 1)[0]
        self.assertIn("gpu_fmv_hd_capture_note_eof", cd)
        self.assertIn("gpu_fmv_hd_capture_stream_end(s_stream_generation, s_setloc_lba, last_sector_lba)", cd)
        self.assertEqual(cd.count("gpu_fmv_hd_capture_stream_end(s_stream_generation, s_setloc_lba, last_sector_lba)"), 3)
        self.assertIn("if (new_setloc_lba != s_setloc_lba)", cd)
        self.assertIn("if (s_setloc_lba >= 0)", cd)
        self.assertIn("++s_stream_generation;", cd)
        self.assertIn("capture_known_stream", gpu)
        self.assertIn("s_capture_pending_stream_end", gpu)
        self.assertIn("s_capture_pending_stream_end", gpu[gpu.find("int gpu_fmv_hd_capture_needs_drain"):])
        self.assertIn("{ 55409, 69208, 1380u }", gpu)
        self.assertIn("{ 69209, 83008, 1380u }", gpu)
        self.assertIn("{ 83009, 88848, 584u }", gpu)
        capture_test = patch.split("diff --git a/runtime/tests/test_gpu_fmv_hd.cpp", 1)[1].split("diff --git ", 1)[0]
        self.assertIn("source->last_lba!=s_capture.expected_end_lba-1", gpu)
        self.assertIn("s_capture.end_requested=1", gpu)
        self.assertIn("last MDEC frame with exact SetLoc/end provenance", capture_test)
        self.assertIn("wrong final MDEC source LBA cannot produce FMVHD003", capture_test)
        self.assertIn("gpu_fmv_hd_capture_abort();", cd)
        self.assertIn("cdrom_fmv_capture_generation_pending", cd)
        cd_test = patch.split("diff --git a/runtime/tests/test_cdrom_sector_fifo.c", 1)[1].split("diff --git ", 1)[0]
        self.assertIn("pending_generation_clears_after_dma_drain", cd_test)
        self.assertIn("repeated_setloc_retries_preserve_fmv_stream_generation", cd_test)
        self.assertIn("same SetLoc while the asynchronous request is pending", cd_test)
        self.assertIn("const uint64_t after_stop_generation", cd_test)
        self.assertIn("psx_fmv_provenance_take_word", patch)
        self.assertIn("failed capture cannot resume", capture_test)
        self.assertIn("EOF received before the first native frame", capture_test)
        self.assertIn("stream without XA EOF never writes", capture_test)
        self.assertIn("pending EOF for new generation survives an old-stream identity change", capture_test)
        self.assertIn("explicit capture abort drops pending EOF", capture_test)
        self.assertIn("if(changed){", gpu)
        self.assertIn("s_capture_pending_eof=0;", gpu)
        self.assertIn("overlapping source-sector ranges cannot create an ambiguous frame index", capture_test)
        self.assertIn("non-increasing scanout LBA cannot create", capture_test)
        self.assertIn("same MDEC serial with changed scanout pixels aborts capture", capture_test)
        self.assertIn("unmapped pre-roll scanout is ignored", capture_test)
        self.assertIn("early stream end waits until at least two native frames", capture_test)
        self.assertIn("stream close waits for the final MDEC decode serial", capture_test)
        self.assertIn("final MDEC scanout is included before the drained stream index is written", capture_test)
        self.assertIn("late scanout keeps the source generation and pre-SetLoc stream start LBA", capture_test)
        self.assertIn("gpu_fmv_hd_capture_poll_stream_end", capture_test)
        fixture = patch.split("diff --git a/runtime/tests/test_ps1b109_xa_eof_model.c", 1)[1].split("diff --git ", 1)[0]
        self.assertIn("gpu_fmv_hd_capture_note_eof", fixture)
        self.assertIn("gpu_fmv_hd_capture_stream_end", fixture)
        self.assertIn("delivered XA EOF invokes the FMV capture boundary callback once", fixture)
        self.assertIn("XA EOF callback carries the exact delivered sector LBA", fixture)

    def test_capture_is_enabled_before_cd_dma_and_indexes_scanout_lba(self):
        patch = (ROOT / "patches/upstream/psxrecomp-external-fmv.patch").read_text(encoding="utf-8")
        memory = patch.split("diff --git a/runtime/src/memory.c", 1)[1].split("diff --git ", 1)[0]
        self.assertIn('getenv("PSX_FMV_HD_CAPTURE_DIR")', memory)
        self.assertIn("fmv_source_tracking_requested = psx_fmv_provenance_capture_enabled()", memory)
        self.assertIn("fmv_source_tracking_requested || (fmv_capture_dir && fmv_capture_dir[0])", memory)
        self.assertIn("psx_fmv_provenance_clear();", memory)
        provider = (ROOT / "runtime/external_fmv_media_foundation.cpp").read_text(encoding="utf-8")
        self.assertIn("uint32_t indexless_prepared = 0;", provider)
        self.assertIn("if (built_in_indexless) ++indexless_prepared;", provider)
        self.assertIn("if (indexless_prepared)", provider)
        self.assertIn("psx_fmv_provenance_capture_set_enabled(1)", provider)
        gpu = patch.split("diff --git a/runtime/src/gpu_fmv_hd.c", 1)[1].split("diff --git ", 1)[0]
        self.assertIn("fwrite(&s_capture.frames[i].index_lba", gpu)
        self.assertIn("f->index_lba<f->last_lba", gpu)
        self.assertIn("f->first_lba<=prev_source_end", gpu)

    def test_overlay_owned_overlap_requires_exact_pinned_patch(self):
        self.assertEqual(
            MODULE.EXPECTED_OVERLAY_PATCH_SHA256,
            "1c359a849c7acb1b4de6767e1e2e70453a82a0973d021cce6dd590ad3bfda0a5",
        )
        overlay = b"\n".join((
            b"diff --git a/runtime/src/memory.c b/runtime/src/memory.c",
            b"--- a/runtime/src/memory.c",
            b"+++ b/runtime/src/memory.c",
            b"",
        ))
        self.assertEqual(
            MODULE._overlay_patch_paths(overlay),
            {"runtime/src/memory.c"},
        )
        self.assertFalse(MODULE._verified_overlay_overlap(ROOT, {"runtime/src/memory.c"}))

    def test_path_traversal_is_rejected(self):
        bad = (
            "diff --git a/../../CMakeLists.txt b/../../CMakeLists.txt\n"
            "--- a/../../CMakeLists.txt\n+++ b/../../CMakeLists.txt\n"
        )
        with self.assertRaises(RuntimeError):
            MODULE.patch_paths(bad)

    def test_rename_is_rejected(self):
        bad = "diff --git a/runtime/src/a.c b/runtime/src/b.c\n"
        with self.assertRaises(RuntimeError):
            MODULE.patch_paths(bad)

    def test_empty_patch_is_rejected(self):
        with self.assertRaises(RuntimeError):
            MODULE.patch_paths("")

    def test_cosim_hook_insertion_handles_pristine_and_overlay_sources(self):
        same_line = (
            "        ram[s_inj_ram_phys] ^= s_inj_ram_xor; "
            "cosim_note_ram_write((uint32_t)s_inj_ram_phys, 1);\n"
        )
        split_lines = (
            "        ram[s_inj_ram_phys] ^= s_inj_ram_xor;\n"
            "        cosim_note_ram_write((uint32_t)s_inj_ram_phys, 1);\n"
        )
        hook = (
            "        psx_fmv_provenance_invalidate_physical_range("
            "(uint32_t)s_inj_ram_phys, 1u);\n"
        )
        for overlay_notify in (False, True):
            for split_call in (False, True):
                with self.subTest(overlay_notify=overlay_notify, split_call=split_call):
                    with tempfile.TemporaryDirectory() as temporary:
                        framework = Path(temporary)
                        source_dir = framework / "runtime" / "src"
                        source_dir.mkdir(parents=True)
                        source = source_dir / "cosim_state.c"
                        prefix = (
                            "        psx_overlay_ram_write_notify((uint32_t)s_inj_ram_phys, 1u);\n"
                            if overlay_notify else ""
                        )
                        writer = split_lines if split_call else same_line
                        source.write_text(
                            "void fixture(void) {\n"
                            "    if (s_inj_ram_phys >= 0) {\n"
                            + prefix + writer
                            + "        psx_kernel_bless_note_range((uint32_t)s_inj_ram_phys, 1u);\n"
                            "    }\n"
                            "}\n",
                            encoding="utf-8",
                        )
                        self.assertTrue(MODULE.ensure_cosim_fmv_provenance_hook(framework))
                        first = source.read_text(encoding="utf-8")
                        self.assertIn(writer + hook, first)
                        self.assertEqual(first.count(hook), 1)
                        self.assertEqual(first.count("psx_overlay_ram_write_notify"), int(overlay_notify))
                        self.assertFalse(MODULE.ensure_cosim_fmv_provenance_hook(framework))
                        self.assertEqual(source.read_text(encoding="utf-8"), first)


    def test_cosim_hook_refuses_missing_or_ambiguous_raw_writer(self):
        bodies = (
            "void fixture(void) {}\n",
            "void fixture(void) {\n"
            "        ram[s_inj_ram_phys] ^= s_inj_ram_xor; cosim_note_ram_write((uint32_t)s_inj_ram_phys, 1);\n"
            "        ram[s_inj_ram_phys] ^= s_inj_ram_xor; cosim_note_ram_write((uint32_t)s_inj_ram_phys, 1);\n"
            "}\n",
        )
        for body in bodies:
            with self.subTest(body=body):
                with tempfile.TemporaryDirectory() as temporary:
                    framework = Path(temporary)
                    source_dir = framework / "runtime" / "src"
                    source_dir.mkdir(parents=True)
                    (source_dir / "cosim_state.c").write_text(body, encoding="utf-8")
                    with self.assertRaises(RuntimeError):
                        MODULE.ensure_cosim_fmv_provenance_hook(framework)


    def test_shared_overlay_fmv_paths_match_the_pinned_patch_archives(self):
        previous = (ROOT / "patches/upstream/psxrecomp-external-fmv-previous-32d1c4.patch").read_bytes()
        previous_paths = MODULE.patch_paths(previous.decode("utf-8"))
        archive = (ROOT / MODULE.OVERLAY_PATCH_ARCHIVE).read_bytes().strip()
        overlay = gzip.decompress(base64.b64decode(archive, validate=True))
        overlay_paths = MODULE._overlay_patch_paths(overlay)
        self.assertEqual(
            previous_paths & overlay_paths,
            MODULE.OVERLAY_SHARED_FMV_PATHS,
        )
        self.assertEqual(
            MODULE.OVERLAY_SHARED_FMV_PATHS,
            {
                "runtime/src/memory.c",
                "runtime/src/overlay_loader.c",
                "runtime/tests/test_psx_ram_runtime_map.c",
            },
        )

    def test_shared_fmv_additions_are_verified_without_removing_overlay_lines(self):
        with tempfile.TemporaryDirectory() as temporary:
            framework = Path(temporary)
            target = framework / "runtime/src/memory.c"
            target.parent.mkdir(parents=True)
            target.write_text(
                "int base = 1;\n"
                "int overlay_watch = 1;\n"
                "void fmv_provenance(void) {}\n",
                encoding="utf-8",
            )
            patch = (
                "diff --git a/runtime/src/memory.c b/runtime/src/memory.c\n"
                "--- a/runtime/src/memory.c\n"
                "+++ b/runtime/src/memory.c\n"
                "@@ -1 +1,3 @@\n"
                " int base = 1;\n"
                "+int overlay_watch = 1;\n"
                "+void fmv_provenance(void) {}\n"
            )
            self.assertTrue(MODULE._patch_added_lines_present(
                framework, patch, {"runtime/src/memory.c"}
            ))
            target.write_text(
                "int base = 1;\n"
                "int overlay_watch = 1;\n",
                encoding="utf-8",
            )
            self.assertFalse(MODULE._patch_added_lines_present(
                framework, patch, {"runtime/src/memory.c"}
            ))

    def test_replace_patch_layer_updates_only_reviewed_changed_sections(self):
        old_patch = (
            "diff --git a/runtime/value.c b/runtime/value.c\n"
            "--- a/runtime/value.c\n+++ b/runtime/value.c\n"
            "@@ -1 +1 @@\n-int value = 1;\n+int value = 2;\n"
            "diff --git a/runtime/shared.c b/runtime/shared.c\n"
            "--- a/runtime/shared.c\n+++ b/runtime/shared.c\n"
            "@@ -1,2 +1,3 @@\n"
            " int base = 1;\n"
            " int overlay_marker = 1;\n"
            "+int fmv_marker = 1;\n"
            "diff --git a/runtime/src/main.cpp b/runtime/src/main.cpp\n"
            "--- a/runtime/src/main.cpp\n+++ b/runtime/src/main.cpp\n"
            "@@ -1 +1 @@\n-int main_value = 1;\n+int main_value = 2;\n"
        )
        new_patch = (
            "diff --git a/runtime/value.c b/runtime/value.c\n"
            "--- a/runtime/value.c\n+++ b/runtime/value.c\n"
            "@@ -1 +1 @@\n-int value = 1;\n+int value = 3;\n"
            "diff --git a/runtime/shared.c b/runtime/shared.c\n"
            "--- a/runtime/shared.c\n+++ b/runtime/shared.c\n"
            "@@ -1,2 +1,3 @@\n"
            " int base = 1;\n"
            " int overlay_marker = 1;\n"
            "+int fmv_marker = 1;\n"
            "diff --git a/runtime/src/main.cpp b/runtime/src/main.cpp\n"
            "--- a/runtime/src/main.cpp\n+++ b/runtime/src/main.cpp\n"
            "@@ -1 +1 @@\n-int main_value = 1;\n+int main_value = 2;\n"
        )
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            (repo / "runtime/src").mkdir(parents=True)
            (repo / "runtime").mkdir(exist_ok=True)
            (repo / "runtime/value.c").write_text("int value = 1;\n", encoding="utf-8")
            (repo / "runtime/shared.c").write_text("int base = 1;\n", encoding="utf-8")
            (repo / "runtime/src/main.cpp").write_text("int main_value = 1;\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "EsVb tests"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.invalid"], check=True)
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-qm", "base"], check=True)

            overlay_patch = (
                "diff --git a/runtime/shared.c b/runtime/shared.c\n"
                "--- a/runtime/shared.c\n+++ b/runtime/shared.c\n"
                "@@ -1 +1,2 @@\n"
                " int base = 1;\n"
                "+int overlay_marker = 1;\n"
            )
            subprocess.run(
                ["git", "-C", str(repo), "apply", "-"],
                input=overlay_patch, text=True, check=True,
            )
            subprocess.run(
                ["git", "-C", str(repo), "apply", "-"],
                input=old_patch, text=True, check=True,
            )

            self.assertTrue(MODULE._replace_patch_layer(
                repo, old_patch, new_patch,
                excluded_paths={"runtime/src/main.cpp", "runtime/shared.c"},
                expected_changed_paths={"runtime/value.c"},
            ))
            self.assertEqual(
                (repo / "runtime/value.c").read_text(encoding="utf-8"),
                "int value = 3;\n",
            )
            self.assertEqual(
                (repo / "runtime/shared.c").read_text(encoding="utf-8"),
                "int base = 1;\nint overlay_marker = 1;\nint fmv_marker = 1;\n",
            )
            self.assertEqual(
                (repo / "runtime/src/main.cpp").read_text(encoding="utf-8"),
                "int main_value = 2;\n",
            )

    def test_replace_patch_layer_default_still_replays_unchanged_sections(self):
        previous_patch = (
            "diff --git a/runtime/value.c b/runtime/value.c\n"
            "--- a/runtime/value.c\n+++ b/runtime/value.c\n"
            "@@ -1 +1 @@\n-int value = 1;\n+int value = 2;\n"
            "diff --git a/runtime/shared.c b/runtime/shared.c\n"
            "--- a/runtime/shared.c\n+++ b/runtime/shared.c\n"
            "@@ -1 +1,2 @@\n int base = 1;\n+int marker = 1;\n"
        )
        current_patch = (
            "diff --git a/runtime/value.c b/runtime/value.c\n"
            "--- a/runtime/value.c\n+++ b/runtime/value.c\n"
            "@@ -1 +1 @@\n-int value = 1;\n+int value = 3;\n"
            "diff --git a/runtime/shared.c b/runtime/shared.c\n"
            "--- a/runtime/shared.c\n+++ b/runtime/shared.c\n"
            "@@ -1 +1,2 @@\n int base = 1;\n+int marker = 1;\n"
        )
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            (repo / "runtime").mkdir()
            value = repo / "runtime/value.c"
            shared = repo / "runtime/shared.c"
            value.write_text("int value = 1;\n", encoding="utf-8")
            shared.write_text("int base = 1;\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "EsVb tests"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.invalid"], check=True)
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-qm", "base"], check=True)
            subprocess.run(
                ["git", "-C", str(repo), "apply", "-"],
                input=previous_patch, text=True, check=True,
            )

            # The legacy full-layer mode intentionally also replays unchanged sections.
            self.assertTrue(MODULE._replace_patch_layer(
                repo, previous_patch, current_patch
            ))
            self.assertEqual(value.read_text(encoding="utf-8"), "int value = 3;\n")
            self.assertEqual(
                shared.read_text(encoding="utf-8"),
                "int base = 1;\nint marker = 1;\n",
            )

    def test_git_apply_timeout_reports_operation_and_target(self):
        patch = (
            "diff --git a/runtime/src/gpu.c b/runtime/src/gpu.c\n"
            "--- a/runtime/src/gpu.c\n+++ b/runtime/src/gpu.c\n"
            "@@ -1 +1 @@\n-int value = 0;\n+int value = 1;\n"
        )
        with mock.patch.object(
            MODULE.subprocess,
            "run",
            side_effect=subprocess.TimeoutExpired(
                cmd=["git"], timeout=MODULE.GIT_APPLY_TIMEOUT_SECONDS
            ),
        ) as run:
            with self.assertRaisesRegex(
                RuntimeError,
                r"git apply reverse-check exceeded 30 seconds for: runtime/src/gpu.c",
            ):
                MODULE._git_apply_patch(
                    Path("unused"), patch, reverse=True, check=True
                )
        self.assertEqual(
            run.call_args.kwargs["timeout"], MODULE.GIT_APPLY_TIMEOUT_SECONDS
        )

    def test_patch_section_hunk_classifier_prefers_exact_complete_file_revision(self):
        path = "runtime/src/gpu.c"
        old_patch = (
            f"diff --git a/{path} b/{path}\n"
            f"--- a/{path}\n+++ b/{path}\n"
            "@@ -1,3 +1,5 @@\n"
            " int before = 0;\n"
            "-int first = 0;\n"
            "+int first = 1;\n"
            "+int old_helper_a = 0;\n"
            "+int old_helper_b = 0;\n"
            " int gap1 = 0;\n"
            "@@ -6,3 +8,3 @@\n"
            " int gap4 = 0;\n"
            "-int second = 0;\n"
            "+int second = 1;\n"
            " int after = 0;\n"
        )
        current_patch = (
            f"diff --git a/{path} b/{path}\n"
            f"--- a/{path}\n+++ b/{path}\n"
            "@@ -1,3 +1,5 @@\n"
            " int before = 0;\n"
            "-int first = 0;\n"
            "+int first = 2;\n"
            "+int current_helper_a = 0;\n"
            "+int current_helper_b = 0;\n"
            " int gap1 = 0;\n"
            "@@ -6,3 +8,3 @@\n"
            " int gap4 = 0;\n"
            "-int second = 0;\n"
            "+int second = 2;\n"
            " int after = 0;\n"
        )
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            source = repo / "runtime/src"
            source.mkdir(parents=True)
            gpu = source / "gpu.c"
            gpu.write_text(
                "int before = 0;\n"
                "int first = 0;\n"
                "int gap1 = 0;\n"
                "int gap2 = 0;\n"
                "int gap3 = 0;\n"
                "int gap4 = 0;\n"
                "int second = 0;\n"
                "int after = 0;\n",
                encoding="utf-8",
            )
            subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "EsVb tests"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.invalid"], check=True)
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-qm", "base"], check=True)
            subprocess.run(
                ["git", "-C", str(repo), "apply", "-"],
                input=old_patch, text=True, check=True,
            )

            with mock.patch.object(
                MODULE, "_git_apply_patch", wraps=MODULE._git_apply_patch
            ) as apply_patch:
                self.assertEqual(
                    MODULE._classify_patch_section_hunks(
                        repo, old_patch, current_patch, path
                    ),
                    ({0, 1}, set()),
                )
                # The complete two-hunk section is checked as a unit. The
                # later hunk is not independently probed at a stale offset.
                self.assertEqual(apply_patch.call_count, 2)
                self.assertTrue(all(
                    call.args[1].count("@@ ") == 2
                    for call in apply_patch.call_args_list
                ))

            self.assertTrue(MODULE._replace_patch_hunk_layer(
                repo, old_patch, current_patch, {path: {0, 1}}
            ))
            current_section = MODULE._patch_subset(current_patch, {path})
            self.assertEqual(
                MODULE._git_apply_patch(
                    repo, current_section, reverse=True, check=True
                ).returncode,
                0,
            )
            updated = gpu.read_text(encoding="utf-8")
            self.assertIn("int first = 2;\n", updated)
            self.assertIn("int second = 2;\n", updated)
            self.assertIn("int current_helper_a = 0;\n", updated)

    def test_patch_section_hunk_classifier_skips_unchanged_context_and_rolls_back(self):
        path = "runtime/src/gpu.c"
        old_patch = (
            f"diff --git a/{path} b/{path}\n"
            f"--- a/{path}\n+++ b/{path}\n"
            "@@ -1,3 +1,3 @@\n"
            " int before = 0;\n"
            "-int stable = 0;\n+int stable = 1;\n"
            " int gap1 = 0;\n"
            "@@ -6,3 +6,3 @@\n"
            " int gap4 = 0;\n"
            "-int changed = 0;\n+int changed = 1;\n"
            " int after = 0;\n"
        )
        current_patch = (
            f"diff --git a/{path} b/{path}\n"
            f"--- a/{path}\n+++ b/{path}\n"
            "@@ -1,3 +1,3 @@\n"
            " int before = 0;\n"
            "-int stable = 0;\n+int stable = 1;\n"
            " int gap1 = 0;\n"
            "@@ -6,3 +6,3 @@\n"
            " int gap4 = 0;\n"
            "-int changed = 0;\n+int changed = 2;\n"
            " int after = 0;\n"
        )
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            source = repo / "runtime/src"
            source.mkdir(parents=True)
            gpu = source / "gpu.c"
            original = (
                "int before = 0;\n"
                "int stable = 0;\n"
                "int gap1 = 0;\n"
                "int gap2 = 0;\n"
                "int gap3 = 0;\n"
                "int gap4 = 0;\n"
                "int changed = 0;\n"
                "int after = 0;\n"
            )
            gpu.write_text(original, encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "EsVb tests"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.invalid"], check=True)
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-qm", "base"], check=True)
            subprocess.run(
                ["git", "-C", str(repo), "apply", "-"],
                input=old_patch, text=True, check=True,
            )

            # The unchanged hunk has local drift. It is not a migration
            # candidate, but final whole-patch validation must catch it.
            gpu.write_text(
                gpu.read_text(encoding="utf-8").replace(
                    "int stable = 1;", "int stable = 99;"
                ),
                encoding="utf-8",
            )
            with mock.patch.object(
                MODULE, "_git_apply_patch", wraps=MODULE._git_apply_patch
            ) as apply_patch:
                self.assertEqual(
                    MODULE._classify_patch_section_hunks(
                        repo, old_patch, current_patch, path
                    ),
                    ({1}, set()),
                )
                # Only the one changed hunk is probed, against both versions.
                self.assertEqual(apply_patch.call_count, 2)
            before_migration = gpu.read_text(encoding="utf-8")
            self.assertFalse(MODULE._replace_patch_hunk_layer(
                repo, old_patch, current_patch, {path: {1}},
                post_verify_patch=current_patch,
            ))
            self.assertEqual(gpu.read_text(encoding="utf-8"), before_migration)

    def test_patch_section_hunk_classifier_migrates_exact_mixed_hunks(self):
        path = "runtime/src/gpu.c"
        old_patch = (
            f"diff --git a/{path} b/{path}\n"
            f"--- a/{path}\n+++ b/{path}\n"
            "@@ -1,3 +1,3 @@\n"
            " int before = 0;\n"
            "-int first = 0;\n+int first = 1;\n"
            " int gap1 = 0;\n"
            "@@ -6,3 +6,3 @@\n"
            " int gap4 = 0;\n"
            "-int second = 0;\n+int second = 1;\n"
            " int after = 0;\n"
        )
        current_patch = (
            f"diff --git a/{path} b/{path}\n"
            f"--- a/{path}\n+++ b/{path}\n"
            "@@ -1,3 +1,3 @@\n"
            " int before = 0;\n"
            "-int first = 0;\n+int first = 2;\n"
            " int gap1 = 0;\n"
            "@@ -6,3 +6,3 @@\n"
            " int gap4 = 0;\n"
            "-int second = 0;\n+int second = 2;\n"
            " int after = 0;\n"
        )
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            source = repo / "runtime/src"
            source.mkdir(parents=True)
            gpu = source / "gpu.c"
            gpu.write_text(
                "int before = 0;\n"
                "int first = 0;\n"
                "int gap1 = 0;\n"
                "int gap2 = 0;\n"
                "int gap3 = 0;\n"
                "int gap4 = 0;\n"
                "int second = 0;\n"
                "int after = 0;\n",
                encoding="utf-8",
            )
            subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "EsVb tests"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.invalid"], check=True)
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-qm", "base"], check=True)
            subprocess.run(
                ["git", "-C", str(repo), "apply", "-"],
                input=old_patch, text=True, check=True,
            )

            # Simulate an interrupted migration inside one file: first hunk is
            # current, second hunk still carries the archived previous version.
            old_first = MODULE._patch_subset_hunks(old_patch, {path: {0}})
            current_first = MODULE._patch_subset_hunks(current_patch, {path: {0}})
            subprocess.run(
                ["git", "-C", str(repo), "apply", "--reverse", "-"],
                input=old_first, text=True, check=True,
            )
            subprocess.run(
                ["git", "-C", str(repo), "apply", "-"],
                input=current_first, text=True, check=True,
            )
            self.assertEqual(
                MODULE._classify_patch_section_hunks(
                    repo, old_patch, current_patch, path
                ),
                ({1}, {0}),
            )

            self.assertTrue(MODULE._replace_patch_hunk_layer(
                repo, old_patch, current_patch, {path: {1}}
            ))
            current_section = MODULE._patch_subset(current_patch, {path})
            self.assertEqual(
                MODULE._git_apply_patch(
                    repo, current_section, reverse=True, check=True
                ).returncode,
                0,
            )
            self.assertIn("int first = 2;\n", gpu.read_text(encoding="utf-8"))
            self.assertIn("int second = 2;\n", gpu.read_text(encoding="utf-8"))

            # A local edit inside a patched hunk is neither pinned version.
            gpu.write_text(
                gpu.read_text(encoding="utf-8").replace(
                    "int first = 2;", "int first = 99;"
                ),
                encoding="utf-8",
            )
            self.assertIsNone(
                MODULE._classify_patch_section_hunks(
                    repo, old_patch, current_patch, path
                )
            )
    def test_real_gpu_fmv_archive_migrates_mixed_hunks_with_original_coordinates(self):
        path = "runtime/tests/test_gpu_fmv_hd.cpp"
        previous_patch = (
            ROOT / "patches/upstream/psxrecomp-external-fmv-previous-32d1c4.patch"
        ).read_text(encoding="utf-8")
        current_patch = (
            ROOT / "patches/upstream/psxrecomp-external-fmv.patch"
        ).read_text(encoding="utf-8")
        previous_section = MODULE._patch_subset(previous_patch, {path})
        current_section = MODULE._patch_subset(current_patch, {path})
        self.assertTrue(previous_section)
        self.assertTrue(current_section)

        fixture = (
            ROOT / "tools/port/tests/fixtures/psxrecomp-b55dd44151ba76cc5c2d8ba8ee32cec34e527300-test_gpu_fmv_hd.cpp"
        )
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            gpu = repo / path
            gpu.parent.mkdir(parents=True)
            gpu.write_text(fixture.read_text(encoding="utf-8"), encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "EsVb tests"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.invalid"], check=True)
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-qm", "pinned PSXRecomp source"], check=True)
            subprocess.run(
                ["git", "-C", str(repo), "apply", "-"],
                input=previous_section, text=True, check=True,
            )

            # Reproduce the actual CMake failure: the first hunk is already
            # current, while the much later second hunk is still archived.
            previous_first = MODULE._patch_subset_hunks(previous_patch, {path: {0}})
            current_first = MODULE._patch_subset_hunks(current_patch, {path: {0}})
            subprocess.run(
                ["git", "-C", str(repo), "apply", "--reverse", "-"],
                input=previous_first, text=True, check=True,
            )
            subprocess.run(
                ["git", "-C", str(repo), "apply", "-"],
                input=current_first, text=True, check=True,
            )

            self.assertEqual(
                MODULE._classify_patch_section_hunks(
                    repo, previous_patch, current_patch, path
                ),
                ({1}, {0}),
            )
            self.assertTrue(MODULE._replace_patch_hunk_layer(
                repo, previous_patch, current_patch, {path: {1}},
                post_verify_patch=current_section,
            ))
            self.assertEqual(
                MODULE._git_apply_patch(
                    repo, current_section, reverse=True, check=True
                ).returncode,
                0,
            )
            migrated = gpu.read_text(encoding="utf-8")
            self.assertIn("external audio sectors", migrated)
            self.assertIn("endgame SetLoc selects frame 583", migrated)
            self.assertNotIn(
                "PASS FMV bounds, lifecycle and guest timeline\\n",
                migrated,
            )

    def test_patch_section_hybrid_migration_recalculates_offsets_after_length_change(self):
        path = "runtime/src/gpu.c"
        old_patch = (
            f"diff --git a/{path} b/{path}\n"
            f"--- a/{path}\n+++ b/{path}\n"
            "@@ -1,3 +1,4 @@\n"
            " int before = 0;\n"
            "-int first = 0;\n+int first = 1;\n"
            "+int previous_extra = 1;\n"
            " int gap1 = 0;\n"
            "@@ -6,3 +8,3 @@\n"
            " int gap4 = 0;\n"
            "-int second = 0;\n+int second = 1;\n"
            " int after = 0;\n"
        )
        current_patch = (
            f"diff --git a/{path} b/{path}\n"
            f"--- a/{path}\n+++ b/{path}\n"
            "@@ -1,3 +1,6 @@\n"
            " int before = 0;\n"
            "-int first = 0;\n+int first = 2;\n"
            "+int current_extra_a = 1;\n"
            "+int current_extra_b = 2;\n"
            "+int current_extra_c = 3;\n"
            " int gap1 = 0;\n"
            "@@ -6,3 +8,3 @@\n"
            " int gap4 = 0;\n"
            "-int second = 0;\n+int second = 2;\n"
            " int after = 0;\n"
        )
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            source = repo / "runtime/src"
            source.mkdir(parents=True)
            gpu = source / "gpu.c"
            gpu.write_text(
                "int before = 0;\n"
                "int first = 0;\n"
                "int gap1 = 0;\n"
                "int gap2 = 0;\n"
                "int gap3 = 0;\n"
                "int gap4 = 0;\n"
                "int second = 0;\n"
                "int after = 0;\n",
                encoding="utf-8",
            )
            subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "EsVb tests"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.invalid"], check=True)
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-qm", "base"], check=True)
            subprocess.run(
                ["git", "-C", str(repo), "apply", "-"],
                input=old_patch, text=True, check=True,
            )

            # Simulate the Windows failure: the first hunk is current and
            # longer, while the later hunk still carries its legacy body.
            old_first = MODULE._patch_subset_hunks(old_patch, {path: {0}})
            current_first = MODULE._patch_subset_hunks(current_patch, {path: {0}})
            subprocess.run(
                ["git", "-C", str(repo), "apply", "--reverse", "-"],
                input=old_first, text=True, check=True,
            )
            subprocess.run(
                ["git", "-C", str(repo), "apply", "-"],
                input=current_first, text=True, check=True,
            )

            self.assertEqual(
                MODULE._classify_patch_section_hunks(
                    repo, old_patch, current_patch, path
                ),
                ({1}, {0}),
            )
            self.assertTrue(MODULE._replace_patch_hunk_layer(
                repo, old_patch, current_patch, {path: {1}},
                post_verify_patch=current_patch,
            ))
            current_section = MODULE._patch_subset(current_patch, {path})
            self.assertEqual(
                MODULE._git_apply_patch(
                    repo, current_section, reverse=True, check=True
                ).returncode,
                0,
            )
            contents = gpu.read_text(encoding="utf-8")
            self.assertIn("int first = 2;\n", contents)
            self.assertIn("int current_extra_c = 3;\n", contents)
            self.assertIn("int second = 2;\n", contents)
            self.assertNotIn("previous_extra", contents)

    def test_patch_section_revision_classifier_handles_hybrid_exact_stack(self):
        previous_patch = (
            "diff --git a/runtime/src/gpu.c b/runtime/src/gpu.c\n"
            "--- a/runtime/src/gpu.c\n+++ b/runtime/src/gpu.c\n"
            "@@ -1 +1 @@\n-int value = 0;\n+int value = 1;\n"
            "diff --git a/runtime/src/mdec.c b/runtime/src/mdec.c\n"
            "--- a/runtime/src/mdec.c\n+++ b/runtime/src/mdec.c\n"
            "@@ -1 +1 @@\n-int value = 0;\n+int value = 1;\n"
        )
        current_patch = (
            "diff --git a/runtime/src/gpu.c b/runtime/src/gpu.c\n"
            "--- a/runtime/src/gpu.c\n+++ b/runtime/src/gpu.c\n"
            "@@ -1 +1 @@\n-int value = 0;\n+int value = 2;\n"
            "diff --git a/runtime/src/mdec.c b/runtime/src/mdec.c\n"
            "--- a/runtime/src/mdec.c\n+++ b/runtime/src/mdec.c\n"
            "@@ -1 +1 @@\n-int value = 0;\n+int value = 2;\n"
        )
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            source = repo / "runtime/src"
            source.mkdir(parents=True)
            gpu = source / "gpu.c"
            mdec = source / "mdec.c"
            gpu.write_text("int value = 0;\n", encoding="utf-8")
            mdec.write_text("int value = 0;\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "EsVb tests"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.invalid"], check=True)
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-qm", "base"], check=True)
            subprocess.run(
                ["git", "-C", str(repo), "apply", "-"],
                input=previous_patch, text=True, check=True,
            )

            # Simulate a prior partial migration: GPU is current, MDEC is legacy.
            old_gpu = MODULE._patch_subset(previous_patch, {"runtime/src/gpu.c"})
            new_gpu = MODULE._patch_subset(current_patch, {"runtime/src/gpu.c"})
            subprocess.run(
                ["git", "-C", str(repo), "apply", "--reverse", "-"],
                input=old_gpu, text=True, check=True,
            )
            subprocess.run(
                ["git", "-C", str(repo), "apply", "-"],
                input=new_gpu, text=True, check=True,
            )
            self.assertEqual(
                MODULE._classify_patch_section_revision(
                    repo, previous_patch, current_patch, "runtime/src/gpu.c"
                ),
                "current",
            )
            self.assertEqual(
                MODULE._classify_patch_section_revision(
                    repo, previous_patch, current_patch, "runtime/src/mdec.c"
                ),
                "previous",
            )

            mdec.write_text("int value = 99;\n", encoding="utf-8")
            self.assertIsNone(
                MODULE._classify_patch_section_revision(
                    repo, previous_patch, current_patch, "runtime/src/mdec.c"
                )
            )

    def test_replace_patch_layer_can_update_only_legacy_subset(self):
        previous_patch = (
            "diff --git a/runtime/value.c b/runtime/value.c\n"
            "--- a/runtime/value.c\n+++ b/runtime/value.c\n"
            "@@ -1 +1 @@\n-int value = 1;\n+int value = 2;\n"
            "diff --git a/runtime/value2.c b/runtime/value2.c\n"
            "--- a/runtime/value2.c\n+++ b/runtime/value2.c\n"
            "@@ -1 +1 @@\n-int value = 1;\n+int value = 2;\n"
        )
        current_patch = (
            "diff --git a/runtime/value.c b/runtime/value.c\n"
            "--- a/runtime/value.c\n+++ b/runtime/value.c\n"
            "@@ -1 +1 @@\n-int value = 1;\n+int value = 3;\n"
            "diff --git a/runtime/value2.c b/runtime/value2.c\n"
            "--- a/runtime/value2.c\n+++ b/runtime/value2.c\n"
            "@@ -1 +1 @@\n-int value = 1;\n+int value = 3;\n"
        )
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            (repo / "runtime").mkdir()
            value = repo / "runtime/value.c"
            value2 = repo / "runtime/value2.c"
            value.write_text("int value = 1;\n", encoding="utf-8")
            value2.write_text("int value = 1;\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "EsVb tests"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.invalid"], check=True)
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-qm", "base"], check=True)
            subprocess.run(
                ["git", "-C", str(repo), "apply", "-"],
                input=previous_patch, text=True, check=True,
            )

            # Put value2 on the current revision; only value.c remains legacy.
            old_value2 = MODULE._patch_subset(previous_patch, {"runtime/value2.c"})
            new_value2 = MODULE._patch_subset(current_patch, {"runtime/value2.c"})
            subprocess.run(
                ["git", "-C", str(repo), "apply", "--reverse", "-"],
                input=old_value2, text=True, check=True,
            )
            subprocess.run(
                ["git", "-C", str(repo), "apply", "-"],
                input=new_value2, text=True, check=True,
            )

            self.assertTrue(MODULE._replace_patch_layer(
                repo, previous_patch, current_patch,
                expected_changed_paths={"runtime/value.c", "runtime/value2.c"},
                replace_paths={"runtime/value.c"},
            ))
            self.assertEqual(value.read_text(encoding="utf-8"), "int value = 3;\n")
            self.assertEqual(value2.read_text(encoding="utf-8"), "int value = 3;\n")

    def test_previous_external_fmv_patch_archive_digest_matches_pin(self):
        previous = ROOT / MODULE.PREVIOUS_EXTERNAL_FMV_PATCH_RELATIVE
        raw = previous.read_bytes()
        self.assertEqual(
            hashlib.sha256(MODULE.normalize_patch_bytes(raw)).hexdigest(),
            MODULE.EXPECTED_PREVIOUS_EXTERNAL_FMV_PATCH_SHA256,
        )
        previous_paths = MODULE.patch_paths(raw.decode("utf-8"))
        current_paths = MODULE.patch_paths(
            (ROOT / "patches/upstream/psxrecomp-external-fmv.patch").read_text(encoding="utf-8")
        )
        self.assertEqual(previous_paths, current_paths)
        old_sections = MODULE._patch_sections_by_path(
            previous.read_text(encoding="utf-8")
        )
        current_sections = MODULE._patch_sections_by_path(
            (ROOT / "patches/upstream/psxrecomp-external-fmv.patch").read_text(
                encoding="utf-8"
            )
        )
        changed_paths = {
            path for path in old_sections
            if old_sections[path] != current_sections[path]
        }
        self.assertEqual(changed_paths, MODULE.LEGACY_EXTERNAL_FMV_CHANGED_PATHS)

    def test_verified_previous_patch_layer_upgrades_without_touching_excluded_main(self):
        old_patch = (
            "diff --git a/runtime/value.c b/runtime/value.c\n"
            "--- a/runtime/value.c\n+++ b/runtime/value.c\n"
            "@@ -1 +1 @@\n-int value = 1;\n+int value = 2;\n"
            "diff --git a/runtime/src/main.cpp b/runtime/src/main.cpp\n"
            "--- a/runtime/src/main.cpp\n+++ b/runtime/src/main.cpp\n"
            "@@ -1 +1 @@\n-int main_value = 1;\n+int main_value = 2;\n"
        )
        new_patch = (
            "diff --git a/runtime/value.c b/runtime/value.c\n"
            "--- a/runtime/value.c\n+++ b/runtime/value.c\n"
            "@@ -1 +1 @@\n-int value = 1;\n+int value = 3;\n"
            "diff --git a/runtime/src/main.cpp b/runtime/src/main.cpp\n"
            "--- a/runtime/src/main.cpp\n+++ b/runtime/src/main.cpp\n"
            "@@ -1 +1 @@\n-int main_value = 1;\n+int main_value = 2;\n"
        )
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "EsVb tests"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.invalid"], check=True)
            (repo / "runtime/src").mkdir(parents=True)
            (repo / "runtime/value.c").write_text("int value = 1;\n", encoding="utf-8")
            (repo / "runtime/src/main.cpp").write_text("int main_value = 1;\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-qm", "base"], check=True)
            subprocess.run(
                ["git", "-C", str(repo), "apply", "-"],
                input=old_patch, text=True, check=True,
            )
            self.assertTrue(MODULE._replace_patch_layer(
                repo, old_patch, new_patch, excluded_paths={"runtime/src/main.cpp"},
                expected_changed_paths={"runtime/value.c"},
            ))
            self.assertEqual((repo / "runtime/value.c").read_text(encoding="utf-8"), "int value = 3;\n")
            self.assertEqual((repo / "runtime/src/main.cpp").read_text(encoding="utf-8"), "int main_value = 2;\n")
            current_without_main = new_patch.split("diff --git a/runtime/src/main.cpp",1)[0]
            self.assertEqual(
                subprocess.run(
                    ["git", "-C", str(repo), "apply", "--reverse", "--check", "-"],
                    input=current_without_main,
                    text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                ).returncode,
                0,
            )

    def test_previous_patch_upgrade_refuses_a_modified_hunk_without_writing(self):
        old_patch = (
            "diff --git a/runtime/value.c b/runtime/value.c\n"
            "--- a/runtime/value.c\n+++ b/runtime/value.c\n"
            "@@ -1 +1 @@\n-int value = 1;\n+int value = 2;\n"
        )
        new_patch = (
            "diff --git a/runtime/value.c b/runtime/value.c\n"
            "--- a/runtime/value.c\n+++ b/runtime/value.c\n"
            "@@ -1 +1 @@\n-int value = 1;\n+int value = 3;\n"
        )
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "EsVb tests"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.invalid"], check=True)
            (repo / "runtime").mkdir()
            (repo / "runtime/value.c").write_text("int value = 1;\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-qm", "base"], check=True)
            subprocess.run(["git", "-C", str(repo), "apply", "-"], input=old_patch, text=True, check=True)
            (repo / "runtime/value.c").write_text("int value = 99;\n", encoding="utf-8")
            self.assertFalse(MODULE._replace_patch_layer(repo, old_patch, new_patch))
            self.assertEqual((repo / "runtime/value.c").read_text(encoding="utf-8"), "int value = 99;\n")




    def test_indexless_fmv_semantic_markers_are_required(self):
        gpu = (
            "if (setloc_lba == starts[i] || setloc_lba == starts[i] - 1)\n"
            "static const int32_t starts[] = { 55409, 69209, 83009 };\n"
            "int gpu_fmv_hd_get_stella_source_frame(\n"
            "gpu_fmv_hd_get_stella_source_frame(\n"
        )
        gpu_test = (
            "gpu_fmv_hd_get_stella_source_frame(55409, 55409, 55418, &source_frame)\n"
            "gpu_fmv_hd_get_stella_source_frame(69209, 69209, 69218, &source_frame)\n"
            "gpu_fmv_hd_get_stella_source_frame(83009, 88839, 88847, &source_frame)\n"
            "gpu_fmv_hd_get_stella_source_frame(55409, 55410, 55418, &source_frame)\n"
            "SetLoc 55408 pre-roll selects external MP4 frame zero without index.bin\n"
        )
        self.assertTrue(MODULE._indexless_fmv_layer_markers_present(gpu, gpu_test))
        self.assertFalse(MODULE._indexless_fmv_layer_markers_present(
            gpu.replace("starts[i] - 1", "starts[i] - 2"), gpu_test
        ))
        self.assertFalse(MODULE._indexless_fmv_layer_markers_present(
            gpu, gpu_test.replace("SetLoc 55408 pre-roll", "SetLoc mismatch")
        ))

        # Newer STELLA source verifies the SetLoc pre-roll through the explicit
        # SetLoc-to-source-start API instead of the earlier descriptive marker.
        evolved_gpu_test = (
            "gpu_fmv_hd_get_stella_stream_start_from_setloc(55408, &source_start_from_setloc)\n"
            "source_start_from_setloc == 55409\n"
            "first game SetLoc pre-roll maps to the first STELLA A/V sector\n"
            "gpu_fmv_hd_get_stella_source_frame(55409, 55409, 55418, &source_frame)\n"
            "gpu_fmv_hd_get_stella_source_frame(69209, 69209, 69218, &source_frame)\n"
            "gpu_fmv_hd_get_stella_source_frame(83009, 88839, 88847, &source_frame)\n"
            "gpu_fmv_hd_get_stella_source_frame(55409, 55410, 55418, &source_frame)\n"
            "83009\n"
        )
        self.assertTrue(MODULE._indexless_fmv_layer_markers_present(gpu, evolved_gpu_test))
        self.assertFalse(MODULE._indexless_fmv_layer_markers_present(
            gpu, evolved_gpu_test.replace(
                "source_start_from_setloc == 55409",
                "source_start_from_setloc == 55408",
            )
        ))

    def test_fmv_main_layer_is_recognized_before_controller_is_applied(self):
        with tempfile.TemporaryDirectory() as temporary:
            framework = Path(temporary)
            (framework / "runtime/src").mkdir(parents=True)
            main = framework / "runtime/src/main.cpp"
            main.write_text(
                "void main_entry(void) {\n"
                "    before();\n"
                "    after();\n"
                "}\n",
                encoding="utf-8",
            )
            subprocess.run(["git", "-C", str(framework), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(framework), "config", "user.name", "EsVb tests"], check=True)
            subprocess.run(["git", "-C", str(framework), "config", "user.email", "test@example.invalid"], check=True)
            subprocess.run(["git", "-C", str(framework), "add", "."], check=True)
            subprocess.run(["git", "-C", str(framework), "commit", "-qm", "base"], check=True)

            patch = (
                "diff --git a/runtime/src/main.cpp b/runtime/src/main.cpp\n"
                "--- a/runtime/src/main.cpp\n"
                "+++ b/runtime/src/main.cpp\n"
                "@@ -1,4 +1,6 @@\n"
                " void main_entry(void) {\n"
                "     before();\n"
                "+    gpu_fmv_hd_capture_native_frame();\n"
                "+    mdec_get_last_color_decode_source();\n"
                "     after();\n"
                " }\n"
            )
            subprocess.run(
                ["git", "-C", str(framework), "apply", "-"],
                input=patch, text=True, check=True,
            )
            self.assertTrue(MODULE._fmv_main_layer_is_applied(
                framework, patch, main.read_text(encoding="utf-8"),
                allow_controller_layer=False,
            ))

            # The later Controller CMake layer changes the same hunk. The
            # FMV main hunk can no longer reverse-check, so all controller
            # markers and both FMV entry points must be present.
            main.write_text(
                "void main_entry(void) {\n"
                "    before();\n"
                "    gpu_fmv_hd_capture_native_frame();\n"
                "    mdec_get_last_color_decode_source();\n"
                "    // SDL_JOYSTICK_HIDAPI_FLYDIGI\n"
                "    // gamepad_candidates\n"
                "    // no SDL GameController for slot\n"
                "    // SDL_GameControllerOpen failed for slot\n"
                "    // Player %d source kind=\n"
                "    after();\n"
                "}\n",
                encoding="utf-8",
            )
            layered = main.read_text(encoding="utf-8")
            self.assertTrue(MODULE._fmv_main_layer_is_applied(
                framework, patch, layered, allow_controller_layer=True
            ))
            self.assertFalse(MODULE._fmv_main_layer_is_applied(
                framework, patch, layered, allow_controller_layer=False
            ))
            self.assertFalse(MODULE._fmv_main_layer_is_applied(
                framework, patch, layered.replace(
                    "mdec_get_last_color_decode_source();\n", ""
                ),
                allow_controller_layer=True,
            ))

    def test_current_fmv_layer_recognizer_checks_all_but_semantic_indexless_sections(self):
        patch_text = (ROOT / "patches/upstream/psxrecomp-external-fmv.patch").read_text(
            encoding="utf-8"
        )
        with tempfile.TemporaryDirectory() as temporary:
            framework = Path(temporary)
            (framework / "runtime/src").mkdir(parents=True)
            (framework / "runtime/tests").mkdir(parents=True)
            (framework / "runtime/src/main.cpp").write_text(
                "\n".join(MODULE.CONTROLLER_LAYERED_MAIN_MARKERS), encoding="utf-8"
            )
            (framework / "runtime/src/gpu_fmv_hd.c").write_text(
                "if (setloc_lba == starts[i] || setloc_lba == starts[i] - 1)\n"
                "static const int32_t starts[] = { 55409, 69209, 83009 };\n"
                "int gpu_fmv_hd_get_stella_source_frame(\n"
                "gpu_fmv_hd_get_stella_source_frame(\n",
                encoding="utf-8",
            )
            gpu_test_path = framework / "runtime/tests/test_gpu_fmv_hd.cpp"
            gpu_test_path.write_text(
                "gpu_fmv_hd_get_stella_stream_start_from_setloc(55408, &source_start_from_setloc)\n"
                "source_start_from_setloc == 55409\n"
                "first game SetLoc pre-roll maps to the first STELLA A/V sector\n"
                "gpu_fmv_hd_get_stella_source_frame(55409, 55409, 55418, &source_frame)\n"
                "gpu_fmv_hd_get_stella_source_frame(69209, 69209, 69218, &source_frame)\n"
                "gpu_fmv_hd_get_stella_source_frame(83009, 88839, 88847, &source_frame)\n"
                "gpu_fmv_hd_get_stella_source_frame(55409, 55410, 55418, &source_frame)\n"
                "83009\n",
                encoding="utf-8",
            )
            completed = subprocess.CompletedProcess([], 0, b"", b"")
            with mock.patch.object(MODULE.subprocess, "run", return_value=completed) as run:
                self.assertTrue(MODULE._fmv_patch_is_applied_with_controller(framework, patch_text))
                raw_patch = run.call_args.kwargs["input"]
                checked_patch = (
                    raw_patch.decode("utf-8")
                    if isinstance(raw_patch, bytes)
                    else raw_patch
                )
                self.assertNotIn("diff --git a/runtime/src/gpu_fmv_hd.c", checked_patch)
                self.assertNotIn("diff --git a/runtime/tests/test_gpu_fmv_hd.cpp", checked_patch)
                self.assertNotIn("diff --git a/runtime/src/main.cpp", checked_patch)

                gpu_test_path.write_text("indexless mapper marker missing\n", encoding="utf-8")
                self.assertFalse(MODULE._fmv_patch_is_applied_with_controller(framework, patch_text))
                self.assertEqual(run.call_count, 1)



    def test_cosim_fmv_layer_helper_accepts_only_zero_or_one_fmv_hook(self):
        overlay_hook = "psx_overlay_ram_write_notify((uint32_t)s_inj_ram_phys, 1u);"
        fmv_hook = (
            "psx_fmv_provenance_invalidate_physical_range("
            "(uint32_t)s_inj_ram_phys, 1u);"
        )
        self.assertTrue(MODULE._overlay_cosim_layer_is_safe_for_fmv_apply(overlay_hook))
        self.assertTrue(MODULE._overlay_cosim_layer_is_safe_for_fmv_apply(
            overlay_hook + "\n" + fmv_hook
        ))
        self.assertFalse(MODULE._overlay_cosim_layer_is_safe_for_fmv_apply(fmv_hook))
        self.assertFalse(MODULE._overlay_cosim_layer_is_safe_for_fmv_apply(
            overlay_hook + "\n" + fmv_hook + "\n" + fmv_hook
        ))

    def test_git_apply_patch_uses_utf8_for_unicode_patch_text(self):
        patch_text = (
            "diff --git a/runtime/src/fmv_label.c b/runtime/src/fmv_label.c\\n"
            "--- a/runtime/src/fmv_label.c\\n"
            "+++ b/runtime/src/fmv_label.c\\n"
            "@@ -1 +1 @@\\n"
            "-int pixel_width = 1;\\n"
            "+int pixel_width = 1; /* 16 × 9 */\\n"
        )
        with tempfile.TemporaryDirectory() as temporary:
            framework = Path(temporary)
            completed = subprocess.CompletedProcess(
                args=["git", "apply", "-"],
                returncode=0,
                stdout="",
                stderr="",
            )
            with mock.patch.object(
                MODULE.subprocess, "run", return_value=completed
            ) as run:
                result = MODULE._git_apply_patch(
                    framework, patch_text, check=True
                )

        self.assertIs(result, completed)
        self.assertEqual(run.call_args.kwargs["input"], patch_text)
        self.assertTrue(run.call_args.kwargs["text"])
        self.assertEqual(run.call_args.kwargs["encoding"], "utf-8")

if __name__ == "__main__":
    unittest.main()
