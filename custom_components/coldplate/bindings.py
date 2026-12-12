"""Forward only fresh, convertible readings from explicitly bound entities."""

import math
from datetime import UTC, datetime
from time import monotonic

from aiohttp import ClientError
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import async_call_later, async_track_state_change_event
from homeassistant.util import unit_conversion as convert

from .client import ColdplateError
from .const import DOMAIN
from .units import UNITS

CONVERTERS = {
    "temperature": convert.TemperatureConverter,
    "power": convert.PowerConverter,
    "voltage": convert.ElectricPotentialConverter,
    "current": convert.ElectricCurrentConverter,
    "frequency": convert.FrequencyConverter,
    "duration": convert.DurationConverter,
    "pressure": convert.PressureConverter,
    "data_size": convert.InformationConverter,
    "volume_flow_rate": convert.VolumeFlowRateConverter,
}


def reading(state, target, age):
    """Compare last_reported, including reports of unchanged readings."""
    if (
        state is None
        or state.state in ("unavailable", "unknown")
        or state.attributes.get("restored")
    ):
        return "missing", None
    delta = (datetime.now(UTC) - state.last_reported).total_seconds()
    if delta < -1 or delta >= age:
        return "expired", None
    if target["unit"] not in UNITS:
        return "unit", None
    unit, device_class = UNITS[target["unit"]]
    origin = state.attributes.get("unit_of_measurement")
    try:
        value = float(state.state)
        if device_class and state.attributes.get("device_class") != device_class:
            return "unit", None
        if origin != unit:
            if device_class not in CONVERTERS or not origin:
                return "unit", None
            value = CONVERTERS[device_class].convert(value, origin, unit)
    except TypeError, ValueError, OverflowError, HomeAssistantError:
        return "unit", None
    if not math.isfinite(value) or not target["min"] <= value <= target["max"]:
        return "range", None
    return "sent", value


class Bindings:
    """One timer for all bindings, one rate limit per destination."""

    def __init__(self, coordinator):
        self.hub = coordinator
        self.hass = coordinator.hass
        self.entry = coordinator.entry
        self.status = {}
        self.last = {}
        self.rejected = set()
        self.remove_timer = None
        self.remove_listener = None
        self.soon = False
        self.running = False
        self.closed = False
        self.current = None

    @callback
    def start(self):
        self.entry.async_on_unload(self.close)
        self.entry.async_on_unload(self.entry.add_update_listener(self.changed))
        self.refresh()

    async def changed(self, hass, entry):
        if self.current != entry.subentries:
            self.refresh()

    @callback
    def refresh(self):
        if self.closed:
            return
        if self.remove_listener:
            self.remove_listener()
            self.remove_listener = None
        if self.remove_timer:
            self.remove_timer()
            self.remove_timer = None
        for old in self.status.keys() - self.entry.subentries.keys():
            ir.async_delete_issue(self.hass, DOMAIN, f"{self.entry.entry_id}_{old}")
        self.current = dict(self.entry.subentries)
        entities = {sub.data["entity_id"] for sub in self.current.values()}
        self.status = {
            sub_id: self.status.get(sub_id, "waiting") for sub_id in self.current
        }
        self.hub.revision += 1
        self.hub.async_update_listeners()
        if entities:
            self.remove_listener = async_track_state_change_event(
                self.hass, entities, self.wake
            )
        self.reconnected()

    @callback
    def close(self):
        self.closed = True
        if self.remove_timer:
            self.remove_timer()
        if self.remove_listener:
            self.remove_listener()

    @callback
    def reconnected(self):
        self.rejected.clear()
        self.wake()

    @callback
    def wake(self, event=None):
        if self.closed or not self.current or not self.hub.online:
            return
        if self.soon and self.remove_timer:
            return
        if self.remove_timer:
            self.remove_timer()
        self.soon = True
        self.remove_timer = async_call_later(self.hass, 0.1, self.send)

    @callback
    def result(self, sub_id, status):
        if (
            sub_id not in self.entry.subentries
            or self.status.get(sub_id) == status
            or self.closed
        ):
            return
        self.status[sub_id] = status
        issue = f"{self.entry.entry_id}_{sub_id}"
        if status == "sent":
            ir.async_delete_issue(self.hass, DOMAIN, issue)
        else:
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue,
                is_fixable=False,
                config_entry_id=self.entry.entry_id,
                config_subentry_id=sub_id,
                severity=ir.IssueSeverity.WARNING,
                translation_key="binding",
                translation_placeholders={
                    "name": self.entry.subentries[sub_id].title,
                    "reason": status,
                },
            )
        self.hub.async_update_listeners()

    async def send(self, _now=None):
        if self.remove_timer and _now is None:
            self.remove_timer()
        self.remove_timer = None
        self.soon = False
        client = self.hub.client
        if self.closed or not self.hub.online or not client or self.running:
            return
        self.running = True
        delay = 30
        try:
            for sub_id, sub in list(self.entry.subentries.items()):
                if self.closed or client is not self.hub.client:
                    break
                key = sub.data["target"]
                target = self.hub.controls.get(key)
                if (
                    not target
                    or target["type"] != "feed"
                    or sub.data["unit"] != target["unit"]
                ):
                    self.result(sub_id, "withdrawn")
                    continue
                if sub_id in self.rejected or sub_id not in self.entry.subentries:
                    continue
                delay = min(
                    delay, max(1, target["age"] / 2), max(1, sub.data["age"] / 2)
                )
                status, value = reading(
                    self.hass.states.get(sub.data["entity_id"]), target, sub.data["age"]
                )
                if value is not None:
                    elapsed = monotonic() - self.last.get(key, -10)
                    if elapsed < 1:
                        delay = min(delay, 1.05 - elapsed)
                        continue
                    self.last[key] = monotonic()
                    try:
                        await client.command(
                            "feed-value",
                            values={key: {"value": value, "unit": target["unit"]}},
                        )
                    except ColdplateError as error:
                        status = "refused"
                        if error.code not in (
                            "stale",
                            "rate_limit",
                            "busy",
                            "no_session",
                        ):
                            self.rejected.add(sub_id)
                    except ClientError, OSError, TimeoutError:
                        status = "unreachable"
                self.result(sub_id, status)
        finally:
            self.running = False
            if (
                not self.closed
                and not self.remove_timer
                and self.current
                and self.hub.online
            ):
                self.remove_timer = async_call_later(self.hass, delay, self.send)
