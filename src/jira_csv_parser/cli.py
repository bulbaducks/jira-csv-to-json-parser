"""CLI entry point for jira-csv-parse."""

import argparse
import sys

from jira_csv_parser import __version__
from jira_csv_parser.config import load_mapping
from jira_csv_parser.formatter import format_issues
from jira_csv_parser.parser import get_field_names, parse_csv


def build_parser():
    """Build the argument parser."""
    p = argparse.ArgumentParser(
        prog="jira-csv-parse",
        description="Convert Jira CSV exports to structured JSON.",
    )
    p.add_argument("input", help="Path to Jira CSV file")
    p.add_argument(
        "-o", "--output", help="Output file path (default: stdout)", default=None
    )
    p.add_argument(
        "--mapping", help="Path to field mapping JSON config", default=None
    )
    p.add_argument(
        "--pretty", action="store_true", help="Pretty-print JSON output"
    )
    p.add_argument(
        "--fields",
        help="Comma-separated list of fields to include in output",
        default=None,
    )
    p.add_argument(
        "--no-merge",
        action="store_true",
        help="Disable auto-merging of duplicate columns into lists",
    )
    p.add_argument(
        "--list-fields",
        action="store_true",
        help="List available fields in the CSV and exit",
    )
    p.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    return p


def main(argv=None):
    """Main entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)

    # List fields mode
    if args.list_fields:
        field_names = get_field_names(args.input)
        for name in field_names:
            print(name)
        return 0

    # Parse CSV
    issues = parse_csv(
        args.input,
        merge_duplicates=not args.no_merge,
    )

    if not issues:
        print("No issues found in CSV.", file=sys.stderr)
        return 1

    # Load mapping if provided
    mapping = None
    if args.mapping:
        mapping = load_mapping(args.mapping)

    # Parse fields filter
    fields = None
    if args.fields:
        fields = [f.strip() for f in args.fields.split(",")]

    # Format output
    output = format_issues(
        issues,
        mapping=mapping,
        fields=fields,
        pretty=args.pretty,
    )

    # Write output
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output)
            f.write("\n")
        print(f"Wrote {len(issues)} issues to {args.output}", file=sys.stderr)
    else:
        print(output)

    return 0


if __name__ == "__main__":
    sys.exit(main())
