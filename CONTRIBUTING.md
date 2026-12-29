# Contributing to Coldplate for Home Assistant

Use [issues](https://github.com/sknowledge1/Coldplate_HA/issues) for
bugs and feature ideas. Check for an existing report first. Include
[steps to reproduce](docs/troubleshooting.md#report-a-problem) for a bug.
Report [security problems privately](SECURITY.md).

## Local checks

Validate tests the latest stable Home Assistant Core release on PyPI and
the minimum in [hacs.json](hacs.json) daily, on changes and before release
drafts. Run these commands from the repository root for each target in a
fresh environment. Replace `latest` with `minimum` for the second run.
Use the Python version required by that Core release (currently 3.14.2
or newer in the 3.14 series).

```sh
target=latest
version=$(python3 tools/ha_version.py "$target")
python3.14 -m venv ".venv/$target"
. ".venv/$target/bin/activate"
python -m pip install -r requirements-test.txt \
  "homeassistant==$version" "pytest-homeassistant==$version"
ruff check .
ruff format --check .
rumdl check --no-cache . .github/pull_request_template.md
python tools/release_notes.py
python -m pytest -q
deactivate
```

The tests use a reduced demo recording, simulated connections and
Coldplate's fixed signature vectors. No hardware, live Home Assistant
instance or pairing key is needed. [Validate](.github/workflows/validate.yaml)
also runs hassfest and the Marketplace checks.

| If you change | Check |
| --- | --- |
| Pairing, authentication or network handling | [Client tests](tests/test_client.py) and the [API contract](https://github.com/sknowledge1/Coldplate/blob/main/docs/04_home-assistant.md) |
| Configuration, devices, entities or diagnostics | [Integration tests](tests/test_integration.py), including sleep, missing samples and reconnection |
| Automations | [Blueprint tests](tests/test_blueprints.py) with required and optional inputs |
| Guides or release notes | Markdown links, current UI labels, example IDs and the [release checks](tests/test_release_notes.py) |

For a manual check, copy [the coldplate folder](custom_components/coldplate)
into `custom_components/` in a test Home Assistant configuration directory.
Restart Home Assistant and pair with
[the demo](docs/troubleshooting.md#other-pairing-options). Check **Reachable**, a temperature
and an output. Close the demo and check the [offline states](docs/monitoring.md#connection-states).
Use synthetic values in tests and screenshots. Never commit real keys,
pairing strings, account files, device identifiers or network details.

## Open a pull request

1. Branch from `main`. Keep one change and its tests and documentation
   together. Give the PR a short title naming the area and outcome, such
   as “Pairing remembers the key when the PC address changes”.
2. Preserve read-only monitoring, private IPv4 connections and diagnostics
   without identifiers. Check whether existing entity IDs, units or
   blueprint inputs change. Describe any migration and recovery steps.
3. Update the [quick start](README.md), [monitoring guide](docs/monitoring.md)
   or [troubleshooting guide](docs/troubleshooting.md) where relevant.
   Use the labels in [English translations](custom_components/coldplate/translations/en.json).
   Link to instructions that already exist.
4. Describe what users will notice and any migration steps in the PR.
   Maintainers write the [changelog](CHANGELOG.md) in the
   [release PR](docs/releasing.md#release-format) so each change can
   link to its merged pull request or commit.
5. Fill in the [PR template](.github/pull_request_template.md). Link the
   issue with `Closes #123` only if the change resolves it. Give repeatable
   checks and results, and distinguish demo coverage from hardware tests.
   Keep the description in sync with the final diff.

Reviewers should try the reported steps, check the compatibility and
privacy impact, and confirm that the notes match the change before merging.
