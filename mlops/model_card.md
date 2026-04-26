# Model Card - Data Contracts + GE Runner

## Intended use
A producer-side gate that validates incoming batches against a versioned contract,
quantifies drift, and detects SLA breaches. Designed to live in front of the analytics
warehouse, not as a hard block on ingestion.

## Components
- Pandera-style schema contracts.
- Great-Expectations-compatible expectation runner (range, type, null, regex, set).
- PSI (numeric) + chi-square (categorical) drift quantification.
- SLA detector: freshness + completeness with traffic-light bands.

## Thresholds
| Metric | Warn | Alert |
|--------|------|-------|
| PSI | 0.10 | 0.25 |
| Chi-square p-value | < 0.01 | < 0.001 |
| Compliance % | < 99 | < 95 |
| Freshness | configurable per contract | breach if oldest <ts> < now - freshness_minutes |

## Limitations
- Synthetic-only data; not a benchmark against a real DW.
- Drift uses the **previous batch** as reference (not a rolling window).
- No automated routing yet - producer-team field surfaces in API only.

## Ownership
Asad - Dubai HR portfolio.
