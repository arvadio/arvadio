# Configuration

Pass the agent first. All other options are keyword-only. Keep the same configuration across reruns. Restart the process after changing app-wide options.

| Option and type | Default | Use |
|---|---|---|
| agent · graph, runnable or callable | required | A compiled MessagesState graph or a function accepting text |
| db · saver, connection, "auto" or None | None | Discover prior personal history on a private launch. See [database setup](sqlite.md). |
| suggestions · list[str] or None | None | Up to four prompt buttons with at most 120 characters each. Clicking submits the prompt. |
| title · str | Claris | Nonempty page title such as Notebook |
| description · str or None | None | Welcome copy such as Enter a draft |
| stream · bool | True | False hides incremental text |
| stream_nodes · list[str] or None | None | Restrict live tokens to named graph nodes such as chat |
| threads · bool | True | False hides the sidebar |
| title_model · model or None | None | Separate invoke-capable title generator |
| agent_names · dict[str, str] or None | None | Map editor to Copy editor, up to 100 characters each |
| show_tool_details · bool | False | True requires a redactor |
| redact · callable or None | None | Transform each tool detail string into safe display text |
| storage · string, path or None | None | Use .claris/index.db for SQLite or .claris/index.json for a small atomic JSON index |
| debug · bool | False | True exposes error class and stack frame names to viewers |
| max_chars · int | 16000 | Maximum input length per text box |
| max_active · int | 3 | Concurrent jobs per owner |
| requests_per_minute · int | 30 | Submissions including resumes per owner per rolling minute |
| allow_regenerate · bool | False | Opt in for pure runnables or repeatable final graph nodes |
| max_workers · int | 32 | Maximum active jobs across owners per manager |
| async_loop · event loop or None | None | Running background loop that owns the graph’s async resources |
| input_mapper · callable or None | None | Map a prompt string to a graph state dictionary |
| history_mapper · callable or None | None | Map graph values to ordered pairs of role and display text |

Limits must be positive integers. Use trusted storage paths. Reset browser access only after reading [deployment](deployment.md).

```python
from main import app
import claris

claris.serve(agent=app, agent_names={"editor": "Copy editor"},
             show_tool_details=True, redact=lambda value: "[private]")
```
