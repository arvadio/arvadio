import { Response, type Renderers } from "./Response";
import { useArvadio } from "./useArvadio";

const views: Renderers = {
  card: ({ node, children }) => (
    <section aria-label={String(node.props?.label)}>{children}</section>
  ),
  kpi: ({ node }) => (
    <strong>
      {String(node.props?.label)} · {String(node.props?.value)} units
    </strong>
  ),
  text: ({ node }) => <p>{String(node.props?.text)}</p>,
};

export function Inventory({ endpoint = "/assistant/" }: { endpoint?: string }) {
  const { chat, submit, error, reconnect, newChat } = useArvadio(
    endpoint,
    views,
  );
  return (
    <main>
      <h1>Stock desk</h1>
      <p>Read-only sample inventory</p>
      {["A104", "B225", "Z999"].map((sku) => (
        <button
          key={sku}
          disabled={chat?.status === "running"}
          onClick={() => submit({ prompt: sku })}
        >
          {sku}
        </button>
      ))}
      <button onClick={newChat}>Clear view</button>
      {error && (
        <div role="alert">
          {error}
          <button onClick={reconnect}>Check saved thread</button>
        </div>
      )}
      <div aria-live="polite">
        {chat?.history.map(([role, text], i) => (
          <article key={chat.id + i}>
            <p>
              {role} · {text}
            </p>
            {chat.surfaces
              ?.filter((item) => item.index === i)
              .map((item) => (
                <Response key={item.message_id} item={item} renderers={views} />
              ))}
          </article>
        ))}
        {chat?.status === "running" && (
          <p>{chat.partial || "Looking up stock…"}</p>
        )}
      </div>
    </main>
  );
}
