"""Resend a field-service verification message and classify delivery state."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Any, Callable

class InfraiError(RuntimeError):
    """An error returned in Infrai's response envelope."""

    def __init__(self, code: str, detail: Any, status_code: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status_code = status_code


@dataclass(frozen=True)
class WorkOrder:
    work_order_id: str
    technician_phone: str
    photo_count: int
    dispatch_status: str
    technician_follow_up: str
    message_id: str


@dataclass(frozen=True)
class VerificationResult:
    work_order_id: str
    message_id: str
    delivery_state: str
    next_action: str


class InfraiClient:
    """Small REST client with envelope-first handling and 429 backoff."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str = "https://api.infrai.cc",
        session: requests.Session | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.api_key = api_key or os.environ.get("INFRAI_API_KEY")
        if not self.api_key:
            raise ValueError("INFRAI_API_KEY is required")
        self.base_url = base_url.rstrip("/")
        if session is None:
            import requests

            session = requests.Session()
        self.session = session
        self.sleep = sleep

    def _request(self, method: str, path: str) -> dict[str, Any]:
        for attempt in range(3):
            response = self.session.request(
                method=method,
                url=f"{self.base_url}{path}",
                headers={"Authorization": f"Bearer {self.api_key}"},
            )
            envelope = response.json()
            if response.status_code == 429 and attempt < 2:
                retry_after = response.headers.get("Retry-After")
                delay = float(retry_after) if retry_after else 2**attempt
                self.sleep(delay)
                continue
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(
                    str(error.get("code", "REQUEST_FAILED")),
                    error,
                    response.status_code,
                )
            if response.status_code >= 500:
                raise InfraiError("UPSTREAM_ERROR", envelope, response.status_code)
            return envelope
        raise InfraiError("RATE_LIMITED", {"path": path}, 429)

    def resend_sms(self, message_id: str) -> dict[str, Any]:
        # Copyable call shape: client.resend_sms(message_id)
        return self._request("POST", f"/v1/sms/resend/{message_id}")

    def sms_events(self, message_id: str) -> dict[str, Any]:
        return self._request("GET", f"/v1/sms/events/{message_id}")


def _delivery_state(events: list[dict[str, Any]]) -> tuple[str, str]:
    states = [str(event.get("status", "")).lower() for event in events]
    if "delivered" in states:
        return "delivered", "Close the verification step on the work order."
    if any(state in {"queued", "sent", "accepted"} for state in states):
        return "in_flight", "Wait for the next delivery event before contacting the technician."
    return "follow_up_required", "Ask the technician to confirm the phone number and follow up manually."


def resend_stuck_verification(
    work_order: WorkOrder, client: InfraiClient
) -> VerificationResult:
    """Resend once, inspect delivery events, and expose the operational decision."""
    client.resend_sms(work_order.message_id)
    events_reply = client.sms_events(work_order.message_id)
    events = events_reply.get("data") or []
    state, next_action = _delivery_state(events)
    return VerificationResult(
        work_order_id=work_order.work_order_id,
        message_id=work_order.message_id,
        delivery_state=state,
        next_action=next_action,
    )
