import { fetchEventSource } from "@microsoft/fetch-event-source";
export type Config = {
  playground: {
    sidebar_width: number;
    chat_width: number;
    radius: number;
    spacing: number;
    new_chat: string;
    search: string;
    welcome: string;
    composer_note: string;
    locale: string;
    attachments: boolean;
    inspector: "left" | "right";
    favicon: string | null;
  };
  assets: Record<string, string>;
  theme: string;
  font: string;
  css?: string;
  logo: string;
  brand: string;
  protocol: number;
  idempotency: boolean;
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
  traceEnabled?: boolean;
  displayNotice?: string;
  surfaces?: import("./Interactive").Surface[];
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
  "X-Arvadio-UI": "1.0",
  ...("sandbox" in HTMLIFrameElement.prototype &&
  "srcdoc" in HTMLIFrameElement.prototype
    ? { "X-Arvadio-Sandbox": "motion-v1" }
    : {}),
  "Content-Type": "application/json",
};
export class UnknownAdmission extends Error {}
export async function api<T>(
  path: string,
  method = "GET",
  data?: unknown,
  key?: string,
): Promise<T> {
  const init = {
    method,
    headers: key
      ? {
          ...headers,
          "Idempotency-Key": key,
        }
      : headers,
    body: JSON.stringify(data),
  };
  const send = () => fetch("./api/" + path, init);
  const unknown = () =>
    new UnknownAdmission(
      "Submission status unknown. Check the saved thread before sending again.",
    );
  // The proxy may lose a response either side of admission. A keyed run
  // gets one retry with the original serialized body and key, never a new run.
  let r: Response;
  try {
    const first = await send().catch((err) => {
      if (key) return undefined;
      throw err;
    });
    if (!first || (key && path === "run" && first.status === 502)) {
      if (first?.body) await first.body.cancel();
      r = await send();
    } else {
      r = first;
    }
  } catch (err) {
    if (path === "run") throw unknown();
    throw err;
  }
  if (path === "run" && r.status >= 500) throw unknown();
  const json = await r.json().catch(() => {
    if (path === "run") throw unknown();
    throw Error(
      "The server returned an unreadable reply. Check the server address and reload.",
    );
  });
  if (!r.ok)
    throw Error(
      typeof json.detail === "string"
        ? [
            json.code,
            json.detail,
            ...(json.issues || []).map(
              (issue: { field: string; reason: string }) =>
                issue.field + " " + issue.reason,
            ),
          ]
            .filter(Boolean)
            .join(" · ")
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
  recover: () => void,
) {
  let text = "",
    retries = 0,
    finished = false;
  return fetchEventSource(
    "./api/events?" + new URLSearchParams({ id, execution }),
    {
      headers,
      signal,
      openWhenHidden: true,
      async onopen(res) {
        if (!res.ok)
          throw Error("Reply unavailable. Reload your conversation.");

        onError("");
      },
      onmessage(event) {
        if (!event.data) return;
        const part = JSON.parse(event.data);
        if (part.ui) return; // Apply the authorized snapshot at completion.
        if (part.events) {
          onActivity(part.events);
          if (!part.resync) return;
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
  ).catch(() => {
    if (!signal.aborted && !finished) recover();
  });
}

export function explain(e: unknown) {
  if (e instanceof TypeError)
    return "Can’t reach the app. Check that the server is running, then reload.";
  return e instanceof Error
    ? e.message
    : "The operation failed. Please try again.";
}
