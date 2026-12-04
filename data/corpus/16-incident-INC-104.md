# Postmortem: INC-104

Date: 2026-07-22. Duration: 2 hours. Service: notifications-service.

Cause: the TLS certificate used for the SMS provider integration expired. SMS messages queued but were not delivered.

Impact: payment confirmation SMS messages were delayed by up to two hours.

Follow-up: add the SMS provider certificate to the expiry alerts created after INC-101.
