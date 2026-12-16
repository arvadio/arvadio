import { useEffect, useState, useCallback, useRef } from "react";
import type { Renderers, Surface } from "./Response";
export type Conversation = {
  surfaces?: Surface[];
  id: string;
  execution: string;
  status: string;
  history: [string, string][];
  partial: string;
  hint?: string;
  waiting: { id: string; value: unknown }[];
};
export function useArvadio(
  endpoint = "/assistant/",
  renderers: Renderers = {},
) {
  const [chat, set] = useState<Conversation>(),
    [error, fail] = useState("");
  const base = new URL(endpoint, location.origin);
  if (
    base.origin !== location.origin ||
    !base.pathname.endsWith("/") ||
    base.search ||
    base.hash
  )
    throw Error("Use a same-origin mount ending in /.");
  const path = base.pathname;
  const names = Object.keys(renderers).sort().join(",");
  const pending = useRef(false);
  const request = useCallback(
    async <T>(route: string, data?: object): Promise<T> => {
      const response = await fetch(path + "api/" + route, {
        method: data ? "POST" : "GET",
        headers: {
          ...(names
            ? { "X-Arvadio-UI": "1.0", "X-Arvadio-Components": names }
            : {}),
          "X-Arvadio": "1",
          "Content-Type": "application/json",
        },
        body: JSON.stringify(data),
      });
      if (!response.ok)
        throw Error("Arvadio request failed (" + response.status + ")");
      return response.json();
    },
    [path, names],
  );
  const open = useCallback(
    async (id: string) => {
      set(await request<Conversation>("chat?id=" + encodeURIComponent(id)));
    },
    [request],
  );
  useEffect(() => {
    if (chat?.status !== "running") return;
    let closed = false;
    let timer: number;
    const tick = async () => {
      try {
        const next = await request<Conversation>(
          "chat?id=" + encodeURIComponent(chat.id),
        );
        if (!closed) {
          set(next);
          if (next.status === "running") timer = window.setTimeout(tick, 500);
        }
      } catch {
        if (!closed) fail("Reconnect to see the final response.");
      }
    };
    void tick();
    return () => {
      closed = true;
      clearTimeout(timer);
    };
  }, [chat?.id, chat?.execution, chat?.status, request]);
  async function submit(
    input: { prompt: string } | { answers: Record<string, unknown> },
  ) {
    if (pending.current || chat?.status === "running") return;
    pending.current = true;
    fail("");
    try {
      const id = chat?.id || (await request<{ id: string }>("chats", {})).id;
      await request("run", { id, execution: chat?.execution || "", ...input });
      await open(id);
    } catch {
      fail("Could not submit. Check your session and reload the thread.");
    } finally {
      pending.current = false;
    }
  }
  return {
    chat,
    error,
    open,
    submit,
    stop: () =>
      chat && request("stop", { id: chat.id, execution: chat.execution }),
    newChat: () => set(undefined),
  };
}
