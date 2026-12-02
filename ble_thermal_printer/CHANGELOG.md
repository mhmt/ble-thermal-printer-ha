# Changelog

## 0.1.2

- Fix the sidebar panel showing "refused to connect": the page now allows being framed by Home Assistant.

## 0.1.1

- Fix connecting on Home Assistant OS: BlueZ tried Bluetooth Classic and failed with "No more profiles to connect to". The add-on now connects over Bluetooth LE.

## 0.1.0

- First version: web interface (Ingress), `label_printer_print` events, `sensor.label_printer`, HTTP API on port 8765.
