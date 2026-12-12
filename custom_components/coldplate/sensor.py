"""Readings with long-term statistics, and read-only profile numbers."""

import math

from homeassistant.components.sensor import SensorDeviceClass as Class
from homeassistant.components.sensor import (
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, Platform, UnitOfRatio

from .entity import FLAGS, ColdplateEntity, watch_catalogue

PARALLEL_UPDATES = 0
UNITS = {
    "number": (None, None),
    "rational": (None, None),
    "celsius": ("°C", Class.TEMPERATURE),
    "fahrenheit": ("°F", Class.TEMPERATURE),
    "kelvin": ("K", Class.TEMPERATURE),
    "litre-per-hour": ("L/h", Class.VOLUME_FLOW_RATE),
    "litre-per-minute": ("L/min", Class.VOLUME_FLOW_RATE),
    "gallon-per-hour": ("gal/h", Class.VOLUME_FLOW_RATE),
    "gallon-per-minute": ("gal/min", Class.VOLUME_FLOW_RATE),
    "rpm": ("rpm", None),
    "percent": (UnitOfRatio.PERCENTAGE, None),
    "frames-per-second": ("fps", None),
    "times": ("×", None),
    "milliampere": ("mA", Class.CURRENT),
    "ampere": ("A", Class.CURRENT),
    "millivolt": ("mV", Class.VOLTAGE),
    "volt": ("V", Class.VOLTAGE),
    "milliwatt": ("mW", Class.POWER),
    "watt": ("W", Class.POWER),
    "kilowatt": ("kW", Class.POWER),
    "hertz": ("Hz", Class.FREQUENCY),
    "kilohertz": ("kHz", Class.FREQUENCY),
    "megahertz": ("MHz", Class.FREQUENCY),
    "gigahertz": ("GHz", Class.FREQUENCY),
    "megabyte": ("MiB", Class.DATA_SIZE),
    "gigabyte": ("GiB", Class.DATA_SIZE),
    "megabyte-per-second": ("MB/s", Class.DATA_RATE),
    "millisecond": ("ms", Class.DURATION),
    "second": ("s", Class.DURATION),
    "minute": ("min", Class.DURATION),
    "hour": ("h", Class.DURATION),
    "day": ("d", Class.DURATION),
    "millibar": ("mbar", Class.PRESSURE),
    "bar": ("bar", Class.PRESSURE),
}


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
