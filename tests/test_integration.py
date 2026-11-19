"""Config flow, entities, the print action and the notify entity, against a mocked add-on API."""

from __future__ import annotations

import aiohttp
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from custom_components.label_printer.const import CONF_TOKEN, CONF_URL, DEFAULT_URL, DOMAIN

URL = "http://addon:8765"
TOKEN = "btp_test"
STATUS = {"ok": True, "printer": {"phase": "connected", "connected": True, "ready": True, "errors": [],
                                  "name": "P1_TEST", "label_size_mm": [50.0, 16.0]}}
PRINTED = {"ok": True, "printed": {"kind": "text", "copies": 1, "width_mm": 50.0, "height_mm": 16.0}}
PNG = b"\x89PNG\r\n\x1a\nfake"


def mock_api(aioclient_mock: AiohttpClientMocker, status=STATUS, print_status=200, printed=PRINTED) -> None:
    aioclient_mock.get(f"{URL}/api/v1/status", json=status)
    aioclient_mock.post(f"{URL}/api/v1/print", json=printed, status=print_status)
    aioclient_mock.post(f"{URL}/api/v1/preview", content=PNG, headers={"Content-Type": "image/png"})


async def setup_entry(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, title="P1_TEST", unique_id=URL, data={CONF_URL: URL, CONF_TOKEN: TOKEN})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def calls(aioclient_mock: AiohttpClientMocker, path: str) -> list:
    return [c for c in aioclient_mock.mock_calls if str(c[1]).endswith(path)]


# --- config flow -------------------------------------------------------------------
async def test_flow_defaults_to_addon_url(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    url_key = next(k for k in result["data_schema"].schema if k == CONF_URL)
    assert url_key.description["suggested_value"] == DEFAULT_URL


async def test_flow_creates_entry(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    mock_api(aioclient_mock)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_URL: f" {URL}/ ", CONF_TOKEN: f" {TOKEN} "})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "P1_TEST"
    assert result["data"] == {CONF_URL: URL, CONF_TOKEN: TOKEN}
    assert aioclient_mock.mock_calls[0][3]["Authorization"] == f"Bearer {TOKEN}"


@pytest.mark.parametrize(("mock", "error"), [
    ({"status": 401, "json": {"ok": False, "error": {"code": "unauthorized"}}}, "invalid_auth"),
    ({"exc": aiohttp.ClientConnectionError()}, "cannot_connect"),
    ({"exc": TimeoutError()}, "cannot_connect"),
    ({"status": 500, "text": "oops"}, "unknown"),
])
async def test_flow_errors(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, mock, error) -> None:
    aioclient_mock.get(f"{URL}/api/v1/status", **mock)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_URL: URL, CONF_TOKEN: TOKEN})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": error}


