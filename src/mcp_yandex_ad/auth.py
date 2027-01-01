"""Token handling for Yandex OAuth (access + refresh)."""

from dataclasses import dataclass
import logging

import requests

from .config import AppConfig
from .oauth import request_tokens

logger = logging.getLogger("yandex-direct-metrica-mcp")


@dataclass(repr=False)
class AccessToken:
    value: str
    expires_in: int | None = None
    token_type: str | None = None


class TokenManager:
    def __init__(
        self,
        config: AppConfig,
        *,
        access_token: str | None = None,
        refresh_token: str | None = None,
        client_id: str | None = None,
        client_secret: str | None = None,
        provider: str = "yandex",
    ) -> None:
        self._config = config
        self._provider = provider
        self._access_token: str | None = access_token if access_token is not None else config.access_token
        self._refresh_token: str | None = refresh_token if refresh_token is not None else config.refresh_token
        self._client_id: str | None = client_id if client_id is not None else config.client_id
        self._client_secret: str | None = client_secret if client_secret is not None else config.client_secret

    def get_access_token(self) -> str | None:
        if self._access_token:
            return self._access_token
        if not self._refresh_token:
            return None
        refreshed = self._refresh_access_token()
        if refreshed:
            self._access_token = refreshed.value
            return refreshed.value
        return None

    def _refresh_access_token(self) -> AccessToken | None:
        if not all([self._client_id, self._client_secret, self._refresh_token]):
            logger.warning("Missing OAuth client credentials for token refresh (%s)", self._provider)
            return None

        data = {
            "grant_type": "refresh_token",
            "refresh_token": self._refresh_token,
            "client_id": self._client_id,
            "client_secret": self._client_secret,
        }

        try:
            payload = request_tokens(data, 30)
        except (requests.RequestException, ValueError) as exc:
            logger.error("Failed to refresh token (%s): %s", self._provider, type(exc).__name__)
            return None

        return AccessToken(
            value=payload.get("access_token", ""),
            expires_in=payload.get("expires_in"),
            token_type=payload.get("token_type"),
        )
