"""Control selection, binding expiry, and discovery identity."""

from datetime import UTC, datetime, timedelta
from ipaddress import ip_address
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import issue_registry as ir
from pytest_homeassistant.common import MockConfigEntry

from custom_components.coldplate.bindings import reading
from custom_components.coldplate.client import Client, ColdplateError, controls

ROOM = "host/remote/room"
PROFILE = "host/coldplate/global-profile"
BOOST = "host/input/boost"
FEED = {
    "id": ROOM,
    "name": "Room",
    "type": "feed",
    "unit": "celsius",
    "min": -10,
    "max": 60,
    "age": 90,
}
ITEMS = [
    FEED,
    {
        "type": "select",
        "id": PROFILE,
        "options": [{"key": 2, "name": "Quiet"}, {"key": 4, "name": "Quiet"}],
    },
    {
        "type": "number",
        "id": BOOST,
        "name": "Boost",
        "min": 0,
        "max": 100,
        "step": 0.1,
        "unit": "percent",
    },
]


@pytest.fixture
def enabled(hass, config):
    config["info"]["scopes"] += ["values", "control"]
    config["controls"] = controls({"controls": ITEMS}, config["info"])
    entry = MockConfigEntry(
        domain="coldplate",
        title="Desk",
        unique_id=config["info"]["instance"],
        data=config,
    )
    entry.add_to_hass(hass)
    return entry


def test_only_known_controls_in_scope():
    assert not controls({"controls": ITEMS}, {"scopes": ["read"]})
    assert list(controls({"controls": ITEMS}, {"scopes": ["read", "values"]})) == [ROOM]
    assert not controls(
        {
            "controls": [
                {},
                None,
                {"type": "new", "id": "host/input/boost"},
                {**FEED, "max": -20},
                {**FEED, "age": 700},
            ]
        },
        {"scopes": ["read", "values", "control"]},
    )


async def test_a_write_requires_a_verified_frame():
    client = Client(None, "http://127.0.0.1:3184", b"x" * 16)
    with patch.object(
        Client, "request", return_value={"ok": False, "code": "reaches-pump"}
    ) as request:
        with pytest.raises(ColdplateError, match="stale"):
            await client.command("load-profile", profile=2)
        request.assert_not_called()
        client.seen = 17
        with pytest.raises(ColdplateError, match="reaches_pump"):
            await client.command("load-profile", profile=2)
        request.assert_awaited_once()
        assert b'"seen": 17' in request.await_args.args[2]


async def test_controls_remember_server_state_and_never_assume_a_write(
    hass, enabled, offline
):
    assert await hass.config_entries.async_setup(enabled.entry_id)
    await hass.async_block_till_done()
    hub = enabled.runtime_data
    select = "select.desk_global_profile"
    number = "number.desk_boost"
    assert hass.states.get(number).state == "unavailable"
    hub.client = AsyncMock()
    hub.online = True
    hub.async_set_updated_data({"values": {PROFILE: 3, BOOST: 50.5}, "devices": {}})
    await hass.async_block_till_done()
    assert hass.states.get(number).state == "50.5"
    assert hass.states.get(select).state == "unknown"
    assert hass.states.get(select).attributes["options"] == ["2 · Quiet", "4 · Quiet"]
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": select, "option": "2 · Quiet"},
        blocking=True,
    )
    hub.client.command.assert_awaited_once_with("load-profile", profile=2)
    assert hass.states.get(select).state == "unknown"
    await hass.services.async_call(
        "number", "set_value", {"entity_id": number, "value": 60.5}, blocking=True
    )
    hub.client.command.assert_awaited_with("set-input", id=BOOST, value=60.5)
    hub.client.command.side_effect = ColdplateError("not_settled")
    with pytest.raises(HomeAssistantError):
        await hub.command("load-profile", profile=2)
    assert hub.refusal == "not_settled"
    hub._save(hub.info, list(hub.items.values()), hub.data, {})
    hub.async_update_listeners()
    await hass.async_block_till_done()
    assert hass.states.get(number) is None
    assert hass.states.get(select) is None
    assert await hass.config_entries.async_unload(enabled.entry_id)


