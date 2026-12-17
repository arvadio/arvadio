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
  const generation = useRef(0);
  const [selected, select] = useState<string>();
  const explain = (e: unknown) =>
    e instanceof Error
      ? e.message
      : "Check the connection and reopen this thread.";
  const request = useCallback(
    async <T>(route: string, data?: object, key?: string): Promise<T> => {
      const response = await fetch(path + "api/" + route, {
        method: data ? "POST" : "GET",
        headers: {
          ...(names
            ? { "X-Arvadio-UI": "1.0", "X-Arvadio-Components": names }
            : {}),
          ...(key ? { "Idempotency-Key": key } : {}),
          "X-Arvadio": "1",
          "Content-Type": "application/json",
        },
        body: JSON.stringify(data),
      });
      if (!response.ok) {
        const body = await response.json().catch(() => null);
        const detail =
          typeof body?.detail === "string"
            ? body.detail
            : "Check your session and reopen the thread.";
        throw Error(
          [
            response.status,
            body?.code,
            detail,
            ...(body?.issues || []).map(
              (v: { field: string; reason: string }) =>
                v.field + " " + v.reason,
            ),
          ]
            .filter(Boolean)
            .join(" · "),
        );
      }
      return response.json();
    },
    [path, names],
  );
  const open = useCallback(
    async (id: string) => {
      const token = ++generation.current;
      select(id);
      fail("");
      try {
        const next = await request<Conversation>(
          "chat?id=" + encodeURIComponent(id),
        );
        if (generation.current === token) set(next);
      } catch (e) {
        if (generation.current === token) fail(explain(e));
      }
    },
    [request],
  );
  useEffect(() => {
    if (chat?.status !== "running") return;
    const token = generation.current;
    let closed = false;
    let timer: number;
    const tick = async () => {
      try {
        const next = await request<Conversation>(
          "chat?id=" + encodeURIComponent(chat.id),
        );
        if (!closed && generation.current === token) {
          set(next);
          if (next.status === "running") timer = window.setTimeout(tick, 500);
        }
      } catch (e) {
        if (!closed && generation.current === token) fail(explain(e));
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
    const token = ++generation.current;
    pending.current = true;
    fail("");
    try {
      const id = chat?.id || (await request<{ id: string }>("chats", {})).id;
      if (token !== generation.current) return;
      select(id);
      const config = await request<{ idempotency: boolean }>("config");
      if (token !== generation.current) return;
      const key = config.idempotency
        ? Array.from(crypto.getRandomValues(new Uint32Array(4))).join("-")
        : undefined;
      await request(
        "run",
        { id, execution: chat?.execution || "", ...input },
        key,
      );
      if (token === generation.current) await open(id);
    } catch (e) {
      if (token === generation.current) fail(explain(e));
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
    reconnect: () => selected && open(selected),
    newChat: () => {
      generation.current++;
      select(undefined);
      fail("");
      set(undefined);
    },
  };
}
