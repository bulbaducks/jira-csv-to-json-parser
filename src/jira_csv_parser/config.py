"""Field mapping configuration loader.

Loads JSON config files that define how Jira CSV fields map to target
system fields (e.g., Notion database properties, Jira API payloads).
"""

import json
from pathlib import Path


def load_mapping(filepath):
    """Load a field mapping configuration from a JSON file.

    Args:
        filepath: Path to the mapping JSON file.

    Returns:
        Dict with 'field_mappings' and optional 'include_unmapped' keys.

    Raises:
        FileNotFoundError: If the config file doesn't exist.
        ValueError: If the config is missing required keys.
    """
    filepath = Path(filepath)
    with open(filepath, encoding="utf-8") as f:
        config = json.load(f)

    if "field_mappings" not in config:
        raise ValueError(
            f"Config file {filepath} missing required key 'field_mappings'"
        )

    # Ensure include_unmapped has a default
    config.setdefault("include_unmapped", False)

    return config
