
from typing import Literal

from fastapi import (
    APIRouter,
    HTTPException,
    Query
)

from pydantic import BaseModel, EmailStr

from backend.services.subscription_repository import (
    create_subscription,
    get_subscriptions,
    deactivate_subscription
)

from backend.services.notification_repository import (
    get_notification_history,
    get_notification_statistics
)

from backend.services.email_service import (
    notifications_enabled,
    send_email
)

router = APIRouter(
    prefix="/notifications",
    tags=["Notification Management"]
)


class SubscriptionRequest(BaseModel):
    email: EmailStr
    center: Literal[
        "ALL", "NTWC", "PTWC"
    ] = "ALL"


@router.post("/subscribe")
def subscribe(request: SubscriptionRequest):
    return create_subscription(
        str(request.email),
        request.center
    )


@router.get("/subscriptions")
def subscriptions():
    return get_subscriptions()


@router.delete("/subscriptions/{subscription_id}")
def unsubscribe(subscription_id: int):

    if not deactivate_subscription(subscription_id):
        raise HTTPException(
            status_code=404,
            detail="Subscription not found"
        )

    return {"status": "Deactivated"}


@router.get("/history")
def notification_history(
    limit: int = Query(100, ge=1, le=1000)
):
    return get_notification_history(limit)


@router.get("/status")
def notification_status():
    return {
        "email_enabled": notifications_enabled(),
        **get_notification_statistics()
    }


@router.post("/test")
def test_notification(request: SubscriptionRequest):

    try:
        status = send_email(
            str(request.email),
            "[TEST ONLY] Tsunami Monitor",
            (
                "This is a notification system test.\n"
                "No tsunami warning is being issued.\n"
                "No action is required."
            )
        )

        return {"status": status}

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Test email delivery failed"
        )
