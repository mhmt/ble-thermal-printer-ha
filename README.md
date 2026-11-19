# BLE Thermal Label Printer for Home Assistant

Print labels from Home Assistant on Bluetooth LE thermal label printers that use the **Eleph-label** app (e.g. MPIA P1). This repository contains two parts:

| | What it does |
|---|---|
| **Add-on** (`ble_thermal_printer/`) | Connects to the printer over Bluetooth. Puts the label designer in the sidebar, prints on `label_printer_print` events, publishes `sensor.label_printer`, and serves an HTTP API. |
| **Integration** (`custom_components/label_printer/`, HACS) | Adds a printer device with a `label_printer.print` action, `notify.send_message` support, status entities and a "last label" image. It talks to the add-on; it doesn't use Bluetooth itself. |

The printer client itself is [ble-thermal-printer](https://github.com/mhmt/ble-thermal-printer).

> The printer accepts only **one** Bluetooth connection. Close the Eleph-label phone app before using it from Home Assistant.

## 1. Add-on

Requires Home Assistant OS or Supervised on `aarch64` or `amd64`, with Bluetooth (the add-on reaches BlueZ over D-Bus).

1. **Settings → Add-ons → Add-on Store → ⋮ → Repositories**, add `https://github.com/mhmt/ble-thermal-printer-ha`.
2. Install **BLE Thermal Label Printer**. The image is built on the device; this takes a few minutes on a Raspberry Pi. Then start it.
3. Open **Label Printer** in the sidebar. Connect to the printer from the status chip (top right), and set **Label size** in the add-on configuration.

Print from any automation without the integration:

```yaml
actions:
  - event: label_printer_print
    event_data:
      kind: text
      text: "Milk\n{{ now().strftime('%d.%m.%Y') }}"
```

See the [add-on documentation](ble_thermal_printer/DOCS.md) for all fields, result events, webhooks and the HTTP API.

## 2. Integration (optional)

1. In HACS, add this repository as a **custom repository** (type *Integration*), install **BLE Thermal Label Printer**, and restart Home Assistant.
2. In the add-on's web interface, click **API** and create a token with the *Print* permission.
3. **Settings → Devices & services → Add integration → BLE Thermal Label Printer**. Keep the suggested URL (`http://460489b4-ble-thermal-printer:8765`) and paste the token.
4. Turn off **Publish sensor** in the add-on configuration, since the integration provides its own entities.

### Action `label_printer.print`

```yaml
actions:
  - action: label_printer.print
    data:
      kind: qr
      data: "https://example.com/o/{{ trigger.json.order_id }}"
      caption: "#{{ trigger.json.order_id }}"
      copies: 1
```

- `kind` is `text`, `qr`, `barcode` or `image`. Image labels take `image_path`, a file in an `allowlist_external_dirs` directory.
- `preview: true` only renders the label into the **Last label** image entity, without printing.
- The action returns the printed label (`kind`, `copies`, `width_mm`, `height_mm`) as a response.
- It fails with an error if the printer is not connected or not ready; nothing is queued.

### Notify

```yaml
actions:
  - action: notify.send_message
    target:
      entity_id: notify.p1_xxxx_print_text  # <device name>_print_text
    data:
      title: Pantry
      message: Rice — opened {{ now().strftime('%d.%m') }}
```

The title, if given, becomes the first line of a text label. Entity IDs start with the device name, which is the printer's Bluetooth name (e.g. `P1_xxxx`); you can rename the device.

### Entities

| Entity | |
|---|---|
| Status (sensor) | `ready`, `printing`, `not_ready`, `connecting`, `disconnected`; attributes `errors`, `printer`, `label_size` |
| Problem (binary sensor) | On when the printer reports a problem (cover open, out of paper, overheated, cutter error) |
| Bluetooth connection (binary sensor) | The add-on's connection to the printer |
| Last label (image) | The last printed or previewed label |
| Print text (notify) | Prints messages as text labels |

## Development

```bash
pip install -r requirements_test.txt
pytest
```

## License

[MIT](LICENSE). Unofficial; not affiliated with MPIA or the Eleph-label app.
