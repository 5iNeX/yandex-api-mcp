"""OAuth helpers (authorize URL + code exchange)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode

import requests

OAUTH_AUTHORIZE_URL = "https://oauth.yandex.ru/authorize"
OAUTH_TOKEN_URL = "https://oauth.yandex.ru/token"


@dataclass(frozen=True, repr=False)
class OAuthTokens:
    access_token: str
    refresh_token: str | None
    expires_in: int | None
    token_type: str | None
    raw: dict[str, Any]


def build_authorize_url(
    *,
    client_id: str,
    redirect_uri: str | None,
    scopes: list[str] | None,
    state: str | None = None,
) -> str:
    params: dict[str, str] = {"response_type": "code", "client_id": client_id}
    if redirect_uri:
        params["redirect_uri"] = redirect_uri
    if scopes:
        params["scope"] = " ".join([s.strip() for s in scopes if s.strip()])
    if state:
        params["state"] = state
    return f"{OAUTH_AUTHORIZE_URL}?{urlencode(params)}"


def request_tokens(data: dict[str, str], timeout_seconds: int) -> dict[str, Any]:
    # Redirects must never forward an OAuth code, refresh token or client secret.
    response = requests.post(OAUTH_TOKEN_URL, data=data, timeout=timeout_seconds, allow_redirects=False)
    response.raise_for_status()
    if not 200 <= response.status_code < 300:
        raise requests.HTTPError("Unexpected OAuth response", response=response)
    payload = response.json()
    if not isinstance(payload, dict) or not isinstance(payload.get("access_token"), str) or not payload["access_token"].strip():
        raise ValueError("OAuth response is missing an access token")
    return payload


def exchange_code_for_tokens(
    *,
    code: str,
    client_id: str,
    client_secret: str,
    redirect_uri: str | None,
    timeout_seconds: int = 30,
) -> OAuthTokens:
    data: dict[str, str] = {
        "grant_type": "authorization_code",
        "code": code,
        "client_id": client_id,
        "client_secret": client_secret,
    }
    if redirect_uri:
        data["redirect_uri"] = redirect_uri

    payload = request_tokens(data, timeout_seconds)
    return OAuthTokens(
        access_token=str(payload.get("access_token") or ""),
        refresh_token=payload.get("refresh_token"),
        expires_in=payload.get("expires_in"),
        token_type=payload.get("token_type"),
        raw=payload,
    )
