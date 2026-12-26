---
title: Interactive component reference
description: Understand every Arvadio UI type, model tool arguments, client rendering, editable fields, formulas, charts, media, actions and validation limits.
---
Arvadio renders a validated tree of data. The model selects a tool and proposes values. Python checks the tree. The React client chooses a built-in renderer. Your app supplies any business operations.

## Start with one model

Install a [provider integration](/providers/) and select a tool-capable model in CHAT_MODEL. A direct chat model needs one UI setting.

```python title="app.py"
from os import environ
from langchain.chat_models import init_chat_model
import arvadio

model = init_chat_model(environ["CHAT_MODEL"])
arvadio.serve(model, generative_ui="components", suggestions=[
    "Create a loan calculator for $100,000 at 5% over 15 years",
    "Chart orders for Mon 12, Tue 18, Wed 15",
    "Make a form with a required project name",
])
```

Run `arvadio run app.py`. The suggestions are prompts, so the model may choose text. For a deterministic chart, run [Pulse](https://github.com/arvadio/arvadio/blob/main/examples/conversations/pulse.py) from the [example ZIP](/conversations.zip). For a graph, wrap the model before compilation and return the full AIMessage as shown in [the graph guide](/first-graph/#interactive-tools).

## What the model sees

The client advertises a protocol version and supported components. The server intersects them with configured assets, mode and policy. In components mode a direct model uses a local English intent filter to decide when to offer UI tools. A graph wrapper binds inside a served invocation. A plain text-only client cannot request controls. In full mode, a compatible isolated client can also use the motion and [custom app tools](/interactive/#custom-apps).

The following examples are arguments to render_ui. Arvadio **0.11.1** fills in an omitted root schema_version with 1.0. In the published **0.10.1** release include `"schema_version": "1.0"` inside spec. Explicit incompatible versions fail validation. Persisted events and manually submitted state still require the protocol version.

```json
{"spec":{"id":"mortgage","type":"loan_calculator","props":{"principal":100000,"annual_interest_percent":5,"tenure_years":15,"currency":"USD"}}}
```

The client creates editable keys mortgage_amount, mortgage_rate and mortgage_years. It recalculates payments locally. A zero rate divides principal by the number of months. The example excludes taxes, fees and insurance.

## Containers and actions

| Type | How to use it | What happens |
| --- | --- | --- |
| `row` | Place related KPIs in children | Groups items horizontally where space permits |
| `column` | Put a chart above its data | Preserves the vertical order of children |
| `grid` | Provide repeated cards | Arranges children in a responsive grid |
| `card` | Combine a heading and a few fields | Visually groups a single topic |
| `tabs` | Give each child a distinct label | Switches the visible section locally |
| `form` | Set root props.action to submit | Groups editable children and requests confirmation |
| `button` | Use as the root with action submit | Exposes the confirmation action without a separate field layout |

Only the root can declare an action. A display tool is not a business tool. A confirmed form supplies data for a new turn. Your workflow must validate the proposed operation and check permissions before acting.

```json
{"spec":{"id":"brief","type":"form","props":{"label":"Project brief","action":"submit"},"children":[{"id":"project","type":"input","props":{"label":"Project name","required":true}},{"id":"due","type":"date","props":{"label":"Target date"}}]}}
```

## Inputs and local calculations

| Type | Key properties | Example and behavior |
| --- | --- | --- |
| `number` | value, min, max, step | Enter a quantity. Values outside the bounds fail validation. |
| `slider` | Same numeric properties | Drag an annual rate. Use a positive step. |
| `select` | options and value | Supply up to 40 choices. A selected string must appear in options. |
| `checkbox` | Boolean value | Use its ID in another component's visible_if property. |
| `input` | String value | Collect a short answer. Mark required for submission checks. |
| `date` | ISO date string | Use 2026-06-15. The server parses nonempty dates. |
| `document` | String value | Edit a longer draft. Saved text belongs to the component state. |
| `loan_calculator` | principal, annual_interest_percent, tenure_years, currency | Defaults to 100000, 5, 10 and USD. Use a positive principal, 0–100 percent and 1–100 years. |
| `kpi` | value, unit or expression | Show one result with a label and optional unit. |
| `math` | expression | Evaluate a numeric expression using the same calculation path as a KPI. |

Expressions use postfix order. The following multiplies hours by 75. Changing 8 to 10 moves the result from 600 to 750 without a model round trip.

```json
{"spec":{"id":"estimate","type":"column","children":[{"id":"hours","type":"slider","props":{"label":"Hours","value":8,"min":1,"max":40}},{"id":"cost","type":"kpi","props":{"label":"Estimate","unit":"USD","expression":["hours",75,"multiply"]}}]}}
```

Each token pushes a number, reads a numeric field or consumes operands. Binary operations are add, subtract, multiply, divide, power, min and max. Unary operations are sqrt, sin and cos. Exactly one value must remain. Identifiers must be unique and cannot shadow operators. Use bind to reference an existing field. An unknown binding fails validation.

## Charts and structured content

| Type | Data contract | Rendering |
| --- | --- | --- |
| `chart` | Nonempty data, xKey and numeric yKey | Use bar, line, area, scatter, pie, histogram, heatmap or candlestick. |
| `table` | Array of records | Search rows, sort a column or inspect the data behind a chart. At most 24 distinct column names. |
| `map` | Each record needs numeric lat and lon | Plots coordinates and displays a table. Latitude must be within 90 degrees and longitude within 180. |
| `timeline` | Ordered data records | Each row becomes a list item with values in record order. |
| `diagram` | Ordered data records | Displays a sequence of labeled steps. Supply data instead of diagram source code. |
| `heading` | text or label | Renders a section heading. |
| `text` | text or label | Displays regular text. |
| `product` | text or label | Displays product copy. Compose a card with other controls for richer details. |
| `code` | text | Displays preformatted code without executing it. |

```json
{"spec":{"id":"orders","type":"chart","props":{"label":"Daily orders","kind":"area","xKey":"day","yKey":"count","data":[{"day":"Mon","count":12},{"day":"Tue","count":18},{"day":"Wed","count":15}]}}}
```

A histogram groups numeric observations. Heatmaps additionally require numeric intensity. Candlesticks need low, high and open with both open and the closing y value inside that range. Use numbers such as 1200 instead of formatted strings like "$1,200". Inspect [Plot.tsx](https://github.com/arvadio/arvadio/blob/main/web/src/Plot.tsx) for axis and series construction.

## Media and motion

Configure `assets={"manual": "/docs/manual.pdf"}` in serve and make that same-origin route available to your client. Registration maps names to URLs. It does not copy files. Use the identifier in props.asset. A model cannot register its own URL.

| Type | Source | Behavior |
| --- | --- | --- |
| `image` | PNG, JPG or WebP asset | Lazy-loaded image with label as alternative text |
| `audio` | MP3 or WAV asset | Native playback controls |
| `video` | MP4 asset | Video player |
| `pdf` | PDF asset | Opens a registered document. For user uploads use [file_mapper](/langchain/uploads/). |
| `custom_app` | create_custom_app in full mode | Root only. Nonempty label and html. [Preview lifecycle and limits](/interactive/#custom-apps). |
| `motion_app` | create_mini_app tool in full mode | Animates a point along 2–60 coordinate pairs from 0 to 100, over more than 0.2 and at most 15 seconds. No generated scripts. |

## From validation to persistence

1. [model.py](https://github.com/arvadio/arvadio/blob/main/src/arvadio/_ui/model.py) takes one display call and builds a root. Keep IDs stable. Names start with a letter and contain at most 48 letters, digits, underscores or hyphens.
2. [schema.py](https://github.com/arvadio/arvadio/blob/main/src/arvadio/_ui/schema.py) rejects unknown properties and non-finite numbers. Limits include 32,768 serialized bytes, 48 nodes, root depth zero through depth five, 16 children per parent, 48 editable fields and 300 data rows per node.
3. The worker associates the validated tree with a message index and revision zero. [Interactive.tsx](https://github.com/arvadio/arvadio/blob/main/web/src/Interactive.tsx) dispatches each node to its renderer. Editing a field changes local state first.
4. PUT /api/ui carries message_id, component_id, revision, schema_version and payload. The server checks ownership and policy, parses the tree again, validates up to 12,000 serialized state bytes and increments revision. A stale revision gives 409. Reload before reapplying your edit.
5. A confirmed submit uses POST /api/run and a request key. The server verifies the action before constructing a new prompt beginning with Submitted form. This differs from resuming a LangGraph interrupt, which uses a pending interrupt ID.

If a widget becomes text, follow [the diagnostic walkthrough](/diagnostics/). For transport integrations see the [component schema](/ui-component-v1.json), [state schema](/ui-state-v1.json) and [action schema](/ui-action-v1.json).
