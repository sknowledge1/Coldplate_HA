# ![Coldplate for Home Assistant](docs/banner.png)

[![Validate](https://github.com/sknowledge1/Coldplate_HA/actions/workflows/validate.yaml/badge.svg?branch=main)](https://github.com/sknowledge1/Coldplate_HA/actions/workflows/validate.yaml)
[Releases](https://github.com/sknowledge1/Coldplate_HA/releases) · [Changelog](CHANGELOG.md) · [Troubleshooting](docs/troubleshooting.md)

Monitor your Linux PC’s coolant temperature, flow, fan and pump speeds,
alarms and active profiles in Home Assistant. [Coldplate](https://github.com/sknowledge1/Coldplate)
keeps cooling the PC even when Home Assistant is offline.

Pairing gives read access. You can also [allow profile changes, numeric
inputs and sensor sharing](docs/monitoring.md#choose-what-home-assistant-can-change).

## Before you start

- Use **Home Assistant 2026.12.0+** and **Coldplate 0.6.0+** (API v1).
- Keep both on a [trusted IPv4 network](docs/troubleshooting.md#network-and-privacy).
  Traffic is signed but unencrypted. Keep the pairing string private.
- Keep cooling protection on the PC and controller. Alerts can be delayed
  or lost. Automated tests use demo data. Real hardware remains untested.

## Install

### Marketplace

As an administrator, open **Settings → Marketplace → Add from link**.
Connect GitHub if prompted, then paste `https://github.com/sknowledge1/Coldplate_HA`.
Select **Add**, choose **Integration** if asked, install Coldplate and
restart Home Assistant.

### Manual installation

Download `coldplate.zip` and `SHA256SUMS` from the [latest release](https://github.com/sknowledge1/Coldplate_HA/releases/latest).
Run `sha256sum -c SHA256SUMS`, then extract the ZIP into your Home Assistant
configuration directory. Check that `custom_components/coldplate/manifest.json`
exists and restart Home Assistant.

## Pair on your LAN

1. On the PC, open **Coldplate → Remote → Home Assistant**. Enable
   **Answer Home Assistant in this network**, then **Copy the Pairing String**.
2. In Home Assistant, open **Settings → Devices & services → Add integration**.
   Choose **Coldplate → Paste the pairing string** and paste it.
3. Check **Reachable** for the PC connection and **OCTO connected** for
   the controller.

[Other pairing options and demo](docs/troubleshooting.md#other-pairing-options) ·
[Devices and readings](docs/monitoring.md) · [Dashboard](docs/monitoring.md#example-dashboard) ·
[Automations](docs/monitoring.md#automations)

## Update or remove

Back up Home Assistant before updating. Use **Settings → Updates** or
replace the entire `custom_components/coldplate/` folder for manual installs.
Restart, then check **Reachable** and your automations. Restore the backup
to roll back. Imported blueprints update separately.

See [removal instructions](docs/troubleshooting.md#remove-coldplate) or
[report a problem](docs/troubleshooting.md#report-a-problem).

[Contributing](CONTRIBUTING.md) · [Report a security issue privately](SECURITY.md) ·
[GPL-3.0-or-later](LICENSE), including Coldplate’s [Flow Window icon](https://github.com/sknowledge1/Coldplate/tree/main/assets/icons/flow-window)
