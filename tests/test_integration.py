"""Exercise Home Assistant's config flow, device tree and push lifecycle."""

import asyncio
import json
from copy import deepcopy
from pathlib import Path
from unittest.mock import AsyncMock, patch

from homeassistant.components.sensor.const import DEVICE_CLASS_UNITS
from homeassistant.config_entries import SOURCE_USER
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.util.yaml import parse_yaml
from pytest_homeassistant.common import MockConfigEntry, start_reauth_flow

from custom_components.coldplate.client import ColdplateError
from custom_components.coldplate.diagnostics import async_get_config_entry_diagnostics
from custom_components.coldplate.sensor import UNITS


def add_entry(hass, config):
    entry = MockConfigEntry(
        domain="coldplate",
        title="Desk",
        unique_id=config["info"]["instance"],
        data=config,
    )
    entry.add_to_hass(hass)
    return entry


async def test_dashboard_example(hass, config, offline):
    """Verify the dashboard in the guide against the demo's default entities."""
    guide = await hass.async_add_executor_job(Path("docs/monitoring.md").read_text)
    example = guide.split("```yaml\n", 1)[1].split("```", 1)[0]
    dashboard = parse_yaml(example)
    entry = add_entry(hass, config)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert dashboard["cards"]
    for card in dashboard["cards"]:
        for entity_id in card["entities"]:
            assert hass.states.get(entity_id) is not None, entity_id
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_pair_and_reconfigure(hass, config, offline):
    flows = hass.config_entries.flow
    pairing = f"coldplate:1:{config['host']}:{config['port']}:{config['api_key']}"
    result = await flows.async_init("coldplate", context={"source": SOURCE_USER})
    assert result["type"] == "menu"
    flow = result["flow_id"]
    await flows.async_configure(flow, {"next_step_id": "pair"})
    result = await flows.async_configure(flow, {"pairing": "broken"})
    assert result["errors"] == {"base": "invalid_pairing"}
    with patch("custom_components.coldplate.config_flow.probe") as probe:
        probe.side_effect = ColdplateError("bad_key")
        result = await flows.async_configure(flow, {"pairing": pairing})
        assert result["errors"] == {"base": "bad_key"}
        probe.side_effect = None
        probe.return_value = {k: config[k] for k in ("info", "catalogue")}
        result = await flows.async_configure(flow, {"pairing": pairing})
        await hass.async_block_till_done()
        entry = result["result"]
        assert entry.unique_id == config["info"]["instance"]
        assert entry.data == config
        result = await flows.async_init("coldplate", context={"source": SOURCE_USER})
        flow = result["flow_id"]
        await flows.async_configure(flow, {"next_step_id": "manual"})
        result = await flows.async_configure(
            flow, {k: config[k] for k in ("host", "port", "api_key")}
        )
        assert result["reason"] == "already_configured"
        result = await flows.async_init(
            "coldplate", context={"source": "reconfigure", "entry_id": entry.entry_id}
        )
        result = await flows.async_configure(
            result["flow_id"], {"host": "pc.local", "port": 3184}
        )
        assert result["reason"] == "reconfigure_successful"
        await hass.async_block_till_done()
        assert entry.data["host"] == "pc.local"
        assert entry.data["api_key"] == config["api_key"]
        result = await start_reauth_flow(hass, entry)
        probe.return_value = {
            "info": {**config["info"], "instance": "000011112222"},
            "catalogue": [],
        }
        result = await flows.async_configure(result["flow_id"], {"pairing": pairing})
        assert result["reason"] == "unique_id_mismatch"
        assert entry.data["host"] == "pc.local"
        result = await start_reauth_flow(hass, entry)
        probe.return_value = {k: config[k] for k in ("info", "catalogue")}
        result = await flows.async_configure(
            result["flow_id"], {"pairing": pairing.replace(config["api_key"], "1" * 32)}
        )
        assert result["reason"] == "reauth_successful"
        await hass.async_block_till_done()
        assert entry.data["api_key"] == "1" * 32
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_offline_diagnostics_and_repair(hass, config, offline):
    entry = add_entry(hass, config)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.desk_reachable").state == "off"
    assert hass.states.get("sensor.octo_water_temperature").state == "unavailable"
    registry = er.async_get(hass)
    devices = dr.async_get(hass)

    def device(key):
        return devices.async_get(registry.async_get(key).device_id)

    assert (
        device("sensor.fan_1_speed").via_device_id
        == device("sensor.octo_water_temperature").id
    )
    assert (
        device("sensor.octo_water_temperature").via_device_id
        == device("binary_sensor.desk_reachable").id
    )
    assert registry.async_get("sensor.fan_1_current").disabled
    assert registry.async_get("binary_sensor.fan_1_no_speed_signal").disabled
    diagnostic = json.dumps(await async_get_config_entry_diagnostics(hass, entry))
    for text in (
        "Desk",
        "Water Temperature",
        "Fan 1",
        "d-1234abcd",
        config["host"],
        str(config["port"]),
        config["info"]["instance"],
        config["api_key"],
    ):
        assert text not in diagnostic
    coordinator = entry.runtime_data
    coordinator.failed("switched_off")
    issues = ir.async_get(hass)
    assert issues.async_get_issue("coldplate", entry.entry_id)
    coordinator.set_repair(None)
    assert not issues.async_get_issue("coldplate", entry.entry_id)
    with (
        patch.object(type(entry), "async_start_reauth") as reauth,
        patch(
            "custom_components.coldplate.coordinator.monotonic",
            side_effect=[0, 90, 200, 390],
        ),
    ):
        coordinator.failed("bad_key")
        coordinator.failed("bad_key")
        coordinator.failed("cannot_connect")
        coordinator.failed("bad_key")
        reauth.assert_not_called()
        coordinator.failed("bad_key")
        reauth.assert_called_once()
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_stream_lifecycle(hass, config, demo):
    queue = asyncio.Queue()

    async def stream():
        while frame := await queue.get():
            yield frame

    entry = add_entry(hass, config)
    client = AsyncMock()
    client.info.return_value = config["info"]
    client.events = stream

    async def emit(topic, data):
        queue.put_nowait((topic, deepcopy(data)))
        await asyncio.sleep(0)
        await hass.async_block_till_done()

    def state(entity):
        return hass.states.get(entity).state

    with patch(
        "custom_components.coldplate.coordinator.Client.connect", return_value=client
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await emit("catalogue", demo["catalogue"])
        await emit("state", demo["state"])
        assert state("binary_sensor.desk_reachable") == "on"
        assert state("binary_sensor.desk_octo_connected") == "on"
        sample = demo["state"]["devices"]["d-1234abcd"]
        assert (
            float(state("sensor.octo_water_temperature"))
            == sample["values"]["octo/sensor1"]
        )
        sample["values"]["octo/sensor1"] = None
        sample["values"]["octo/alarm"] = 1
        await emit("state", demo["state"])
        assert state("sensor.octo_water_temperature") == "unknown"
        assert state("binary_sensor.octo_alarm") == "off"
        alarm = "octo/alarms/sensor1"
        demo["catalogue"]["values"].append(
            {
                "id": alarm,
                "device": "d-1234abcd",
                "name": "Water",
                "kind": "alarm",
                "shown": True,
            }
        )
        await emit("catalogue", demo["catalogue"])
        sample["values"][alarm] = True
        sample["values"]["octo/alarm"] = 2
        await emit("state", demo["state"])
        assert state("binary_sensor.octo_water_alarm") == "on"
        assert state("binary_sensor.octo_alarm") == "on"
        sample["connected"] = False
        await emit("state", demo["state"])
        await emit("catalogue", {"values": []})
        assert state("binary_sensor.desk_octo_connected") == "off"
        assert state("binary_sensor.octo_water_alarm") == "unavailable"
        assert state("sensor.desk_global_profile") != "unavailable"
        sample["connected"] = True
        demo["catalogue"]["values"].pop()
        await emit("catalogue", demo["catalogue"])
        await emit("state", demo["state"])
        assert hass.states.get("binary_sensor.octo_water_alarm") is None
        queue.put_nowait(None)
        await asyncio.sleep(0)
        await hass.async_block_till_done()
        assert state("binary_sensor.desk_reachable") == "off"
        assert state("sensor.desk_global_profile") == "unavailable"
        assert await hass.config_entries.async_unload(entry.entry_id)


def test_all_units():
    assert len(UNITS) == 34
    for unit, device_class in UNITS.values():
        if device_class:
            assert unit in DEVICE_CLASS_UNITS[device_class]
