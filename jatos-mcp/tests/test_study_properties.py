"""唯讀查詢單一 study 與其 batch 的設定。

openspec: mcp-interface "The settings of one study and its batches are readable without a download"。
"""
import json

import httpx
import pytest

from _fake_jatos import Resp
from jatos_mcp import server as srv

BASE = "http://127.0.0.1:9000"
UUID = "12345678-1234-1234-1234-123456789abc"
REDIRECT = "https://www.example.org/done?x=1&y=%20z"
BATCH_INPUT = {"list_targets": {"1": 15, "2": 0}, "note": "中文"}


def _batch(**over):
    b = {"id": 118, "uuid": "b-uuid", "title": "Default", "active": True, "maxActiveMembers": None,
         "maxTotalMembers": None, "maxTotalWorkers": 60, "comments": None,
         "allowedWorkerTypes": ["GeneralSingle", "MT"], "batchInput": BATCH_INPUT}
    b.update(over)
    return b


def _study(**over):
    s = {"id": 7, "uuid": UUID, "title": "形狀", "locked": False, "active": True,
         "endRedirectUrl": REDIRECT, "studyInput": {"seed": 3}, "components": [{"id": 1, "uuid": "c"}],
         "batches": [_batch(), _batch(id=119, title="Wave 2", active=False, batchInput=None,
                                      maxTotalWorkers=None, allowedWorkerTypes=[])],
         "members": [{"id": 1, "username": "private-account"}]}
    s.update(over)
    return s


@pytest.fixture
def server(monkeypatch):
    """只允許 GET；其餘方法一呼叫就失敗。`reply` 可替換成別的回應或例外。"""
    class S:
        log = []
        reply = None
    s = S()
    s.log = []
    s.reply = Resp(body={"apiVersion": "1.1.0", "data": _study()})

    def get(url, params=None, **k):
        s.log.append((url, params, k.get("headers", {})))
        if isinstance(s.reply, Exception):
            raise s.reply
        return s.reply

    def forbidden(*a, **k):
        raise AssertionError("唯讀工具發出了非 GET 請求")

    monkeypatch.setattr(httpx, "get", get)
    for m in ("post", "patch", "put", "delete"):
        monkeypatch.setattr(httpx, m, forbidden)
    return s


def _get(ref=UUID):
    return srv.get_jatos_study_properties(BASE, "tok", ref)


def test_study_settings_are_returned_unaltered(server):
    res = _get()
    assert res["ok"] is True
    assert res["study"] == {"id": 7, "uuid": UUID, "title": "形狀", "locked": False, "active": True,
                            "endRedirectUrl": REDIRECT, "studyInput": {"seed": 3}}
    assert res["missing_fields"] == []


def test_each_batch_reports_its_settings_and_every_worker_type_switch(server):
    res = _get()
    assert res["batch_count"] == 2
    assert res["batches"] == [
        {"id": 118, "title": "Default", "active": True, "is_default": True, "maxTotalWorkers": 60,
         "batchInput": BATCH_INPUT,
         "worker_types": {"PersonalSingle": False, "PersonalMultiple": False, "GeneralSingle": True,
                          "GeneralMultiple": False, "MT": True}},
        {"id": 119, "title": "Wave 2", "active": False, "is_default": False, "maxTotalWorkers": None,
         "batchInput": None,
         "worker_types": {"PersonalSingle": False, "PersonalMultiple": False, "GeneralSingle": False,
                          "GeneralMultiple": False, "MT": False}},
    ]


@pytest.mark.parametrize("ref", [UUID, "7", 7, f"  {UUID} "])
def test_one_get_that_names_the_study(server, ref):
    assert _get(ref)["ok"] is True
    assert [(u, p) for u, p, _ in server.log] == [
        (f"{BASE}/jatos/api/v1/studies/{str(ref).strip()}/properties", {"withBatchProperties": "true"})]


def test_account_members_are_not_passed_on(server):
    dumped = json.dumps(_get(), ensure_ascii=False)
    assert "members" not in dumped and "private-account" not in dumped


def test_a_field_the_server_did_not_send_is_named_and_null_is_not(server):
    batch = _batch(maxTotalWorkers=None)
    del batch["batchInput"], batch["allowedWorkerTypes"]
    study = _study(batches=[batch], studyInput=None)
    del study["endRedirectUrl"]
    server.reply = Resp(body={"data": study})
    res = _get()
    assert res["missing_fields"] == ["study.endRedirectUrl", "batches[0].batchInput",
                                     "batches[0].allowedWorkerTypes"]
    assert res["batches"][0]["worker_types"] is None


@pytest.mark.parametrize("ref", ["", "   ", "..", "7/../8", "7?x=1", "a b"])
def test_an_unusable_reference_is_refused_without_a_request(server, ref):
    res = _get(ref)
    assert res["ok"] is False and "study_uuid_or_id" in res["error"]
    assert server.log == []


def test_a_server_refusal_keeps_the_jatos_message(server):
    server.reply = Resp(404, body={"error": {"code": "NOT_FOUND", "message": "no such study"}})
    res = _get()
    assert res["ok"] is False
    assert "404" in res["error"] and "no such study" in res["error"]


def test_a_connection_failure_is_reported_not_raised(server):
    server.reply = httpx.ConnectError("refused")
    res = _get()
    assert res["ok"] is False and "refused" in res["error"]


@pytest.mark.parametrize("body", [{"data": []}, {"data": {"id": 7, "uuid": UUID}}, [], {"data": None}])
def test_an_unexpected_shape_is_an_error_not_an_empty_answer(server, body):
    server.reply = Resp(body=body)
    res = _get()
    assert res["ok"] is False and "batches" in res["error"]


def test_a_missing_credential_sends_no_request(server, monkeypatch):
    monkeypatch.delenv("JATOS_TOKEN", raising=False)
    monkeypatch.delenv("JATOS_CREDENTIALS_FILE", raising=False)
    res = srv.get_jatos_study_properties(BASE, study_uuid_or_id=UUID)
    assert res["ok"] is False and res["error"]
    assert server.log == []
