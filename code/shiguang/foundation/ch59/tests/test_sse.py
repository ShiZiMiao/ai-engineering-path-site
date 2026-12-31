"""SSE 解析的单元测试：多行 data、注释行、空行分帧。"""

from __future__ import annotations

import json

from api_client import _iter_sse_events


class FakeResponse:
    status_code = 200
    headers = {"Content-Type": "text/event-stream; charset=utf-8"}

    def iter_lines(self, decode_unicode: bool = True):
        yield "event: chunk"
        yield 'data: {"index": 1,'
        yield 'data:  "delta": "机械"}'
        yield ""
        yield ": keep-alive"
        yield 'data: {"index": 2, "delta": "键盘"}'
        yield ""
        yield "data: [DONE]"
        yield ""


def test_sse_multiline_data_and_comments() -> None:
    events = list(_iter_sse_events(FakeResponse()))
    assert len(events) == 3
    assert json.loads(events[0]) == {"index": 1, "delta": "机械"}
    assert json.loads(events[1]) == {"index": 2, "delta": "键盘"}
    assert events[2] == "[DONE]"
