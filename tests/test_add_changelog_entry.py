import pytest

from add_changelog_entry import add_entry

URL = "https://github.com/o/r"
LINE = f"- [#9]({URL}/pull/9) - Updated x"


def add(text, section="Changed"):
    return add_entry(text, 9, "Updated x", URL, section)


def test_appends_to_plain_section():
    text = "# C\n\n## 1.0dev - [X]\n\n### Added\n\n- a\n\n### Changed\n\n- b\n\n### Removed\n\n## 0.9\n"
    new, status = add(text)
    assert status == "added"
    assert "- b\n" + LINE + "\n\n### Removed" in new


def test_backticked_heading():
    text = "# C\n\n## 4.3.0dev - [XXXX-XX-XX]\n\n### `Added`\n\n### `Changed`\n\n- b\n\n### `Fixed`\n"
    new, status = add(text)
    assert status == "added"
    assert "### `Changed`\n\n- b\n" + LINE in new


def test_missing_section_matches_backtick_style():
    text = "# C\n\n## 1.0dev\n\n### `Added`\n\n- a\n\n## 0.9\n\n### `Changed`\n\n- old\n"
    new, _ = add(text)
    assert "- a\n\n### `Changed`\n\n" + LINE + "\n\n## 0.9" in new


def test_missing_section_plain_style():
    new, _ = add("# C\n\n## 1.0dev\n\n### Added\n\n- a\n")
    assert new.endswith("- a\n\n### Changed\n\n" + LINE + "\n")


def test_empty_section_and_placeholder():
    new, _ = add("# C\n\n## 1.0dev\n\n### Changed\n\n### Removed\n")
    assert "### Changed\n\n" + LINE + "\n\n### Removed" in new
    new, _ = add("# C\n\n## 1.0dev\n\n### Changed\n\n-\n\n### Removed\n")
    assert "### Changed\n\n" + LINE + "\n\n### Removed" in new


@pytest.mark.parametrize("heading", ["## [v1.1.0]", "## 1.2.0 - [2026-01-01]"])
def test_released_section_is_left_alone(heading):
    text = f"# C\n\n{heading}\n\n### Changed\n\n- b\n"
    assert add(text) == (text, "released")


@pytest.mark.parametrize("heading", ["## [Unreleased]", "## 2.0.0dev - [XXXX-XX-XX]"])
def test_unreleased_markers(heading):
    assert add(f"# C\n\n{heading}\n\n### Changed\n\n- b\n")[1] == "added"


def test_already_present():
    text = f"# C\n\n## 1.0dev\n\n### Changed\n\n{LINE}\n"
    assert add(text) == (text, "present")


def test_custom_section():
    new, _ = add("# C\n\n## 1.0dev\n\n### Dependencies\n\n- a\n", section="Dependencies")
    assert "- a\n" + LINE in new


def test_link_last_style_is_followed():
    text = "# C\n\n## 4.3.0dev\n\n### `Changed`\n\n- Updated version [#288](https://github.com/o/r/pull/288)\n"
    new, _ = add(text)
    assert new.endswith("- Updated version [#288](https://github.com/o/r/pull/288)\n- Updated x [#9](https://github.com/o/r/pull/9)\n")
