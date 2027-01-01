import { EvidencePanel } from "../components/Intelligence";
import { linkHorizontal } from "d3-shape";
import { useState } from "react";
import { useData, cash, stamp } from "../api/client";
import { Save, Wait, Table, Stats, Facts } from "../components/shared";
import { useSpace } from "../store/workspace";
import { Controls } from "../features/Controls";
function Flow({ d, select }: any) {
  const reverse = d.direction === "backward",
    groups = new Map();
  for (const l of d.links)
    for (const part of l.parts) {
      const hop = part.path.length - 1,
        key = hop + ":" + l.id;
      const g = groups.get(key) || { l, hop, v: 0 };
      g.v += Number(part.amount);
      groups.set(key, g);
    }
  const links = [...groups.values()],
    layers: string[][] = [];
  for (const { l, hop } of links) {
    for (const [i, id] of [
      [hop, reverse ? l.dst : l.src],
      [hop + 1, reverse ? l.src : l.dst],
    ] as any) {
      layers[i] ??= [];
      if (!layers[i].includes(id)) layers[i].push(id);
    }
  }
  if (!links.length) return <p>No eligible allocation in this window.</p>;
  const gap = Math.max(
    236,
    ...links.map(({ v }) => 140 + cash(v, d.currency).length * 8),
  );
  const width = (layers.length - 1) * gap + 170;

  const labels = new Map<number, number[]>();
  const point = (i, id) => [85 + i * gap, 65 + layers[i].indexOf(id) * 68];
  const positions = links.map(({ l, hop }) => {
    const y =
      (point(hop, reverse ? l.dst : l.src)[1] +
        point(hop + 1, reverse ? l.src : l.dst)[1]) /
      2;
    const x = 85 + gap * (hop + 0.5);
    const used = labels.get(hop) ?? [];
    let labelY = y;
    while (used.some((v) => Math.abs(v - labelY) < 16)) labelY += 17;
    used.push(labelY);
    labels.set(hop, used);
    return { x, labelY };
  });
  const height = Math.max(
    ...positions.map((p) => p.labelY + 28),
    Math.max(...layers.map((a) => a.length)) * 68 + 55,
  );
  const path: any = linkHorizontal();
  return (
    <div className="scroll">
      <svg
        width={width}
        viewBox={`0 0 ${width} ${height}`}
        style={{ maxWidth: "100%", minWidth: width * 0.84, height: "auto" }}
        aria-label="FIFO flows by hop"
      >
        {links.map(({ l, v, hop }, j) => (
          <path
            key={j}
            d={path({
              source: point(hop, reverse ? l.dst : l.src),
              target: point(hop + 1, reverse ? l.src : l.dst),
            })}
            stroke="#28765b"
            opacity=".55"
            fill="none"
            strokeWidth={Math.max(1, (30 * v) / +d.reported)}
            onClick={() => select(l)}
          >
            <title>
              #{l.id} · {cash(v, d.currency)}
            </title>
          </path>
        ))}
        {links.map(({ l, v, hop }, j) => {
          const { x, labelY } = positions[j];
          return (
            <text
              className="flowValue"
              role="button"
              tabIndex={0}
              key={j}
              x={x}
              y={labelY + 4}
              textAnchor="middle"
              onClick={() => select(l)}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") select(l);
              }}
            >
              <title>Allocation #{l.id}</title>
              {cash(v, d.currency)}
            </text>
          );
        })}
        {layers.map((layer, i) => (
          <g key={i}>
            <text x={36 + gap * i} y={20}>
              {i ? "Hop " + i : "Origin"}
            </text>
            {layer.map((id) => {
              const [x, y] = point(i, id);
              return (
                <g key={id}>
                  <rect
                    x={x - 59}
                    y={y - 16}
                    width="118"
                    height="32"
                    fill="#163D35"
                    rx="5"
                  />
                  <text x={x} y={y + 4} fill="white" textAnchor="middle">
                    {id}
                  </text>
                </g>
              );
            })}
          </g>
        ))}
      </svg>
    </div>
  );
}
export function Trails() {
  const { dataset, p, go } = useSpace(),
    q = useData(p.trace ? "traces/" + p.trace : ""),
    d = q.data,
    [selected, set] = useState<any>();
  return (
    <>
      <Controls trail />
      <Wait q={q} />
      {d?.dataset === dataset ? (
        <>
          <div className="row">
            <small>
              Saved · {d.id.slice(0, 8)} · {d.direction} ·{" "}
              {d.limited ? "Truncated" : "Bounded"} · {d.currency}
            </small>
            {p.guide !== "4" && <Save kind="trace" id={d.id} />}
            <p>
              Principal is counted once. Observed movement can include repeated
              transfers of the same funds.{" "}
              {Number(d.reported) > 0 && (
                <>
                  Attribution covers{" "}
                  {(
                    (100 * Number(d.attributable)) /
                    Number(d.reported)
                  ).toFixed(1)}
                  % of principal under the allocation assumptions.
                </>
              )}
            </p>
            <button onClick={() => go("network")}>Originating network</button>
          </div>
          <EvidencePanel kind="trace" id={d.id} />
          <Stats
            items={Object.fromEntries(
              ["reported", "attributable", "unresolved"].map((k) => [
                {
                  reported: "Reported principal",
                  attributable: "Potentially attributable",
                  unresolved: "Unresolved principal",
                }[k],
                cash(d[k], d.currency),
              ]),
            )}
          />
          <section>
            <h3>
              Allocation by hop ·{" "}
              {d.direction === "backward"
                ? "upstream → reverse search"
                : "downstream →"}
            </h3>
            <p className="insight">
              Terminal allocation <b>{cash(d.terminal_amount, d.currency)}</b> ·
              Observed movement <b>{cash(d.observed_volume, d.currency)}</b>{" "}
              includes transfers across hops. Each connection shows its
              allocation.
            </p>
            <Flow d={d} select={set} />
            <p>
              {d.convention} {d.ambiguity} Never add principal across hops.
              Currency exclusions: {d.excluded_currency.length}. Tied batches:{" "}
              {d.tied_batches.length}.
            </p>
            <Table
              rows={[...d.links].sort((a, b) => a.ts - b.ts)}
              on={set}
              cols={{
                ID: "id",
                Time: (e) => stamp(e.ts),
                From: "src",
                To: "dst",
                Observed: (r) => cash(r.observed, d.currency),
                Allocated: (r) => cash(r.allocated, d.currency),
              }}
            />
            {selected && d.links.includes(selected) && (
              <Facts
                items={{ transaction: selected.id, paths: selected.parts }}
              />
            )}
            <details>
              <summary>Terminal paths and exclusions</summary>
              <p>
                {d.limited
                  ? "Graph truncated. Some transfers may be absent."
                  : "Only eligible transfers in the selected window can be followed."}
              </p>
              {d.terminals.map((lot, i) => (
                <p key={i}>
                  {lot.account} · {cash(lot.amount, d.currency)} ·{" "}
                  {lot.path.length} of {d.request.hops} hops ·{" "}
                  {lot.path.length >= d.request.hops
                    ? "Hop limit reached"
                    : "No further eligible allocation for this balance in the observed FIFO sequence"}
                </p>
              ))}
              <Facts
                items={{
                  lots: d.terminals,
                  excluded: d.excluded_currency,
                  ties: d.tied_batches,
                }}
              />
            </details>
          </section>
        </>
      ) : (
        <section>
          <h3>Reconstruct a potential path</h3>
          <p>
            Use a transaction or provide an account, reported amount and
            matching payment currency. Allocations use strict chronological FIFO
            with unknown opening balances.
          </p>
          <button onClick={() => go("network")}>Network Explorer</button>
        </section>
      )}
    </>
  );
}
