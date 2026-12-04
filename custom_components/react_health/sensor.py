"""Diagnostic entities only until the vendor response contract is qualified."""
from datetime import date, datetime

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import EntityCategory
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    entities = [ReactDiagnostic(coordinator, entry, key, label) for key, label in (
        ("devices", "Devices endpoint status"), ("reports", "Reports endpoint status"),
        ("checked_at", "Last API check"),
    )]

    entities.extend(
        ReactReportSensor(
            coordinator, entry, key, label
        )
        for key, label in REPORT_SENSORS.items()
    )

    async_add_entities(entities)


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


REPORT_SENSORS = {
    "device_count": "Registered devices",
    "report_count": "Retrieved reports",
    "latest_date": "Latest retrieved report date",
    "raw_ahi": "Latest reported AHI (raw)",
    "ahi_min": "Minimum retrieved AHI (raw)",
    "ahi_max": "Maximum retrieved AHI (raw)",
    "raw_usage": "Latest therapy usage (raw)",
    "raw_leak": "Latest average leak (raw)",
    "raw_pressure": "Latest average pressure (raw)",
    "raw_ipap": "Latest average IPAP (raw)",
    "raw_epap": "Latest average EPAP (raw)",
    "raw_rera": "Latest RERA index (raw)",
}


class ReactReportSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, key, label):
        super().__init__(coordinator)

        self.key = key

        self._attr_name = label
        self._attr_unique_id = f"{entry.entry_id}_{key}"

        self._attr_device_info = DeviceInfo(
            identifiers={("react_health", entry.entry_id)},
            name="React Health Cloud",
            manufacturer="React Health",
            entry_type=DeviceEntryType.SERVICE,
        )

        if key == "latest_date":
            self._attr_device_class = SensorDeviceClass.DATE

        if key.startswith("raw_") and key != "raw_ahi":
            self._attr_entity_registry_enabled_default = False
            self._attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self):
        summary = (
            self.coordinator.data or {}
        ).get("summary", {})

        if self.key.startswith("raw_"):
            return summary.get("raw", {}).get(self.key[4:])

        value = summary.get(self.key)

        if self.key == "latest_date" and value is not None:
            return date.fromisoformat(value)

        return value

    @property
    def available(self):
        return super().available and self.native_value is not None

    @property
    def extra_state_attributes(self):
        if (
            self.key.startswith("raw_")
            or self.key in ("ahi_min", "ahi_max")
        ):
            return {
                "unit_verified": False,
                "source": "retrieved_report",
                "clinical_use": False,
            }

        return None
