# Postmortem: INC-101

Date: 2026-03-04. Duration: 47 minutes. Service: auth-service.

Cause: the TLS certificate on the token-signing endpoint expired. Token validation failed for every caller.

Impact: the API gateway and the payments service rejected all requests. Customers could not log in.

Follow-up: alert 30 days before any certificate expires.
