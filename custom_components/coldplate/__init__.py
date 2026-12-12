"""Local monitoring and optional controls for Coldplate."""

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .coordinator import ColdplateEntry, Coordinator

PLATFORMS = (Platform.BINARY_SENSOR, Platform.SENSOR, Platform.SELECT, Platform.NUMBER)


async def async_setup_entry(hass: HomeAssistant, entry: ColdplateEntry) -> None:
    """Restore known entities before trying the PC, which may be asleep."""
    coordinator = entry.runtime_data = Coordinator(hass, entry)
    coordinator.register_devices()
    coordinator.bindings.start()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_create_background_task(hass, coordinator.listen(), "Coldplate events")


async def async_unload_entry(hass: HomeAssistant, entry: ColdplateEntry) -> None:
    """Home Assistant cancels the entry task and its connection on unload."""
    await hass.config_entries.async_unload_platforms_or_raise(entry, PLATFORMS)
