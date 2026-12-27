#!/usr/bin/env python3
"""Create an external, live-output copy of the exact pinned PSXRecomp CLI."""
from __future__ import annotations

import argparse
import os
import subprocess
import tempfile
from pathlib import Path

EXPECTED_FRAMEWORK_REVISION = "b55dd44151ba76cc5c2d8ba8ee32cec34e527300"
CLI_RELATIVE_PATH = Path("psxrecomp_cli.py")
ROOT_LINE = "ROOT = Path(__file__).resolve().parent"

ORIGINAL_EMITTER_CONFIGURE = '''    progress.log(" ".join(cmake_args))
    proc = subprocess.run(
        cmake_args, cwd=str(project_root), capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    for stream in (proc.stdout, proc.stderr):
        if stream:
            for line in stream.splitlines():
                if line.strip():
                    progress.log(line)
    if proc.returncode != 0:
        raise RuntimeError(
            f"emitters cmake configure failed (exit {proc.returncode})"
        )'''

STREAMED_EMITTER_CONFIGURE = '''    progress.log(" ".join(cmake_args))
    returncode, _ = _run_streamed_process(
        cmake_args, cwd=project_root, progress=progress
    )
    if returncode != 0:
        raise RuntimeError(
            f"emitters cmake configure failed (exit {returncode})"
        )'''

ORIGINAL_EMITTER_BUILD = '''    progress.log(" ".join(build_cmd))
    proc = subprocess.run(build_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    for stream in (proc.stdout, proc.stderr):
        if stream:
            for line in stream.splitlines():
                if line.strip():
                    progress.log(line)
    if proc.returncode != 0:
        raise RuntimeError(
            f"recompiler cmake build failed (exit {proc.returncode}) for "
            + ", ".join(targets)
        )'''

STREAMED_EMITTER_BUILD = '''    progress.log(" ".join(build_cmd))
    returncode, _ = _run_streamed_process(
        build_cmd, cwd=project_root, progress=progress
    )
    if returncode != 0:
        raise RuntimeError(
            f"recompiler cmake build failed (exit {returncode}) for "
            + ", ".join(targets)
        )'''

ORIGINAL_RUNTIME_CONFIGURE = '''    progress.log(" ".join(cmd))
    proc = subprocess.run(cmd, cwd=str(project_root), capture_output=True, text=True, encoding="utf-8", errors="replace")
    for stream in (proc.stdout, proc.stderr):
        if stream:
            for line in stream.splitlines():
                if line.strip():
                    progress.log(line)
    if proc.returncode != 0:
        raise RuntimeError(f"cmake configure failed (exit {proc.returncode})")'''

STREAMED_RUNTIME_CONFIGURE = '''    progress.log(" ".join(cmd))
    returncode, _ = _run_streamed_process(
        cmd, cwd=project_root, progress=progress
    )
    if returncode != 0:
        raise RuntimeError(f"cmake configure failed (exit {returncode})")'''

ORIGINAL_RUNTIME_BUILD = '''    progress.log(" ".join(cmd))
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    for stream in (proc.stdout, proc.stderr):
        if stream:
            for line in stream.splitlines():
                if line.strip():
                    progress.log(line)
    if proc.returncode != 0:
        err = f"cmake --build failed (exit {proc.returncode})"
        combined = "\\n".join(
            s for s in (proc.stdout or "", proc.stderr or "") if s
        )
        if "still dirty after" in combined:
            err += (
                " — Ninja reconfigure loop (often release-zip mtimes ahead of "
                "the system clock). Re-run after the CLI clamps future mtimes, "
                "or touch the project tree / fix the clock."
            )
        raise RuntimeError(err)'''

STREAMED_RUNTIME_BUILD = '''    progress.log(" ".join(cmd))
    returncode, output_lines = _run_streamed_process(
        cmd, progress=progress
    )
    if returncode != 0:
        err = f"cmake --build failed (exit {returncode})"
        combined = "\\n".join(output_lines)
        if "still dirty after" in combined:
            err += (
                " — Ninja reconfigure loop (often release-zip mtimes ahead of "
                "the system clock). Re-run after the CLI clamps future mtimes, "
                "or touch the project tree / fix the clock."
            )
        raise RuntimeError(err)'''

STREAMING_RUNNER = '''def _run_streamed_process(
    command: list[str],
    *,
    cwd: Path | None = None,
    progress: ProgressReporter,
) -> tuple[int, list[str]]:
    """Run a CMake/Ninja command and forward each output line immediately."""
    output_lines: list[str] = []
    proc = subprocess.Popen(
        command,
        cwd=str(cwd) if cwd is not None else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )
    assert proc.stdout is not None
    try:
        for raw in proc.stdout:
            line = raw.rstrip("\\r\\n")
            output_lines.append(line)
            if line.strip():
                progress.log(line)
    finally:
        proc.stdout.close()
    return proc.wait(), output_lines


'''


def _replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise RuntimeError(
            f"{label}: expected exactly one known source block, found {count}. "
            "No output file was written."
        )
    return source.replace(old, new, 1)


