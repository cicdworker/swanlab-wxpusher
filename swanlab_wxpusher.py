from __future__ import annotations

import re

import requests
from swanlab.plugin.notification.base import NotificationCallback
from swanlab.sdk.internal.pkg import console

_MESSAGES = {
    "zh": {"success": "SwanLab 实验已完成。", "crashed": "SwanLab 实验异常结束。", "aborted": "SwanLab 实验已中止。"},
    "en": {"success": "SwanLab run completed.", "crashed": "SwanLab run crashed.", "aborted": "SwanLab run aborted."},
}


def _accepted(result: object) -> bool:
    if not isinstance(result, dict):
        return False
    code = result.get("code")
    return isinstance(code, int) and code == 1000 and result.get("success", True) is True


class WxPusherCallback(NotificationCallback):
    """Send a status-only notification to one WxPusher Simple Push Token (SPT).

    The notification omits the run URL, metadata and traceback. The optional
    callback contacts WxPusher even when SwanLab is running offline.

    Usage::

        import os
        import swanlab
        from swanlab_wxpusher import WxPusherCallback

        swanlab.init(callbacks=[WxPusherCallback(spt=os.environ["WXPUSHER_SPT"])])
    """

    def __init__(self, spt: str, language: str = "zh"):
        super().__init__(language=language)
        if not isinstance(spt, str) or not re.fullmatch(r"SPT_[A-Za-z0-9_-]+", spt):
            raise ValueError("Expected a WxPusher Simple Push Token (SPT)")
        self._spt = spt

    def _send_notification(self, state: str, error: str | None) -> None:
        # KeyboardInterrupt can supply a traceback even though the run was aborted.
        if state == "finished":
            state = "success"
        if error and state != "aborted":
            state = "crashed"
        message = _MESSAGES.get(self.language, _MESSAGES["zh"]).get(state)
        if not message:
            console.warning("WxPusher notification skipped: unknown run state")
            return

        try:
            response = requests.post(
                "https://wxpusher.zjiecode.com/api/send/message/simple-push",
                json={"spt": self._spt, "content": message, "contentType": 1},
                timeout=10,
                allow_redirects=False,
            )
            if response.status_code != 200:
                console.warning(f"WxPusher notification failed: HTTP {response.status_code}")
                return
            result = response.json()
        except (requests.RequestException, ValueError, RecursionError):
            # Do not log raw exceptions, payloads or responses containing credentials.
            console.warning("WxPusher notification failed: request or response error")
            return

        # A successful request can still contain a rejected recipient.
        recipients = result.get("data") if isinstance(result, dict) else None
        if (
            not _accepted(result)
            or not isinstance(recipients, list)
            or len(recipients) != 1
            or not _accepted(recipients[0])
        ):
            console.warning("WxPusher notification was not confirmed for the recipient")
            return
        console.info("WxPusher notification accepted")
