"""Small HTTP client; it contains no modeling or optimization implementation."""

from __future__ import annotations

from typing import Any

import httpx
from pydantic import BaseModel


class Topic2ClientError(RuntimeError):
    pass


class Topic2Client:
    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8002",
        client: Any | None = None,
        timeout: float = 30.0,
    ):
        self.base_url = base_url.rstrip("/")
        self._client = client or httpx.Client(base_url=self.base_url, timeout=timeout)

    @staticmethod
    def _payload(value: BaseModel | dict[str, Any]) -> dict[str, Any]:
        return value.model_dump(mode="json") if isinstance(value, BaseModel) else value

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        response = self._client.request(method, path, **kwargs)
        if response.status_code >= 400:
            raise Topic2ClientError(
                f"Topic2 {method} {path} failed ({response.status_code}): {response.text}"
            )
        return response.json()

    def health(self) -> dict[str, Any]:
        return self._request("GET", "/api/v1/health")

    def import_experiments(self, request: BaseModel | dict[str, Any]) -> dict[str, Any]:
        return self._request(
            "POST", "/api/v1/experiments/import", json=self._payload(request)
        )

    def identify_parameters(
        self, request: BaseModel | dict[str, Any]
    ) -> dict[str, Any]:
        return self._request(
            "POST", "/api/v1/parameter-identification/run", json=self._payload(request)
        )

    def train_model(self, request: BaseModel | dict[str, Any]) -> dict[str, Any]:
        return self._request(
            "POST", "/api/v1/models/train", json=self._payload(request)
        )

    def model_policy(self, request: BaseModel | dict[str, Any]) -> dict[str, Any]:
        return self._request(
            "POST", "/api/v1/e2p/model-policy", json=self._payload(request)
        )

    def recommend(self, request: BaseModel | dict[str, Any]) -> dict[str, Any]:
        return self._request(
            "POST", "/api/v1/optimization/recommend", json=self._payload(request)
        )

    def statistics(self) -> dict[str, Any]:
        return self._request("GET", "/api/v1/database/statistics")
