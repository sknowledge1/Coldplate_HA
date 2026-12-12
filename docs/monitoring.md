# Monitor Coldplate in Home Assistant

[Install and pair](../README.md#install) first. In **Settings → Devices &
services → Coldplate**, open the service device for your PC. Follow its
device links to the OCTO and then to individual outputs. Fan and pump
devices use the names you gave them in Coldplate.

## Devices and entities

| Device | Enabled when present |
| --- | --- |
| Coldplate service | Reachable, OCTO connected, Automation resting, Global profile |
| OCTO | Temperatures, flow, Alarm, enabled temperature and flow alarms, Settings changed, Device profile |
| Fan or pump | Speed in rpm, Output power in percent and any enabled speed alarm |

- **Alarm** is on while the OCTO alarm is active. It clears when the alarm
  stops sounding, even if Coldplate remembers it. Use the individual alarm
  entities to narrow down the cause.
- **Global profile** and **Device profile** follow automatic switches.
  A global profile of `-1` means none. **Automation resting** refers to
  Coldplate's automation, including maintenance and safe mode.
- A temperature appears after its first reading. Flow appears after a
  positive reading or when its alarm is enabled. A fan output appears
  once it reports positive speed or is marked as a pump.

### Optional readings

Enable extra entities in their entity settings. These include voltage,
current, power in watts, **Start boost** and **No speed signal**. Loss of
the speed signal alone cannot establish that a fan has stalled.

Host, virtual and Linux driver readings also start disabled. A direct
difference between two temperatures in the same unit is a temperature
delta. Ambiguous virtual temperatures keep their unit without absolute
temperature conversion. Other controllers only supply readings exposed
by Linux drivers. They have no device alarms or profiles here.

## Connection states

Coldplate pushes alarm and connection changes immediately. It sends
changed measurements at most once every ten seconds. Home Assistant can
keep long-term statistics for measurements.

| Reachable | OCTO connected | What the readings mean |
| --- | --- | --- |
| On | On | A missing sample reads **Unknown**. A numeric zero is a reading. |
| On | Off | The OCTO and its outputs are **Unavailable**. Other devices can still report. |
| Off | Unavailable | The PC may be asleep or unreachable. All other entities are **Unavailable**. |

Home Assistant keeps the last catalogue across restarts and reconnects
automatically. If the PC is awake and the connection stays down, see
[troubleshooting](troubleshooting.md).

## Example dashboard

Add a manual card to a dashboard. Replace the example IDs with the IDs
from your entities. This example uses a PC called Desk.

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
      - sensor.fan_1_speed
  - type: history-graph
    hours_to_show: 6
    entities:
      - sensor.octo_water_temperature
```

## Automations

In **Settings → Automations & scenes → Blueprints**, import one of the
following links. Create an automation from it, select your entities and
choose the actions to run. The links track the development branch.

- [Alarm notification](https://github.com/sknowledge1/Coldplate_HA/blob/main/blueprints/automation/coldplate/alarm.yaml)
  runs when the selected alarm turns on. Pick **Alarm** for any active
  OCTO alarm, or choose a specific alarm.
- [Lost controller or no flow](https://github.com/sknowledge1/Coldplate_HA/blob/main/blueprints/automation/coldplate/lost-or-no-flow.yaml)
  waits three minutes by default. Choose **OCTO connected** on the service
  device. Optionally add the flow sensor to catch zero or negative flow.
  A sleeping PC and an unknown flow reading do not trigger this alert.
- [Warm coolant](https://github.com/sknowledge1/Coldplate_HA/blob/main/blueprints/automation/coldplate/warm-coolant.yaml)
  starts room cooling when the temperature stays above your threshold
  for five minutes by default. Use the temperature unit displayed by
  Home Assistant. Include a stop action in the sequence if needed.

To use the blueprints from a specific version, copy the
[YAML files](../blueprints/automation/coldplate) from that version's
source archive into `blueprints/automation/coldplate/` under your
configuration directory and reload automations. Review and reimport or
replace them separately when updating the integration.

Try a local notification first. Phone notifications may use an external
service. Keep cooling protection independent of Home Assistant.
