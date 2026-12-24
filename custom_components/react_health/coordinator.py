"""Shared polling and authentication failure handling."""
from datetime import timedelta
import logging

from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .core import AuthError, TransportError, check_complete

_LOGGER = logging.getLogger(__name__)


class ReactCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, client):
        super().__init__(hass, _LOGGER, name="React Health", config_entry=entry,
                         update_interval=timedelta(minutes=60))
        self.client = client
        # The most recent attempt, including a failed one. `data` keeps the
        # last complete reports, so an outage never erases a reading.
        self.latest_probe = {}

    async def _async_update_data(self):
        try:
            result = await self.hass.async_add_executor_job(self.client.poll)
            self.latest_probe = {
                "checked_at": result["checked_at"],
                "routes": result["routes"],
            }
            check_complete(result)
            return result
        except AuthError as exc:
            raise ConfigEntryAuthFailed(str(exc)) from None
        except TransportError as exc:
            raise UpdateFailed(str(exc)) from None
