"""Constants for the BLE Thermal Label Printer integration."""

from datetime import timedelta

DOMAIN = "label_printer"

CONF_URL = "url"
CONF_TOKEN = "token"

# Hostname of the add-on from https://github.com/mhmt/ble-thermal-printer-ha inside Home Assistant:
# <first 8 hex digits of sha1(repository URL)>-<add-on slug with "_" -> "-">.
DEFAULT_URL = "http://460489b4-ble-thermal-printer:8765"

SCAN_INTERVAL = timedelta(seconds=10)

STATES = ["ready", "printing", "not_ready", "connecting", "disconnected"]

KINDS = ["text", "qr", "barcode", "image"]
MAX_COPIES = 10

SERVICE_PRINT = "print"
ATTR_CONFIG_ENTRY_ID = "config_entry_id"
ATTR_PREVIEW = "preview"
ATTR_IMAGE_PATH = "image_path"

SIGNAL_LABEL = f"{DOMAIN}_label_{{}}"  # format with the config entry id
