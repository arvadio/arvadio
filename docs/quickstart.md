# Quickstart

Run `claris run examples/minimal.py`. Send “apples” followed by “pears”. The second reply should say “Turn 2”. Start a new chat, then select apples to return. Plain replies have a copy button. Tool workflows include expandable activity.

![A conversation with a copy action](assets/chat.png)

For your own script at the repository root, start with this cached graph factory.

```python
import claris
from examples.minimal import build

claris.serve(agent=build(), title="Notebook")
```

For a plain LangChain workflow, try this separate script.

```python
import claris
from langchain_core.runnables import RunnableLambda

claris.serve(agent=RunnableLambda(lambda text: text.upper()))
```

Save either as ui.py and run `claris run ui.py`. Use [configuration](configuration.md) to adjust streaming and history.
