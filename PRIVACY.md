# Where your chat data goes

When you use an Arvadio app, the person or organization running that app controls its storage and connected services. Ask the operator of that instance about access, export and deletion. Never post a private conversation in a GitHub issue.

| Location | What may be stored |
| --- | --- |
| Browser | A local sidebar identity cookie, selected conversation and temporary sharing invitation in session storage. |
| Arvadio storage | Titles, timestamps, messages or checkpoint references, partial output, run IDs, recent stream events, usage and optional tool activity. |
| Your workflow | Graph checkpoints, uploaded content, retrieval indexes and any records created by tools. |
| Connected services | Prompts and other data sent by your application to models, embedding providers, monitoring services or tools. A development tunnel routes traffic through Cloudflare. |

## Before you connect real data

Start with `--no-share` and sample records. A browser cookie alone does not verify a person's identity. Use [authenticated deployment](https://arvadio.github.io/production/) for shared apps. Protect stored files, logs, backups and checkpoint databases. Arvadio has no default analytics exporter. Review tracing settings in model SDKs and in your own code.

Uploads are decoded in memory. A mapper can still send passages to a provider, save a copy or add them to a vector index. Tell users which services receive their files and how long those services retain them.

## When someone deletes a chat

Export any records you need before deletion. The SQLite metadata store removes the conversation and its run and replay records. Use the production `purge` hook for external checkpoints, vectors and objects. Make deletion safe to retry. Apply a separate retention policy to logs, backups and legally required transaction records. After a restore, reapply deletion records before serving traffic.

[History guide](https://arvadio.github.io/chat-history/) · [Backup and recovery](https://arvadio.github.io/operations/)
