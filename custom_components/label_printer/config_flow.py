"""Config flow: the add-on's API URL and an API token."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from .api import CannotConnect, InvalidAuth, LabelPrinterClient, LabelPrinterError
from .const import CONF_TOKEN, CONF_URL, DEFAULT_URL, DOMAIN

TOKEN_SELECTOR = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))
USER_SCHEMA = vol.Schema({
    vol.Required(CONF_URL): TextSelector(TextSelectorConfig(type=TextSelectorType.URL)),
    vol.Required(CONF_TOKEN): TOKEN_SELECTOR,
})


class LabelPrinterConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up a connection to the BLE Thermal Label Printer add-on."""

    VERSION = 1

    async def _validate(self, url: str, token: str) -> tuple[dict[str, Any] | None, dict[str, str]]:
        client = LabelPrinterClient(async_get_clientsession(self.hass), url, token)
        try:
            return await client.status(), {}
        except InvalidAuth:
            return None, {"base": "invalid_auth"}
        except CannotConnect:
            return None, {"base": "cannot_connect"}
        except LabelPrinterError:
            return None, {"base": "unknown"}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            url = user_input[CONF_URL].strip().rstrip("/")
            token = user_input[CONF_TOKEN].strip()
            await self.async_set_unique_id(url)
            self._abort_if_unique_id_configured()
            status, errors = await self._validate(url, token)
            if status is not None:
                return self.async_create_entry(title=status.get("name") or "Label printer",
                                               data={CONF_URL: url, CONF_TOKEN: token})
        return self.async_show_form(
            step_id="user", errors=errors,
            data_schema=self.add_suggested_values_to_schema(USER_SCHEMA, user_input or {CONF_URL: DEFAULT_URL}),
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            token = user_input[CONF_TOKEN].strip()
            status, errors = await self._validate(entry.data[CONF_URL], token)
            if status is not None:
                return self.async_update_reload_and_abort(entry, data_updates={CONF_TOKEN: token})
        return self.async_show_form(step_id="reauth_confirm", errors=errors,
                                    data_schema=vol.Schema({vol.Required(CONF_TOKEN): TOKEN_SELECTOR}),
                                    description_placeholders={"url": entry.data[CONF_URL]})
