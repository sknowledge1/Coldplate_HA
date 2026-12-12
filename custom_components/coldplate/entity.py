"""Stable identities for readings, even across name and address changes."""

from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import BaseCoordinatorEntity

from .client import Object
from .const import DOMAIN
from .coordinator import Coordinator, identifier

FLAGS = {"alarm", "stalled", "boosting"}


def watch_catalogue(entry, platform, async_add_entities, factory):
    """Add newly visible entities. Only prune values of a connected controller."""
    coordinator = entry.runtime_data
    known = set()
    revision = -1

    @callback
    def sync():
        nonlocal revision
        if revision == coordinator.revision:
            return
        revision = coordinator.revision
        current = {entity.unique_id: entity for entity in factory(coordinator)}
        registry = er.async_get(coordinator.hass)
        for unique_id in known - current.keys():
            if entity_id := registry.async_get_entity_id(platform, DOMAIN, unique_id):
                registry.async_remove(entity_id)
        new = [value for key, value in current.items() if key not in known]
        if new:
            normal = [item for item in new if "subentry" not in item.item]
            if normal:
                async_add_entities(normal)
            for item in new:
                if "subentry" in item.item:
                    async_add_entities([item], config_subentry_id=item.item["subentry"])
        known.clear()
        known.update(current)

    sync()
    entry.async_on_unload(coordinator.async_add_listener(sync))


class ColdplateEntity(BaseCoordinatorEntity[Coordinator]):
    """Read the latest sample, keeping null readings distinct from disconnection."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: Coordinator, item: Object) -> None:
        super().__init__(coordinator)
        self.item = item
        self.kind = item["kind"]
        self.device = item.get("device")
        self._attr_unique_id = f"{coordinator.instance}_{identifier(item)}"
        self._attr_entity_registry_enabled_default = item.get("shown", False)
        parent = coordinator.instance
        if self.device and self.kind != "connected":
            parent += "_" + self.device
            if "fan" in item:
                parent += f"_fan{item['fan']}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, parent)})

    @property
    def device_state(self) -> Object:
        return self.coordinator.data.get("devices", {}).get(self.device, {})

    @property
    def available(self) -> bool:
        if self.kind == "reachable":
            return True
        return self.coordinator.online and (
            not self.device
            or self.kind == "connected"
            or self.device_state.get("connected") is True
        )

    @property
    def reading(self):
        source = self.device_state if self.device else self.coordinator.data
        return source.get("values", {}).get(self.item["id"])

    async def async_update(self) -> None:
        """Coldplate sends full snapshots and has no polling endpoint."""
