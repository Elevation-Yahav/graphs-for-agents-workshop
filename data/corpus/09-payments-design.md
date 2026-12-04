# Payments Design Notes

A payment flows through three dependencies:

1. The payments service depends on the Auth service to verify the caller.
2. It depends on fraud-detection to score the payment.
3. It depends on the ledger to post the debit and credit.

If any of the three is unavailable, payments are rejected rather than queued.
