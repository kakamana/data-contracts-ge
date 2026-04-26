# Methodology - Data Contracts + Great Expectations

Three concerns, one runner:
1. **Schema** - pandera-style contracts (column existence, dtype, nullability).
2. **Values** - GE-compatible expectations (range, type, regex, set membership).
3. **Drift** - PSI on numeric, chi-square on categorical.
Plus an SLA breach detector for freshness + completeness.

> Production stack uses Great Expectations + a contract registry. The notebook fallback uses
> a lightweight pandera-style class + a custom expectation runner so the demo runs in Dataiku
> with only pandas + scipy + numpy.

---

## 1. Contract definition

Every table has a `Contract` with three fields per column:

```python
Column(name="amount", dtype="float", nullable=False, range=(0, 100000), regex=None, allowed=None)
```

A contract is JSON-serializable. Versions are stored under `models/contracts/<table>__v<N>.json`.

## 2. Expectation runner

For each column we evaluate:

- `expect_column_to_exist`
- `expect_column_values_to_be_of_type`
- `expect_column_values_to_not_be_null` (configurable null %)
- `expect_column_values_to_be_between`
- `expect_column_values_to_match_regex`
- `expect_column_values_to_be_in_set`

Every check returns `(success, observed_value, sample_failures)`.

## 3. PSI (numeric drift)

For column $x$ with reference distribution $P$ and current distribution $Q$ over $K$ bins:

$$ \text{PSI} = \sum_{k=1}^{K} (P_k - Q_k) \cdot \ln \frac{P_k}{Q_k} $$

with Laplace smoothing $P_k \leftarrow \max(P_k, \epsilon)$ to avoid divide-by-zero.

Thresholds (industry standard):
- PSI < 0.1 - no significant change
- 0.1 <= PSI < 0.25 - **warn**
- PSI >= 0.25 - **alert**

## 4. Chi-square (categorical drift)

For categorical column $c$ with reference vector $O$ and current vector $E$:

$$ \chi^2 = \sum_{k} \frac{(O_k - E_k)^2}{E_k} $$

with $df = K - 1$. Reject equality if p-value < 0.01.

## 5. SLA breach detector

For each table we track:
- **Freshness** - max(ts) within last `freshness_minutes` (per contract).
- **Completeness** - row count within `[min_rows, max_rows]`.
- **Compliance %** - share of expectations that passed in the last 7 days.

A breach triggers a record in `models/sla_log.parquet` with `(ts, table, breach_type, severity)`.

## 6. Routing

Each contract carries `producer_team` metadata. A violation is routed to the right team
(mocked here as a key in the API response - in production this would be a Slack webhook).

## 7. References
- Great Expectations docs - https://docs.greatexpectations.io/
- Pandera - https://pandera.readthedocs.io/
- Karakoulas, *Empirical Validation of Population Stability Index*, 2011.
- Chi-square test of independence - any standard stats text.
