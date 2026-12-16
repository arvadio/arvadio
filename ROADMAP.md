# Adoption gates

| Profile | Owner | Evidence required before recommendation |
| --- | --- | --- |
| Local | SDK maintainer | Offline quickstart, no implicit sharing, runnable guide CI |
| Single customer | Application operator and SDK maintainer | Validated SSO, isolation, tested backups, restore objectives, durable approvals, budget limits, TLS and monitoring |
| Shared tenants | Service owner | Independent review, tenant-level billing and storage controls, identity revocation and sustained load tests |
| Distributed | Runtime maintainer | External coordinator with fencing, durable queue, cancellation, retention and failover tests on independent hosts |
| Regulated | Customer | Independent validation, human oversight, domain safeguards, contracts and legal review |

The current target is controlled single-host pilots. No compliance or availability guarantee. Next milestones are provider usage reconciliation, external storage adapters, multi-host workers and versioned component contracts. Kubernetes packaging and autoscaling follow demonstrated distributed reliability. Arvadio does not replace model providers or business authorization.
