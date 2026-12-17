# SSH activity review

Synthetic demonstration

**1 of 4 windows flagged** against 240 baseline windows.

| Window | Failed | Successful | Sources | Model result |
|---:|---:|---:|---:|---|
| 1 | 2 | 10 | 3 | Typical |
| 2 | 1 | 12 | 4 | Typical |
| 3 | 80 | 0 | 35 | Review |
| 4 | 2 | 11 | 3 | Typical |

## Analyst follow-up

Compare flagged windows with maintenance schedules and approved access records.

Isolation Forest uses a 10% baseline contamination setting. An unusual window alone cannot establish compromise. Typical windows may still contain incidents.
