"""Readings with long-term statistics, and read-only profile numbers."""

import math

from homeassistant.components.sensor import SensorDeviceClass as Class
from homeassistant.components.sensor import (
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, Platform

from .entity import FLAGS, ColdplateEntity, watch_catalogue
from .units import UNITS

PARALLEL_UPDATES = 0


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    watch_catalogue(entry, Platform.SENSOR, async_add_entities, entities)


def entities(coordinator):
    for item in coordinator.items.values():
        if item["kind"] not in FLAGS:
            yield Reading(coordinator, item)


class Reading(ColdplateEntity, SensorEntity):
    def __init__(self, coordinator, item):
        super().__init__(coordinator, item)
        if self.kind in ("profile", "global-profile"):
            self._attr_translation_key = self.kind.replace("-", "_")
            return
        if self.kind in ("voltage", "current", "power"):
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        if self.kind in ("speed", "output", "voltage", "current", "power"):
            self._attr_translation_key = self.kind
        elif item.get("name"):
            self._attr_name = item["name"]
        elif self.kind == "temperature":
            self._attr_translation_key = "temperature"
            self._attr_translation_placeholders = {
                "number": item["id"].split("sensor")[-1]
            }
        elif self.kind == "flow":
            self._attr_translation_key = "flow"
        else:
            self._attr_name = (
                item["id"]
                .removeprefix("host/")
                .replace("/", " ")
                .replace("-", " ")
                .capitalize()
            )
        unit, device_class = UNITS.get(item.get("unit"), (None, None))
        if device_class == Class.TEMPERATURE:
            if self.kind == "temperature-difference":
                device_class = Class.TEMPERATURE_DELTA
            elif item["id"].startswith(("host/input/", "host/virtual/")):
                device_class = None
        self._attr_native_unit_of_measurement = unit
        self._attr_device_class = device_class
        self._attr_state_class = SensorStateClass.MEASUREMENT
        if isinstance(item.get("decimals"), int):
            self._attr_suggested_display_precision = item["decimals"]

    @property
    def native_value(self) -> int | float | None:
        value = self.reading
        if (
            type(value) in (float, int)
            and -1e308 < value < 1e308
            and math.isfinite(value)
        ):
            return value
        return None
