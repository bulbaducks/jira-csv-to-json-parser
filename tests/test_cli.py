"""Tests for the CLI interface."""

import json
import os
import tempfile
from pathlib import Path

from jira_csv_parser.cli import main

FIXTURES_DIR = Path(__file__).parent / "fixtures"
SAMPLE_CSV = str(FIXTURES_DIR / "sample_jira_export.csv")


class TestBasicInvocation:
    """Test basic CLI usage."""

    def test_outputs_valid_json(self, capsys):
        result = main([SAMPLE_CSV])
        assert result == 0
        output = capsys.readouterr().out
        data = json.loads(output)
        assert len(data) == 4

    def test_pretty_output(self, capsys):
        main([SAMPLE_CSV, "--pretty"])
        output = capsys.readouterr().out
        assert "\n" in output
        assert "  " in output
        # Still valid JSON
        json.loads(output)

    def test_version(self, capsys):
        try:
            main(["--version"])
        except SystemExit:
            pass
        output = capsys.readouterr().out
        assert "0.1.0" in output


class TestListFields:
    """Test --list-fields flag."""

    def test_lists_field_names(self, capsys):
        result = main([SAMPLE_CSV, "--list-fields"])
        assert result == 0
        output = capsys.readouterr().out
        lines = output.strip().split("\n")
        assert "Issue key" in lines
        assert "Summary" in lines
        assert "Labels" in lines
        # Duplicates should not appear
        assert lines.count("Labels") == 1


class TestOutputFile:
    """Test writing output to a file."""

    def test_writes_to_file(self, capsys):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            out_path = f.name

        try:
            result = main([SAMPLE_CSV, "-o", out_path])
            assert result == 0

            with open(out_path) as f:
                data = json.load(f)
            assert len(data) == 4
            assert data[0]["Issue key"] == "PROJ-1"

            # Should print confirmation to stderr
            err = capsys.readouterr().err
            assert "4 issues" in err
        finally:
            os.unlink(out_path)


class TestFieldFiltering:
    """Test --fields flag."""

    def test_filters_fields(self, capsys):
        main([SAMPLE_CSV, "--fields", "Summary,Status"])
        output = capsys.readouterr().out
        data = json.loads(output)
        assert "Summary" in data[0]
        assert "Status" in data[0]
        assert "Priority" not in data[0]


class TestMapping:
    """Test --mapping flag."""

    def test_applies_mapping(self, capsys):
        mapping_path = str(
            Path(__file__).parent.parent / "configs" / "example_mapping.json"
        )
        main([SAMPLE_CSV, "--mapping", mapping_path, "--pretty"])
        output = capsys.readouterr().out
        data = json.loads(output)
        # Summary should be renamed to Name
        assert "Name" in data[0]
        assert "Summary" not in data[0]


class TestNoMerge:
    """Test --no-merge flag."""

    def test_no_merge_keeps_suffixed_names(self, capsys):
        main([SAMPLE_CSV, "--no-merge"])
        output = capsys.readouterr().out
        data = json.loads(output)
        assert "Labels" in data[0]
        assert "Labels.1" in data[0]