def transform_source(source: str, framework_root: Path) -> tuple[str, bool]:
    """Patch the four CMake call sites and bind imports to the pinned submodule."""
    framework_literal = repr(str(framework_root.resolve()))
    replacement_root = f"ROOT = Path({framework_literal})"

    old_counts = (
        source.count(ROOT_LINE),
        source.count(ORIGINAL_EMITTER_CONFIGURE),
        source.count(ORIGINAL_EMITTER_BUILD),
        source.count(ORIGINAL_RUNTIME_CONFIGURE),
        source.count(ORIGINAL_RUNTIME_BUILD),
        source.count("def _run_streamed_process("),
        source.count(replacement_root),
    )
    if old_counts == (1, 1, 1, 1, 1, 0, 0):
        patched = _replace_once(source, ROOT_LINE, replacement_root, "CLI ROOT binding")
        patched = _replace_once(
            patched, ORIGINAL_EMITTER_CONFIGURE, STREAMED_EMITTER_CONFIGURE,
            "emitter CMake configure",
        )
        patched = _replace_once(
            patched, ORIGINAL_EMITTER_BUILD, STREAMED_EMITTER_BUILD,
            "emitter CMake build",
        )
        patched = _replace_once(
            patched, ORIGINAL_RUNTIME_CONFIGURE, STREAMED_RUNTIME_CONFIGURE,
            "runtime CMake configure",
        )
        patched = _replace_once(
            patched, ORIGINAL_RUNTIME_BUILD, STREAMED_RUNTIME_BUILD,
            "runtime CMake build",
        )
        patched = _replace_once(
            patched, "EXIT_OK = 0\n", STREAMING_RUNNER + "EXIT_OK = 0\n",
            "streaming runner insertion",
        )
        return patched, True

    new_counts = (
        source.count(ROOT_LINE),
        source.count(ORIGINAL_EMITTER_CONFIGURE),
        source.count(ORIGINAL_EMITTER_BUILD),
        source.count(ORIGINAL_RUNTIME_CONFIGURE),
        source.count(ORIGINAL_RUNTIME_BUILD),
        source.count("def _run_streamed_process("),
        source.count(replacement_root),
        source.count(STREAMED_EMITTER_CONFIGURE),
        source.count(STREAMED_EMITTER_BUILD),
        source.count(STREAMED_RUNTIME_CONFIGURE),
        source.count(STREAMED_RUNTIME_BUILD),
    )
    if new_counts == (0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1):
        return source, False

    raise RuntimeError(
        "Refusing an unknown or partially patched PSXRecomp CLI state: "
        f"original_counts={old_counts}, patched_counts={new_counts}. "
        "No output file was written."
    )


def patch_file(source_cli: Path, output_cli: Path, framework_root: Path) -> bool:
    """Write a patched copy outside the pinned submodule; never edit its source."""
    source_cli = source_cli.expanduser().resolve()
    output_cli = output_cli.expanduser().resolve()
    framework_root = framework_root.expanduser().resolve()
    if source_cli == output_cli:
        raise RuntimeError("Output CLI must not overwrite the pinned submodule source.")
    if framework_root == output_cli or framework_root in output_cli.parents:
        raise RuntimeError("Output CLI must be outside the pinned PSXRecomp submodule.")
    original = source_cli.read_bytes()
    bom = bytes.fromhex("efbbbf")
    has_bom = original.startswith(bom)
    body = original[3:] if has_bom else original
    try:
        source = body.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise RuntimeError(f"Pinned PSXRecomp CLI is not UTF-8: {source_cli}: {exc}") from exc
    newline = "\r\n" if b"\r\n" in body else "\n"
    normalized = source.replace("\r\n", "\n").replace("\r", "\n")
    patched, _ = transform_source(normalized, framework_root)
    encoded = patched.replace("\n", newline).encode("utf-8")
    payload = (bom if has_bom else b"") + encoded

    if output_cli.is_file() and output_cli.read_bytes() == payload:
        return False

    output_cli.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(
        prefix=output_cli.name + ".", suffix=".tmp", dir=output_cli.parent
    )
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, output_cli)
    except BaseException:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--framework", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    framework = args.framework.expanduser().resolve()
    source_cli = framework / CLI_RELATIVE_PATH
    if not source_cli.is_file():
        parser.error(f"Pinned PSXRecomp CLI not found: {source_cli}")
    revision = subprocess.run(
        ["git", "-C", str(framework), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    if revision.returncode != 0:
        parser.error(f"Cannot read PSXRecomp revision: {revision.stderr.strip()}")
    actual_revision = revision.stdout.strip()
    if actual_revision != EXPECTED_FRAMEWORK_REVISION:
        parser.error(
            "PSXRecomp pin mismatch: expected "
            f"{EXPECTED_FRAMEWORK_REVISION}, found {actual_revision}. No file was changed."
        )
    try:
        changed = patch_file(source_cli, args.output, framework)
    except (OSError, RuntimeError) as exc:
        parser.error(str(exc))
    print(
        "PSXRecomp CMake output: "
        + ("streaming copy created" if changed else "streaming copy already current")
        + f"; pinned submodule source untouched ({actual_revision})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
