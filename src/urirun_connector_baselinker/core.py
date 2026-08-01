from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

import urirun

from . import _urirun_compat

CONNECTOR_ID = "baselinker"
BASE_URL = "https://api.baselinker.com/connector.php"
TOKEN_RE = re.compile(r"^[A-Za-z0-9._:-]{12,}$")
METHOD_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{1,80}$")
QUERY_METHODS = {
    "getOrders",
    "getJournalList",
    "getOrderStatusList",
    "getInventories",
    "getInventoryProductsList",
    "getInventoryProductsData",
    "getInventoryProductsStock",
    "getInventoryProductsPrices",
    "getInventoryWarehouses",
    "getInventoryPriceGroups",
    "getCourierPackagesStatusHistory",
    "getOrderReturns",
}
MUTATION_METHODS = {
    "updateInventoryProductsStock",
    "updateInventoryProductsPrices",
    "setOrderFields",
    "setOrderProductFields",
    "setOrderStatus",
}
_TOKEN_REF = "getv://BASELINKER_API_TOKEN"

BL = _urirun_compat.connector(CONNECTOR_ID, scheme="baselinker")


class BaseLinkerError(RuntimeError):
    def __init__(self, code: str, message: str = "") -> None:
        super().__init__(code)
        self.code = code
        self.message = message or code


def _secret(name: str) -> str:
    reference = os.getenv(f"{name}_REF", _TOKEN_REF).strip()
    if not reference.startswith(("getv://", "secret://", "{getv:", "{secret:")):
        raise BaseLinkerError("baselinker_token_ref_invalid")
    try:
        return urirun.resolve_secret(
            reference,
            secret_allow=os.getenv("URIRUN_SECRET_ALLOW", _TOKEN_REF),
        )
    except KeyError:
        return ""
    except PermissionError as error:
        raise BaseLinkerError("baselinker_token_ref_denied") from error


def _token() -> str:
    token = _secret("BASELINKER_API_TOKEN")
    if not TOKEN_RE.fullmatch(token):
        raise BaseLinkerError("baselinker_token_missing_or_invalid")
    return token


def _timeout() -> float:
    try:
        return max(1.0, min(float(os.getenv("BASELINKER_TIMEOUT_SECONDS", "15")), 60.0))
    except ValueError:
        return 15.0


def _mutations_enabled() -> bool:
    return os.getenv("AUTONOMY_MUTATIONS_ENABLED") == "1" and os.getenv("BASELINKER_APPLY") == "1"


def _request(method: str, parameters: dict[str, Any] | None = None, *, mutate: bool = False) -> dict[str, Any]:
    if not METHOD_RE.fullmatch(method):
        raise BaseLinkerError("baselinker_method_invalid")
    if mutate and method not in MUTATION_METHODS:
        raise BaseLinkerError("baselinker_mutation_method_not_allowlisted")
    if not mutate and method not in QUERY_METHODS:
        raise BaseLinkerError("baselinker_query_method_not_allowlisted")

    fields = {
        "method": method,
        "parameters": json.dumps(parameters or {}, separators=(",", ":"), ensure_ascii=False),
    }
    data = urllib.parse.urlencode(fields).encode("utf-8")
    request = urllib.request.Request(
        BASE_URL,
        data=data,
        method="POST",
        headers={
            "X-BLToken": _token(),
            "Accept": "application/json",
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "urirun-connector-baselinker/0.1.0",
        },
    )
    attempts = 1 if mutate else 3
    last_error: BaseLinkerError | None = None
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(request, _timeout()) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            if error.code in {429, 500, 502, 503, 504} and attempt + 1 < attempts:
                time.sleep(0.25 * (attempt + 1))
                continue
            raise BaseLinkerError(f"baselinker_http_{error.code}") from error
        except TimeoutError as error:
            raise BaseLinkerError("baselinker_timeout") from error
        except Exception as error:
            raise BaseLinkerError("baselinker_transport_error", str(error)) from error

        if payload.get("status") == "ERROR":
            raise BaseLinkerError(str(payload.get("error_code") or "baselinker_api_error"), str(payload.get("error_message") or ""))
        return payload
    raise last_error or BaseLinkerError("baselinker_request_failed")


def _fail(error: BaseLinkerError) -> dict[str, Any]:
    return urirun.fail(error.code, message=error.message, connector=CONNECTOR_ID)


@BL.handler("doctor/query/report", isolated=True, meta={"label": "BaseLinker connector readiness"})
def doctor() -> dict[str, Any]:
    token = _secret("BASELINKER_API_TOKEN")
    return urirun.ok(
        connector=CONNECTOR_ID,
        token_configured=bool(token),
        token_shape_valid=bool(TOKEN_RE.fullmatch(token)),
        mutations_enabled=_mutations_enabled(),
        timeout_seconds=_timeout(),
        secret_value_visible=False,
        live_ready=bool(TOKEN_RE.fullmatch(token)),
    )


