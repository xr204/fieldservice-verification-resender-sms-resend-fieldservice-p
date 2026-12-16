from dataclasses import dataclass

from src.field_service_verification import (
    InfraiClient,
    WorkOrder,
    resend_stuck_verification,
)


@dataclass
class Reply:
    status_code: int
    payload: dict
    headers: dict

    def json(self) -> dict:
        return self.payload


class FakeSession:
    def __init__(self) -> None:
        self.calls = []

    def request(self, **kwargs):
        self.calls.append(kwargs)
        if kwargs["method"] == "POST":
            return Reply(200, {"ok": True, "data": {"message_id": "msg-42"}}, {})
        return Reply(
            200,
            {"ok": True, "data": [{"status": "delivered"}]},
            {},
        )


def test_resend_and_delivery_state_close_the_work_order() -> None:
    session = FakeSession()
    work_order = WorkOrder("wo-7", "+15555550123", 2, "assigned", "awaiting code", "msg-42")

    result = resend_stuck_verification(
        work_order,
        InfraiClient(api_key="test-key", session=session),
    )

    assert result.delivery_state == "delivered"
    assert result.next_action == "Close the verification step on the work order."
    assert [call["method"] for call in session.calls] == ["POST", "GET"]
    assert session.calls[1]["url"].endswith("/v1/sms/events/msg-42")
