import cytoscape from "cytoscape";
import { useRef, useEffect, useState } from "react";
import { Plus, Minus, Maximize, Scan, EyeOff, Undo2 } from "lucide-react";
import { Events, Facts, Save, Table } from "../components/shared";
import { useSpace } from "../store/workspace";
import { cash, stamp, readable } from "../api/client";

export function Canvas({ data, expand, replay = false }: any) {
  const { p, go } = useSpace(),
    box = useRef<HTMLDivElement>(null),
    cy = useRef<cytoscape.Core>(null);
  const [tip, setTip] = useState<any>();
  const source =
    data.request?.account ||
    data.timeline.find((e) => e.id === data.request?.transaction)?.src ||
    data.timeline[0]?.src;
  const [focus, select] = useState((!replay && p.focus) || "a" + source),
    [full, toggle] = useState(false),
    [min, setMin] = useState(0),
    [filter, setFilter] = useState(""),
    [tab, show] = useState("Evidence");
  const [target, aim] = useState(""),
    [hidden, hide] = useState<string[]>([]);
  const allowed = new Set(
    data.accounts
      .filter((n) => n.priority >= min && !hidden.includes("a" + n.id))
      .map((n) => n.id),
  );
  const visible = data.timeline.filter(
    (e) =>
      allowed.has(e.src) && allowed.has(e.dst) && !hidden.includes("t" + e.id),
  );
  const paths = new Map<string, number[]>([[source, []]]);
  if (target)
    for (const [id, ids] of paths)
      for (const e of visible) {
        if (e.src === id && !paths.has(e.dst)) paths.set(e.dst, [...ids, e.id]);
      }
  const route = target ? paths.get(target) : undefined;
  const sel = visible.find((e) => "t" + e.id === focus),
    node = data.accounts.find((a) => "a" + a.id === focus),
    pat = focus.startsWith("p") ? data.patterns[+focus.slice(1)] : null;
  useEffect(() => {
    if (!replay && p.focus) select(p.focus);
  }, [p.focus]);
  const related = visible.filter((e) =>
    node
      ? node.transactions.includes(e.id)
      : pat
        ? pat.transactions.includes(e.id)
        : sel
          ? e.id === sel.id
          : "d" + e.device === focus,
  );
  const push = useRef((id: string) => {});
  push.current = (id) =>
    go("network", {
      focus: id,
      ...(id.startsWith("a")
        ? { account: id.slice(1) }
        : id.startsWith("t")
          ? { tx: id.slice(1) }
          : {}),
    });
  const choose = (id: string) => {
    select(id);
    show("Evidence");
    if (!replay) push.current(id);
  };
  useEffect(() => {
    const graph = (cy.current = cytoscape({
      container: box.current!,
      wheelSensitivity: 0.22,
      style: [
        {
          selector: "node",
          style: {
            "background-color": "#fff",
            "border-color": "#28765B",
            "border-width": 2,
            width: 34,
            height: 34,
            label: "data(label)",
            "font-size": 14,
            "font-weight": "bold",
            "text-margin-y": 7,
            "text-valign": "bottom",
            color: "#163D35",
            "text-background-color": "#fff",
            "text-background-opacity": 0.85,
          },
        },
        {
          selector: "node.hot",
          style: {
            shape: "hexagon",
            "background-color": "#F8DEDA",
            "border-color": "#B94B48",
          },
        },
        {
          selector: "node.source",
          style: {
            shape: "round-rectangle",
            "background-color": "#163D35",
            width: 44,
            height: 44,
            "border-width": 4,
          },
        },
        {
          selector: "node.device",
          style: {
            shape: "diamond",
            "text-valign": "top",
            "text-margin-y": -4,
            "font-size": 11,
            "font-weight": "normal",
            "background-color": "#FFE7B9",
            "border-color": "#C28A35",
          },
        },
        {
          selector: "edge",
          style: {
            "curve-style": "bezier",
            "control-point-step-size": 19,
            "target-arrow-shape": "triangle",
            "arrow-scale": 1.2,
            "line-color": "#91b6a6",
            "target-arrow-color": "#28765B",
            width: 1.45,
          },
        },
        {
          selector: "edge.amount",
          style: {
            label: "data(amount)",
            "font-size": 12,
            "text-background-color": "#fff",
            "text-background-opacity": 0.96,
            "text-background-padding": "2px",
            "text-rotation": "autorotate",
            color: "#163D35",
          },
        },
        {
          selector: "edge.flag",
          style: { "line-color": "#B94B48", width: 2.6 },
        },
        {
          selector: "edge.link",
          style: {
            "line-style": "dashed",
            "line-color": "#C28A35",
            "target-arrow-shape": "none",
          },
        },
        { selector: ".muted", style: { opacity: 0.78 } },
        {
          selector: "edge.mark",
          style: {
            "line-color": "#C28A35",
            "target-arrow-color": "#C28A35",
            width: 4,
          },
        },
        {
          selector: "node.dense",
          style: { "min-zoomed-font-size": 10, width: 21, height: 21 },
        },
        {
          selector: "node.dense.mark, node.dense.peek",
          style: { "min-zoomed-font-size": 0, "font-size": 20 },
        },
        { selector: "edge.dense", style: { width: 1, opacity: 0.45 } },
        {
          selector: "node.mark",
          style: { "border-width": 5, "border-color": "#C28A35" },
        },
      ],
    }));
    graph.on("mouseover", "edge,node", (e) => {
      const t = e.target,
        pos = e.renderedPosition;
      setTip({
        id: t.id(),
        x: Math.max(5, Math.min(pos.x + 10, graph.width() - 245)),
        y: Math.max(5, pos.y - 90),
        text: t.data("hint") || t.data("label"),
      });
    });
    graph.on("mouseout pan zoom tap", () => setTip(undefined));
    graph.on("tap", "node, edge", (ev) =>
      choose(ev.target.data("pick") || ev.target.id()),
    );
    graph.on("mouseover", "node", (e) => e.target.addClass("peek"));
    graph.on("mouseout", "node", (e) => e.target.removeClass("peek"));
    const ob = new ResizeObserver(() => {
      graph.resize();
      if (graph.nodes().length)
        graph.fit(undefined, graph.nodes().length > 40 ? 24 : 55);
    });
    ob.observe(box.current!);
    return () => {
      ob.disconnect();
      graph.destroy();
    };
  }, []);
  useEffect(() => {
    const g = cy.current!;
    const elements = new Map();
    for (const n of data.accounts)
      elements.set("a" + n.id, {
        data: { id: "a" + n.id, label: n.id },
        classes: n.id === source ? "source" : n.priority >= 35 ? "hot" : "",
      });
    for (const e of data.timeline) {
      elements.set("t" + e.id, {
        data: {
          id: "t" + e.id,
          source: "a" + e.src,
          target: "a" + e.dst,
          amount: cash(e.amount, e.currency),
          hint:
            "#" +
            e.id +
            " · " +
            cash(e.amount, e.currency) +
            "\n" +
            e.src +
            " → " +
            e.dst +
            "\n" +
            stamp(e.ts) +
            " · " +
            e.channel,
        },
        classes: e.alert ? "flag" : "",
      });
      if (e.device) {
        const id = "d" + e.device;
        elements.set(id, { data: { id, label: e.device }, classes: "device" });
        elements.set(id + ":" + e.src, {
          data: {
            id: id + ":" + e.src,
            pick: id,
            source: "a" + e.src,
            target: id,
          },
          classes: "link",
        });
      }
    }
    let changed = false;
    g.batch(() => {
      g.elements().forEach((x) => {
        if (!elements.has(x.id())) {
          x.remove();
          changed = true;
        }
      });
      for (const [key, el] of elements)
        if (!g.$id(key).length) {
          g.add(el);
          changed = true;
        } else if (key.startsWith("a")) {
          g.$id(key)
            .toggleClass("hot", el.classes === "hot")
            .toggleClass("source", el.classes === "source");
        }
    });
    g.edges()
      .filter((edge) => edge.id().startsWith("t"))
      .toggleClass("amount", data.timeline.length <= 12);
    g.elements().toggleClass("dense", g.nodes().length > 40);
    if (changed) {
      if (data.accounts.length < 16) {
        const depth = new Map<string, number>([[source, 0]]);
        for (let pass = 0; pass < data.accounts.length; pass++)
          for (const e of data.timeline) {
            if (depth.has(e.src) && !depth.has(e.dst))
              depth.set(e.dst, depth.get(e.src) + 1);
          }
        for (const a of data.accounts) if (!depth.has(a.id)) depth.set(a.id, 0);
        for (const [id, col] of depth) {
          const group = [...depth.keys()].filter((k) => depth.get(k) === col);
          const x = col * 176,
            y = (group.indexOf(id) - (group.length - 1) / 2) * 112;
          g.$id("a" + id).position({ x, y });
        }
        g.nodes(".device").forEach((n) => {
          const a = (
            n.neighborhood("node").first() as cytoscape.NodeSingular
          ).position();
          n.position({ x: a.x + 36, y: a.y - 51 });
        });
      } else {
        // Keep the seed at the centre. Pack concentric rings by shortest undirected distance.
        const seed = g.$id("a" + source);
        const distance = new Map<string, number>();
        const queue = [seed];
        distance.set(seed.id(), 0);
        for (const node of queue) {
          node.neighborhood("node").forEach((next) => {
            if (!distance.has(next.id())) {
              distance.set(next.id(), distance.get(node.id())! + 1);
              queue.push(g.$id(next.id()));
            }
          });
        }
        const rings = new Map<number, cytoscape.NodeSingular[]>();
        const outside = Math.max(...distance.values()) + 1;
        g.nodes().forEach((n) => {
          const d = distance.get(n.id()) ?? outside;
          if (!rings.has(d)) rings.set(d, []);
          rings.get(d)!.push(n);
        });
        let radius = 0;
        for (const [level, nodes] of [...rings].sort(([a], [b]) => a - b)) {
          nodes.sort((a, b) => a.id().localeCompare(b.id()));
          for (let start = 0; start < nodes.length;) {
            if (level) radius += g.nodes().length > 40 ? 88 : 155;
            const ring = nodes.slice(
              start,
              start +
                Math.max(
                  1,
                  Math.floor(
                    (2 * Math.PI * radius) / (g.nodes().length > 40 ? 64 : 123),
                  ),
                ),
            );
            ring.forEach((n, i) => {
              const theta = (2 * Math.PI * i) / ring.length + radius * 0.011;
              n.position({
                x: radius * Math.cos(theta),
                y: radius * Math.sin(theta),
              });
            });
            start += ring.length;
          }
        }
      }
      g.fit(undefined, g.nodes().length > 40 ? 24 : 55);
    }
    if (!g.$id(focus).length && !pat) select("a" + source);
  }, [data]);
  useEffect(() => {
    const g = cy.current!,
      x = g.$id(focus);
    g.elements().removeClass("mark muted");
    if (route) {
      g.elements().addClass("muted");
      for (const id of route)
        g.$id("t" + id)
          .addClass("mark")
          .closedNeighborhood()
          .removeClass("muted");
    } else if (pat) {
      g.elements().addClass("muted");
      for (const e of related)
        g.$id("t" + e.id)
          .addClass("mark")
          .closedNeighborhood()
          .removeClass("muted");
    } else if (x.length) {
      g.elements().difference(x.closedNeighborhood()).addClass("muted");
      x.addClass("mark");
    }
    g.elements().forEach((el) => {
      const n = data.accounts.find((n) => "a" + n.id === el.id());
      el.style(
        "display",
        hidden.includes(el.id()) || (n && n.priority < min)
          ? "none"
          : "element",
      );
    });
    if (sel)
      box.current?.parentElement?.parentElement
        ?.querySelector("tr.chosen")
        ?.scrollIntoView({ block: "nearest" });
  }, [focus, data, min, target, hidden]);
  const zoom = (v: number) => {
    const g = cy.current!;
    g.zoom({
      level: g.zoom() * v,
      renderedPosition: { x: g.width() / 2, y: g.height() / 2 },
    });
  };
  return (
    <div className={"workspace " + (full ? "full" : "")}>
      <div className="graphcol">
        <div className="finding">
          <b>Network findings</b> · {data.networks.length} connected{" "}
          {data.networks.length === 1 ? "group" : "groups"} ·{" "}
          {data.networks.filter((n) => n.candidate).length} candidate groups ·{" "}
          {data.accounts.length} accounts · {data.timeline.length} events ·{" "}
          {data.patterns.length} patterns
          <details>
            <summary>Member support · bounded evidence</summary>
            <small>
              {data.coverage_disclosure || "Observed edges only"} ·{" "}
              {data.limited ? "Truncated" : "Local"} · one point per distinct
              alert sender event or focal pattern event, capped at three per
              member. Separate from candidate rule.
            </small>
            {data.networks.map((n) => (
              <div key={n.id}>
                <b>{n.review_points ?? "—"} review points</b>
                {n.contributions?.map((c) => (
                  <div key={c.account}>
                    {c.account} · {c.points} ·{" "}
                    {c.events.length
                      ? c.events.join(", ")
                      : "incidental / no independent support"}{" "}
                    ·{" "}
                    {Object.keys(c.mitigation || {})
                      .map((k) =>
                        readable(
                          typeof c.mitigation[k] === "string"
                            ? c.mitigation[k]
                            : k,
                        ),
                      )
                      .join(", ")}
                  </div>
                ))}
              </div>
            ))}
          </details>
          {data.networks.slice(0, 3).map((n) => (
            <div key={n.id}>
              <strong>
                {n.candidate ? "Candidate for review" : "Below candidate rule"}
              </strong>{" "}
              · {n.accounts.length} accounts ·{" "}
              {n.signals.map(readable).join(", ") || "No corroborating signals"}
            </div>
          ))}
          {data.networks.length > 3 && (
            <details>
              <summary>Other groups</summary>
              {data.networks.slice(3).map((n) => (
                <p key={n.id}>
                  {n.lead} ·{" "}
                  {n.candidate
                    ? "Candidate for review"
                    : "Below candidate rule"}{" "}
                  · {n.signals.map(readable).join(", ")}
                </p>
              ))}
            </details>
          )}
        </div>
        <div style={{ position: "relative" }}>
          <div className="canvas" ref={box} />
          {tip?.text && (
            <div
              role="tooltip"
              className="graphTip"
              style={{ left: tip.x, top: tip.y }}
            >
              {tip.text}
            </div>
          )}
          <div className="tools">
            {[
              [Plus, "Zoom in", () => zoom(1.25)],
              [Minus, "Zoom out", () => zoom(0.8)],
              [Scan, "Fit", () => cy.current.fit(undefined, 42)],
              [
                Scan,
                "Focus selection",
                () => {
                  const x = cy.current.$id(focus);
                  if (x.length) cy.current.fit(x.closedNeighborhood(), 36);
                },
              ],
              [Maximize, "Fullscreen", () => toggle(!full)],
              [EyeOff, "Hide selected", () => hide([...hidden, focus])],
              [
                Undo2,
                "Restore",
                () => {
                  cy.current
                    .elements()
                    .removeClass("hidden")
                    .style("display", "element");
                  hide([]);
                  aim("");
                  setMin(0);
                },
              ],
            ].map(([Icon, name, fn]: any) => (
              <button key={name} title={name} aria-label={name} onClick={fn}>
                <Icon size={16} />
              </button>
            ))}
          </div>
          <div className="legend">
            ■ Source　○ Account　⬡ Priority ≥35　◇ Device · dashed link　→
            Transfer · sender → recipient
            <select
              aria-label="Node priority"
              value={min}
              onChange={(e) => setMin(+e.target.value)}
            >
              <option value="0">All nodes</option>
              <option value="35">Priority ≥35</option>
            </select>
          </div>
        </div>
        <h3>
          Event timeline <small>Same-time events are unordered</small>
        </h3>
        <select
          aria-label="Directed path"
          value={target}
          onChange={(e) => aim(e.target.value)}
        >
          <option value="">Highlight path from {source}</option>
          {data.accounts
            .filter((n) => n.id !== source && allowed.has(n.id))
            .map((n) => (
              <option key={n.id}>{n.id}</option>
            ))}
        </select>
        {target && (
          <small>
            {route
              ? "Directed edges · " + route.join(" → ")
              : "No visible directed path"}{" "}
            · connectivity only
          </small>
        )}
        <Events
          rows={visible}
          selected={(e) => "t" + e.id === focus}
          on={(e) => choose("t" + e.id)}
          extra={{ Patterns: (e) => e.patterns?.map(readable).join(", ") }}
        />
      </div>
      <section className="side">
        <div className="row">
          {["Evidence", "History", "Relationships"].map((k) => (
            <button
              className={tab === k ? "active" : ""}
              key={k}
              onClick={() => show(k)}
            >
              {k}
            </button>
          ))}
        </div>
        {tab === "Evidence" && (
          <>
            {node ? (
              <>
                <h3>Account · {node.id}</h3>
                <h2>
                  {node.priority} <small>/ 100 review priority</small>
                </h2>
                <Facts
                  items={{
                    signals: node.factors,
                    mitigation: node.mitigation,
                    unavailable: node.unavailable,
                    patterns: node.patterns,
                  }}
                />
                {!replay && (
                  <div className="row">
                    <button className="primary" onClick={() => expand(node.id)}>
                      Expand account
                    </button>
                    <button
                      onClick={() =>
                        go("accounts", { account: node.id, focus })
                      }
                    >
                      Profile
                    </button>
                    <button
                      onClick={() =>
                        go("trails", {
                          account: node.id,
                          seed: "account",
                          trace: null,
                          focus,
                        })
                      }
                    >
                      Trace account
                    </button>
                    <Save kind="account" id={node.id} />
                  </div>
                )}
              </>
            ) : sel ? (
              <>
                <h3>Transaction #{sel.id}</h3>
                <Facts
                  items={{
                    amount: cash(sel.amount, sel.currency),
                    sender: sel.src,
                    receiver: sel.dst,
                    time: stamp(sel.ts),
                    CTGI: sel.risk_score,
                    channel: sel.channel,
                    source: sel.provenance,
                    device: sel.device,
                  }}
                />
                {!replay && (
                  <>
                    <button onClick={() => go("alerts", { tx: sel.id, focus })}>
                      Evidence & SHAP
                    </button>
                    <button
                      onClick={() =>
                        go("trails", {
                          tx: sel.id,
                          focus,
                          seed: "transaction",
                          trace: null,
                        })
                      }
                    >
                      Trace funds
                    </button>
                  </>
                )}
              </>
            ) : pat ? (
              <Facts items={pat} />
            ) : (
              <h3>Simulated device · {focus.slice(1)}</h3>
            )}
            <h4>Local patterns · {data.patterns.length}</h4>
            {data.patterns.map((v, i) => (
              <button key={i} onClick={() => choose("p" + i)}>
                {readable(v.type)} · {v.focus}
              </button>
            ))}

            <small>
              Scores are review aids. Priority is heuristic. An alert alone or a
              shared device does not establish guilt.{" "}
              {data.timeline[0]?.provenance}
            </small>
          </>
        )}
        {tab === "History" && (
          <Table
            rows={related}
            cols={{
              ID: "id",
              Event: (e) => stamp(e.ts),
              Amount: (e) => cash(e.amount, e.currency),
            }}
            on={(e) => choose("t" + e.id)}
          />
        )}
        {tab === "Relationships" && (
          <>
            <input
              placeholder="Find account"
              aria-label="Find account"
              onChange={(e) => setFilter(e.target.value)}
            />
            {data.accounts
              .filter((n) => n.id.includes(filter))
              .map((n) => (
                <button key={n.id} onClick={() => choose("a" + n.id)}>
                  {n.id} · {n.peers.length} peers
                </button>
              ))}
            {[
              ...new Set(data.timeline.map((e) => e.device).filter(Boolean)),
            ].map((d: string) => (
              <button key={d} onClick={() => choose("d" + d)}>
                ◇ {d}
              </button>
            ))}
            <Facts items={data.components} />
          </>
        )}
      </section>
    </div>
  );
}
