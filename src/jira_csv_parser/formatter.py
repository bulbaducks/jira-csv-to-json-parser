"""JSON output formatter.

Transforms parsed Jira issue dicts into target-specific JSON structures.
Supports raw output (no transformation) and mapped output (field renaming
and type hints via a mapping config).
"""

import json


def format_issues(issues, *, mapping=None, fields=None, pretty=False):
    """Format parsed issues as a JSON string.

    Args:
        issues: List of parsed issue dicts from parser.
        mapping: Optional mapping config dict (from config.load_mapping).
        fields: Optional list of field names to include (filters output).
        pretty: If True, pretty-print with indentation.

    Returns:
        JSON string.
    """
    formatted = []
    for issue in issues:
        if mapping:
            formatted.append(_apply_mapping(issue, mapping))
        elif fields:
            formatted.append(_filter_fields(issue, fields))
        else:
            formatted.append(issue)

    indent = 2 if pretty else None
    return json.dumps(formatted, indent=indent, ensure_ascii=False, default=str)


def _apply_mapping(issue, mapping):
    """Apply a field mapping to transform an issue dict.

    The mapping config looks like:
    {
        "field_mappings": {
            "Summary": {"target_field": "Name", "type": "title"},
            "Labels": {"target_field": "Tags", "type": "multi_select"}
        },
        "include_unmapped": false
    }
    """
    field_mappings = mapping["field_mappings"]
    include_unmapped = mapping.get("include_unmapped", False)

    result = {}
    for source_field, value in issue.items():
        if source_field in field_mappings:
            mapping_entry = field_mappings[source_field]
            target_field = mapping_entry["target_field"]
            result[target_field] = {
                "value": value,
                "type": mapping_entry.get("type", "text"),
            }
        elif include_unmapped:
            result[source_field] = {"value": value, "type": "text"}

    return result


def _filter_fields(issue, fields):
    """Filter an issue dict to include only the specified fields."""
    return {k: v for k, v in issue.items() if k in fields}
