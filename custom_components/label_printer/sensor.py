"""Printer status sensor."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import STATES
from .coordinator import LabelPrinterConfigEntry, printer_state
from .entity import LabelPrinterEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(hass: HomeAssistant, entry: LabelPrinterConfigEntry,
                            async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    async_add_entities([StatusSensor(entry.runtime_data.coordinator, "status")])


class StatusSensor(LabelPrinterEntity, SensorEntity):
    """ready / printing / not_ready / connecting / disconnected."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = STATES

    @property
    def native_value(self) -> str:
        return printer_state(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        size = data.get("label_size_mm") or []
        return {"errors": data.get("errors") or [], "printer": data.get("name"),
                "label_size": "x".join(f"{v:g}" for v in size) if len(size) == 2 else None}
