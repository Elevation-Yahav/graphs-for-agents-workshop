# Postmortem: INC-102

Date: 2026-04-18. Duration: 25 minutes. Service: payments-service.

Cause: a configuration change raised the retry limit and was deployed to all instances at once, without a canary. Retries created duplicate payment attempts.

Impact: about 300 duplicate payment attempts; all were reversed.

Follow-up: configuration changes must go through a canary stage.
