import { useState } from "react";
import { useData, stamp, num, cash } from "../api/client";
import { useSpace } from "../store/workspace";

type Source =
  "account" | "transaction" | "alert" | "trace" | "investigation" | "case";
type Metric = {
  name: string;
  observed: string;
  reference: string;
  count: number;
  start: number;
  end: number;
  status: "matched" | "contradictory" | "unknown";
  explanation: string;
};
type Comparison = {
  version: string;
  rationale: string;
  periods: number[];
  counts: number[];
  metrics: Metric[];
  overlap: string[];
  coverage: string;
};
type Item = {
  id: string;
  ref: string;
  source: Source;
  subject: string;
  stale: boolean;
  category: string;
  basis: string;
  fact: string;
  revision: string;
  observed_at: number | null;
  method: string;
  limitations: string;
  verification: string;
};
type Bundle = {
  version: string;
  revision: string;
  dataset: string;
  as_of: number | null;
  coverage: string;
  items: Item[];
  comparison?: Comparison;
};

function evidenceType(i: Item) {
  if (i.category === "mitigating") return "Potential mitigating context";
  if (i.category === "missing") return "Missing information";
  if (i.category === "verify") return "Recommended verification";
  if (i.basis === "observation") return "Observed facts";
  if (i.basis === "analyst") return "Reported information";
  if (i.basis === "model") return "Model interpretation";
  if (i.method === "Bounded graph motif") return "Suspicious indicators";
  return "Derived calculations";
}

