import { EvidencePanel } from "../components/Intelligence";
import { useState, useRef, useEffect } from "react";
import { useMutation } from "@tanstack/react-query";
import { api, cache, labels, stamp, useData } from "../api/client";
import { Save, Wait } from "../components/shared";
import { Canvas } from "../features/Canvas";
import { Controls } from "../features/Controls";
import { useSpace } from "../store/workspace";
export function Explorer() {
  const { p, dataset, go } = useSpace(),
    q = useData(p.graph ? "investigations/" + p.graph : ""),
    d = q.data;
  const m = useMutation({
    mutationFn: (account: string) =>
      api(
        "investigations/expand",
        {},
        {
          ...d.request,
          transaction: null,
          account,
          previous: d.id,
          edges: Math.min(500, d.request.edges + 100),
          nodes: 200,
        },
      ),
    onSuccess: (r) => {
      cache.setQueryData(["investigations/" + r.id, {}], r);
      go("network", {
        graph: r.id,
        account: r.request.account,
        focus: "a" + r.request.account,
      });
    },
  });
  return (
    <>
      <Controls />
      <Wait q={q} />
      {m.isPending && <p>Expanding…</p>}
      {m.error && <p role="alert">{m.error.message}</p>}
      {d?.dataset === dataset ? (
        <>
          <div className="row">
            <small>
              Saved · {d.id.slice(0, 7)}　{d.accounts.length}/{d.request.nodes}{" "}
              accounts · {d.timeline.length}/{d.request.edges} edges ·{" "}
              {d.request.hops} hops · {d.limited ? "Truncated" : "Local only"} ·{" "}
              {stamp(d.timeline[0].ts)} — {stamp(d.timeline.at(-1).ts)}
            </small>
            <Save kind="investigation" id={d.id} />
          </div>
          <EvidencePanel kind="investigation" id={d.id} />
          <Canvas data={d} expand={(x) => m.mutate(x)} />
        </>
      ) : (
        !q.isLoading && (
          <section>
            <h3>Investigate a relationship</h3>
            <p>
              Enter a seed above or start with an alert. Each search saves a
              bounded snapshot automatically.
            </p>
            <button onClick={() => go("alerts")}>Risk alerts</button>
            <button onClick={() => go("demo")}>Open a simulation</button>
          </section>
        )
      )}
    </>
  );
}
import { Play, Pause, StepForward, RotateCcw } from "lucide-react";
import { readable } from "../api/client";
function Discoveries({ data }: any) {
  const last = useRef({ count: 0, keys: new Set<string>() });
  const [found, set] = useState<string[]>([]);
  useEffect(() => {
    const key = (p) => p.type + " · " + p.focus;
    const count = data.timeline.length;
    if (count === last.current.count) return;
    set(
      count > last.current.count
        ? data.patterns
            .filter((p) => !last.current.keys.has(key(p)))
            .map((p) => readable(p.type) + " · " + p.focus)
        : [],
    );
    last.current = { count, keys: new Set<string>(data.patterns.map(key)) };
  }, [data]);
  return (
    <div aria-live="polite">
      {found.length > 0 && (
        <div className="discovery">
          <strong>New patterns · {found.length}</strong>{" "}
          {found.slice(0, 4).join("  /  ")}
          {found.length > 4 ? " …" : ""}
        </div>
      )}
    </div>
  );
}
export function Replay() {
  const { dataset, go, p } = useSpace(),
    s = useData("scenarios"),
    [speed, set] = useState(10);
  const index = dataset.startsWith("case") ? +dataset.slice(4) : 0;
  const path = "replays/" + p.session,
    q = useData(p.session ? path : "", {}, p.session ? 1200 : undefined),
    d = q.data?.dataset === dataset ? q.data : null;
  const m = useMutation({
    mutationFn: async (action: string) => {
      if (action.startsWith("start"))
        return api(
          "scenarios/" + (action.split(":")[1] ?? index) + "/start",
          {},
          {},
        );
      await cache.cancelQueries({ queryKey: [path] });
      return api(
        path,
        {},
        {
          action: action.startsWith("rate:")
            ? "play"
            : action.startsWith("seek")
              ? "seek"
              : action,
          index: Number(action.split(":")[1] || 0),
          speed: action.startsWith("rate:")
            ? Number(action.split(":")[1])
            : speed,
        },
      );
    },
    onSuccess: (r, a) => {
      if (a.startsWith("start"))
        go(
          "demo",
          {
            dataset: r.dataset,
            session: r.id,
            case: dataset === r.dataset ? p.case : null,
          },
          true,
        );
      else cache.setQueryData([path, {}], r);
    },
  });
  const guide = s.data?.items.find((r) => r.id === index);
  const total = guide?.events;
  return (
    <>
      <div className="filters">
        <select
          aria-label="Scenario"
          value={index}
          onChange={(e) =>
            go("demo", { dataset: "case" + e.target.value }, true)
          }
        >
          {s.data?.items.map((r) => (
            <option key={r.dataset} value={r.id}>
              {r.title}
            </option>
          ))}
        </select>
        <button
          className="primary"
          disabled={m.isPending || !guide}
          onClick={() => m.mutate("start")}
        >
          Start simulation
        </button>
        {d && (
          <>
            {["play", "pause", "step", "reset"].map((k) => (
              <button
                key={k}
                aria-label={k}
                title={k === "step" ? "Advance one event" : k + " simulation"}
                className="playback"
                disabled={m.isPending}
                onClick={() => m.mutate(k)}
              >
                {k === "play" ? (
                  <Play size={14} />
                ) : k === "pause" ? (
                  <Pause size={14} />
                ) : k === "step" ? (
                  <StepForward size={14} />
                ) : (
                  <RotateCcw size={14} />
                )}
                {k}
              </button>
            ))}
            <select
              aria-label="Playback speed"
              value={speed}
              onChange={(e) => {
                set(+e.target.value);
                if (d.state.playing) m.mutate("rate:" + e.target.value);
              }}
            >
              {[1, 5, 10, 30, 60].map((x) => (
                <option key={x} value={x}>
                  {x}×
                </option>
              ))}
            </select>
            <input
              aria-label="Seek"
              type="range"
              min="0"
              max={(total || 1) - 1}
              value={d.timeline.length - 1}
              disabled={m.isPending}
              onChange={(e) => m.mutate("seek:" + e.target.value)}
            />
          </>
        )}
      </div>
      <Wait q={s} />
      <Wait q={q} />
      {m.error && <p role="alert">{m.error.message}</p>}
      {d ? (
        <>
          <div className="row">
            <time className="clock">Simulation · {stamp(d.state.clock)}</time>
            <small>
              {d.timeline.length}/{total} observed ·{" "}
              {d.state.playing ? "Playing" : "Paused"} · Graph evidence only
            </small>
            <button
              onClick={() =>
                go("network", {
                  seed: "transaction",
                  tx: d.timeline[0].id,
                  start: null,
                  end: null,
                  graph: null,
                  session: null,
                })
              }
            >
              Open full scenario investigation
            </button>
            {d.timeline.length === total && (
              <>
                <button
                  onClick={() =>
                    go("accounts", {
                      account: d.timeline[0].src,
                      tx: d.timeline[0].id,
                      session: null,
                      reference: null,
                    })
                  }
                >
                  Compare sender activity
                </button>
                <Save kind="transaction" id={d.timeline[0].id} />
              </>
            )}
          </div>
          <section>
            <b>{guide?.objective}</b> · {d.patterns.length} observed patterns ·{" "}
            {d.networks.filter((n) => n.candidate).length} candidates
            {total && d.timeline.length < total ? (
              <button
                disabled={m.isPending}
                onClick={() => m.mutate("seek:" + (total - 1))}
              >
                Advance to final event
              </button>
            ) : (
              <>
                <p>
                  {guide?.complete} · inspect the network below or open the full
                  investigation.
                </p>
                {guide?.example && (
                  <button
                    className="primary"
                    onClick={() =>
                      go("trails", {
                        seed: "transaction",
                        tx: d.timeline[0].id,
                        trace: null,
                        principal: guide.example,
                        direction: "forward",
                        session: null,
                      })
                    }
                  >
                    Prepare ₹13,000 example · then Run trace
                  </button>
                )}
              </>
            )}
          </section>
          <Discoveries data={d} key={p.session} />
          <Canvas data={d} replay />
        </>
      ) : (
        <section>
          <h3>Scenario library</h3>

          {(q.error || (s.data && !guide)) && (
            <p>Replay unavailable. Choose an available scenario below.</p>
          )}
          <button onClick={() => go("alerts", { view: "transactions" })}>
            Explore records independently
          </button>
          <p>
            Synthetic events · no bank connection or CTGI scoring. Select a
            scenario and start the replay.
          </p>
          {s.data?.items.map((r) => (
            <button
              className="library"
              key={r.id}
              disabled={m.isPending}
              onClick={() => m.mutate("start:" + r.id)}
            >
              {r.title} · {r.objective} <small>{r.events} events →</small>
            </button>
          ))}
        </section>
      )}
    </>
  );
}
