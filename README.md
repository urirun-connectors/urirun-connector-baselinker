# urirun-connector-baselinker

BaseLinker connector for quick marketplace operations pilots in `urirun`.

It exposes BaseLinker order and inventory operations as auditable URI routes:

| URI | Type | Purpose |
| --- | --- | --- |
| `baselinker://host/doctor/query/report` | query | Check token shape, timeout and mutation gates without revealing secrets. |
| `baselinker://host/orders/query/list` | query | Download confirmed or filtered orders for ERP/WMS handoff checks. |
| `baselinker://host/inventory/query/products` | query | List catalog products by inventory, SKU, EAN or name. |
| `baselinker://host/inventory/query/stock` | query | Read inventory stock for selected products. |
| `baselinker://host/inventory/command/stock-update` | command | Plan or apply stock updates. Dry-run by default. |
| `baselinker://host/inventory/command/prices-update` | command | Plan or apply price updates. Dry-run by default. |
| `baselinker://host/api/query/request` | query | Call an allowlisted read-only BaseLinker API method. |

## Business case`n`nSee `docs/BUSINESS_CASE.md` for the business and technical justification used before further connector development.`n`n## Why this connector

BaseLinker publishes a JSON API for information exchange with external systems. Requests are sent as POST calls to `https://api.baselinker.com/connector.php`, with `method` and JSON `parameters`; the recommended authentication mechanism is the `X-BLToken` header. BaseLinker documents a 100 requests/minute API limit.

Useful pilot methods include `getOrders`, `getInventoryProductsList`, `getInventoryProductsStock`, `updateInventoryProductsStock` and `updateInventoryProductsPrices`.

Sources:

- https://api.baselinker.com/
- https://api.baselinker.com/?method=getOrders
- https://api.baselinker.com/index.php?method=getInventoryProductsList

## Configuration

```powershell
$env:BASELINKER_API_TOKEN = "1-..."
$env:BASELINKER_TIMEOUT_SECONDS = "15"
```

Mutating routes require all three:

```powershell
$env:AUTONOMY_MUTATIONS_ENABLED = "1"
$env:BASELINKER_APPLY = "1"
# and payload apply=true
```

You may also set `BASELINKER_API_TOKEN_FILE` to read the token from a file.

## Examples

```powershell
urirun run 'baselinker://host/doctor/query/report' --payload '{}' --execute --allow 'baselinker://*'

urirun run 'baselinker://host/orders/query/list' `
  --payload '{"date_confirmed_from": 1721000000}' `
  --execute --allow 'baselinker://*'

urirun run 'baselinker://host/inventory/command/stock-update' `
  --payload '{"inventory_id":307,"products":{"2685":{"bl_206":5}}}' `
  --execute --allow 'baselinker://*'
```

The last example is a dry-run unless `apply=true` is present and mutation gates are enabled.

## Commercial pilot

A small pilot can compare BaseLinker orders and catalog stock against an ERP/WMS export, flag mismatches, and produce a dry-run stock correction plan. Live writes should be enabled only after the customer provides a test account or written approval for a narrow product set.

## Development

```powershell
python -m pip install -e .[test]
python -m pytest -q
urirun-connector-baselinker manifest
```

