import { useRef, useState } from "react";
import { api, explain } from "./api";
type Trace = {
  execution: string;
  storage: Record<string, string>;
  display_types: string[];
  diagnostics: {
    code: string;
    severity: string;
    stage: string;
    outcome: string;
    detail: string;
    time: number;
    fixes?: string[];
  }[];
  events: { type: string; label: string; status: string; sequence?: number }[];
  usage: {
    started: number;
    finished?: number;
    status: string;
    models: number;
    tools: number;
    reported: number;
    input_tokens: number;
    output_tokens: number;
  } | null;
};
const sample = JSON.stringify(
  {
    schema_version: "1.0",
    id: "trend",
    type: "chart",
    props: {
      kind: "bar",
      xKey: "day",
      yKey: "units",
      data: [{ day: "Mon", units: 4 }],
    },
  },
  null,
  2,
);

function Validator({ id }: { id: string }) {
  const [value, edit] = useState(sample);
  const [status, show] = useState("");
  const [busy, setBusy] = useState(false);
  async function validate() {
    setBusy(true);
    try {
      const body = JSON.parse(value);
      const result = await api<{ nodes: number }>(
        "validate-display?id=" + encodeURIComponent(id),
        "POST",
        body,
      );
      show(
        "Valid v1 tree · " +
          result.nodes +
          " nodes checked. No action submitted.",
      );
    } catch (error) {
      show(
        error instanceof SyntaxError
          ? "Invalid JSON. Check quotes, commas and closing brackets."
          : explain(error),
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <details>
      <summary>Check a display specification</summary>
      <p>
        Use a built-in component. This checks structure and permissions without
        running the agent, executing scripts or saving changes.
      </p>
      <textarea
        aria-label="Display JSON"
        rows={10}
        value={value}
        spellCheck={false}
        disabled={busy}
        onChange={(e) => {
          edit(e.target.value);
          show("");
        }}
      />
      <button type="button" disabled={busy} onClick={validate}>
        Validate only
      </button>
      <p role="status">{status}</p>
    </details>
  );
}

export default function Inspector({ id }: { id: string }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [info, set] = useState<Trace>();
  const [error, fail] = useState("");
  const [filter, search] = useState("");
  const request = useRef(0);
  async function load() {
    const key = ++request.current;
    fail("");
    try {
      const result = await api<Trace>("trace?id=" + encodeURIComponent(id));
      if (key === request.current) set(result);
    } catch (e) {
      if (key === request.current) fail(explain(e));
    }
  }
  const usage = info?.usage;
  // Exclude event labels, diagnostic prose, source locations, secrets and message bodies.
  const report =
    info &&
    JSON.stringify(
      {
        format: "arvadio-trace-1",
        execution: info.execution,
        usage,
        events: info.events.map(({ type, status, sequence }) => ({
          type,
          status,
          sequence,
        })),
        diagnostics: info.diagnostics.map(
          ({ code, severity, stage, outcome, time }) => ({
            code,
            severity,
            stage,
            outcome,
            time,
          }),
        ),
      },
      null,
      2,
    );
  return (
    <>
      <button
        type="button"
        className="trace-open"
        onClick={() => {
          dialog.current?.showModal();
          void load();
        }}
      >
        Developer trace
      </button>
      <dialog ref={dialog} className="inspector" aria-label="Developer trace">
        <div className="trace-head">
          <h2>Developer trace</h2>
          <button type="button" onClick={load}>
            Refresh
          </button>
          <button type="button" onClick={() => dialog.current?.close()}>
            Close
          </button>
        </div>
        {error && <p role="alert">{error}</p>}
        {info && (
          <>
            <p>
              Run {info.execution.slice(0, 10)} ·{" "}
              {usage?.status || "Status unavailable"}
            </p>
            <p>
              {usage?.finished
                ? ((usage.finished - usage.started) * 1000).toFixed(0) + " ms"
                : "Duration unavailable"}{" "}
              · {usage?.tools ?? "Unknown"} tools · {usage?.models ?? "Unknown"}{" "}
              model calls
            </p>
            <p>
              {usage?.reported
                ? usage.input_tokens +
                  " input and " +
                  usage.output_tokens +
                  " output tokens reported"
                : "Token usage unavailable"}{" "}
              · Cost unavailable
            </p>
            {info.diagnostics.map((item, i) => (
              <section key={i}>
                <strong>
                  {item.code} · {item.stage} · {item.outcome}
                </strong>
                <pre>{item.detail}</pre>
                {item.fixes?.map((fix) => (
                  <p key={fix}>{fix}</p>
                ))}
              </section>
            ))}
            <h3>Activity</h3>
            <input
              type="search"
              aria-label="Filter steps"
              placeholder="Filter by step or status"
              value={filter}
              onChange={(e) => search(e.target.value)}
            />
            <ol>
              {info.events.map(
                (e, i) =>
                  [e.type, e.label, e.status]
                    .join(" ")
                    .toLowerCase()
                    .includes(filter.toLowerCase()) && (
                    <li key={i}>
                      {e.type} · {e.label} · {e.status}
                    </li>
                  ),
              )}
            </ol>
            <details>
              <summary>Storage and display permissions</summary>
              {Object.entries(info.storage).map(([key, value]) => (
                <p key={key}>
                  {key} · {value}
                </p>
              ))}
              <p>{info.display_types.join(", ") || "Display tools disabled"}</p>
            </details>
            {!!info.display_types.length && <Validator id={id} />}
            <details>
              <summary>Shareable report</summary>
              <p>
                Review the report before sharing. It includes the run identifier
                and usage counts.
              </p>
              <pre>{report}</pre>
              <a
                download="arvadio-trace.json"
                href={
                  "data:application/json;charset=utf-8," +
                  encodeURIComponent(report!)
                }
              >
                Download report
              </a>
            </details>
          </>
        )}
      </dialog>
    </>
  );
}
