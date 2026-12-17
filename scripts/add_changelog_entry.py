#!/usr/bin/env python3
"""Add a line for a PR under a section (default `Changed`) of the newest version in CHANGELOG.md.

Handles `### Changed` and `` ### `Changed` `` headings, and puts the PR link first or last
depending on what the existing lines in the newest version do.
Does nothing if the changelog already links to the PR, or if the newest version heading
looks released (no "dev" or "unreleased" in it). Prints what it did and exits 0.
"""

import argparse
import re
from pathlib import Path

UNRELEASED = re.compile(r"dev|unreleased", re.IGNORECASE)
LINK_FIRST = re.compile(r"^- \[#\d+\]\(")
LINK_LAST = re.compile(r"\[#\d+\]\([^)]*\)\s*$")


def section_heading(line, section):
    """True if `line` is a `### <section>` heading, with or without backticks."""
    m = re.match(r"^###\s+`?([^`]+?)`?\s*$", line)
    return bool(m) and m.group(1).strip().lower() == section.lower()


def add_entry(text, pr, entry, repo_url, section="Changed"):
    """Return (new_text, status) where status is 'added', 'present' or 'released'."""
    if f"/pull/{pr})" in text:
        return text, "present"
    lines = text.split("\n")

    # The newest version section: from the first "## " heading to the next one
    start = next((i for i, line in enumerate(lines) if line.startswith("## ")), None)
    if start is None or not UNRELEASED.search(lines[start]):
        return text, "released"
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))

    # Follow the section's style: "- [#1](url) - text" (default) or "- text [#1](url)"
    items = [lines[i] for i in range(start, end) if lines[i].startswith("- ")]
    link_first = sum(bool(LINK_FIRST.match(item)) for item in items)
    link_last = sum(bool(LINK_LAST.search(item)) for item in items)
    link = f"[#{pr}]({repo_url}/pull/{pr})"
    line = f"- {entry} {link}" if link_last > link_first else f"- {link} - {entry}"
    heading = next((i for i in range(start, end) if section_heading(lines[i], section)), None)
    if heading is None:
        # Match the backtick style of other ### headings in this version, if any
        styled = any(re.match(r"^###\s+`", lines[i]) for i in range(start, end))
        title = f"### `{section}`" if styled else f"### {section}"
        insert = end
        while insert > start and not lines[insert - 1].strip():
            insert -= 1
        lines[insert:insert] = ["", title, "", line]
    else:
        section_end = next((i for i in range(heading + 1, end) if re.match(r"^#{2,3} ", lines[i])), end)
        items = [i for i in range(heading + 1, section_end) if lines[i].startswith("- ") or lines[i].strip() == "-"]
        # A lone "-" placeholder (from templates) is replaced
        placeholder = [i for i in items if lines[i].strip() == "-"]
        if placeholder:
            lines[placeholder[0]] = line
        elif items:
            lines.insert(items[-1] + 1, line)
        else:
            lines[heading + 1 : heading + 1] = ["", line]
    return "\n".join(lines), "added"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pr", required=True, type=int)
    parser.add_argument("--entry", required=True, help="Text after the PR link")
    parser.add_argument("--repo-url", required=True, help="e.g. https://github.com/owner/repo")
    parser.add_argument("--section", default="Changed")
    parser.add_argument("--changelog", default="CHANGELOG.md")
    args = parser.parse_args()

    path = Path(args.changelog)
    if not path.exists():
        print("no changelog")
        return
    text, status = add_entry(path.read_text(), args.pr, args.entry, args.repo_url.rstrip("/"), args.section)
    if status == "added":
        path.write_text(text)
    print(status)


if __name__ == "__main__":
    main()
