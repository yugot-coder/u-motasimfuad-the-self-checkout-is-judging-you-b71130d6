#!/usr/bin/env python3
"""The Self-Checkout Is Judging You — entry writer.

Writes one funny line, in the voice of a smug self-checkout machine, to
/output/entry.txt (or $MAKEFUN_OUTPUT_DIR/entry.txt).

Standard library only. Deterministic: the same bytes on every run.
"""

import hashlib
import os
import sys
from pathlib import Path

LINE = (
    "Twelve yoghurts. You bagged them like evidence. "
    "Because they are. I am keeping the receipt."
)

MIN_CHARS = 1
MAX_CHARS = 200


def output_dir() -> Path:
    return Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))


def gate(line: str) -> None:
    """The sealed scorer's gate: UTF-8 text, 1-200 chars, not only whitespace,
    exactly one line."""
    if not (MIN_CHARS <= len(line) <= MAX_CHARS):
        raise SystemExit(f"gate failed: {len(line)} chars, need 1-200")
    if not line.strip():
        raise SystemExit("gate failed: line is only whitespace")
    if "\n" in line or "\r" in line:
        raise SystemExit("gate failed: line must be a single line")
    line.encode("utf-8")  # raises if not encodable


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verify_readback(target: Path, expected: bytes) -> str:
    """Read the file back and byte-compare against what we wrote.

    Returns the SHA-256 of the file on disk. Raises if the bytes differ.
    """
    on_disk = target.read_bytes()
    if on_disk != expected:
        raise SystemExit(
            f"read-back failed: {target} differs from written bytes "
            f"({len(on_disk)} vs {len(expected)} bytes)"
        )
    digest = sha256_hex(on_disk)
    print(f"read-back OK: {target} sha256={digest}")
    return digest


def check(target: Path) -> int:
    """--check: verify an existing entry.txt against the gate and the
    expected bytes, without rewriting it."""
    if not target.exists():
        print(f"check failed: {target} does not exist", file=sys.stderr)
        return 1
    data = target.read_bytes()
    try:
        line = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        print(f"check failed: not UTF-8: {exc}", file=sys.stderr)
        return 1
    gate(line.rstrip("\n"))
    if data != (LINE + "\n").encode("utf-8"):
        print("check failed: bytes differ from the entry line", file=sys.stderr)
        return 1
    print(f"check OK: {target} sha256={sha256_hex(data)} ({len(LINE)} chars)")
    return 0


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    target = output_dir() / "entry.txt"
    if args == ["--check"]:
        return check(target)
    if args:
        print(f"usage: {sys.argv[0]} [--check]", file=sys.stderr)
        return 2
    gate(LINE)
    out = output_dir()
    out.mkdir(parents=True, exist_ok=True)
    payload = (LINE + "\n").encode("utf-8")
    target.write_bytes(payload)
    print(f"wrote {target} ({len(LINE)} chars)")
    verify_readback(target, payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
