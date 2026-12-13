# Changelog

## 0.1.5

- Fix connecting when BlueZ reports `br-connection-profile-unavailable` (`org.bluez.Error.NotAvailable`): the add-on now falls back to Bluetooth LE for every Bluetooth Classic connect error (ble-thermal-printer v0.2.1).

## 0.1.4

- Use the ble-thermal-printer v0.2.0 release instead of a development commit. No functional changes.

## 0.1.3

- Split labels: two half-size labels on one, side by side or stacked, with the same or separate text (`split`, `text2`, `split_gap_mm`, `flip2`, `split_line`). Useful for cable flags.

## 0.1.2

- Fix the sidebar panel showing "refused to connect": the page now allows being framed by Home Assistant.

## 0.1.1

- Fix connecting on Home Assistant OS: BlueZ tried Bluetooth Classic and failed with "No more profiles to connect to". The add-on now connects over Bluetooth LE.

## 0.1.0

- First version: web interface (Ingress), `label_printer_print` events, `sensor.label_printer`, HTTP API on port 8765.
