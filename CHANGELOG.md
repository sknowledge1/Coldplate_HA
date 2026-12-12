# Changelog

Changes to the Home Assistant integration and its automation blueprints.
See [GitHub Releases](https://github.com/sknowledge1/Coldplate_HA/releases)
for downloads and [Coldplate](https://github.com/sknowledge1/Coldplate/blob/main/CHANGELOG.md)
for changes to the Linux application.

## [Unreleased]

## [0.5.0] - 2026-12-12

This first release requires Home Assistant 2026.12.0 and Coldplate 0.6.0
or newer. Pairing starts with read access. Keep the web page off if you
only use Home Assistant.

### Added

- Pair on a trusted IPv4 LAN using a pairing string or a local address,
  port and key.
- Monitor OCTO temperatures, flow, fan and pump speeds, output power,
  active alarms and profiles through a read-only stream.
- Keep known entities when the PC sleeps and reconnect automatically.
  Reconfigure a changed address or replace a key on the existing entry.
- Import automations for alarm notifications, a disconnected controller
  or lost flow, and sustained high coolant temperature.
- Allow a selection of global profiles and numeric inputs on the PC.
  The quiet-at-night blueprint switches between two permitted profiles.
- Send readings from a bound Home Assistant sensor. Coldplate drops an
  expired reading, including a room temperature used for a difference.
- Find a PC on the LAN when discovery is enabled in Coldplate.
- Use English or German setup and entity labels.
