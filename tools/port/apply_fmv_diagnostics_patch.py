#!/usr/bin/env python3
"""Apply checked FMV queue diagnostics to the exact pinned PSXRecomp source."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

EXPECTED_FRAMEWORK_COMMIT = "b55dd44151ba76cc5c2d8ba8ee32cec34e527300"

# Every edit is an exact, unique anchor replacement. The script refuses drift,
# partial application, and edits to either target file already in the checkout.
C_PATCHES: List[Tuple[str, str]] = [
    (
        "static uint64_t s_hd_frames = 0, s_queries = 0, s_misses = 0;\n",
        "static uint64_t s_hd_frames = 0, s_queries = 0, s_misses = 0;\n"
        "/* FMV queue diagnostics; all counters below are protected by s_mutex. */\n"
        "static uint64_t s_exact_frames = 0, s_previous_reuses = 0;\n"
        "static uint64_t s_native_underflows = 0, s_decode_failures = 0;\n"
        "static uint64_t s_request_drops = 0, s_present_copy_failures = 0;\n"
        "static int s_dbg_requested_frame = -1;\n",
    ),
    (
        "            job->state = rgba ? 2 : 3;\n",
        "            job->state = rgba ? 2 : 3;\n"
        "            if (!rgba) ++s_decode_failures;\n",
    ),
    (
        "    if (victim < 0) return NULL;\n",
        "    if (victim < 0) {\n"
        "        if (request) ++s_request_drops;\n"
        "        return NULL;\n"
        "    }\n",
    ),
    (
        "    /* Request the next frames ahead. */\n",
        "    s_dbg_requested_frame = hd;\n"
        "    /* Request the next frames ahead. */\n",
    ),
    (
        "    Slot *s = slot_for(best_m, hd, 0);\n"
        "    /* Exact frame not ready yet: the previous decoded one, else the original. */\n",
        "    Slot *s = slot_for(best_m, hd, 0);\n"
        "    const int exact_ready = s && s->state == 2 && s->rgba;\n"
        "    /* Exact frame not ready yet: the previous decoded one, else the original. */\n",
    ),
    (
        "    if (s && s->state == 2 && s->rgba) {\n"
        "        const size_t need = (size_t)s->w * s->h * 4;\n",
        "    if (s && s->state == 2 && s->rgba) {\n"
        "        if (exact_ready) ++s_exact_frames;\n"
        "        else ++s_previous_reuses;\n"
        "        const size_t need = (size_t)s->w * s->h * 4;\n",
    ),
    (
        "                else { SDL_UnlockMutex(s_mutex); return 0; }\n",
        "                else {\n"
        "                    ++s_present_copy_failures;\n"
        "                    SDL_UnlockMutex(s_mutex);\n"
        "                    return 0;\n"
        "                }\n",
    ),
    (
        "    SDL_UnlockMutex(s_mutex);\n"
        "    if (ok) { ++s_hd_frames; return 1; }\n"
        "    return 0;\n"
        "}\n\n"
        "void gpu_fmv_hd_stats",
        "    if (!ok) ++s_native_underflows;\n"
        "    SDL_UnlockMutex(s_mutex);\n"
        "    if (ok) { ++s_hd_frames; return 1; }\n"
        "    return 0;\n"
        "}\n\n"
        "void gpu_fmv_hd_stats",
    ),
]
C_DEBUG_OLD = """int gpu_fmv_hd_debug_json(char *out, size_t cap) {
    return snprintf(out, cap,
        "\\"init\\":%d,\\"enabled\\":%d,\\"movies\\":%d,\\"queries\\":%llu,\\"hd_frames\\":%llu,"
        "\\"misses\\":%llu,\\"last_src\\":[%d,%d],\\"last_best_dist\\":%u,\\"last_best_frame\\":%d,"
        "\\"cur_src\\":%d,\\"dy\\":%d,\\"guest_cycle\\":%llu,\\"epoch\\":%llu,"
        "\\"stream_generation\\":%llu,\\"stream_lba\\":%d,\\"delivered_lba\\":%d,"
        "\\"decode_serial\\":%u",
        s_init, s_enabled, s_nmovies, (unsigned long long)s_queries, (unsigned long long)s_hd_frames,
        (unsigned long long)s_misses, s_dbg_src_w, s_dbg_src_h, s_dbg_best, s_dbg_frame, s_cur_src,
        s_cur_movie >= 0 ? s_movies[s_cur_movie].dy : 0,
        (unsigned long long)s_last_timeline.cycle,
        (unsigned long long)s_last_timeline.epoch,
        (unsigned long long)s_last_timeline.stream_generation,
        s_last_timeline.stream_lba, s_last_timeline.delivered_lba,
        s_last_timeline.decode_serial);
}
"""
C_DEBUG_NEW = """int gpu_fmv_hd_debug_json(char *out, size_t cap) {
    uint64_t exact, previous, native_underflows, decode_failures, request_drops, copy_failures;
    int requested, decoding, ready, failed;
    int target_frame = s_dbg_requested_frame;
    exact = s_exact_frames;
    previous = s_previous_reuses;
    native_underflows = s_native_underflows;
    decode_failures = s_decode_failures;
    request_drops = s_request_drops;
    copy_failures = s_present_copy_failures;
    requested = decoding = ready = failed = 0;
    if (s_mutex) {
        SDL_LockMutex(s_mutex);
        target_frame = s_dbg_requested_frame;
        exact = s_exact_frames;
        previous = s_previous_reuses;
        native_underflows = s_native_underflows;
        decode_failures = s_decode_failures;
        request_drops = s_request_drops;
        copy_failures = s_present_copy_failures;
        for (int i = 0; i < FMV_RING; ++i) {
            switch (s_ring[i].state) {
                case 1: ++requested; break;
                case 4: ++decoding; break;
                case 2: ++ready; break;
                case 3: ++failed; break;
                default: break;
            }
        }
        SDL_UnlockMutex(s_mutex);
    }
    return snprintf(out, cap,
        "\\"init\\":%d,\\"enabled\\":%d,\\"movies\\":%d,\\"queries\\":%llu,\\"hd_frames\\":%llu,"
        "\\"misses\\":%llu,\\"last_src\\":[%d,%d],\\"last_best_dist\\":%u,\\"last_best_frame\\":%d,"
        "\\"cur_src\\":%d,\\"dy\\":%d,\\"guest_cycle\\":%llu,\\"epoch\\":%llu,"
        "\\"stream_generation\\":%llu,\\"stream_lba\\":%d,\\"delivered_lba\\":%d,"
        "\\"decode_serial\\":%u,\\"exact_ready\\":%llu,\\"previous_reuses\\":%llu,"
        "\\"native_underflows\\":%llu,\\"decode_failures\\":%llu,\\"request_drops\\":%llu,"
        "\\"copy_failures\\":%llu,\\"queue_requested\\":%d,\\"queue_decoding\\":%d,"
        "\\"queue_ready\\":%d,\\"queue_failed\\":%d,\\"target_frame\\":%d",
        s_init, s_enabled, s_nmovies, (unsigned long long)s_queries, (unsigned long long)s_hd_frames,
        (unsigned long long)s_misses, s_dbg_src_w, s_dbg_src_h, s_dbg_best, s_dbg_frame, s_cur_src,
        s_cur_movie >= 0 ? s_movies[s_cur_movie].dy : 0,
        (unsigned long long)s_last_timeline.cycle,
        (unsigned long long)s_last_timeline.epoch,
        (unsigned long long)s_last_timeline.stream_generation,
        s_last_timeline.stream_lba, s_last_timeline.delivered_lba,
        s_last_timeline.decode_serial,
        (unsigned long long)exact, (unsigned long long)previous,
        (unsigned long long)native_underflows, (unsigned long long)decode_failures,
        (unsigned long long)request_drops, (unsigned long long)copy_failures,
        requested, decoding, ready, failed, target_frame);
}
"""
TEST_PATCHES: List[Tuple[str, str]] = [
    (
        "static void check(bool ok,const char *why) {\n"
        "    if(!ok){std::cerr<<why<<'\\n';++failures;}\n"
        "}\n",
        "static void check(bool ok,const char *why) {\n"
        "    if(!ok){std::cerr<<why<<'\\n';++failures;}\n"
        "}\n"
        "static uint64_t debug_value(const char *key) {\n"
        "    char json[2048], field[96];\n"
        "    gpu_fmv_hd_debug_json(json,sizeof json);\n"
        "    std::snprintf(field,sizeof field,\\"%s\\":",key);\n"
        "    const char *value=std::strstr(json,field);\n"
        "    return value?std::strtoull(value+std::strlen(field),nullptr,10):0;\n"
        "}\n",
    ),
    (
        "        check(found && output.w==2 && output.h==2 && output.rgba[3]==255,\n"
        "              \"valid frame decodes after failure or session restart\");\n"
        "        gpu_fmv_hd_shutdown();gpu_fmv_hd_shutdown();",
        "        check(found && output.w==2 && output.h==2 && output.rgba[3]==255,\n"
        "              \"valid frame decodes after failure or session restart\");\n"
        "        check(debug_value(\"exact_ready\")>0,\n"
        "              \"diagnostics count exact external frame presentations\");\n"
        "        gpu_fmv_hd_shutdown();gpu_fmv_hd_shutdown();",
    ),
    (
        "    auto two=header;two.frames=2;two.stream_lba_hi=0;index(two);\n"
        "    timeline={1000,1,4,2,0,0,2};",
        "    auto two=header;two.frames=2;two.stream_lba_hi=0;index(two);\n"
        "    { std::ofstream broken(root/\\"movie/frames/000001.png\\",std::ios::binary|std::ios::trunc);\n"
        "      broken<<\\"not a PNG frame\\"; }\n"
        "    timeline={1000,1,4,2,0,0,2};",
    ),
    (
        "    timeline.delivered_lba=10;timeline.decode_serial++;timeline.cycle+=1000;timeline.frame++;\n"
        "    bool mapped_second=false;\n"
        "    for(int i=0;i<200 && !mapped_second;++i){mapped_second=lookup() && output.rgba[0]==255;if(!mapped_second)SDL_Delay(2);}\n"
        "    check(mapped_second,\"identical source image selects second HD frame by delivered sector\");",
        "    const uint64_t previous_before=debug_value(\\"previous_reuses\\");\n"
        "    const uint64_t decode_before=debug_value(\\"decode_failures\\");\n"
        "    timeline.delivered_lba=10;timeline.decode_serial++;timeline.cycle+=1000;timeline.frame++;\n"
        "    bool mapped_second=false;\n"
        "    for(int i=0;i<200 && !mapped_second;++i){\n"
        "        (void)lookup();\n"
        "        mapped_second=debug_value(\\"previous_reuses\\")>previous_before &&\n"
        "            debug_value(\\"decode_failures\\")>decode_before;\n"
        "        if(!mapped_second)SDL_Delay(2);\n"
        "    }\n"
        "    check(mapped_second && output.rgba[0]==0,\n"
        "          \"late failed exact frame reuses the previous decoded frame\");",
    ),
    (
        "    gpu_fmv_hd_shutdown();\n"
        "    fs::remove_all(root);",
        "    gpu_fmv_hd_shutdown();\n"
        "    { std::ofstream broken(root/\\"movie/frames/000000.png\\",std::ios::binary|std::ios::trunc);\n"
        "      broken<<\\"not an image\\n\\";\n"
        "    }\n"
        "    index(header);\n"
        "    timeline={2000,2,5,5,0,0,5};\n"
        "    const uint64_t native_before=debug_value(\\"native_underflows\\");\n"
        "    const uint64_t decode_before_final=debug_value(\\"decode_failures\\");\n"
        "    for(int i=0;i<200 && debug_value(\\"decode_failures\\")==decode_before_final;++i){\n"
        "        (void)lookup();SDL_Delay(2);\n"
        "    }\n"
        "    check(debug_value(\\"decode_failures\\")>decode_before_final,\n"
        "          \"worker decode failures are counted\");\n"
        "    check(debug_value(\\"native_underflows\\")>native_before,\n"
        "          \"missing exact frame with no prior frame counts native fallback\");\n"
        "    check(debug_value(\\"queue_failed\\")>0,\n"
        "          \"queue snapshot reports failed decode slots\");\n"
        "    gpu_fmv_hd_shutdown();\n"
        "    fs::remove_all(root);",
    ),
]

class PatchError(RuntimeError):
    pass


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(
            ["git", "-C", str(repo), *args],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
    except FileNotFoundError as exc:
        raise PatchError("git executable was not found on PATH") from exc


def _git_text(repo: Path, *args: str) -> str:
    result = _git(repo, *args)
    if result.returncode:
        raise PatchError("git {} failed: {}".format(
            " ".join(args), result.stderr.decode("utf-8", "replace").strip()))
    return result.stdout.decode("utf-8", "strict").strip()


def _transform(source: str, replacements: Iterable[Tuple[str, str]], path: str) -> str:
    for old, new in replacements:
        count = source.count(old)
        if count != 1:
            raise PatchError("{} anchor occurs {} times (expected exactly once): {}".format(
                path, count, old[:100].replace("\n", "\\n")))
        source = source.replace(old, new, 1)
    return source


def apply_patch(target: Path, *, expected_commit: str = EXPECTED_FRAMEWORK_COMMIT) -> str:
    target = target.resolve()
    if not (target / ".git").exists():
        raise PatchError("PSXRecomp target is not a Git checkout: {}".format(target))
    head = _git_text(target, "rev-parse", "HEAD")
    if head != expected_commit:
        raise PatchError("PSXRecomp revision mismatch: expected {}, got {}".format(
            expected_commit, head))

    files = {
        Path("runtime/src/gpu_fmv_hd.c"): (C_PATCHES, C_DEBUG_OLD, C_DEBUG_NEW),
        Path("runtime/tests/test_gpu_fmv_hd.cpp"): (TEST_PATCHES, None, None),
    }
    contents: Dict[Path, str] = {}
    patched = {}
    for rel, (edits, debug_old, debug_new) in files.items():
        path = target / rel
        if not path.is_file():
            raise PatchError("required pinned source file is missing: {}".format(rel))
        source = path.read_bytes().decode("utf-8", "strict")
        markers = [new for _, new in edits]
        if debug_new:
            markers.append(debug_new)
        is_patched = all(marker in source for marker in markers)
        patched[rel] = is_patched
        contents[rel] = source

    if all(patched.values()):
        return "already applied"
    if any(patched.values()):
        raise PatchError("partial FMV diagnostics patch detected; refusing to overwrite")

    touched = {p.as_posix() for p in files}
    changed = set()
    for args in (("diff", "--name-only"), ("diff", "--cached", "--name-only")):
        result = _git_text(target, *args)
        if result:
            changed.update(x.strip() for x in result.splitlines() if x.strip())
    overlap = touched.intersection(changed)
    if overlap:
        raise PatchError("refusing to overwrite local changes in FMV patch targets: {}".format(
            ", ".join(sorted(overlap))))

    transformed: Dict[Path, str] = {}
    for rel, (edits, debug_old, debug_new) in files.items():
        value = _transform(contents[rel], edits, rel.as_posix())
        if debug_old:
            if value.count(debug_old) != 1:
                raise PatchError("debug JSON function anchor is not unique in {}".format(rel))
            value = value.replace(debug_old, debug_new, 1)
        transformed[rel] = value

    for rel, value in transformed.items():
        (target / rel).write_bytes(value.encode("utf-8"))
    return "applied"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        result = apply_patch(args.target)
    except PatchError as exc:
        print("EsVb FMV diagnostics: ERROR: {}".format(exc), file=sys.stderr)
        return 2
    print("EsVb FMV diagnostics: {} (PSXRecomp {})".format(
        result, EXPECTED_FRAMEWORK_COMMIT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
