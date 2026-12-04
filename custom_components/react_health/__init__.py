"""React Health read-only Home Assistant integration."""

from homeassistant.const import Platform
from homeassistant.components import persistent_notification

from .core import Client
from .coordinator import ReactCoordinator
from .presentation import (
    MEDICAL_DISCLAIMER,
    notice_accepted,
)
from .resources import async_setup_resources

PLATFORMS = [Platform.SENSOR]


async def async_setup(hass, config):
    await async_setup_resources(hass)
    return True


async def async_setup_entry(hass, entry):
    notification_id = f"react_health_medical_notice_{entry.entry_id}"

    if notice_accepted(entry):
        persistent_notification.async_dismiss(
            hass,
            notification_id,
        )

    else:
        persistent_notification.async_create(
            hass,
            MEDICAL_DISCLAIMER
            + "\n\nOpen the React Health integration settings and "
              "select Configure to acknowledge this notice.",
            title="React Health: Important medical disclaimer",
            notification_id=notification_id,
        )

    client = Client(
        entry.data["username"],
        entry.data["password"],
        "id",
    )

    coordinator = ReactCoordinator(hass, entry, client)

    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(
        entry,
        PLATFORMS,
    )

    return True


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(
        entry,
        PLATFORMS,
    )
