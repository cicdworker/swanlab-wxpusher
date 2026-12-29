"""Mock the callback's HTTP transport. No real SPT required."""

import unittest
from unittest.mock import patch

from swanlab_wxpusher import WxPusherCallback


@patch("swanlab_wxpusher.console")
@patch("swanlab_wxpusher.requests.post")
class CallbackTests(unittest.TestCase):
    def test_states(self, post, console):
        post.return_value.status_code = 200
        post.return_value.json.return_value = {"code": 1000, "data": [{"code": 1000}]}
        callback = WxPusherCallback("SPT_example")
        for state, error, content in (
            ("success", None, "SwanLab 实验已完成。"),
            ("crashed", "private path", "SwanLab 实验异常结束。"),
            ("aborted", "private traceback", "SwanLab 实验已中止。"),
        ):
            with self.subTest(state=state):
                post.reset_mock()
                console.reset_mock()
                callback._send_notification(state, error)
                post.assert_called_once_with(
                    "https://wxpusher.zjiecode.com/api/send/message/simple-push",
                    json={"spt": "SPT_example", "contentType": 1, "content": content},
                    timeout=10,
                    allow_redirects=False,
                )
                console.info.assert_called_once()
                console.warning.assert_not_called()

    def test_recipient_rejected(self, post, console):
        post.return_value.status_code = 200
        post.return_value.json.return_value = {"code": 1000, "data": [{"code": 1001, "msg": "SPT_example"}]}
        WxPusherCallback("SPT_example")._send_notification("success", None)
        console.info.assert_not_called()
        console.warning.assert_called_once()
        self.assertNotIn("SPT_example", str(console.mock_calls))

    def test_invalid_token(self, post, console):
        with self.assertRaises(ValueError):
            WxPusherCallback("")
        post.assert_not_called()
