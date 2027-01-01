import { useState } from "react";
import { stamp, num } from "../api/client";
import { Empty, Table } from "./shared";
import {
  ResponsiveContainer,
  Area,
  Line,
  ComposedChart,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";
export default function Activity({ rows: daily }: any) {
  const [show, setShow] = useState(false);
  const [unit, choose] = useState("day"),
    [sqrt, scale] = useState(true);
  const bins = new Map<number, any>();
  const sorted = [...daily].sort((a, b) => a.day_number - b.day_number);
  let gaps = 0;
  for (const [i, r] of sorted.entries()) {
    const day = r.day_number,
      date = new Date(day * 86400000);
    if (i && day > sorted[i - 1].day_number + 1)
      gaps += day - sorted[i - 1].day_number - 1;
    const key =
      unit === "day"
        ? day
        : unit === "week"
          ? day - ((date.getUTCDay() + 6) % 7)
          : day - date.getUTCDate() + 1;
    const bin = bins.get(key) ?? {
      day_number: key,
      transactions: 0,
      alerts: 0,
      days: 0,
    };
    bin.days++;
    bin.transactions += r.transactions;
    bin.alerts += r.alerts;
    bins.set(key, bin);
  }
  const rows = Array.from(bins.values());
  const peak = rows.reduce(
    (a, b) => (a.transactions > b.transactions ? a : b),
    { transactions: -1 },
  );
  if (!rows.length) return <Empty />;
  return (
    <>
      <div className="row">
        <select
          aria-label="Activity interval"
          value={unit}
          onChange={(e) => choose(e.target.value)}
        >
          <option value="day">Daily</option>
          <option value="week">Weekly · Monday</option>
          <option value="month">Monthly</option>
        </select>
        <label>
          <input
            type="checkbox"
            checked={sqrt}
            onChange={(e) => scale(e.target.checked)}
          />{" "}
          Square-root scale
        </label>
      </div>
      <small>
        {unit === "day" ? "Daily" : unit === "week" ? "Weekly" : "Monthly"} totals ·
        {stamp(sorted[0].day_number * 86400).slice(0, 11)} – {stamp(sorted[sorted.length - 1].day_number * 86400).slice(0, 11)} ·
        {sqrt ? " Square-root scale" : " Linear scale"} ·
        Peak {num(peak.transactions)} ·{" "}
        {stamp(peak.day_number * 86400).slice(0, 10)} · {sorted.length} observed
        dates · {gaps} gaps within span (unknown, omitted)
      </small>
      <div className="chart">
        <ResponsiveContainer>
          <ComposedChart
            data={rows}
            margin={{ top: 10, right: 8, bottom: 0, left: 6 }}
          >
            <CartesianGrid vertical={false} stroke="#e2e5df" />
            <XAxis
              dataKey="day_number"
              tickFormatter={(d) =>
                new Date(d * 86400000).toLocaleDateString("en-GB", {
                  day: "numeric",
                  month: "short",
                  timeZone: "UTC",
                })
              }
              minTickGap={36}
            />
            <YAxis
              width={55}
              scale={sqrt ? "sqrt" : "linear"}
              domain={[0, "dataMax"]}
              tick={{ fill: "#28765b" }}
              allowDecimals={false}
              tickFormatter={(n) => (n >= 1000 ? n / 1000 + "k" : n)}
            />
            <YAxis
              width={40}
              tick={{ fill: "#a03936" }}
              allowDecimals={false}
              yAxisId="a"
              orientation="right"
            />
            <Tooltip
              labelFormatter={(d) => stamp(Number(d) * 86400).slice(0, 10)}
            />
            <Legend />
            <Area
              name="Transactions · left"
              dataKey="transactions"
              fill="#D8E8DF"
              stroke="#28765B"
              dot={rows.length < 2}
              isAnimationActive={false}
            />
            <Line
              yAxisId="a"
              name="Alerts · right"
              dataKey="alerts"
              stroke="#B94B48"
              dot={rows.length < 2}
              strokeWidth={1.4}
              isAnimationActive={false}
            />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
      <small>Source date · left axis: transactions · right axis: alerts</small>
      <details onToggle={(e) => setShow(e.currentTarget.open)}>
        <summary>View activity table</summary>
        {show && (
          <Table
            rows={rows}
            cols={{
              "Period start": (r) => stamp(r.day_number * 86400).slice(0, 10),
              Transactions: "transactions",
              Alerts: "alerts",
            }}
          />
        )}
      </details>
    </>
  );
}
