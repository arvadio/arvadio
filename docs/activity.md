# Agent and tool activity

Run `claris run examples/tools.py` and submit a sentence. Expand the timeline to see the editor, the word count tool and a progress message. The team example runs two branches in parallel. Parent labels show the callback hierarchy when available. Explicit agent_names distinguish agents from ordinary nodes.

Automatic callbacks report start and completion or failure. A plain function has no internal progress unless you send it. Inside a graph node, call get_stream_writer from langgraph.config and send a dictionary with type set to status and a public message. For a runnable, use dispatch_custom_event with the name claris_status and a string.

Keep all status messages and node names safe for display. Tool arguments and results are hidden by default. For inspection, supply a redact function returning only approved text and enable show_tool_details. Never send secrets or reasoning as chat content. The Thinking label indicates a running worker.
