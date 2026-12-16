import json
import os

from src.field_service_verification import InfraiClient, WorkOrder, resend_stuck_verification


def main() -> None:
    work_order = WorkOrder(
        work_order_id=os.environ["WORK_ORDER_ID"],
        technician_phone=os.environ["TECHNICIAN_PHONE"],
        photo_count=int(os.environ.get("PHOTO_COUNT", "3")),
        dispatch_status=os.environ.get("DISPATCH_STATUS", "assigned"),
        technician_follow_up=os.environ.get("TECHNICIAN_FOLLOW_UP", "awaiting code"),
        message_id=os.environ["VERIFICATION_MESSAGE_ID"],
    )
    result = resend_stuck_verification(work_order, InfraiClient())
    print(json.dumps(result.__dict__, indent=2))


if __name__ == "__main__":
    main()
