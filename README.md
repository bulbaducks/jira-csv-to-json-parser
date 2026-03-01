# jira-csv-to-json-parser

Convert Jira CSV exports to structured JSON for Notion database imports and Jira bulk updates.

## Why

When you don't have direct API or AI tool access to your Jira instance, the workflow is:

1. **Export** issues from Jira as CSV
2. **Run this tool** to convert to structured JSON
3. **Import** the JSON into Notion or use it for Jira bulk updates

## Install

```bash
pip install -e .
```

## Usage

### Basic conversion (outputs to stdout)

```bash
jira-csv-parse export.csv --pretty
```

### Save to file

```bash
jira-csv-parse export.csv -o output.json --pretty
```

### List available fields in a CSV

```bash
jira-csv-parse export.csv --list-fields
```

### Filter specific fields

```bash
jira-csv-parse export.csv --fields "Summary,Status,Assignee,Labels" --pretty
```

### Apply a field mapping (for Notion import or custom schema)

```bash
jira-csv-parse export.csv --mapping configs/example_mapping.json --pretty
```

### Disable duplicate column merging

```bash
jira-csv-parse export.csv --no-merge
```

## How it handles Jira CSV quirks

Jira CSV exports have non-standard behaviors that this tool handles automatically:

- **Duplicate column headers** — Multi-value fields like Labels, Components, and Comments appear as repeated columns. The parser merges them into JSON arrays.
- **Custom field naming** — Fields exported as `Custom field (Story Points)` are cleaned to just `Story Points`.
- **Comment parsing** — Jira's semicolon-delimited comment format (`date;author;body`) is parsed into structured objects.
- **Multi-value cells** — Sprint and other fields with comma-separated values in a single cell are preserved as-is for downstream processing.

## Field mapping configuration

Create a JSON config to map Jira fields to your target schema:

```json
{
  "field_mappings": {
    "Summary": {"target_field": "Name", "type": "title"},
    "Status": {"target_field": "Status", "type": "select"},
    "Labels": {"target_field": "Tags", "type": "multi_select"},
    "Assignee": {"target_field": "Assignee", "type": "text"}
  },
  "include_unmapped": false
}
```

See `configs/example_mapping.json` for a full example.

## Run as a Python module

```bash
python -m jira_csv_parser export.csv --pretty
```

## Tests

```bash
pip install pytest
python -m pytest tests/ -v
```

## Project structure

```
src/jira_csv_parser/
├── cli.py         # CLI entry point (argparse)
├── parser.py      # Core CSV parsing (handles Jira quirks)
├── formatter.py   # JSON output formatting (raw & mapped modes)
└── config.py      # Field mapping config loader
```
