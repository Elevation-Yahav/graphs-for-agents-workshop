# Postmortem: INC-105

Date: 2026-09-02. Duration: 18 minutes. Service: api-gateway.

Cause: new rate-limit rules were pushed to every gateway node at once, without a canary. The rules blocked legitimate traffic.

Impact: the customer portal could not load for most users.

Follow-up: rate-limit rules now ship through the same canary stage as code.
