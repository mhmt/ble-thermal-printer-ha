"""Status polling and printing for one add-on (config entry)."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import InvalidAuth, LabelPrinterClient, LabelPrinterError
from .const import DOMAIN, SCAN_INTERVAL, SIGNAL_LABEL

_LOGGER = logging.getLogger(__name__)

type LabelPrinterConfigEntry = ConfigEntry[LabelPrinterData]


def printer_state(status: dict[str, Any]) -> str:
    """Add-on status -> one of const.STATES."""
    phase = status.get("phase")
    if phase == "printing":
        return "printing"
    if phase == "connected":
        return "ready" if status.get("ready") and not status.get("errors") else "not_ready"
    if phase == "connecting":
        return "connecting"
    return "disconnected"


class LabelPrinterCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Polls GET /api/v1/status."""

    config_entry: LabelPrinterConfigEntry

    def __init__(self, hass: HomeAssistant, entry: LabelPrinterConfigEntry, client: LabelPrinterClient) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=SCAN_INTERVAL)
        self.client = client

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            return await self.client.status()
        except InvalidAuth as err:
            raise ConfigEntryAuthFailed(err.text) from err
        except LabelPrinterError as err:
            raise UpdateFailed(err.text) from err


@dataclass
class LabelPrinterData:
    """Runtime data of a config entry."""

    client: LabelPrinterClient
    coordinator: LabelPrinterCoordinator
    last_label: bytes | None = field(default=None, repr=False)

    async def async_print(self, hass: HomeAssistant, entry_id: str, label: dict[str, Any],
                          *, preview_only: bool = False) -> dict[str, Any]:
        """Print (or only preview) a label and show it in the last-label image entity."""
        if preview_only:
            self._set_label(hass, entry_id, await self.client.preview(label))
            return {"previewed": True}
        result = await self.client.print(label)
        try:
            self._set_label(hass, entry_id, await self.client.preview(label))
        except LabelPrinterError as err:
            _LOGGER.debug("Could not fetch the preview of the printed label: %s", err)
        await self.coordinator.async_request_refresh()
        return result

    def _set_label(self, hass: HomeAssistant, entry_id: str, png: bytes) -> None:
        self.last_label = png
        async_dispatcher_send(hass, SIGNAL_LABEL.format(entry_id))
