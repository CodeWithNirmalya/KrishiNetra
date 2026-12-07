"""Web Push (VAPID) to farmers' installed PWAs."""
import json
import logging
from enum import Enum
from typing import Callable, Optional

from . import config
from .models import PushSub

log = logging.getLogger(__name__)


class PushSendResult(Enum):
    SENT = "sent"
    FAILED = "failed"
    EXPIRED = "expired"


def send_push(sub: PushSub, payload: dict, sender: Optional[Callable] = None) -> PushSendResult:
    """Return the push outcome so callers count only sends and clean up expired subscriptions."""
    try:
        if sender is None:
            from pywebpush import webpush          # lazy import
            sender = webpush
        sender(subscription_info=sub.to_info(), data=json.dumps(payload),
               vapid_private_key=config.VAPID_PRIVATE_KEY,
               vapid_claims={"sub": config.VAPID_CLAIMS_SUB})
        return PushSendResult.SENT
    except Exception as e:
        status = getattr(getattr(e, "response", None), "status_code", None)
        if status in (404, 410):
            return PushSendResult.EXPIRED
        log.warning("push failed (kept subscription): %s", e)
        return PushSendResult.FAILED
