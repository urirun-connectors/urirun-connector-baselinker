# Examples

## Readiness

```bash
urirun run 'baselinker://host/doctor/query/report' --payload '{}' --execute --allow 'baselinker://*'
```

## Recent confirmed orders

```bash
urirun run 'baselinker://host/orders/query/list' \
  --payload '{"date_confirmed_from":1721000000,"get_unconfirmed_orders":false}' \
  --execute --allow 'baselinker://*'
```

## Dry-run stock correction

```bash
urirun run 'baselinker://host/inventory/command/stock-update' \
  --payload '{"inventory_id":307,"products":{"2685":{"bl_206":5}}}' \
  --execute --allow 'baselinker://*'
```