@BL.handler("orders/query/list", isolated=True, meta={"label": "List BaseLinker orders"})
def orders(date_confirmed_from: int = 0, date_from: int = 0, get_unconfirmed_orders: bool = False, status_id: int = 0) -> dict[str, Any]:
    params: dict[str, Any] = {"get_unconfirmed_orders": bool(get_unconfirmed_orders)}
    if date_confirmed_from:
        params["date_confirmed_from"] = int(date_confirmed_from)
    if date_from:
        params["date_from"] = int(date_from)
    if status_id:
        params["status_id"] = int(status_id)
    try:
        payload = _request("getOrders", params)
        return urirun.ok(connector=CONNECTOR_ID, method="getOrders", count=len(payload.get("orders", [])), response=payload)
    except BaseLinkerError as error:
        return _fail(error)


@BL.handler("inventory/query/products", isolated=True, meta={"label": "List BaseLinker inventory products"})
def inventory_products(inventory_id: int = 0, page: int = 1, filter_sku: str = "", filter_ean: str = "", filter_name: str = "") -> dict[str, Any]:
    if inventory_id <= 0:
        return urirun.fail("baselinker_inventory_id_required", connector=CONNECTOR_ID)
    params: dict[str, Any] = {"inventory_id": int(inventory_id), "page": max(1, int(page))}
    for key, value in {"filter_sku": filter_sku, "filter_ean": filter_ean, "filter_name": filter_name}.items():
        if value:
            params[key] = value
    try:
        payload = _request("getInventoryProductsList", params)
        return urirun.ok(connector=CONNECTOR_ID, method="getInventoryProductsList", count=len(payload.get("products", {})), response=payload)
    except BaseLinkerError as error:
        return _fail(error)


@BL.handler("inventory/query/stock", isolated=True, meta={"label": "Read BaseLinker inventory stock"})
def inventory_stock(inventory_id: int = 0, products: list[int] | None = None) -> dict[str, Any]:
    if inventory_id <= 0:
        return urirun.fail("baselinker_inventory_id_required", connector=CONNECTOR_ID)
    params: dict[str, Any] = {"inventory_id": int(inventory_id)}
    if products:
        params["products"] = [int(item) for item in products]
    try:
        payload = _request("getInventoryProductsStock", params)
        return urirun.ok(connector=CONNECTOR_ID, method="getInventoryProductsStock", response=payload)
    except BaseLinkerError as error:
        return _fail(error)


@BL.handler("inventory/command/stock-update", isolated=True, meta={"label": "Update BaseLinker inventory stock"})
def stock_update(inventory_id: int = 0, products: dict[str, Any] | None = None, apply: bool = False) -> dict[str, Any]:
    if inventory_id <= 0:
        return urirun.fail("baselinker_inventory_id_required", connector=CONNECTOR_ID)
    if not isinstance(products, dict) or not products:
        return urirun.fail("baselinker_products_required", connector=CONNECTOR_ID)
    params = {"inventory_id": int(inventory_id), "products": products}
    if not apply:
        return urirun.ok(connector=CONNECTOR_ID, dry_run=True, method="updateInventoryProductsStock", planned=params)
    if not _mutations_enabled():
        return urirun.fail("baselinker_mutations_disabled", connector=CONNECTOR_ID)
    try:
        payload = _request("updateInventoryProductsStock", params, mutate=True)
        return urirun.ok(connector=CONNECTOR_ID, dry_run=False, method="updateInventoryProductsStock", response=payload)
    except BaseLinkerError as error:
        return _fail(error)


@BL.handler("inventory/command/prices-update", isolated=True, meta={"label": "Update BaseLinker inventory prices"})
def prices_update(inventory_id: int = 0, products: dict[str, Any] | None = None, apply: bool = False) -> dict[str, Any]:
    if inventory_id <= 0:
        return urirun.fail("baselinker_inventory_id_required", connector=CONNECTOR_ID)
    if not isinstance(products, dict) or not products:
        return urirun.fail("baselinker_products_required", connector=CONNECTOR_ID)
    params = {"inventory_id": int(inventory_id), "products": products}
    if not apply:
        return urirun.ok(connector=CONNECTOR_ID, dry_run=True, method="updateInventoryProductsPrices", planned=params)
    if not _mutations_enabled():
        return urirun.fail("baselinker_mutations_disabled", connector=CONNECTOR_ID)
    try:
        payload = _request("updateInventoryProductsPrices", params, mutate=True)
        return urirun.ok(connector=CONNECTOR_ID, dry_run=False, method="updateInventoryProductsPrices", response=payload)
    except BaseLinkerError as error:
        return _fail(error)


@BL.handler("api/query/request", isolated=True, meta={"label": "Call allowlisted read-only BaseLinker API method"})
def api_request(method: str = "", parameters: dict[str, Any] | None = None) -> dict[str, Any]:
    try:
        payload = _request(method, parameters or {}, mutate=False)
        return urirun.ok(connector=CONNECTOR_ID, method=method, response=payload)
    except BaseLinkerError as error:
        return _fail(error)


def urirun_bindings() -> dict[str, Any]:
    return BL.bindings()


def connector_manifest() -> dict[str, Any]:
    return BL.manifest(_urirun_compat.load_manifest(__package__))


def main(argv: list[str] | None = None) -> int:
    return BL.cli(argv, manifest_prose=_urirun_compat.load_manifest(__package__))


if __name__ == "__main__":
    raise SystemExit(main())
