# Postmortem: INC-106

Date: 2026-10-27. Duration: 40 minutes. Service: reporting-service.

Cause: unbounded customer report queries exhausted the connection pool to the ledger read replica.

Impact: daily finance reports were late and on-demand reports failed.

Follow-up: cap report query size and add a dedicated pool for reporting.
