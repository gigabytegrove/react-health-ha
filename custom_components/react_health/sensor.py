"""Diagnostic entities only until the vendor response contract is qualified."""
from datetime import datetime

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import EntityCategory
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    async_add_entities([ReactDiagnostic(coordinator, entry, key, label) for key, label in (
        ("devices", "Devices endpoint status"), ("reports", "Reports endpoint status"),
        ("checked_at", "Last API check"),
    )])


class ReactDiagnostic(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, entry, key, label):
        super().__init__(coordinator)
        self.key = key
        self._attr_name = label
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(identifiers={("react_health", entry.entry_id)},
            name="React Health Cloud", manufacturer="React Health", entry_type=DeviceEntryType.SERVICE)
        if key == "checked_at":
            self._attr_device_class = SensorDeviceClass.TIMESTAMP

    @property
    def native_value(self):
        if self.key == "checked_at":
            return datetime.fromisoformat(self.coordinator.data["checked_at"])
        route = self.coordinator.data["routes"][self.key]
        return route["status"] if route["status"] is not None else route["outcome"]

    @property
    def extra_state_attributes(self):
        if self.key == "checked_at":
            return None
        route = self.coordinator.data["routes"][self.key]
        return {"outcome": route["outcome"]}
