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
