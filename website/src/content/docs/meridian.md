---
title: Build a finance dashboard with LangGraph
description: Run an offline Python chat dashboard with an interactive revenue chart, a searchable table and two calculators. Then connect your own LangChain model.
---
Start with a question a finance team might ask at year end. Which month had the highest sales, and how much did revenue grow? Meridian uses twelve fixed records. You can check every result without buying model credits.

## Start with three rows

Install `pip install arvadio` or `uv add arvadio`. Save this file in your project.

```python title="app.py"
import arvadio

sales = {"Oct": 36600, "Nov": 38300, "Dec": 42800}

def lookup(message: str) -> str:
    month = message.strip().title()
    if month not in sales:
        return "Choose Oct, Nov or Dec."
    return f"{month} revenue was ${sales[month]:,}."

arvadio.serve(lookup, title="Meridian", suggestions=list(sales))
```

Run `arvadio run app.py` or `uv run arvadio run app.py`. Enter `dec` to see $42,800. Enter `Mar` to exercise the missing-data path. Returning zero for a missing record would understate revenue. This function answers with text only.

## Move from lookup to exploration

[Download Meridian](/meridian.zip), extract both Python files into the same folder and stop the previous server with Ctrl+C. From that folder run `arvadio run graph_ui.py` or `uv run arvadio run graph_ui.py`. Use Arvadio 0.11.1 or later.

![Meridian showing monthly revenue and filtering the table to December](/meridian.gif)

| Choose | Try this | Check the result |
| --- | --- | --- |
| Show revenue trends | Filter the table to Dec | The single row shows 42,800. Compare November at 38,300. The increase is 4,500 divided by 38,300, or 11.7%. |
| Loan calculator | Double the term while keeping principal and rate fixed | At a positive interest rate, monthly payments fall and total interest rises. |
| Investment calculator | Enter 1,000 and move the annual rate from 0% to 5% | Ten annual compounding periods turn 1,000 into about 1,629 before taxes and fees. |

## Follow one message through the code

1. In `graph_ui.py`, the suggestion sends its label to the chat node. LangGraph stores the conversation in memory until you stop the process.
2. In `interactive.py`, the demo model chooses a fixed example. Search for `values =` to find the monthly records. If you edit them, update the fixed summary and totals too.
3. The node returns the entire assistant message. The browser receives the validated controls. Filtering a row changes your view locally without another model request.

## Use your own model

If your project already exports a tool-capable chat model as `llm`, replace the demo model import and initialization in `graph_ui.py` with these lines.

```python
from models import llm

model = arvadio.ui(llm)
```

The model now needs a source for the numbers. For a practice run, send “Chart monthly revenue for Oct 36600, Nov 38300, Dec 42800.” For company data, have an authorized [lookup tool](/langchain/tools/) select the rows before the display node. Compute financial totals in Python and compare the output with those totals. A model can miscopy a figure.

If you see text instead of a chart, open Activity and check [UI01](/errors/#ui01). For the underlying message format see [interactive tools](/first-graph/#interactive-tools).
