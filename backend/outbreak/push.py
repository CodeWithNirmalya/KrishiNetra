"""Web Push (VAPID) to farmers' installed PWAs."""
import json
import logging
from typing import Callable, Optional

from . import config
from .models import PushSub

log = logging.getLogger(__name__)


def send_push(sub: PushSub, payload: dict, sender: Optional[Callable] = None) -> bool:
    """Returns False only when the subscription is dead (404/410) so the caller deletes it."""
    if sender is None:
        from pywebpush import webpush          # lazy import
        sender = webpush
    try:
        sender(subscription_info=sub.to_info(), data=json.dumps(payload),
               vapid_private_key=config.VAPID_PRIVATE_KEY,
               vapid_claims={"sub": config.VAPID_CLAIMS_SUB})
        return True
    except Exception as e:
        status = getattr(getattr(e, "response", None), "status_code", None)
        if status in (404, 410):
            return False
        log.warning("push failed (kept subscription): %s", e)
        return True
