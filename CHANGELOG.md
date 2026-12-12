# Changelog

Changes to the Home Assistant integration and its automation blueprints.
See [GitHub Releases](https://github.com/sknowledge1/Coldplate_HA/releases)
for downloads and [Coldplate](https://github.com/sknowledge1/Coldplate/blob/main/CHANGELOG.md)
for changes to the Linux application.

## [Unreleased]

### Added

- Pair on a trusted IPv4 LAN using a pairing string or a local address,
  port and key.
- Monitor OCTO temperatures, flow, fan and pump speeds, output power,
  active alarms and profiles through a read-only stream.
- Keep known entities when the PC sleeps and reconnect automatically.
  Reconfigure a changed address or replace a key on the existing entry.
- Import automations for alarm notifications, a disconnected controller
  or lost flow, and sustained high coolant temperature.
