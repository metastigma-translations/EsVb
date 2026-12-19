#!/usr/bin/env python3
"""Apply EsVb's pinned PSXRecomp overlay-validation correction safely."""
from __future__ import annotations
import argparse
import base64
import gzip
import hashlib
import re
import subprocess
import sys
import zlib
from pathlib import Path
from typing import Iterable, Optional, Set

EXPECTED_FRAMEWORK_COMMIT = "b55dd44151ba76cc5c2d8ba8ee32cec34e527300"
EXPECTED_PATCH_SHA256 = "1c359a849c7acb1b4de6767e1e2e70453a82a0973d021cce6dd590ad3bfda0a5"
PATCH_ARCHIVE_RELATIVE = Path("patches/upstream/psxrecomp-overlay-validation-fix.patch.gz.b64")


class PatchError(RuntimeError):
    """Raised when patch prerequisites or safe-application checks fail."""


def _git(repo: Path, *args: str, input_bytes: Optional[bytes] = None) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(
            ["git", "-C", str(repo), *args],
            input=input_bytes, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
    except FileNotFoundError as exc:
        raise PatchError("git executable was not found on PATH") from exc


def _git_text(repo: Path, *args: str) -> str:
    result = _git(repo, *args)
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise PatchError("git {} failed: {}".format(" ".join(args), detail))
    return result.stdout.decode("utf-8", errors="strict").strip()


def decode_patch_archive(archive_path: Path, expected_sha256: str = EXPECTED_PATCH_SHA256) -> bytes:
    try:
        encoded = archive_path.read_bytes().strip()
        patch = gzip.decompress(base64.b64decode(encoded, validate=True))
    except (OSError, ValueError, EOFError, gzip.BadGzipFile, zlib.error) as exc:
        raise PatchError("cannot decode archived overlay-validation patch: {}".format(exc)) from exc
    actual = hashlib.sha256(patch).hexdigest()
    if actual.lower() != expected_sha256.lower():
        raise PatchError("decompressed patch SHA-256 mismatch: expected {}, got {}".format(
            expected_sha256, actual))
    return patch


def patch_paths(patch: bytes) -> Set[str]:
    """Return safe repository-relative paths named by unified git diff headers."""
    paths: Set[str] = set()
    for match in re.finditer(rb"^diff --git a/(.+?) b/(.+?)$", patch, flags=re.MULTILINE):
        for raw in match.groups():
            try:
                value = raw.decode("utf-8", errors="strict")
            except UnicodeDecodeError as exc:
                raise PatchError("patch contains a non-UTF-8 path") from exc
            path = Path(value)
            if path.is_absolute() or ".." in path.parts or not value or "\\" in value:
                raise PatchError("patch contains an unsafe repository path: {!r}".format(value))
            paths.add(path.as_posix())
    if not paths:
        raise PatchError("archived patch contains no git diff file headers")
    return paths


def _changed_paths(repo: Path) -> Set[str]:
    names: Set[str] = set()
    for args in (("diff", "--name-only"), ("diff", "--cached", "--name-only")):
        output = _git_text(repo, *args)
        if output:
            names.update(line.strip() for line in output.splitlines() if line.strip())
    return names


def apply_patch_bytes(repo: Path, patch: bytes, *,
                      expected_commit: str = EXPECTED_FRAMEWORK_COMMIT,
                      expected_patch_sha256: str = EXPECTED_PATCH_SHA256) -> str:
    """Apply patch exactly once, refusing wrong pins and overlapping local edits."""
    repo = repo.resolve()
    if not (repo / ".git").exists():
        raise PatchError("PSXRecomp target is not a Git checkout: {}".format(repo))
    head = _git_text(repo, "rev-parse", "HEAD")
    if head != expected_commit:
        raise PatchError("PSXRecomp revision mismatch: expected {}, got {}".format(expected_commit, head))
    actual_hash = hashlib.sha256(patch).hexdigest()
    if actual_hash.lower() != expected_patch_sha256.lower():
        raise PatchError("patch SHA-256 mismatch: expected {}, got {}".format(
            expected_patch_sha256, actual_hash))

    touched = patch_paths(patch)
    reverse = _git(repo, "apply", "--reverse", "--check", "-", input_bytes=patch)
    if reverse.returncode == 0:
        return "already applied"

    overlap = touched.intersection(_changed_paths(repo))
    if overlap:
        raise PatchError("refusing to overwrite local changes in patch targets: {}".format(
            ", ".join(sorted(overlap))))

    check = _git(repo, "apply", "--check", "-", input_bytes=patch)
    if check.returncode != 0:
        detail = check.stderr.decode("utf-8", errors="replace").strip()
        raise PatchError("patch does not apply cleanly to the pinned source: {}".format(detail))
    applied = _git(repo, "apply", "-", input_bytes=patch)
    if applied.returncode != 0:
        detail = applied.stderr.decode("utf-8", errors="replace").strip()
        raise PatchError("git apply failed: {}".format(detail))
    verify = _git(repo, "apply", "--reverse", "--check", "-", input_bytes=patch)
    if verify.returncode != 0:
        detail = verify.stderr.decode("utf-8", errors="replace").strip()
        raise PatchError("post-apply reverse-check failed: {}".format(detail))
    return "applied"


def main(argv: Optional[Iterable[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", required=True, type=Path, help="pinned PSXRecomp checkout")
    parser.add_argument("--archive", type=Path,
        default=Path(__file__).resolve().parents[2] / PATCH_ARCHIVE_RELATIVE,
        help="optional path to the archived gzip+base64 patch")
    args = parser.parse_args(argv)
    try:
        patch = decode_patch_archive(args.archive)
        result = apply_patch_bytes(args.target, patch)
    except PatchError as exc:
        print("EsVb overlay patch: ERROR: {}".format(exc), file=sys.stderr)
        return 2
    print("EsVb overlay patch: {} (PSXRecomp {}, SHA-256 {})".format(
        result, EXPECTED_FRAMEWORK_COMMIT, EXPECTED_PATCH_SHA256))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
