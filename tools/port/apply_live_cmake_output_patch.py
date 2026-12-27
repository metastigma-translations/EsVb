#!/usr/bin/env python3
"""Make the pinned PSXRecomp CLI stream CMake configure/build output live."""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

EXPECTED_FRAMEWORK_REVISION = "b55dd44151ba76cc5c2d8ba8ee32cec34e527300"
CLI_RELATIVE_PATH = Path("psxrecomp_cli.py")

ORIGINAL_CONFIGURE = '''    proc = subprocess.run(cmd, cwd=str(project_root), capture_output=True, text=True, encoding="utf-8", errors="replace")
    for stream in (proc.stdout, proc.stderr):
        if stream:
            for line in stream.splitlines():
                if line.strip():
                    progress.log(line)
    if proc.returncode != 0:
        raise RuntimeError(f"cmake configure failed (exit {proc.returncode})")'''

STREAMED_CONFIGURE = '''    proc = subprocess.Popen(
        cmd,
        cwd=str(project_root),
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
            if line.strip():
                progress.log(line)
    finally:
        proc.stdout.close()
    returncode = proc.wait()
    if returncode != 0:
        raise RuntimeError(f"cmake configure failed (exit {returncode})")'''

ORIGINAL_BUILD = '''    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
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

STREAMED_BUILD = '''    output_lines: list[str] = []
    proc = subprocess.Popen(
        cmd,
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
    returncode = proc.wait()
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


def patch_source_text(source: str) -> tuple[str, bool]:
    old_configure = source.count(ORIGINAL_CONFIGURE)
    old_build = source.count(ORIGINAL_BUILD)
    new_configure = source.count(STREAMED_CONFIGURE)
    new_build = source.count(STREAMED_BUILD)
    if (old_configure, old_build, new_configure, new_build) == (1, 1, 0, 0):
        return source.replace(ORIGINAL_CONFIGURE, STREAMED_CONFIGURE, 1).replace(
            ORIGINAL_BUILD, STREAMED_BUILD, 1
        ), True
    if (old_configure, old_build, new_configure, new_build) == (0, 0, 1, 1):
        return source, False
    raise RuntimeError(
        "Refusing an unknown/partial PSXRecomp CMake-output state: "
        f"configure(original={old_configure}, streamed={new_configure}), "
        f"build(original={old_build}, streamed={new_build}). No file was written."
    )


def patch_file(path: Path) -> bool:
    original = path.read_bytes()
    has_bom = original.startswith(b"\xef\xbb\xbf")
    body = original[3:] if has_bom else original
    try:
        source = body.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise RuntimeError(f"PSXRecomp CLI is not UTF-8: {path}: {exc}") from exc
    newline = "\r\n" if b"\r\n" in body else "\n"
    normalized = source.replace("\r\n", "\n").replace("\r", "\n")
    patched, changed = patch_source_text(normalized)
    if not changed:
        return False
    encoded = patched.replace("\n", newline).encode("utf-8")
    payload = (b"\xef\xbb\xbf" if has_bom else b"") + encoded
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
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
    args = parser.parse_args(argv)
    framework = args.framework.expanduser().resolve()
    cli = framework / CLI_RELATIVE_PATH
    if not cli.is_file():
        parser.error(f"PSXRecomp CLI not found: {cli}")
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
        changed = patch_file(cli)
    except (OSError, RuntimeError) as exc:
        parser.error(str(exc))
    print(
        "PSXRecomp CMake output: "
        + ("live streaming enabled" if changed else "already live-streamed")
        + f" ({actual_revision})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
