"""Yandex Audience API client (raw HTTP wrapper)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import requests


DEFAULT_AUDIENCE_BASE_URL = "https://api-audience.yandex.com/v1/management"


class AudienceError(RuntimeError):
    """Audience API error wrapper for normalized MCP errors."""

    provider = "audience"

    def __init__(self, message: str, *, response: requests.Response | None = None) -> None:
        super().__init__(message)
        self.response = response


class AudienceClient:
    def __init__(
        self,
        *,
        access_token: str,
        base_url: str = DEFAULT_AUDIENCE_BASE_URL,
        timeout_seconds: int = 60,
    ) -> None:
        self._access_token = access_token
        self._base_url = base_url.rstrip("/")
        self._timeout_seconds = timeout_seconds

    def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._request("GET", path, params=params)

    def post(
        self,
        path: str,
        payload: dict[str, Any] | None = None,
        *,
        params: dict[str, Any] | None = None,
        files: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return self._request("POST", path, payload=payload, params=params, files=files)

    def put(
        self,
        path: str,
        payload: dict[str, Any] | None = None,
        *,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return self._request("PUT", path, payload=payload, params=params)

    def delete(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._request("DELETE", path, params=params)

    def _request(
        self,
        method: str,
        path: str,
        *,
        payload: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        files: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        url = f"{self._base_url}/{path.lstrip('/')}"
        headers = {
            "Authorization": f"OAuth {self._access_token}",
            "Accept": "application/json",
        }
        try:
            response = requests.request(
                method,
                url,
                headers=headers,
                params=params,
                json=None if files else (payload or None),
                files=files,
                timeout=self._timeout_seconds,
                allow_redirects=False,
            )
        except requests.RequestException as exc:
            raise AudienceError("Audience request failed") from exc

        if not 200 <= response.status_code < 300:
            raise AudienceError(f"Audience API HTTP {response.status_code}", response=response)

        if not response.content:
            return {"ok": True}
        try:
            data = response.json()
        except ValueError as exc:
            raise AudienceError("Audience API returned invalid JSON", response=response) from exc
        if not isinstance(data, dict):
            return {"result": data}
        return data


def audience_access_info(call: Callable[..., dict[str, Any]]) -> dict[str, Any]:
    """When profile info is unavailable, verify segment access without returning data."""
    try:
        return call("GET", "/user/info")
    except AudienceError as exc:
        if exc.response is None or exc.response.status_code != 404:
            raise
    data = call("GET", "/segments", params={"limit": 1})
    if not isinstance(data.get("segments"), list):
        raise AudienceError("Audience access check returned invalid segments")
    return {
        "available": True,
        "access_check": "segments.list",
        "user_info": None,
        "limitation": "Profile endpoint returned HTTP 404. Only segment read access was verified.",
    }
