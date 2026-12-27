#!/usr/bin/env python3
"""Validate a portable EsVb TOML configuration without shell-quoted inline code."""
from __future__ import annotations

import argparse
import sys
import tomllib
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path, help="Portable game.toml to validate")
    args = parser.parse_args()
    try:
        with args.config.open("rb") as stream:
            tomllib.load(stream)
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        print(f"TOML validation failed for {args.config}: {exc}", file=sys.stderr)
        return 1
    print("TOML syntax OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
