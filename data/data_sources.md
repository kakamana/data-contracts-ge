# Data Sources - #54

## Primary
| # | Source | URL | Use |
|---|--------|-----|-----|
| 1 | Synthetic generator | `src/data_contracts/data.py` | All five tables, reproducible |

## Reference / inspiration
| Source | URL |
|--------|-----|
| Great Expectations | https://greatexpectations.io |
| Pandera | https://pandera.readthedocs.io |
| Data Contracts (Chad Sanderson) | https://dataproducts.substack.com |
| PSI primer | https://en.wikipedia.org/wiki/Population_stability_index |

## Reproducing
```bash
python -m data_contracts.data
```
Outputs:
- `data/processed/customers.parquet`
- `data/processed/orders.parquet`
- `data/processed/products.parquet`
- `data/processed/events.parquet`
- `data/processed/payments.parquet`
