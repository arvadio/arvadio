---
title: "Sharing and privacy"
description: "Move a local demo onto a private network without exposing the developer\u2019s checkpoint history."
---
Move a local demo onto a private network without exposing the developer’s checkpoint history.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](/installation/). This example runs locally without a provider account.

```python title="app.py"
import arvadio

def lookup(order):
    status = {"A104": "Packed", "B225": "In transit"}
    return status.get(order.strip().upper(), "Order not found.")

arvadio.serve(lookup, history="browser", host="127.0.0.1")
```

```bash
arvadio run app.py --no-share
```

## Check the result

First verify **A104** locally. For a private LAN demo remove the explicit host and use `arvadio run app.py --host 0.0.0.0 --no-share`. Open the printed network address on another device, keeping any access fragment intact.

## How it works

Binding all interfaces makes the server reachable wherever routing and firewall rules permit. With browser history, separate clients receive separate conversation scopes. This does not enforce permissions on your application data. For a persistent graph keep its compiled saver and remove the personal `db=conn` history index. Existing personal threads stay private.

## If it fails

If startup reports personal database history, check for `history="local"` or `db`. For a temporary public tunnel use the [Cloudflare guide](/cli/#cloudflare). Anyone holding a live share link can use exposed tools. Test with synthetic data.

## Next steps

[Storage ownership](/persistence/) · [Authenticated deployment](/production/)