async def test_flow_already_configured(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    mock_api(aioclient_mock)
    await setup_entry(hass)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_URL: URL, CONF_TOKEN: TOKEN})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reauth(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    aioclient_mock.get(f"{URL}/api/v1/status", status=401, json={"ok": False})
    entry = MockConfigEntry(domain=DOMAIN, unique_id=URL, data={CONF_URL: URL, CONF_TOKEN: "btp_old"})
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress()
    assert [f["context"]["source"] for f in flows] == ["reauth"]

    aioclient_mock.clear_requests()
    mock_api(aioclient_mock)
    result = await hass.config_entries.flow.async_configure(flows[0]["flow_id"], {CONF_TOKEN: TOKEN})
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert entry.data[CONF_TOKEN] == TOKEN
    assert entry.state is ConfigEntryState.LOADED


# --- entities ------------------------------------------------------------------------
async def test_entities(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    mock_api(aioclient_mock)
    await setup_entry(hass)
    status = hass.states.get("sensor.p1_test_status")
    assert status.state == "ready"
    assert status.attributes["printer"] == "P1_TEST"
    assert status.attributes["label_size"] == "50x16"
    assert hass.states.get("binary_sensor.p1_test_bluetooth_connection").state == "on"
    assert hass.states.get("binary_sensor.p1_test_problem").state == "off"
    assert hass.states.get("image.p1_test_last_label") is not None
    assert hass.states.get("notify.p1_test_print_text") is not None


async def test_not_ready_state(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    status = {"ok": True, "printer": {**STATUS["printer"], "ready": False, "errors": ["cover_open"]}}
    mock_api(aioclient_mock, status=status)
    await setup_entry(hass)
    assert hass.states.get("sensor.p1_test_status").state == "not_ready"
    problem = hass.states.get("binary_sensor.p1_test_problem")
    assert problem.state == "on"
    assert problem.attributes["errors"] == ["cover_open"]


# --- print action ----------------------------------------------------------------------
async def test_print_action(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    mock_api(aioclient_mock)
    await setup_entry(hass)
    response = await hass.services.async_call(
        DOMAIN, "print", {"kind": "qr", "data": "https://example.com", "caption": "#1", "copies": 2, "rotate": "90"},
        blocking=True, return_response=True)
    assert response == PRINTED["printed"]
    (_, _, payload, headers), = calls(aioclient_mock, "/api/v1/print")
    assert payload == {"kind": "qr", "data": "https://example.com", "caption": "#1", "copies": 2, "rotate": 90}
    assert headers["Authorization"] == f"Bearer {TOKEN}"
    assert len(calls(aioclient_mock, "/api/v1/preview")) == 1
    image = hass.states.get("image.p1_test_last_label")
    assert image.state not in ("unknown", "unavailable")


async def test_preview_only(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    mock_api(aioclient_mock)
    await setup_entry(hass)
    response = await hass.services.async_call(DOMAIN, "print", {"kind": "text", "text": "x", "preview": True},
                                              blocking=True, return_response=True)
    assert response == {"previewed": True}
    assert calls(aioclient_mock, "/api/v1/print") == []
    assert len(calls(aioclient_mock, "/api/v1/preview")) == 1


async def test_print_fails_when_printer_offline(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    mock_api(aioclient_mock, print_status=503, printed={
        "ok": False, "error": {"code": "not_connected", "params": {}, "text": "Printer is not connected"}})
    await setup_entry(hass)
    with pytest.raises(HomeAssistantError, match="Printer is not connected"):
        await hass.services.async_call(DOMAIN, "print", {"kind": "text", "text": "x"}, blocking=True)


async def test_print_validation(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    mock_api(aioclient_mock)
    await setup_entry(hass)
    with pytest.raises(Exception):  # vol.Invalid surfaces as a validation error
        await hass.services.async_call(DOMAIN, "print", {"kind": "text", "copies": 50}, blocking=True)
    with pytest.raises(ServiceValidationError, match="image_path"):
        await hass.services.async_call(DOMAIN, "print", {"kind": "image"}, blocking=True)
    with pytest.raises(ServiceValidationError, match="allowed directory"):
        await hass.services.async_call(DOMAIN, "print", {"kind": "image", "image_path": "/etc/passwd"}, blocking=True)
    assert calls(aioclient_mock, "/api/v1/print") == []


async def test_print_image_file(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, tmp_path) -> None:
    mock_api(aioclient_mock)
    await setup_entry(hass)
    logo = tmp_path / "logo.png"
    logo.write_bytes(PNG)
    hass.config.allowlist_external_dirs = {str(tmp_path)}
    await hass.services.async_call(DOMAIN, "print", {"kind": "image", "image_path": str(logo)}, blocking=True)
    (_, _, payload, _), = calls(aioclient_mock, "/api/v1/print")
    assert payload["image"].startswith("data:image/png;base64,")
    assert "image_path" not in payload


async def test_no_entry(hass: HomeAssistant) -> None:
    from homeassistant.setup import async_setup_component
    assert await async_setup_component(hass, DOMAIN, {})
    with pytest.raises(ServiceValidationError, match="No label printer"):
        await hass.services.async_call(DOMAIN, "print", {"kind": "text", "text": "x"}, blocking=True)


# --- notify ----------------------------------------------------------------------------
async def test_notify_prints_text(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    mock_api(aioclient_mock)
    await setup_entry(hass)
    await hass.services.async_call("notify", "send_message", {
        "entity_id": "notify.p1_test_print_text", "title": "Kitchen", "message": "Milk"}, blocking=True)
    (_, _, payload, _), = calls(aioclient_mock, "/api/v1/print")
    assert payload == {"kind": "text", "text": "Kitchen\nMilk"}


async def test_unload(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    mock_api(aioclient_mock)
    entry = await setup_entry(hass)
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED
