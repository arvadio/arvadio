---
title: Deliver a client application
description: Plan client ownership, license obligations, branding, costs, maintenance, data portability and handover.
---
## Before the quote

Define the audience, permitted actions, identity provider, data region, retention, escalation owner and recovery objectives. Choose a separate deployment and storage volume for each unrelated customer. Check the [release gates](/production/) before promising capacity.

## Brand a pilot

Use the [0.10.1 package](/versions/). This example is private and works without external APIs.

```python title="app.py"
import arvadio

def welcome(text):
    return "Your support request is ready for review."

arvadio.serve(welcome, brand="Harbor", title="Harbor service desk",
              accent="#87c5ff", placeholder="Describe the request", share=False)
```

Run `arvadio run app.py --no-share`. Confirm the sidebar, title and accent. For a second site change the brand to Orchard and accent to `#90ddb0`. For a client-supplied image, host a local file such as `/brand.svg` on the same origin and set `logo="/brand.svg"`. For custom layouts and localization use the [headless API](/protocol/).

## License and attribution

The 0.9 line uses [Apache-2.0](https://github.com/arvadio/arvadio/blob/main/LICENSE). Redistribution and modification are permitted subject to license terms. Include the license and applicable notices, identify modified files and preserve relevant attribution. Review the [component inventory](https://github.com/arvadio/arvadio/blob/main/THIRD_PARTY_NOTICES.md) and model terms separately. Brand endorsement rights are separate. Do not assume retroactive terms for the 0.8.0 package. Seek legal review for contractual use.

## Estimate and hand over

1. Estimate monthly model cost from input and output token volumes multiplied by their respective price per million divided by one million. Add embedding, retrieval, tool, gateway, compute, backup and maintenance costs. Date the price table. Compare provider invoices with measured usage. Missing usage data means unknown cost.
2. Use client-owned accounts. Transfer source, lockfiles, notices, architecture, domains, environments and deployment instructions. Deliver secrets through an approved vault.
3. Rehearse [restore and rollback](/operations/), record agreed objectives and give the client the tests and open risks. Assign a patch owner. Community support includes no uptime agreement.
4. At exit export authorized conversations, application data and required audit records. Test a replacement UI against the graph independently. Revoke agency credentials, remove development tunnels and apply the agreed backup expiry schedule.

For recurring invoices, [export run usage](/protocol/#usage-export) before deletion and reconcile it against dated provider invoices. A shared customer dashboard needs an application-managed reporting service with separate administrative permissions.

## Three examples to try

1. Open the standalone client and send a short prompt to establish a baseline.
2. Load your embedded view and check that long answers fit a narrow container.
3. Open the page in a second browser profile. Confirm that private conversations stay separate before sharing the integration.
