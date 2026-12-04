"""React Health experimental integration."""
from homeassistant.const import Platform

from .core import Client
from .coordinator import ReactCoordinator

PLATFORMS = [Platform.SENSOR]


async def async_setup_entry(hass, entry):
    client = Client(entry.data["username"], entry.data["password"], entry.data["token_type"])
    coordinator = ReactCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
