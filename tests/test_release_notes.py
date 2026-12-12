"""Exercise the checks used before drafting a GitHub release."""

import pytest

from tools.release_notes import release_notes

PENDING = "## [Unreleased]\n\n"
NOTES = "### Fixed\n\n- Keep the key when the PC moves."
LATEST = f"## [0.10.0] - 2026-12-12\n\n{NOTES}\n\n"
OLDER = "## [0.9.0] - 2026-12-11\n\n### Added\n\n- Pair by address.\n"


def test_before_first_release():
    assert release_notes(PENDING + NOTES, "0.1.0") == ""
    with pytest.raises(ValueError, match="Unreleased"):
        release_notes(PENDING + NOTES, "0.1.0", "v0.1.0")
    with pytest.raises(ValueError, match="dated"):
        release_notes(PENDING, "0.1.0", "v0.1.0")


def test_only_latest_notes_are_drafted():
    text = PENDING + LATEST + OLDER
    assert release_notes(text, "0.10.0", "v0.10.0") == NOTES
    with pytest.raises(ValueError, match="tag"):
        release_notes(text, "0.10.0", "v0.9.0")
    with pytest.raises(ValueError, match="manifest"):
        release_notes(text, "0.11.0", "v0.11.0")


@pytest.mark.parametrize(
    "text",
    [
        LATEST,
        PENDING + LATEST + LATEST,
        PENDING + LATEST + OLDER.replace("0.9.0", "0.11.0"),
        PENDING + LATEST + OLDER.replace("12-11", "12-13"),
        PENDING + LATEST.replace("12-12", "02-30"),
        PENDING + LATEST.replace("2026-12-12", "today"),
        PENDING + LATEST.replace(NOTES, "### Fixed"),
    ],
)
def test_invalid_history(text):
    with pytest.raises(ValueError):
        release_notes(text, "0.10.0")
