# Business Requirements - Data Contracts + Great Expectations

## 1. Problem Statement
Five upstream producer teams own five tables that feed every downstream model and dashboard in the company. They ship schema changes without warning, drop columns, widen types, miss SLAs, and let categorical vocabularies explode. The data platform learns about the breakage when an executive asks why the dashboard moved 30%. We need a **contract-first gate** that validates each batch against an explicit schema + value contract, quantifies drift, raises SLA breaches, and routes a violation to the right producer team.

## 2. Stakeholders
| Role | Interest | Success criterion |
|------|----------|-------------------|
| Platform engineer | Stop bad data at the gate | < 1% false-pass rate |
| Producer team lead | Know about a contract change | Slack alert with diff in < 5 min |
| Analytics consumer | Trust the dashboard | Daily compliance % visible |
| Data PM | Lower rework cost | SLA breach MTTR < 2 h |
| Compliance | Audit trail | Immutable violation log |

## 3. Business Objectives
1. Validate every incoming batch against a versioned contract per table.
2. Quantify drift (PSI for numeric, chi-square for categorical) batch-over-batch.
3. Detect SLA breaches (freshness + completeness) and surface them on a traffic-light dashboard.
4. Route every violation to the right producer team with the offending row sample.

## 4. KPIs
| KPI | Target | Baseline |
|-----|--------|----------|
| False-pass rate | < 1% | 12% |
| Drift detection lag | < 1 hr | 24 hr |
| SLA breach MTTR | < 2 hr | 8 hr |
| Producer-team coverage | 5 / 5 | 1 / 5 |
| Contract compliance % (rolling 7d) | > 98% | ~85% |

## 5. Scope
**In scope:** five tables (customers, orders, products, events, payments), contract definition + enforcement + drift + SLA. Synthetic data with reproducible drift events.
**Out of scope:** ingestion plumbing, downstream model retraining triggers, full Great Expectations YAML stores (the project is GE-*compatible* but ships a lightweight runner).

## 6. Constraints & Assumptions
- Contracts live in code (Python), not a separate UI.
- The runner must execute on CPU in a single container.
- Latency target: validate 100k-row batch in < 30 s.

## 7. Risks
| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Producer team disputes a violation | High | Medium | Ship the failing rows back with the alert |
| Contract drift on the *consumer* side | Medium | High | Versioned contracts; consumers pin a version |
| False alarms on legitimate seasonality | Medium | Medium | Configurable PSI threshold per column |
| GE upstream API changes | Low | Medium | Wrap GE in our own runner interface |
