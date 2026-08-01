from __future__ import annotations

import json
import urllib.error

import pytest

import urirun
from urirun import v2
from urirun_connector_baselinker import core


class FakeResponse:
    def __init__(self, payload: dict):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None

    def read(self) -> bytes:
        return json.dumps(self.payload).encode("utf-8")


def test_doctor_masks_secret(monkeypatch):
    monkeypatch.setenv("BASELINKER_API_TOKEN", "1-234567890abc")
    result = core.doctor()
    assert result["ok"] is True
    assert result["token_configured"] is True
    assert result["secret_value_visible"] is False
    assert "1-234567890abc" not in json.dumps(result)


def test_orders_calls_baselinker_with_header(monkeypatch):
    seen = {}

    def fake_urlopen(request, timeout):
        seen["timeout"] = timeout
        seen["token"] = request.headers["X-bltoken"]
        seen["body"] = request.data.decode()
        return FakeResponse({"status": "SUCCESS", "orders": [{"order_id": 123}]})

    monkeypatch.setenv("BASELINKER_API_TOKEN", "1-234567890abc")
    monkeypatch.setattr(core.urllib.request, "urlopen", fake_urlopen)
    result = core.orders(date_confirmed_from=100)
    assert result["ok"] is True
    assert result["count"] == 1
    assert seen["token"] == "1-234567890abc"
    assert "method=getOrders" in seen["body"]
    assert "date_confirmed_from" in seen["body"]


def test_missing_token_fails_cleanly(monkeypatch):
    monkeypatch.delenv("BASELINKER_API_TOKEN", raising=False)
    result = core.inventory_products(inventory_id=1)
    assert result["ok"] is False
    assert result["error"] == "baselinker_token_missing_or_invalid"


def test_api_error_is_returned_without_secret(monkeypatch):
    def fake_urlopen(_request, _timeout):
        return FakeResponse({"status": "ERROR", "error_code": "ERROR_AUTH_TOKEN", "error_message": "Invalid token"})

    monkeypatch.setenv("BASELINKER_API_TOKEN", "1-234567890abc")
    monkeypatch.setattr(core.urllib.request, "urlopen", fake_urlopen)
    result = core.api_request(method="getInventories", parameters={})
    assert result["ok"] is False
    assert result["error"] == "ERROR_AUTH_TOKEN"
    assert "1-234567890abc" not in json.dumps(result)


def test_timeout_error(monkeypatch):
    def fake_urlopen(_request, _timeout):
        raise TimeoutError()

    monkeypatch.setenv("BASELINKER_API_TOKEN", "1-234567890abc")
    monkeypatch.setattr(core.urllib.request, "urlopen", fake_urlopen)
    result = core.api_request(method="getInventories", parameters={})
    assert result["ok"] is False
    assert result["error"] == "baselinker_timeout"


def test_query_retries_rate_limit(monkeypatch):
    calls = {"count": 0}

    def fake_urlopen(_request, _timeout):
        calls["count"] += 1
        if calls["count"] == 1:
            raise urllib.error.HTTPError(core.BASE_URL, 429, "rate limit", {}, None)
        return FakeResponse({"status": "SUCCESS", "inventories": []})

    monkeypatch.setenv("BASELINKER_API_TOKEN", "1-234567890abc")
    monkeypatch.setattr(core.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(core.time, "sleep", lambda _seconds: None)
    result = core.api_request(method="getInventories", parameters={})
    assert result["ok"] is True
    assert calls["count"] == 2


def test_stock_update_is_dry_run_by_default(monkeypatch):
    monkeypatch.delenv("BASELINKER_APPLY", raising=False)
    result = core.stock_update(inventory_id=307, products={"2685": {"bl_206": 5}})
    assert result["ok"] is True
    assert result["dry_run"] is True
    assert result["planned"]["products"]["2685"]["bl_206"] == 5


def test_stock_update_requires_mutation_gate(monkeypatch):
    monkeypatch.setenv("BASELINKER_API_TOKEN", "1-234567890abc")
    monkeypatch.delenv("BASELINKER_APPLY", raising=False)
    result = core.stock_update(inventory_id=307, products={"2685": {"bl_206": 5}}, apply=True)
    assert result["ok"] is False
    assert result["error"] == "baselinker_mutations_disabled"


def test_bindings_and_manifest_are_serializable():
    bindings = core.urirun_bindings()
    assert "baselinker://host/orders/query/list" in bindings["bindings"]
    assert "baselinker://host/inventory/command/stock-update" in bindings["bindings"]
    json.dumps(bindings)
    manifest = core.connector_manifest()
    assert manifest["id"] == "baselinker"
    assert "baselinker://host/orders/query/list" in manifest["routes"]


def test_token_resolves_only_a_reference(monkeypatch):
    monkeypatch.setenv("BASELINKER_API_TOKEN", "1-234567890abc")
    monkeypatch.setenv("BASELINKER_API_TOKEN_REF", "getv://BASELINKER_API_TOKEN")
    assert core._secret("BASELINKER_API_TOKEN") == "1-234567890abc"
    monkeypatch.setenv("BASELINKER_API_TOKEN_REF", "literal-token")
    with pytest.raises(core.BaseLinkerError, match="baselinker_token_ref_invalid"):
        core._secret("BASELINKER_API_TOKEN")


def test_runtime_executes_doctor_from_compiled_registry(monkeypatch):
    monkeypatch.setenv("BASELINKER_API_TOKEN", "1-234567890abc")
    registry = urirun.compile_registry(json.loads(json.dumps(core.urirun_bindings())))
    env = v2.run(
        "baselinker://host/doctor/query/report",
        registry,
        payload={},
        mode="execute",
        policy=urirun.policy(allow=["baselinker://*"]),
    )
    assert env["ok"] is True
    data = urirun.result_data(env)
    assert data["ok"] is True
    assert data["connector"] == "baselinker"


@pytest.mark.parametrize("bad_method", ["deleteOrders", "updateInventoryProductsStock", "../getOrders"])
def test_generic_query_is_allowlisted(monkeypatch, bad_method):
    monkeypatch.setenv("BASELINKER_API_TOKEN", "1-234567890abc")
    result = core.api_request(method=bad_method, parameters={})
    assert result["ok"] is False
