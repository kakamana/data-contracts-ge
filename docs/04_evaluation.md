# Evaluation Plan - Data Contracts + Great Expectations

## 1. Synthetic ground truth
The synthetic generator tags every drifted row with `_drift_flag = True`. We measure
the runner against this ground truth.

## 2. Primary scorecard
| Metric | Target |
|--------|--------|
| Drift recall (drifted rows flagged) | >= 0.95 |
| Drift precision (flagged rows that are truly drifted) | >= 0.90 |
| SLA breach detection lag | < 1 hr |
| False-pass rate at table level | < 1% |
| 100k-row validation latency | < 30 s |

## 3. Per-table breakdown
For each of `{customers, orders, products, events, payments}` report:
- expectations passed / total
- PSI per numeric column
- chi-square p-value per categorical column
- SLA freshness + completeness status

## 4. Robustness
- Reorder rows -> drift answers must be unchanged.
- Replicate batch -> PSI per column ~ 0.
- Inject 5% extra null on a `nullable=False` column -> contract violation flagged.

## 5. Deployment readiness checklist
- [ ] All 5 contracts saved to `models/contracts/`
- [ ] `/validate` returns `{pass, violations, sla_breach, drift_summary}`
- [ ] `/sla_dashboard` returns 7-day compliance + breach history
- [ ] Producer-team routing field present in every violation record
- [ ] Model card lists drift thresholds + SLA windows
