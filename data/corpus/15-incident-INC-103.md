# Postmortem: INC-103

Date: 2026-05-09. Duration: 1 hour 10 minutes. Service: ledger-service.

Cause: the month-end batch exhausted the ledger's database connection pool.

Impact: payments-service and reporting-service timed out while the pool was exhausted.

Follow-up: give batch jobs a separate connection pool.
