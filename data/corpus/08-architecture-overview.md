# Fernway Architecture Overview

Fernway is a small digital bank. External traffic enters through one path:

The customer portal depends on the API gateway for every request. The gateway depends on the auth svc to validate tokens before forwarding anything.

Internal services talk to each other directly over the service mesh and do not go through the gateway.