function References({ comparison: c }: { comparison: Comparison }) {
  return (
    <div data-testid="comparison">
      <p>{c.rationale}</p>
      <small>
        {c.version} · {c.coverage} · source clock · end excluded
      </small>
      <p>
        Earlier {stamp(c.periods[0])} to {stamp(c.periods[1])} · {c.counts[0]}{" "}
        events
        <br />
        Current {stamp(c.periods[1])} to {stamp(c.periods[2])} · {c.counts[1]}{" "}
        events
      </p>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              <th>Signal</th>
              <th>Observed</th>
              <th>Reference assumption</th>
              <th>Result</th>
            </tr>
          </thead>
          <tbody>
            {c.metrics.map((m) => (
              <tr key={m.name}>
                <td>{m.name}</td>
                <td>{m.observed}</td>
                <td>{m.reference}</td>
                <td>
                  <b>{m.status}</b>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <details>
        <summary>Reasons and coverage by signal</summary>
        {c.metrics.map((m) => (
          <p key={m.name}>
            <b>{m.name}</b> · {m.explanation}
            <br />
            <small>
              {stamp(m.start)} to {stamp(m.end)} · {m.count} transfers
            </small>
          </p>
        ))}
      </details>
      <p>
        Possible overlap · {c.overlap.join(" / ")}. Compare manually. No
        identity or intent is established.
      </p>
    </div>
  );
}

export function EvidencePanel({
  kind,
  id,
}: {
  kind: Source;
  id: string | number;
}) {
  const { p, go, range } = useSpace();
  const account = kind === "account";
  const [open, set] = useState(false);
  const profile = account ? p.reference : undefined;
  const options = useData(account ? "references" : "");
  const query = useData(open || profile ? "evidence" : "", {
    ...range,
    kind,
    ref: String(id),
    profile,
  });
  const bundle: Bundle | undefined = query.isError ? undefined : query.data;
  const source = (item: Item) => {
    const [page, k] = {
      account: ["accounts", "account"],
      transaction: ["alerts", "tx"],
      alert: ["alerts", "tx"],
      trace: ["trails", "trace"],
      investigation: ["network", "graph"],
      case: ["cases", "case"],
    }[item.source];
    go(page, { [k]: item.ref, reference: null });
  };
    const groups = ["Observed facts", "Reported information", "Derived calculations",
      "Suspicious indicators", "Model interpretation", "Potential mitigating context",
      "Missing information", "Recommended verification"];
  return (
    <section style={{ minWidth: 0, overflowWrap: "anywhere" }}>
      {account && (
        <>
          <h3>Legitimate activity comparison</h3>
          <p>
            Illustrative synthetic references only. Similarity does not verify a
            business or clear an alert.
          </p>
          {options.error && (
            <p role="alert">References unavailable · {options.error.message}</p>
          )}
          <select
            aria-label="Activity reference"
            value={profile || ""}
            onChange={(e) => go(undefined, { reference: e.target.value })}
          >
            <option value="">Select a reference</option>
            {options.data?.items.map((o: { id: string; title: string }) => (
              <option key={o.id} value={o.id}>
                {o.title}
              </option>
            ))}
          </select>
          {profile && bundle?.comparison && (
            <References comparison={bundle.comparison} />
          )}
        </>
      )}
      {(open || profile) && query.isLoading && (
        <p role="status">Retrieving evidence…</p>
      )}
      {(open || profile) && query.error && (
        <p role="alert">
          {query.error.message}{" "}
          <button onClick={() => query.refetch()}>Retry evidence</button>
        </p>
      )}
      <details onToggle={(e) => set(e.currentTarget.open)}>
        <summary id="signals">Evidence and uncertainty</summary>
        {open && bundle && (
          <>
            <small>
              {bundle.dataset} · {bundle.revision} · {bundle.version} ·{" "}
              {bundle.coverage} ·{" "}
              {bundle.as_of != null
                ? stamp(bundle.as_of)
                : "See individual dates"}
            </small>
            <p>
              Support identifies records to review. Model shifts explain model
              behaviour only. A matching reference does not confirm legitimacy.
            </p>
              {groups.map((title) => {
                const group = bundle.items.filter((i) => evidenceType(i) === title);
                if (!group.length) return null;
              return (
                  <div key={title}>
                  <h4>
                    {title} · {group.length}
                  </h4>
                  {!group.length && <small>No retrieved items</small>}
                  {group.map((i) => (
                    <details key={i.id}>
                      <summary>
                        {i.stale && <b>Stale source · </b>}
                        {i.fact}
                      </summary>
                      <p>
                        {i.basis} · {i.verification} · {i.method} ·{" "}
                        {i.observed_at != null
                          ? stamp(i.observed_at)
                          : "Time unavailable"}
                      </p>
                      <small>
                        {i.id} · {i.revision} · {i.limitations}
                      </small>
                      {!i.stale &&
                        !(String(id) === i.ref && kind === i.source) && (
                          <button onClick={() => source(i)}>
                            Open {i.subject}
                          </button>
                        )}
                    </details>
                  ))}
                </div>
              );
            })}
          </>
        )}
      </details>
    </section>
  );
}

type Point = {
  model: string;
  cutoff: number;
  n: number;
  tp: number;
  fp: number;
  fn: number;
  tn: number;
  precision: number | null;
  recall: number | null;
  alerts: number;
  false_alerts: number;
  misses: number;
  workload: number;
  capacity: number;
  excess: number;
  full_cost: number;
  limited_cost: number;
};
type Impact = {
  version: string;
  artifact: string;
  coverage: string;
  comparable: boolean;
  warning: string | null;
  points: Point[];
};
const defaults = {
  volume: "100000",
  analysts: "5",
  hours: "8",
  minutes: "10",
  cost: "100",
};
const titles = {
  volume: "Daily transactions",
  analysts: "Analysts",
  hours: "Hours per analyst",
  minutes: "Minutes per review",
  cost: "Cost per review (₹)",
};
const ratio = (n: number | null) =>
  n == null ? "Unavailable" : num(n * 100) + "%";
const estimate = (n: number) => Number.isFinite(n)
  ? n.toLocaleString("en-IN", { maximumFractionDigits: 2 }) : "Unavailable";
export function Simulator() {
  const { p } = useSpace();
  const [values, set] = useState(defaults);
  const [active, show] = useState(p.journey === "impact");
  const valid = Object.entries(values).every(
    ([k, s]) =>
      s.trim() !== "" &&
      Number.isFinite(+s) &&
      +s >= 0 &&
      +s <=
        { volume: 1e12, analysts: 1e7, hours: 24, minutes: 1440, cost: 1e9 }[
          k
        ] &&
      (k !== "analysts" || Number.isInteger(+s)) &&
      (k !== "minutes" || +s >= 0.001),
  );
  const q = useData(active && valid ? "evaluation/impact" : "", values);
  const d: Impact | undefined =
    active && valid && !q.error ? q.data : undefined;
  const [b, c] = d?.points ?? [];
  const max = Math.max(
    1,
    ...(d?.points.flatMap((r) => [r.capacity, r.alerts]) || []),
  );
  return (
    <section style={{ minWidth: 0 }}>
      <details open={active} onToggle={(e) => show(e.currentTarget.open)}>
        <summary>Investigation impact simulator</summary>
        <h3>Daily operating assumptions</h3>
        <p>
          Illustrative daily projections on synthetic test results. Assumes the
          same prevalence and error rates, one review per alert and identical
          review effort. Grouped cases require measured conversion data.
        </p>
        <div className="filters">
          {["Benchmark projection", "Review staffing and costs"].map(
            (group, i) => (
              <fieldset key={group}>
                <legend>{group}</legend>
                <div className="filters">
                  {Object.entries(titles)
                    .filter(([k]) => (i ? k !== "volume" : k === "volume"))
                    .map(([key, title]) => (
                      <label key={key}>
                        {title}
                        <br />
                        <input
                          type="number"
                          aria-label={title}
                          min={key === "minutes" ? 0.001 : 0}
                          step={key === "analysts" ? 1 : "any"}
                          value={values[key]}
                          onChange={(e) =>
                            set({ ...values, [key]: e.target.value })
                          }
                        />
                      </label>
                    ))}
                </div>
              </fieldset>
            ),
          )}
          <button onClick={() => set(defaults)}>Reset assumptions</button>
        </div>
        {!valid && (
          <p role="alert">
            Invalid assumptions. Use nonnegative finite values, whole analysts,
            at most 24 hours and 0.001–1,440 minutes.
          </p>
        )}
        {valid && q.isLoading && <p>Calculating…</p>}
        {valid && q.error && (
          <p role="alert">
            Calculation unavailable · {q.error.message}{" "}
            <button onClick={() => q.refetch()}>Retry calculation</button>
          </p>
        )}
        {d && (
          <div data-testid="impact">
            <h3>
              Illustrative workload · changing inputs leaves benchmark scores
              fixed
            </h3>
            <small>
              {d.coverage} · {d.artifact} · {d.version} · positive = laundering
              transaction. One frozen score ≥ cutoff per model. No other
              held-out thresholds supported.
            </small>
            {d.warning && <p role="alert">{d.warning}</p>}
            {d.points.length > 0 && (
              <>
                <h4>Daily reviews needed and available</h4>
                {d.points.map((r) => (
                  <div key={r.model}>
                    <div>
                      {r.model} alerts · ≈ {estimate(r.alerts)}{" "}
                      <meter
                        aria-label={r.model + " alerts"}
                        min={0}
                        max={max}
                        value={r.alerts}
                        style={{ width: "45%" }}
                      />
                    </div>
                    <div>
                      Capacity · {num(r.capacity)}{" "}
                      <meter
                        aria-label={r.model + " capacity"}
                        min={0}
                        max={max}
                        value={r.capacity}
                        style={{ width: "45%" }}
                      />
                    </div>
                    <p>
                      {r.model} needs {estimate(r.workload)} review hours.{" "}
                      {r.excess > 0
                        ? estimate(r.excess) + " estimated alerts exceed today's capacity."
                        : "All projected alerts fit today's capacity."}{" "}
                      No prior backlog included.
                    </p>
                  </div>
                ))}
                <div className="scroll">
                  <table>
                    <thead>
                      <tr>
                        <th>Measure</th>
                        {d.points.map((r) => (
                          <th key={r.model}>{r.model}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {Object.entries({
                        "Frozen cutoff": (r: Point) => String(r.cutoff),
                        "Test rows": (r: Point) => num(r.n),
                        "TP / FP / FN / TN": (r: Point) =>
                          [r.tp, r.fp, r.fn, r.tn].map(num).join(" / "),
                        Precision: (r: Point) => ratio(r.precision),
                        Recall: (r: Point) => ratio(r.recall),
                        "Estimated alerts per day": (r: Point) => estimate(r.alerts),
                        "Estimated false alerts": (r: Point) => estimate(r.false_alerts),
                        "Estimated missed positives": (r: Point) => estimate(r.misses),
                        "Same-day excess": (r: Point) => estimate(r.excess),
                        "Full review cost": (r: Point) =>
                          cash(r.full_cost, "INR"),
                        "Capacity-limited cost": (r: Point) =>
                          cash(r.limited_cost, "INR"),
                      }).map(([label, fn]) => (
                        <tr key={label}>
                          <td>{label}</td>
                          {d.points.map((r) => (
                            <td key={r.model}>{fn(r)}</td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                {d.comparable && b && c && (
                  <p>
                    CTGI minus BGT per day ·{" "}
                    {estimate(c.false_alerts - b.false_alerts)} false alerts and{" "}
                    {estimate(c.misses - b.misses)} misses. Higher precision can
                    coincide with more misses when a smaller share of flagged
                    transfers are false alarms but fewer positives are flagged.
                  </p>
                )}
              </>
            )}
          </div>
        )}
      </details>
    </section>
  );
}
