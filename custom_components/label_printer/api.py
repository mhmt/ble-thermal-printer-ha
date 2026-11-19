"""Client for the add-on's HTTP API (/api/v1)."""

from __future__ import annotations

from typing import Any

import aiohttp

STATUS_TIMEOUT = 10
PRINT_TIMEOUT = 100  # the add-on waits up to 90 s for the printer


class LabelPrinterError(Exception):
    """Error answered by the add-on, with its code and message."""

    def __init__(self, code: str, text: str, params: dict | None = None) -> None:
        super().__init__(text)
        self.code = code
        self.text = text
        self.params = params or {}


class CannotConnect(LabelPrinterError):
    """The add-on can't be reached."""

    def __init__(self, text: str) -> None:
        super().__init__("cannot_connect", text)


class InvalidAuth(LabelPrinterError):
    """The token is missing, wrong or revoked."""

    def __init__(self) -> None:
        super().__init__("unauthorized", "Missing or invalid API token")


class LabelPrinterClient:
    """Talks to the add-on (or any ble-thermal-printer server) over HTTP."""

    def __init__(self, session: aiohttp.ClientSession, url: str, token: str) -> None:
        self._session = session
        self._url = url.rstrip("/")
        self._token = token

    async def _request(self, method: str, path: str, payload: dict | None, timeout: float) -> Any:
        """JSON body of a successful answer, or the PNG bytes of a preview."""
        headers = {"Authorization": f"Bearer {self._token}"}
        try:
            async with self._session.request(
                method, f"{self._url}{path}", json=payload, headers=headers,
                timeout=aiohttp.ClientTimeout(total=timeout),
            ) as resp:
                if resp.status == 401:
                    raise InvalidAuth
                if resp.status == 200 and resp.content_type == "image/png":
                    return await resp.read()
                try:
                    body = await resp.json(content_type=None)
                except ValueError as err:
                    raise LabelPrinterError("bad_response", f"Unexpected response (HTTP {resp.status})") from err
        except (aiohttp.ClientError, TimeoutError) as err:
            raise CannotConnect(f"Can't reach the label printer add-on: {err or err.__class__.__name__}") from err
        if not isinstance(body, dict) or not body.get("ok"):
            error = (body.get("error") if isinstance(body, dict) else None) or {}
            raise LabelPrinterError(error.get("code", "error"), error.get("text") or f"HTTP {resp.status}",
                                    error.get("params"))
        return body

    async def status(self) -> dict[str, Any]:
        """Printer state: phase, connected, ready, errors, name, label_size_mm."""
        return (await self._request("GET", "/api/v1/status", None, STATUS_TIMEOUT))["printer"]

    async def print(self, label: dict[str, Any]) -> dict[str, Any]:
        """Print now; raises LabelPrinterError (e.g. not_connected, not_ready, invalid)."""
        return (await self._request("POST", "/api/v1/print", label, PRINT_TIMEOUT))["printed"]

    async def preview(self, label: dict[str, Any]) -> bytes:
        """The label as a PNG, without printing."""
        return await self._request("POST", "/api/v1/preview", label, STATUS_TIMEOUT)
