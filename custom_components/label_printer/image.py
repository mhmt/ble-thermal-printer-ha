"""Image entity with the last printed or previewed label."""

from __future__ import annotations

from homeassistant.components.image import ImageEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import SIGNAL_LABEL
from .coordinator import LabelPrinterConfigEntry
from .entity import LabelPrinterEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(hass: HomeAssistant, entry: LabelPrinterConfigEntry,
                            async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    async_add_entities([LastLabelImage(hass, entry)])


class LastLabelImage(LabelPrinterEntity, ImageEntity):
    """Shows the label sent by the last label_printer.print action (also with preview: true)."""

    _attr_content_type = "image/png"

    def __init__(self, hass: HomeAssistant, entry: LabelPrinterConfigEntry) -> None:
        LabelPrinterEntity.__init__(self, entry.runtime_data.coordinator, "last_label")
        ImageEntity.__init__(self, hass)
        self._entry = entry

    @property
    def available(self) -> bool:
        return True  # the last image stays viewable while the add-on is offline

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(async_dispatcher_connect(
            self.hass, SIGNAL_LABEL.format(self._entry.entry_id), self._label_changed))

    @callback
    def _label_changed(self) -> None:
        self._attr_image_last_updated = dt_util.utcnow()
        self.async_write_ha_state()

    async def async_image(self) -> bytes | None:
        return self._entry.runtime_data.last_label
