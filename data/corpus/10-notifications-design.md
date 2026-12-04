# Notifications Design Notes

notifications-service depends on payments-service: it consumes payment events and sends a confirmation for each completed payment. It has no other internal dependencies.
