import { useEffect, useRef } from "react";
import { init, use } from "echarts/core";
import {
  CandlestickChart,
  HeatmapChart,
  BarChart,
  LineChart,
  PieChart,
  ScatterChart,
} from "echarts/charts";
import {
  VisualMapComponent,
  TooltipComponent,
  GridComponent,
  DataZoomComponent,
} from "echarts/components";
import { SVGRenderer } from "echarts/renderers";
use([
  HeatmapChart,
  CandlestickChart,
  BarChart,
  LineChart,
  PieChart,
  ScatterChart,
  VisualMapComponent,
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
  unit,
}: {
  rows: Record<string, unknown>[];
  x: string;
  y: string;
  kind: string;
  label: string;
  unit?: string;
}) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const chart = init(ref.current!, undefined, { renderer: "svg" });
    let labels = rows.map((r) => String(r[x])),
      values = rows.map((r) => Number(r[y]));
    const pie = kind === "pie";
    const histogram = kind === "histogram";
    const heat = kind === "heatmap";
    const candle = kind === "candlestick";
    const numericScatter =
      kind === "scatter" && rows.every((r) => typeof r[x] === "number");
    const categories = [...new Set(values)].sort((a, b) => a - b);
    const intensity = heat ? rows.map((r) => Number(r.intensity)) : [];
    if (heat) labels = [...new Set(labels)];
    if (histogram) {
      const min = Math.min(...values),
        max = Math.max(...values);
      const count = min === max ? 1 : Math.ceil(Math.sqrt(values.length));
      const width = (max - min) / count || 1;
      const bins = Array<number>(count).fill(0);
      for (const value of values)
        bins[Math.min(count - 1, Math.floor((value - min) / width))]++;
      labels = bins.map((_, i) =>
        min === max
          ? String(min)
          : `[${+(min + width * i).toPrecision(6)}, ${+(min + width * (i + 1)).toPrecision(6)}${i === count - 1 ? "]" : ")"}`,
      );
      values = bins;
    }
    chart.setOption({
      animation: false,
      color: ["#9d85fb", "#58cebc", "#fcac79", "#71a2f7", "#eb859c"],
      tooltip: {
        renderMode: "richText",
        trigger: pie || heat || numericScatter ? "item" : "axis",
      },
      ...(heat
        ? {
            visualMap: {
              show: false,
              min: Math.min(...intensity),
              max: Math.max(...intensity),
              inRange: { color: ["#362d55", "#a887ff", "#96f1dc"] },
            },
          }
        : {}),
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
            xAxis: numericScatter
              ? { type: "value", scale: true }
              : {
                  type: "category",
                  data: labels,
                  axisLabel: { color: "#9998a3" },
                },
            yAxis: heat
              ? { type: "category", data: categories.map(String) }
              : {
                  type: "value",
                  scale: candle,
                  axisLabel: { color: "#9998a3" },
                },
          }
        : {}),
      series: [
        {
          type: histogram ? "bar" : kind === "area" ? "line" : kind,
          ...(kind === "area" ? { areaStyle: { opacity: 0.2 } } : {}),
          ...(histogram ? { barCategoryGap: 0 } : {}),
          data: heat
            ? rows.map((r, i) => [
                labels.indexOf(String(r[x])),
                categories.indexOf(values[i]),
                intensity[i],
              ])
            : candle
              ? rows.map((r, i) => [r.open, values[i], r.low, r.high])
              : numericScatter
                ? rows.map((r, i) => [r[x], values[i]])
                : pie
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
  const columns = Array.from(
    new Set([
      x,
      y,
      ...(kind === "heatmap"
        ? ["intensity"]
        : kind === "candlestick"
          ? ["open", "low", "high"]
          : []),
    ]),
  );
  return (
    <>
      <small>
        {kind === "histogram" ? "Frequency by " + y : y + " by " + x}
        {unit ? " · " + unit : ""}
      </small>
      <div
        ref={ref}
        role="img"
        aria-label={label}
        style={{ height: 215, width: "100%" }}
      />
      <details>
        <summary>Chart values</summary>
        <div className="grid-scroll">
          <table>
            <caption>
              {label} ·{" "}
              {kind === "histogram" ? "Raw observations" : "Source values"}
            </caption>
            <thead>
              <tr>
                {columns.map((key) => (
                  <th scope="col" key={key}>
                    {key}
                    {key === y && unit ? " (" + unit + ")" : ""}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((r, i) => (
                <tr key={i}>
                  {columns.map((key) => (
                    <td key={key}>{String(r[key])}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </>
  );
}
