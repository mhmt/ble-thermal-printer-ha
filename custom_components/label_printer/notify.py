"""Notify entity: notify.send_message prints the message as a text label."""

from __future__ import annotations

from homeassistant.components.notify import NotifyEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import label_from_text
from .api import LabelPrinterError
from .coordinator import LabelPrinterConfigEntry
from .entity import LabelPrinterEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(hass: HomeAssistant, entry: LabelPrinterConfigEntry,
                            async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    async_add_entities([LabelNotify(entry)])


class LabelNotify(LabelPrinterEntity, NotifyEntity):
    """Prints notifications; the title (if any) becomes the first line."""

    def __init__(self, entry: LabelPrinterConfigEntry) -> None:
        super().__init__(entry.runtime_data.coordinator, "label")
        self._entry = entry

    async def async_send_message(self, message: str, title: str | None = None) -> None:
        try:
            await self._entry.runtime_data.async_print(self.hass, self._entry.entry_id,
                                                       label_from_text(message, title))
        except LabelPrinterError as err:
            raise HomeAssistantError(f"Label printer: {err.text}") from err
