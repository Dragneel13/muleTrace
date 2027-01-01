import { EvidencePanel } from "../components/Intelligence";
import { useState } from "react";
import { useData, outcomes, url } from "../api/client";
import { useSpace } from "../store/workspace";
import {
  Wait,
  Table,
  Pager,
  Action,
  Facts,
  Save,
  Choices,
} from "../components/shared";
const statuses = ["Open", "Under Review", "Escalated", "Closed"];
export function Cases() {
  const { dataset, p, go, range } = useSpace(),
    [q, set] = useState(""),
    [offset, page] = useState(0),
    [status, filter] = useState("All statuses");
  const list = useData("cases", {
      dataset,
      ...(p.period ? range : {}),
      limit: 15,
      offset,
      q,
      status: status === "All statuses" ? undefined : status,
    }),
    path = "cases/" + p.case,
    detail = useData(p.case ? path : ""),
    c = detail.data?.dataset === dataset ? detail.data : null;
  return (
    <>
      {p.period && (
        <button onClick={() => go("cases", { period: null })}>
          Showing cases opened in period · Show all dates
        </button>
      )}
      <div className="row">
        <input
          aria-label="Case search"
          placeholder="Search cases"
          onChange={(e) => {
            set(e.target.value);
            page(0);
          }}
        />
        <Choices
          aria-label="Case status"
          options={["All statuses", ...statuses]}
          onChange={(e) => {
            filter(e.target.value);
            page(0);
          }}
        />
        {p.case && (
          <button onClick={() => go("cases", { case: null, saved: null })}>
            All cases
          </button>
        )}
        {p.tx && <Save kind="transaction" id={p.tx} />}
      </div>
      <Wait q={list} />
      <Wait q={detail} />
      {!p.case && list.data && (
        <section>
          <Table
            cols={{
              Case: (r) => r.body.title,
              Status: (r) => r.body.status,
              Priority: (r) => r.body.priority,
              Created: "created",
              Analyst: "actor",
            }}
            rows={list.data.items}
            on={(r) => go("cases", { case: r.id, saved: null })}
          />
          <Pager q={list} offset={offset} set={page} />
        </section>
      )}
      {c && c.dataset === dataset && (
        <div className="grid2" key={c.id}>
          <section>
            <small>
              {p.saved} · {c.id}
            </small>
            <h2>{c.body.title}</h2>
            <p>
              {c.body.status} · {c.body.priority} priority
            </p>
            <p>
              Snapshot · {c.evidence.length} saved items · {c.id.slice(0, 8)} ·{" "}
              {dataset}
            </p>
            <a href={url(path + "/report.pdf")} download={"case-" + c.id + ".pdf"}>Download investigation report (PDF) ↓</a>{" "}
              <a href={url(path + "/export")} download={"case-" + c.id + ".json"}>
              Export evidence package ↓
            </a>
            <h3>Analyst decision</h3>
            <Action
              path={path}
              method="PATCH"
              options={statuses}
              name="status"
              label="Update status"
              confirm
            />
            <Action
              path={path}
              method="PATCH"
              options={["Low", "Medium", "High"]}
              name="priority"
              label="Update priority"
              confirm
            />
            <h3>Attached evidence</h3>
            <EvidencePanel kind="case" id={c.id} key={c.id} />
            {c.entities.map(({ body: b, id }) => (
              <button
                key={id}
                onClick={() => {
                  const k =
                    {
                      investigation: "graph",
                      trace: "trace",
                      account: "account",
                    }[b.kind] || "tx";
                  go(
                    { graph: "network", trace: "trails", account: "accounts" }[
                      k
                    ] || "alerts",
                    { [k]: b.ref },
                  );
                }}
              >
                {b.kind} · {b.ref.slice(0, 12)}
              </button>
            ))}
            {c.evidence.map((r) => (
              <details key={r.id}>
                <summary>Snapshot · {r.created}</summary>
                <pre>{JSON.stringify(r.body, null, 2)}</pre>
              </details>
            ))}
          </section>
          <section>
            <h3>Analyst notes</h3>
            <Action path={path + "/notes"} label="Add note" />
            {c.notes.map((n) => (
              <p key={n.id} style={{ whiteSpace: "pre-wrap" }}>
                {n.body.reason}
              </p>
            ))}
            <h3>Review decision</h3>
            <Action
              path={path + "/decisions"}
              options={outcomes}
              label="Record decision"
              confirm
            />
            {c.decisions.map((n) => (
              <p key={n.id}>
                {n.body.outcome} · {n.body.reason}
              </p>
            ))}
            <h3>Audit history · UTC</h3>
            <ol className="audit">
              {[...c.audit]
                .sort((a, b) => a.created.localeCompare(b.created))
                .map((n) => (
                  <li key={n.id}>
                    <time>{n.created.replace("T", " ").slice(0, 19)} UTC</time>
                    <h4>{n.body.action}</h4>
                    {n.body.reason}
                    <small>{n.actor}</small>
                  </li>
                ))}
            </ol>
          </section>
        </div>
      )}
    </>
  );
}
