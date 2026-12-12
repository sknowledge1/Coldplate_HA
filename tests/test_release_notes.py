"""Exercise the checks used before drafting a GitHub release."""

import pytest

from tools.release_notes import REPO, github_notes, release_notes

PR = f"[#2]({REPO}/pull/2)"
COMMIT = f"[`4313c0e`]({REPO}/commit/4313c0e)"
CHANGE = f"- Keep the key when the PC moves ({PR})"
ENTRY = f"### Fixed\n\n{CHANGE}"
TITLE = "# Changelog\n\n"
LATEST = f"## [0.10.0] - 2026-12-12\n\n{ENTRY}\n\n"
OLDER = f"## [0.9.0] - 2026-12-11\n\n### Added\n\n- Pair by address ({COMMIT})\n\n"
LINK = f"[0.10.0]: {REPO}/releases/tag/v0.10.0\n"
HISTORY = TITLE + LATEST + OLDER + LINK + LINK.replace("0.10.0", "0.9.0")


def test_only_latest_notes_are_drafted():
    assert release_notes(HISTORY, "0.10.0", "v0.10.0") == ENTRY
    with pytest.raises(ValueError, match="tag"):
        release_notes(HISTORY, "0.10.0", "v0.9.0")
    with pytest.raises(ValueError, match="manifest"):
        release_notes(HISTORY, "0.11.0", "v0.11.0")


def test_notice_and_ordered_groups():
    entry = f"""_Back up your configuration before updating._

### Changed

- **Breaking:** Rename the flow sensor ({PR}, {COMMIT})

### Added

- Show the pump speed ({COMMIT})

### Removed

- Remove the old flow sensor ({PR})

{ENTRY}"""
    text = TITLE + LATEST.replace(ENTRY, entry) + LINK
    assert release_notes(text, "0.10.0") == entry


def test_notice_only_release():
    text = TITLE + LATEST.replace(ENTRY, "_First release._") + LINK
    assert release_notes(text, "0.10.0") == "_First release._"


@pytest.mark.parametrize(
    "text",
    [
        TITLE,
        TITLE + "## [Unreleased]\n\n" + LATEST + LINK,
        HISTORY.replace(TITLE, ""),
        HISTORY.replace(OLDER, LATEST),
        HISTORY.replace("0.9.0", "0.11.0"),
        HISTORY.replace("12-11", "12-13"),
        HISTORY.replace("12-12", "02-30"),
        HISTORY.replace("2026-12-12", "today"),
        HISTORY.replace(LINK, ""),
        HISTORY + LINK,
        HISTORY.replace("tag/v0.9.0", "tag/v0.8.0"),
        HISTORY.replace(ENTRY, ""),
        HISTORY.replace(ENTRY, "### Fixed"),
        HISTORY.replace(ENTRY, CHANGE),
        HISTORY.replace(ENTRY, f"{ENTRY}\n\n{ENTRY}"),
        HISTORY.replace(ENTRY, f"{ENTRY}\n\n### Added\n\n{CHANGE}"),
        HISTORY.replace("### Fixed", "### Highlights"),
        HISTORY.replace(CHANGE, "- Keep the key"),
        HISTORY.replace("pull/2", "pull/3"),
        HISTORY.replace("commit/4313c0e", "commit/1234567"),
        HISTORY.replace("Keep the key", "A" * 91),
        HISTORY.replace(CHANGE, "\n".join([CHANGE] * 26)),
    ],
)
def test_invalid_history(text):
    with pytest.raises(ValueError):
        release_notes(text, "0.10.0")


def test_github_notes_wrap_the_entry_with_downloads_and_versioned_instructions():
    notes = github_notes(ENTRY, "v0.10.0", "2026.12.0")
    intro, downloads = notes.split(f"\n\n{ENTRY}\n\n### Downloads\n\n")
    assert "Home Assistant 2026.12.0" in intro
    assert "`coldplate.zip`" in downloads
    assert "`SHA256SUMS`" in downloads
    assert f"[Changelog]({REPO}/blob/main/CHANGELOG.md)" in downloads
    assert (
        f"[Installation and pairing]({REPO}/blob/v0.10.0/README.md#install)"
        in downloads
    )


def test_github_notes_keep_the_requirement_in_the_notice_only():
    entry = f"_Requires Home Assistant 2026.12.0._\n\n{ENTRY}"
    notes = github_notes(entry, "v0.10.0", "2026.12.0")
    assert entry in notes
    assert notes.count("Home Assistant 2026.12.0") == 1
