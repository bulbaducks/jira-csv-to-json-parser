"""Tests for the Jira CSV parser."""

import os
from pathlib import Path

from jira_csv_parser.parser import (
    get_field_names,
    parse_csv,
    parse_csv_string,
)

FIXTURES_DIR = Path(__file__).parent / "fixtures"
SAMPLE_CSV = FIXTURES_DIR / "sample_jira_export.csv"


class TestDuplicateColumnMerging:
    """Test that duplicate column headers are merged into lists."""

    def test_labels_merged_into_list(self):
        issues = parse_csv(SAMPLE_CSV)
        # PROJ-1 has: backend, authentication, (empty)
        assert issues[0]["Labels"] == ["backend", "authentication"]

    def test_three_labels(self):
        issues = parse_csv(SAMPLE_CSV)
        # PROJ-2 has: frontend, ui, design
        assert issues[1]["Labels"] == ["frontend", "ui", "design"]

    def test_single_label(self):
        issues = parse_csv(SAMPLE_CSV)
        # PROJ-3 has: docs, (empty), (empty)
        assert issues[2]["Labels"] == ["docs"]

    def test_components_merged(self):
        issues = parse_csv(SAMPLE_CSV)
        # PROJ-4 has: UI, Mobile
        assert issues[3]["Component/s"] == ["UI", "Mobile"]

    def test_single_component(self):
        issues = parse_csv(SAMPLE_CSV)
        # PROJ-1 has: API, (empty)
        assert issues[0]["Component/s"] == ["API"]

    def test_no_merge_mode(self):
        issues = parse_csv(SAMPLE_CSV, merge_duplicates=False)
        # Should have suffixed keys
        assert "Labels" in issues[0]
        assert "Labels.1" in issues[0]
        assert "Labels.2" in issues[0]


class TestCommentParsing:
    """Test comment field parsing."""

    def test_two_comments(self):
        issues = parse_csv(SAMPLE_CSV)
        comments = issues[0]["Comment"]
        assert len(comments) == 2

    def test_comment_structure(self):
        issues = parse_csv(SAMPLE_CSV)
        comment = issues[0]["Comment"][0]
        assert comment["date"] == "10/Jan/24 2:00 PM"
        assert comment["author"] == "jane.smith@example.com"
        assert "root cause" in comment["body"]

    def test_single_comment(self):
        issues = parse_csv(SAMPLE_CSV)
        comments = issues[1]["Comment"]
        assert len(comments) == 1
        assert comments[0]["author"] == "bob.jones@example.com"

    def test_no_comments(self):
        issues = parse_csv(SAMPLE_CSV)
        # PROJ-3 has no comments
        comments = issues[2]["Comment"]
        assert comments == []


class TestCustomFieldCleaning:
    """Test Custom field name cleaning."""

    def test_custom_field_stripped(self):
        issues = parse_csv(SAMPLE_CSV)
        # "Custom field (Story Points)" -> "Story Points"
        assert "Story Points" in issues[0]
        assert "Custom field (Story Points)" not in issues[0]

    def test_custom_field_value(self):
        issues = parse_csv(SAMPLE_CSV)
        assert issues[0]["Story Points"] == "5"
        assert issues[1]["Story Points"] == "8"

    def test_epic_link_cleaned(self):
        issues = parse_csv(SAMPLE_CSV)
        assert "Epic Link" in issues[0]
        assert issues[0]["Epic Link"] == "PROJ-100"

    def test_keep_custom_field_names(self):
        issues = parse_csv(SAMPLE_CSV, clean_custom_fields=False)
        assert "Custom field (Story Points)" in issues[0]
        assert "Story Points" not in issues[0]


class TestSingleValueFields:
    """Test that non-duplicate fields are parsed as plain strings."""

    def test_summary(self):
        issues = parse_csv(SAMPLE_CSV)
        assert issues[0]["Summary"] == "Login page throws 500 error on submit"

    def test_status(self):
        issues = parse_csv(SAMPLE_CSV)
        assert issues[0]["Status"] == "Open"
        assert issues[2]["Status"] == "Done"

    def test_multiline_description(self):
        issues = parse_csv(SAMPLE_CSV)
        desc = issues[0]["Description"]
        assert "Steps to reproduce:" in desc
        assert "\n" in desc

    def test_issue_key(self):
        issues = parse_csv(SAMPLE_CSV)
        assert issues[0]["Issue key"] == "PROJ-1"
        assert issues[3]["Issue key"] == "PROJ-4"


class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_empty_csv(self):
        issues = parse_csv_string("")
        assert issues == []

    def test_headers_only(self):
        issues = parse_csv_string("Summary,Status,Priority\n")
        assert issues == []

    def test_single_row(self):
        csv_text = "Summary,Status\nTest issue,Open\n"
        issues = parse_csv_string(csv_text)
        assert len(issues) == 1
        assert issues[0]["Summary"] == "Test issue"

    def test_sprint_field(self):
        issues = parse_csv(SAMPLE_CSV)
        # PROJ-2 has "Sprint 5, Sprint 6" in a single cell
        assert issues[1]["Sprint"] == "Sprint 5, Sprint 6"

    def test_issue_count(self):
        issues = parse_csv(SAMPLE_CSV)
        assert len(issues) == 4


class TestGetFieldNames:
    """Test the field name discovery utility."""

    def test_returns_unique_names(self):
        names = get_field_names(SAMPLE_CSV)
        # Labels appears 3 times but should only be listed once
        assert names.count("Labels") == 1

    def test_field_order_preserved(self):
        names = get_field_names(SAMPLE_CSV)
        assert names[0] == "Issue key"
        assert "Summary" in names

    def test_includes_custom_fields(self):
        names = get_field_names(SAMPLE_CSV)
        assert "Custom field (Story Points)" in names
