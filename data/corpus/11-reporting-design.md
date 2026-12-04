# Reporting Design Notes

reporting-service depends on the ledger service, reading from its read replica. It also depends on auth-service to obtain service tokens.

Customer-requested reports are generated on demand, so large requests run directly against the ledger read replica.
