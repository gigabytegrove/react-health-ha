"""Return only structural information; never include config entry data."""

from .core import VERSION


async def async_get_config_entry_diagnostics(hass, entry):
    data = entry.runtime_data.latest_probe

    return {
            "version": VERSION,
            "token_type": "id",
            "latest_probe": {
                "checked_at": data.get("checked_at"),
                "routes": data.get("routes", {}),
            },
            "last_update_success": entry.runtime_data.last_update_success}
