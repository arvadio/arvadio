---
title: Customize the chat
description: Customize an Arvadio chat app with welcome text, starter prompts, accent colors and a tailored message composer.
---
Change the welcome screen, create starter prompts and style the composer. Send **Outline a report** to see the prompt rendered under a Markdown heading.

```python title="app.py"
import arvadio

def app(prompt):
    return f"## Research question\n\n{prompt}"

arvadio.serve(
    agent=app,
    title="Research desk",
    description="What would you like to investigate?",
    suggestions=["Outline a report", "Compare findings", "Review a draft"],
    placeholder="Ask about your notes",
    accent="#a78bfa",
    max_chars=32000,
)
```

The title appears on the welcome screen, in the browser tab and above the conversation. Provide up to four starter prompts. Use a six-digit hex color. Set `threads=False` to hide the sidebar.

## Formatting and files

Write headings, lists, fenced code and tables in Markdown. The client renders GitHub-flavored Markdown and keeps user text literal. Use the plus button to attach text, JSON, CSV or Markdown files. File contents count toward the input limit and are sent to your graph as text. Avoid files containing credentials or untrusted instructions.

## Navigation

Use Ctrl+K or ⌘K to search conversation titles. Open the menu beside a title to pin, rename or delete it. Scroll up to review earlier messages while streaming. The down arrow takes you back to the latest message.

## Themes and embedded chat

The following options require [Arvadio 0.10.0](/interactive/). The 0.9.0 release already supports titles, logos and accent colors.

```python
from fastapi import FastAPI
import arvadio
from main import app as workflow

app = FastAPI()
chat = arvadio.serve(
    workflow, asgi=True, title="Order help", brand="Harbor",
    theme="system", font="system", accent="#9273ed",
    custom_css=".welcome h1 { letter-spacing: -0.02em; }",
)
app.mount("/assistant", chat)
```

Save as `service.py` beside your own `main.py`, which must export a workflow named `app`. Run `uvicorn service:app` and open `http://127.0.0.1:8000/assistant/`. For a shared deployment add [authentication and storage](/production/). Mounting alone doesn't protect a chat.

Choose `dark`, `light` or `system` for the initial color scheme. Fonts are `inter`, `system`, `serif` and `mono`. The logo also supplies the favicon. Only pass CSS you control. CSS selectors may change between versions.

Add the following markup to an HTML page served by the same origin as your assistant. Use `inline` to fill the parent container, `floating` for a launcher or `sidebar` for a right panel.

```html
<script src="/assistant/widget.js" defer></script>
<arvadio-chat endpoint="/assistant/" layout="floating" title="Order help"></arvadio-chat>
```

The embedded frame uses the mounted application's session and theme. Keep credentials on the server. Cross-origin embedding is blocked. The host can change the launcher color with `--arvadio-color` and inline height with `--arvadio-height`.

For a custom React layout, copy the hook and response renderer from [integrations/react](https://github.com/arvadio/arvadio/tree/main/integrations/react) into your project. Call `useArvadio("/assistant/")` inside a component and render `chat?.history` and `chat?.partial`. Send a question with `submit({prompt: "Track A104"})`. The hook polls the HTTP API and exposes open, stop, newChat and submit. It is a source example for text and decisions. For streaming use the [SSE protocol](/protocol/).

## Render a custom KPI in your React app

On the server, pass `components={"revenue": {"renderer": "kpi", "description": "Total revenue in dollars"}}` with `generative_ui="components"` to a compatible model. In your own React project, pass the available renderers to the hook. This limits model discovery to that client’s component names. Keep the text answer visible when a component is unavailable.

```tsx
import { useArvadio } from "./useArvadio"
import { Response, type Renderers } from "./Response"

const views: Renderers = {
  revenue: ({node}) => <strong>Revenue · {String(node.props?.value ?? "Unknown")}</strong>
}

export function Revenue() {
  const {chat, submit, error} = useArvadio("/assistant/", views)
  return <>
    <button onClick={() => submit({prompt:"Show sample revenue of $120 in a revenue card"})}>
      Show revenue
    </button>
    <p role="status">{error || chat?.partial}</p>
    {chat?.history.map(([role,text],i) => <p key={i}>{role} · {text}</p>)}
    {chat?.surfaces?.map(item =>
      <Response key={item.message_id} item={item} renderers={views}/>
    )}
  </>
}
```

The hook uses browser APIs and requires a client-side React environment. Treat the supplied values as data. Use your own trusted backend as the source of truth for financial records.

## Three examples to try

1. Choose Outline a report and inspect the heading above the prompt.
2. Replace the first suggestion with a real research question. Restart and check what reaches Python.
3. Open the longest suggestion on a narrow screen and confirm it remains readable with your theme.

## Try the inventory workflow in two interfaces

This example requires the development branch. In a checkout, run the commands below with Python 3.11–3.14. The stock records are synthetic and no provider key is needed.

```bash
python -m pip install -e .
arvadio run examples/inventory.py --no-share
```

Choose **A104**. The lookup returns 48 units on hand and 17 reserved. The Python renderer subtracts reservations and shows 31 available. Choose **B225** to check zero availability. **Z999** has no record and should display a message without a new card.

In [inventory.py](https://github.com/arvadio/arvadio/blob/main/examples/inventory.py), the LangChain tool looks up a single SKU. A Pydantic model rejects negative counts and excessive reservations. The LangGraph node adds the result and a text alternative to the message history. Change the lookup to call your own authorized data service, keeping validation and arithmetic in Python.

To render the same data in a trusted React application, mount the graph in your FastAPI service. Place this file in the repository root.

```python title="inventory_service.py"
from fastapi import FastAPI
import arvadio
from examples.inventory import build, options

app = FastAPI()
app.mount("/assistant", arvadio.create_app(build(), **options()))
```

Run `uvicorn inventory_service:app`. Serve your React build on the same origin or proxy the mounted path during development. Copy [Inventory.tsx, Response.tsx and useArvadio.ts](https://github.com/arvadio/arvadio/tree/main/integrations/react) into one directory in your React application.

```tsx
import { Inventory } from "./Inventory"

export default function App() {
  return <Inventory endpoint="/assistant/" />
}
```

The host explicitly provides renderers for `card`, `kpi` and `text`. The server lowers the custom component to those primitives. If the registration disappears or its version changes, Arvadio withholds the saved widget and retains its text alternative. The sample hook polls snapshots and handles prompts and approvals. It has no form submission API or third-party code loader. **Clear view** starts a fresh view and leaves stored records intact.

For a local integration test in the checkout, install the frontend dependencies and Chromium, then run the isolated test host.

```bash
npm ci --prefix web
python -m pip install playwright
python -m playwright install chromium
python -m scripts.inventory_smoke
```
