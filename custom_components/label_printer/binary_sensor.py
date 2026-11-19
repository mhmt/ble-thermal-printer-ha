"""Connected and problem binary sensors."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import LabelPrinterConfigEntry
from .entity import LabelPrinterEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(hass: HomeAssistant, entry: LabelPrinterConfigEntry,
                            async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    coordinator = entry.runtime_data.coordinator
    async_add_entities([ConnectedSensor(coordinator, "connected"), ProblemSensor(coordinator, "problem")])


class ConnectedSensor(LabelPrinterEntity, BinarySensorEntity):
    """The add-on is connected to the printer over Bluetooth."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.data.get("connected"))


class ProblemSensor(LabelPrinterEntity, BinarySensorEntity):
    """The printer reports a problem (cover open, out of paper, overheated, cutter error)."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.data.get("errors"))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"errors": self.coordinator.data.get("errors") or []}
