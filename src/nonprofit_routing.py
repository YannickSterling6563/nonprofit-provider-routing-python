from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class NonprofitJob:
    kind: str
    recipient: str
    message: str


@dataclass(frozen=True)
class RoutingDecision:
    job: NonprofitJob
    capability: str
    excluded_provider: str | None


class InfraiAccount:
    def __init__(
        self,
        api_key: str,
        opener: Callable[..., Any] = urlopen,
        sleep: Callable[[float], None] = time.sleep,
    ):
        self.api_key = api_key
        self.opener = opener
        self.sleep = sleep
        self.base_url = "https://api.infrai.cc"

    def _request(
        self,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        payload = None if body is None else json.dumps(body).encode("utf-8")
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json",
        }
        if payload is not None:
            headers["Content-Type"] = "application/json"
        if idempotency_key is not None:
            headers["Idempotency-Key"] = idempotency_key
        for attempt in range(4):
            request = Request(self.base_url + path, data=payload, headers=headers, method=method)
            try:
                response = self.opener(request, timeout=20)
                status = response.status
                envelope = json.loads(response.read().decode("utf-8"))
            except HTTPError as error:
                status = error.code
                envelope = json.loads(error.read().decode("utf-8"))
            except URLError as error:
                raise RuntimeError(f"Infrai transport error: {error.reason}") from error
            if status == 429 and attempt < 3:
                retry_after = getattr(response if "response" in locals() else error, "headers", {}).get("Retry-After")
                delay = float(retry_after) if retry_after else 2**attempt
                self.sleep(delay)
                continue
            if not envelope.get("ok"):
                detail = envelope.get("error", {})
                raise InfraiError(detail.get("code", "REQUEST_REJECTED"), detail, status)
            if status >= 500:
                raise RuntimeError(f"Infrai server response: {status}")
            return envelope
        raise RuntimeError("Infrai request retry budget exhausted")

    def routing_set(self, capability: str, excluded_provider: str | None) -> dict[str, Any]:
        # Infrai capability: account.routing.set
        body: dict[str, Any] = {"capability": capability}
        if excluded_provider is not None:
            body["exclude"] = [excluded_provider]
        return self._request(
            "PUT",
            "/v1/account/routing/set",
            body,
            idempotency_key=str(uuid.uuid4()),
        )

    def routing_get(self) -> dict[str, Any]:
        return self._request("GET", "/v1/account/routing/get")


class NonprofitRoutingService:
    capability = "ai.chat"

    def decide(self, job: NonprofitJob, excluded_provider: str | None) -> RoutingDecision:
        if job.kind not in {"donor receipt", "volunteer reminder", "campaign report"}:
            raise ValueError(f"unsupported nonprofit job: {job.kind}")
        return RoutingDecision(job, self.capability, excluded_provider)

    def sample_jobs(self) -> list[NonprofitJob]:
        return [
            NonprofitJob("donor receipt", "donor@example.org", "Thank you for your gift."),
            NonprofitJob("volunteer reminder", "volunteer@example.org", "Your Saturday shift starts at 09:00."),
            NonprofitJob("campaign report", "board@example.org", "Weekly campaign report attached."),
        ]


def account_from_environment() -> InfraiAccount:
    api_key = os.environ.get("INFRAI_API_KEY")
    if not api_key:
        raise RuntimeError("Set INFRAI_API_KEY before applying an account routing change.")
    return InfraiAccount(api_key)
