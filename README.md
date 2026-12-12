# Coldplate for Home Assistant

See coolant temperature, flow, fan and pump speeds, alarms and active
profiles in Home Assistant. [Coldplate](https://github.com/sknowledge1/Coldplate)
is independent Linux fan and pump control for compatible Aqua Computer
hardware. This integration is read-only. The PC runs the cooling system
even when Home Assistant is offline.

## Install

Use Home Assistant 2026.12 or newer and a Coldplate build with **Remote →
Home Assistant** and API v1. The integration works without an MQTT broker,
the Coldplate web page or a cloud account.

- **From source** — Copy the entire [coldplate](custom_components/coldplate)
  folder into your Home Assistant configuration directory under
  `custom_components/`. Check that `custom_components/coldplate/manifest.json`
  exists. Restart Home Assistant. To update, replace the folder and restart.
- **After a GitHub release** — In [Settings → Marketplace](https://www.home-assistant.io/integrations/marketplace/#custom-repositories),
  choose **Add from link**. Enter `https://github.com/sknowledge1/Coldplate_HA`,
  choose **Integration** if asked, then install Coldplate and restart.
  This needs GitHub access. A catalog listing is optional.

## Pair on your LAN

1. On the PC, open **Remote → Home Assistant** in Coldplate. Turn on
   **Answer Home Assistant in this network**. Optionally give the PC a
   name. Choose **Copy the Pairing String**. Keep the string private.
2. In Home Assistant, open **Settings → Devices & services → Add integration**.
   Choose **Coldplate** and paste the string, or enter the PC's local
   IPv4 address or host name, port and key separately.
3. Check **Reachable** on the service device. Open its **OCTO** device
   for temperatures and alarms. Each output has a device with the name
   you gave it in Coldplate. Enable optional entities in their settings.

The default port is 3184. To try a made-up OCTO, run `coldplate --demo`
and pair with the demo on port 3194. The demo has a separate key. Close
it and remove the demo entry when done.

## What you can monitor

| Where | Enabled when present |
| --- | --- |
| Service | Reachable, OCTO connected, automation resting and global profile |
| OCTO | Temperatures, flow, active alarm, each enabled alarm, changed settings and device profile |
| Each fan or pump | Speed in rpm and output power in percent |

A temperature appears once it has read. Flow appears after a positive
reading or when its alarm is enabled. An output appears once it reports
speed or is marked as a pump. Profile numbers follow automatic switches
too. Global profile −1 means none. An alarm clears when it stops sounding,
even if Coldplate remembers it.

Optional entities start disabled. They include voltage, current, watts,
start boost and loss of the speed signal. A missing signal alone cannot
tell you a fan has stalled. Host, virtual and Linux driver readings are
also optional. A direct difference between two temperatures in the same
unit is a temperature delta. Ambiguous virtual temperatures keep their
unit without absolute temperature conversion.

Coldplate pushes alarm and connection changes at once. It sends changed
measurements at most every ten seconds. Home Assistant can keep long-term
statistics for measurements. A missing sample reads **Unknown**. A
disconnected OCTO makes only its own readings unavailable. If the PC
sleeps, **Reachable** turns off and all other entities are unavailable.
Home Assistant keeps the last catalogue across restarts and reconnects
automatically. Do not rely on network alerts for cooling protection.

Tested with Home Assistant 2026.12.2 and Coldplate's demo. Real hardware,
flow and the flow alarm have not been tested with this integration.
Other devices only supply readings exposed through Linux drivers. Those
readings are untested and have no device alarms or profiles here.

## Example dashboard

Add a manual card and replace these example entity IDs with yours.

```yaml
type: vertical-stack
cards:
  - type: entities
    title: Cooling
    entities:
      - binary_sensor.desk_reachable
      - binary_sensor.desk_octo_connected
      - binary_sensor.octo_alarm
      - sensor.desk_global_profile
      - sensor.pump_speed
  - type: history-graph
    hours_to_show: 6
    entities:
      - sensor.octo_water_temperature
```

## Automations

In **Settings → Automations & scenes → Blueprints**, import a link
below and create an automation. Choose the entities and actions.
You can also copy the YAML files into `blueprints/automation/coldplate/`
under your configuration directory and reload automations.

- [Send an alarm to a phone or local display](https://github.com/sknowledge1/Coldplate_HA/blob/main/blueprints/automation/coldplate/alarm.yaml)
- [Alert if the OCTO stays disconnected or flow stays at zero](https://github.com/sknowledge1/Coldplate_HA/blob/main/blueprints/automation/coldplate/lost-or-no-flow.yaml)
- [Start room cooling when the coolant stays warm](https://github.com/sknowledge1/Coldplate_HA/blob/main/blueprints/automation/coldplate/warm-coolant.yaml)

Choose local actions to keep notifications and climate control on your
LAN. Phone notifications may travel through an external service.

## Network and privacy

Home Assistant opens an outbound IPv4 connection to the PC. It never
listens for Coldplate. Every IPv4 answer for the host must be loopback,
private or link-local. Each session uses a checked numeric address and
refuses redirects and proxies. Use an IP address to avoid DNS queries.
Coldplate's [API](https://github.com/sknowledge1/Coldplate/blob/main/docs/home-assistant.md)
uses signed requests, responses and events over plain HTTP. Someone on
the network can read names and measurements and delay or block updates.

- Keep both systems on a trusted LAN. Do not forward ports on your router
  or publish either service through a proxy. Restrict access in the PC's
  firewall to Home Assistant. Check remote access and exports in Home
  Assistant separately.
- Use a trusted connection to Home Assistant when pairing. The key is
  stored in its configuration and backups and in Coldplate's
  `accounts.json`. Keep copies private. Diagnostics here contain only
  counts and status. See [Security](SECURITY.md) for private reports.
- Reserve the PC's address or use a local name. Use **Reconfigure** if
  the address or port changes. After **New Key**, enter the new key
  there or wait for a reauthentication prompt and paste a fresh string.
- For a container on a bridge, use the PC's LAN address. Loopback reaches
  the container itself. A VM behind NAT may have a separate firewall
  zone. Check the zone or use a bridged adapter. On a routed, trusted
  VLAN, you may need **Answer Home Assistant in other private networks too**.
  This widens access to all private networks, including some VPNs.
  Shared address space (100.64.0.0/10) and IPv6 are unsupported.
- To stop monitoring, switch off **Answer Home Assistant in this network**
  and remove the entry in Home Assistant. The web page has a separate
  switch. Close any firewall exception you no longer need.

## Development and licence

Use Python 3.14 in a virtual environment. Install
`python -m pip install -r requirements-test.txt` and run `python -m pytest`.
The suite uses a reduced recording from the demo and Coldplate's fixed
signature vectors. CI also runs hassfest and the Marketplace checks.

Licensed under [GNU GPL version 3](LICENSE) or, at your option, any later
version (SPDX `GPL-3.0-or-later`). The [Flow Window icon](https://github.com/sknowledge1/Coldplate/tree/main/assets/icons/flow-window)
comes from Coldplate under the same licence.
