import { fetchEventSource } from "@microsoft/fetch-event-source";
export type Config = {
  title: string;
  description?: string;
  threads: boolean;
  accent: string;
  placeholder: string;
  suggestions: string[];
  maxChars: number;
  personal: boolean;
  uploads: boolean;
  temporary: boolean;
};
export type Chat = {
  id: string;
  title: string;
  pinned: boolean;
  status: string;
};
export type Row = Chat & {
  execution: string;
  history: ["user" | "assistant", string][];
  partial: string;
  draft?: string;
  hint?: string;
  error?: string;
  error_code?: string;
  limited?: boolean;
  canContinue?: boolean;
  pending?: boolean;
  regenerate?: boolean;
  events: { label: string; status: string; type: string; details?: string[] }[];
  waiting: { id: string; value: unknown }[];
};
const invite = new URLSearchParams(location.hash.slice(1)).get("share");
if (invite) {
  sessionStorage.setItem("arvadioShare", invite);
  history.replaceState(null, "", location.pathname + location.search);
}
const share = sessionStorage.getItem("arvadioShare");
export const headers: Record<string, string> = {
  ...(share ? { "X-Arvadio-Share": share } : {}),
  "X-Arvadio": "1",
  "Content-Type": "application/json",
};
export async function api<T>(
  path: string,
  method = "GET",
  data?: unknown,
): Promise<T> {
  const r = await fetch("/api/" + path, {
    method,
    headers,
    body: JSON.stringify(data),
  });
  const json = await r.json().catch(() => {
    throw Error(
      "The server returned an unreadable reply. Check the server address and reload.",
    );
  });
  if (!r.ok)
    throw Error(
      typeof json.detail === "string"
        ? json.detail
        : "Check your input and try again.",
    );
  return json;
}
export function subscribe(
  id: string,
  execution: string,
  signal: AbortSignal,
  onText: (text: string) => void,
  onActivity: (events: Row["events"]) => void,
  onDone: () => void,
  onError: (s: string) => void,
) {
  let text = "",
    retries = 0,
    finished = false;
  return fetchEventSource(
    "/api/events?" + new URLSearchParams({ id, execution }),
    {
      headers,
      signal,
      openWhenHidden: true,
      async onopen(res) {
        if (!res.ok)
          throw Error("Reply unavailable. Reload your conversation.");
        text = "";
        onError("");
      },
      onmessage(event) {
        if (!event.data) return;
        const part = JSON.parse(event.data);
        if (part.events) {
          onActivity(part.events);
          return;
        }
        if (part.done) {
          finished = true;
          onDone();
          return;
        }
        text = part.replace ?? text + part.delta;
        onText(text);
      },
      onclose() {
        if (!finished) throw Error("Stream ended early");
      },
      onerror(err) {
        if (++retries > 4) throw err;
        onError("Connection interrupted. Reconnecting…");
        return 1200;
      },
    },
  ).catch(() =>
    onError("Connection lost. Refresh to recover the saved reply."),
  );
}

export function explain(e: unknown) {
  if (e instanceof TypeError)
    return "Can’t reach the app. Check that the server is running, then reload.";
  return e instanceof Error
    ? e.message
    : "The operation failed. Please try again.";
}
