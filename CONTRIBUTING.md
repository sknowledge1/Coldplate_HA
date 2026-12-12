# Contributing to Coldplate for Home Assistant

Use [issues](https://github.com/sknowledge1/Coldplate_HA/issues) for
bugs and feature ideas. Check for an existing report first. Include
[steps to reproduce](docs/troubleshooting.md#report-a-problem) for a bug.
Report [security problems privately](SECURITY.md).

## Local checks

From the repository root, use Python 3.14.2 or newer in the 3.14 series.
The test dependency pins the Home Assistant version.

```sh
python3.14 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-test.txt
ruff check .
ruff format --check .
rumdl check --no-cache . .github/pull_request_template.md
python tools/release_notes.py
python -m pytest -q
```

The tests use a reduced demo recording, simulated connections and
Coldplate's fixed signature vectors. No hardware, live Home Assistant
instance or pairing key is needed. [Validate](.github/workflows/validate.yaml)
also runs hassfest and the Marketplace checks.

| If you change | Check |
| --- | --- |
| Pairing, authentication or network handling | [Client tests](tests/test_client.py) and the [API contract](https://github.com/sknowledge1/Coldplate/blob/main/docs/home-assistant.md) |
| Configuration, devices, entities or diagnostics | [Integration tests](tests/test_integration.py), including sleep, missing samples and reconnection |
| Automations | [Blueprint tests](tests/test_blueprints.py) with required and optional inputs |
| Guides or release notes | Markdown links, current UI labels, example IDs and the [release checks](tests/test_release_notes.py) |

For a manual check, use a test Home Assistant instance and
[the demo](README.md#pair-on-your-lan). Check **Reachable**, a temperature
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
4. For a change users will notice, add a bullet under **Unreleased** in
   the [changelog](CHANGELOG.md). Start with a short bold label including
   the full stop, then describe the outcome in one sentence. For example,
   `- **Reconnection.** Your sensors reconnect when the PC wakes.`
   Explain any migration steps. Leave internal changes, credits and
   release counts for the [release PR](docs/releasing.md).
5. Fill in the [PR template](.github/pull_request_template.md). Link the
   issue with `Closes #123` only if the change resolves it. Give repeatable
   checks and results, and distinguish demo coverage from hardware tests.
   Keep the description in sync with the final diff.

Reviewers should try the reported steps, check the compatibility and
privacy impact, and confirm that the notes match the change before merging.
