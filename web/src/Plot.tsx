import { useEffect, useRef } from "react";
import { init, use } from "echarts/core";
import { BarChart, LineChart, PieChart, ScatterChart } from "echarts/charts";
import {
  TooltipComponent,
  GridComponent,
  DataZoomComponent,
} from "echarts/components";
import { SVGRenderer } from "echarts/renderers";
use([
  BarChart,
  LineChart,
  PieChart,
  ScatterChart,
  TooltipComponent,
  GridComponent,
  DataZoomComponent,
  SVGRenderer,
]);
export default function Plot({
  rows,
  x,
  y,
  kind,
  label,
}: {
  rows: Record<string, unknown>[];
  x: string;
  y: string;
  kind: string;
  label: string;
}) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const chart = init(ref.current!, undefined, { renderer: "svg" });
    const labels = rows.map((r) => String(r[x])),
      values = rows.map((r) => Number(r[y]));
    const pie = kind === "pie";
    chart.setOption({
      animation: false,
      color: ["#9d85fb", "#58cebc", "#fcac79", "#71a2f7", "#eb859c"],
      tooltip: { renderMode: "richText", trigger: pie ? "item" : "axis" },
      ...(!pie
        ? {
            grid: {
              left: 6,
              right: 16,
              top: 12,
              bottom: 36,
              containLabel: true,
            },
            dataZoom: [
              { type: "inside" },
              { type: "slider", height: 14, bottom: 4 },
            ],
            xAxis: {
              type: "category",
              data: labels,
              axisLabel: { color: "#9998a3" },
            },
            yAxis: { type: "value", axisLabel: { color: "#9998a3" } },
          }
        : {}),
      series: [
        {
          type: kind === "area" ? "line" : kind,
          ...(kind === "area" ? { areaStyle: { opacity: 0.2 } } : {}),
          data: pie
            ? values.map((value, i) => ({ name: labels[i], value }))
            : values,
          label: { color: "#9998a3" },
        },
      ],
    });
    const observer = new ResizeObserver(() => chart.resize());
    observer.observe(ref.current!);
    return () => {
      observer.disconnect();
      chart.dispose();
    };
  }, [rows, x, y, kind]);
  return (
    <>
      <div
        ref={ref}
        role="img"
        aria-label={label}
        style={{ height: 215, width: "100%" }}
      />
      <details>
        <summary>Chart values</summary>
        {rows.map((r, i) => (
          <p key={i}>
            {String(r[x])} · {String(r[y])}
          </p>
        ))}
      </details>
    </>
  );
}
