"""Command line: figcheck ANSWER --sources PATH"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .check import check


def load_sources(path: Path) -> dict[str, str]:
    """Read sources from a JSON object of id to text, or from a folder of files.

    In a folder the file name without its extension is the id, so ``3.txt``
    and ``3.md`` both answer to ``[3]``.
    """
    if path.is_dir():
        return {
            f.stem: f.read_text(encoding="utf-8")
            for f in sorted(path.iterdir())
            if f.is_file() and not f.name.startswith(".")
        }
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise SystemExit(f"{path}: expected a JSON object of source id to text")
    return {str(k): str(v) for k, v in data.items()}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="figcheck",
        description="Check that every figure in an answer appears in a source its sentence cites.",
    )
    ap.add_argument("answer", help="file with the answer text, or - to read stdin")
    ap.add_argument("-s", "--sources", required=True, type=Path, help="folder of source files, or a JSON file")
    ap.add_argument("--json", action="store_true", help="print the report as JSON")
    ap.add_argument("--exact", action="store_true", help="do not accept a rounded figure")
    ap.add_argument("--allow-uncited", action="store_true", help="ignore sentences that have figures but no citation")
    ap.add_argument("--skip-years", action="store_true", help="do not check four digit years")
    ap.add_argument("--version", action="version", version=f"figcheck {__version__}")
    args = ap.parse_args(argv)

    answer = sys.stdin.read() if args.answer == "-" else Path(args.answer).read_text(encoding="utf-8")
    report = check(
        answer,
        load_sources(args.sources),
        allow_rounding=not args.exact,
        require_citations=not args.allow_uncited,
        skip_years=args.skip_years,
    )

    if args.json:
        print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
    else:
        for f in report.findings:
            print(f"{f.kind:<15} {f.describe()}")
            print(f"{'':<15} > {f.sentence}")
        status = "ok" if report.ok else f"{len(report.findings)} problem(s)"
        print(f"\n{report.figures} figures in {report.sentences} sentences: {status}")
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
