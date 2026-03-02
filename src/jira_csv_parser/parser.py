"""Core CSV parser that handles Jira CSV export quirks.

Jira CSV exports have non-standard behaviors:
- Duplicate column headers for multi-value fields (Labels, Components, etc.)
- Custom fields wrapped as "Custom field (Field Name)"
- Comments in semicolon-delimited format: "dd/MMM/yy h:mm a;user;body"
- Sprint fields as comma-separated text within a single cell
"""

import csv
import io
import re
from collections import Counter
from pathlib import Path

# Pattern matching "Custom field (Field Name)"
_CUSTOM_FIELD_RE = re.compile(r"^Custom field \((.+)\)$")

# Known multi-value fields that Jira represents as duplicate columns
_KNOWN_MULTI_VALUE_FIELDS = {
    "Labels",
    "Component/s",
    "Fix Version/s",
    "Affects Version/s",
    "Comment",
    "Outward issue link",
    "Inward issue link",
}


def parse_csv(filepath, *, merge_duplicates=True, clean_custom_fields=True):
    """Parse a Jira CSV export into a list of normalized dicts.

    Args:
        filepath: Path to the CSV file.
        merge_duplicates: If True, merge duplicate column headers into lists.
        clean_custom_fields: If True, strip "Custom field (...)" wrapper from field names.

    Returns:
        List of dicts, one per Jira issue.
    """
    filepath = Path(filepath)
    with open(filepath, newline="", encoding="utf-8-sig") as f:
        return parse_csv_string(
            f.read(),
            merge_duplicates=merge_duplicates,
            clean_custom_fields=clean_custom_fields,
        )


def parse_csv_string(csv_text, *, merge_duplicates=True, clean_custom_fields=True):
    """Parse Jira CSV content from a string.

    This is the core parsing function. It handles duplicate column headers
    by reading the header row manually instead of using csv.DictReader.
    """
    reader = csv.reader(io.StringIO(csv_text))

    try:
        raw_headers = next(reader)
    except StopIteration:
        return []

    # Build indexed headers: detect duplicates and track their positions
    header_index = _build_header_index(raw_headers)

    issues = []
    for row in reader:
        if not any(cell.strip() for cell in row):
            continue  # skip blank rows

        issue = _parse_row(row, raw_headers, header_index, merge_duplicates)

        if clean_custom_fields:
            issue = _clean_custom_field_names(issue)

        # Parse structured fields
        issue = _parse_comments(issue)

        issues.append(issue)

    return issues


def _build_header_index(headers):
    """Build a mapping of base field name -> list of column indices.

    For headers like ["Labels", "Labels", "Labels"], this returns:
    {"Labels": [0, 1, 2]}
    """
    index = {}
    for i, header in enumerate(headers):
        base_name = _get_base_name(header)
        index.setdefault(base_name, []).append(i)
    return index


def _get_base_name(header):
    """Get the base name of a header, handling Jira link variants.

    "Outward issue link (Blocks)" -> "Outward issue link (Blocks)"
    Regular headers pass through unchanged.
    """
    return header.strip()


def _parse_row(row, raw_headers, header_index, merge_duplicates):
    """Parse a single CSV row into a dict, handling duplicate columns."""
    issue = {}

    if merge_duplicates:
        for base_name, col_indices in header_index.items():
            if len(col_indices) == 1:
                idx = col_indices[0]
                value = row[idx].strip() if idx < len(row) else ""
                issue[base_name] = value
            else:
                # Multiple columns with the same header -> merge into a list
                values = []
                for idx in col_indices:
                    val = row[idx].strip() if idx < len(row) else ""
                    if val:
                        values.append(val)
                issue[base_name] = values
    else:
        # No merging: use suffixed names for duplicates
        counts = Counter()
        for i, header in enumerate(raw_headers):
            name = header.strip()
            if counts[name] > 0:
                key = f"{name}.{counts[name]}"
            else:
                key = name
            counts[name] += 1
            issue[key] = row[i].strip() if i < len(row) else ""

    return issue


def _clean_custom_field_names(issue):
    """Strip 'Custom field (...)' wrapper from field names."""
    cleaned = {}
    for key, value in issue.items():
        match = _CUSTOM_FIELD_RE.match(key)
        if match:
            clean_key = match.group(1)
            # Avoid collisions with existing field names
            if clean_key in cleaned:
                cleaned[key] = value  # keep original if collision
            else:
                cleaned[clean_key] = value
        else:
            cleaned[key] = value
    return cleaned


def _parse_comments(issue):
    """Parse Comment fields from semicolon-delimited strings into structured objects.

    Jira comment format: "dd/MMM/yy h:mm a;user@example.com;comment body"
    """
    comment_key = "Comment"
    if comment_key not in issue:
        return issue

    raw_comments = issue[comment_key]

    # Normalize to a list
    if isinstance(raw_comments, str):
        raw_comments = [raw_comments] if raw_comments else []

    parsed = []
    for raw in raw_comments:
        if not raw or not raw.strip():
            continue
        comment = _parse_single_comment(raw.strip())
        if comment:
            parsed.append(comment)

    issue[comment_key] = parsed
    return issue


def _parse_single_comment(text):
    """Parse a single comment string into a structured dict.

    Expected format: "dd/MMM/yy h:mm a;user@example.com;comment body"
    Falls back to raw text if parsing fails.
    """
    parts = text.split(";", 2)
    if len(parts) == 3:
        return {
            "date": parts[0].strip(),
            "author": parts[1].strip(),
            "body": parts[2].strip(),
        }
    # Can't parse structured format — return as raw text
    return {"body": text}


def get_field_names(filepath):
    """Read just the headers from a Jira CSV file and return unique field names.

    Useful for discovering available fields before setting up a mapping config.
    """
    filepath = Path(filepath)
    with open(filepath, newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        try:
            headers = next(reader)
        except StopIteration:
            return []

    # Deduplicate while preserving order
    seen = set()
    unique = []
    for h in headers:
        name = h.strip()
        if name not in seen:
            seen.add(name)
            unique.append(name)
    return unique
