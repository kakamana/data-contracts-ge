# Feasibility Study - Data Contracts + Great Expectations

## 1. Data feasibility

Five synthetic tables produced by `src/data_contracts/data.py`:

| Table | Rows | Schema highlights | Drift injection |
|-------|------|-------------------|-----------------|
| `customers` | 25,000 | id, signup_date, country, tier, lifetime_value | tier vocabulary expansion at row 18k |
| `orders` | 30,000 | order_id, customer_id, ts, amount, currency, status | currency widens (USD only -> +AED, +EUR) at row 22k |
| `products` | 12,000 | sku, category, price, weight_g | category drop + new category at row 9k |
| `events` | 25,000 | event_id, ts, user_id, event_name, props_json | event_name regex breaks (~3% rows) |
| `payments` | 15,000 | payment_id, order_id, ts, amount, gateway, status | gateway null-rate spikes (~5% rows) at row 12k |

Total: **107,000 rows**, ~3% rows tagged as drift events.

## 2. Technical feasibility
- **Library shortlist**
  - Pandera-style schema contracts (we ship a minimal compatible class).
  - Great Expectations expectations (range, type, null, regex) - we wrap or call directly.
  - PSI for numeric drift; chi-square for categorical drift (scipy).
- **Compute:** 1 CPU, validation < 30 s per 100k rows.
- **Serving:** FastAPI; contracts loaded from `models/contracts.joblib`.

## 3. Economic feasibility
| Line item | Monthly cost |
|-----------|--------------|
| 1x small container | ~$8 |
| Storage | ~$1 |
| **Total** | **~$9 / mo** |

**Value:** one prevented bad-dashboard incident saves ~3 days of analyst rework + restored exec trust.

## 4. Operational feasibility
- Contract updates via PR; CI runs the suite on every change.
- SLA dashboard refreshed every 5 min.
- Slack/email routing per producer team (mock in this scaffold).

## 5. Ethical / legal feasibility
- Synthetic data only; no PII.
- Violation log retains row samples - retention policy 30 days.

## 6. Recommendation
**Go.** Lightweight, GE-compatible, plays well with existing producer-team workflows.
