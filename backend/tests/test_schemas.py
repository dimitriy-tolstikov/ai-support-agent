"""Pydantic-схемы запросов/ответов и structured output агента."""
import pytest
from pydantic import ValidationError

from app.schemas import (
    AgentReply,
    AgentSettingsIn,
    AgentTurnIn,
    CreateConversationIn,
    CreateMessageIn,
    WebhookOut,
)


def test_create_conversation_default_title():
    assert CreateConversationIn().title == "Новый диалог"
    assert CreateConversationIn(title="x").title == "x"


@pytest.mark.parametrize("content", ["", "x" * 4001])
def test_create_message_content_bounds(content):
    with pytest.raises(ValidationError):
        CreateMessageIn(content=content)


def test_create_message_ok():
    assert CreateMessageIn(content="привет").content == "привет"


@pytest.mark.parametrize("temperature", [-0.1, 2.1])
def test_agent_settings_temperature_range(temperature):
    with pytest.raises(ValidationError):
        AgentSettingsIn(temperature=temperature)


@pytest.mark.parametrize("temperature", [0.0, 0.7, 2.0])
def test_agent_settings_temperature_ok(temperature):
    assert AgentSettingsIn(temperature=temperature).temperature == temperature


def test_agent_settings_defaults():
    s = AgentSettingsIn()
    assert s.system_prompt is None and s.temperature == 0.7


def test_agent_settings_prompt_too_long():
    with pytest.raises(ValidationError):
        AgentSettingsIn(system_prompt="x" * 2001)


@pytest.mark.parametrize("sentiment", ["positive", "neutral", "negative"])
def test_agent_reply_valid(sentiment):
    r = AgentReply(answer="готово", resolved=True, sentiment=sentiment)
    assert r.sentiment == sentiment


def test_agent_reply_defaults_and_bad_sentiment():
    r = AgentReply(answer="ок")
    assert r.resolved is False and r.sentiment == "neutral"
    with pytest.raises(ValidationError):
        AgentReply(answer="ок", sentiment="angry")
    with pytest.raises(ValidationError):
        AgentReply.model_validate({"resolved": True})  # нет answer


def test_agent_turn_bounds():
    assert AgentTurnIn(conversation_id="c1", text="алло").text == "алло"
    with pytest.raises(ValidationError):
        AgentTurnIn(conversation_id="c1", text="")
    with pytest.raises(ValidationError):
        AgentTurnIn(conversation_id="c1", text="x" * 4001)


@pytest.mark.parametrize("status", ["accepted", "duplicate"])
def test_webhook_out(status):
    assert WebhookOut(status=status).status == status
