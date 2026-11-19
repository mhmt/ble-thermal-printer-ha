"""Base entity: one device per config entry."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import LabelPrinterCoordinator


class LabelPrinterEntity(CoordinatorEntity[LabelPrinterCoordinator]):
    """Entity of the label printer device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: LabelPrinterCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Eleph-label compatible",
            model=(coordinator.data or {}).get("name") or "BLE thermal label printer",
            configuration_url="homeassistant://hassio/ingress/460489b4_ble_thermal_printer",
        )
