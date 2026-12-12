# Changelog

[Download releases](https://github.com/sknowledge1/Coldplate_HA/releases) ·
[Coldplate for Linux changelog](https://github.com/sknowledge1/Coldplate/blob/main/CHANGELOG.md)

## [Unreleased]

## **v0.5.0** · 7 changes from 1 contributor · 2026-12-12

- **Live OCTO readings.** Track coolant temperature, flow, fan and pump
  speeds, output power, alarms and active profiles in Home Assistant.
- **Optional controls.** Choose which global profiles Home Assistant can
  switch between and which numeric inputs it can adjust.
- **Room temperature.** Send readings from a Home Assistant sensor to
  Coldplate to compare room and coolant temperatures.
- **Four automation blueprints.** Get alerts for alarms, disconnection or
  lost flow, start room cooling or switch to a quiet profile overnight.
- **Local pairing.** Find a PC with discovery enabled, paste a pairing
  string or enter the address, port and key manually.
- **Automatic reconnection.** Home Assistant remembers your devices while
  the PC sleeps and reconnects when it wakes.
- **English and German.** Set up Coldplate and read entity names in
  either language.

This first release requires Home Assistant 2026.12.0 or newer and
Coldplate 0.6.0 or newer with API v1. Pairing starts with read access.
The Coldplate web page can stay off.

<details>
<summary>Full changelog</summary>

### What's Changed

- Stream signed readings and alarms over the LAN, reconnect after sleep
  and change the address or key on an existing entry by
  [@sknowledge1](https://github.com/sknowledge1) in
  [`4313c0e`](https://github.com/sknowledge1/Coldplate_HA/commit/4313c0eb6a0d1cf75f084ce275f5ac33ee7319c7).
- Add contributor guides, documentation checks and release drafts by
  [@sknowledge1](https://github.com/sknowledge1) in
  [#1](https://github.com/sknowledge1/Coldplate_HA/pull/1).
- Add opt-in profile and input controls, sensor bindings with expiry,
  local discovery, German translations and the Quiet at night blueprint by
  [@sknowledge1](https://github.com/sknowledge1) in
  [#2](https://github.com/sknowledge1/Coldplate_HA/pull/2).

[All 7 commits](https://github.com/sknowledge1/Coldplate_HA/commits/v0.5.0/) ·
[Download v0.5.0](https://github.com/sknowledge1/Coldplate_HA/releases/tag/v0.5.0)

</details>
