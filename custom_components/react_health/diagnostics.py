"""Return only structural information; never include config entry data."""


async def async_get_config_entry_diagnostics(hass, entry):
    return {"version": "0.1.0", "token_type": entry.data["token_type"],
            "latest_probe": entry.runtime_data.data,
            "last_update_success": entry.runtime_data.last_update_success}
