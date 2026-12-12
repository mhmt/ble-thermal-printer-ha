# BLE Thermal Label Printer

Prints labels on Bluetooth LE thermal label printers that use the **Eleph-label** app (e.g. MPIA P1) from Home Assistant.

- **Web interface** in the sidebar: design text, QR, barcode and image labels with a live preview, connect to the printer, calibrate alignment and manage API tokens.
- **Automations:** fire a `label_printer_print` event, or use the `label_printer.print` action from the Label Printer integration in this repository.
- **Status sensor** `sensor.label_printer`.
- **HTTP API** (`/api/v1`) with tokens, for scripts on the local network.

The printer accepts only one Bluetooth connection. Close the Eleph-label phone app before starting the add-on.

## Setup

1. Install and start the add-on, then open **Label Printer** in the sidebar.
2. Open the connection panel (top right), scan, and connect to your printer. It is remembered and reconnected automatically.
3. Set **Label size** in the add-on configuration to the labels you have loaded (e.g. `50x16`).
4. For a new roll, use **Alignment** in the web interface to calibrate where the printer actually prints.

## Options

| Option | |
|---|---|
| `printer` | BLE name or address. Empty: the first compatible printer found (remembered after the first connection). |
| `label_size` | Default label size in mm, `WxH`. Used by the web interface, events and the API when a size isn't given. |
| `autoconnect` | Connect when the add-on starts and reconnect when the connection drops. |
| `publish_sensor` | Keep `sensor.label_printer` up to date. Turn off if you use the Label Printer integration. |

## Printing from automations

Fire a `label_printer_print` event. Its data is the label:

```yaml
actions:
  - event: label_printer_print
    event_data:
      kind: qr                # text, qr, barcode or image
      data: "https://example.com/o/1042"
      caption: "#1042"
      copies: 1
      request_id: order-1042  # optional, returned in the result event
```

| Field | |
|---|---|
| `kind` | `text`, `qr`, `barcode` or `image` |
| `text` | Text for `text` labels; use `\n` for line breaks |
| `font_style`, `font_size`, `align` | `bold` / `regular` / `mono`, size in px (default: fit), `center` / `left` / `right` |
| `data` | QR content or barcode digits |
| `caption`, `caption_side` | Text next to (`right`) or below (`bottom`) a QR code |
| `barcode_kind`, `show_text` | `code128`, `ean13`, `ean8`, `code39`, `upca`, …; print the digits under the bars |
| `image`, `dither` | A `data:image/png;base64,…` URL; dithering for photos |
| `width_mm`, `height_mm` | Label size (default: the `label_size` option) |
| `margin_mm`, `rotate`, `border`, `invert` | Margin, 0/90/180/270, frame, white on black |
| `split` | `left_right` or `top_bottom`: two half-size labels on one (e.g. cable flags). Both halves show the same content unless `text2` is given |
| `text2`, `split_gap_mm`, `flip2`, `split_line` | Second half's text (text labels), blank gap between the halves in mm, second half upside down, dashed cut/fold line (default on) |
| `density`, `copies` | 1–15 (default: the printer's setting), 1–10 |

The add-on answers with a `label_printer_printed` event (`request_id`, `kind`, `copies`, `width_mm`, `height_mm`) or a `label_printer_print_failed` event (`request_id` and `error` with `code`, `params`, `text`). If the printer is not connected or not ready (cover open, out of paper), the print fails immediately; it is not queued.

Wait for the result in a script:

```yaml
sequence:
  - event: label_printer_print
    event_data: { kind: text, text: "{{ text }}", request_id: "{{ context.id }}" }
  - wait_for_trigger:
      - trigger: event
        event_type: label_printer_printed
        event_data: { request_id: "{{ context.id }}" }
    timeout: "00:00:30"
```

### Webhooks

Use Home Assistant's own webhook trigger and turn the payload into a label with templates:

```yaml
triggers:
  - trigger: webhook
    webhook_id: !secret label_webhook_id
    allowed_methods: [POST]
    local_only: true
actions:
  - event: label_printer_print
    event_data:
      kind: qr
      data: "{{ trigger.json.url }}"
      caption: "#{{ trigger.json.order_id }}"
```

## Status sensor

`sensor.label_printer` is one of `ready`, `printing`, `not_ready`, `connecting` or `disconnected`. Its attributes are `errors` (e.g. `cover_open`, `paper_out`), `printer` and `label_size`. The sensor is recreated when Home Assistant restarts; it is not a registered entity. For a device with entities, use the Label Printer integration.

## HTTP API

Create a token in the web interface (**API** button), then call `http://<host>:8765/api/v1/...` with `Authorization: Bearer <token>`. Port 8765 is closed on the host by default; set it under **Network** to use the API from other devices. The Label Printer integration reaches it inside Home Assistant without opening the port. See the [API documentation](https://github.com/mhmt/ble-thermal-printer#http-api).

## Troubleshooting

- **Printer not found:** make sure it is on, in range, and not connected to the phone app.
- **Connection drops:** the Raspberry Pi's built-in Bluetooth shares a chip with Wi-Fi and Home Assistant's Bluetooth integration uses the same adapter. A USB Bluetooth adapter or a wired network connection usually helps.
