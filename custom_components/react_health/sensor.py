"""Native React Health report and diagnostic sensors."""

from datetime import date, datetime

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import EntityCategory
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .presentation import (
    MEDICAL_DISCLAIMER,
    SHORT_NOTICE,
    ahi_level,
    format_duration,
    format_report_date,
    therapy_summary,
)


REPORT_SENSORS = {
    "raw_ahi": "Latest AHI (reported)",
    "ahi_level": "AHI level",
    "therapy_summary": "Therapy summary",
    "duration_display": "Therapy duration",
    "report_date_display": "Last therapy report",
    "report_count": "Therapy reports available",
    "ahi_min": "Lowest recorded AHI",
    "ahi_max": "Highest recorded AHI",
    "duration_minutes": "Therapy duration (minutes)",
    "latest_date": "Last therapy report (date)",
    "device_count": "Registered devices",
    "raw_usage": "Latest therapy usage (raw)",
    "raw_leak": "Latest average leak (raw)",
    "raw_pressure": "Latest average pressure (raw)",
    "raw_ipap": "Latest average IPAP (raw)",
    "raw_epap": "Latest average EPAP (raw)",
    "raw_rera": "Latest RERA index (raw)",
}

DIAGNOSTICS = {
    "devices": "Devices endpoint status",
    "reports": "Reports endpoint status",
    "checked_at": "Last API check",
}

ICONS = {
    "raw_ahi": "mdi:lungs",
    "ahi_level": "mdi:gauge",
    "therapy_summary": "mdi:text-box-outline",
    "duration_display": "mdi:timer-outline",
    "duration_minutes": "mdi:timer-outline",
    "report_date_display": "mdi:calendar",
    "report_count": "mdi:calendar-multiple",
    "ahi_min": "mdi:arrow-down",
    "ahi_max": "mdi:arrow-up",
}


def device_info(entry):
    return DeviceInfo(
        identifiers={("react_health", entry.entry_id)},
        name="React Health Cloud",
        manufacturer="React Health",
        entry_type=DeviceEntryType.SERVICE,
    )


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data

    entities = [
        ReactDiagnostic(coordinator, entry, key, label)
        for key, label in DIAGNOSTICS.items()
    ]

    entities.extend(
        ReactReportSensor(coordinator, entry, key, label)
        for key, label in REPORT_SENSORS.items()
    )

    entities.append(ReactMedicalNotice(entry))

    async_add_entities(entities)


class ReactDiagnostic(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, entry, key, label):
        super().__init__(coordinator)

        self.key = key
        self._attr_name = label
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = device_info(entry)

        if key == "checked_at":
            self._attr_device_class = SensorDeviceClass.TIMESTAMP

    @property
    def available(self):
        """Stay available so that a failed check can be seen."""
        return bool(self.coordinator.latest_probe)

    @property
    def native_value(self):
        data = self.coordinator.latest_probe

        if self.key == "checked_at":
            value = data.get("checked_at")
            return datetime.fromisoformat(value) if value else None

        route = data.get("routes", {}).get(self.key, {})

        status = route.get("status")

        return status if status is not None else route.get("outcome")

    @property
    def extra_state_attributes(self):
        if self.key == "checked_at":
            return None

        route = self.coordinator.latest_probe.get(
            "routes", {}
        ).get(self.key, {})

        return {"outcome": route.get("outcome")}


class ReactReportSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, key, label):
        super().__init__(coordinator)

        self.key = key
        self._attr_name = label
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = device_info(entry)

        if key in ICONS:
            self._attr_icon = ICONS[key]

        if key == "latest_date":
            self._attr_device_class = SensorDeviceClass.DATE
            self._attr_entity_category = EntityCategory.DIAGNOSTIC

        if key == "duration_minutes":
            self._attr_native_unit_of_measurement = "min"
            self._attr_entity_category = EntityCategory.DIAGNOSTIC

        if key == "device_count":
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
            self._attr_entity_registry_enabled_default = False

        if key.startswith("raw_") and key != "raw_ahi":
            self._attr_entity_registry_enabled_default = False
            self._attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self):
        summary = (self.coordinator.data or {}).get("summary", {})
        raw = summary.get("raw", {})

        if self.key == "ahi_level":
            return ahi_level(raw.get("ahi"))

        if self.key == "therapy_summary":
            return therapy_summary(raw.get("ahi"))

        if self.key == "duration_display":
            return format_duration(raw.get("duration_minutes"))

        if self.key == "duration_minutes":
            return raw.get("duration_minutes")

        if self.key == "report_date_display":
            return format_report_date(summary.get("latest_date"))

        if self.key.startswith("raw_"):
            return raw.get(self.key[4:])

        value = summary.get(self.key)

        if self.key == "latest_date" and value is not None:
            return date.fromisoformat(value)

        return value

    @property
    def available(self):
        """Keep showing the last retrieved report during an outage.

        A report describes a finished night, so it does not become wrong when
        the service is unreachable. The report date and the endpoint status
        sensors show how current it is.
        """
        return self.native_value is not None

    @property
    def extra_state_attributes(self):
        if self.key in ("ahi_level", "therapy_summary"):
            return {
                "interpretation": "informational_reading_band",
                "thresholds": [5, 15, 30],
                "unit_verified": False,
                "clinical_use": False,
                "medical_disclaimer": MEDICAL_DISCLAIMER,
            }

        if self.key in ("duration_display", "duration_minutes"):
            return {
                "source_field": "treat_minutes",
                "unit_verified": False,
                "clinical_use": False,
                "medical_disclaimer": MEDICAL_DISCLAIMER,
            }

        if self.key.startswith("raw_") or self.key in (
            "ahi_min", "ahi_max"
        ):
            return {
                "source": "retrieved_report",
                "unit_verified": False,
                "clinical_use": False,
                "medical_disclaimer": MEDICAL_DISCLAIMER,
            }

        return None


class ReactMedicalNotice(SensorEntity):
    """Medical disclaimer available independently of cloud availability."""

    _attr_has_entity_name = True
    _attr_name = "Medical disclaimer"
    _attr_icon = "mdi:alert-circle-outline"
    _attr_should_poll = False

    def __init__(self, entry):
        self._attr_unique_id = f"{entry.entry_id}_medical_disclaimer"
        self._attr_device_info = device_info(entry)

    @property
    def native_value(self):
        return SHORT_NOTICE

    @property
    def extra_state_attributes(self):
        return {
            "medical_disclaimer": MEDICAL_DISCLAIMER,
            "clinical_use": False,
        }
