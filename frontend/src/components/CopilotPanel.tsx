import { useEffect as usePanelEffect } from "react";
import { useState } from "react";
import { BookOpen, Send, X } from "lucide-react";
import { api, cache, useData, labels, stamp } from "../api/client";
import { useSpace } from "../store/workspace";
import { prompts, scopeFor } from "../features/copilot/context";
import type { components } from "../types/schema";
import "./copilot.css";
type Answer = components["schemas"]["Answer"];
type Ref = components["schemas"]["Evidence"];
type Turn = { question: string; answer: Answer };
export function CopilotPanel({ close }: { close: () => void }) {
  const { dataset, p, page, range } = useSpace();
  const replay = useData(
    page === "demo" && p.session ? "replays/" + p.session : "",
  );
  usePanelEffect(() => {
    document.querySelector<HTMLElement>(".copilot button")?.focus();
  }, []);
  const context = scopeFor(
    page,
    p,
    range,
    Math.floor(replay.data?.state.clock) || undefined,
  );
  const scope = JSON.stringify(context);
  const [history, set] = useState<Record<string, Turn[]>>({});
  const add = (turn: Turn) =>
    set((h) =>
      Object.fromEntries(
        [
          ...Object.entries(h).filter(([k]) => k !== scope),
          [scope, [turn, ...(h[scope] || [])].slice(0, 8)],
        ].slice(-20),
      ),
    );
  return (
    <section className="copilot" aria-label="Evidence copilot">
      <div className="row">
        <BookOpen size={18} />
        <h3>Evidence copilot</h3>
        <button aria-label="Close copilot" onClick={close}>
          <X size={16} />
        </button>
      </div>
      <small>
        {labels[dataset]} · {page}
      </small>
      <div className="scope">
        {Object.entries(context)
          .filter(([k, v]) => k !== "dataset" && v != null)
          .map(([k, v]) => (
            <span key={k} title={String(v)}>
              {k} {k === "cutoff" ? stamp(Number(v)) : String(v).slice(0, 15)}
            </span>
          ))}
      </div>
      {page === "demo" && (!replay.data || replay.data.state.playing) ? (
        <p>Start or pause the replay to inspect an exact cutoff.</p>
      ) : (
        <Chat
          key={scope}
          context={context}
          add={add}
          turns={history[scope] || []}
        />
      )}
    </section>
  );
}
function Chat({
  context,
  add,
  turns,
}: {
  context: any;
  add: (v: Turn) => void;
  turns: Turn[];
}) {
  const { page, go, dataset } = useSpace(),
    status = useData("copilot/status");
  const [q, set] = useState(""),
    [cloud, opt] = useState(false),
    [busy, lock] = useState(false),
    [msg, tell] = useState("");
  async function run(fn: () => Promise<void>) {
    lock(true);
    tell("");
    try {
      await fn();
    } catch (e) {
      tell((e as Error).message);
    } finally {
      lock(false);
    }
  }
  function ask(question: string) {
    run(async () => {
      const answer = await api<Answer>(
        "copilot/query",
        {},
        { context, question, cloud },
      );
      add({ question, answer });
      set("");
    });
  }
  function open(e: Ref) {
    run(async () => {
      const origin = window.location.hash;
      const r = await api<Ref>("copilot/evidence/" + e.id, {
        dataset,
        scope: e.scope,
      });
      if (origin !== window.location.hash) return;
      if (context.replay) {
        tell(r.observation);
        return;
      }
      if (r.kind === "transaction") go("alerts", { tx: r.ref });
      else if (r.kind === "account") go("accounts", { account: r.ref });
      else if (r.kind === "trace") go("trails", { trace: r.ref });
      else if (r.kind === "case") go("cases", { case: r.ref });
      else if (r.kind === "pattern")
        go("network", { graph: context.investigation, focus: "p" + r.ref });
      else if (r.kind === "investigation")
        go("network", { graph: r.ref, focus: null });
      else go("evaluation");
    });
  }
  return (
    <>
      <div className="row">
        <b>{cloud ? "Gemini ordering requested" : "Local · read only"}</b>
        {status.data?.cloud_available && (
          <label>
            <input
              type="checkbox"
              checked={cloud}
              onChange={(e) => opt(e.target.checked)}
            />{" "}
            Share category names only
          </label>
        )}
      </div>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (q.trim()) ask(q);
        }}
      >
        <textarea
          required
          maxLength={600}
          value={q}
          onChange={(e) => set(e.target.value)}
          aria-label="Analyst question"
          placeholder="Ask about this evidence…"
        />
        <button className="primary" disabled={busy}>
          <Send size={14} /> Ask
        </button>
      </form>
      {!turns.length && (
        <p>
          Choose a question or type one above. Only evidence from this scope is
          used.
        </p>
      )}
      {(prompts[page] || ["Summarize this investigation"]).map((x) => (
        <button key={x} disabled={busy} onClick={() => ask(x)}>
          {x}
        </button>
      ))}
      <div role="status">{busy ? "Checking evidence…" : msg}</div>
      {turns.map(({ question, answer: a }, i) => (
        <details key={turns.length - i} open={i === 0}>
          <summary>{question}</summary>
          <small>
            {a.mode} · {a.provenance}
          </small>
          <h3>{a.summary}</h3>
          {a.evidence.map((e, j) => (
            <div className="citation" key={e.id}>
              <button title={e.id} onClick={() => open(e)}>
                {e.kind} · {e.ref.slice(0, 12)} ↗
              </button>
              <p>
                {e.observation
                  .replaceAll("fan_out", "fan-out")
                  .replaceAll("fan_in", "fan-in")
                  .replaceAll("pass_through", "pass-through")}
              </p>
            </div>
          ))}
          {Object.entries({
            "Risk contributors": a.risk,
            "Downward model shifts · not verified mitigation":
              a.decreasing ?? [],
            "Mitigating context": a.mitigating,
            "Missing information": a.missing,
            "Review next": a.next_steps,
            Limitations: a.limitations,
          }).map(([k, items]) =>
            items.length ? (
              <div key={k}>
                <h4>{k}</h4>
                {items.map((v, j) => (
                  <p key={j}>{v}</p>
                ))}
              </div>
            ) : null,
          )}
          {a.draft && (
            <>
              <pre>{a.draft}</pre>
              <button
                onClick={() =>
                  run(async () => {
                    await navigator.clipboard.writeText(a.draft!);
                    tell("Copied");
                  })
                }
              >
                Copy draft
              </button>
              <a
                download="investigation-draft.txt"
                href={
                  "data:text/plain;charset=utf-8," + encodeURIComponent(a.draft)
                }
              >
                Export draft
              </a>
              <button
                disabled={busy}
                className="primary"
                onClick={() => {
                  if (window.confirm("Save this reviewed draft to case notes?"))
                    run(async () => {
                      await api(
                        "copilot/approve",
                        {},
                        { context, approved: true, revision: a.revision },
                      );
                      await cache.invalidateQueries({
                        queryKey: ["cases/" + context.case],
                      });
                      tell("Approved draft saved");
                    });
                }}
              >
                Approve and save
              </button>
            </>
          )}
        </details>
      ))}
    </>
  );
}
