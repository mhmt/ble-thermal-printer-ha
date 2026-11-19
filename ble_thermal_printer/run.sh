#!/command/with-contenv bashio
# shellcheck shell=bash
set -e

# Settings (last printer, calibration, API token hashes) live in the add-on's persistent /data.
export BLE_THERMAL_PRINTER_CONFIG=/data/config.json

# The label size option becomes the default size in the web interface, the API and print events.
python3 - "$(bashio::config 'label_size')" <<'PY'
import json, os, pathlib, sys
path = pathlib.Path(os.environ["BLE_THERMAL_PRINTER_CONFIG"])
cfg = json.loads(path.read_text()) if path.exists() else {}
cfg["label_size"] = sys.argv[1]
tmp = path.with_suffix(".tmp")
tmp.write_text(json.dumps(cfg, indent=2))
tmp.chmod(0o600)
tmp.replace(path)
PY

# 8099: web interface, only for the Ingress proxy. 8765: /api/v1 only, token required.
args=(serve --host 0.0.0.0 --port 8099 --trusted-proxy 172.30.32.2 --api-port 8765 --no-browser --hass supervisor)
if bashio::config.has_value 'printer'; then
    args+=(--printer "$(bashio::config 'printer')")
fi
if bashio::config.false 'autoconnect'; then
    args+=(--no-autoconnect)
fi
if bashio::config.false 'publish_sensor'; then
    args+=(--hass-entity "")
fi

bashio::log.info "Starting BLE thermal label printer"
exec ble-thermal-printer "${args[@]}"
