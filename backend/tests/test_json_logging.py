"""JsonFormatter: валидный JSON, extra-поля, несериализуемые значения не роняют."""
import json
import logging

from app.json_logging import JsonFormatter


def test_formatter_valid_json_and_nonserializable():
    record = logging.LogRecord(
        name="test.logger", level=logging.INFO, pathname=__file__, lineno=1,
        msg="hello %s", args=("world",), exc_info=None,
    )
    record.event = "tool_call"
    record.tool_name = "get_order_status"
    record.bad = object()  # несериализуем — default=str обязан спасти

    out = JsonFormatter().format(record)
    payload = json.loads(out)  # валидный JSON
    assert out.count("\n") == 0
    assert payload["level"] == "INFO"
    assert payload["logger"] == "test.logger"
    assert payload["msg"] == "hello world"
    assert payload["ts"]
    assert payload["event"] == "tool_call"
    assert payload["tool_name"] == "get_order_status"
    assert isinstance(payload["bad"], str)  # repr через default=str
