"""Report operational counts only. Avoid exposing local identifiers or credentials."""


async def async_get_config_entry_diagnostics(hass, entry):
    coordinator = entry.runtime_data
    return {
        "api": 1,
        "reachable": coordinator.online,
        "devices": len(coordinator.devices),
        "connected": sum(
            d.get("connected") is True
            for d in coordinator.data.get("devices", {}).values()
        ),
        "values": len(coordinator.items),
        "shown": sum(i.get("shown") is True for i in coordinator.items.values()),
        "repair": coordinator.repair,
        "controls": len(coordinator.controls),
        "bindings": len(entry.subentries),
        "refusal": coordinator.refusal,
    }
