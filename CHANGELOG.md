# Changelog

## [0.5.0] - 2026-12-12

_First release for Home Assistant 2026.12.0 or newer and Coldplate 0.6.0 or newer (API v1)._

### Added

- Monitor OCTO temperatures, flow, fan and pump speeds, output power, alarms and profiles ([`4313c0e`](https://github.com/sknowledge1/Coldplate_HA/commit/4313c0e))
- Pair with read access using a pairing string or an address, port and key ([`4313c0e`](https://github.com/sknowledge1/Coldplate_HA/commit/4313c0e))
- Discover the PC when Coldplate announces it on the local network ([#2](https://github.com/sknowledge1/Coldplate_HA/pull/2))
- Keep the same entities when the PC sleeps and reconnect when it wakes ([`4313c0e`](https://github.com/sknowledge1/Coldplate_HA/commit/4313c0e))
- Change the PC address or replace the key on an existing entry ([`4313c0e`](https://github.com/sknowledge1/Coldplate_HA/commit/4313c0e))
- Switch global profiles and set numeric inputs only when allowed in Coldplate ([#2](https://github.com/sknowledge1/Coldplate_HA/pull/2))
- Send room temperature and other sensor readings to Coldplate while they are fresh ([#2](https://github.com/sknowledge1/Coldplate_HA/pull/2))
- Add blueprints for alarms, a disconnected OCTO, lost flow and warm coolant ([`4313c0e`](https://github.com/sknowledge1/Coldplate_HA/commit/4313c0e))
- Switch between two permitted profiles with the Quiet at night blueprint ([#2](https://github.com/sknowledge1/Coldplate_HA/pull/2))
- Offer setup and entity names in English and German ([#2](https://github.com/sknowledge1/Coldplate_HA/pull/2))
- Provide a ZIP and checksum for manual installation ([#1](https://github.com/sknowledge1/Coldplate_HA/pull/1))

[0.5.0]: https://github.com/sknowledge1/Coldplate_HA/releases/tag/v0.5.0
