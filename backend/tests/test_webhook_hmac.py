"""HMAC-подпись webhook: валидная / невалидная / отсутствующая (без БД).

_verify_signature — чистая проверка до обращения к пулу БД, поэтому
валидный случай тестируется напрямую, а HTTP-401 — через TestClient
(невалидная подпись отклоняется раньше, чем эндпоинт дойдёт до БД).
"""
import hashlib
import hmac
import json

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.api.webhooks import _verify_signature


def sign(body: bytes, secret: str | None = None) -> str:
    return "sha256=" + hmac.new(
        (secret or settings.webhook_secret).encode(), body, hashlib.sha256
    ).hexdigest()


BODY = json.dumps({"event_id": "evt-1", "type": "crm.ping"}).encode()


def test_valid_signature_passes():
    _verify_signature(BODY, sign(BODY))  # не должна бросать


@pytest.mark.parametrize("signature", [None, "", "sha256=deadbeef", sign(b"other body"), sign(BODY, "wrong-secret"), sign(BODY).removeprefix("sha256=")])
def test_invalid_or_missing_signature_rejected(signature):
    with pytest.raises(HTTPException) as ei:
        _verify_signature(BODY, signature)
    assert ei.value.status_code == 401


@pytest.fixture(scope="module")
def client():
    # Без `with TestClient(...)` lifespan не запускается: пул БД не нужен.
    return TestClient(app, raise_server_exceptions=False)


def test_webhook_http_missing_signature_401(client):
    r = client.post("/api/v1/webhooks/crm", content=BODY)
    assert r.status_code == 401


def test_webhook_http_bad_signature_401(client):
    r = client.post("/api/v1/webhooks/crm", content=BODY, headers={"X-Signature": "sha256=0" * 8})
    assert r.status_code == 401


def test_healthz_without_db(client):
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}
