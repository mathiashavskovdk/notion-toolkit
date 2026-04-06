"""Tests for utils/text_utils.py — pure functions, no mocking required."""
import pytest
from utils.text_utils import clean_text, is_number, parse_line, parse_lines


# ---------------------------------------------------------------------------
# clean_text
# ---------------------------------------------------------------------------

class TestCleanText:
    def test_removes_dash_bullet(self):
        assert clean_text("- Hello") == "Hello"

    def test_removes_asterisk_bullet(self):
        assert clean_text("* World") == "World"

    def test_removes_bullet_character(self):
        assert clean_text("• Item") == "Item"

    def test_removes_numbered_dot(self):
        assert clean_text("1. First") == "First"
        assert clean_text("10. Tenth") == "Tenth"

    def test_removes_numbered_paren(self):
        assert clean_text("1) First") == "First"
        assert clean_text("42) Answer") == "Answer"

    def test_multiline_mixed_markers(self):
        result = clean_text("- Hello\n* World\n1. Foo")
        assert result == "Hello\nWorld\nFoo"

    def test_strips_leading_and_trailing_whitespace(self):
        assert clean_text("  Hello  ") == "Hello"

    def test_collapses_internal_whitespace(self):
        assert clean_text("Hello   World") == "Hello World"

    def test_discards_blank_lines(self):
        result = clean_text("Hello\n\n\nWorld")
        assert result == "Hello\nWorld"

    def test_discards_whitespace_only_lines(self):
        result = clean_text("Hello\n   \nWorld")
        assert result == "Hello\nWorld"

    def test_empty_string(self):
        assert clean_text("") == ""

    def test_all_blank_lines(self):
        assert clean_text("\n\n\n") == ""

    def test_no_markers(self):
        assert clean_text("Plain text") == "Plain text"

    def test_marker_not_stripped_without_trailing_space(self):
        # "1.Text" (no space after marker) should NOT be stripped
        assert clean_text("1.Text") == "1.Text"

    def test_indented_marker(self):
        assert clean_text("   - Indented item") == "Indented item"


# ---------------------------------------------------------------------------
# is_number
# ---------------------------------------------------------------------------

class TestIsNumber:
    def test_plain_integer(self):
        assert is_number("42") is True

    def test_negative_integer(self):
        assert is_number("-42") is True

    def test_positive_sign_integer(self):
        assert is_number("+7") is True

    def test_decimal(self):
        assert is_number("3.14") is True

    def test_negative_decimal(self):
        assert is_number("-1.5") is True

    def test_thousands_separator(self):
        assert is_number("1,200") is True
        assert is_number("1,200.50") is True

    def test_large_number_with_commas(self):
        assert is_number("1,000,000") is True

    def test_zero(self):
        assert is_number("0") is True

    def test_alpha_string(self):
        assert is_number("abc") is False

    def test_alphanumeric(self):
        assert is_number("12abc") is False

    def test_empty_string(self):
        assert is_number("") is False

    def test_only_decimal_point(self):
        assert is_number(".") is False

    def test_only_sign(self):
        assert is_number("-") is False

    def test_spaces_not_allowed(self):
        assert is_number("1 000") is False


# ---------------------------------------------------------------------------
# parse_line
# ---------------------------------------------------------------------------

class TestParseLine:
    def test_no_groups(self):
        title, groups = parse_line("Hello World")
        assert title == "Hello World"
        assert groups == []

    def test_single_group(self):
        title, groups = parse_line("Foo (bar)")
        assert title == "Foo"
        assert groups == ["bar"]

    def test_multiple_groups(self):
        title, groups = parse_line("Title (first) (second)")
        assert title == "Title"
        assert groups == ["first", "second"]

    def test_nested_parentheses_in_group(self):
        title, groups = parse_line(
            "Solicited (Ask for or try to obtain (something) from someone.)"
        )
        assert title == "Solicited"
        assert groups == ["Ask for or try to obtain (something) from someone."]

    def test_escaped_open_paren_in_title(self):
        title, groups = parse_line(r"Information System \(IS) (Some property)")
        assert title == "Information System (IS)"
        assert groups == ["Some property"]

    def test_escaped_close_paren_in_title(self):
        title, groups = parse_line(r"Foo \) Bar (group)")
        assert title == "Foo ) Bar"
        assert groups == ["group"]

    def test_unclosed_paren_appended_to_title(self):
        # Unclosed paren should not silently drop content
        title, groups = parse_line("Title (unclosed")
        assert "unclosed" in title
        assert groups == []

    def test_empty_group(self):
        title, groups = parse_line("Title ()")
        assert title == "Title"
        assert groups == [""]

    def test_group_whitespace_collapsed(self):
        title, groups = parse_line("Title (  spaced   content  )")
        assert groups == ["spaced content"]

    def test_title_whitespace_collapsed(self):
        title, groups = parse_line("  Hello   World  (group)")
        assert title == "Hello World"

    def test_empty_string(self):
        title, groups = parse_line("")
        assert title == ""
        assert groups == []

    def test_unmatched_close_paren_goes_to_title(self):
        title, groups = parse_line("Hello ) World")
        assert ")" in title
        assert groups == []

    def test_group_only_no_title(self):
        title, groups = parse_line("(just a group)")
        assert title == ""
        assert groups == ["just a group"]

    def test_deeply_nested_parentheses(self):
        title, groups = parse_line("T (a (b (c) d) e)")
        assert title == "T"
        assert groups == ["a (b (c) d) e"]


# ---------------------------------------------------------------------------
# parse_lines
# ---------------------------------------------------------------------------

class TestParseLines:
    def test_basic(self):
        result = parse_lines(["Foo (bar)", "Baz"])
        assert result == [
            {"original": "Foo (bar)", "title": "Foo", "groups": ["bar"]},
            {"original": "Baz", "title": "Baz", "groups": []},
        ]

    def test_empty_list(self):
        assert parse_lines([]) == []

    def test_original_preserved_unchanged(self):
        line = "  padded  (group)  "
        result = parse_lines([line])
        assert result[0]["original"] == line

    def test_multiple_groups_per_line(self):
        result = parse_lines(["A (x) (y)"])
        assert result[0]["groups"] == ["x", "y"]

    def test_preserves_order(self):
        lines = ["First (a)", "Second (b)", "Third (c)"]
        result = parse_lines(lines)
        assert [r["title"] for r in result] == ["First", "Second", "Third"]
        assert [r["groups"] for r in result] == [["a"], ["b"], ["c"]]

    def test_single_line_no_groups(self):
        result = parse_lines(["Plain"])
        assert result == [{"original": "Plain", "title": "Plain", "groups": []}]
