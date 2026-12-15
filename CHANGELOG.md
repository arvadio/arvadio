# Changelog

## 0.4.2

Keep browser startup logs out of the terminal, offer separate chats when a browser cannot access personal history, and explain common port, database and model errors.

## 0.4.1

Allow Rich 15 alongside Rich 13.9 and 14 so existing uv projects can install Claris without downgrading Rich.
## 0.4.0 — unreleased

Reuse attached saver connections for personal history, persist project launch settings, and add animated terminal panels, pinned chats, live search and custom starter prompts.

## 0.3.0

Dark chat layout, clipboard actions, private SQLite thread import, streaming node filters, desktop launch and a redesigned guide site.

## 0.2.0

Breaking change from 0.1.0. Replace the previous HTTP wrapper and static UI with a Streamlit script. Remove the module launcher and the old application class. Replace calls to app.run with a top-level claris.serve(agent=workflow) and launch the script with claris run. Adapt dictionary inputs using RunnableLambda.

New features include checkpoint-backed chat, timelines, approvals, partial output, replay controls, owner-scoped metadata, offline examples and searchable guides.
The claris distribution now supports async saver loops, custom graph schemas, opt-in checkpoint forks, paginated history and same-host SQLite execution locks.
