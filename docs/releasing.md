# Release Coldplate for Home Assistant

The integration has its own version, independent of Home Assistant and
the Linux application. Use `X.Y.Z` in the
[manifest](../custom_components/coldplate/manifest.json) and `vX.Y.Z`
for the Git tag. The [Draft release workflow](../.github/workflows/release.yaml)
prepares a GitHub draft. A maintainer reviews and publishes it.

## Prepare a release PR

1. Set the version in the manifest. Use a patch for fixes and a minor
   version for new features. Before 1.0, bump the minor version for
   breaking changes. From 1.0 onwards, bump the major version for breaking
   changes.
2. Check the minimum Home Assistant version in [hacs.json](../hacs.json)
   against the [README](../README.md#before-you-start). Confirm the
   required Coldplate API version, the tested versions and any limitations.
   Update the [test pin](../requirements-test.txt) and
   [notes generator](../tools/release_notes.py) if requirements change.
3. Review the merged changes since the last tag against
   [Unreleased](../CHANGELOG.md). Describe migration and recovery for
   breaking changes, including changed entity IDs or blueprint inputs.
   Use absolute URLs for links in release notes so they work on GitHub
   and in Home Assistant.
4. Move the highlights below an empty `## [Unreleased]` section. Follow
   the [release format](#release-format) and keep the newest version first.
5. Run the [local checks](../CONTRIBUTING.md#local-checks) and preview
   the exact notes. Substitute the proposed tag throughout this guide.

```sh
python tools/release_notes.py v0.5.1
```

Review the result and merge the release PR after validation passes.

## Release format

- Use `## **vX.Y.Z** · N changes from M contributors · YYYY-MM-DD`.
  Count commits including merges and distinct human authors since the
  previous tag. Check the range with `git rev-list --count PREVIOUS..HEAD`
  and `git shortlog -sn PREVIOUS..HEAD`. Account for the release commit
  and the chosen merge method. Use singular forms for a count of one.
- Lead with up to seven highlights. Each starts with `**Feature.**` and
  one sentence of at most 20 words about what users can do. Keep version
  requirements and migration instructions visible before the full list.
  If there are additional fixes or performance improvements, summarise
  only those left out of the highlights, for example `### Plus 3 more bug fixes.`
- Copy the expandable **Full changelog** block from the previous release.
  Under `### What's Changed`, credit authors and link each merged PR or
  direct commit. End with a link comparing the previous and new tags.
  Keep the blank lines inside `<details>` so GitHub renders the Markdown.

## Tag the reviewed commit

Start with a clean checkout. Confirm the commit shown is the reviewed
release commit on `main` and that its checks passed. If `main` moved on,
check out the reviewed commit before tagging.

```sh
git switch main
git pull --ff-only origin main
git log -1 --oneline
git status --short
```

Run the preview again from that commit. Create and push only this tag.

```sh
tag=v0.5.1
python tools/release_notes.py "$tag" &&
  git tag -a "$tag" -m "Coldplate for Home Assistant $tag" &&
  git push origin "refs/tags/$tag"
```

The tag triggers [Validate](../.github/workflows/validate.yaml) again.
The draft job checks that the commit is on `main`, that the tag, manifest
and newest dated entry agree, and that no pending changes remain. Only
this job has write access.

## Review and publish

1. Open the draft under [Releases](https://github.com/sknowledge1/Coldplate_HA/releases).
   Check the tag, requirements, migration steps and links. Confirm that
   the notes cover only this release.
2. Download `coldplate.zip` and `SHA256SUMS` together. Run
   `sha256sum -c SHA256SUMS` and inspect `unzip -l coldplate.zip`.
   The ZIP contains the integration and licence under
   `custom_components/coldplate/`. Marketplace uses the tagged repository.
   The [blueprints](../blueprints/automation/coldplate) ship separately
   in GitHub's source archive.
3. Install the ZIP on a test instance, restart and pair with the demo.
   Check a reading, disconnection and reconnection. For upgrades, check
   that existing entries, entity IDs and automations still work.
4. Publish the reviewed draft. Verify the public download and release
   notes, then check installation via [Marketplace](../README.md#marketplace).

## If something fails

For a transient failure, check for an existing draft before rerunning the
failed job. If an upload was interrupted, check the assets and checksum
before publishing. Leave an incorrect draft unpublished. Fix the cause
in a PR and prepare a new version. Never move or reuse a published tag.
For a regression, document the impact and [backup recovery](../README.md#update-or-remove)
and ship a corrected release.
