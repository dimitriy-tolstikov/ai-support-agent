"""Чистые функции без БД и без LLM-ключа: mock-маршрутизация, AnswerExtractor,
EventBus, TOOL_SCHEMAS, execute_tool для неизвестного инструмента."""
import asyncio
import json

import pytest

from app.llm.client import _mock_stream
from app.llm.pipeline import AnswerExtractor
from app.llm.tools import TOOL_SCHEMAS, execute_tool
from app.queue import MAX_ATTEMPTS, _handlers, register
from app.sse import EventBus


async def collect(messages, tools=None):
    return [ev async for ev in _mock_stream(messages, tools)]


def run(coro):
    return asyncio.run(coro)


# --- mock-LLM маршрутизация -------------------------------------------------

def test_mock_routes_order_number_to_tool():
    events = run(collect([{"role": "user", "content": "где мой заказ 1001?"}], tools=TOOL_SCHEMAS))
    kind, calls = events[0]
    assert kind == "tool_calls"
    assert calls[0]["name"] == "get_order_status"
    assert calls[0]["arguments"] == {"order_id": "1001"}


def test_mock_without_tools_no_tool_call():
    events = run(collect([{"role": "user", "content": "где мой заказ 1001?"}], tools=None))
    assert all(k == "content" or k == "usage" for k, _ in events)


def test_mock_ticket_keywords_route_to_ticket():
    for text in ["создайте тикет", "жалоба на доставку", "пожаловаться на доставку"]:
        events = run(collect([{"role": "user", "content": text}], tools=TOOL_SCHEMAS))
        assert events[0][0] == "tool_calls", text
        assert events[0][1][0]["name"] == "create_support_ticket"


def test_mock_plain_text_returns_structured_answer_and_usage():
    events = run(collect([{"role": "user", "content": "привет"}], tools=TOOL_SCHEMAS))
    text = "".join(d for k, d in events if k == "content")
    payload = json.loads(text)
    assert payload["answer"] and payload["resolved"] is False
    usage = [d for k, d in events if k == "usage"][0]
    assert usage["total_tokens"] == usage["prompt_tokens"] + usage["completion_tokens"]


def test_mock_after_found_order_tool_result():
    tool_result = json.dumps({"found": True, "order_id": "1001", "status": "shipped", "total": 100, "carrier": "СДЭК"})
    events = run(collect([{"role": "tool", "content": tool_result}], tools=TOOL_SCHEMAS))
    text = "".join(d for k, d in events if k == "content")
    assert "1001" in json.loads(text)["answer"]


def test_mock_after_missing_order_tool_result():
    tool_result = json.dumps({"found": False, "order_id": "9999"})
    events = run(collect([{"role": "tool", "content": tool_result}], tools=TOOL_SCHEMAS))
    text = "".join(d for k, d in events if k == "content")
    assert "9999" in json.loads(text)["answer"]


# --- AnswerExtractor --------------------------------------------------------

def feed_all(chunks):
    ex = AnswerExtractor()
    return ex, "".join(ex.feed(c) for c in chunks)


def test_extractor_single_chunk():
    _, out = feed_all(['{"answer": "hello", "resolved": true}'])
    assert out == "hello"


def test_extractor_char_by_char_escapes_and_unicode():
    raw = '{"answer": "a\\nb \\u043F\\t\\"q\\"", "sentiment": "neutral"}'
    _, out = feed_all(list(raw))
    assert out == 'a\nb п\t"q"'


def test_extractor_incomplete_escape_waits():
    ex = AnswerExtractor()
    assert ex.feed('{"answer": "x\\') == "x"
    assert ex.feed('n"}') == "\n"
    assert ex.done


def test_extractor_no_answer_yet():
    ex = AnswerExtractor()
    assert ex.feed('{"res') == "" and not ex.done


# --- TOOL_SCHEMAS / execute_tool -------------------------------------------

def test_tool_schemas_shape():
    names = {t["function"]["name"] for t in TOOL_SCHEMAS}
    assert names == {"get_order_status", "create_support_ticket"}
    for t in TOOL_SCHEMAS:
        required = t["function"]["parameters"]["required"]
        assert required and all(r in t["function"]["parameters"]["properties"] for r in required)


def test_execute_unknown_tool():
    result = run(execute_tool(None, "conv-1", "no_such_tool", {}))
    assert json.loads(result) == {"error": "unknown tool no_such_tool"}


# --- EventBus (SSE pub/sub) -------------------------------------------------

def test_event_bus_pubsub_and_unsubscribe():
    async def scenario():
        bus = EventBus()
        async with bus.subscribe("c1") as q1, bus.subscribe("c1") as q2, bus.subscribe("c2") as q3:
            bus.publish("c1", {"type": "token", "text": "hi"})
            bus.publish("unknown", {"type": "token"})
            assert await asyncio.wait_for(q1.get(), 1) == {"type": "token", "text": "hi"}
            assert await asyncio.wait_for(q2.get(), 1) == {"type": "token", "text": "hi"}
            assert q3.empty()
        # после выхода из контекста подписка снята — публикация не падает и не копится
        bus.publish("c1", {"type": "done"})
        assert bus._subs.get("c1", set()) == set()
    run(scenario())


# --- queue registry --------------------------------------------------------

def test_queue_registry_and_max_attempts():
    assert MAX_ATTEMPTS == 3

    async def handler(payload):  # noqa: ANN001 - заглушка
        return None

    register("test_noop", handler)
    try:
        assert _handlers["test_noop"] is handler
    finally:
        _handlers.pop("test_noop", None)
