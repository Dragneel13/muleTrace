import { useState } from "react";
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
import { useData, num, stamp, outcomes, readable } from "../api/client";
import { useSpace } from "../store/workspace";
import {
  Wait,
  Stats,
  Table,
  Pager,
  Events,
  Evidence,
  Save,
  Facts,
  Empty,
} from "../components/shared";
import { ArrowUpRight } from "lucide-react";
function Activity({ rows }: any) {
  if (!rows.length) return <Empty />;
  return (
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
  );
}
const score = {
  CTGI: (r) => <b className="red">{r.risk_score?.toFixed(2) ?? "—"}</b>,
};
export function Overview() {
  const { range, go } = useSpace(),
    q = useData("dashboard", range),
    d = q.data,
    pending = useData("alerts", {
      ...range,
      review: "Pending Review",
      limit: 1,
    });
  if (!d) return <Wait q={q} />;
  const days = d.trends;
  const peak = days.reduce(
    (best, v) => (!best || v.alerts > best.alerts ? v : best),
    null,
  );
  return (
    <>
      <div className="row">
        <small>
          {days.length
            ? stamp(days[0].day_number * 86400).slice(0, 10) +
              " — " +
              stamp(days.at(-1).day_number * 86400).slice(0, 10)
            : "No events"}{" "}
          · Historical simulation
        </small>
        <button
          className="primary"
          onClick={() => go("alerts", { tx: null, review: "Pending Review" })}
        >
          Review queue <ArrowUpRight size={15} />
        </button>
      </div>
      <Stats
        items={{
          Transactions: d.overview.transactions,
          Flagged: d.score_status === "unavailable" ? null : d.overview.alerts,
          "Pending reviews":
            d.score_status === "unavailable" ? null : pending.data?.total,
          "Cases opened in period": Object.values(d.cases).reduce(
            (a: number, b: number) => a + b,
            0,
          ),
        }}
      />
      <div className="overview">
        <section>
          <h3>Transaction activity</h3>
          <small>Daily counts by source date</small>
          <Activity rows={days} />
          {peak?.alerts > 0 && d.score_status !== "unavailable" && (
            <div className="insight">
              <strong>
                {((100 * d.overview.alerts) / d.overview.transactions).toFixed(
                  3,
                )}
                % flagged
              </strong>{" "}
              · Peak of {num(peak.alerts)} alerts on{" "}
              {stamp(peak.day_number * 86400).slice(0, 10)} across{" "}
              {num(peak.transactions)} transactions.
            </div>
          )}
        </section>
        <section>
          <h3>Risk distribution</h3>
          {d.score_status === "unavailable" ? (
            <p>Graph-only fixture · CTGI unavailable</p>
          ) : (
            <>
              <div className="strip">
                {d.tiers.map((r) => (
                  <i
                    key={r.tier}
                    style={{
                      flex: r.n,
                      background: {
                        high: "#B94B48",
                        medium: "#C28A35",
                        low: "#28765B",
                      }[r.tier],
                    }}
                  />
                ))}
              </div>
              <Facts
                items={Object.fromEntries(
                  d.tiers.map((r) => [r.tier, num(r.n)]),
                )}
              />
              <h4>Flagged by channel</h4>
              {d.channels
                .sort((a, b) => b.n - a.n)
                .map((c) => (
                  <button
                    key={c.channel}
                    className="bar"
                    onClick={() =>
                      go("alerts", { channel: c.channel, tx: null })
                    }
                  >
                    <span>{c.channel}</span>
                    <i style={{ width: (80 * c.n) / d.channels[0].n }} />
                    {num(c.n)}
                  </button>
                ))}
            </>
          )}
        </section>
        <section>
          <h3>Recent alerts</h3>
          <small>Select a transaction to inspect its score and evidence.</small>
          <Events rows={d.recent} extra={score} />
        </section>
        <section>
          <h3>Investigation desk</h3>
          <p>
            {d.saved_candidate_occurrences} candidate occurrences in saved
            searches
          </p>
          <Facts items={d.cases} />
          <button onClick={() => go("cases")}>View cases →</button>
          <details>
            <summary>Volumes by currency</summary>
            <Facts
              items={Object.fromEntries(
                d.volumes.map((r) => [r.currency, num(r.amount)]),
              )}
            />
          </details>
        </section>
      </div>
    </>
  );
}
export function Alerts() {
  const { p, range, dataset, go } = useSpace(),
    [offset, page] = useState(0),
    [filters, set] = useState<any>({ review: p.review, channel: p.channel }),
    q = useData("alerts", { ...range, ...filters, offset, limit: 15 });
  const change = (k, v) => {
    page(0);
    set({ ...filters, [k]: v });
  };
  return (
    <>
      <div className="filters">
        <select
          aria-label="Alert ID match"
          value={filters.match || "contains"}
          onChange={(e) => change("match", e.target.value)}
        >
          <option value="contains">Contains ID</option>
          <option value="transaction">Exact transaction ID</option>
          <option value="account">Exact account ID</option>
        </select>
        {[
          "q",
          "currency",
          "channel",
          ...(dataset === "replay" ? ["bank"] : []),
        ].map((k) => (
          <input
            key={k}
            aria-label={k}
            placeholder={
              k === "q"
                ? filters.match === "account"
                  ? "Account ID"
                  : filters.match === "transaction"
                    ? "Transaction ID"
                    : "Search IDs"
                : k
            }
            value={filters[k] || ""}
            onChange={(e) => change(k, e.target.value)}
          />
        ))}
        {Object.entries({
          tier: ["high", "medium", "low"],
          review: outcomes,
          sort: ["score", "timestamp"],
          ascending: ["true", "false"],
        }).map(([k, values]) => (
          <select
            key={k}
            aria-label={k}
            value={filters[k] || ""}
            onChange={(e) => change(k, e.target.value)}
          >
            <option value="">
              {k === "ascending"
                ? "Newest / highest"
                : k === "sort"
                  ? "Timestamp"
                  : "All " + k}
            </option>
            {values.map((v) => (
              <option key={v} value={v}>
                {v === "true" ? "Ascending" : v === "false" ? "Descending" : v}
              </option>
            ))}
          </select>
        ))}
        <button
          onClick={() => {
            set({});
            page(0);
          }}
        >
          Clear
        </button>
      </div>
      <div className={p.tx ? "split queue" : "queue"}>
        <section>
          <h3>Transaction queue</h3>
          <small>Amounts include currency · CTGI score out of 100</small>
          <Wait q={q} />
          {q.data && (
            <>
              <Events
                priority
                rows={q.data.items}
                selected={(r) => String(r.id) === p.tx}
                extra={{
                  ...score,
                  Review: (r) => (
                    <span className="reviewState">{r.review}</span>
                  ),
                }}
              />
              <Pager q={q} offset={offset} set={page} />
            </>
          )}
        </section>
        {p.tx && (
          <Evidence
            key={p.tx}
            id={p.tx}
            close={() => go("alerts", { tx: null })}
          />
        )}
      </div>
    </>
  );
}
export function Accounts() {
  const { p, range, go } = useSpace(),
    [q, set] = useState(""),
    [match, mode] = useState("contains"),
    [offset, page] = useState(0),
    id = p.account,
    path = "accounts/" + id;
  const dir = useData(!id ? "accounts" : "", {
      ...range,
      q,
      match,
      offset,
      limit: 15,
    }),
    prof = useData(id ? path : "", range),
    peers = useData(id ? path + "/counterparties" : "", range),
    history = useData(id ? path + "/transactions" : "", {
      ...range,
      offset,
      limit: 15,
    });
  const a = prof.data;
  if (!id)
    return (
      <section>
        <input
          value={q}
          placeholder="Account ID"
          aria-label="Account ID"
          onChange={(e) => {
            page(0);
            set(e.target.value);
          }}
        />
        <select
          aria-label="Account ID match"
          value={match}
          onChange={(e) => {
            page(0);
            mode(e.target.value);
          }}
        >
          <option value="contains">Contains ID</option>
          <option value="account">Exact account ID</option>
        </select>
        <Wait q={dir} />
        {dir.data && (
          <>
            <Table
              rows={dir.data.items}
              cols={{ Account: "account_id", Events: "events" }}
              on={(r) => {
                page(0);
                go("accounts", { account: r.account_id, tx: null });
              }}
            />
            <Pager q={dir} offset={offset} set={page} />
          </>
        )}
      </section>
    );
  if (!a)
    return (
      <>
        <button onClick={() => go("accounts", { account: null })}>
          Account directory
        </button>
        <Wait q={prof} />
      </>
    );
  const days: any = {};
  for (const e of [...a.incoming, ...a.outgoing]) {
    const d = Math.floor(e.ts / 86400);
    days[d] ??= { day_number: d, transactions: 0, alerts: 0 };
    days[d].transactions++;
    days[d].alerts += Number(e.alert);
  }
  return (
    <>
      <div className="row">
        <button
          onClick={() => {
            page(0);
            go("accounts", { account: null });
          }}
        >
          ← Directory
        </button>
        <h2>{id}</h2>
        <button
          className="primary"
          onClick={() => go("network", { graph: null, seed: "account" })}
        >
          Investigate account
        </button>
        <button onClick={() => go("trails", { trace: null, seed: "account" })}>
          Trace account
        </button>
        <Save kind="account" id={id} />
      </div>
      <div className="overview">
        <section>
          <h3>
            Account activity ·{" "}
            {a.limited ? "bounded sample" : "retrieved history"}
          </h3>
          <Activity rows={Object.values(days)} />
        </section>
        <section>
          <h3>Investigation priority · {a.account.priority}/100</h3>
          <meter
            min="0"
            max="100"
            value={a.account.priority}
            aria-label="Review priority"
          />
          <small>Local evidence points, bounded to 0–100</small>
          {[a.account.factors, a.account.mitigation].map((group, i) => (
            <div key={i}>
              <h4>{i ? "Mitigating context" : "Supporting signals"}</h4>
              {Object.keys(group).length ? (
                Object.entries(group).map(([key, value]) => (
                  <div className="points" key={key}>
                    {readable(key)}
                    <b>
                      {i ? "−" : "+"}
                      {String(value)}
                    </b>
                  </div>
                ))
              ) : (
                <small>None observed in this history</small>
              )}
            </div>
          ))}
          <Facts
            items={{
              "Local transactions": a.account.transactions?.length,
              "Peak flagged score": a.account.peak_score?.toFixed(2),
              patterns: a.account.patterns,
              unavailable: a.account.unavailable,
              KYC: a.kyc,
              devices: a.devices.join(", ") || null,
              "Simulated profile": a.simulated_profile,
            }}
          />
        </section>
        <section>
          <h3>Incoming & outgoing</h3>
          <Wait q={history} />
          {history.data && (
            <>
              <Events rows={history.data.items} />
              <Pager q={history} offset={offset} set={page} />
            </>
          )}
        </section>
        <section>
          <h3>Top counterparties</h3>
          <Wait q={peers} />
          <Table
            rows={peers.data?.items}
            cols={{ Account: "peer", Events: "events" }}
            on={(r) => {
              page(0);
              go("accounts", { account: r.peer, tx: null });
            }}
          />
        </section>
      </div>
    </>
  );
}
