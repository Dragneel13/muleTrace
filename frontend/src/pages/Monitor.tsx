import { EvidencePanel } from "../components/Intelligence";
import { useState } from "react";
import { lazy, Suspense } from "react";
import { useData, cash, num, stamp, outcomes, readable } from "../api/client";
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
const Trend = lazy(() => import("../components/Activity"));
function Activity(props: any) {
  return (
    <Suspense fallback={<p>Loading chart…</p>}>
      <Trend {...props} />
    </Suspense>
  );
}
const score = {
  CTGI: (r) => <b className="red">{r.risk_score?.toFixed(2) ?? "—"}</b>,
};
export function Overview() {
  const { p, range, go } = useSpace(),
    directory = useData("accounts", { ...range, limit: 1 }),
    drill = (page, fields = {}) =>
      go(
        page,
        { case: p.case, ...range, end: range.end?.slice(0, 10), ...fields },
        true,
      ),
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
          onClick={() =>
            drill("alerts", { review: "Pending Review", groups: "1" })
          }
        >
          Review queue <ArrowUpRight size={15} />
        </button>
      </div>
      <Stats
        actions={{
          Transactions: () => drill("alerts", { view: "transactions" }),
          Flagged: () => drill("alerts"),
          "Pending reviews": () =>
            drill("alerts", { review: "Pending Review" }),
          "Unique accounts": () => drill("accounts"),
          "Cases opened in period": () => drill("cases", { period: "1" }),
        }}
        items={{
          "Unique accounts": directory.data?.total,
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
      <div className="overview lead">
        <section>
          <h3>Transaction activity</h3>
          <small>Source dates · exact counts</small>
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
        {d.score_status !== "unavailable" && <Groups filters={{}} compact />}
      </div>
      <div className="overview">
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
                    onClick={() => drill("alerts", { channel: c.channel })}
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
function Groups({ filters, compact = false }: any) {
  const { p, range, go } = useSpace();
  const offset = compact ? 0 : Number(p.groupPage || 0);
  const q = useData("queue", {
    ...range,
    ...filters,
    hours: p.hours || 24,
    rank: p.rank || "priority",
    offset,
    limit: compact ? 3 : 10,
  });
  const d = q.data;
  return (
    <section>
      <div className="row">
        <b>Review priority</b>
        <select
          aria-label="Rank groups"
          value={p.rank || "priority"}
          onChange={(e) =>
            go(undefined, { rank: e.target.value, groupPage: null })
          }
        >
          <option value="priority">Priority</option>
          <option value="age">Oldest</option>
          <option value="reason">Reason</option>
        </select>
        <select
          aria-label="Group interval"
          value={p.hours || 24}
          onChange={(e) =>
            go(undefined, { hours: e.target.value, groupPage: null })
          }
        >
          {[1, 6, 24, 168].map((n) => (
            <option key={n} value={n}>
              {n} h
            </option>
          ))}
        </select>
      </div>
      <Wait q={q} />
      {d && (
        <>
          <small>
            {d.total} groups · {d.alerts} alerts · {d.transactions} transactions
            · pending +2, repeat +1 · dataset age
          </small>
          {d.items.map((g) => (
            <details key={g.id}>
              <summary>
                {g.priority}/3 · {g.reason} · {g.relation.join(" / ")} ·{" "}
                {g.members.length} alerts · {g.transactions} transfers ·{" "}
                {g.age == null
                  ? "Age unavailable"
                  : Math.floor(g.age / 3600) + " h"}
              </summary>
              <p>
                Exposure unknown · gross movement{" "}
                {Object.entries(g.gross)
                  .map(([c, v]) => cash(v, c))
                  .join(" · ")}
              </p>
              {g.members.map((a) => (
                <button
                  key={a.alert_id}
                  onClick={() =>
                    go("alerts", {
                      tx: a.id,
                      alert: a.alert_id,
                      groups: null,
                      view: null,
                      match: "transaction",
                      q: a.id,
                      offset: null,
                      ...(compact
                        ? {
                            review: null,
                            channel: null,
                            tier: null,
                            bank: null,
                            currency: null,
                          }
                        : {}),
                    })
                  }
                >
                  #{a.alert_id} · {a.src} → {a.dst} · {a.review}
                </button>
              ))}
            </details>
          ))}
          {!compact && (
            <Pager
              q={q}
              offset={offset}
              limit={10}
              set={(groupPage) => go(undefined, { groupPage })}
            />
          )}
        </>
      )}
    </section>
  );
}
export function Alerts() {
  const { p, range, dataset, go } = useSpace(),
    offset = Number(p.offset || 0),
    page = (offset) => go(undefined, { offset }),
    fields = [
      "match",
      "q",
      "channel",
      "currency",
      "bank",
      "tier",
      "review",
      "sort",
      "ascending",
    ],
    filters: any = Object.fromEntries(fields.map((k) => [k, p[k]])),
    raw = p.view === "transactions",
    sample = useData(p.sample ? "sample" : "", {
      ...range,
      ...filters,
      alerts_only: !raw,
      seed: p.sample,
    }),
    q = useData(raw ? "transactions" : "alerts", {
      ...range,
      ...filters,
      offset,
      limit: 15,
    });
  const change = (k, v) =>
    go(undefined, { [k]: v, offset: null, groupPage: null, sample: null });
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
          ...(raw ? {} : { review: outcomes }),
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
            go(undefined, {
              ...Object.fromEntries(fields.map((k) => [k, null])),
              offset: null,
              groupPage: null,
              sample: null,
            });
          }}
        >
          Clear
        </button>
      </div>
      <div className="row">
        <button
          onClick={() =>
            go(undefined, {
              view: raw ? null : "transactions",
              review: null,
              offset: null,
              groups: null,
              sample: null,
            })
          }
        >
          {raw ? "Show flagged only" : "All transactions"}
        </button>
        {!raw && (
          <button onClick={() => change("groups", p.groups ? null : "1")}>
            {p.groups ? "Hide groups" : "Group alerts"}
          </button>
        )}
        <button
          onClick={() =>
            go(undefined, {
              sample: crypto.getRandomValues(new Uint32Array(1))[0],
            })
          }
        >
          Random matching record
        </button>
        {p.sample && <Wait q={sample} />}
        {sample.data &&
          (sample.data.item ? (
            <button onClick={() => go(undefined, { tx: sample.data.item.id })}>
              Inspect #{sample.data.item.id}
            </button>
          ) : (
            <small>No matching records. Clear filters to try again.</small>
          ))}
      </div>
      {!raw && p.groups && <Groups filters={filters} />}
      <div className={p.tx ? "split queue" : "queue"}>
        <section>
          <h3>{raw ? "All transactions" : "Transaction queue"}</h3>
          <small>
            Amounts include currency ·{" "}
            {dataset.startsWith("case")
              ? "Graph evidence only · CTGI unavailable"
              : "CTGI score out of 100"}
          </small>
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
                    <span className="reviewState">
                      {r.alert ? r.review : "—"}
                    </span>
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
    q = p.directory || "",
    match = p.directoryMatch || "contains",
    offset = Number(p.directoryOffset || 0),
    page = (directoryOffset) => go(undefined, { directoryOffset }),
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
            go(undefined, { directory: e.target.value, directoryOffset: null });
          }}
        />
        <select
          aria-label="Account ID match"
          value={match}
          onChange={(e) => {
            go(undefined, {
              directoryMatch: e.target.value,
              directoryOffset: null,
            });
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
                go("accounts", {
                  account: r.account_id,
                  tx: null,
                  directoryOffset: null,
                });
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
  for (const e of [...a.incoming, ...a.outgoing.filter((e) => e.dst !== id)]) {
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
            go("accounts", { account: null, directoryOffset: null });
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
      <section>
        <small>
          {a.limited ? "Partial account sample" : "Retrieved account history"} ·
          ranking for review only
        </small>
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
      <nav className="row">
        {["History", "Counterparties", "Comparison", "Evidence"].map((x) => (
          <button
            key={x}
            onClick={() => {
              const el =
                x === "Comparison"
                  ? document.querySelector<HTMLElement>(
                      '[aria-label="Activity reference"]',
                    )
                  : document.getElementById(x === "Evidence" ? "signals" : x);
              if (
                x === "Evidence" &&
                el?.parentElement instanceof HTMLDetailsElement
              )
                el.parentElement.open = true;
              el?.focus();
              el?.scrollIntoView();
            }}
          >
            {x}
          </button>
        ))}
      </nav>
      <div id="Evidence" tabIndex={-1}>
        <span id="Comparison" tabIndex={-1} />{" "}
        <EvidencePanel kind="account" id={id} key={id} />
      </div>{" "}
      <div className="overview">
        <section id="History" tabIndex={-1}>
          <h3>
            Account activity ·{" "}
            {a.limited ? "bounded sample" : "retrieved history"}
          </h3>
          <Activity rows={Object.values(days)} />
          <h4>Adjacent windows · source clock · end excluded</h4>
          {(!a.windows?.length ||
            a.windows[0].count < 3 ||
            a.windows[0].days < 7) && (
            <p>Insufficient history for a reliable baseline</p>
          )}
          <div className="measures">
            {Object.entries({
              "Source period": (w) => stamp(w.start) + " – " + stamp(w.end),
              Events: (w) => num(w.count),
              "Observed dates": (w) => num(w.days),
              "Events per date": (w) => w.rate?.toFixed(2) ?? "Unknown",
              "External peers": (w) => w.peers,
              Alerts: (w) => w.alerts.length,
              "First / last seen": (w) =>
                w.count ? stamp(w.first) + " – " + stamp(w.last) : "No events",
              ...Object.fromEntries(
                ["incoming", "outgoing"].map((k) => [
                  readable(k),
                  (w) =>
                    Object.entries(w[k] ?? {})
                      .map(([c, v]) => cash(v, c))
                      .join(" · ") || "No external movement",
                ]),
              ),
            }).map(([name, show]) => (
              <div key={name}>
                <b>{name}</b>
                {a.windows?.map((w, i) => (
                  <div key={i}>
                    <small>{i ? "Recent" : "Historical"}</small> {show(w)}
                  </div>
                ))}
              </div>
            ))}
          </div>
          <p>Opening balances unknown.</p>
          <div className="windows">
            {a.windows?.map((w, i) => (
              <div key={i}>
                <b>{i ? "Recent" : "Historical"}</b>
                {w.count > 0 && (
                  <>
                    {" "}
                    <p>
                      Role hypothesis ·{" "}
                      {w.recipients > w.senders
                        ? "sender"
                        : w.recipients < w.senders
                          ? "receiver"
                          : "mixed or unclear"}{" "}
                      · {w.recipients} outbound vs {w.senders} inbound. Inspect
                      both directions.
                    </p>
                    {Array.from(
                      new Set<number>([...w.examples, ...w.alerts]),
                    ).map((t) => (
                      <button key={t} onClick={() => go("alerts", { tx: t })}>
                        #{t}
                        {w.alerts.includes(t) ? " flagged" : ""}
                      </button>
                    ))}
                  </>
                )}
              </div>
            ))}
          </div>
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
        <section id="Counterparties" tabIndex={-1}>
          <h3>Top counterparties</h3>
          <Wait q={peers} />
          <Table
            rows={peers.data?.items}
            cols={{ Account: "peer", Events: "events" }}
            on={(r) => {
              go("accounts", {
                account: r.peer,
                tx: null,
                directoryOffset: null,
              });
            }}
          />
        </section>
      </div>
    </>
  );
}
