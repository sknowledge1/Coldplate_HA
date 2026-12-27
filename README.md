# ![Coldplate for Home Assistant](docs/banner.png)

[![Validate](https://github.com/sknowledge1/Coldplate_HA/actions/workflows/validate.yaml/badge.svg?branch=main)](https://github.com/sknowledge1/Coldplate_HA/actions/workflows/validate.yaml)
[Changelog](CHANGELOG.md) · [Releases](https://github.com/sknowledge1/Coldplate_HA/releases) · [Troubleshooting](docs/troubleshooting.md)

Monitor coolant temperature, flow, fan and pump speeds, alarms and active
profiles in Home Assistant. [Coldplate](https://github.com/sknowledge1/Coldplate)
runs on your Linux PC and controls compatible Aqua Computer hardware.
Pairing gives read access. You can also allow selected profile changes,
numeric inputs and sensor readings from Home Assistant. The PC keeps
cooling when Home Assistant is offline.

| What you want to do | Where to start |
| --- | --- |
| Check the PC and its OCTO | [Devices, entities and connection states](docs/monitoring.md) |
| Choose profiles or send room temperature | [Optional controls and sensor bindings](docs/monitoring.md#choose-what-home-assistant-can-change) |
| Graph coolant temperature | [Example dashboard](docs/monitoring.md#example-dashboard) |
| Get an alarm notification or start room cooling | [Automation blueprints](docs/monitoring.md#automations) |
| Move the PC, change a key or fix pairing | [Connection guide](docs/troubleshooting.md) |

## Before you start

- Use Home Assistant **2026.12.0 or newer** and Coldplate **0.6.0 or
  newer** with API v1. You can leave the Coldplate
  web page off. Monitoring needs no cloud account or MQTT broker.
- Use a trusted IPv4 LAN. The stream is signed, but anyone who can see
  the HTTP traffic can read the names, measurements and commands. Keep the
  pairing string private. [Check network access](docs/troubleshooting.md#network-and-privacy)
  before enabling the service.

[Validate](https://github.com/sknowledge1/Coldplate_HA/actions/workflows/validate.yaml)
runs daily against the minimum and latest stable Home Assistant Core
releases using Coldplate demo data.
Real hardware, flow readings, the flow alarm and Linux driver readings
remain untested with this integration. Keep cooling protection on the
PC and controller. Network alerts can be delayed or lost.

## Install

Choose one method.

### Manual installation

- **From source** — Copy the entire [coldplate folder](custom_components/coldplate)
  into `custom_components/` in your Home Assistant configuration directory.
  Create `custom_components/` if needed.
- **From a [release](https://github.com/sknowledge1/Coldplate_HA/releases)** —
  Download `coldplate.zip` and `SHA256SUMS` together. Check the download
  with `sha256sum -c SHA256SUMS`, then extract the ZIP directly into
  the Home Assistant configuration directory.

Check that `custom_components/coldplate/manifest.json` exists in the
configuration directory, then restart Home Assistant.

### Marketplace

Open **Settings → Marketplace → Add from link**
as an administrator. Connect GitHub when prompted and enter
`https://github.com/sknowledge1/Coldplate_HA`. Select **Add**, choose
**Integration** if asked, install Coldplate and restart Home Assistant.
See [custom repositories](https://www.home-assistant.io/integrations/marketplace/#custom-repositories)
for details.

## Pair on your LAN

1. On the PC, open **Remote → Home Assistant** in Coldplate. Turn on
   **Answer Home Assistant in this network**. Optionally name the PC,
   then choose **Copy the Pairing String**.
2. In Home Assistant, open **Settings → Devices & services → Add integration**.
   Select **Coldplate → Paste the pairing string**. You can also choose
   **Enter the address and key** and supply the local IPv4 address or
   host name, port (default `3184`) and key separately.
3. Check **Reachable** on the Coldplate service device. **OCTO connected**
   tells you whether the controller is available. Open the OCTO and its
   fan or pump devices to see their readings.

For discovery, enable **Announce Coldplate on this network** on the PC.
Allow mDNS on UDP port 5353 on your LAN. Confirm the discovered address
and enter the key in Home Assistant. The signed instance must match.
Discovery stays off by default and works only on the PC's local network.
A change of address still needs **Reconfigure**.

To try a simulated OCTO, run `coldplate --demo` and pair with its separate
key on port `3194`. Close the demo and remove its entry when finished.

## Update or remove

Read the [changelog](CHANGELOG.md) and make a private Home Assistant
backup before updating. For Marketplace installs, use **Settings → Updates**.
For manual installs, replace the entire `custom_components/coldplate/`
folder with the new copy. Restart Home Assistant and check **Reachable**
and your automations. Restore the backup if you need to roll back.
[Imported blueprints](docs/monitoring.md#automations) are separate files.

To stop monitoring, turn off **Answer Home Assistant in this network**.
Remove the Coldplate entry under **Settings → Devices & services**. This
removes its devices and entities. Uninstall via Marketplace or delete
the manually installed `custom_components/coldplate/` folder, then restart.
Close any firewall exception you no longer need.

## Support and contributing

Read the [troubleshooting guide](docs/troubleshooting.md) before
[reporting a bug](https://github.com/sknowledge1/Coldplate_HA/issues).
Report [security problems privately](SECURITY.md).
[Contributing](CONTRIBUTING.md) covers local checks and pull requests.
Maintainers can follow the [release guide](docs/releasing.md).

Licensed under [GNU GPL version 3](LICENSE) or, at your option, any later
version (SPDX `GPL-3.0-or-later`). The [Flow Window icon](https://github.com/sknowledge1/Coldplate/tree/main/assets/icons/flow-window)
comes from Coldplate under the same licence.
