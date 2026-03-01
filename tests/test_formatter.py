"""Tests for the JSON formatter."""

import json

from jira_csv_parser.formatter import format_issues


class TestRawOutput:
    """Test raw (unmapped) output mode."""

    def test_basic_output(self):
        issues = [{"Summary": "Test", "Status": "Open"}]
        result = json.loads(format_issues(issues))
        assert len(result) == 1
        assert result[0]["Summary"] == "Test"

    def test_list_values_preserved(self):
        issues = [{"Labels": ["backend", "frontend"]}]
        result = json.loads(format_issues(issues))
        assert result[0]["Labels"] == ["backend", "frontend"]

    def test_pretty_print(self):
        issues = [{"Summary": "Test"}]
        output = format_issues(issues, pretty=True)
        assert "\n" in output
        assert "  " in output

    def test_compact_output(self):
        issues = [{"Summary": "Test"}]
        output = format_issues(issues, pretty=False)
        assert "\n" not in output

    def test_empty_issues(self):
        result = json.loads(format_issues([]))
        assert result == []


class TestMappedOutput:
    """Test output with field mapping applied."""

    MAPPING = {
        "field_mappings": {
            "Summary": {"target_field": "Name", "type": "title"},
            "Status": {"target_field": "Status", "type": "select"},
            "Labels": {"target_field": "Tags", "type": "multi_select"},
        },
        "include_unmapped": False,
    }

    def test_fields_renamed(self):
        issues = [{"Summary": "Test issue", "Status": "Open", "Labels": ["a"]}]
        result = json.loads(format_issues(issues, mapping=self.MAPPING))
        assert "Name" in result[0]
        assert "Summary" not in result[0]

    def test_type_included(self):
        issues = [{"Summary": "Test", "Status": "Open", "Labels": ["a"]}]
        result = json.loads(format_issues(issues, mapping=self.MAPPING))
        assert result[0]["Name"]["type"] == "title"
        assert result[0]["Name"]["value"] == "Test"

    def test_unmapped_excluded(self):
        issues = [{"Summary": "Test", "Priority": "High"}]
        result = json.loads(format_issues(issues, mapping=self.MAPPING))
        assert "Priority" not in result[0]

    def test_include_unmapped(self):
        mapping = {**self.MAPPING, "include_unmapped": True}
        issues = [{"Summary": "Test", "Priority": "High"}]
        result = json.loads(format_issues(issues, mapping=mapping))
        assert "Priority" in result[0]
        assert result[0]["Priority"]["type"] == "text"

    def test_multi_select_list_preserved(self):
        issues = [{"Summary": "T", "Status": "O", "Labels": ["a", "b", "c"]}]
        result = json.loads(format_issues(issues, mapping=self.MAPPING))
        assert result[0]["Tags"]["value"] == ["a", "b", "c"]
        assert result[0]["Tags"]["type"] == "multi_select"


class TestFieldFiltering:
    """Test field filtering without mapping."""

    def test_filter_fields(self):
        issues = [{"Summary": "Test", "Status": "Open", "Priority": "High"}]
        result = json.loads(
            format_issues(issues, fields=["Summary", "Status"])
        )
        assert "Summary" in result[0]
        assert "Status" in result[0]
        assert "Priority" not in result[0]

    def test_filter_nonexistent_field(self):
        issues = [{"Summary": "Test"}]
        result = json.loads(
            format_issues(issues, fields=["Summary", "DoesNotExist"])
        )
        assert "Summary" in result[0]
        assert "DoesNotExist" not in result[0]
