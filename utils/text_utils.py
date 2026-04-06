import re

def clean_text(input_text: str) -> str:
    """
    Clean and normalize raw input text by removing list markers and excess whitespace.

    Processes each line individually to strip common list prefixes (bullets, dashes,
    asterisks, and ordered markers like "1." or "1)"), collapses internal whitespace,
    and discards any lines that are empty after cleaning.

    Args:
        input_text: Raw multi-line string that may contain list markers and
                    inconsistent whitespace.

    Returns:
        A cleaned multi-line string with list markers removed, internal whitespace
        normalized to single spaces, and blank lines omitted.

    Example:
        >>> clean_text("- Hello\\n* World\\n1. Foo")
        'Hello\\nWorld\\nFoo'
    """
    cleaned_lines = []
    for line in input_text.splitlines():
        cleaned_line = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s+", "", line).strip()
        if cleaned_line:
            cleaned_line = " ".join(cleaned_line.split())
            cleaned_lines.append(cleaned_line)
    return "\n".join(cleaned_lines)


def is_number(val: str) -> bool:
    """
    Determine whether a string represents a valid numeric value.

    Accepts integers and decimals with optional leading sign and thousands
    separators (commas). Commas are stripped before matching so that values
    like "1,000" and "1000" are both considered valid.

    Args:
        val: The string to evaluate.

    Returns:
        True if the entire string (after comma removal) matches a numeric
        pattern; False otherwise.

    Examples:
        >>> is_number("1,200.50")
        True
        >>> is_number("-42")
        True
        >>> is_number("12abc")
        False
    """
    return re.fullmatch(r"[-+]?\d{1,3}(?:[,\d]*)?(?:\.\d+)?", val.replace(",", "")) is not None


def parse_line(line: str) -> tuple[str, list[str]]:
    """
    Parse a line into a title and a list of parenthesis group contents.

    Iterates over each character to track parenthesis depth, separating the
    top-level title text from any parenthesised groups. Handles two special
    cases that naive splitting would mishandle:

    - Nested parentheses inside a group are preserved as part of that group's
      content rather than treated as group boundaries.
    - Escaped parentheses in the title (``\\(`` / ``\\)``) are treated as
      literal characters and included in the title rather than opening or
      closing a group.

    An unclosed opening parenthesis is appended back to the title to avoid
    silently dropping content.

    Args:
        line: A single text line that may contain parenthesised groups and/or
              escaped parentheses.

    Returns:
        A two-element tuple of:
            - **title** (str): The text outside all top-level parenthesis
              groups, with collapsed whitespace.
            - **groups** (list[str]): The contents of each top-level
              parenthesis group, in order, each with collapsed whitespace.

    Examples:
        >>> parse_line("Solicited (Ask for or try to obtain (something) from someone.)")
        ('Solicited', ['Ask for or try to obtain (something) from someone.'])

        >>> parse_line("Information System \\\\(IS) (Some property)")
        ('Information System (IS)', ['Some property'])
    """
    groups = []
    title_chars = []
    current_group = []
    depth = 0
    i = 0
    n = len(line)

    while i < n:
        ch = line[i]

        if ch == "\\" and i + 1 < n and line[i + 1] in ("(", ")"):
            escaped_char = line[i + 1]
            if depth == 0:
                title_chars.append(escaped_char)
            else:
                current_group.append(escaped_char)
            i += 2
            continue

        if ch == "(":
            if depth == 0:
                current_group = []
            else:
                current_group.append(ch)
            depth += 1
            i += 1
            continue

        if ch == ")":
            if depth > 0:
                depth -= 1
                if depth == 0:
                    groups.append(" ".join("".join(current_group).split()))
                    current_group = []
                else:
                    current_group.append(ch)
            else:
                title_chars.append(ch)
            i += 1
            continue

        if depth == 0:
            title_chars.append(ch)
        else:
            current_group.append(ch)
        i += 1

    if depth > 0:
        title_chars.append("(" + "".join(current_group))

    title_text = " ".join("".join(title_chars).split())
    return title_text, groups


def parse_lines(lines: list[str]) -> list[dict]:
    """
    Parse a list of cleaned lines into structured dictionaries.

    Applies ``parse_line`` to each entry and packages the results alongside
    the original line for traceability.

    Args:
        lines: A list of pre-cleaned text lines, typically produced by
               splitting the output of ``clean_text``.

    Returns:
        A list of dicts, one per input line, each containing:
            - **original** (str): The unmodified input line.
            - **title** (str): The text outside all parenthesis groups.
            - **groups** (list[str]): The contents of each parenthesis group.

    Example:
        >>> parse_lines(["Foo (bar)", "Baz"])
        [
            {"original": "Foo (bar)", "title": "Foo", "groups": ["bar"]},
            {"original": "Baz", "title": "Baz", "groups": []},
        ]
    """
    result = []
    for ln in lines:
        title_text, groups = parse_line(ln)
        result.append({
            "original": ln,
            "title": title_text,
            "groups": groups,
        })
    return result