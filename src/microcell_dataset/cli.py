
"""Command-line interface for MicroCell AI Dataset Manager."""

import argparse
import json
import platform
from pathlib import Path

from microcell_dataset import __version__
from microcell_dataset.scanner import FileScanner


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""

    parser = argparse.ArgumentParser(
        prog="microcell-dataset",
        description="MicroCell AI Dataset Manager",
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser(
        "info",
        help="Display project and Python environment information.",
    )

    scan_parser = subparsers.add_parser(
        "scan",
        help="Scan all files in a dataset directory.",
    )

    scan_parser.add_argument(
        "--root",
        type=Path,
        required=True,
        help="Dataset root directory.",
    )

    scan_parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional JSON report output path.",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the command-line application."""

    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "info":
        print("MicroCell AI Dataset Manager")
        print(f"Version: {__version__}")
        print(f"Python: {platform.python_version()}")
        print(f"Platform: {platform.platform()}")

        return 0

    if args.command == "scan":
        scanner = FileScanner()

        result = scanner.scan(args.root)

        print("\n========== Dataset Scan Result ==========")

        print(f"Dataset root: {result.dataset_root}")

        print(f"Images:     {result.counts['image']}")
        print(f"JSON:       {result.counts['json']}")
        print(f"TXT:        {result.counts['txt']}")
        print(f"Auxiliary:  {result.counts['auxiliary']}")
        print(f"Unknown:    {result.counts['unknown']}")

        print(f"Total files: {result.total_files}")
        print(f"Issues: {len(result.issues)}")

        if result.issues:
            print("\n========== Scan Issues ==========")

            for issue in result.issues:
                print(f"[WARNING] {issue.path}")
                print(f"          {issue.message}")

        if args.output is not None:
            args.output.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            args.output.write_text(
                json.dumps(
                    result.to_dict(),
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )

            print(f"\nReport saved to: {args.output}")

        print("\nScan completed.")

        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
