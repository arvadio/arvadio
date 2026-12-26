import {
  Component,
  createContext,
  lazy,
  Suspense,
  useContext,
  useId,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { useAuiState } from "@assistant-ui/react";
import { api, type Row, type Config } from "./api";
import { compareCells, compute, loan, type Values } from "./calculations";
const Plot = lazy(() => import("./Plot"));
type RecordRow = Record<string, string | number | boolean>;
type Props = {
  html?: string;
  source?: { points: number[][]; seconds: number };
  label?: string;
  text?: string;
  value?: string | number | boolean;
  required?: boolean;
  options?: string[];
  min?: number;
  max?: number;
  step?: number;
  visible_if?: string;
  bind?: string;
  expression?: (string | number)[];
  data?: RecordRow[];
  xKey?: string;
  yKey?: string;
  kind?: string;
  currency?: string;
  principal?: number;
  annual_interest_percent?: number;
  tenure_years?: number;
  action?: string;
  unit?: string;
  asset?: string;
};
type Node = { id: string; type: string; props?: Props; children?: Node[] };
export type Surface = {
  message_id: string;
  index: number;
  spec: Node & { schema_version: string };
  revision: number;
  state: Values;
  types: Record<string, string>;
};
type Context = {
  row?: Row;
  config: Config;
  id: string;
  busy: boolean;
  run: (data: object) => Promise<void>;
};
export const ResponseContext = createContext<Context | null>(null);
class Boundary extends Component<{ children: ReactNode }, { error: boolean }> {
  state = { error: false };
  static getDerivedStateFromError() {
    return { error: true };
  }
  render() {
    return this.state.error ? (
      <p role="alert">Unable to display this interactive result.</p>
    ) : (
      this.props.children
    );
  }
}
export function Interactive() {
  const ctx = useContext(ResponseContext);
  const id = useAuiState((s) => s.message.id);
  const item = ctx?.row?.surfaces?.find((a) => id === ctx.id + "-" + a.index);
  if (!item || !ctx || item.spec.schema_version !== "1.0") return null;
  return (
    <Boundary key={item.message_id}>
      <Suspense fallback="Loading result…">
        <Panel item={item} ctx={ctx} />
      </Suspense>
    </Boundary>
  );
}
function Table({ data }: { data: RecordRow[] }) {
  const [filter, setFilter] = useState(""),
    [sort, setSort] = useState(""),
    [reverse, flip] = useState(false);
  const keys = Array.from(new Set(data.flatMap((row) => Object.keys(row))));
  const rows = data.filter((r) =>
    Object.values(r).join(" ").toLowerCase().includes(filter.toLowerCase()),
  );
  if (!data.length || !keys.length)
    return <p role="status">No records to display.</p>;
  if (sort)
    rows.sort((a, b) =>
      compareCells(
        Object.hasOwn(a, sort) ? a[sort] : null,
        Object.hasOwn(b, sort) ? b[sort] : null,
        reverse,
        document.documentElement.lang,
      ),
    );
  return (
    <>
      <input
        type="search"
        placeholder="Filter rows"
        aria-label="Filter rows"
        value={filter}
        onChange={(e) => setFilter(e.target.value)}
      />
      {!rows.length && (
        <p role="status">
          No matching rows. Clear the filter to see all records.
        </p>
      )}
      <div className="grid-scroll">
        <table>
          <thead>
            <tr>
              {keys.map((k) => (
                <th
                  key={k}
                  aria-sort={
                    sort !== k ? "none" : reverse ? "descending" : "ascending"
                  }
                >
                  <button
                    type="button"
                    onClick={() => {
                      flip(sort === k && !reverse);
                      setSort(k);
                    }}
                  >
                    {k} <span aria-hidden="true">{sort === k ? (reverse ? "↓" : "↑") : "↕"}</span>
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={i}>
                {keys.map((k) => (
                  <td key={k}>{Object.hasOwn(r, k) ? String(r[k]) : "—"}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <a
        download="rows.json"
        href={
          "data:application/json;charset=utf-8," +
          encodeURIComponent(JSON.stringify(rows))
        }
      >
        Download {rows.length} rows
      </a>
    </>
  );
}
function Tabs({
  children,
  labels,
}: {
  children: ReactNode[];
  labels: string[];
}) {
  const id = useId();
  const [tab, set] = useState(0);
  return (
    <>
      <div role="tablist" aria-label="Views">
        {children.map((_, i) => (
          <button
            type="button"
            key={i}
            role="tab"
            id={id + "-tab" + i}
            aria-controls={id + "-panel" + i}
            aria-selected={tab === i}
            tabIndex={tab === i ? 0 : -1}
            onKeyDown={(e) => {
              const count = children.length;
              const next = (
                {
                  Home: 0,
                  End: count - 1,
                  ArrowLeft: (i + count - 1) % count,
                  ArrowRight: (i + 1) % count,
                } as Record<string, number>
              )[e.key];
              if (next === undefined) return;
              e.preventDefault();
              set(next);
              document.getElementById(id + "-tab" + next)?.focus();
            }}
            onClick={() => set(i)}
          >
            {labels[i]}
          </button>
        ))}
      </div>
      {children.map((child, i) => (
        <div
          key={i}
          hidden={tab !== i}
          role="tabpanel"
          id={id + "-panel" + i}
          aria-labelledby={id + "-tab" + i}
          tabIndex={0}
        >
          {tab === i && child}
        </div>
      ))}
    </>
  );
}
function CustomApp({ label, html }: { label: string; html: string }) {
  const [running, setRunning] = useState(false);
  const [expanded, setExpanded] = useState(false);
  const [revision, setRevision] = useState(0);
  const sent = useRef<HTMLIFrameElement | null>(null);
  const frameRef = useRef<HTMLIFrameElement>(null);
  const [draft, edit] = useState(html);
  const [error, report] = useState("");
  const [notice, notify] = useState("");
  const invalid =
    !draft.trim() ||
    draft.length > 30000 ||
    new TextEncoder().encode(draft).length > 32768;
  function update(value: string) {
    setRunning(false);
    report("");
    notify("");
    edit(value);
  }
  function download() {
    const url = URL.createObjectURL(
      new Blob([draft], { type: "text/plain;charset=utf-8" }),
    );
    const link = document.createElement("a");
    link.href = url;
    link.download = "arvadio-preview.html.txt";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  useEffect(() => {
    if (!running) return;
    function receive(event: MessageEvent) {
      const frame = frameRef.current;
      const data = event.data;
      if (
        !frame ||
        event.source !== frame.contentWindow ||
        event.origin !== "null" ||
        data?.type !== "arvadio.preview.error.v1" ||
        !Number.isInteger(data.line) ||
        data.line < 0 ||
        data.line > 30000
      )
        return;
      report(
        "Preview script failed" +
          (data.line ? " on line " + data.line : "") +
          ". Stop the preview and check the script or reset the source.",
      );
    }
    window.addEventListener("message", receive);
    return () => window.removeEventListener("message", receive);
  }, [running]);
  const button = "rounded-full border px-3 py-1.5 text-sm hover:opacity-80";
  return (
    <section className="my-3 overflow-hidden rounded-2xl border">
      <div className="space-y-3 p-4">
        <strong>{label}</strong>
        <p className="text-sm opacity-80">
          Generated code runs in an isolated frame. Review it first. Never enter
          passwords or private data.
        </p>
        <details>
          <summary className="cursor-pointer text-sm">View source</summary>
          <p>
            Edits stay in this tab. Editing stops the preview. Reloading
            restores the original.
          </p>
          <textarea
            aria-label="Preview source"
            className="font-mono text-xs"
            rows={12}
            spellCheck={false}
            value={draft}
            onChange={(e) => update(e.target.value)}
          />
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={async () => {
                try {
                  await navigator.clipboard.writeText(draft);
                  notify("Source copied");
                } catch {
                  notify("Select the source and copy it manually.");
                }
              }}
            >
              Copy source
            </button>
            <button type="button" onClick={download}>
              Download text
            </button>
            <button
              type="button"
              disabled={draft === html}
              onClick={() => update(html)}
            >
              Reset source
            </button>
          </div>
          <small role="status">{notice}</small>
        </details>
        <div className="flex flex-wrap gap-2">
          {invalid && (
            <p role="alert">
              Enter source within 30,000 characters and 32 KiB.
            </p>
          )}
          {error && <p role="alert">{error}</p>}
          <button
            type="button"
            disabled={invalid}
            className={button}
            onClick={() => {
              report("");
              setRunning(!running);
            }}
          >
            {running ? "Stop preview" : "Run preview"}
          </button>
          {running && (
            <>
              <button
                type="button"
                className={button}
                onClick={() => {
                  report("");
                  setRevision(revision + 1);
                }}
              >
                Restart
              </button>
              <button
                type="button"
                className={button}
                onClick={() => setExpanded(!expanded)}
              >
                {expanded ? "Compact" : "Expand"}
              </button>
            </>
          )}
        </div>
      </div>
      {running && (
        <iframe
          key={revision}
          ref={frameRef}
          title={label}
          className="block w-full border-t bg-white"
          style={{ height: expanded ? "80vh" : "min(480px, 60vh)" }}
          sandbox="allow-scripts"
          referrerPolicy="no-referrer"
          src="./arvadio-preview.html"
          onLoad={({ currentTarget: frame }) => {
            if (sent.current === frame) return;
            sent.current = frame;
            frame.contentWindow?.postMessage(
              { type: "arvadio.preview.v1", html: draft },
              "*",
            );
          }}
        />
      )}
    </section>
  );
}

function Motion({
  source,
  label,
}: {
  source: NonNullable<Props["source"]>;
  label: string;
}) {
  const [play, start] = useState(false),
    [speed, setSpeed] = useState(1);
  if (
    !("sandbox" in HTMLIFrameElement.prototype) ||
    !("srcdoc" in HTMLIFrameElement.prototype) ||
    source.points.length > 60 ||
    source.points.length < 2 ||
    !source.points.every(
      (pair) =>
        pair.length === 2 &&
        pair.every((v) => Number.isFinite(v) && v >= 0 && v <= 100),
    ) ||
    !Number.isFinite(source.seconds) ||
    source.seconds <= 0 ||
    source.seconds > 15
  )
    return <p>Motion preview unavailable.</p>;
  const coords = source.points.map(([x, y]) =>
    [x * 3 + 10, y * 1.6 + 10].join(","),
  );
  const path = "M" + coords.join(" L");
  const html = `<!doctype html><meta http-equiv="Content-Security-Policy" content="default-src 'none'; base-uri 'none'; form-action 'none'"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 180"><path d="${path}" fill="none" stroke="#9886fb"/><circle r="6" fill="#54c7ab"><animateMotion path="${path}" dur="${source.seconds / speed}s" repeatCount="1" fill="freeze"/></circle></svg>`;
  return (
    <>
      <h3>{label}</h3>
      {play && (
        <iframe
          title={label}
          sandbox=""
          referrerPolicy="no-referrer"
          srcDoc={html}
          style={{ width: "100%", aspectRatio: "16/10" }}
        />
      )}
      <label>
        Playback speed
        <input
          type="range"
          value={speed}
          min={0.5}
          max={2}
          step={0.5}
          onChange={(e) => setSpeed(e.target.valueAsNumber)}
        />
      </label>
      <button type="button" onClick={() => start(!play)}>
        {play ? "Stop preview" : "Play motion"}
      </button>
      <button
        type="button"
        onClick={() => {
          start(false);
          setSpeed(1);
        }}
      >
        Reset
      </button>
      <details>
        <summary>Motion source</summary>
        <pre>{JSON.stringify(source, null, 2)}</pre>
      </details>
    </>
  );
}
// Drafts retain hidden controls. Only visible values enter review and submission.
function submission(item: Surface, state: Values): Values {
  const result: Values = Object.create(null);
  function visit(node: Node) {
    const control = node.props?.visible_if;
    if (control && !result[control]) return;
    const keys = item.types[node.id] === "loan_calculator"
      ? ["amount", "rate", "years"].map(suffix => node.id + "_" + suffix)
      : [node.id];
    for (const key of keys)
      if (Object.hasOwn(state, key) && !(item.types[key] === "number" && state[key] === "")) result[key] = state[key];
    node.children?.forEach(visit);
  }
  for (let n = 0; n <= Object.keys(state).length; n++) {
    const before = Object.keys(result).length;
    visit(item.spec);
    if (before === Object.keys(result).length) break;
  }
  return result;
}

function Panel({ item, ctx }: { item: Surface; ctx: Context }) {
  const [expanded, expand] = useState(false);
  const [notice, show] = useState("");
  const dialog = useRef<HTMLDialogElement>(null);
  const sending = useRef(false);
  const [confirming, confirm] = useState(false);
  async function submit() {
    if (sending.current || ctx.busy || !dialog.current?.open) return;
    sending.current = true;
    confirm(true);
    const reviewed = latest.current;
    try {
      await persist();
      if (
        reviewed === saved.current &&
        reviewed === latest.current &&
        !ctx.busy &&
        dialog.current?.open
      ) {
        dialog.current.close();
        await ctx.run({
          action: {
            ...envelope(submission(item, reviewed)),
            action_id: "submit",
            confirmed: true,
          },
        });
      } else dialog.current?.close();
    } finally {
      sending.current = false;
      confirm(false);
    }
  }
  const [state, set] = useState<Values>(() => {
    const result: Values = Object.create(null);
    function visit(n: Node) {
      const k = item.types[n.id],
        p = n.props || {};
      if (
        [
          "slider",
          "number",
          "input",
          "document",
          "checkbox",
          "select",
          "date",
        ].includes(k)
      )
        result[n.id] =
          p.value ??
          (k === "checkbox"
            ? false
            : k === "slider" || (k === "number" && !p.required)
              ? (p.min ?? 0)
              : k === "select"
                ? (p.options?.[0] ?? "")
                : k === "document"
                  ? (p.text ?? "")
                  : "");
      if (k === "loan_calculator")
        Object.assign(result, {
          [n.id + "_amount"]: p.principal ?? 100000,
          [n.id + "_rate"]: p.annual_interest_percent ?? 5,
          [n.id + "_years"]: p.tenure_years ?? 10,
        });
      n.children?.forEach(visit);
    }
    visit(item.spec);
    return Object.assign(result, item.state);
  });
  const revision = useRef(item.revision),
    latest = useRef(state),
    saving = useRef(Promise.resolve()),
    timer = useRef<number>(0),
    saved = useRef(state);
  const envelope = (payload: Values) => ({
    schema_version: "1.0",
    component_id: item.spec.id,
    message_id: item.message_id,
    // An unanswered number must not become a zero or invalidate other draft fields.
    payload: Object.fromEntries(Object.entries(payload).filter(
      ([id, value]) => value !== "" || item.types[id] !== "number"
    )),
    revision: revision.current,
  });
  function persist() {
    clearTimeout(timer.current);
    saving.current = saving.current.then(async () => {
      const payload = latest.current;
      if (saved.current === payload) return;
      try {
        show("Saving…");
        const reply = await api<{ revision: number }>(
          "ui?id=" + encodeURIComponent(ctx.id),
          "PUT",
          envelope(payload),
        );
        revision.current = reply.revision;
        saved.current = payload;
        show("Saved");
      } catch (e) {
        show(
          "Changes are local. " +
            (e instanceof Error
              ? e.message
              : "Check the values or reload this chat."),
        );
      }
    });
    return saving.current;
  }
  function change(key: string, v: Values[string]) {
    latest.current = { ...latest.current, [key]: v };
    set(latest.current);
    show("Unsaved changes");
    clearTimeout(timer.current);
    timer.current = window.setTimeout(persist, 300);
  }
  const visibleValues = submission(item, state);
  function render(n: Node): ReactNode {
    const k = item.types[n.id],
      p = n.props || {},
      label = p.label || n.id,
      value = state[n.id],
      data = p.data || [];
    if (p.visible_if && !visibleValues[p.visible_if]) return null;
    const children = (n.children || []).map((c) => (
      <div key={c.id}>{render(c)}</div>
    ));
    const common = { required: p.required, disabled: ctx.busy };
    switch (k) {
      case "card":
      case "form":
      case "row":
      case "column":
      case "grid":
        return (
          <>
            {p.label && <h3>{label}</h3>}
            <div className={"ui-" + k}>{children}</div>
          </>
        );
      case "tabs":
        return (
          <Tabs labels={(n.children || []).map((c) => c.props?.label || c.id)}>
            {children}
          </Tabs>
        );
      case "slider":
      case "number":
        return (
          <label>
            {label} {k === "slider" && String(value)} {p.unit}
            <input
              {...common}
              type={k === "slider" ? "range" : "number"}
              step={p.step ?? (k === "slider" ? 1 : "any")}
              min={p.min}
              max={p.max}
              value={String(value)}
              onChange={(e) =>
                change(
                  n.id,
                  e.target.value === "" ? "" : e.target.valueAsNumber,
                )
              }
            />
          </label>
        );
      case "select":
        return (
          <label>
            {label}
            <select
              {...common}
              value={String(value)}
              onChange={(e) => change(n.id, e.target.value)}
            >
              {p.options?.map((o) => (
                <option key={o}>{o}</option>
              ))}
            </select>
          </label>
        );
      case "checkbox":
        return (
          <label>
            <input
              {...common}
              type="checkbox"
              checked={Boolean(value)}
              onChange={(e) => change(n.id, e.target.checked)}
            />{" "}
            {label}
          </label>
        );
      case "input":
      case "date":
        return (
          <label>
            {label}
            <input
              {...common}
              maxLength={4096}
              type={k === "date" ? "date" : "text"}
              value={String(value)}
              onChange={(e) => change(n.id, e.target.value)}
            />
          </label>
        );
      case "document":
        return (
          <>
            <label>
              {label}
              <button type="button" onClick={() => expand(!expanded)}>
                {expanded ? "Close editor" : "Expand editor"}
              </button>
              <textarea
                {...common}
                value={String(value)}
                maxLength={4096}
                onChange={(e) => change(n.id, e.target.value)}
              />
            </label>
            <button type="button" onClick={() => change(n.id, p.text ?? "")}>
              Reset
            </button>{" "}
            <a
              download="document.txt"
              href={
                "data:text/plain;charset=utf-8," +
                encodeURIComponent(String(value))
              }
            >
              Download text
            </a>
          </>
        );
      case "chart":
        return (
          <>
            <h3>{label}</h3>
            <Plot
              rows={data}
              x={p.xKey!}
              y={p.yKey!}
              kind={p.kind || "bar"}
              unit={p.unit}
              label={label}
            />
          </>
        );
      case "table":
        return (
          <>
            <h3>{label}</h3>
            <Table data={data} />
          </>
        );
      case "loan_calculator": {
        const fields = ["amount", "rate", "years"],
          keys = fields.map((f) => n.id + "_" + f);
        const result = loan(+state[keys[0]], +state[keys[1]], +state[keys[2]]);
        const money = new Intl.NumberFormat(ctx.config.playground.locale, {
          style: "currency",
          currency: p.currency || "USD",
        });
        return (
          <>
            <h3>{p.label || "Loan calculator"}</h3>
            <div className="ui-grid">
              {keys.map((key, i) => (
                <label key={key}>
                  {["Principal", "Annual rate (%)", "Years"][i]}
                  <input
                    disabled={ctx.busy}
                    type="number"
                    min={[0.01, 0, 1][i]}
                    max={[1e12, 100, 100][i]}
                    step={i === 2 ? 1 : "any"}
                    value={String(state[key])}
                    onChange={(e) =>
                      change(
                        key,
                        e.target.value === "" ? "" : e.target.valueAsNumber,
                      )
                    }
                  />
                </label>
              ))}
            </div>
            {result ? (
              <>
                <small>Monthly payment</small>
                <output>{money.format(result.monthly)}</output>
                <p>Total interest · {money.format(result.interest)}</p>
                <Plot
                  rows={result.data}
                  x="year"
                  y="balance"
                  label="Year-end loan balance"
                  kind="area"
                />
              </>
            ) : (
              <p role="alert">
                Check the principal, interest rate and whole years.
              </p>
            )}
          </>
        );
      }
      case "kpi":
      case "math": {
        const answer = p.expression?.length
          ? compute(p.expression, state)
          : p.bind
            ? state[p.bind]
            : (p.value ?? p.text);
        return (
          <>
            <small>{label}</small>
            <output>
              {typeof answer === "number"
                ? answer.toLocaleString(ctx.config.playground.locale, {
                    maximumFractionDigits: 4,
                  })
                : String(answer ?? "Check inputs")}{" "}
              {p.unit}
            </output>
          </>
        );
      }
      case "custom_app":
        return <CustomApp label={label} html={p.html!} />;
      case "motion_app":
        return <Motion label={label} source={p.source!} />;
      case "map":
        return (
          <>
            <h3>{label}</h3>
            <small>Coordinate plot · longitude and latitude in degrees</small>
            <svg viewBox="0 0 360 180" role="img" aria-label={label}>
              <rect
                width="360"
                height="180"
                fill="currentColor"
                opacity=".05"
              />
              {data.map((r, i) => (
                <g
                  key={i}
                  transform={
                    "translate(" +
                    (180 + Number(r.lon)) +
                    " " +
                    (90 - Number(r.lat)) +
                    ")"
                  }
                >
                  <circle r="3" fill="var(--accent)" />
                  <text x="4" fill="currentColor" fontSize="8">
                    {String(r.label ?? i + 1)}
                  </text>
                </g>
              ))}
            </svg>
            <Table data={data} />
          </>
        );
      case "timeline":
      case "diagram":
        return (
          <ol>
            {data.map((r, i) => (
              <li key={i}>{Object.values(r).join(" → ")}</li>
            ))}
          </ol>
        );
      case "heading":
        return <h3>{p.text || label}</h3>;
      case "code":
        return <pre>{p.text}</pre>;
      case "button":
        return null;
      case "image":
        return (
          <img loading="lazy" alt={label} src={ctx.config.assets[p.asset!]} />
        );
      case "audio":
        return (
          <audio
            controls
            aria-label={label}
            src={ctx.config.assets[p.asset!]}
          />
        );
      case "video":
        return (
          <video
            controls
            aria-label={label}
            src={ctx.config.assets[p.asset!]}
          />
        );
      case "pdf":
        return (
          <a
            href={ctx.config.assets[p.asset!]}
            target="_blank"
            rel="noopener noreferrer"
          >
            {label} · Open PDF
          </a>
        );
      case "product":
      case "text":
        return <p>{p.text ?? label}</p>;
      default:
        return <p>Component unavailable.</p>;
    }
  }
  return (
    <form
      className={"surface" + (expanded ? " artifact" : "")}
      onBlur={() => void persist()}
      onSubmit={(e) => {
        e.preventDefault();
        if (
          !ctx.busy &&
          !sending.current &&
          item.spec.props?.action === "submit"
        )
          dialog.current?.showModal();
      }}
    >
      <dialog ref={dialog} aria-label="Review values">
        <h2>Send these values to the assistant?</h2>
        <dl>
          {Object.entries(visibleValues).map(([key, value]) => (
            <div key={key}>
              <dt>{key}</dt>
              <dd>{String(value)}</dd>
            </div>
          ))}
        </dl>
        <button type="button" onClick={() => dialog.current?.close()}>
          Cancel
        </button>
        <button
          type="button"
          disabled={confirming || ctx.busy}
          onClick={submit}
        >
          Confirm and send
        </button>
      </dialog>
      {render(item.spec)}
      {item.spec.props?.action === "submit" && (
        <button disabled={ctx.busy} type="submit">
          {item.spec.type === "button"
            ? item.spec.props.label || "Submit"
            : "Send to assistant"}
        </button>
      )}
      <span role="status">{notice}</span>
    </form>
  );
}