def test_conversions_age_and_range():
    now = datetime.now(UTC)
    state = SimpleNamespace(
        state="68",
        attributes={"device_class": "temperature", "unit_of_measurement": "°F"},
        last_reported=now,
    )
    assert reading(state, FEED, 60) == ("sent", 20)
    state.last_reported -= timedelta(seconds=61)
    assert reading(state, FEED, 60) == ("expired", None)
    state.last_reported = now
    for bad, reason in [
        ("nan", "range"),
        ("200", "range"),
        ("unavailable", "missing"),
        ("unknown", "missing"),
    ]:
        state.state = bad
        assert reading(state, FEED, 60) == (reason, None)
    state.state = "34"
    state.attributes["unit_of_measurement"] = "V"
    assert reading(state, FEED, 60) == ("unit", None)
    assert reading(None, FEED, 60) == ("missing", None)


async def test_bind_and_remove(hass, enabled, offline):
    assert await hass.config_entries.async_setup(enabled.entry_id)
    await hass.async_block_till_done()
    hub = enabled.runtime_data
    flow = hass.config_entries.subentries
    key = (enabled.entry_id, "binding")
    result = await flow.async_init(key, context={"source": "user"})
    result = await flow.async_configure(result["flow_id"], {"target": ROOM})
    assert result["step_id"] == "sensor"
    result = await flow.async_configure(
        result["flow_id"], {"entity_id": "sensor.study", "age": 120}
    )
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()
    sub_id = next(iter(enabled.subentries))
    result = await flow.async_init(key, context={"source": "user"})
    assert result["reason"] == "no_values"
    hub.client = AsyncMock()
    hub.online = True
    bindings = hub.bindings
    await bindings.send()
    assert bindings.status[sub_id] == "missing"
    assert ir.async_get(hass).async_get_issue(
        "coldplate", f"{enabled.entry_id}_{sub_id}"
    )
    hass.states.async_set(
        "sensor.study",
        "68",
        {"device_class": "temperature", "unit_of_measurement": "°F"},
    )
    await hass.async_block_till_done()
    await bindings.send()
    hub.client.command.assert_awaited_once_with(
        "feed-value", values={ROOM: {"value": 20, "unit": "celsius"}}
    )
    assert bindings.status[sub_id] == "sent"
    assert not ir.async_get(hass).async_get_issue(
        "coldplate", f"{enabled.entry_id}_{sub_id}"
    )
    hub.client.command.side_effect = ColdplateError("wrong_unit")
    bindings.last.clear()
    await bindings.send()
    assert sub_id in bindings.rejected
    hass.config_entries.async_remove_subentry(enabled, sub_id)
    await hass.async_block_till_done()
    assert not bindings.current
    assert await hass.config_entries.async_unload(enabled.entry_id)


async def test_zeroconf_requires_the_advertised_signed_identity(hass, config, offline):
    flows = hass.config_entries.flow
    service = SimpleNamespace(
        ip_address=ip_address("192.168.1.42"),
        port=3184,
        properties={"id": config["info"]["instance"], "api": "1"},
    )

    async def start():
        return await flows.async_init(
            "coldplate", context={"source": "zeroconf"}, data=service
        )

    with patch("custom_components.coldplate.config_flow.probe") as probe:
        result = await start()
        assert result["step_id"] == "confirm"
        probe.assert_not_called()
        probe.return_value = {
            "info": {**config["info"], "instance": "111111111111"},
            "catalogue": [],
        }
        result = await flows.async_configure(
            result["flow_id"], {"api_key": config["api_key"]}
        )
        assert result["reason"] == "unique_id_mismatch"
        result = await start()
        probe.return_value = {"info": config["info"], "catalogue": []}
        result = await flows.async_configure(
            result["flow_id"], {"api_key": config["api_key"]}
        )
        assert result["type"] == "create_entry"
        entry = result["result"]
        service.ip_address = ip_address("192.168.1.55")
        assert (await start())["reason"] == "already_configured"
        assert entry.data["host"] == "192.168.1.42"
        service.ip_address = ip_address("203.0.113.1")
        assert (await start())["reason"] == "not_local"
        await hass.async_block_till_done()
        assert await hass.config_entries.async_unload(entry.entry_id)
