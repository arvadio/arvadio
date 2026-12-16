# Adoption gates

| Profile | Owner | Evidence required before recommendation |
| --- | --- | --- |
| Local | SDK maintainer | Offline quickstart, no implicit sharing, runnable guide CI |
| Single customer | Application operator and SDK maintainer | Validated SSO, isolation, tested backups, restore objectives, durable approvals, budget limits, TLS and monitoring |
| Shared tenants | Service owner | Independent review, tenant-level billing and storage controls, identity revocation and sustained load tests |
| Distributed | Runtime maintainer | Validate the PostgreSQL queue on independent hosts, exercise rolling upgrades, prove retention and measure regional recovery |
| Regulated | Customer | Independent validation, human oversight, domain safeguards, contracts and legal review |

The PostgreSQL profile is available from source for staging. The supported deployment scope depends on the evidence above. No compliance or availability guarantee.
