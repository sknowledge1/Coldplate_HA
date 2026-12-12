"""Choose a global profile allowed by the owner."""

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory, Platform
from homeassistant.exceptions import HomeAssistantError

from .const import DOMAIN
from .entity import ColdplateEntity, watch_catalogue

PARALLEL_UPDATES = 1
PROFILE = "host/coldplate/global-profile"


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    watch_catalogue(entry, Platform.SELECT, async_add_entities, entities)


def entities(coordinator):
    if PROFILE in coordinator.controls:
        yield GlobalProfile(
            coordinator, {"kind": "select", "id": PROFILE, "shown": True}
        )


class GlobalProfile(ColdplateEntity, SelectEntity):
    """Show unknown when a locally selected profile is outside the allowlist."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_translation_key = "global_profile"

    @property
    def choices(self) -> dict[str, int]:
        options = self.coordinator.controls.get(PROFILE, {}).get("options", [])
        return {
            f"{o['key']} · {o['name']}" if o["name"] else str(o["key"]): o["key"]
            for o in options
        }

    @property
    def options(self):
        return list(self.choices)

    @property
    def current_option(self):
        return next(
            (name for name, key in self.choices.items() if key == self.reading), None
        )

    async def async_select_option(self, option):
        if option not in self.choices:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="withdrawn"
            )
        await self.coordinator.command("load-profile", profile=self.choices[option])
