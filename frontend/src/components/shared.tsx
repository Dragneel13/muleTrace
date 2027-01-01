import { EvidencePanel } from "../components/Intelligence";
import { useState, useRef, useEffect } from "react";
import { useMutation } from "@tanstack/react-query";
import {
  api,
  cache,
  num,
  cash,
  stamp,
  outcomes,
  useData,
  Entity,
} from "../api/client";
import { useSpace } from "../store/workspace";
import { X, FolderPlus, ArrowUpRight } from "lucide-react";
export function Wait({ q }: any) {
  return q.isError ? (
    <p role="alert">
      {q.error.message} <button onClick={() => q.refetch()}>Retry</button>
    </p>
  ) : q.isLoading ? (
    <p role="status">Loading records…</p>
  ) : null;
}
export function Empty() {
  return <p className="empty">No matching records</p>;
}
export function Stats({ items, actions }: any) {
  return (
    <section className="stats">
      {Object.entries(items).map(([k, v]: any) => (
        <div key={k}>
          <small>
            {actions?.[k] ? <button onClick={actions[k]}>{k}</button> : k}
          </small>
          <strong>
            {typeof v === "number" ? num(v) : (v ?? "Unavailable")}
          </strong>
        </div>
      ))}
    </section>
  );
}
export function Facts({ items }: any) {
  return (
    <dl>
      {Object.entries(items).map(([k, v]: any) => (
        <div key={k}>
          <dt>{readable(k)}</dt>
          <dd>
            {v == null
              ? "Unavailable"
              : Array.isArray(v)
                ? v
                    .map((i) =>
                      typeof i === "object"
                        ? JSON.stringify(i)
                        : k === "patterns"
                          ? readable(i)
                          : i,
                    )
                    .join(", ") || "None"
                : typeof v === "object"
                  ? Object.entries(v)
                      .map(([name, x]) => readable(name) + " · " + x)
                      .join(", ") || "None"
                  : k === "type"
                    ? readable(String(v))
                    : String(v)}
          </dd>
        </div>
      ))}
    </dl>
  );
}
export function Table({ cols, rows, on, selected }: any) {
  const [sort, order] = useState<{ key: string; dir: number }>();
  const value = (r, k) => {
    const col = cols[k];
    const raw =
      typeof col === "string"
        ? r[col]
        : ((
            {
              Amount: r.amount,
              CTGI: r.risk_score,
              Review: r.review,
              Time: r.ts,
              "Event time": r.ts,
              Allocated: r.allocated,
              Observed: r.observed,
            } as any
          )[k] ?? col(r));
    return raw?.props?.children ?? raw ?? "";
  };
  if (!rows?.length) return <Empty />;
  const sorted =
    sort && cols[sort.key]
      ? [...rows].sort((a, b) => {
          const x = value(a, sort.key),
            y = value(b, sort.key);
          return (
            sort.dir *
            (typeof x === "number" && typeof y === "number"
              ? x - y
              : String(x).localeCompare(String(y), "en", { numeric: true }))
          );
        })
      : rows;
  return (
    <div
      className="scroll"
      tabIndex={0}
      role="region"
      aria-label="Records · sort visible rows by column"
    >
      <table>
        <thead>
          <tr>
            {Object.keys(cols).map((k) => (
              <th
                key={k}
                aria-sort={
                  sort?.key === k
                    ? sort.dir === 1
                      ? "ascending"
                      : "descending"
                    : "none"
                }
              >
                {["Action", "Details"].includes(k) ? (
                  k
                ) : (
                  <button
                    title="Sort visible rows"
                    onClick={() =>
                      order({ key: k, dir: sort?.key === k ? -sort.dir : 1 })
                    }
                  >
                    {k} {sort?.key === k ? (sort.dir === 1 ? "↑" : "↓") : "↕"}
                  </button>
                )}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {sorted.map((r, j) => (
            <tr
              key={j}
              className={selected?.(r) ? "chosen" : ""}
              tabIndex={on ? 0 : undefined}
              onClick={() => on?.(r)}
              onKeyDown={(e) => {
                if (
                  e.target === e.currentTarget &&
                  (e.key === "Enter" || e.key === " ")
                ) {
                  e.preventDefault();
                  on?.(r);
                }
              }}
            >
              {Object.entries(cols).map(([k, v]: any) => (
                <td key={k}>
                  {(typeof v === "function" ? v(r) : r[v]) ?? "—"}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
export function Pager({ q, set, offset, limit = 15 }: any) {
  return (
    <div className="row pager">
      <small>
        {num(q.data?.total)} records · page {1 + offset / limit}
      </small>
      <button disabled={!offset} onClick={() => set(offset - limit)}>
        Previous
      </button>
      <button
        disabled={offset + limit >= (q.data?.total || 0)}
        onClick={() => set(offset + limit)}
      >
        Next
      </button>
    </div>
  );
}
import { readable } from "../api/client";
export function Events({
  rows,
  on,
  selected,
  extra = {},
  priority = false,
}: any) {
  const { go } = useSpace();
  return (
    <Table
      rows={rows}
      selected={selected}
      on={on || ((r) => go("alerts", { tx: r.id }))}
      cols={{
        ID: "id",
        Amount: (r) => <strong>{cash(r.amount, r.currency)}</strong>,
        ...(priority
          ? {
              Reason: (r) =>
                r.alert ? (
                  <span>
                    CTGI alert
                    <br />
                    Frozen threshold met
                  </span>
                ) : r.risk_score == null ? (
                  "Graph evidence only"
                ) : (
                  "Below cutoff"
                ),
              Priority: (r) => r.tier || "Unavailable",
              ...extra,
              Action: (r) => (
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    go("alerts", { tx: r.id });
                  }}
                >
                  Inspect
                </button>
              ),
              Details: (r) => (
                <details onClick={(e) => e.stopPropagation()}>
                  <summary>Transfer</summary>
                  {r.src} → {r.dst}
                  <br />
                  {r.channel} · {stamp(r.ts)}
                </details>
              ),
            }
          : {
              ...extra,
              "Event time": (r) => stamp(r.ts),
              Sender: "src",
              Receiver: "dst",
              Channel: "channel",
            }),
      }}
    />
  );
}
export function Choices({ options, ...rest }: any) {
  return (
    <select {...rest}>
      {options.map((x) => (
        <option key={x}>{x}</option>
      ))}
    </select>
  );
}
export function Save({
  kind,
  id,
}: {
  kind: Entity["kind"];
  id: string | number;
}) {
  const { p, go, dataset, range } = useSpace(),
    [open, set] = useState(false),
    [destination, pick] = useState(p.case || "");
  const [search, searchCases] = useState(""),
    [offset, page] = useState(0);
  const trigger = useRef<HTMLButtonElement>(null);
  const dismiss = () => {
    set(false);
    trigger.current?.focus();
  };
  const dialog = useRef<HTMLFormElement>(null);
  useEffect(() => {
    if (open) dialog.current?.querySelector("input")?.focus();
  }, [open]);
  const cases = useData(open ? "cases" : "", {
    dataset,
    limit: 15,
    q: search,
    offset,
  });
  const m = useMutation({
    mutationFn: (f: any) => {
      const base = {
        ref: String(id),
        kind,
        reason: f.reason,
        ...(kind === "account"
          ? { profile: p.reference, start: range.start, end: range.end }
          : {}),
      };
      return destination
        ? api("cases/" + destination + "/entities", {}, base)
        : api("cases", {}, { ...base, title: f.title, dataset });
    },
    onSuccess: (r) => {
      cache.invalidateQueries();
      go("cases", {
        case: r.id,
        saved: "Evidence saved",
        guide: p.guide === "4" ? "5" : null,
      });
    },
  });
  return (
    <>
      <button ref={trigger} onClick={() => set(true)}>
        <FolderPlus size={15} />
        Save to case
      </button>
      {open && (
        <div className="shade">
          <form
            role="dialog"
            ref={dialog}
            aria-modal="true"
            aria-label="Save evidence"
            onKeyDown={(e) => {
              if (e.key === "Escape" && !m.isPending) {
                e.stopPropagation();
                dismiss();
              }
            }}
            className="panel modal"
            onSubmit={(e) => {
              e.preventDefault();
              m.mutate(Object.fromEntries(new FormData(e.currentTarget)));
            }}
          >
            <div className="row">
              <h3>
                Save {kind} · {String(id).slice(0, 10)}
              </h3>
              <button
                type="button"
                aria-label="Close"
                disabled={m.isPending}
                onClick={dismiss}
              >
                <X />
              </button>
            </div>
            <input
              aria-label="Find existing case"
              placeholder="Search all cases"
              value={search}
              onChange={(e) => {
                searchCases(e.target.value);
                pick("");
                page(0);
              }}
            />
            <Wait q={cases} />
            {cases.data && (
              <div className="row">
                <button
                  type="button"
                  disabled={!offset}
                  onClick={() => {
                    pick("");
                    page(offset - 15);
                  }}
                >
                  Previous cases
                </button>
                {offset / 15 + 1} /{" "}
                {Math.max(1, Math.ceil(cases.data.total / 15))}
                <button
                  type="button"
                  disabled={offset + 15 >= cases.data.total}
                  onClick={() => {
                    pick("");
                    page(offset + 15);
                  }}
                >
                  More cases
                </button>
              </div>
            )}
            {cases.data && !cases.isFetching && (
              <>
                <label>
                  Destination
                  <select
                    name="key"
                    value={destination}
                    onChange={(e) => pick(e.target.value)}
                  >
                    <option value="">New case</option>
                    {destination &&
                      !cases.data.items.some((r) => r.id === destination) && (
                        <option value={destination}>
                          Active case {destination.slice(0, 8)}
                        </option>
                      )}
                    {cases.data.items.map((r) => (
                      <option key={r.id} value={r.id}>
                        {r.body.title}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  New case title
                  <input
                    name="title"
                    defaultValue={p.guide ? "Reported payment review" : ""}
                    required
                    disabled={!!destination}
                  />
                </label>
                <label>
                  Evidence reason
                  <input
                    name="reason"
                    defaultValue={
                      p.guide
                        ? "Review simulated payment allocation and verify opening balances"
                        : ""
                    }
                    required
                  />
                </label>
                <button className="primary" disabled={m.isPending}>
                  Confirm save
                </button>
              </>
            )}
            <p>{m.error?.message}</p>
          </form>
        </div>
      )}
    </>
  );
}
export function Action({
  path,
  params = {},
  method = "POST",
  options,
  name = "outcome",
  label,
  confirm = false,
}: any) {
  const { notes, dataset } = useSpace();
  const draftKey = dataset + "/" + path + "/" + label;
  const reason = useRef<HTMLInputElement>(null);
  const m = useMutation({
    mutationFn: (body: any) => api(path, params, body, method),
    onSuccess: () => {
      notes.delete(draftKey);
      if (reason.current) reason.current.value = "";
      return cache.invalidateQueries();
    },
  });
  return (
    <form
      className="row"
      onSubmit={(e) => {
        e.preventDefault();
        if (!confirm || window.confirm("Confirm " + label + "?"))
          m.mutate(Object.fromEntries(new FormData(e.currentTarget)));
      }}
    >
      {options && <Choices aria-label={name} name={name} options={options} />}
      <input
        name="reason"
        aria-label={label + " reason"}
        ref={reason}
        key={draftKey}
        defaultValue={notes.get(draftKey) || ""}
        onChange={(e) => {
          if (label === "Add note") notes.set(draftKey, e.target.value);
        }}
        required
        placeholder={
          label === "Add note" ? "Analyst note" : "Reason for decision"
        }
      />
      <button disabled={m.isPending}>{label}</button>
      <small role="status">
        {m.error?.message || (m.isSuccess ? "Saved" : "")}
      </small>
    </form>
  );
}
export function Evidence({ id, close }: any) {
  const { dataset, go } = useSpace(),
    q = useData("transactions/" + id, { dataset }),
    a = q.data,
    e = a?.transaction,
    s = useData(
      e?.risk_score != null ? "transactions/" + id + "/explanation" : "",
      { dataset },
    );
  return (
    <section className="inspector">
      <div className="row">
        <h3>Transaction #{id}</h3>
        {close && (
          <button aria-label="Close inspector" onClick={close}>
            <X size={16} />
          </button>
        )}
      </div>
      <Wait q={q} />
      {e && (
        <>
          <h2>{cash(e.amount, e.currency)}</h2>
          <small>
            {stamp(e.ts)} · {e.channel}
          </small>
          <Facts
            items={{
              CTGI: e.risk_score?.toFixed(2),
              Tier: e.tier,
              Source: e.provenance,
              Partition: e.partition_name,
              Model: e.model_version,
              Review: a.review,
            }}
          />
          {["src", "dst"].map((k) => (
            <button
              key={k}
              onClick={() =>
                go("accounts", { account: e[k], tx: id, graph: null })
              }
            >
              {k === "src" ? "Sender" : "Receiver"} {e[k]}{" "}
              <ArrowUpRight size={14} />
            </button>
          ))}
          <div className="row">
            <button
              onClick={() =>
                go("network", {
                  tx: id,
                  account: e.src,
                  graph: null,
                  seed: "transaction",
                })
              }
            >
              Open network
            </button>
            <button
              onClick={() =>
                go("trails", { tx: id, trace: null, seed: "transaction" })
              }
            >
              Trace funds
            </button>
            <Save kind={e.alert ? "alert" : "transaction"} id={id} />
          </div>
          <EvidencePanel kind={e.alert ? "alert" : "transaction"} id={id} />
          <p>
            {a.patterns.map((v) => readable(v.type)).join(", ") ||
              "No local pattern returned"}{" "}
            {a.limited ? "· Limited scope" : ""}
          </p>
          {e.alert && (
            <Action
              path={"alerts/" + id + "/reviews"}
              params={{ dataset }}
              label="Record review"
              options={outcomes}
              confirm
            />
          )}
          <h3>Model contributions</h3>
          <small>
            Margin shifts from source features. Scores do not establish guilt.
          </small>
          <Wait q={s} />
          {s.data?.status === "unavailable" && <p>{s.data.reason}</p>}
          {s.data?.increasing &&
            ["increasing", "decreasing"].map((k) => (
              <div key={k}>
                <h4>{k}</h4>
                {s.data[k].map((v) => (
                  <div className="factor" key={v.feature}>
                    <span>
                      {readable(v.feature)} · {num(v.value)}
                    </span>
                    <b className={v.contribution > 0 ? "red" : ""}>
                      {v.contribution > 0 ? "+" : ""}
                      {v.contribution.toFixed(3)}
                    </b>
                  </div>
                ))}
              </div>
            ))}
          {e.risk_score == null && <p>Graph assessment only</p>}
        </>
      )}
    </section>
  );
}
