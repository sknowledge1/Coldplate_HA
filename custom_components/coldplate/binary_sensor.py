"""Health, enabled alarms and optional fan diagnostics."""

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory, Platform

from .entity import FLAGS, ColdplateEntity, watch_catalogue

PARALLEL_UPDATES = 0


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    watch_catalogue(entry, Platform.BINARY_SENSOR, async_add_entities, entities)


def entities(coordinator):
    for sub_id, sub in coordinator.entry.subentries.items():
        yield BindingStatus(
            coordinator,
            {
                "id": f"binding_{sub_id}",
                "kind": "binding",
                "subentry": sub_id,
                "shown": True,
                "title": sub.title,
            },
        )
    for kind in ("reachable", "resting", "blocked"):
        yield Flag(coordinator, {"id": kind, "kind": kind, "shown": True})
    for device in coordinator.devices:
        for kind in ("connected", "changed"):
            yield Flag(
                coordinator, {"id": kind, "kind": kind, "device": device, "shown": True}
            )
    for item in coordinator.items.values():
        if item["kind"] in FLAGS:
            yield Flag(coordinator, item)


class Flag(ColdplateEntity, BinarySensorEntity):
    def __init__(self, coordinator, item):
        super().__init__(coordinator, item)
        self._attr_translation_key = self.kind
        if self.kind != "alarm":
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        if self.kind in ("reachable", "connected"):
            self._attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
        elif self.kind != "boosting":
            self._attr_device_class = BinarySensorDeviceClass.PROBLEM
        if self.kind == "alarm" and item["id"] != "octo/alarm":
            if "fan" in item:
                self._attr_translation_key = "speed_alarm"
            elif item["id"].endswith("/flow") and not item.get("name"):
                self._attr_translation_key = "flow_alarm"
            elif item.get("name"):
                self._attr_translation_key = "named_alarm"
                self._attr_translation_placeholders = {"name": item["name"]}
            else:
                self._attr_translation_key = "temperature_alarm"
                self._attr_translation_placeholders = {
                    "number": item["id"].split("sensor")[-1]
                }

    @property
    def is_on(self) -> bool | None:
        match self.kind:
            case "reachable":
                return self.coordinator.online
            case "blocked":
                return self.coordinator.data.get("blocked")
            case "resting":
                return self.coordinator.data.get("resting")
            case "connected":
                return self.device_state.get("connected", False)
            case "changed":
                return self.device_state.get("changed")
        value = self.reading
        if value is None:
            return None
        if self.item["id"] == "octo/alarm":
            return value == 2
        return value if isinstance(value, bool) else None


class BindingStatus(ColdplateEntity, BinarySensorEntity):
    """Report a stalled or rejected sensor binding separately from the PC."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_translation_key = "binding"

    def __init__(self, coordinator, item):
        super().__init__(coordinator, item)
        self._attr_translation_placeholders = {"name": item["title"]}

    @property
    def is_on(self):
        status = self.coordinator.bindings.status.get(self.item["subentry"])
        return None if status in (None, "waiting") else status != "sent"

    @property
    def extra_state_attributes(self):
        return {
            "status": self.coordinator.bindings.status.get(
                self.item["subentry"], "waiting"
            )
        }
