"""BLE Thermal Label Printer: prints through the ble-thermal-printer add-on's HTTP API."""

from __future__ import annotations

import base64
import mimetypes
from pathlib import Path
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from .api import LabelPrinterClient, LabelPrinterError
from .const import (
    ATTR_CONFIG_ENTRY_ID, ATTR_IMAGE_PATH, ATTR_PREVIEW, CONF_TOKEN, CONF_URL, DOMAIN, KINDS, MAX_COPIES,
    SERVICE_PRINT,
)
from .coordinator import LabelPrinterConfigEntry, LabelPrinterCoordinator, LabelPrinterData

PLATFORMS = [Platform.BINARY_SENSOR, Platform.IMAGE, Platform.NOTIFY, Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
MAX_IMAGE_BYTES = 5 * 1024 * 1024

PRINT_SCHEMA = vol.Schema({
    vol.Optional(ATTR_CONFIG_ENTRY_ID): cv.string,
    vol.Required("kind"): vol.In(KINDS),
    vol.Optional("text"): cv.string,
    vol.Optional("font_style"): vol.In(["bold", "regular", "mono"]),
    vol.Optional("font_size"): vol.All(vol.Coerce(int), vol.Range(min=6, max=300)),
    vol.Optional("align"): vol.In(["center", "left", "right"]),
    vol.Optional("data"): cv.string,
    vol.Optional("caption"): cv.string,
    vol.Optional("caption_side"): vol.In(["right", "bottom"]),
    vol.Optional("barcode_kind"): cv.string,
    vol.Optional("show_text"): cv.boolean,
    vol.Optional(ATTR_IMAGE_PATH): cv.string,
    vol.Optional("dither"): cv.boolean,
    vol.Optional("width_mm"): vol.All(vol.Coerce(float), vol.Range(min=10, max=60)),
    vol.Optional("height_mm"): vol.All(vol.Coerce(float), vol.Range(min=5, max=200)),
    vol.Optional("margin_mm"): vol.All(vol.Coerce(float), vol.Range(min=0, max=10)),
    vol.Optional("rotate"): vol.All(vol.Coerce(int), vol.In([0, 90, 180, 270])),
    vol.Optional("border"): cv.boolean,
    vol.Optional("invert"): cv.boolean,
    vol.Optional("density"): vol.All(vol.Coerce(int), vol.Range(min=1, max=15)),
    vol.Optional("copies"): vol.All(vol.Coerce(int), vol.Range(min=1, max=MAX_COPIES)),
    vol.Optional(ATTR_PREVIEW, default=False): cv.boolean,
})
NOT_LABEL_FIELDS = {ATTR_CONFIG_ENTRY_ID, ATTR_PREVIEW, ATTR_IMAGE_PATH}


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the label_printer.print action."""

    async def async_print(call: ServiceCall) -> ServiceResponse:
        entry = _entry_for_call(hass, call.data.get(ATTR_CONFIG_ENTRY_ID))
        label = {k: v for k, v in call.data.items() if k not in NOT_LABEL_FIELDS}
        if call.data["kind"] == "image":
            if ATTR_IMAGE_PATH not in call.data:
                raise ServiceValidationError("An image label needs image_path")
            label["image"] = await hass.async_add_executor_job(_read_image, hass, call.data[ATTR_IMAGE_PATH])
        try:
            result = await entry.runtime_data.async_print(
                hass, entry.entry_id, label, preview_only=call.data[ATTR_PREVIEW])
        except LabelPrinterError as err:
            raise HomeAssistantError(f"Label printer: {err.text}") from err
        return result if call.return_response else None

    hass.services.async_register(DOMAIN, SERVICE_PRINT, async_print, schema=PRINT_SCHEMA,
                                 supports_response=SupportsResponse.OPTIONAL)
    return True


def _entry_for_call(hass: HomeAssistant, entry_id: str | None) -> LabelPrinterConfigEntry:
    entries = [e for e in hass.config_entries.async_entries(DOMAIN) if e.state is ConfigEntryState.LOADED]
    if entry_id:
        entries = [e for e in entries if e.entry_id == entry_id]
        if not entries:
            raise ServiceValidationError(f"No loaded label printer with config entry id {entry_id}")
    if not entries:
        raise ServiceValidationError("No label printer is set up")
    if len(entries) > 1:
        raise ServiceValidationError("Several label printers are set up; choose one with config_entry_id")
    return entries[0]


def _read_image(hass: HomeAssistant, path: str) -> str:
    """Local image file -> data URL. Only paths allowed by allowlist_external_dirs (and /config/www)."""
    file = Path(path)
    if not hass.config.is_allowed_path(str(file)):
        raise ServiceValidationError(f"{path} is not in an allowed directory (allowlist_external_dirs)")
    if not file.is_file():
        raise ServiceValidationError(f"{path} does not exist")
    if file.stat().st_size > MAX_IMAGE_BYTES:
        raise ServiceValidationError(f"{path} is larger than 5 MB")
    mime = mimetypes.guess_type(file.name)[0] or "image/png"
    return f"data:{mime};base64,{base64.b64encode(file.read_bytes()).decode()}"


async def async_setup_entry(hass: HomeAssistant, entry: LabelPrinterConfigEntry) -> bool:
    """Set up one add-on connection."""
    client = LabelPrinterClient(async_get_clientsession(hass), entry.data[CONF_URL], entry.data[CONF_TOKEN])
    coordinator = LabelPrinterCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = LabelPrinterData(client, coordinator)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: LabelPrinterConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


def label_from_text(message: str, title: str | None = None) -> dict[str, Any]:
    """Text label for the notify entity."""
    return {"kind": "text", "text": f"{title}\n{message}" if title else message}
