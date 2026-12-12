"""Only inputs explicitly marked by the owner are adjustable."""

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import EntityCategory, Platform
from homeassistant.exceptions import HomeAssistantError

from .const import DOMAIN
from .entity import ColdplateEntity, watch_catalogue
from .units import UNITS

PARALLEL_UPDATES = 1


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    watch_catalogue(entry, Platform.NUMBER, async_add_entities, entities)


def entities(coordinator):
    for item in coordinator.controls.values():
        if item["type"] == "number":
            yield ColdplateNumber(
                coordinator, {**item, "kind": "number", "shown": True}
            )


class ColdplateNumber(ColdplateEntity, NumberEntity):
    """Wait for the server's fitted value instead of assuming the write succeeded."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_mode = NumberMode.BOX

    @property
    def limits(self):
        return self.coordinator.controls.get(self.item["id"], self.item)

    @property
    def name(self):
        return self.limits.get("name") or self.item["id"].split("/")[-1]

    @property
    def native_min_value(self):
        return self.limits["min"]

    @property
    def native_max_value(self):
        return self.limits["max"]

    @property
    def native_step(self):
        return self.limits["step"]

    @property
    def native_unit_of_measurement(self):
        return UNITS.get(self.limits["unit"], (None, None))[0]

    @property
    def native_value(self):
        return self.reading

    async def async_set_native_value(self, value: float) -> None:
        if (
            self.item["id"] not in self.coordinator.controls
            or not self.native_min_value <= value <= self.native_max_value
        ):
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="withdrawn"
            )
        await self.coordinator.command("set-input", id=self.item["id"], value=value)
